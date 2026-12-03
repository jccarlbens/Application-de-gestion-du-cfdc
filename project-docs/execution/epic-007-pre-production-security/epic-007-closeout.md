---
created: 2026-12-03T00:00:00Z
updated: 2026-12-03T15:14:23Z
---

# Clôture de l'Epic 007 — Sécurité avant la mise en service

**Workstream :** WS-01 Comptes et accès
**Statut :** ✅ Terminé — clos le 2026-12-03
**Objectif :** l'accès est assez sûr pour recevoir les vraies données de l'AAN ; rien ne passe en production avant.

Ce document fige ce que l'Epic a livré.
- **Le détail, user story par user story,** vit dans `project-docs/execution/EPIC_EXECUTION.md` et dans le fichier de chacune.
- **Le comportement et l'implémentation,** consolidés, sont dans `functional-specs/ws-func-01-accounts-and-access.md` et `technical-specs/ws-tech-01-accounts-and-access.md`, complétés par cet Epic (les comptes et la connexion y étaient depuis l'Epic 1).

**Un Epic qui a changé de contenu en route.** Prévu le 2026-11-17 avec la double authentification par email (US-005) et par SMS (US-008) et le mot de passe oublié (US-006), il a été repris le 2026-12-03 : la double authentification a été **abandonnée** au profit d'un email à chaque connexion, et trois user stories ont été ajoutées (US-024 à US-026). Il a été construit **avant l'Epic 6**, à la demande de l'utilisateur.

## User stories livrées

| User story | Titre | Spec |
|---|---|---|
| US-024 | Renvoyer vers la connexion après le premier mot de passe | [US-024.md](US-024.md) |
| US-026 | Email à chaque connexion, sans double authentification | [US-026.md](US-026.md) |
| US-025 | Prévenir puis annoncer le blocage du compte | [US-025.md](US-025.md) |
| US-006 | Mot de passe oublié (et badges en `B00-00`) | [US-006.md](US-006.md) |

Les 4 user stories sont ✅ Terminé ; chacune vérifiée sur le serveur de test et validée par l'administrateur informatique le 2026-12-03.

## Abandonnées

| User story | Titre | Pourquoi |
|---|---|---|
| US-005 | Double authentification par email | Remplacée par l'email à chaque connexion (US-026), décision de l'utilisateur du 2026-12-03 ; jamais construite |
| US-008 | Double authentification par SMS | Idem ; plus aucun SMS dans l'application |

Leurs fichiers restent, marqués « Abandonnée » ; leurs issues sont fermées « not planned ».

## Suivi

- Milestone « Epic 7 — Sécurité avant la mise en service » : 6 issues sur 6 fermées — #45, #46, #47 et #6 terminées, #5 et #8 « not planned ». Milestone fermé le 2026-12-03.
- Pull requests fusionnées : [#48](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/48) (affinage, US-024), [#49](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/49) (US-026), [#50](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/50) (US-025), [#51](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/51) (US-006 et les badges en `B00-00`).

## Bilan pour l'équipe

### Livré

**La connexion est prête pour la mise en service.**
- Après avoir choisi son premier mot de passe, on arrive **directement sur la connexion**, avec un bandeau vert.
- **À chaque connexion, le titulaire reçoit un email** : date et heure, navigateur, adresse IP, « Si ce n'est pas vous, contactez l'administrateur informatique ». Il ne retarde ni n'empêche la connexion.
- **À la 4e erreur, un avertissement ; à la 5e, le compte est bloqué**, l'écran le dit tout de suite, et un email prévient le titulaire.
- **Mot de passe oublié :** un lien par email, valable 1 heure ; même réponse que le badge existe ou non ; le nouveau mot de passe ferme toutes les sessions ouvertes et un email confirme le changement.
- **Tous les badges ont la forme `B00-00`** ; la commande `rename-badges` a converti les badges existants, avec un email à chaque titulaire.

Vérifié sur le serveur de test le 2026-12-03.

### Qui a fait quoi

| Personne | Rôle dans l'Epic |
|---|---|
| `jccarlbens` | Auteur et administrateur informatique : décisions de l'affinage (abandon de la double authentification, badges en B), construction avec l'agent (commits à son nom), fusion des pull requests, tests sur le serveur et validation (2026-12-03) |
| `caleb17` | Relecteur demandé sur les pull requests #48 à #51 |

Les issues n'avaient pas de personne assignée.

### Décisions

| Décision | Pourquoi |
|---|---|
| **Pas de double authentification ; un email à chaque connexion** | Plus simple pour une dizaine d'utilisateurs sur le réseau interne ; une connexion qui n'est pas la sienne se remarque tout de suite ; aucun coût de SMS |
| **Les emails de sécurité partent après la réponse et n'empêchent rien** | Une panne d'email ne doit pas bloquer le travail ; leur échec est dans les journaux du serveur |
| **Annoncer le blocage dès la 5e erreur, avertir à la 4e** | Le message « badge ou mot de passe incorrect » au 5e essai trompait la personne ; risque accepté : ces messages révèlent qu'un badge existe |
| **Mot de passe oublié : 1 heure, un lien à la fois, au plus un email toutes les 5 minutes, sessions fermées** | Un lien court et unique limite le vol ; fermer les sessions chasse quiconque avait le mot de passe |
| **Même réponse et même temps de réponse, que le badge existe ou non** | Le mot de passe oublié ne doit pas servir à deviner les badges |
| **Badges `B00-00`, convertis par une commande plutôt qu'une migration** | Le journal est tenu par l'application ; une commande journalise, liste les doublons sans rien changer et prévient chaque titulaire |
| **Plus aucun SMS** ; le téléphone du compte reste, sans envoi | Il sert encore à joindre la personne |

### Surprises

Ce qu'on croyait, et qui s'est révélé faux. Le détail est dans les notes de réalisation ; il n'y a pas eu de fichier dans `reviews/`.
- **Une tâche de fond FastAPI ne part pas quand la route lève une erreur** : le gestionnaire d'exceptions ne l'exécute pas. La route du blocage rend elle-même son `403` avec la tâche (US-025).
- **Le blocage arrivait bien au 5e échec, mais le message ne le disait qu'au 6e** (US-025).
- **`users.two_factor_channel` existait depuis l'Epic 1 sans jamais servir** (US-026).
- **Le premier lien prend l'heure de la base, pas celle de l'application** : le délai de 5 minutes ne compte donc que les liens « mot de passe oublié » (US-006).
- **Les badges `D01-01` et `S01-01` deviennent tous deux `B01-01`** : d'où le « tout ou rien » de `rename-badges`.

### Points ouverts

- **Si le service d'emails tombe**, le mot de passe oublié et la création de comptes ne marchent plus, et l'administrateur ne peut pas redonner un mot de passe : risque accepté (`NFR.md` § Risques).
- **L'adresse IP de l'email de connexion informe, elle ne prouve rien** : elle vient de l'en-tête `X-Forwarded-For`, que le poste peut écrire.
- **Les alertes de l'administrateur** (emails de sécurité qui ne partent plus, etc., `PRD.md` §10) ne sont pas construites : aujourd'hui, ces échecs ne sont que dans les journaux du serveur.
- **La sortie vers internet des serveurs de l'AAN** pour envoyer les emails reste à confirmer (`SOLUTION_DESIGN.md` §15, Q3).

### Ensuite

**L'Epic 6, vue d'ensemble, recherche et export** (`epic-006-overview-search-export`, WS-06), le dernier de la V1 : la vue d'ensemble de l'unité, la recherche par formation et par période, l'export Excel et PDF.

## Contrôle de `PRD.md`, `NFR.md`, `SOLUTION_DESIGN.md`, `GLOSSARY.md` et `AGENTS.md`

Validé par l'administrateur le 2026-12-03 :
- **La double authentification et les SMS retirés partout (E7-5)** : `PRD.md` §6, §9, §13 ; `NFR.md` § Sécurité, § Dépendances ; `SOLUTION_DESIGN.md` §2, §3, §5, §6, §7 (flux d'authentification), §12 (hypothèse 6), ADR 4 (partie SMS remplacée), §15 Q2 (sans objet) et Q3 (emails seulement) ; `GLOSSARY.md` (Double authentification, abandonnée ; Email de connexion, nouveau) ; `PLAN.md` § MoSCoW.
- **`PRD.md` §12** : la condition de mise en service devient « l'email à chaque connexion et le mot de passe oublié fonctionnent » ; le bloquant, « une connexion impossible pour un compte valide ».
- **Alertes** (`PRD.md` §10, `NFR.md` § Observabilité) : « les emails de sécurité qui ne partent plus ».
- **`NFR.md` § Fiabilité et § Risques** : panne d'email (la connexion continue ; le mot de passe oublié attend, risque accepté) ; absence de double authentification ; messages qui révèlent qu'un badge existe (US-025).
- **Badges `B00-00`** : `PRD.md` §9, `GLOSSARY.md`, `SOLUTION_DESIGN.md` §6, mis à jour pendant US-006.
- **`AGENTS.md`** : la ligne de phase.

## Où sont allées les règles de l'affinage

Voir la fin de [epic-007-refinement.md](epic-007-refinement.md).
