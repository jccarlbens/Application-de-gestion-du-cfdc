---
created: 2026-11-09T00:00:00Z
updated: 2026-12-11T16:09:02Z
---

# AGENTS.md — CUFDC

## Ce qu'est ce projet

L'application CUFDC retrace les formations que dispense l'**Autorité Aéroportuaire Nationale (AAN)** à travers sa **Coordination de l'Unité de Formation et de Développement des Compétences (CUFDC)** : formations, modules, sessions, participants (internes à l'AAN ou externes) et leurs inscriptions. Elle aide aussi à planifier le calendrier des formations. Elle remplace une gestion sur papier. **Aucun paiement.** Elle est construite par deux personnes : `jccarlbens` (auteur et administrateur informatique) et `caleb17`.

**Phase actuelle :** Epic 1 (mise en place et accès) clos le 2026-11-17 ; Epic 2 (formations et modules) clos le 2026-11-23 ; Epic 3 (demandes et planification) clos le 2026-11-30 ; Epic 4 (participants et suivi) clos le 2026-12-02 ; Epic 5 (demandes de correction) clos le 2026-12-02 ; Epic 7 (sécurité avant la mise en service) clos le 2026-12-03, avancé avant l'Epic 6 : la double authentification y est abandonnée au profit d'un email à chaque connexion, et tous les badges ont la forme `B00-00` ; Epic 6 (vue d'ensemble, recherche et export), le dernier de la V1, clos le 2026-12-03 ; ensuite : Epic 8 (ajustements de la V1), une user story par ajustement demandé, jusqu'à la mise en service. Statut : `project-docs/execution/EPIC_EXECUTION.md`.

## Carte des dossiers

```text
AGENTS.md, CLAUDE.md        instructions pour les agents (ce fichier, et son import)
README.md                   présentation du dépôt
STARTER_PROMPT.md           prompt pour remplir les documents avec un agent
project-docs/
  PRD.md                    quoi, pour qui, pourquoi
  NFR.md                    niveau de qualité, risques, dépendances
  SOLUTION_DESIGN.md        architecture, Workstreams WS-NN, schéma de données, ADR
  PLAN.md                   ordre des Epics, priorisation MoSCoW
  GLOSSARY.md               le sens de chaque terme
  PROJECT_WORKFLOW.md       cycle de travail, suivi, définition du « terminé »
  _ARCHITECTURE_EXPLAINED.md  structure backend / frontend et conventions de nommage
  execution/                EPIC_EXECUTION.md, puis un dossier par Epic (US-NNN.md, refinement, closeout)
  functional-specs/, technical-specs/   une paire par Workstream, remplie à mesure des livraisons
  reviews/                  ce qui était cru, et s'est révélé faux (NN-nom.md)
  learnings/                pratiques transposables à d'autres projets (NN-nom.md)
  exploration/              notes brutes, jamais citées comme décisions
  templates/                modèle de user story
.claude/skills/             compétences : bootstrap-project-docs, epic, user-story, get-work-status…
.githooks/                  estampille `updated:` à chaque commit
backend/                    API FastAPI en couches : app/{entities,dal,bll,api/v1}, alembic/, tests/{unit,integration} ; voir backend/README.md
frontend/                   React en Feature-Sliced Design : src/{app,pages,shared}, tests/{pure,rendered}, nginx/ ; voir frontend/README.md
docker-compose.yml          toute l'application en local (db, backend, frontend, mailpit)
render.yaml                 serveur de test sur Render (données fictives seulement)
.github/workflows/ci.yml    tests et contrôles à chaque pull request
```

## Pile technique

Voir `project-docs/SOLUTION_DESIGN.md` §5 (pile), §11 (déploiement) et ses ADR. Ne la recopiez pas ici.

## Ordre de lecture pour une première session

**Reprise rapide :** `project-docs/execution/EPIC_EXECUTION.md` → `PLAN.md` § Prochaines étapes immédiates → si un Epic est ouvert, son `epic-NNN-refinement.md`. La compétence `get-work-status` fait ce parcours.

**Orientation complète :** `PRD.md` → `NFR.md` → `SOLUTION_DESIGN.md` → `PLAN.md` → `GLOSSARY.md` → `PROJECT_WORKFLOW.md`.

## Renvois — quel document est canonique pour quoi

| Sujet | Document canonique |
|---|---|
| Produit, publics, capacités, exigences fonctionnelles de haut niveau, hors périmètre | `PRD.md` |
| Comportement détaillé d'un domaine livré (le « FRD ») | `functional-specs/ws-func-NN-*.md` |
| Qualité, risques, dépendances | `NFR.md` |
| Workstreams, architecture, schéma, ADR, questions ouvertes techniques | `SOLUTION_DESIGN.md` |
| Ordre des Epics, MoSCoW, prochaine action | `PLAN.md` |
| Sens d'un terme | `GLOSSARY.md` |
| Cycle de travail, suivi, définition du « terminé » | `PROJECT_WORKFLOW.md` |
| Statut de chaque user story | `execution/EPIC_EXECUTION.md` |
| Structure du code, conventions de nommage | `_ARCHITECTURE_EXPLAINED.md` |

**Où va une règle quand un travail en produit une.** Une règle ne vit jamais uniquement dans une revue, et une revue n'est jamais une lecture obligatoire pour faire le travail.

| Ce que le constat s'est révélé être | Où va la règle |
|---|---|
| ce qu'est le produit, ou pour qui il est | `PRD.md` |
| un niveau de qualité, un risque, une dépendance | `NFR.md` |
| une décision ou une contrainte d'architecture | `SOLUTION_DESIGN.md`, sous forme d'ADR |
| notre façon de travailler, ou ce que « terminé » veut dire | `PROJECT_WORKFLOW.md` |
| comment un Workstream se comporte / est construit | sa paire de specs fonctionnelle / technique |
| ce que veut dire un mot | `GLOSSARY.md` |
| quelque chose qu'aucune session ne doit rater | ce fichier |
| une pratique transposable à un autre projet | `learnings/` |
| rien au-delà de la correction elle-même | cela reste dans la revue |

**Seule exception : le travail en cours.** Tant qu'un Epic est ouvert, ses règles et questions ouvertes vivent dans `project-docs/execution/epic-NNN-*/epic-NNN-refinement.md`. À la clôture, elles déménagent.

## Conventions

- **Langue :** la prose est en français ; les chemins, les noms de fichiers et tous les identifiants de code sont en anglais.
- **Dossiers historiques** (`reviews/`, `learnings/`) : fichiers `NN-nom.md`, numéro attribué une fois et jamais réattribué. Les exemples `learnings/01`–`03` viennent du kit ; les nôtres commencent à `04`.
- **Frontmatter :** chaque fichier markdown porte `created` et `updated` en UTC ; `updated` est estampillé par `.githooks/pre-commit`, jamais à la main.
- **Pas d'invention :** l'agent ne remplit jamais un document fondateur à la place de l'équipe ; il pose les questions, attend la réponse, puis rédige.
- **Epics séquentiels.** Un seul Epic actif à la fois, dans l'ordre de `PLAN.md` ; les deux membres travaillent en parallèle sur des user stories différentes.
- **Suivi sur GitHub.** User story = issue, Epic = Milestone, tableau Projects « CUFDC » n° 4. L'agent ne déplace jamais une issue sur le tableau et ne marque jamais une user story comme terminée de lui-même. Détail : `project-docs/PROJECT_WORKFLOW.md`.
- **Le serveur décide des droits.** Chaque route de l'API est **soit publique, soit protégée** par `require_roles(...)` (un test échoue sinon) ; les règles plus fines restent dans la BLL ; masquer un bouton ou un menu ne suffit jamais. Les menus de l'interface suivent le tableau de `functional-specs/ws-func-01-accounts-and-access.md`.
- **Chaque table est journalisée ou exemptée** (`EXEMPT_TABLES`, avec sa raison) ; un test échoue sinon (US-003).
- **Rien ne s'efface sans trace.** Toute modification et toute suppression passe par le journal (qui, quoi, quand, avant, après) ; une information enregistrée ne se modifie ou ne se supprime que par l'administrateur, directement ou à la suite d'une demande de correction (`PRD.md` §2 et §7) ; **supprimer masque une fiche, jamais ne l'efface**, et seulement si rien n'en dépend (`functional-specs/ws-func-05-traceability.md`) ; cinq exceptions voulues : ajuster une demande de formation (ses dates comprises, que sa session suit), déclarer une session échouée (jusqu'à la veille de son premier jour), retirer un inscrit absent avec un motif, organiser les horaires d'une session dans sa grille, préparer l'horaire type d'une formation (`PRD.md` §2).
- **Attention aux homonymes** : session de formation / session de connexion, demande de formation / demande de correction, chef de service du CUFDC / chef du service demandeur (`GLOSSARY.md`).
- **Base de données :** tables et champs en anglais, noms de tables au pluriel en `snake_case` ; horodatages en UTC (ISO-8601 avec `Z`), convertis en heure locale dans l'interface seulement.

## Confidentialité

Les **données personnelles des participants** (NIF, CIN, téléphone) ne sont visibles, une fois saisies, que du **coordonnateur** et de l'**administrateur informatique**. Le formateur ne voit que les noms de ses participants. L'application reste sur le réseau interne de l'AAN. Détail : `PRD.md` §5 et §7, `NFR.md` § Sécurité.
