---
created: 2026-12-03T00:00:00Z
updated: 2026-12-03T16:16:27Z
---

# WS-06 — Consultation : implémentation

**Répond à :** comment la vue d'ensemble est-elle calculée et servie ?

> **Où commence cette spécification.** **La vue d'ensemble** : Epic 6, US-027 ; **la recherche des sessions** : US-028. Les exports (US-029, US-030) s'ajouteront ici.

**Comportement :** `functional-specs/ws-func-06-consultation.md`.

## La vue d'ensemble (US-027)

**Aucune table, aucune migration :** des comptes en lecture seule sur les tables existantes ; rien au journal.

### Backend

| Couche | Fichier | Rôle |
|---|---|---|
| Entités | `app/entities/ent_overview.py` | `EntOverview` (période, aujourd'hui, chiffres, deux listes, `upcoming_until`), `EntOverviewFigures`, `EntDomainFigures`, `EntPendingRequest`, `EntUpcomingSession` |
| DAL | `app/dal/dal_overview.py` | `DalOverview.figures(from, to, today)`, `pending_requests()`, `upcoming_sessions(today, until)` |
| BLL | `app/bll/bll_overview.py` | `OVERVIEW_READERS` ; le mois en cours par défaut (`current_month`) ; refus d'un début après la fin ; `UPCOMING_DAYS = 30` ; aujourd'hui par `local_today` (fuseau de l'AAN) |
| API | `app/api/v1/overview.py`, `dto/dto_overview.py` | `GET /api/v1/overview?from=AAAA-MM-JJ&to=AAAA-MM-JJ`, `require_roles(*OVERVIEW_READERS)` |

- **Les comptes se font en SQL**, jamais en Python sur des listes :
  - les sessions tenues : `status = 'planned'`, `ends_on < today`, `ends_on` entre les bornes, `deleted_at IS NULL` sur la session et sur sa formation ;
  - les personnes : `COUNT(DISTINCT participants.id)`, avec `FILTER (WHERE is_external)` pour la répartition ; jointure sur `enrollments.withdrawn_at IS NULL` et `participants.deleted_at IS NULL` ;
  - par domaine : session → formation → sous-domaine → domaine, `GROUP BY` domaine ; un domaine sans session tenue n'apparaît pas ;
  - les inscrits d'une session à venir : une sous-requête corrélée.
- **Les requêtes partent de `select_from(...)`** explicite : sans lui, SQLAlchemy ne sait pas d'où joindre quand la première colonne choisie est celle du domaine ou un agrégat.
- **Les erreurs :** un rôle hors de `OVERVIEW_READERS` → 403 ; un début après la fin → 422 avec le message de la BLL.

### Frontend (tranche `pages/home`)

La couche `pages` est à la limite de 20 tranches de Steiger : l'écran rejoint `home` (E6-6).

- `ui/OverviewPage.tsx` : la page, gardée par `canSeeOverview` (`entities/viewer`) ; retirée de « Bientôt disponible » par `BUILT` dans `app/router.tsx`.
- `api/overview.ts` : `fetchOverview(from, to)` et la conversion du DTO.
- `model/period.ts` : des fonctions pures sur des dates AAAA-MM-JJ, sans fuseau : `periodAround`, `kindOf`, `shiftPeriod`, `periodFromParams` / `periodToParams` (`?du=&au=`), `periodLabel`, `isIsoDate`.
- **Pas de nouvel essai sur une erreur 4xx** : une période refusée le restera ; seules les erreurs du serveur (5xx) se retentent.

### Tests

- `tests/integration/test_overview.py` : chaque règle de compte sur PostgreSQL (personnes distinctes, retirés, annulées, non terminées, bornes, fiches supprimées, domaines, interne / externe, demandes reçues et en attente, à venir). Les données sont posées en 2031 pour ne pas croiser celles de la base de développement.
- `tests/unit/test_bll_overview.py` : les rôles, la période par défaut, le refus, les 30 jours.
- `tests/unit/test_route_permissions.py` : la route et ses quatre rôles.
- Frontend : `tests/pure/overviewPeriod.test.ts`, `tests/rendered/overview.test.tsx`.

## La recherche des sessions (US-028)

**Aucune nouvelle route :** `GET /api/v1/training-sessions` (WS-03) gagne le filtre `training_id` et accepte une borne seule.

### Backend

- `app/dal/dal_training_session.py` :
  - `_enrolled()` : une sous-requête corrélée (inscriptions non retirées, participant non supprimé) ajoutée à `_select()`, donc à **toutes** les lectures de sessions ; `EnrollmentModel` y est importé dans la fonction, parce que `dal_participant` importe déjà ce module ;
  - `list(period=(from, to))` : chaque borne peut être `None`.
- `app/bll/bll_training_session.py` : le refus d'un début après la fin ne s'applique qu'avec les deux bornes.
- `EntTrainingSession.enrolled` et `TrainingSessionResponse.enrolled` (0 par défaut).
- `app/api/v1/training_sessions.py` : `period = (from, to) if from or to` ; avant US-028, une borne seule était ignorée sans un mot.

### Frontend

- `entities/training-session/model/search.ts` : `SessionSearch`, `searchFromParams` / `searchToParams` (l'adresse), `searchQuery` (la requête de l'API), `searchError`, `isListView` ; `api/trainingSessions.ts` : `searchTrainingSessions(query)`.
- `pages/sessions/ui/SessionsHeader.tsx` (le titre, « Calendrier / Liste », « Planifier une session »), `SessionSearchView.tsx` (la vue « Liste ») ; `SessionsPage` choisit la vue d'après `vue=liste`.
- **Le retour depuis une session :** les liens de la liste passent `state.back` (l'adresse de la recherche) ; `pages/session` le reprend pour son lien « Sessions », seulement s'il commence par `/sessions?`.
- Un changement de filtre remplace l'entrée d'historique (`replace`) : le retour du navigateur saute les étapes de la recherche.

### Tests

- `tests/integration/test_session_search.py` (formation, bornes seules, à cheval, inscrits) ; `tests/integration/world.py` : les fiches posées directement en base, partagées avec `test_overview.py`.
- `tests/unit/test_bll_training_session.py` (borne seule), `tests/unit/test_session_search_route.py` (la route transmet formation et borne seule).
- Frontend : `tests/pure/sessionSearch.test.ts`, `tests/rendered/sessionSearch.test.tsx` ; `renderApp` accepte désormais une entrée avec `state`.
