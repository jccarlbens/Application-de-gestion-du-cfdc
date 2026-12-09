---
created: 2026-11-30T00:00:00Z
updated: 2026-12-09T16:35:14Z
---

# WS-03 — Demandes et planification : implémentation

**Répond à :** comment les demandes, les sessions, les créneaux et le calendrier sont-ils construits, et qu'est-ce qui ne doit pas être « corrigé » par erreur ?
**Construit par :** Epic 3 (US-014 à US-017).
**Comportement :** `functional-specs/ws-func-03-requests-and-planning.md`. **Journal :** `ws-tech-05-traceability.md`.

## Données

| Table | Contenu | Journal |
|---|---|---|
| `training_requests` | `requesting_service` (150), `is_external`, `received_on` (date), `training_id`, `expected_participants`, `desired_period` (100), `comment` (2 000), `closed_by`, `closed_at` (UTC), `close_reason` (2 000), `recorded_by`, `created_at` ; plus de `status` ni de décision depuis US-033 | journalisée, sujet `training_requests` |
| `training_sessions` | `training_id`, `request_id` (nullable), `label` (100), `starts_on`, `ends_on` (dates), `status` (`planned`, `cancelled`), `cancel_reason`, `planned_by`, `created_at` | journalisée, sujet `training_sessions` |
| `session_slots` | `session_id`, `day` (date), `starts_at`, `ends_at` (heures), `module_id` (nullable), `added_by`, `created_at` | journalisée **sous sa session** |

**Migrations :** `b7595d03451e` (demandes), `5fc32d3d2405` (sessions), `60436f85eb0e` (créneaux). Chacune a été vérifiée dans les deux sens.
- **`a3c9d2e7f033` (US-033)** retire `status`, `decided_by`, `decided_at`, `decision_reason` et l'index `ix_training_requests_status`, et ajoute les colonnes du classement. Elle **convertit** : une demande refusée devient classée sans suite (auteur, date, motif de la décision) ; elle **écrit elle-même** au journal (`actor_label` « Conversion des données (US-033) »), une entrée par demande validée ou refusée, puisqu'une migration ne passe pas par `acting_as`. Son retour arrière est approché : classée → `refused`, le reste → `pending`.

- **Les noms évitent les homonymes :** `training_requests`, pas `requests` (les demandes de correction sont `correction_requests`, Epic 5) ; `training_sessions`, pas `sessions` (`auth_sessions` existe depuis US-004).
- **Dates et heures prévues sans fuseau** (`Date`, `Time`), dans le calendrier de l'AAN ; les traces (`closed_at`, `created_at`) restent en UTC. Règle : `SOLUTION_DESIGN.md` §6.
- **L'état d'une demande se calcule** (US-033), comme « Terminée » pour une session : `dal_training_request.request_state()` est une expression SQL `CASE`, utilisée par la liste (filtre `?state=`), la fiche, la vue d'ensemble (`dal_overview`) et l'accueil (`dal_dashboard`) :
  - `planned` s'il existe une session non supprimée et non annulée ;
  - sinon `closed` si `closed_at` est rempli, ou s'il existe des sessions non supprimées (toutes annulées : « échouées » jusqu'à US-038) ;
  - sinon `received`.

  `RequestState` (`ent_training_request.py`) porte les trois valeurs. L'import de `TrainingSessionModel` est fait **dans** `request_state()`, pour éviter l'import circulaire entre les deux DAL.
- **Le classement vit sur la demande** (`closed_by`, `closed_at`, `close_reason`), en plus du journal : la liste l'affiche sans lire le journal.
- **« Terminée » n'est jamais stocké.** `EntTrainingSession.display_status(today)` le calcule à chaque lecture : `ends_on < today` et non annulée. **Ne pas ajouter de statut `finished` en base** : il faudrait le mettre à jour chaque nuit.
- **L'ordre** suit `created_at`, rempli par `clock_timestamp()` (même raison que les modules : `ws-tech-02-trainings-and-modules.md`).

## « Aujourd'hui »

- **`local_today()`** (`bll_training_request.py`) donne la date du jour dans le fuseau `LOCAL_TIMEZONE` (`America/Port-au-Prince` par défaut, `app/core/config.py`). Il sert à la date de réception (pas dans le futur), au statut « terminée » et aux prochains créneaux.
  - À 21 h à Port-au-Prince, il est déjà demain en UTC : sans cela, une demande reçue le jour même était refusée.
  - **`tzdata`** est une dépendance : l'image Docker allégée n'a pas toujours la base des fuseaux.
- **L'interface** calcule la même date (`localToday`, `entities/training-request`), avec `Intl.DateTimeFormat` et le même fuseau.

## Règles (BLL)

- **`bll_training_request.py` :**
  - **constantes :** `READERS` (tous sauf le formateur), `RECORDERS` (secrétaire, coordonnateur, chef de service, administrateur), `ADJUSTERS` (secrétaire, coordonnateur, administrateur), `CLOSERS` (coordonnateur, administrateur) ;
  - **classer sans suite** (`close`) : refusé pour une demande supprimée, planifiée ou déjà classée ; motif obligatoire, 2 000 caractères au plus ;
  - **ajuster** ne change plus la formation d'une demande `planned` ;
  - **`bll_training_session.plan`** accepte toute demande non supprimée, et appelle `dal_training_request.reopen` (sous le même `acting_as`) si elle était classée : l'effacement du classement est journalisé.
- **`bll_training_session.py` :**
  - `PLANNERS` (coordonnateur, administrateur) ;
  - **planifier depuis une demande :** demande `approved` seulement, et la formation est celle de la demande (refus si l'écran en envoie une autre) ;
  - **reporter :** refusé pour une session annulée ; pour une session terminée, réservé à l'administrateur (`403`) ;
  - **remettre en « planifiée »** passe par une route à part (`/restore`), réservée à l'administrateur, plutôt que par un champ modifiable : l'historique peut ainsi dire « annulation corrigée » ;
  - **lister :** `list(actor, period, domain_id, statuses)`. Le filtre sur le statut s'applique **après** le calcul de « terminée », dans la BLL.
- **`bll_session_slot.py` :**
  - `ARRANGERS` (coordonnateur, chef de service, administrateur) ajoutent ; l'administrateur seul modifie (`update`) ou retire (`remove`) ;
  - **heures :** au quart d'heure (`STEP_MINUTES`), entre 6 h et 22 h, la fin après le début ; **répéter :** jusqu'à `until`, `weekdays_only` en option, `MAX_DAYS` (366) au plus ;
  - **avertissements :** `DalSessionSlot.conflicts` cherche, avec le formateur **actuel** du module, les créneaux qui chevauchent dans les sessions non annulées, et les créneaux qui se chevauchent dans la même session. Ils reviennent avec la réponse (`warnings`) ; rien n'est refusé ;
  - **`my_upcoming(actor)`** : les créneaux des `UPCOMING_DAYS` (30) prochains jours dont l'acteur est le formateur actuel, sessions annulées exclues. Il lit l'identifiant **de la session de connexion**, jamais un identifiant envoyé par l'écran.

## Report d'une session et ses créneaux

- **`DalTrainingSession.reschedule`** décale les créneaux du même nombre de jours que le début, **dans la même transaction** que les nouvelles dates. C'est pourquoi `SessionSlotModel` vit dans `dal_training_session.py`.
- La BLL vérifie d'abord qu'aucun créneau décalé ne tombe après la nouvelle date de fin, et refuse le report sinon, en nommant le créneau.

## Le journal et les créneaux

- **Le journal sait écrire une heure** (`time`) : `dal_audit._json` la convertit (bogue trouvé sur US-016, qui empêchait tout créneau de s'enregistrer).
- **Des créneaux ajoutés ou décalés ensemble s'enregistrent un par un**, dans l'ordre des dates (`add_many` fait un `flush` par créneau). Sinon le journal, qui trie par identifiant au sein d'un même enregistrement, les racontait dans le désordre. Un test d'intégration le vérifie.

## Routes (`/api/v1`)

| Route | Accès (route) | Règle fine (BLL) |
|---|---|---|
| `GET /training-requests?state=…`, `GET /training-requests/{id}` | tous sauf formateur | `state` : `received`, `planned`, `closed` |
| `POST /training-requests` | secrétaire, coordonnateur, chef de service, administrateur | naît `received` |
| `PUT /training-requests/{id}` | secrétaire, coordonnateur, administrateur | pas la formation d'une demande planifiée |
| `POST /training-requests/{id}/close` | coordonnateur, administrateur | ni planifiée, ni déjà classée ; motif |
| `GET /training-sessions?from=&to=&domain_id=&status=` | tous sauf formateur | `from` et `to` : les sessions qui **touchent** la période ; `status` répétable, statut déduit |
| `GET /training-sessions/{id}`, `GET /trainings/{id}/sessions`, `GET /training-requests/{id}/sessions` | tous sauf formateur | |
| `POST /training-sessions` | coordonnateur, administrateur | demande non supprimée ; formation de la demande ; lève un classement |
| `PUT /training-sessions/{id}/dates`, `POST /training-sessions/{id}/cancel` | coordonnateur, administrateur | session terminée : administrateur ; motif obligatoire |
| `POST /training-sessions/{id}/restore` | administrateur | |
| `GET /training-sessions/{id}/slots` | tous sauf formateur | avec module et formateur actuel |
| `POST /training-sessions/{id}/slots` | coordonnateur, chef de service, administrateur | pas de session annulée ; renvoie `warnings` |
| `PUT /session-slots/{id}`, `DELETE /session-slots/{id}` | administrateur | |
| `GET /me/slots` | formateur | les siens, 30 jours |

**Le filtre par domaine** remonte de la formation au domaine par le sous-domaine (jointure de `SubdomainModel` et `DomainModel` dans la DAL) ; la session renvoie aussi `domain_id` et `domain_name`.

## Historique

- Les genres `training_requests` et `training_sessions` sont dans `bll_history._READERS` (tous sauf le formateur). Les créneaux n'ont pas de genre à eux : ils s'inscrivent sous leur session.
- **À l'écran :** `entities/history/lib/describeEntry.ts` écrit les phrases des trois tables (« Demande classée sans suite : … », « Classement sans suite levé (session planifiée) », « Session reportée : … », « Créneau décalé au … »).

## Frontend

- **Entités :**
  - `entities/training-request` : appels (`closeTrainingRequest`), états (`STATE_LABELS`, `RequestStateBadge`), `RequestFields`, `localToday` ;
  - `entities/training-session` :
    - sessions : appels, `formatPeriod`, `SessionList`, `SessionStatusBadge` ;
    - créneaux (`model/slot.ts`) : `formatTime`, `formatDayLong`, `slotsByDay`, `QUARTER_HOURS` ;
    - calendrier (`model/calendar.ts`) : `monthGrid` (semaines du lundi au dimanche), `shiftMonth`, `parseMonth`, `sessionsOn`, `statusesFor`, `MAX_PER_DAY` ;
  - `entities/viewer` : `canAdjustRequest`, `canDecideRequest`, `canPlanSession`, `canArrangeHours`.
- **Pages :** `requests`, `request-new`, `request` (avec ses sessions), `sessions` (le calendrier), `session-new`, `session` (avec `HoursSection`) ; la fiche d'une formation (`training`) liste ses sessions ; `my-modules` (devenu `trainer-space` à US-020) montre les prochains créneaux.
- **Le calendrier** demande les sessions de **toute la grille**, jours des mois voisins compris, et garde le mois dans l'adresse (`?mois=AAAA-MM`). Sur téléphone, la grille est masquée par CSS (`md:`) au profit de la liste du mois.
- **`shared/api.apiDelete`** sert au retrait d'un créneau.
- **Majuscule d'un jour :** `first-letter:uppercase`, pas `capitalize` (qui écrivait « Mercredi 9 Décembre »). Elle ne s'applique qu'à un élément en bloc.

## Tests

À la clôture : 469 au backend (unitaires, et intégration sur PostgreSQL, sur la base locale et sur une base vide migrée de zéro) et 179 au frontend.
- **Les tests du calendrier fixent la date** (`vi.useFakeTimers({ toFake: ['Date'] })`) : seule la date est simulée, pour ne pas bloquer TanStack Query ni `userEvent`.
- **L'aide `tests/unit/files.py`** fabrique ses ZIP avec une date fixe : avec l'heure courante, deux fichiers fabriqués à une seconde d'écart différaient, et un test de US-012 échouait de temps en temps.
