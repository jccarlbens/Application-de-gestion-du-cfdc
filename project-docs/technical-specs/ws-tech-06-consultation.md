---
created: 2026-12-03T00:00:00Z
updated: 2026-12-09T16:35:14Z
---

# WS-06 — Consultation : implémentation

**Répond à :** comment la vue d'ensemble est-elle calculée et servie ? Comment le message d'accueil est-il gardé et journalisé ? Comment le tableau de bord de l'accueil est-il composé selon le rôle ?

> **Où commence cette spécification.** **La vue d'ensemble** : Epic 6, US-027 ; **la recherche des sessions** : US-028 ; **les exports de listes** : US-029 ; **le bilan de la vue d'ensemble** : US-030 ; **le message d'accueil** : Epic 8, US-031 ; **le tableau de bord de l'accueil** : US-032.

**Comportement :** `functional-specs/ws-func-06-consultation.md`.

## La vue d'ensemble (US-027)

**Aucune table, aucune migration :** des comptes en lecture seule sur les tables existantes ; rien au journal.

### Backend

| Couche | Fichier | Rôle |
|---|---|---|
| Entités | `app/entities/ent_overview.py` | `EntOverview` (période, aujourd'hui, chiffres, deux listes, `upcoming_until`), `EntOverviewFigures`, `EntDomainFigures`, `EntRequestToPlan`, `EntUpcomingSession` |
| DAL | `app/dal/dal_overview.py` | `DalOverview.figures(from, to, today)`, `requests_to_plan()` (état `received` calculé par `request_state()`, US-033), `upcoming_sessions(today, until)` |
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

- `tests/integration/test_overview.py` : chaque règle de compte sur PostgreSQL (personnes distinctes, retirés, annulées, non terminées, bornes, fiches supprimées, domaines, interne / externe, demandes reçues et à planifier, à venir). Les données sont posées en 2031 pour ne pas croiser celles de la base de développement.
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

## Les exports de listes (US-029)

**Trois routes**, toutes `require_roles(*CATALOGUE_READERS)`, `format=xlsx|pdf` obligatoire (422 sinon), réponse avec le type MIME et `Content-Disposition: attachment; filename="…"` :

- `GET /api/v1/training-sessions/export?format&from&to&training_id&domain_id&status` ;
- `GET /api/v1/training-sessions/{session_id}/enrollments/export?format` ;
- `GET /api/v1/participants/{participant_id}/export?format`.

### Backend

- **Dépendances :** `openpyxl` et `fpdf2` (qui tire Pillow et fontTools) ; `pypdf` en dépendance de développement, pour relire les PDF dans les tests.
- **La police :** `app/assets/fonts/LiberationSans-Regular.ttf` et `-Bold.ttf`, avec leur `LICENSE` (SIL OFL 1.1). Elles sont dans le dépôt parce que l'image `python:3.12-slim` n'en a aucune ; le `COPY . .` du `Dockerfile` les emporte. Sans police TrueType embarquée, fpdf2 ne sait écrire ni les accents ni « — ».
- `app/entities/ent_report.py` : `EntReport` (titre, lignes d'en-tête, colonnes `EntColumn(title, kind, weight)` typées `TEXT` / `DATE` / `NUMBER`, lignes, `Orientation`, `file_stem`, auteur, heure d'édition, texte d'une liste vide) ; `ExportFormat`.
- `app/bll/bll_export.py` : `BllExport` construit les trois rapports **en appelant `BllTrainingSession.list`, `BllParticipant.enrollments` et `BllParticipant.record`**, donc avec leurs droits, leurs fiches supprimées écartées et le retrait de NIF, CIN et téléphone (`SEES_PERSONAL_DATA`) : un export ne peut pas montrer plus que l'écran. Il refuse une fiche supprimée (`DeletedRecordError`, 410), même à l'administrateur ; lit le nom de l'auteur (`DalUser`) ; met en forme NIF (`000-000-000-0`) et téléphone (`phonenumbers`, international) comme le frontend ; date du jour et heure d'édition dans le fuseau de l'AAN.
- `app/bll/bll_report_file.py` : `render(report, fmt)` → `to_xlsx` (openpyxl : en-tête, ligne de titres en gras sur fond, `auto_filter`, `freeze_panes`, dates en cellules date `DD/MM/YYYY`, largeurs d'après le contenu) ou `to_pdf` (fpdf2 : `header()` et `footer()` sur chaque page, `pdf.table()` dont les titres se répètent après un saut de page, largeurs selon `weight`, « Page N / {nb} ») ; `file_slug` (NFKD, ASCII, tirets) et `file_name`.
- `app/api/v1/exports.py` ; **inclus dans le routeur avant `training_sessions`**, sinon `/training-sessions/export` serait pris pour `/training-sessions/{session_id}` et refusé comme identifiant invalide.

### Frontend

- `shared/ui/ExportButtons.tsx` : un groupe nommé « Exporter … » et deux liens `download` ; `shared/ui/exportUrl.ts` construit l'adresse (le cookie de session part avec le lien, comme pour les documents de cours).
- Placés dans `pages/sessions/ui/SessionSearchView.tsx` (avec `searchQuery`, la requête de la recherche affichée), `pages/session/ui/ParticipantsSection.tsx` et `pages/participants/ui/ParticipantPage.tsx` ; masqués quand la fiche est supprimée.

### Tests

- `tests/unit/test_bll_export.py` : colonnes et données personnelles selon le rôle, retirés écartés, fiche supprimée refusée, noms de fichiers ; Excel relu avec openpyxl (dates de type date) ; PDF relu avec pypdf (A4 paysage, accents, « Page N / M », titres de colonnes répétés sur chaque page).
- `tests/integration/test_exports.py` : les trois routes sur PostgreSQL, numéros selon le rôle, formateur refusé, journal inchangé ; `tests/unit/test_session_search_route.py` : formats et 422 ; `tests/unit/test_route_permissions.py`.
- Frontend : `tests/rendered/exports.test.tsx` (adresses des liens, filtres compris ; pas de boutons sur une fiche supprimée).

## Le bilan de la vue d'ensemble (US-030)

**Route :** `GET /api/v1/overview/export?format=xlsx|pdf&from&to`, `require_roles(*OVERVIEW_READERS)`, dans `app/api/v1/exports.py`. Pas de conflit d'ordre : `/overview` n'a pas de paramètre de chemin.

### Le rapport à plusieurs sections

- `ent_report.py` : `EntSection(columns, rows, title="", empty_text, note="")` ; `EntReport.sections` remplace `columns`, `rows` et `empty_text`.
  - Les propriétés `columns` et `rows` restent, pour un rapport d'**une seule** section ; sur un rapport de plusieurs sections, elles lèvent `ValueError`.
  - Les trois listes de US-029 construisent une section sans titre (`BllExport._report`).
- `bll_report_file.py` :
  - `to_xlsx` écrit les sections à la suite, en partageant la largeur des colonnes. Le filtre automatique et les volets figés ne restent que pour une seule section, puisqu'une feuille n'a qu'un filtre automatique ;
  - `to_pdf` écrit chaque section avec `_pdf_section` : titre, tableau dont les titres se répètent après un saut de page, note en petit et en gris.
  - **Les listes de US-029 sont inchangées** : avant la modification, leurs cellules, formats, filtres, largeurs et le texte de leurs PDF ont été relevés, puis comparés après. Ils étaient identiques.

### Le bilan

- `BllExport.overview(actor, from, to)` passe par **`BllOverview.overview`** (injectable). Il a donc ses rôles, sa période par défaut (le mois en cours) et son refus d'un début après la fin.
- Le compteur « Demandes à planifier » (`requests_to_plan`) est la longueur de la liste (`requests_to_plan_list`), comme dans `dto_overview`. Les titres des deux listes du jour portent la date d'aujourd'hui (`o.today`).
- Les deux notes de l'écran sont dans `OVERVIEW_DEFINITION` et `BY_DOMAIN_NOTE`.
- Le fichier s'appelle `file_slug("bilan", from, "au", to)` ; le PDF est en A4 portrait.

### Frontend

- `pages/home/ui/OverviewPage.tsx` : `ExportButtons` (`/overview/export`, `from` et `to` de la période affichée), seulement quand le serveur a répondu.

### Tests

- `tests/unit/test_bll_export_overview.py` :
  - les sections et les chiffres, à travers la vraie `BllOverview` avec une DAL factice ;
  - la période par défaut, les rôles refusés, la période inversée, les textes d'une période vide ;
  - Excel relu : une feuille, titres en gras, dates, pas de filtre ;
  - PDF relu : A4 portrait, chaque section, pied de page ;
  - la route : période transmise, nom du fichier, 422.
- `tests/integration/test_exports.py` : le bilan contient exactement les chiffres de `BllOverview.overview` sur PostgreSQL ; la secrétaire est refusée ; le journal est inchangé.
- Frontend : `tests/rendered/overview.test.tsx`, où l'adresse suit la période et les boutons sont absents quand la période est refusée.

## Le message d'accueil (US-031)

**Routes :** `app/api/v1/welcome_message.py`.
- `GET /api/v1/welcome-message`, `require_roles(*ANY_ROLE)` : le message, ou `null` s'il n'a jamais été écrit.
- `PUT /api/v1/welcome-message`, `require_roles(*WRITERS)` (le coordonnateur), corps `{"text": …}` : écrit, remplace ou vide le message.

### Backend

- **Table `welcome_messages`** (migration `e6e641bd2f64`) : `id`, `text` (1 000), `updated_by` (→ `users`), `updated_at`. **Une seule ligne**, créée à la première écriture et mise à jour ensuite (`DalWelcomeMessage.save`) ; vider le message garde la ligne avec un texte vide.
- **Journalisée** : `__audit__ = AuditPolicy(subject=("welcome_messages", id))`. `bll_history._READERS["welcome_messages"]` = coordonnateur et administrateur informatique.
- `BllWelcomeMessage` : `get` pour tout rôle connecté ; `save` refuse tout rôle sans `COORDINATOR` (`ForbiddenError`), nettoie le texte (`clean_message` : retours à la ligne normalisés en `\n` et gardés, espaces retirés en tête et en fin), refuse au-delà de `WELCOME_MESSAGE_MAX` (`InvalidInputError`, 422), écrit sous `acting_as`.
- `EntWelcomeMessage` porte le nom de l'auteur (prénom et nom), pour la signature.

### Frontend (tranche `pages/home`)

- `api/welcomeMessage.ts` et `model/welcomeMessage.ts` restent dans la tranche de l'accueil : une entité à part, utilisée par cette seule page, est refusée par Steiger (`insignificant-slice`).
- `ui/WelcomeMessageBox.tsx` : l'encadré (`whitespace-pre-line`), l'éditeur avec `maxLength` et le compte de caractères, et `HistoryPanel` dans un `<details>` pour le coordonnateur et l'administrateur.
- `entities/history` : `SubjectType` gagne `welcome_messages` ; `describeEntry` raconte « Message d'accueil écrit / modifié / vidé ».

### Tests

- `tests/unit/test_bll_welcome_message.py` : écrire, remplacer, vider ; refus de chaque autre rôle, administrateur compris ; 1 000 caractères ; retours à la ligne ; lecteurs de l'historique ; routes (403, 422).
- `tests/integration/test_welcome_message.py` : une seule ligne, signée, et chaque changement au journal, sur PostgreSQL.
- Frontend : `tests/rendered/welcomeMessage.test.tsx` (lecture seule, vide, écriture avec le compte, refus du serveur, historique de l'administrateur).

## Le tableau de bord de l'accueil (US-032)

**Route :** `GET /api/v1/dashboard` (`app/api/v1/dashboard.py`), `require_roles(*ANY_ROLE)` ; ce que chaque rôle reçoit est décidé par la BLL. Les blocs auxquels le rôle n'a pas droit valent `null`.

### Backend

- **Entités** (`ent_dashboard.py`) : `DASHBOARD_DAYS = 7`, `UPCOMING_MAX = 5` ; `EntDashboard(today, upcoming, activity, waiting, month, month_from, month_to)` ; `EntDashboardUpcoming(sessions, total, mine_only)` ; `EntDashboardActivity` (trois nombres) ; `EntDashboardWaiting` (quatre nombres, chacun `None` quand le rôle n'est pas concerné).
- **DAL** (`dal_dashboard.py`, aucune table) :
  - `upcoming_sessions(today, until, limit, session_ids)` : réutilise `_live_sessions` de `dal_overview` (non annulées, non supprimées, formation non supprimée), garde `ends_on >= today` et `starts_on <= until`, trie par `starts_on` puis titre, et rend aussi le total ;
  - `activity(since)` : demandes (`_live_requests`, `created_at`), sessions (`created_at`), inscriptions (`enrolled_at`, non retirées, participant et session non supprimés) ;
  - `requests_to_plan()` : demandes non supprimées dont `request_state()` vaut `received` (US-033) ;
  - `my_corrections(user_id, answered_since)` : en attente, et `corrected` ou `refused` avec `decided_at >= since`.
- **BLL** (`bll_dashboard.py`) :
  - qui voit toutes les sessions : un rôle de `CATALOGUE_READERS` ; sinon (formateur seul), les identifiants viennent de `DalParticipant.trainer_session_ids` ;
  - l'activité suit la même règle ;
  - les demandes à planifier : `REQUEST_PLANNERS` (coordonnateur, administrateur) ;
  - les corrections en attente : `bll_correction.DECIDERS`, par `DalCorrection.count_pending` ;
  - mes corrections : `bll_correction.REQUESTERS` ;
  - pas de bloc « ce qui m'attend » quand rien ne s'applique (direction) ;
  - le mois : `BllOverview.overview(actor)` sans période, pour `OVERVIEW_READERS`, d'où des chiffres égaux par construction ;
  - « 7 derniers jours » = l'instant moins 7 jours ; « aujourd'hui » = `local_today()` de l'AAN.
- **DTO** : `dto_dashboard.py`, la liste des sessions réutilise `UpcomingSessionResponse` de la vue d'ensemble.

### Frontend (tranche `pages/home`)

- `api/dashboard.ts` (`fetchDashboard`, `DASHBOARD_KEY`) et `ui/Dashboard.tsx` : quatre `<section aria-label>` dans une grille `lg:grid-cols-2`. Les nombres sont des tuiles (`Tile`, un lien quand l'écran existe) ; chaque bloc a une teinte (`TONES` : bleu, ambre, émeraude, violet). Sur grand écran, les sessions occupent deux rangées à gauche quand deux blocs au moins remplissent la droite, et un troisième bloc prend toute la largeur : aucune case ne reste vide, quelle que soit la combinaison de blocs du rôle. Icônes en SVG intégré (`ui/icons.tsx`), sans dépendance. Pour le formateur (`mine_only`), les liens vont à `/mes-sessions#session-{id}` : il n'a pas accès à la fiche d'une session.
- `HomePage.tsx` : un bandeau de bienvenue (`Greeting` : date du jour, « Bonjour, » suivi du nom, liste « Badge et rôles ») ; plus d'« Accès rapide » ni de compteur des corrections ; `StatusLine` en bas (une pastille), pour l'administrateur seulement. L'encadré du message d'accueil prend le même habillage que les blocs.
- Le compteur `fetchPendingCount` / `PENDING_COUNT_KEY` de `entities/correction` est retiré du frontend. La route `GET /correction-requests/pending-count` reste au backend (WS-05).

### Tests

- `tests/unit/test_bll_dashboard.py` : les blocs de chaque rôle (paramétré), 5 sessions au plus, le formateur limité aux siennes, le formateur qui est aussi secrétaire, le mois égal à la vue d'ensemble, la route.
- `tests/integration/test_dashboard.py` (PostgreSQL) : fenêtre et limite, filtre du formateur, activité sur 7 jours (supprimées et retirées exclues), comptes de « ce qui m'attend », mois égal à la vue d'ensemble.
- Frontend : `tests/rendered/dashboard.test.tsx` (blocs et liens par rôle, liste vide, erreur) ; `HomePage.test.tsx` (plus de raccourcis ; état du serveur pour l'administrateur seul).
