---
created: 2026-12-03T00:00:00Z
updated: 2026-12-03T20:40:54Z
---

# Clôture de l'Epic 006 — Vue d'ensemble, recherche et export

**Workstream :** WS-06 Consultation
**Statut :** ✅ Terminé — clos le 2026-12-03
**Objectif :** retrouver l'historique d'une formation ou d'un participant en moins de 2 minutes, et sortir un bilan pour la direction.

Ce document fige ce que l'Epic a livré.
- **Le détail, user story par user story,** vit dans `project-docs/execution/EPIC_EXECUTION.md` et dans le fichier de chacune.
- **Le comportement et l'implémentation,** consolidés, sont dans `functional-specs/ws-func-06-consultation.md` et `technical-specs/ws-tech-06-consultation.md`. Les deux ont été créés par cet Epic et couvrent tout WS-06.
- **WS-03 n'a reçu qu'un coin de cet Epic** : la vue « Liste » de l'écran des sessions (US-028), décrite dans `functional-specs/ws-func-03-requests-and-planning.md`, à côté du calendrier. La recherche elle-même est décrite dans la paire WS-06.

**C'est le dernier Epic de la V1.** Les ajustements demandés ensuite vont dans un Epic 8, « Ajustements de la V1 », créé à cette clôture à la demande de l'utilisateur.

## User stories livrées

| User story | Titre | Spec |
|---|---|---|
| US-027 | Voir la vue d'ensemble de l'unité | [US-027.md](US-027.md) |
| US-028 | Rechercher les sessions par formation et par période | [US-028.md](US-028.md) |
| US-029 | Exporter une liste en Excel ou en PDF | [US-029.md](US-029.md) |
| US-030 | Exporter le bilan de la vue d'ensemble | [US-030.md](US-030.md) |

Les 4 user stories sont ✅ Terminé. Chacune a été vérifiée dans Chromium, à travers Nginx, puis validée par l'administrateur informatique le 2026-12-03.

## Suivi

- Milestone « Epic 6 — Vue d'ensemble, recherche et export » : 4 issues sur 4 fermées (#53 à #56, par les pull requests). Milestone fermé le 2026-12-03.
- Pull requests fusionnées :
  - [#57](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/57) : création, affinage et user stories ;
  - [#58](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/58) : US-027 ;
  - [#59](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/59) : US-028 ;
  - [#60](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/60) : US-029 ;
  - [#61](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/61) : US-030.

## Bilan pour l'équipe

### Livré

**La direction et le coordonnateur ont une vue d'ensemble ; tout se retrouve et s'exporte.**
- **La vue d'ensemble** (menu « Vue d'ensemble » : coordonnateur, chef de service, administrateur, direction) montre, pour le mois, le trimestre, l'année ou une période libre :
  - les sessions tenues, les personnes formées (internes et externes), les inscriptions et les demandes reçues ;
  - la répartition par domaine ;
  - les demandes en attente et les sessions des 30 prochains jours.
  La période est dans l'adresse, donc un lien se partage.
- **La recherche des sessions** : une vue « Liste » dans « Sessions et calendrier », filtrée par formation, période libre, domaine et statut, avec le nombre d'inscrits. Les filtres sont dans l'adresse, et le retour depuis une session ramène à la recherche.
- **Les exports Excel et PDF** : la liste des sessions (avec ses filtres), les participants d'une session, l'historique de formation d'un participant, et le bilan de la vue d'ensemble.
  - **Un export contient ce que l'écran montre au rôle** : la secrétaire n'y trouve aucun NIF, CIN ni téléphone.
  - Le PDF porte « AAN — CUFDC », « Édité le … par … » et « Page N / M » ; les accents s'affichent grâce à la police Liberation Sans livrée avec l'application.

Vérifié sur le serveur de test et validé le 2026-12-03.

### Qui a fait quoi

| Personne | Rôle dans l'Epic |
|---|---|
| `jccarlbens` | Auteur et administrateur informatique : réponses de l'affinage (Q1 à Q8, puis celles de chaque user story), construction avec l'agent (commits à son nom), fusion des pull requests, tests sur le serveur et validation (2026-12-03) |
| `caleb17` | Relecteur demandé sur les pull requests #58 à #61 |

Les issues n'avaient pas de personne assignée.

### Décisions

| Décision | Pourquoi |
|---|---|
| **Une personne formée compte une fois**, à la fin d'une session terminée et non annulée ; les inscriptions s'affichent à côté | « Combien de personnes ont été formées » est la question de la direction ; une personne qui suit deux sessions n'est pas deux personnes |
| **Pas de second calendrier** : la vue d'ensemble renvoie à celui des sessions | Un seul calendrier à tenir juste |
| **La recherche est une vue « Liste » de l'écran des sessions**, pas un nouvel écran | Les filtres existaient déjà au calendrier ; la couche `pages` est à sa limite de 20 tranches |
| **Les annulées sont masquées par défaut** dans la liste, comme au calendrier | Une recherche montre ce qui s'est tenu ou va se tenir ; « Tous les statuts » les rend visibles |
| **Un export passe par la lecture de l'écran** | Il ne peut donc pas montrer plus que l'écran : mêmes rôles, mêmes numéros retirés, mêmes fiches supprimées écartées |
| **Une fiche supprimée ne s'exporte pas**, administrateur compris | Elle reste consultable à l'écran ; un fichier qui circule ne doit pas faire revivre ce qui a été retiré |
| **Rien n'est écrit au journal** pour une consultation ou un export | Le journal suit les modifications (ADR 6) |
| **Liberation Sans, livrée dans le dépôt** | L'image Docker n'a aucune police, et sans police embarquée le PDF ne sait écrire ni les accents ni « — » |
| **Le bilan reprend tout l'écran ; les deux listes du jour portent leur date** | Dans le bilan d'un trimestre passé, les demandes en attente et les sessions à venir décrivent le jour de l'édition, pas le trimestre |

### Surprises

Ce qu'on croyait, et qui s'est révélé faux. Le détail est dans les notes de réalisation de chaque user story ; il n'y a pas eu de fichier dans `reviews/`.
- **Une borne seule de période était ignorée sans un mot** par `GET /training-sessions` : « depuis le 1er juillet » rendait toutes les sessions (US-028).
- **Le lien « Sessions » d'une fiche ramenait toujours au calendrier** : le retour depuis une recherche perdait ses filtres (US-028).
- **`/training-sessions/export` était lu comme l'identifiant d'une session** : l'ordre des routeurs compte (US-029).
- **Le module d'export de US-029 ne savait écrire qu'un tableau**, alors que le bilan en a quatre. Le rapport a gagné des sections, et les listes de US-029 produisent les mêmes fichiers qu'avant ; c'est vérifié par une comparaison avant et après (US-030).
- **SQLAlchemy ne savait pas d'où joindre** quand une requête de compte commençait par le domaine ou un agrégat : il fallait un `select_from` explicite (US-027).

### Points ouverts

- **Un fichier exporté quitte l'application** : une fois téléchargé, rien ne contrôle où il va. C'est un risque accepté (`NFR.md` § Risques).
- **Pas de logo dans les PDF** tant que le fichier n'est pas fourni.
- **Pas de graphique** dans le bilan.
- **Restent de la clôture de l'Epic 7** : les alertes de l'administrateur (`PRD.md` §10) et les questions Q1 et Q3 de `SOLUTION_DESIGN.md` §15 (Docker, sortie vers internet des serveurs de l'AAN).

### Ensuite

**L'Epic 8, ajustements de la V1** (`epic-008-v1-adjustments`) : les ajustements que l'équipe demandera après avoir utilisé l'application. Chacun sera une user story, affinée et validée comme les autres. En parallèle, préparer la mise en service (`PLAN.md` § Prochaines étapes immédiates).

## Contrôle de `PRD.md`, `NFR.md`, `SOLUTION_DESIGN.md`, `GLOSSARY.md`, `AGENTS.md` et `README.md`

Validé par l'administrateur le 2026-12-03 :
- **`PRD.md` §6 « Consultation »** : la recherche par formation et par période n'est plus annoncée « avec l'Epic 6 » ; « Exporter » dit qui exporte et ce qu'un export contient.
- **`PRD.md` §7** : un export ne fait jamais sortir des numéros qu'un rôle ne voit pas à l'écran.
- **`NFR.md` § Risques** : un fichier exporté quitte l'application (risque accepté).
- **`SOLUTION_DESIGN.md`** : §2 et §5 (la police) étaient déjà à jour ; rien d'obsolète. La seule trace d'avant l'Epic (« l'envoi des codes », §4) avait été corrigée avec l'affinage (E6-8).
- **`GLOSSARY.md`** : rien à changer. Les mots de l'Epic (vue d'ensemble, bilan, export) gardent leur sens courant, et « session tenue » et « personne formée » sont définis dans `ws-func-06`.
- **`AGENTS.md`** : la ligne de phase.
- **`README.md`** (racine), hors du domaine de l'Epic : il disait encore « Epic 3 en cours », obsolète depuis trois Epics.

## Où sont allées les règles de l'affinage

Voir la fin de [epic-006-refinement.md](epic-006-refinement.md).
