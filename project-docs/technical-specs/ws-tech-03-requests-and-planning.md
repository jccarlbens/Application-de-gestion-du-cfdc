---
created: 2026-11-30T00:00:00Z
updated: 2026-12-11T16:44:08Z
---

# WS-03 — Demandes et planification : implémentation

**Répond à :** comment les demandes, les sessions, les horaires et le calendrier sont-ils construits, et qu'est-ce qui ne doit pas être « corrigé » par erreur ?
**Construit par :** Epic 3 (US-014 à US-017).
**Comportement :** `functional-specs/ws-func-03-requests-and-planning.md`. **Journal :** `ws-tech-05-traceability.md`.

## Données

| Table | Contenu | Journal |
|---|---|---|
| `training_requests` | `requesting_service` (150), `is_external`, `received_on` (date), `training_id`, `expected_participants`, `comment` (2 000), `recorded_by`, `created_at` ; plus de `status` ni de décision depuis US-033, plus de `desired_period` ni de classement (`closed_*`) depuis US-039 | journalisée, sujet `training_requests` |
| `training_sessions` | `training_id`, `request_id` (nullable pour les sessions d'avant US-039, toujours rempli depuis), `label` (100, plus saisi), `starts_on`, `ends_on` (dates), `status` (`planned`, `failed` ; `cancelled` avant US-038), `failure_reason` (`cancel_reason` avant US-038), `planned_by`, `created_at` | journalisée, sujet `training_sessions` |
| `schedule_blocks` (`session_slots` avant US-035) | `session_id`, `day` (date), `starts_at`, `ends_at` (heures), `module_id` (nullable), `added_by`, `created_at` | journalisée **sous sa session** |

**Migrations :** `b7595d03451e` (demandes), `5fc32d3d2405` (sessions), `60436f85eb0e` (créneaux), `d7a3c6e2b035` (US-035 : `session_slots` devient `schedule_blocks`, avec ses index et contraintes ; la cible `schedule_block` des demandes de correction devient `schedule_block`, une entrée de journal « Conversion des données (US-035) » par demande convertie). Chacune a été vérifiée dans les deux sens.
- **`a3c9d2e7f033` (US-033)** retire `status`, `decided_by`, `decided_at`, `decision_reason` et l'index `ix_training_requests_status`, et ajoute les colonnes du classement. Elle **convertit** : une demande refusée devient classée sans suite (auteur, date, motif de la décision) ; elle **écrit elle-même** au journal (`actor_label` « Conversion des données (US-033) »), une entrée par demande validée ou refusée, puisqu'une migration ne passe pas par `acting_as`. Son retour arrière est approché : classée → `refused`, le reste → `pending`.
- **`b4d8e1f2a039` (US-039)** donne à chaque demande non supprimée **sans aucune session** une session d'un jour, à sa date de réception, « planifiée », `planned_by` = qui l'a enregistrée ; elle écrit l'entrée `create` au journal (`actor_label` « Conversion des données (US-039) », sujet `training_sessions`). Puis elle retire `desired_period`, `closed_by` (et sa clé étrangère), `closed_at` et `close_reason`. Son retour arrière remet les colonnes, vides, et garde les sessions créées. Vérifiée avec des données (une demande sans session, une avec, une supprimée, une classée) et dans les deux sens.

- **Les noms évitent les homonymes :** `training_requests`, pas `requests` (les demandes de correction sont `correction_requests`, Epic 5) ; `training_sessions`, pas `sessions` (`auth_sessions` existe depuis US-004).
- **Dates et heures prévues sans fuseau** (`Date`, `Time`), dans le calendrier de l'AAN ; les traces (`created_at`) restent en UTC. Règle : `SOLUTION_DESIGN.md` §6.
- **Une demande lit sa session** (US-039) par une sous-requête `LATERAL` (`dal_training_request._main_session()`) : la première session non supprimée, par `created_at` ; elle apporte `session_id`, `starts_on`, `ends_on` et le statut. L'import de `TrainingSessionModel` est fait **dans** les fonctions, pour éviter l'import circulaire entre les deux DAL.
- **L'état d'une demande est celui de sa session**, calculé dans l'entité (`EntTrainingRequest.state(today)`) : `failed`, `finished` si `ends_on < today`, sinon `planned` ; `None` pour une demande supprimée sans session vivante. Le filtre `?state=` s'applique dans la BLL, puisque « terminée » dépend d'aujourd'hui. `RequestState` porte les trois valeurs.
- **Créer une demande crée sa session dans la même transaction** (`DalTrainingRequest.create(data, starts_on, ends_on, recorded_by, blocks)` : la demande, un `flush`, la session, puis ses horaires).
- **La recopie de l'horaire type (US-036)** : `BllTrainingRequest.create_with_copy` lit l'horaire type de la formation (`DalScheduleTemplate.list`), le place avec `place_template` (le jour N sur le N-ième jour de `working_days`, du lundi au vendredi ; les jours qui ne tiennent pas sont rendus à part), le passe à `DalTrainingRequest.create` sous le même auteur de journal (les horaires sont journalisés sous la session), puis cherche les chevauchements de chaque horaire recopié avec `DalScheduleBlock.conflicts` et ne garde que ceux d'**autres** sessions. La route de création renvoie `schedule_copy` (`copied`, `skipped_days`, `warnings`) ; `create` (sans recopie rendue) reste pour les tests et les données fictives. **L'ajuster** passe les nouvelles dates à `dal_training_session.move_session`, qui déplace la session et décale ses horaires, dans la transaction de la mise à jour.
- **« Terminée » n'est jamais stocké.** `EntTrainingSession.display_status(today)` le calcule à chaque lecture : `ends_on < today` et non échouée. **Ne pas ajouter de statut `finished` en base** : il faudrait le mettre à jour chaque nuit.
- **L'ordre** suit `created_at`, rempli par `clock_timestamp()` (même raison que les modules : `ws-tech-02-trainings-and-modules.md`).

## « Aujourd'hui »

- **`local_today()`** (`bll_training_request.py`) donne la date du jour dans le fuseau `LOCAL_TIMEZONE` (`America/Port-au-Prince` par défaut, `app/core/config.py`). Il sert à la date de réception (pas dans le futur), au statut « terminée » et aux prochains horaires.
  - À 21 h à Port-au-Prince, il est déjà demain en UTC : sans cela, une demande reçue le jour même était refusée.
  - **`tzdata`** est une dépendance : l'image Docker allégée n'a pas toujours la base des fuseaux.
- **L'interface** calcule la même date (`localToday`, `entities/training-request`), avec `Intl.DateTimeFormat` et le même fuseau.

## Règles (BLL)

- **`bll_training_request.py` :**
  - **constantes :** `READERS` (tous sauf le formateur), `RECORDERS` (secrétaire, coordonnateur, chef de service, administrateur), `ADJUSTERS` (secrétaire, coordonnateur, administrateur) ;
  - **dates** (`_dates`) : obligatoires, la fin pas avant le début ;
  - **ajuster** ne change plus la formation d'une demande qui a sa session ; de nouvelles dates passent par `_check_move` : session échouée refusée, formation terminée réservée à l'administrateur (`403`), et aucun horaire décalé (du même nombre de jours que le début, lus par `DalScheduleBlock`) ne doit tomber après la nouvelle fin.
- **`bll_training_session.py` :**
  - `PLANNERS` (coordonnateur, administrateur) déclarent l'échec (`fail`), refusé dès que `starts_on <= today`, administrateur compris (US-038) ; **plus de `plan` ni de `reschedule`** (US-039) : une session naît de sa demande, et ses dates suivent la demande ;
  - **remettre en « planifiée »** passe par une route à part (`/restore`), réservée à l'administrateur, plutôt que par un champ modifiable : l'historique peut ainsi dire « échec corrigé » ;
  - **lister :** `list(actor, period, domain_id, statuses)`. Le filtre sur le statut s'applique **après** le calcul de « terminée », dans la BLL.
- **`bll_schedule_block.py`** (`bll_session_slot.py` avant US-035) :
  - `ARRANGERS` (coordonnateur, chef de service, administrateur) ajoutent (`add`), déplacent ou étirent (`update`) et retirent (`remove`), à tout moment ; `_open_session` refuse une session échouée ou supprimée (US-035) ;
  - **heures :** `_check_hours` exige l'heure ou la demi-heure (`STEP_MINUTES` = 30) entre `EARLIEST` (7 h) et `LATEST` (17 h), la fin après le début ; message `OFF_GRID`. Plus de répétition (`until`, `weekdays_only` retirés à US-035 : la grille les remplace) ;
  - **avertissements :** `DalScheduleBlock.conflicts` cherche, avec le formateur **actuel** du module, les horaires qui chevauchent dans les sessions non échouées, et ceux qui se chevauchent dans la même session (l'horaire déplacé s'exclut lui-même). Ils reviennent avec la réponse (`warnings`) ; rien n'est refusé ;
  - **`my_upcoming(actor)`** : les horaires des `UPCOMING_DAYS` (30) prochains jours dont l'acteur est le formateur actuel, sessions échouées exclues. Il lit l'identifiant **de la session de connexion**, jamais un identifiant envoyé par l'écran.

## Les dates d'une session et ses horaires

- **`move_session(session, session_id, starts_on, ends_on)`** (`dal_training_session.py`) décale les horaires du même nombre de jours que le début, **dans la transaction de l'appelant** (l'ajustement de la demande). C'est pourquoi `ScheduleBlockModel` vit dans `dal_training_session.py`.
- La BLL des demandes vérifie d'abord qu'aucun horaire décalé ne tombe après la nouvelle date de fin, et refuse sinon, en nommant l'horaire.

## Supprimer une demande (US-039, décision 4)

- `dal_deletion` : une demande se supprime si **sa session n'a pas d'inscrit** actif ; la marquer marque aussi ses sessions vivantes, avec le même horodatage, auteur et motif ; la restaurer restaure les sessions dont `deleted_at` est **égal** au sien (donc celles qu'elle a emportées, pas une supprimée avant).
- Une session dont la demande est vivante ne se supprime pas seule : « elle naît d'une demande de formation, supprimez plutôt la demande ».

## Le journal et les horaires

- **Le journal sait écrire une heure** (`time`) : `dal_audit._json` la convertit (bogue trouvé sur US-016, qui empêchait tout horaire de s'enregistrer).
- **Des horaires ajoutés ou décalés ensemble s'enregistrent un par un**, dans l'ordre des dates (`add_many` faisait un `flush` par créneau, avant que US-035 ne retire la répétition). Sinon le journal, qui trie par identifiant au sein d'un même enregistrement, les racontait dans le désordre. Un test d'intégration le vérifie.

## Routes (`/api/v1`)

| Route | Accès (route) | Règle fine (BLL) |
|---|---|---|
| `GET /training-requests?state=…`, `GET /training-requests/{id}` | tous sauf formateur | `state` : `planned`, `finished`, `failed` ; la réponse porte `session_id`, `starts_on`, `ends_on`, `state` |
| `POST /training-requests` | secrétaire, coordonnateur, chef de service, administrateur | `starts_on` et `ends_on` obligatoires ; crée la session et y recopie l'horaire type (US-036) ; renvoie `schedule_copy` |
| `PUT /training-requests/{id}` | secrétaire, coordonnateur, administrateur | formation figée ; dates : limites ci-dessus |
| `GET /training-sessions?from=&to=&domain_id=&status=` | tous sauf formateur | `from` et `to` : les sessions qui **touchent** la période ; `status` répétable, statut déduit |
| `GET /training-sessions/{id}`, `GET /trainings/{id}/sessions`, `GET /training-requests/{id}/sessions` | tous sauf formateur | |
| `POST /training-sessions/{id}/fail` | coordonnateur, administrateur | motif obligatoire ; refusé dès le premier jour de la session (US-038) |
| `POST /training-sessions/{id}/restore` | administrateur | |
| `GET /training-sessions/{id}/schedule-blocks` | tous sauf formateur | avec module et formateur actuel |
| `POST /training-sessions/{id}/schedule-blocks` | coordonnateur, chef de service, administrateur | un horaire ; ni session échouée ni supprimée ; renvoie `blocks` et `warnings` |
| `PUT /schedule-blocks/{id}`, `DELETE /schedule-blocks/{id}` | coordonnateur, chef de service, administrateur | déplacer, étirer, retirer (US-035) |
| `GET /me/schedule-blocks` | formateur | les siens, 30 jours |

`POST /training-requests/{id}/close`, `POST /training-sessions` et `PUT /training-sessions/{id}/dates` sont retirés (US-039).

**Le filtre par domaine** remonte de la formation au domaine par le sous-domaine (jointure de `SubdomainModel` et `DomainModel` dans la DAL) ; la session renvoie aussi `domain_id` et `domain_name`.

## Historique

- Les genres `training_requests` et `training_sessions` sont dans `bll_history._READERS` (tous sauf le formateur). Les horaires n'ont pas de genre à eux : ils s'inscrivent sous leur session.
- **À l'écran :** `entities/history/lib/describeEntry.ts` écrit les phrases des trois tables (« Demande ajustée : … », « Dates de la session changées : … », « Horaire décalé au … » ; les phrases du classement sans suite restent pour le journal d'avant US-039).

## Frontend

- **Entités :**
  - `entities/training-request` : appels, états (`STATE_LABELS`, `RequestStateBadge`), `RequestFields` (avec les dates, et `isTrainingLocked`), `localToday` ;
  - `entities/training-session` :
    - sessions : appels, `formatPeriod`, `SessionList`, `SessionStatusBadge` ;
    - horaires (`model/scheduleBlock.ts`) : `formatTime`, `formatDayLong`, `blocksByDay` ; la grille (US-035) : `GRID_START`, `GRID_END`, `STEP`, `isOnGrid`, `mondayOf`, `weekDays`, `weekLabel`, `cellId`/`parseCellId`, `placeNew`, `moveBy`, `stretchBy`, `lanes` (horaires côte à côte) ;
    - calendrier (`model/calendar.ts`) : `monthGrid` (semaines du lundi au dimanche), `shiftMonth`, `parseMonth`, `sessionsOn`, `statusesFor`, `MAX_PER_DAY` ;
  - `entities/viewer` : `canAdjustRequest`, `canPlanSession` (déclarer l'échec), `canArrangeHours`.
- **Pages :** `requests` (onglet « Demandes », l'état dans `?etat=`), `request-new`, `request` (les dates mènent à sa session), `calendar` (`CalendarPage`, `/calendrier`, déplacé de `sessions` à US-037), `sessions` (onglet « Sessions », la liste de US-028), `session` (avec `HoursSection`, qui porte la grille de la semaine `SessionGrid`, US-035) ; `session-new` est retirée (US-039) ; la fiche d'une formation (`training`) liste ses sessions ; `my-modules` (devenu `trainer-space` à US-020) montre les prochains horaires.
- **`widgets/planning-tabs`** (US-037) : `PlanningTabs`, le titre « Demandes et planification », « Nouvelle demande » (`canRecordTraining`) et les deux onglets (`NavLink` `end`), en tête des pages `requests` et `sessions`.
- **Le calendrier** demande les sessions de **toute la grille**, jours des mois voisins compris, et garde le mois dans l'adresse (`/calendrier?mois=AAAA-MM`) ; ses liens passent `state.back` pour que la fiche de la session y ramène. Sur téléphone, la grille est masquée par CSS (`md:`) au profit de la liste du mois.
- **`shared/api.apiDelete`** sert au retrait d'un horaire.
- **La grille (`widgets/schedule-grid`, US-035 ; widget depuis US-036)** reçoit ses colonnes (`GridColumn` : `key`, `label`, `longLabel`, `open`), un titre et ses boutons ; `pages/session/ui/SessionGrid.tsx` lui donne les jours d'une semaine, la fiche d'une formation les jours numérotés de l'horaire type. `parseCellId` accepte toute clé de colonne. Elle s'appuie sur `@dnd-kit/core` : `PointerSensor` (souris et doigt, au-delà de 4 px) et `KeyboardSensor`, dont le `coordinateGetter` avance d'une colonne de jour ou d'une case (`ROW`, 28 px) par flèche. Les modules de la liste ne répondent qu'au pointeur : au clavier, une case vide (un bouton) se clique. Un module se pose sur la case sous le pointeur (`pointerWithin`) ; un bloc se déplace et s'étire **par le déplacement** du geste, arrondi aux cases (la largeur d'une colonne est mesurée au moment du geste, `data-day-column`), ce qui marche pareil au clavier. Le défilement automatique ne démarre qu'au bord de l'écran. Un déplacement s'affiche aussitôt (`setQueryData`) ; un refus remet le bloc en place. dnd-kit ajoute une région `role="status"` pour ses annonces : un test ne peut plus chercher « le » `status` de la page.
- **Majuscule d'un jour :** `first-letter:uppercase`, pas `capitalize` (qui écrivait « Mercredi 9 Décembre »). Elle ne s'applique qu'à un élément en bloc.

## Tests

À la clôture : 469 au backend (unitaires, et intégration sur PostgreSQL, sur la base locale et sur une base vide migrée de zéro) et 179 au frontend.
- **Les tests du calendrier fixent la date** (`vi.useFakeTimers({ toFake: ['Date'] })`) : seule la date est simulée, pour ne pas bloquer TanStack Query ni `userEvent`.
- **L'aide `tests/unit/files.py`** fabrique ses ZIP avec une date fixe : avec l'heure courante, deux fichiers fabriqués à une seconde d'écart différaient, et un test de US-012 échouait de temps en temps.
