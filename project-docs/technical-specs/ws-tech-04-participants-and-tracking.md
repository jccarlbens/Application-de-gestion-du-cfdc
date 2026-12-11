---
created: 2026-12-02T00:00:00Z
updated: 2026-12-11T00:41:06Z
---

# WS-04 — Participants et suivi : implémentation

**Répond à :** comment les participants et leurs inscriptions sont-ils construits, et qu'est-ce qui ne doit pas être « corrigé » par erreur ?
**Construit par :** Epic 4 (US-018 à US-020).
**Comportement :** `functional-specs/ws-func-04-participants-and-tracking.md`. **Journal :** `ws-tech-05-traceability.md`.

## Données

| Table | Contenu | Journal |
|---|---|---|
| `participants` | `last_name`, `first_name` (100), `search_key`, `job_title`, `organization` (150), `is_external`, `nif`, `cin` (10 chiffres, chacun **unique**), `phone` (E.164), `created_by`, `created_at` ; contrainte `ck_participants_nif_or_cin` | journalisée sous **sa fiche** (`participants`) ; `nif`, `cin`, `phone` sont **personnels** |
| `enrollments` | `session_id`, `participant_id`, `enrolled_by`, `enrolled_at`, `withdrawn_by`, `withdrawn_at`, `withdrawal_reason` | journalisée **sous sa session** (`training_sessions`) |

**Migration :** `46c8f33133b5` (US-018), vérifiée dans les deux sens. US-019 et US-020 n'en ajoutent pas.

- **Les noms évitent les homonymes :** `enrollments`, puisque « session » désigne déjà deux choses.
- **`search_key`** : « nom prénom » sans accents ni majuscules, espaces simples (`bll_participant.search_key`, `unicodedata`). **Elle se recalcule à chaque correction du nom** ; la recherche fait un `LIKE` « contient », caractères spéciaux échappés (`_contains`).
- **Un retrait ne supprime pas la ligne** : le journal ne garde que l'avant et l'après d'une fiche et n'a pas de place pour un motif ; le motif vit sur l'inscription.
- **Une seule inscription active par personne et par session** : index unique **partiel** `uq_enrollments_active` (`withdrawn_at IS NULL`), qui laisse l'administrateur réinscrire une personne retirée.
- **Les doublons se refusent par la base** (`participants_nif_key`, `participants_cin_key`, `uq_enrollments_active`) ; la DAL traduit le refus en français **dès l'écriture de la fiche** (`flush`), pas seulement à l'enregistrement final (`_clear_duplicates`). La BLL vérifie aussi d'avance, pour un message plus précis.

## Règles (`bll_participant.py`)

- **Constantes :** `READERS` (tous sauf le formateur), `ENROLLERS` (secrétaire, coordonnateur, chef de service, administrateur), `SEES_PERSONAL_DATA` (coordonnateur, administrateur), `PAGE_SIZE` (50), `SEARCH_MIN` (2), `SEARCH_LIMIT` (10), `RECENT_DAYS` (30).
- **Numéros :** `number_digits` retire tirets et espaces et exige 10 chiffres.
- **Téléphone :** `phone_number(number, country)` avec `phonenumbers` (libphonenumber de Google) : vérifié selon le pays (`HT` par défaut), gardé en E.164.
- **Masquage :** `_shown` retire le NIF, le CIN et le téléphone de **chaque** réponse pour les rôles hors `SEES_PERSONAL_DATA` (liste, fiche, inscriptions, recherche). **Ne pas compter sur l'écran pour masquer.**
- **Session :** `_check_session` refuse une session échouée, et réserve une session terminée (statut déduit) à l'administrateur.
- **Retrouver :** `lookup(nif | cin)` (le numéro voyage dans le **corps** de la requête, jamais dans l'adresse) ; `search(q)` pour l'inscription ; `page(q, offset)` pour la liste (10 chiffres = un numéro, sinon le nom).
- **« Mes sessions » :** `my_sessions(actor)` lit l'identifiant **de la session de connexion** ; les sessions viennent des horaires des modules dont le compte est le formateur actuel (`trainer_session_ids`), puis de `DalTrainingSession.list_by_ids` ; des inscrits, `enrolled_names` ne lit que le prénom et le nom.

## Routes (`/api/v1`)

| Route | Accès (route) | Règle fine (BLL) |
|---|---|---|
| `GET /training-sessions/{id}/enrollments` | tous sauf formateur | retirées comprises (`withdrawn_at`), pour nommer l'historique ; numéros masqués |
| `POST /training-sessions/{id}/enrollments` | `ENROLLERS` | `participant_id` ou `participant` ; session terminée, réinscription : administrateur |
| `POST /enrollments/{id}/withdraw` | `ENROLLERS` | motif obligatoire ; session terminée : administrateur |
| `POST /participants/lookup` | `ENROLLERS` | numéro dans le corps |
| `GET /participants/search?q=` | `ENROLLERS` | 2 lettres, 10 résultats |
| `GET /participants?q=&offset=` | tous sauf formateur | 50 par page, `has_more`, `session_count` |
| `GET /participants/{id}` | tous sauf formateur | qui l'a enregistrée ; sessions actives, les plus récentes d'abord |
| `PUT /participants/{id}` | administrateur | règles de l'inscription ; numéros uniques hors de lui-même |
| `GET /me/sessions` | formateur | ses sessions ; des inscrits, `first_name` et `last_name` seulement |

La session (`GET /training-sessions/{id}`) renvoie aussi `request_expected_participants`, pour « N inscrits sur M prévus ».

## Historique

- Le genre `participants` est lisible par tous les rôles sauf le formateur (`bll_history._READERS`) ; les champs personnels y sont masqués.
- **À l'écran** (`entities/history/lib/describeEntry.ts`) : « Participant inscrit : … », « Participant retiré : … — motif » sous la session, avec les noms des retirés fournis par la liste des inscriptions ; « Participant enregistré : … », « Fiche corrigée : fonction » sous la fiche.

## Frontend

- **Entité `participant` :** appels, `formatNif`, `formatPhone`, `countryOptions` (`libphonenumber-js` et `Intl.DisplayNames` en français, Haïti d'abord), `toInput` (retrouve le pays d'un numéro E.164), `ParticipantFields` (le formulaire, partagé par l'inscription et la correction).
- **Pages :**
  - `session` : `ParticipantsSection` (inscrits, inscription en deux temps, retrait) ;
  - `participants` : la liste (`useInfiniteQuery`, « Afficher plus ») **et** la fiche, dans une seule tranche ;
  - `trainer-space` (anciennement `my-modules`) : « Mes modules » **et** « Mes sessions ».
- **Steiger et la couche `pages` :** elle est à **20 tranches**, le seuil de `fsd/excessive-slicing`. US-019 et US-020 ont regroupé des pages proches plutôt que d'en ajouter ; une prochaine page devra faire de même, ou faire décider un regroupement par domaine.
- **`entities/viewer` :** `canEnroll`, `seesPersonalData`.

## Tests

À la clôture : 509 au backend (unitaires, intégration sur PostgreSQL, sur la base locale et sur une base vide migrée de zéro) et 202 au frontend.
- **`tests/unit/test_participant_routes.py`** passe par l'API : la route de la fiche avait un import manquant que ni les tests de la BLL ni l'intégration n'avaient vu (US-019) ; il vérifie aussi qu'aucun autre champ que le prénom et le nom ne sort vers le formateur.
- **`renderApp`** (tests de l'interface) passe la requête aux fausses réponses, pour distinguer `GET` et `POST` sur une même adresse.
