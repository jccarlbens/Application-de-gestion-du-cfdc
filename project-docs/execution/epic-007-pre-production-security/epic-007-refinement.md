---
created: 2026-12-03T00:00:00Z
updated: 2026-12-03T15:14:23Z
---

# Affinage de l'Epic 007 — Sécurité avant la mise en service

**Statut :** ✅ Clos le 2026-12-03 avec l'Epic ; ses règles ont déménagé (voir la fin). Ce fichier reste comme l'histoire de l'affinage.
**Workstream :** WS-01 Comptes et accès.
**Milestone GitHub :** « Epic 7 — Sécurité avant la mise en service »

> Tant que l'Epic est ouvert, **ses règles vivent ici**. À la clôture, elles déménagent (`AGENTS.md` § Renvois).

## Pourquoi maintenant

L'Epic 7 était placé en dernier. Le 2026-12-03, après la fusion de l'Epic 5, l'utilisateur a demandé trois corrections de la connexion **avant l'Epic 6**, puis de construire tout l'Epic 7 maintenant, mot de passe oublié compris, et de passer à l'Epic 6 ensuite. L'Epic 7 se construit donc **avant l'Epic 6** ; l'ordre de `PLAN.md` change en conséquence.

## Périmètre

1. Après « Créer mon mot de passe », renvoyer tout de suite vers la connexion.
2. Dire que le compte est bloqué **dès** la 5ᵉ tentative erronée, et prévenir à la 4ᵉ.
3. **Abandonner la double authentification** (email et SMS) ; à la place, **un email à chaque connexion**.
4. Le mot de passe oublié (US-006, inchangé).

## Constats

*Issus de la lecture du code et des documents, le 2026-12-03.*

| Id | Constat | Statut |
|---|---|---|
| E7-1 | **La page « Créer mon mot de passe »** (`pages/set-password`) affiche « Votre mot de passe est enregistré… » et ne redirige pas | Résolu — D2 |
| E7-2 | **Le blocage arrive au 5ᵉ échec**, mais `bll_auth.py` renvoie encore « badge ou mot de passe incorrect » à ce 5ᵉ essai ; « compte bloqué » ne paraît qu'à l'essai suivant | Résolu — D3 |
| E7-3 | **L'envoi d'emails existe** (`dal_email.DalEmail`, Mailpit en local, Brevo sur le port 2525 sur Render) depuis US-002 (lien de premier mot de passe). Un échec lève `EmailDeliveryError` | Constat |
| E7-4 | **`users.two_factor_channel`** et `TwoFactorChannel` existent depuis l'Epic 1 et ne servent à rien : la double authentification n'a jamais été construite | Résolu — D5 |
| E7-5 | **La double authentification est décrite comme prévue** dans `PRD.md` (§6, §7, §9…), `NFR.md` (fiabilité, coûts des SMS, dépendances), `SOLUTION_DESIGN.md` (§2, §5, §7, §15 Q2), `GLOSSARY.md` et les specs WS-01. Tout cela devient faux | Corrigé à la clôture (2026-12-03) |
| E7-6 | **Le téléphone du compte** (`users.phone`, facultatif) n'avait d'autre usage prévu que le SMS | Q1 |
| E7-7 | **Envoyer par SMTP prend du temps** (jusqu'à 15 s de délai) : l'email de connexion ne doit pas retarder la réponse | Décision technique : envoi après la réponse (`BackgroundTasks`) |

## Décisions de l'utilisateur

*2026-12-03.*

| # | Décision |
|---|---|
| D1 | **Suivi :** trois nouvelles user stories, US-024 à US-026, dans le Milestone de l'Epic 7, qui garde son nom. US-005 et US-008 sont **abandonnées** : issues fermées « not planned », fichiers gardés et marqués « Abandonnée » |
| D2 | **Après le premier mot de passe :** redirection immédiate vers `/connexion`, avec un bandeau vert « Votre mot de passe est enregistré. Connectez-vous avec votre numéro de badge. » |
| D3 | **Blocage :** dès la 5ᵉ erreur consécutive, « Votre compte est bloqué après 5 tentatives erronées consécutives. Contactez l'administrateur informatique pour le débloquer. » (le même texte ensuite) ; à la 4ᵉ, « Attention : encore une tentative erronée et votre compte sera bloqué. » |
| D4 | **Email de connexion :** à chaque connexion réussie, la date et l'heure (heure locale), le navigateur et l'adresse IP, et « Si ce n'est pas vous, contactez l'administrateur informatique. » **Non bloquant :** un échec d'envoi n'empêche pas la connexion ; il est consigné dans les journaux du serveur |
| D5 | **La colonne `two_factor_channel` est retirée** par une migration, avec `TwoFactorChannel` ; le journal garde les anciennes valeurs |
| D6 | **Tout l'Epic 7 maintenant**, US-006 comprise ; puis l'Epic 6 |

## Questions ouvertes

| # | Question | Recommandation | Réponse |
|---|---|---|---|
| Q1 | **Le téléphone du compte** (E7-6) reste-t-il ? | **Oui**, facultatif, comme moyen de joindre la personne ; il ne sert plus à aucun envoi | ✅ Oui (2026-12-03) |
| Q2 | **Un email quand le compte se bloque ?** | **Oui** : au 5ᵉ échec, un email « Votre compte a été bloqué après 5 tentatives erronées… si ce n'est pas vous… », même mécanisme non bloquant que D4. Il prévient le titulaire qu'on essaie son badge | ✅ Oui (2026-12-03) |

## Lot de user stories proposé

*Validé par l'utilisateur le 2026-12-03.* Les numéros continuent ceux du projet (dernier : US-023).

| Ordre | User story | Périmètre en une ligne | Dépend de |
|---|---|---|---|
| 1 | US-024 Renvoyer vers la connexion après le premier mot de passe | D2 | — |
| 2 | US-026 Email à chaque connexion, sans double authentification | D4, D5 ; US-005 et US-008 abandonnées | — |
| 3 | US-025 Prévenir puis annoncer le blocage | D3, Q2 | US-026 (l'envoi non bloquant) |
| 4 | US-006 Mot de passe oublié | inchangée ; affinée avant construction | US-026 (le même envoi d'emails) |

**Ordre de construction à deux :** US-024 et US-026 en parallèle ; US-025 après US-026, dont elle reprend l'envoi non bloquant ; US-006 en dernier.

**À la clôture :** corriger E7-5 dans tous les documents nommés ; ajouter à `NFR.md` § Risques le risque accepté par US-025 (les messages d'avertissement et de blocage révèlent qu'un badge existe).

## Ajouté pendant l'Epic

**Tous les badges AAN commencent par B** (demandé par l'utilisateur le 2026-12-03, livré avec US-006) : règle `B00-00` à la création ; les badges existants passent à cette forme par la commande `rename-badges` (tout ou rien en cas de doublon, `--map ANCIEN=NOUVEAU`, journal, email au titulaire).

## Où sont allées les règles

*Clôture du 2026-12-03.*

| Règle | Document qui la porte désormais |
|---|---|
| D2 — après le premier mot de passe, la connexion avec le bandeau vert | `functional-specs/ws-func-01-accounts-and-access.md` § Les comptes ; `technical-specs/ws-tech-01-accounts-and-access.md` § Frontend |
| D3 — avertissement à la 4e erreur, annonce du blocage dès la 5e | `functional-specs/ws-func-01-accounts-and-access.md` § La connexion ; `technical-specs/ws-tech-01-accounts-and-access.md` § Les emails de sécurité |
| D4 — email à chaque connexion, non bloquant ; rien n'est conservé de l'IP et du navigateur | `PRD.md` §6 et §9 ; `SOLUTION_DESIGN.md` §7 ; `GLOSSARY.md` (Email de connexion) ; la paire WS-01 |
| D5 — `two_factor_channel` retirée ; le journal garde les anciennes valeurs | `technical-specs/ws-tech-01-accounts-and-access.md` § Données |
| Abandon de la double authentification et des SMS (D1, E7-5) | `PRD.md` §6, §9, §10, §12, §13 ; `NFR.md` § Fiabilité, Sécurité, Risques, Dépendances ; `SOLUTION_DESIGN.md` §2, §3, §5, §6, §7, §12, ADR 4, §15 Q2 et Q3 ; `GLOSSARY.md` ; `PLAN.md` § MoSCoW |
| D6 — Epic 7 avant l'Epic 6 | `PLAN.md` § Vue d'ensemble |
| Q1 — le téléphone du compte reste, sans aucun envoi | `technical-specs/ws-tech-01-accounts-and-access.md` § Données |
| Q2 — email au blocage du compte | `PRD.md` §9 ; la paire WS-01 |
| Risque accepté de US-025 (les messages révèlent qu'un badge existe) | `NFR.md` § Risques ; `functional-specs/ws-func-01-accounts-and-access.md` |
| Risque accepté de la clôture (service d'emails en panne : plus de mot de passe oublié) | `NFR.md` § Fiabilité et § Risques |
| US-006 — mot de passe oublié (1 heure, comptes actifs, un lien à la fois, 5 minutes, sessions fermées, email « changé ») | la paire WS-01 ; `backend/README.md` (variables) |
| Badges `B00-00` et `rename-badges` | `PRD.md` §9 ; `GLOSSARY.md` (Badge AAN) ; `SOLUTION_DESIGN.md` §6 ; la paire WS-01 ; `backend/README.md` |
