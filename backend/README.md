---
created: 2026-11-12T00:00:00Z
updated: 2026-12-11T16:09:02Z
---

# backend — API de l'application CUFDC

API FastAPI en couches `entities / dal / bll / api` (`project-docs/_ARCHITECTURE_EXPLAINED.md`, partie 1), sur PostgreSQL. Le produit est décrit dans `project-docs/PRD.md`, l'architecture dans `project-docs/SOLUTION_DESIGN.md` ; les règles pour les agents sont dans le `CLAUDE.md` et l'`AGENTS.md` de la racine.

## Commandes

Depuis `backend/`, avec [uv](https://docs.astral.sh/uv/) :

| Pour… | Commande |
|---|---|
| Installer les dépendances | `uv sync` |
| Appliquer les migrations | `uv run alembic upgrade head` |
| Lancer l'API (port 8000) | `uv run uvicorn app.main:app --reload` |
| Lancer les tests | `uv run pytest` |
| Créer une migration | `uv run alembic revision --autogenerate -m "description"` |

Les tests marqués `integration` ont besoin d'une vraie base PostgreSQL (`DATABASE_URL`) ; sans elle, ils sont ignorés. La façon la plus simple d'avoir une base en local est `docker compose up db` depuis la racine du dépôt.

## Variables d'environnement

Copiez `.env.example` en `.env`.

| Variable | Rôle | Défaut |
|---|---|---|
| `DATABASE_URL` | Adresse PostgreSQL (`postgresql://…`). **Obligatoire** : sans elle, l'API refuse de démarrer | — |
| `ENVIRONMENT` | `development`, `test` ou `production` | `development` |
| `LOG_LEVEL` | Niveau de journalisation | `INFO` |
| `PORT` | Port d'écoute dans le conteneur (fourni par Render) | `8000` |
| `APP_BASE_URL` | Adresse de l'interface ; les liens envoyés par email y mènent | `http://localhost:8080` |
| `SMTP_HOST`, `SMTP_PORT` | Serveur d'email | `localhost`, `1025` (Mailpit) |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | Identifiants SMTP (vides pour Mailpit). **Secret** | vides |
| `SMTP_STARTTLS` | Chiffrer la connexion (`true` pour Brevo) | `false` |
| `EMAIL_SENDER` | Expéditeur des emails | `CUFDC <no-reply@cfdc.local>` |
| `PASSWORD_LINK_HOURS` | Validité du lien pour choisir son mot de passe | `48` |
| `PASSWORD_RESET_MINUTES` | Validité du lien « mot de passe oublié » | `60` |
| `PASSWORD_RESET_COOLDOWN_MINUTES` | Délai minimal entre deux emails « mot de passe oublié » pour un même compte | `5` |
| `SESSION_IDLE_MINUTES` | Fermeture de la session après ce temps sans activité | `15` |
| `MAX_FAILED_LOGINS` | Échecs de connexion consécutifs avant blocage du compte | `5` |
| `SESSION_COOKIE_SECURE` | Le cookie de session ne voyage qu'en HTTPS. **Ne jamais mettre `false` sur un serveur** : seuls les tests automatiques, en http, le font | `true` |

## Points d'entrée

| Route | Rôle |
|---|---|
| `GET /api/v1/health` | Répond `{"status": "ok", "database": "reachable" \| "unreachable"}` |
| `POST /api/v1/users` | Crée un compte (administrateur, ou coordonnateur sans le rôle administrateur) et envoie le lien |
| `GET /api/v1/users` | Liste les comptes (administrateur, coordonnateur) |
| `GET /api/v1/users/by-badge/{numéro}` | Un compte, par son numéro de badge (administrateur, coordonnateur) ; 404 si inconnu |
| `PUT /api/v1/users/{id}/roles` | Change les rôles (administrateur) |
| `POST /api/v1/users/{id}/deactivate`, `/reactivate` | Désactive ou réactive un compte (administrateur) |
| `POST /api/v1/password/setup` | Choisit son mot de passe avec le jeton du lien, sans connexion ; après un lien « mot de passe oublié », ferme les sessions du compte et envoie l'email « mot de passe changé » |
| `POST /api/v1/password/forgot` | Mot de passe oublié : envoie un lien valable 1 heure à un compte actif ; répond toujours `202` et le même message |
| `GET /api/v1/history/{genre}/{id}` | L'historique d'une fiche, dans l'ordre, avec le nom de chaque auteur (`actor_name`). Genres : `users` (administrateur, coordonnateur), `trainings`, `domains`, `subdomains` (tous sauf le formateur) |
| `POST /api/v1/auth/login` | Connexion par numéro de badge et mot de passe ; pose le cookie de session `cfdc_session` |
| `POST /api/v1/auth/logout` | Ferme la session et efface le cookie |
| `GET /api/v1/auth/me` | La personne connectée |
| `POST /api/v1/users/{id}/unblock` | Débloque un compte (administrateur) |
| `GET /api/v1/domains` | Les domaines et leurs sous-domaines (tous sauf le formateur) |
| `POST /api/v1/domains`, `PUT /api/v1/domains/{id}` | Ajoute ou renomme un domaine (administrateur) |
| `POST /api/v1/domains/{id}/subdomains`, `PUT /api/v1/subdomains/{id}` | Ajoute ou renomme un sous-domaine (administrateur) |
| `GET /api/v1/trainings`, `GET /api/v1/trainings/{id}` | Le catalogue, trié par domaine, sous-domaine et intitulé (tous sauf le formateur) |
| `POST /api/v1/trainings` | Enregistre une formation (secrétaire, coordonnateur, chef de service, administrateur) |
| `PUT /api/v1/trainings/{id}` | Modifie une formation (administrateur) |
| `GET /api/v1/trainings/{id}/modules` | Les modules d'une formation, dans l'ordre d'ajout, avec leur formateur et sa situation (tous sauf le formateur) |
| `POST /api/v1/trainings/{id}/modules` | Ajoute un module, avec ou sans formateur (secrétaire, coordonnateur, chef de service, administrateur) |
| `POST /api/v1/modules/{id}/trainer` | Désigne le formateur d'un module « à désigner » (mêmes rôles) ; en changer un déjà désigné : administrateur |
| `PUT /api/v1/modules/{id}` | Modifie un module : titre, description, formateur (administrateur) |
| `GET /api/v1/trainers` | Les formateurs actifs, nom et badge seulement (secrétaire, coordonnateur, chef de service, administrateur) |
| `GET /api/v1/trainings/{id}/documents` | Les documents de cours d'une formation : en vigueur pour tous sauf le formateur ; versions remplacées en plus pour l'administrateur |
| `POST /api/v1/modules/{id}/documents` | Dépose un document (formulaire `file`) : PDF, Word, PowerPoint, 25 Mo au plus, contenu vérifié (formateur actuel du module, US-034) |
| `POST /api/v1/documents/{id}/replace` | Remplace un document en vigueur ; l'ancien reste, « remplacé » (le formateur actuel, auteur du document, US-034) |
| `GET /api/v1/documents/{id}/download` | Le fichier, sous son nom d'origine : formateur actuel du module, ou administrateur (seul à ouvrir une version remplacée) |
| `GET /api/v1/me/schedule-blocks` | Les horaires des 30 prochains jours de la personne connectée, formateur actuel du module, sessions échouées exclues (formateur) |
| `GET /api/v1/me/modules` | « Mes modules » : les modules dont la personne connectée est le formateur actuel, par formation, avec leurs documents en vigueur et, pour chacun, `is_mine` : il l'a déposé et peut le remplacer (formateur) |
| `GET /api/v1/training-requests?state=…`, `GET /api/v1/training-requests/{id}` | Les demandes de formation, de la plus récente à la plus ancienne, avec leur session et ses dates ; filtre `planned`, `finished`, `failed`, l'état de leur session (tous sauf le formateur) |
| `POST /api/v1/training-requests` | Enregistre une demande avec les dates de la formation, et crée sa session, où l'horaire type de la formation est recopié ; la réponse porte `schedule_copy` : horaires recopiés, jours non recopiés, chevauchements (secrétaire, coordonnateur, chef de service, administrateur ; US-039, US-036) |
| `PUT /api/v1/training-requests/{id}` | Ajuste une demande, sauf sa formation ; de nouvelles dates déplacent sa session et ses horaires (secrétaire, coordonnateur, administrateur ; formation terminée : administrateur) |
| `GET /api/v1/training-sessions`, `GET /api/v1/training-sessions/{id}` | Les sessions, à venir d'abord ; statut `planned`, `finished` (déduit) ou `failed`. Filtres du calendrier (US-017) et de la recherche (US-028) : `from` et `to` (les sessions qui touchent la période, même à cheval ; une borne seule laisse l'autre côté ouvert), `training_id`, `domain_id`, `status` (répétable). Chaque session porte `enrolled`, ses inscrits non retirés (tous sauf le formateur) |
| `GET /api/v1/trainings/{id}/sessions`, `GET /api/v1/training-requests/{id}/sessions` | Les sessions d'une formation, d'une demande |
| `POST /api/v1/training-sessions/{id}/fail` | Déclare une session échouée, avec un motif, jusqu'à la veille de son premier jour (coordonnateur, administrateur). Une session naît de sa demande ; ses dates suivent la demande (US-039) |
| `POST /api/v1/training-sessions/{id}/restore` | Remet une session échouée en « planifiée » (administrateur) |
| `GET /api/v1/training-sessions/{id}/schedule-blocks` | Les horaires d'une session, avec module et formateur actuel (tous sauf le formateur) |
| `POST /api/v1/training-sessions/{id}/schedule-blocks` | Ajoute un horaire, à l'heure ou à la demi-heure entre 7 h et 17 h ; renvoie l'horaire et les **avertissements** de chevauchement (coordonnateur, chef de service, administrateur ; ni session échouée ni supprimée) |
| `PUT /api/v1/schedule-blocks/{id}`, `DELETE /api/v1/schedule-blocks/{id}` | Déplace ou étire, retire un horaire (coordonnateur, chef de service, administrateur ; US-035) |
| `GET /api/v1/trainings/{id}/schedule-template` | L'horaire type d'une formation, par jour numéroté (tous sauf le formateur ; US-036) |
| `POST /api/v1/trainings/{id}/schedule-template` | Ajoute un horaire type : jour de 1 à 30, à l'heure ou à la demi-heure entre 7 h et 17 h, module de la formation (secrétaire, coordonnateur, chef de service, administrateur ; formation non supprimée) |
| `PUT /api/v1/schedule-template-blocks/{id}`, `DELETE /api/v1/schedule-template-blocks/{id}` | Déplace ou étire, retire un horaire type (mêmes rôles) |
| `GET /api/v1/training-sessions/export?format=xlsx\|pdf` | Exporte la liste des sessions, avec les filtres de `GET /api/v1/training-sessions` (US-029 ; tous sauf le formateur) |
| `GET /api/v1/training-sessions/{id}/enrollments/export?format=xlsx\|pdf` | Exporte les inscrits actifs d'une session ; NIF, CIN et téléphone seulement pour le coordonnateur et l'administrateur ; pas une session supprimée (tous sauf le formateur) |
| `GET /api/v1/participants/{id}/export?format=xlsx\|pdf` | Exporte l'historique de formation d'un participant, mêmes règles (tous sauf le formateur) |
| `GET /api/v1/training-sessions/{id}/enrollments` | Les inscriptions d'une session, retirées comprises (`withdrawn_at`) ; NIF, CIN et téléphone nuls sauf pour le coordonnateur et l'administrateur (tous sauf le formateur) |
| `POST /api/v1/training-sessions/{id}/enrollments` | Inscrit une personne connue (`participant_id`) ou une nouvelle fiche (`participant`, avec `phone_country`) ; session terminée : administrateur ; réinscrire un retiré : administrateur (secrétaire, coordonnateur, chef de service, administrateur) |
| `POST /api/v1/enrollments/{id}/withdraw` | Retire un absent, avec un motif (mêmes rôles) |
| `POST /api/v1/participants/lookup` | Retrouve une personne par `nif` ou `cin`, envoyé dans le corps, jamais dans l'adresse (mêmes rôles) |
| `GET /api/v1/participants?q=&offset=` | 50 participants par nom, avec leur nombre de sessions, et `has_more` ; `q` filtre le nom (2 lettres au moins) ou, s'il compte 10 chiffres, cherche un NIF ou un CIN ; numéros masqués selon le rôle (tous sauf le formateur) |
| `GET /api/v1/participants/{id}` | La fiche, qui l'a enregistrée, et ses sessions (inscriptions actives), les plus récentes d'abord (tous sauf le formateur) |
| `PUT /api/v1/participants/{id}` | Corrige la fiche, avec les règles de l'inscription (administrateur) |
| `GET /api/v1/me/sessions` | Les sessions non échouées où le formateur connecté a un créneau d'un module dont il est le formateur actuel : à venir ou en cours, puis terminées depuis 30 jours ; ses créneaux, et des inscrits le prénom et le nom seulement (formateur) |
| `POST /api/v1/correction-requests` | Demande une correction : `target_type` (`training`, `module`, `training_request`, `training_session`, `schedule_block`, `participant`, `enrollment`), `target_id`, `kind` (`modification`, `deletion`), `text` (2 000) ; le formateur ne vise que ses modules et ses sessions (secrétaire, coordonnateur, chef de service, formateur) |
| `GET /api/v1/me/correction-requests` | Les demandes de la personne connectée, les plus récentes d'abord (mêmes rôles) |
| `POST /api/v1/correction-requests/{id}/cancel` | L'auteur annule sa demande en attente (mêmes rôles) |
| `GET /api/v1/correction-requests?status=` | Toutes les demandes : `pending` (les plus anciennes d'abord), `corrected`, `refused`, `cancelled`, ou toutes (les plus récentes d'abord) (administrateur, coordonnateur) |
| `POST /api/v1/correction-requests/{id}/decision` | `status` `corrected` (avec `note` facultative) ou `refused` (avec `reason` obligatoire) ; seulement une demande en attente ; une demande de suppression ne se valide pas avant US-023 (administrateur) |
| `GET /api/v1/correction-requests/pending-count` | Le nombre de demandes en attente, pour l'accueil (administrateur) |
| `POST /api/v1/correction-requests/{id}/delete-and-validate` | Supprime la fiche visée (`reason`) et valide la demande (`note` facultative), dans une seule transaction (administrateur) |
| `GET /api/v1/deleted-records` | Les fiches supprimées, les plus récentes d'abord (administrateur) |
| `POST /api/v1/deleted-records` | Supprime une fiche : `target_type` (`training`, `module`, `training_request`, `training_session`, `participant`), `target_id`, `reason` ; refusé si quelque chose en dépend (administrateur) |
| `POST /api/v1/deleted-records/{type}/{id}/restore` | Restaure une fiche (`reason`), après sa fiche parente (administrateur) |
| `GET /api/v1/participants/search?q=` | Jusqu'à 10 personnes dont le nom ou le prénom contient `q` (2 lettres au moins, sans accents ni majuscules) (mêmes rôles) |
| `GET /api/v1/overview/export?format=xlsx\|pdf&from=&to=` | Exporte le bilan de la période : les chiffres, la répartition par domaine, puis les demandes en attente et les sessions à venir du jour (US-030 ; mêmes rôles que la vue d'ensemble) |
| `GET /api/v1/overview?from=&to=` | La vue d'ensemble de la période (le mois en cours par défaut) : sessions tenues, personnes formées (distinctes), inscriptions, demandes reçues, par domaine et interne / externe ; les demandes en attente et les sessions en cours ou des 30 prochains jours (coordonnateur, chef de service, administrateur, direction) |
| `GET /docs` | Documentation interactive de l'API |

Sans cookie de session, les routes protégées répondent `401 Vous n'êtes pas connecté.` ; avec une session expirée ou fermée, `401 Votre session a expiré, reconnectez-vous.`

## Comptes : les commandes

Un compte se crée sans mot de passe ; la personne reçoit par email un lien, valable 48 heures, pour choisir le sien. En attendant l'écran des comptes (US-009), deux commandes créent aussi les comptes (l'écran « Comptes » de US-009 le fait depuis le navigateur) :

```bash
uv run python -m app.cli create-admin --badge B01-01 --first-name Jean --last-name Paul --email jean.paul@example.test
```

```bash
uv run python -m app.cli create-user --badge B07-42 --first-name Marie --last-name Joseph --email marie@example.test --role secretary --role trainer
```

- `create-admin` crée le **premier** administrateur et refuse de servir une seconde fois.
- `unblock-user --badge B07-42` débloque un compte bloqué après 5 échecs de connexion. L'écran « Comptes » (US-009) le fait aussi.
- `create-user` accepte un ou plusieurs `--role` parmi `secretary`, `coordinator`, `service_head`, `trainer`, `it_admin`, `direction`.
- **Tous les badges ont la forme `B00-00`** (la lettre B, deux chiffres, un tiret, deux chiffres). `rename-badges` passe à cette forme les badges qui n'y sont pas, une fois par base : par défaut seule la lettre devient B (`A09-09` → `B09-09`) ; chaque changement est journalisé et le titulaire reçoit l'email « CUFDC — Votre numéro de badge a changé » ; son mot de passe et ses sessions ne changent pas.
  - **Tout ou rien :** si deux comptes devaient finir avec le même badge (`D01-01` et `S01-01` → `B01-01`), rien ne change et la commande les liste ; choisissez alors le badge de l'un d'eux avec `--map ANCIEN=NOUVEAU` (répétable), puis relancez.
  - Un email qui ne part pas n'annule rien : la commande le signale (« email NON envoyé, prévenez la personne »).

```bash
uv run python -m app.cli rename-badges --map S01-01=B01-11
```

**Sur le serveur de test**, le plan gratuit de Render n'a pas de terminal : lancez la commande **depuis votre poste**, avec l'adresse de la base Neon et les réglages Brevo, pour que l'email parte vraiment et que le lien mène au serveur de test :

```bash
DATABASE_URL='postgresql://…neon.tech/…' APP_BASE_URL=https://cfdc-frontend.onrender.com SMTP_HOST=smtp-relay.brevo.com SMTP_PORT=587 SMTP_STARTTLS=true SMTP_USERNAME='…' SMTP_PASSWORD='…' EMAIL_SENDER='CUFDC <adresse vérifiée>' uv run python -m app.cli create-admin --badge B01-01 --first-name Jean --last-name Paul --email jean.paul@example.test
```

Le serveur de test ne reçoit **que des données fictives** ; utilisez des adresses email que vous lisez vous-même.

## Journal des modifications

Chaque création, modification et suppression d'une ligne s'inscrit dans la table `audit_log` (US-003), **dans la même transaction** : auteur, heure, fiche, action, valeurs avant et après.

- **Une nouvelle table doit choisir** : soit `__audit__ = AuditPolicy(...)` sur son modèle (`app/dal/dal_audit.py`), avec ses champs `secret` (jamais recopiés) et `personal` (masqués à la lecture) ; soit une ligne dans `EXEMPT_TABLES`, avec la raison. Sinon, `tests/unit/test_audit_coverage.py` échoue.
- **Toute écriture déclare son auteur** avec `acting_as(...)`, dans la BLL. Sans auteur, l'enregistrement est refusé (`MissingAuditActorError`).
- **Les modifications « en bloc »** (`update(...)`, `delete(...)` de SQLAlchemy) ne sont **pas** vues par le journal : modifiez les objets un par un.
- **La base refuse** de modifier, supprimer ou vider `audit_log`, même en SQL à la main (déclencheur PostgreSQL).
- **Une fiche qui a un historique à l'écran** ajoute son genre à `_READERS` (`app/bll/bll_history.py`), avec les rôles qui la voient ; la route `GET /history/{genre}/{id}` la sert sans autre changement.
- **Une clé étrangère donnée par un objet** (`UserRoleModel(user=…)`, `CourseDocumentModel(module=…)`) est recopiée dans sa colonne avant la photo du journal (`_fill_foreign_keys`) : sans cela, l'entrée de création garderait une clé vide (constaté sur US-012).
- **Une liste chargée par une migration** (la liste de départ des domaines, US-010) n'est pas au journal : la migration écrit en SQL, hors de la session de l'application.

## Connexion

- Chaque tentative est notée dans `login_attempts` (numéro de badge saisi, compte, réussite, motif), **jamais avec le mot de passe**.
- Au **5e échec consécutif**, le compte est bloqué ; le journal l'inscrit avec l'auteur « Blocage automatique (5 échecs) ». Une connexion réussie ou un déblocage remettent le compte à zéro.
- Un numéro de badge inconnu et un mauvais mot de passe donnent le même message, « Numéro de badge ou mot de passe incorrect. », et le même temps de réponse. Un compte bloqué ou désactivé n'est signalé comme tel qu'à qui a donné le bon mot de passe.
- Les sessions (`auth_sessions`) ne gardent que l'empreinte du jeton ; désactiver ou bloquer un compte ferme ses sessions dans la même transaction.

## Droits : protéger une nouvelle route

Chaque route de l'API est **soit publique, soit protégée** (US-007) ; `tests/unit/test_route_permissions.py` échoue sinon.

- **Protégée** : l'acteur vient de `require_roles(...)`, qui refuse les autres rôles en `403 Votre rôle ne permet pas cette action.` avant tout traitement :
  ```python
  actor: EntActor = Depends(require_roles(Role.IT_ADMIN, Role.COORDINATOR))
  ```
  `require_roles(*ANY_ROLE)` : il suffit d'être connecté.
- **Publique**, exprès : `dependencies=[Depends(public_route)]` sur le décorateur, et la route ajoutée à `PUBLIC` dans le test.
- **Les règles plus fines** (le coordonnateur ne crée pas d'administrateur, le dernier administrateur est protégé) restent dans la BLL.

## Documents de cours

- Les fichiers sont rangés dans `DOCUMENTS_DIR` (le volume `documents` dans Docker Compose ; `./documents` en local, ignoré par Git), sous un **nom aléatoire** ; le nom d'origine est dans la base.
- Un fichier est écrit dans un fichier temporaire, mis à sa place, puis sa fiche est enregistrée ; si la fiche échoue, le fichier est effacé.
- Le contenu est vérifié selon l'extension : `%PDF` ; archive ZIP avec `word/` ou `ppt/` ; en-tête OLE2 pour `.doc` et `.ppt` (sans distinguer Word et PowerPoint).
- Nginx accepte 26 Mo (`client_max_body_size`) et répond en français au-delà ; le backend vérifie les 25 Mo.
- Sur le serveur de test (Render gratuit), le dossier se vide à chaque redémarrage : la fiche reste, et le téléchargement répond « Le fichier de ce document est introuvable sur le serveur. ».
