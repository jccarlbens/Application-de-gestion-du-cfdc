---
created: 2026-12-02T00:00:00Z
updated: 2026-12-03T13:10:34Z
---

# Clôture de l'Epic 005 — Demandes de correction

**Workstream :** WS-05 Corrections et traçabilité ; contributions à WS-01 (menus), WS-02, WS-03 et WS-04 (lectures qui écartent les fiches supprimées)
**Statut :** ✅ Terminé — clos le 2026-12-02
**Objectif :** une erreur se corrige sans jamais effacer de trace.

Ce document fige ce que l'Epic a livré.
- **Le détail, user story par user story,** vit dans `project-docs/execution/EPIC_EXECUTION.md` et dans le fichier de chacune.
- **Le comportement et l'implémentation,** consolidés, sont dans `functional-specs/ws-func-05-traceability.md` et `technical-specs/ws-tech-05-traceability.md`, complétés par cet Epic (le journal y était depuis l'Epic 1).

## User stories livrées

| User story | Titre | Spec |
|---|---|---|
| US-021 | Demander une correction | [US-021.md](US-021.md) |
| US-022 | Traiter les demandes de correction | [US-022.md](US-022.md) |
| US-023 | Supprimer une fiche | [US-023.md](US-023.md) |

Les 3 user stories sont ✅ Terminé ; vérifiées sur le serveur de test et validées par l'administrateur informatique le 2026-12-02.

## Suivi

- Milestone « Epic 5 — Demandes de correction » : 3 issues sur 3 fermées (#39 à #41). Milestone fermé le 2026-12-02.
- Pull requests fusionnées : [#42](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/42) (création et affinage de l'Epic, US-021), [#43](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/43) (US-022 et US-023).
- **Deux fois, une PR annoncée fusionnée ne l'était pas encore** (bloquée faute de CI sur le dernier commit et d'approbation) : la branche a chaque fois été remise sur le travail poussé, sans rien perdre, et la PR suivante a absorbé le travail en cours.

## Bilan pour l'équipe

### Livré

**Une erreur se signale, se traite et se trace ; une fiche en trop se retire sans s'effacer.**
- La secrétaire, le coordonnateur, le chef de service et le formateur **demandent une correction** depuis la fiche (ou, pour le formateur, depuis « Mes modules » et « Mes sessions »), et la suivent dans « Mes demandes de correction ».
- L'administrateur voit les demandes en attente sur son accueil, les **valide** (avec un mot) ou les **refuse** (avec un motif) ; le coordonnateur les lit.
- L'administrateur **supprime** une formation, un module, une demande, une session ou un participant : la fiche est masquée, jamais effacée, et se **restaure** depuis « Fiches supprimées ». Une demande de suppression se traite d'un coup : « Supprimer la fiche et valider ».
- L'historique de chaque fiche raconte les demandes, les décisions, les suppressions et les restaurations ; le texte des demandes y reste privé.

Vérifié sur le serveur de test le 2026-12-02 : les trois user stories sont conformes.

### Qui a fait quoi

| Personne | Rôle dans l'Epic |
|---|---|
| `jccarlbens` | Auteur et administrateur informatique : réponses de l'affinage, construction avec l'agent (commits à son nom), fusion des pull requests, tests sur le serveur et validation (2026-12-02) |
| `caleb17` | Relecteur demandé sur les pull requests #42 et #43 |

Les issues n'avaient pas de personne assignée.

### Décisions

| Décision | Pourquoi |
|---|---|
| **L'administrateur corrige aussi directement** | Il est celui qui valide ; passer par une demande pour lui-même n'ajouterait rien |
| **Une demande est un texte libre** ; rien ne s'applique automatiquement | Les erreurs sont variées ; l'administrateur corrige avec les écrans existants |
| **Le texte d'une demande reste privé** dans l'historique, qui dit seulement le fait | L'historique d'une fiche est lu par tous ses lecteurs, direction comprise |
| **La décision est définitive** | Comme une demande de formation : on ne revient pas sur une décision |
| **Supprimer masque, jamais n'efface**, et seulement si rien ne dépend de la fiche | « Rien ne s'efface sans trace » (`PRD.md` §7) ; une session avec des inscrits ne disparaît pas |
| **Seules les inscriptions actives bloquent un participant** (décidé en construisant) | Un participant ne s'enregistre qu'en s'inscrivant ; sinon aucun doublon ne se serait jamais supprimé |
| **Une fiche se restaure après sa fiche parente** | Une session ne revient pas sous une formation supprimée |
| **Pas de notification** ; un compteur sur l'accueil de l'administrateur | `PRD.md` §6 : aucune notification hors accès |

### Surprises

Ce qu'on croyait, et qui s'est révélé faux. Le détail est dans les notes de réalisation ; il n'y a pas eu de fichier dans `reviews/`.
- **L'historique d'une fiche est lu par tous ses lecteurs**, alors qu'une demande devait rester privée : le mécanisme qui masque déjà le NIF a suffi à masquer le texte (US-021).
- **Valider une demande de suppression n'avait aucun geste derrière** avant US-023 : elle n'a été que refusable entre US-022 et US-023.
- **La règle « même retirées » rendait impossible la suppression de tout participant**, trouvé en construisant US-023 et corrigé avec l'administrateur.
- **Une fiche se lit par de nombreux chemins** (listes, calendrier, recherches, choix des formulaires, pages du formateur, chevauchements, documents) : chacun a dû écarter les fiches supprimées.
- **La couche `pages` est restée au seuil de Steiger** : « Bientôt disponible » a rejoint l'accueil pour faire place à `pages/corrections`.

### Points ouverts

- **Sur une fiche supprimée**, l'administrateur voit encore « Modifier » ou « Ajouter un module » ; le serveur refuse ces gestes avec un message clair.
- **Un identifiant reste pris par une fiche supprimée** : l'intitulé d'une formation, le NIF ou le CIN d'un participant. Il faut la restaurer.
- **Les comptes et les domaines** ne font pas l'objet de demandes de correction (ils sont gérés directement).

### Ensuite

**L'Epic 6, vue d'ensemble, recherche et export** (`epic-006-overview-search-export`, WS-06) : la vue d'ensemble de l'unité, la recherche par formation et par période, l'export Excel et PDF. Puis l'Epic 7, la sécurité avant la mise en service.

## Contributions à d'autres Workstreams

- **WS-01, menus :** « Mes demandes de correction » (secrétaire, coordonnateur, chef de service, formateur) ; « Demandes de correction » ouvert au coordonnateur (`ws-func-01-accounts-and-access.md`).
- **WS-02, WS-03, WS-04 :** les lectures écartent les fiches supprimées ; un bouton « Demander une correction » et, pour l'administrateur, « Supprimer la fiche » sur leurs fiches. Les renvois « en attendant l'Epic 5 » de leurs specs sont mis à jour.

## Contrôle de `PRD.md`, `SOLUTION_DESIGN.md`, `GLOSSARY.md` et `AGENTS.md`

Validé par l'administrateur le 2026-12-02 :
- `PRD.md` §5 : « Supprimer ou restaurer une fiche » (administrateur) ; le formateur demande sur ses modules et ses sessions ;
- `PRD.md` §6 : « Suivre et annuler ses demandes » et « Restaurer une fiche supprimée » ;
- `AGENTS.md`, règle « Rien ne s'efface sans trace » : l'administrateur corrige aussi directement ; supprimer masque une fiche, jamais ne l'efface.

`SOLUTION_DESIGN.md` §6 (Demande de correction, Fiche supprimée) et `GLOSSARY.md` (Fiche supprimée) avaient été tenus à jour pendant l'Epic : relus, rien d'obsolète.

## Où sont allées les règles de l'affinage

Voir la fin de [epic-005-refinement.md](epic-005-refinement.md).
