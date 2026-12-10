---
created: 2026-11-09T00:00:00Z
| US-018 | Inscrire des participants | ✅ Terminé | [US-018.md](epic-004-participants-and-tracking/US-018.md) |
| US-019 | Écran « Participants » | ✅ Terminé | [US-019.md](epic-004-participants-and-tracking/US-019.md) |
| US-020 | Participants du formateur | ✅ Terminé | [US-020.md](epic-004-participants-and-tracking/US-020.md) |
updated: 2026-12-09T20:43:00Z
---

# EPIC_EXECUTION.md — CUFDC

**Répond à :** quel est le statut de chaque user story, à l'instant ?
**Dépend de :** `PLAN.md` pour les noms des Epics.

> **Statut : suivi dérivé, non rédigé par réflexion.** Ce fichier se remplit de lui-même à mesure que les Epics de `PLAN.md` sont travaillés et que les user stories se closent — il n'y a rien à rédiger à l'avance ici.
>
> **Contrôle à exécuter, et non contenu à imaginer :**
> 1. Ce tableau est-il encore vrai à l'instant, ou le statut d'une user story a-t-il changé sans que ce fichier soit mis à jour ?
> 2. Chaque Epic de `PLAN.md` a-t-il une section correspondante ici, dans le même ordre ?

---

## Epic 1 — Mise en place et accès

**Dossier :** `epic-001-setup-and-access/`
**Workstreams :** WS-01 Comptes et accès, WS-05 Corrections et traçabilité (le journal seulement)
**Milestone GitHub :** « Epic 1 — Mise en place et accès »
**Statut :** ✅ Terminé — clos le 2026-11-17, voir [epic-001-closeout.md](epic-001-setup-and-access/epic-001-closeout.md). US-005, US-006 et US-008 sont passées à l'Epic 7.

Le socle technique (code de départ, Docker Compose, GitHub Actions, serveur de test) et l'accès sécurisé du personnel du CUFDC : comptes, rôles, connexion par badge, double authentification, blocage, déconnexion automatique, mot de passe oublié, et le journal des modifications.

**Affinage :** [epic-001-refinement.md](epic-001-setup-and-access/epic-001-refinement.md) — clos ; ses règles ont rejoint `functional-specs/ws-func-01-accounts-and-access.md`, `technical-specs/ws-tech-01-accounts-and-access.md` et la paire WS-05 (journal).

**Ordre de construction :** US-001 seule, d'abord ; puis US-002 ; ensuite, en parallèle, US-003 pour un membre, US-004 puis US-005 pour l'autre ; puis US-006 et US-007 en parallèle ; puis US-009 (écran des comptes, sorti de US-002 le 2026-11-13) ; US-008 en dernier (Should).

*Changé le 2026-11-17, à la demande de l'administrateur :* **US-005** (double authentification par email) et **US-006** (mot de passe oublié) passent **après US-007**. Elles restent **obligatoires avant la mise en service** (`PLAN.md`, Must ; `PRD.md` §12) : reportées, pas abandonnées.

| User story | Titre | Statut | Spec |
|---|---|---|---|
| US-001 | Mise en place | ✅ Terminé | [US-001.md](epic-001-setup-and-access/US-001.md) |
| US-002 | Comptes utilisateurs | ✅ Terminé | [US-002.md](epic-001-setup-and-access/US-002.md) |
| US-003 | Journal des modifications | ✅ Terminé | [US-003.md](epic-001-setup-and-access/US-003.md) |
| US-004 | Connexion et session | ✅ Terminé | [US-004.md](epic-001-setup-and-access/US-004.md) |
| US-007 | Droits et navigation par rôle | ✅ Terminé | [US-007.md](epic-001-setup-and-access/US-007.md) |
| US-009 | Écran de gestion des comptes | ✅ Terminé | [US-009.md](epic-001-setup-and-access/US-009.md) |

*Changé le 2026-11-17, à la clôture :* US-005, US-006 et US-008 sont passées à l'**Epic 7 — Sécurité avant la mise en service**, avec leurs fichiers et leurs issues.

---

## Epic 2 — Formations et modules

**Dossier :** `epic-002-trainings-and-modules/`
**Workstream :** WS-02 Formations et modules
**Milestone GitHub :** « Epic 2 — Formations et modules »
**Statut :** ✅ Terminé — clos le 2026-11-23, voir [epic-002-closeout.md](epic-002-trainings-and-modules/epic-002-closeout.md)

Le catalogue des formations, leurs modules et leurs formateurs, et les documents de cours (`PRD.md` §6 « Formations, modules et documents »). **Objectif :** le CUFDC a son catalogue de formations dans l'application, et chaque formateur y retrouve ses modules et ses documents. Comportement et implémentation, une fois livrés : `functional-specs/ws-func-02-*.md` et `technical-specs/ws-tech-02-*.md`.

**Ordre de construction :** US-010 d'abord ; puis US-011 ; ensuite US-012 et US-013 en parallèle (US-013 affiche les documents dès que US-012 est fusionnée).

**Affinage :** [epic-002-refinement.md](epic-002-trainings-and-modules/epic-002-refinement.md) — clos ; ses règles ont rejoint `functional-specs/ws-func-02-trainings-and-modules.md`, `technical-specs/ws-tech-02-trainings-and-modules.md`, `PRD.md`, `GLOSSARY.md` et `SOLUTION_DESIGN.md`.

| User story | Titre | Statut | Spec |
|---|---|---|---|
| US-010 | Catalogue des formations | ✅ Terminé | [US-010.md](epic-002-trainings-and-modules/US-010.md) |
| US-011 | Modules et formateurs | ✅ Terminé | [US-011.md](epic-002-trainings-and-modules/US-011.md) |
| US-012 | Documents de cours | ✅ Terminé | [US-012.md](epic-002-trainings-and-modules/US-012.md) |
| US-013 | « Mes modules » du formateur | ✅ Terminé | [US-013.md](epic-002-trainings-and-modules/US-013.md) |

---

## Epic 3 — Demandes et planification

**Dossier :** `epic-003-requests-and-sessions/`
**Workstream :** WS-03 Demandes et planification
**Milestone GitHub :** « Epic 3 — Demandes et planification »
**Statut :** ✅ Terminé — clos le 2026-11-30, voir [epic-003-closeout.md](epic-003-requests-and-sessions/epic-003-closeout.md)

Les demandes de formation, la planification des sessions, les horaires et le calendrier (`PRD.md` §6 « Demandes et planification »). **Objectif :** le coordonnateur enregistre les demandes validées et planifie les sessions dans l'application plutôt que sur papier. Comportement et implémentation : `functional-specs/ws-func-03-requests-and-planning.md` et `technical-specs/ws-tech-03-requests-and-planning.md`.

**Ordre de construction :** US-014 et US-015 en parallèle (le lien entre une session et une demande se branche en dernier) ; puis US-016 ; puis US-017.

**Affinage :** [epic-003-refinement.md](epic-003-requests-and-sessions/epic-003-refinement.md) — clos ; ses règles ont rejoint `functional-specs/ws-func-03-requests-and-planning.md`, `technical-specs/ws-tech-03-requests-and-planning.md`, la paire WS-05, `PRD.md`, `GLOSSARY.md`, `SOLUTION_DESIGN.md` et `AGENTS.md`.

| User story | Titre | Statut | Spec |
|---|---|---|---|
| US-014 | Demandes de formation | ✅ Terminé | [US-014.md](epic-003-requests-and-sessions/US-014.md) |
| US-015 | Sessions | ✅ Terminé | [US-015.md](epic-003-requests-and-sessions/US-015.md) |
| US-016 | Horaires des sessions | ✅ Terminé | [US-016.md](epic-003-requests-and-sessions/US-016.md) |
| US-017 | Calendrier des sessions | ✅ Terminé | [US-017.md](epic-003-requests-and-sessions/US-017.md) |

---

## Epic 4 — Participants et suivi

**Dossier :** `epic-004-participants-and-tracking/`
**Workstream :** WS-04 Participants et suivi
**Milestone GitHub :** « Epic 4 — Participants et suivi »
**Statut :** ✅ Terminé — clos le 2026-12-02, voir [epic-004-closeout.md](epic-004-participants-and-tracking/epic-004-closeout.md)

Les participants (internes à l'AAN ou externes) et leurs inscriptions dans une session : une personne inscrite est réputée présente, un absent est retiré avec un motif (`PRD.md` §6 « Participants et inscriptions »). Les notes, les évaluations, les attestations et les certificats sont hors de la V1 (décidé le 2026-11-30). **Objectif :** pour chaque session, on sait qui y a participé. Comportement et implémentation : `functional-specs/ws-func-04-participants-and-tracking.md` et `technical-specs/ws-tech-04-participants-and-tracking.md`.

**Ordre de construction :** US-018 d'abord ; puis US-019 et US-020 en parallèle.

**Affinage :** [epic-004-refinement.md](epic-004-participants-and-tracking/epic-004-refinement.md) — clos ; ses règles ont rejoint la paire WS-04, la paire WS-05, `PRD.md`, `GLOSSARY.md`, `SOLUTION_DESIGN.md`, `NFR.md` et `AGENTS.md`.

| User story | Titre | Statut | Spec |
|---|---|---|---|
| US-018 | Inscrire des participants | ✅ Terminé | [US-018.md](epic-004-participants-and-tracking/US-018.md) |
| US-019 | Écran « Participants » | ✅ Terminé | [US-019.md](epic-004-participants-and-tracking/US-019.md) |
| US-020 | Participants du formateur | ✅ Terminé | [US-020.md](epic-004-participants-and-tracking/US-020.md) |

---

## Epic 5 — Demandes de correction

**Dossier :** `epic-005-corrections/`
**Workstream :** WS-05 Corrections et traçabilité
**Milestone GitHub :** « Epic 5 — Demandes de correction »
**Statut :** ✅ Terminé — clos le 2026-12-02, voir [epic-005-closeout.md](epic-005-corrections/epic-005-closeout.md)

Les demandes de modification ou de suppression d'une information enregistrée, et leur validation par l'administrateur informatique, avec l'historique visible (`PRD.md` §6 « Corrections », §7). **Objectif :** une erreur se corrige sans jamais effacer de trace. Le journal des modifications existe depuis l'Epic 1 (US-003) ; cet Epic ajoute la demande et sa validation. Comportement et implémentation : `functional-specs/ws-func-05-traceability.md` et `technical-specs/ws-tech-05-traceability.md`.

**Ordre de construction :** US-021 d'abord ; puis US-022 et US-023 en parallèle (le lien entre une suppression et une demande se branche en dernier).

**Affinage :** [epic-005-refinement.md](epic-005-corrections/epic-005-refinement.md) — clos ; ses règles ont rejoint la paire WS-05, `PRD.md`, `GLOSSARY.md`, `SOLUTION_DESIGN.md` et `AGENTS.md`.

| User story | Titre | Statut | Spec |
|---|---|---|---|
| US-021 | Demander une correction | ✅ Terminé | [US-021.md](epic-005-corrections/US-021.md) |
| US-022 | Traiter les demandes de correction | ✅ Terminé | [US-022.md](epic-005-corrections/US-022.md) |
| US-023 | Supprimer une fiche | ✅ Terminé | [US-023.md](epic-005-corrections/US-023.md) |

---

## Epic 7 — Sécurité avant la mise en service

**Dossier :** `epic-007-pre-production-security/`
**Workstream :** WS-01 Comptes et accès
**Milestone GitHub :** « Epic 7 — Sécurité avant la mise en service »
**Statut :** ✅ Terminé — clos le 2026-12-03, voir [epic-007-closeout.md](epic-007-pre-production-security/epic-007-closeout.md). Construit avant l'Epic 6, à la demande de l'utilisateur.

Ce qui manque encore à l'accès pour passer en production. *Prévu le 2026-11-17 :* la double authentification par email et par SMS, et le mot de passe oublié. *Changé le 2026-12-03 :* la double authentification est **abandonnée** (US-005 et US-008) au profit d'un **email à chaque connexion** (US-026) ; s'y ajoutent deux corrections de la connexion (US-024, US-025). **Tout l'Epic est obligatoire avant la mise en service** (Must).

**Affinage :** [epic-007-refinement.md](epic-007-pre-production-security/epic-007-refinement.md), clos le 2026-12-03 : la double authentification est abandonnée au profit d'un email à chaque connexion, et l'Epic se construit **avant l'Epic 6**.

**Ordre de construction :** US-024 et US-026 en parallèle ; US-025 après US-026 ; US-006 en dernier.

| User story | Titre | Statut | Spec |
|---|---|---|---|
| US-005 | Double authentification par email | ❌ Abandonnée (2026-12-03) | [US-005.md](epic-007-pre-production-security/US-005.md) |
| US-006 | Mot de passe oublié | ✅ Terminé | [US-006.md](epic-007-pre-production-security/US-006.md) |
| US-008 | Double authentification par SMS *(Should)* | ❌ Abandonnée (2026-12-03) | [US-008.md](epic-007-pre-production-security/US-008.md) |
| US-024 | Renvoyer vers la connexion après le premier mot de passe | ✅ Terminé | [US-024.md](epic-007-pre-production-security/US-024.md) |
| US-025 | Prévenir puis annoncer le blocage du compte | ✅ Terminé | [US-025.md](epic-007-pre-production-security/US-025.md) |
| US-026 | Email à chaque connexion, sans double authentification | ✅ Terminé | [US-026.md](epic-007-pre-production-security/US-026.md) |

---

## Epic 6 — Vue d'ensemble, recherche et export

**Dossier :** `epic-006-overview-search-export/`
**Workstream :** WS-06 Consultation
**Milestone GitHub :** « Epic 6 — Vue d'ensemble, recherche et export »
**Statut :** ✅ Terminé — clos le 2026-12-03, voir [epic-006-closeout.md](epic-006-overview-search-export/epic-006-closeout.md) ; le dernier Epic de la V1

La vue d'ensemble de l'unité, la recherche (par formation et par période ; un participant se retrouve déjà par son nom ou son numéro depuis l'Epic 4) et l'export Excel et PDF (`PRD.md` §6 « Consultation », §10). **Objectif :** retrouver l'historique d'une formation ou d'un participant en moins de 2 minutes, et sortir un bilan pour la direction. Comportement et implémentation : `functional-specs/ws-func-06-consultation.md` et `technical-specs/ws-tech-06-consultation.md`.

**Affinage :** [epic-006-refinement.md](epic-006-overview-search-export/epic-006-refinement.md), du 2026-12-03 : questions tranchées, lot de user stories validé.

**Ordre de construction :** US-027 et US-028 en parallèle ; puis US-029 ; US-030 en dernier.

| User story | Titre | Statut | Spec |
|---|---|---|---|
| US-027 | Voir la vue d'ensemble de l'unité | ✅ Terminé | [US-027.md](epic-006-overview-search-export/US-027.md) |
| US-028 | Rechercher les sessions par formation et par période | ✅ Terminé | [US-028.md](epic-006-overview-search-export/US-028.md) |
| US-029 | Exporter une liste en Excel ou en PDF | ✅ Terminé | [US-029.md](epic-006-overview-search-export/US-029.md) |
| US-030 | Exporter le bilan de la vue d'ensemble | ✅ Terminé | [US-030.md](epic-006-overview-search-export/US-030.md) |

---

## Epic 8 — Ajustements de la V1

**Dossier :** `epic-008-v1-adjustments/`
**Workstreams :** WS-01 à WS-06, selon l'ajustement
**Milestone GitHub :** « Epic 8 — Ajustements de la V1 »
**Statut :** 🔄 En cours — créé le 2026-12-03, à la clôture de l'Epic 6 ; US-031 à US-037 créées le 2026-12-09, construites dans cet ordre (US-036 après US-035) ; US-038 créée le même jour à l'affinage de US-033 ; US-039 créée le même jour après la fusion de US-033, construite avant US-038

Les ajustements que l'équipe demande après avoir utilisé l'application (`PLAN.md`). Chacun est une user story, créée puis affinée avant construction ; son comportement va dans la paire de spécifications du Workstream qu'il touche.

| User story | Titre | Statut | Spec |
|---|---|---|---|
| US-031 | Écrire le message d'accueil | ✅ Terminé | [US-031.md](epic-008-v1-adjustments/US-031.md) |
| US-032 | Voir le tableau de bord de l'accueil | ✅ Terminé | [US-032.md](epic-008-v1-adjustments/US-032.md) |
| US-033 | Planifier directement une demande reçue | ✅ Terminé | [US-033.md](epic-008-v1-adjustments/US-033.md) |
| US-034 | Déposer les documents de ses modules | 🟡 En cours | [US-034.md](epic-008-v1-adjustments/US-034.md) |
| US-035 | Organiser l'horaire d'une session en glissant les modules | 🔲 À faire | [US-035.md](epic-008-v1-adjustments/US-035.md) |
| US-036 | Préparer l'horaire type d'une formation | 🔲 À faire | [US-036.md](epic-008-v1-adjustments/US-036.md) |
| US-037 | Réunir les demandes et la planification dans un menu | 🔲 À faire | [US-037.md](epic-008-v1-adjustments/US-037.md) |
| US-038 | Déclarer une session échouée | ✅ Terminé | [US-038.md](epic-008-v1-adjustments/US-038.md) |
| US-039 | Saisir les dates de la formation avec la demande | ✅ Terminé | [US-039.md](epic-008-v1-adjustments/US-039.md) |
