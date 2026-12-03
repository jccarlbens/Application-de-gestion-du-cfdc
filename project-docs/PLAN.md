---
created: 2026-11-09T00:00:00Z
updated: 2026-12-03T20:40:54Z
---

# PLAN.md — CUFDC

**Répond à :** dans quel ordre, regroupé en quels Epics ?
**Dépend de :** `SOLUTION_DESIGN.md` pour les identifiants de Workstream.

> **Statut : V1 du plan, validée par l'utilisateur le 2026-11-10.** Aucune échéance n'est encore fixée par la direction du CUFDC.

> **Rappel de vocabulaire (générique — voir aussi `GLOSSARY.md` § Workstream, Epic et Milestone) :**
> - **Epic** = *quand, et quelle quantité à la fois*. Étape de construction séquentielle et bornée dans le temps, regroupant un ou plusieurs Workstreams (définis dans `SOLUTION_DESIGN.md`). Identifiant `epic-NNN-name` (dossier à trois chiffres).
> - **User story** = l'unité concrète de travail à l'intérieur d'un Epic. Identifiant `US-NNN`, séquentiel sur tout le projet, jamais remis à zéro par Epic.
> - **Milestone** = ce qui est livré — la représentation GitHub d'un Epic, dès lors qu'un outil de suivi est utilisé.

---

## Vue d'ensemble des Epics

> 1. Dans quel ordre les domaines fonctionnels seront-ils réellement travaillés, et pourquoi cet ordre ?
> 2. Un Epic est-il bloqué par l'achèvement d'un autre ?
> 3. Deux Epics pourraient-ils véritablement avancer en parallèle, ou le séquentiel est-il réellement nécessaire ici — et pourquoi ?

| Ordre | Epic | Workstreams | Priorité | Statut |
|---|---|---|---|---|
| 1 | `epic-001-setup-and-access` — Epic 1 — Mise en place et accès | WS-01, WS-05 (journal) | Must | ✅ Terminé — clos le 2026-11-17, voir `execution/EPIC_EXECUTION.md` |
| 2 | `epic-002-trainings-and-modules` — Epic 2 — Formations et modules | WS-02 | Must | ✅ Terminé — clos le 2026-11-23, voir `execution/EPIC_EXECUTION.md` |
| 3 | `epic-003-requests-and-sessions` — Epic 3 — Demandes et planification | WS-03 | Must | ✅ Terminé — clos le 2026-11-30, voir `execution/EPIC_EXECUTION.md` |
| 4 | `epic-004-participants-and-tracking` — Epic 4 — Participants et suivi | WS-04 | Must | ✅ Terminé — clos le 2026-12-02, voir `execution/EPIC_EXECUTION.md` |
| 5 | `epic-005-corrections` — Epic 5 — Demandes de correction | WS-05 | Must | ✅ Terminé — clos le 2026-12-02, voir `execution/EPIC_EXECUTION.md` |
| 6 | `epic-007-pre-production-security` — Epic 7 — Sécurité avant la mise en service | WS-01 | Must | ✅ Terminé — clos le 2026-12-03 (avancé avant l'Epic 6), voir `execution/EPIC_EXECUTION.md` |
| 7 | `epic-006-overview-search-export` — Epic 6 — Vue d'ensemble, recherche et export | WS-06 | Must | ✅ Terminé — clos le 2026-12-03, voir `execution/EPIC_EXECUTION.md` |
| 8 | `epic-008-v1-adjustments` — Epic 8 — Ajustements de la V1 | WS-01 à WS-06, selon l'ajustement | Must | ⏳ Pas démarré — créé le 2026-12-03, en attente du premier ajustement |

**L'Epic 8 a été ajouté le 2026-12-03, à la clôture de l'Epic 6**, à la demande de l'utilisateur : la V1 est construite, mais l'équipe veut pouvoir encore ajuster l'application. Chaque ajustement y devient une user story, affinée et validée comme les autres ; l'Epic se clôt à la mise en service.

**L'Epic 7 a été ajouté le 2026-11-17, à la clôture de l'Epic 1.** La double authentification par email (US-005), le mot de passe oublié (US-006) et le SMS (US-008) y sont reportés pour avancer sur le métier. Il devait venir en dernier ; **le 2026-12-03, l'utilisateur l'a avancé avant l'Epic 6**, et la double authentification y a été remplacée par un email à chaque connexion (`execution/epic-007-pre-production-security/epic-007-refinement.md`). Il doit être terminé avant la mise en service.

**Pourquoi cet ordre.** Chaque Epic s'appuie sur le précédent : on ne planifie pas de session sans formation, on n'inscrit pas de participant sans session, et la vue d'ensemble n'a de sens qu'une fois les données saisies. **Le journal des modifications est construit dès l'Epic 1** : chaque modification doit laisser une trace (`PRD.md` §7), et un journal ajouté à la fin laisserait échapper tout ce qui a été construit avant.

**Séquentiel, à deux.** Les Epics se suivent, un seul est actif à la fois. L'auteur et son partenaire de travail avancent **en parallèle sur des user stories différentes** de l'Epic actif.

## Tâches à accomplir — référence

Repris de `PRD.md` §4, qui reste la source.

| Rôle | Tâche à accomplir | Epics |
|---|---|---|
| Secrétaire | Tenir à jour les formations à venir et leurs participants | 2, 3, 4 |
| Coordonnateur | Avoir une vue d'ensemble de l'unité | 3, 6 |
| Chef de service du CUFDC | Suivre les formations, superviser cours et formateurs, organiser les horaires | 2, 3, 6 |
| Formateur | Voir ses modules et leurs documents | 2 |
| Administrateur informatique | Jouer le rôle de sentinelle : comptes, corrections, documents | 1, 2, 5 |
| Tous | Une application simple à utiliser | tous |

> 1. Chaque tâche à accomplir correspond-elle à exactement un Epic, ou l'une d'elles s'étend-elle sur plusieurs ?

## Priorisation MoSCoW

> 1. Pour chaque tâche à accomplir, qu'est-ce qui est vraiment *Must-have* (indispensable), par opposition à *Should* (souhaitable), *Could* (possible) ou *Won't* (exclu) pour la V1 ?
> 2. Quel est le coût de s'être trompé sur quelque chose marqué indispensable et qui se révèle inutile ?
> 3. Y a-t-il quelque chose marqué exclu dont on risque quand même de vous parler — et qui vaut d'être énoncé explicitement plutôt qu'abandonné en silence ?

Il n'y a pas de MVP (`PRD.md` §11) : **toutes les capacités du PRD sont Must**.

| Priorité | Contenu |
|---|---|
| **Must** | Toutes les capacités de `PRD.md` §6, dont l'email à chaque connexion et le mot de passe oublié |
| **Abandonné** | La double authentification, par email (Must) et par SMS (Should), abandonnée le 2026-12-03 au profit d'un email à chaque connexion (Epic 7) |
| **Won't (V1)** | Le mode hors ligne, une application mobile, les comptes et convocations des participants, les notes, évaluations, attestations et certificats, les notifications, les liens avec d'autres systèmes de l'AAN, l'accès depuis internet (`PRD.md` §13) |

## Détail par Epic

> **Questions à se poser, pour chaque Epic :**
> 1. Que livre cet Epic que le précédent ne livrait pas ?
> 2. Quel ou quels Workstreams touche-t-il principalement ?
> 3. Quel est l'objectif en une phrase qu'une partie prenante pourrait répéter correctement ?

### `epic-001-setup-and-access` — Must — ✅ clos le 2026-11-17
A posé le socle (Docker Compose, GitHub Actions, serveur de test sur Render et Neon) et livré les comptes, la connexion par badge et mot de passe, le blocage, la déconnexion automatique, les droits et menus par rôle, l'écran des comptes et le **journal des modifications**. La double authentification et le mot de passe oublié sont passés à l'Epic 7. Bilan : `execution/epic-001-setup-and-access/epic-001-closeout.md` ; comportement : `functional-specs/ws-func-01-accounts-and-access.md` et `ws-func-05-traceability.md`.

### `epic-002-trainings-and-modules` — Must — ✅ clos le 2026-11-23
A livré le catalogue (domaines et sous-domaines, formations), les modules et leurs formateurs, les documents de cours et « Mes modules ». Bilan : `execution/epic-002-trainings-and-modules/epic-002-closeout.md` ; comportement : `functional-specs/ws-func-02-trainings-and-modules.md`.

### `epic-003-requests-and-sessions` — Must — ✅ clos le 2026-11-30
A livré les demandes de formation (en attente, validées ou refusées), les sessions (planifiées, reportées, annulées), leurs horaires en créneaux, le calendrier par mois et les prochains créneaux du formateur dans « Mes modules ». Bilan : `execution/epic-003-requests-and-sessions/epic-003-closeout.md` ; comportement : `functional-specs/ws-func-03-requests-and-planning.md`.

### `epic-004-participants-and-tracking` — Must — ✅ clos le 2026-12-02
A livré les participants et leurs inscriptions (inscrit = présent ; un absent est retiré avec un motif), l'écran « Participants » et « Mes sessions » du formateur. Les notes et les attestations sont hors de la V1. Bilan : `execution/epic-004-participants-and-tracking/epic-004-closeout.md` ; comportement : `functional-specs/ws-func-04-participants-and-tracking.md`.

### `epic-005-corrections` — Must — ✅ clos le 2026-12-02
A livré les demandes de correction (demander, suivre, annuler ; valider ou refuser par l'administrateur) et les fiches supprimées (masquées, jamais effacées, restaurables). Bilan : `execution/epic-005-corrections/epic-005-closeout.md` ; comportement : `functional-specs/ws-func-05-traceability.md`.

### `epic-006-overview-search-export` — Must — ✅ clos le 2026-12-03
A livré la vue d'ensemble de l'unité (US-027), la recherche des sessions par formation et par période (US-028), l'export Excel et PDF des listes (US-029) et du bilan de la vue d'ensemble (US-030) ; un export contient ce que l'écran montre au rôle. Bilan : `execution/epic-006-overview-search-export/epic-006-closeout.md` ; comportement : `functional-specs/ws-func-06-consultation.md`.

### `epic-007-pre-production-security` — Must — ✅ clos le 2026-12-03
A livré, avant l'Epic 6, le renvoi vers la connexion après le premier mot de passe (US-024), l'avertissement et l'annonce du blocage (US-025), un email à chaque connexion à la place de la double authentification, abandonnée le 2026-12-03 (US-026, qui remplace US-005 et US-008), et le mot de passe oublié (US-006) ; les badges ont tous la forme `B00-00`. Bilan : `execution/epic-007-pre-production-security/epic-007-closeout.md` ; comportement : `functional-specs/ws-func-01-accounts-and-access.md`.

### `epic-008-v1-adjustments` — Must — ⏳ pas démarré
**Workstreams :** WS-01 à WS-06, selon l'ajustement. **Milestone GitHub :** « Epic 8 — Ajustements de la V1 ».
Les ajustements que l'équipe demande après avoir utilisé l'application. **Objectif :** une application que l'équipe juge prête pour la mise en service. Chaque ajustement est une user story (`user-story`, création puis affinage) ; son comportement va dans la paire de spécifications du Workstream qu'il touche.

## Prochaines étapes immédiates

> 1. Utiliser l'application et noter les ajustements souhaités ; chacun devient une user story de l'Epic 8 (`execution/epic-008-v1-adjustments/`).
2. Poser au service informatique de l'AAN les questions Q1 et Q3 de `SOLUTION_DESIGN.md` §15 (Docker, système des serveurs, sortie vers internet pour les emails) : elles conditionnent la mise en service.
3. Avant la mise en service, lancer `rename-badges` sur la base de production si des badges y ont été créés avant la règle `B00-00` (`backend/README.md`).

---
