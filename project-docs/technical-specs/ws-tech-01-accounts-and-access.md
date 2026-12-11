---
created: 2026-11-17T00:00:00Z
updated: 2026-12-11T16:44:08Z
---

# WS-01 — Comptes et accès : implémentation

**Répond à :** comment les comptes, la connexion et les droits sont-ils construits, et qu'est-ce qui ne doit pas être « corrigé » par erreur ?
**Construit par :** Epic 1 (US-001 pour le socle, US-002, US-004, US-007, US-009) ; Epic 7 (US-024, US-025, US-026, US-006). La double authentification a été abandonnée (US-026).
**Comportement :** `functional-specs/ws-func-01-accounts-and-access.md`. **Journal :** `ws-tech-05-traceability.md`.

## Le socle (US-001)

- **Backend :** FastAPI en couches `entities / dal / bll / api`, en N-Layer : la BLL importe la DAL, sans interface intermédiaire (`_ARCHITECTURE_EXPLAINED.md` partie 2). Un test d'architecture vérifie le sens des imports.
  - SQLAlchemy 2, Alembic, PostgreSQL 16 avec le pilote `psycopg`, gestion par `uv`.
  - `DATABASE_URL` n'a **aucune valeur par défaut**, parce qu'elle contient le mot de passe. Les adresses `postgresql://` de Neon et de Render reçoivent le nom du pilote dans `app/dal/database.py`.
- **Frontend :** React 19, TypeScript, Vite, Tailwind 4 (jetons `brand-*` bleu et blanc dans `src/app/styles/index.css`), TanStack Query, React Router, en Feature-Sliced Design vérifié par Steiger ; tests Vitest.
- **Une seule adresse** pour l'interface et l'API : Vite relaie `/api` en développement, Nginx en conteneur (`frontend/nginx/default.conf.template`, variables `PORT` et `BACKEND_URL`). Le cookie `SameSite=Strict` en dépend (ADR 5).
- **Docker Compose** (`docker-compose.yml`) lance `db`, `backend`, `frontend` et `mailpit`, avec un volume `documents` prévu pour les documents de cours.
- **CI** (`.github/workflows/ci.yml`) : trois jobs, tous obligatoires pour fusionner sur `main`, avec une relecture approuvée.
  - `backend` : PostgreSQL 16 de service, migrations, tests ;
  - `frontend` : oxlint, Steiger, build, tests ;
  - `images` : construction des deux `Dockerfile`.
- **Serveur de test** (`render.yaml`) : deux services Docker gratuits sur Render, redéployés à chaque commit sur `main` ; la base est sur Neon. Données fictives seulement.

## Données

| Table | Contenu | Journal |
|---|---|---|
| `users` | `badge` (6 caractères, unique), `first_name`, `last_name`, `email` (unique), `phone` (facultatif ; ne sert à aucun envoi), `is_active`, `is_blocked`, `password_hash` (Argon2id, nul tant que non choisi), `failures_counted_since` | journalisée ; `password_hash` est **secret** |
| `user_roles` | une ligne par rôle (`user_id`, `role`), unique par compte | journalisée **sous le compte** |
| `password_tokens` | **empreinte SHA-256** du jeton de lien, `purpose` (`setup` : premier mot de passe ; `reset` : mot de passe oublié), création, expiration, date d'usage | exemptée |
| `login_attempts` | heure, badge saisi, compte s'il existe, réussite, motif ; **jamais le mot de passe** | exemptée |
| `auth_sessions` | **empreinte** du jeton du cookie, dernière activité, expiration, fermeture | exemptée |

- **Rôles :** les valeurs en base sont `secretary`, `coordinator`, `service_head`, `trainer`, `it_admin` et `direction` (`Role`, `app/entities/ent_user.py`).
- **Migrations :** `79d719cfde12` (comptes), `bb45920184ad` (journal), `8ec5285434bc` (connexion), `7a0486945ad9` (retrait de `two_factor_channel`, jamais utilisée, US-026 ; le retour arrière la recrée à `email`), `230f212cd9a9` (`password_tokens.purpose`, `setup` pour les lignes existantes, US-006).

## Règles dans la BLL

- **`bll_user.py`** : les règles du badge (`B\d{2}-\d{2}`, mis en majuscules ; `[A-Z]` avant le 2026-12-03), de l'email et des rôles, `_GRANTABLE_ROLES` (qui peut donner quel rôle), le dernier administrateur actif (`_refuse_if_last_admin`) et le déblocage.
- **Création atomique :** le compte, son lien et l'**envoi de l'email** se font dans une seule transaction. L'email part dans un rappel `before_commit` de la DAL ; s'il échoue, rien n'est enregistré et l'API répond `502`. **Ne pas sortir l'envoi de la transaction.**
- **Lien de mot de passe :** jeton `secrets.token_urlsafe(32)`, dont seule l'empreinte est stockée ; il est valable `PASSWORD_LINK_HOURS` (48 h).
  - `use_password_token` est une mise à jour ordinaire, avec un verrou de ligne (`FOR UPDATE`), pour que le journal la voie et que le lien ne serve pas deux fois.
  - Le lien n'est consommé qu'en cas de succès : réessayer après une erreur est sans risque.
  - `use_password_token` **ferme aussi les sessions du compte** (`close_user_sessions`, même transaction) et rend `EntUsedLink` (compte, `purpose`, heure) : la route sait ainsi s'il faut l'email « mot de passe changé ».
- **Mot de passe oublié (US-006) :** `BllUser.request_password_reset(badge)` rend `EntResetLink` ou `None` : badge mal formé ou inconnu, compte désactivé ou bloqué, ou lien `reset` créé il y a moins de `PASSWORD_RESET_COOLDOWN_MINUTES` (5) → `None`, sans rien écrire.
  - `DalUser.issue_reset_token` ramène à maintenant l'expiration des liens encore valables du compte (premier lien compris), puis crée le lien `reset`, valable `PASSWORD_RESET_MINUTES` (60).
  - **Le délai ne compte que les liens `reset`** (`last_reset_issued_at`) : le premier lien prend l'heure de la base, pas celle de la BLL, et un compte en attente doit pouvoir en demander un.
- **`bll_auth.py` :** la connexion.
  - Le badge est mis en majuscules et chaque tentative est notée.
  - Un badge inconnu passe quand même par une vérification Argon2, pour garder **le même temps de réponse**.
  - Les échecs consécutifs se comptent dans `login_attempts`, **par numéro croissant (`id`) et non par heure**, puisque deux tentatives peuvent avoir la même heure ; on compte depuis la dernière réussite et depuis `failures_counted_since`, que pose un déblocage.
  - Au 5e échec (`MAX_FAILED_LOGINS`), le compte est bloqué avec pour auteur au journal « Blocage automatique (5 échecs) ».
  - Le compte n'est modifié, donc journalisé, **qu'au blocage** : un compteur dans `users` aurait écrit au journal à chaque mauvais mot de passe.
- **Fermeture des sessions :** `close_user_sessions` s'exécute dans la transaction qui désactive ou bloque le compte.
- **Mot de passe :** `bll_password.py` (`check_strength`, `hash_password` Argon2id).

## Session et cookie

- **Cookie `cfdc_session`** : `HttpOnly`, `Secure` (sauf `SESSION_COOKIE_SECURE=false` en local), `SameSite=Strict`. Il contient un jeton aléatoire ; la base n'en garde que l'empreinte.
- **Expiration :** `SESSION_IDLE_MINUTES` (15). Chaque requête authentifiée repousse `expires_at` (`DalAuth.use_session`).
- **`get_current_actor(request)`** (`app/api/v1/security.py`) lit le cookie et rend un `EntActor` (identifiant, rôles). Il répond `401` « Vous n'êtes pas connecté. » ou « Votre session a expiré, reconnectez-vous. », et l'interface distingue les deux.

## Droits : deux niveaux

1. **Sur la route :** chaque route déclare `Depends(public_route)` **ou** `Depends(require_roles(...))`. La garde porte un attribut `allowed_roles` et refuse en `403` avant tout traitement.
   - Les routes publiques sont `/health`, `/auth/login`, `/auth/logout` et `/password/setup`.
   - `tests/unit/test_route_permissions.py` échoue si une route n'est ni l'un ni l'autre. Il lit les routes effectives par `tests/unit/api_routes.py` (`effective_route_contexts()`), parce que depuis FastAPI 0.16x un routeur inclus apparaît dans `app.routes` comme **un seul objet**. Un test qui parcourt `app.routes` directement ne voit aucune route et **passe sans rien vérifier** : chaque test de routes vérifie d'abord qu'il en trouve.
2. **Dans la BLL :** les règles fines (le coordonnateur ne donne jamais le rôle d'administrateur, dernier administrateur…), avec l'acteur passé en paramètre.

| Route (`/api/v1`) | Accès |
|---|---|
| `GET /health` | publique |
| `POST /auth/login`, `POST /auth/logout` | publiques |
| `GET /auth/me` | tous les rôles (`ANY_ROLE`) |
| `POST /password/setup` | publique (le jeton fait foi) |
| `POST /users`, `GET /users`, `GET /users/by-badge/{badge}` | administrateur, coordonnateur |
| `PUT /users/{id}/roles`, `POST /users/{id}/deactivate`, `/reactivate`, `/unblock` | administrateur |
| `GET /history/users/{id}` | administrateur, coordonnateur |

**Codes d'erreur**, traduits en un seul endroit (`app/core/exception_handlers.py`) :

| Code | Cas |
|---|---|
| `401` | non connecté, session expirée |
| `403` | rôle insuffisant |
| `404` | compte inconnu |
| `409` | badge ou email pris, dernier administrateur, administrateur déjà créé |
| `410` | lien expiré ou utilisé |
| `422` | saisie invalide, mot de passe faible |
| `502` | email non parti |

## Emails

`app/dal/dal_email.py`, un client SMTP configuré par `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_STARTTLS` et `EMAIL_SENDER`.
- En local, les emails vont à Mailpit.
- Sur le serveur de test, ils partent par Brevo, avec les identifiants saisis dans Render, jamais dans le dépôt.
- **Sur Render, le port est 2525.** Depuis septembre 2025, l'offre gratuite de Render bloque l'envoi par les ports 25, 465 et 587 ; Brevo accepte aussi 2525. Constaté le 2026-11-23 : c'était le premier email envoyé par le serveur de test lui-même, puisque jusque-là les commandes partaient du poste de l'administrateur.
- Certains réseaux filtrent les ports SMTP (587, 2525) : une connexion qui s'ouvre puis ne répond plus vient du réseau, pas du code.

### Les emails de sécurité : connexion (US-026), blocage (US-025), mot de passe oublié (US-006)

- **`app/bll/bll_login_notice.py`** : `describe_browser` (nom simple tiré du `User-Agent`, par expressions régulières, dans un ordre qui compte : Edge et Opera avant Chrome, Chrome avant Safari ; Android avant Linux, iOS avant macOS), `format_local_moment` (fuseau `LOCAL_TIMEZONE`, jours et mois écrits en français sans dépendre de la locale du système), `BllLoginNotice.send`, qui **ne lève jamais** : toute erreur est journalisée (`login_notice_failed`, avec l'identifiant du compte, jamais l'adresse ni le badge).
- **La route `POST /auth/login`** ajoute l'envoi en `BackgroundTasks` après une connexion réussie : il part après la réponse. `BllAuth.login` renvoie l'heure de la connexion (`LoginResult.logged_in_at`). La dépendance `get_bll_login_notice` se remplace dans les tests.
- **Le blocage** (`BllAuth.login`) : avec un mauvais mot de passe, un compte actif et bloqué reçoit `AccountUnavailableError(BLOCKED)` ; un compte actif compte ses échecs : `max_failed_logins − 1` → `InvalidCredentialsError(LAST_TRY_WARNING)`, `max_failed_logins` → blocage puis **`AccountBlockedError`** (sous-classe d'`AccountUnavailableError`, donc `403`), qui porte le compte et l'heure. Un compte désactivé et un badge inconnu gardent `WRONG_CREDENTIALS`.
- **La route rattrape `AccountBlockedError`** et rend elle-même le `403` (`JSONResponse` avec `BackgroundTask(notice.send_blocked, …)`) : levée, l'erreur passerait par le gestionnaire d'exceptions, qui n'exécute pas les tâches de fond. Les tentatives suivantes lèvent un simple `AccountUnavailableError` : l'email ne part qu'une fois. Échec d'envoi : `blocked_notice_failed`.
- **Mot de passe oublié :** `POST /password/forgot` (publique) rend toujours `202` et le même message ; s'il y a un lien, `send_reset_link` part en `BackgroundTasks` (échec : `reset_link_failed`). `POST /password/setup` ajoute `send_password_changed` quand le lien était un `reset` (échec : `password_changed_notice_failed`). Le lien de l'email est `{APP_BASE_URL}/mot-de-passe?jeton=…`, la page du premier mot de passe.
- **L'adresse IP** est `request.client.host`, que uvicorn tire de `X-Forwarded-For` (`--proxy-headers --forwarded-allow-ips='*'`, `backend/Dockerfile`), posé par Nginx. Avec tous les relais acceptés, c'est la valeur la plus à gauche, que le poste peut écrire lui-même : **elle informe, elle ne prouve rien**. Sans proxy, en local, on voit `127.0.0.1`.

## Commandes

`app/cli.py` contient `create-admin`, `create-user`, `unblock-user --badge …` et `rename-badges [--map ANCIEN=NOUVEAU …]`.
- **`rename-badges`** : `BllUser.rename_badges` calcule tous les nouveaux badges, refuse le tout (`BadgeRenameError`, avec la liste `problems`) si un badge choisi est mal formé, si un ancien badge choisi n'est pas à renommer, ou si deux comptes finiraient avec le même badge ; sinon `DalUser.rename_badges` change tout en une transaction, au nom de la ligne de commande (journal : avant et après). Les emails partent ensuite, un par compte, par `BllLoginNotice.send_badge_changed`, qui rend `False` au lieu de lever (`badge_notice_failed`). Les sessions et les tentatives de connexion tiennent au compte (`user_id`), pas au badge : rien d'autre ne change.
 Elles se lancent depuis le poste de l'administrateur, avec `DATABASE_URL` pointant sur Neon, puisque le plan gratuit de Render n'a pas de terminal. Au journal, leur auteur est « Ligne de commande (administrateur) ».

## Frontend

- **`entities/viewer`** : la personne connectée (`useViewer`, `logout`), les rôles et leurs libellés (`ROLE_LABELS`, `ALL_ROLES`), et les aides `canManageAccounts`, `isAdmin`, `grantableRoles`.
  - L'entité `account` l'importe par `entities/viewer/@x/account.ts`, l'entrée que Feature-Sliced Design prévoit entre deux entités ; Steiger refuse l'import direct.
- **`entities/account`** : appels à l'API des comptes, statut, tri, `StatusBadge`, et `describeEntry`, qui écrit une entrée du journal en phrase.
- **`widgets/app-shell`** : l'en-tête, le menu (`MENU`, `menuFor` : l'union des menus des rôles ; `isMenuItemActive`, qui allume aussi une entrée sur les adresses de son champ `also`, US-037) et « Se déconnecter ». Les entrées sont des `Link` avec `aria-current`, pas des `NavLink`, qui écraserait `aria-current`. Sans session, il ramène à `/connexion`, avec `?expiree=1` si la session a expiré.
- **Pages :** `home`, `login` (lien « Mot de passe oublié ? »), `set-password` (à la réussite, `navigate('/connexion?mot-de-passe=enregistre', { replace: true })` ; `login` lit ce paramètre comme `?expiree=1`, US-024 ; la tranche contient aussi `ForgotPasswordPage`, route `/mot-de-passe-oublie`, US-006, parce que la couche `pages` est à la limite de 20 tranches de Steiger), `section` (« Bientôt disponible » ou accès refusé), `accounts`, `account-new`, `account`.
- **`shared/ui`** : `PageShell`, `ConfirmDialog` (fenêtre modale native, Échap annule) et `AccessDenied`.
  - **Boutons (US-037) :** `buttonClass(variant, size)` (`buttonClass.ts` ; variantes `primary`, `secondary`, `ghost`, `danger`, `danger-ghost`), `Button`, `ButtonLink` (un `Link` qui a l'air d'un bouton), `BackLink` (« ← … » en haut d'une fiche), `ClickableRow` (une ligne de tableau qui navigue au clic, sauf sur un lien, un bouton ou un champ qu'elle contient) avec `RowLink` (le lien de la ligne, pour le clavier et les lecteurs d'écran), `cardLinkClass` (une carte cliquable).
  - **Aucun lien souligné :** `tests/pure/noUnderline.test.ts` échoue si la classe `underline` apparaît dans `src`.
- **`shared/api`** : `apiGet`, `apiPost`, `apiPostJson`, `apiPut` et `apiPostAction`. `genericMessage` traduit un `502`, `503` ou `504` venu du relais (« Le serveur est momentanément indisponible. Réessayez dans une minute. »), le temps que le backend gratuit de Render se réveille.

## Tests

À la clôture : 180 tests au backend (unitaires, et intégration sur un vrai PostgreSQL, annulés à la fin de chaque test) et 66 au frontend.
- **Les tests d'intégration ne supposent jamais une base vide :** ils ne regardent que ce qu'ils ont créé, puisque le journal ne se vide pas.
- Ils passent sur une base déjà remplie comme sur une base migrée de zéro (comme en CI).
