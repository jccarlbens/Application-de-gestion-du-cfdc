---
created: 2026-11-17T00:00:00Z
updated: 2026-12-11T00:41:06Z
---

# WS-05 — Corrections et traçabilité : implémentation

**Répond à :** comment le journal est-il construit, comment une nouvelle table s'y branche-t-elle, et comment les demandes de correction et les fiches supprimées sont-elles construites ?

> **Où commence cette spécification.** **Le journal** a été construit par l'Epic 1 (US-003) et étendu par les Epics 2 à 4 ; décision d'architecture : ADR 6 de `SOLUTION_DESIGN.md`. **Les demandes de correction et les fiches supprimées** : Epic 5 (US-021 à US-023).

**Comportement :** `functional-specs/ws-func-05-traceability.md`.

## La table `audit_log`

- **Colonnes :**
  - `id` : numéro croissant, qui garde l'ordre exact des entrées, puisque toutes celles d'une transaction ont la même heure ;
  - `occurred_at` (UTC) ;
  - `actor_user_id` (nul pour un libellé) et `actor_label` ;
  - `subject_type` et `subject_id` : la fiche dont l'historique reçoit l'entrée ;
  - `table_name` ;
  - `action` : `create`, `update` ou `delete` ;
  - `before` et `after`, en JSONB.
- **Index :** sur la fiche (`subject_type`, `subject_id`) et sur l'heure.
- **Protection en base :** des déclencheurs PostgreSQL refusent `UPDATE`, `DELETE` et `TRUNCATE` sur `audit_log` (migration `bb45920184ad`). Le journal ne peut donc **jamais être vidé**, même pour les tests : ceux-ci ne regardent que les entrées qu'ils ont créées.

## La capture (`app/dal/dal_audit.py`)

- **Où :** l'événement `before_flush` de SQLAlchemy. Les entrées s'ajoutent à la session de l'écriture, donc **dans la même transaction**.
- **L'auteur :** `acting_as(EntAuditActor(...))`, un `ContextVar`, que la BLL ouvre autour de chaque opération. Les libellés sont dans `app/entities/ent_audit.py` (`COMMAND_LINE_LABEL`, `PASSWORD_LINK_LABEL`, `SIGNED_IN_LABEL`, `AUTO_BLOCK_LABEL`).
  - Une écriture journalisée **sans** auteur lève `MissingAuditActorError` : c'est un oubli de code, pas un cas normal.
- **Un ordre toujours le même**, puisque SQLAlchemy n'en garantit aucun : les retraits, puis les modifications, puis les ajouts. À l'intérieur, l'ordre est celui des tables (`Base.metadata.sorted_tables`, un compte avant ses rôles), puis celui de l'identifiant.
- **Les identifiants** des fiches nouvelles sont attribués avant le flush, pour que l'entrée nomme la fiche créée.
- **Les clés étrangères données par un objet** (`UserRoleModel(user=…)`, `CourseDocumentModel(module=…)`) sont recopiées dans leur colonne avant la photo (`_fill_foreign_keys`). SQLAlchemy ne les remplit qu'à l'écriture : sans cela, l'entrée de création gardait la clé **vide**. Constaté sur US-012 (`module_id` des documents) ; cela touchait aussi, depuis US-003, `user_id` des rôles créés avec leur compte. Les entrées écrites avant la correction restent telles quelles.
- **Les valeurs** sont écrites en JSON par `_json`, qui sait écrire les dates, les instants et, depuis US-016, les **heures** (`time`) ; sans cela, aucun horaire ne pouvait s'enregistrer.
- **Plusieurs lignes d'une même table écrites ensemble** sortent dans l'ordre de leur identifiant, qui est aléatoire. Quand l'ordre compte, la DAL les écrit une par une (`flush` après chacune) : c'est le cas des horaires, dans l'ordre des dates (US-016).
- **Limite connue :** les mises à jour « en bloc » (`update(...)`, `delete(...)` exécutés directement) **échappent** au mécanisme. Elles sont proscrites sur une table journalisée (`backend/README.md` § Journal). C'est pourquoi `use_password_token` et `set_roles` (qui retire et ajoute les rôles un par un) sont écrits en opérations ordinaires.
  - Les mises à jour en bloc restent permises sur les tables exemptées, comme `close_user_sessions` sur `auth_sessions`.

## Brancher une table

Chaque modèle déclare **l'un ou l'autre** :
- `__audit__ = AuditPolicy(subject=..., secret=..., personal=...)` :
  - `subject` rend la fiche dont l'historique reçoit l'entrée. Une fiche peut s'inscrire dans l'historique d'une autre : les rôles sous leur compte (`("users", user_id)`), les modules et les documents sous leur formation (`("trainings", …)`), les horaires et les inscriptions sous leur session (`("training_sessions", …)`) ;
  - `secret` : des champs jamais recopiés, remplacés par « [secret] » ou « [secret modifié] » ;
  - `personal` : des champs gardés, mais masqués à la lecture (depuis l'Epic 4 : `nif`, `cin` et `phone` de `participants`) ;
- ou une ligne dans `EXEMPT_TABLES`, **avec sa raison**.

`tests/unit/test_audit_coverage.py` échoue si une table n'est ni l'un ni l'autre ; il a été vu échouer sur une table oubliée exprès.

| Table exemptée | Raison |
|---|---|
| `audit_log` | le journal lui-même |
| `password_tokens` | liens secrets à usage unique ; le mot de passe choisi est journalisé sur le compte |
| `alembic_version` | la version du schéma, tenue par Alembic |
| `login_attempts` | les tentatives de connexion : un registre à part, qui ne se modifie pas |
| `auth_sessions` | sessions prolongées à chaque requête ; jetons secrets |

## La lecture

- **Route :** `GET /api/v1/history/{genre}/{id}`, une seule pour toutes les fiches (US-010). Les genres actuels sont `users`, `trainings`, `domains`, `subdomains`, `training_requests`, `training_sessions` et `participants`.
  - La route laisse passer tous les rôles qui lisent au moins un genre (`ANY_READER`) ; la BLL vérifie le genre demandé.
  - Les entrées sont triées par `id`.
- **Le nom de l'auteur** (`actor_name`, « Prénom Nom (badge) ») est lu dans `users` par une jointure de `DalAudit.history`. Il est donné à tout lecteur de l'historique (US-010, décision 4A).
- **`bll_history.py` :** `_READERS` dit, par genre de fiche, quels rôles voient son historique. **Chaque Epic qui ajoute une fiche avec un historique ajoute sa ligne.**
  - `_SEES_PERSONAL_DATA` (administrateur et coordonnateur) voit tout.
  - Pour les autres rôles, les champs `personal` de la table sont remplacés par « [masqué] ».
- **Aucune route n'écrit dans le journal :** un test le vérifie, en lisant les routes effectives (`tests/unit/api_routes.py` ; voir `ws-tech-01-accounts-and-access.md` § Droits pour le piège de FastAPI).
- **Frontend :** l'entité commune `entities/history` (US-010).
  - `describeEntry(entry, names)` traduit une entrée en phrase, table par table : comptes, rôles, formations, domaines, sous-domaines, modules, documents, demandes, sessions, horaires, inscriptions, participants.
  - `names` donne les noms connus de l'écran (formateurs, modules) ; un nom inconnu renvoie à « Détails ».
  - `HistoryPanel` affiche le panneau, sur la fiche d'un compte, d'une formation, d'un domaine ou d'un sous-domaine. Son `emptyText` dit pourquoi une fiche n'a aucune entrée.
- **Une liste chargée par une migration** (domaines et sous-domaines de départ) n'est pas au journal : la migration écrit en SQL, hors de la session.

## Les demandes de correction (Epic 5)

- **Table `correction_requests`** (migrations `5779c6cce0bb`, `77dca2a94236`) : `target_type` (`training`, `module`, `training_request`, `training_session`, `schedule_block`, `participant`, `enrollment`), `target_id`, `target_label` (**figé** à la demande), `subject_type` et `subject_id` (la fiche sous laquelle elle se range : un module sous sa formation, un horaire ou une inscription sous sa session), `kind`, `text`, `status`, `requested_by`, `requested_at`, `decided_by`, `decided_at`, `decision_reason`, `decision_note`.
- **Journalisée sous la fiche visée** ; `text`, `decision_reason` et `decision_note` sont déclarés **`personal`** : le mécanisme qui masque le NIF ou le téléphone garde le texte privé dans l'historique (lu en clair par le coordonnateur et l'administrateur), sans code de masquage à part.
- **`bll_correction.py` :** `REQUESTERS` (secrétaire, coordonnateur, chef de service, formateur), `ALL_READERS` (administrateur, coordonnateur), `DECIDERS` (administrateur). `_resolve` vérifie que la cible existe, en calcule le libellé et la fiche de rangement, et limite le formateur (pas de formation, de demande ni de participant ; ses modules ; ses sessions et leurs horaires et inscrits, par la même règle que « Mes sessions »). La décision est définitive ; une suppression d'une des cinq fiches ne se valide « corrigée » que si la fiche est déjà supprimée.
- **Routes :** `POST /correction-requests`, `GET /me/correction-requests`, `POST /correction-requests/{id}/cancel`, `GET /correction-requests?status=`, `POST /correction-requests/{id}/decision`, `GET /correction-requests/pending-count` (l'accueil ne l'appelle plus depuis US-032, qui compte les corrections en attente dans son tableau de bord), `POST /correction-requests/{id}/delete-and-validate`. `GET /me/sessions` donne l'identifiant des horaires et des inscriptions, pour les viser.
- **Frontend :** entité `correction` (`CorrectionButton`, `RecordDeletion`, `DeleteRecordButton`, `RestoreRecordButton`) ; tranche `pages/corrections` (« Mes demandes de correction », « Demandes de correction », « Fiches supprimées ») ; `pages/section` a rejoint `pages/home` pour rester à 20 tranches.

## Les fiches supprimées (Epic 5)

- **`SoftDeleted`** (`app/dal/database.py`) : `deleted_at`, `deleted_by`, `deletion_reason` sur `trainings`, `modules`, `training_requests`, `training_sessions`, `participants` (migration `26cff7658a04`, clés étrangères nommées `fk_<table>_deleted_by_users`).
- **Une seule règle de lecture :** chaque liste écarte `deleted_at IS NOT NULL` ; ce qui disparaît avec une fiche (modules, documents, horaires) est écarté **par sa fiche parente**, jamais marqué, et revient à la restauration. **Toute nouvelle lecture d'une de ces tables doit faire de même.**
- **`bll_visibility.py` :** `visible` renvoie `410` (« Cette fiche a été supprimée. », `DeletedRecordError`) à tout autre rôle que l'administrateur ; `not_deleted` refuse d'écrire sous une fiche supprimée.
- **`dal_deletion.py` / `bll_deletion.py` :** `blockers` (ce qui empêche ; seules les inscriptions **actives** bloquent un participant), `deleted_parent` (restaurer le parent d'abord), `mark` (supprimer ; avec `validates`, valide aussi la demande de correction **dans la même transaction**), `restore` (le motif reste dans `deletion_reason`, « Restaurée : … », que le journal garde), `list_deleted`. Depuis US-039, `mark` d'une demande marque aussi ses sessions vivantes (même instant, même auteur, même motif) et `restore` ramène celles dont `deleted_at` égale le sien ; une session née d'une demande vivante est bloquée.
- **Routes :** `GET /deleted-records`, `POST /deleted-records`, `POST /deleted-records/{type}/{id}/restore` (administrateur).
- **L'historique** : `describeDeletion` (frontend) raconte toute modification de `deleted_at`, quelle que soit la table.

