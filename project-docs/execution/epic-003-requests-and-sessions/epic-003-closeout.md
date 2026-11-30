---
created: 2026-11-30T00:00:00Z
updated: 2026-11-30T15:58:03Z
---

# Clôture de l'Epic 003 — Demandes et planification

**Workstream :** WS-03 Demandes et planification ; contributions à WS-05 (le journal), WS-02 (« Mes modules ») et WS-01 (droits et menus)
**Statut :** ✅ Terminé — clos le 2026-11-30
**Objectif :** le coordonnateur enregistre les demandes validées et planifie les sessions dans l'application plutôt que sur papier.

Ce document fige ce que l'Epic a livré.
- **Le détail, user story par user story,** vit dans `project-docs/execution/EPIC_EXECUTION.md` et dans le fichier de chacune.
- **Le comportement et l'implémentation,** consolidés, sont dans `functional-specs/ws-func-03-requests-and-planning.md` et `technical-specs/ws-tech-03-requests-and-planning.md`.

## User stories livrées

| User story | Titre | Spec |
|---|---|---|
| US-014 | Demandes de formation | [US-014.md](US-014.md) |
| US-015 | Sessions | [US-015.md](US-015.md) |
| US-016 | Horaires des sessions | [US-016.md](US-016.md) |
| US-017 | Calendrier des sessions | [US-017.md](US-017.md) |

Les 4 user stories sont ✅ Terminé ; vérifiées sur le serveur de test et validées par l'administrateur informatique le 2026-11-30.

## Suivi

- Milestone « Epic 3 — Demandes et planification » : 4 issues sur 4 fermées (#26 à #29). Milestone fermé le 2026-11-30.
- Pull request fusionnée : [#30](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/30) (affinage, user stories, US-014 à US-017), le 2026-11-30.

## Bilan pour l'équipe

### Livré

**Le parcours d'une formation, de la demande à l'horaire, est dans l'application** (`PRD.md` §3, étapes 1 à 3).
- La secrétaire, le coordonnateur et le chef de service enregistrent une **demande de formation** dès sa réception. Le coordonnateur la **valide** ou la **refuse** ; la secrétaire et le coordonnateur peuvent l'ajuster.
- Le coordonnateur **planifie une session** depuis une demande validée ou depuis une formation, la **reporte** ou l'**annule** ; une session passée peut s'enregistrer, pour une formation déjà donnée.
- Les chefs de service et le coordonnateur arrangent les **horaires** en créneaux, avec « répéter chaque jour ouvrable » et un **avertissement** quand un formateur est pris deux fois.
- Le menu « Sessions et calendrier » ouvre un **calendrier par mois**, filtré par domaine et par statut, et une liste sur téléphone.
- Chaque formateur voit ses **prochains créneaux** dans « Mes modules ».
- Chaque demande et chaque session a son historique, en phrases.

Vérifié sur le serveur de test le 2026-11-30 : les quatre user stories sont conformes.

### Qui a fait quoi

| Personne | Rôle dans l'Epic |
|---|---|
| `jccarlbens` | Auteur et administrateur informatique : réponses de l'affinage (Q1 à Q12, et celles de chaque user story), construction avec l'agent (commits à son nom), fusion de la pull request, tests sur le serveur et validation (2026-11-30) |
| `caleb17` | Relecteur demandé sur la pull request #30 |

Les issues n'avaient pas de personne assignée.

### Décisions

| Décision | Pourquoi |
|---|---|
| **Une demande s'enregistre dès sa réception**, en attente, puis validée ou refusée (Q2) | La vue d'ensemble de l'Epic 6 devra montrer les demandes en attente |
| **Deux exceptions voulues** à « seul l'administrateur modifie » : ajuster une demande ; reporter ou annuler une session (Q3) | Ce sont des gestes de tous les jours, pas des corrections ; chaque changement reste au journal |
| **Une décision sur une demande est définitive** ; l'administrateur seul la corrige (US-014) | Le coordonnateur valide une fois ; une erreur se corrige comme les autres |
| **Durée d'une session indéterminée**, dates passées permises (US-015) | Une formation peut durer trois mois, et il faut pouvoir saisir celles déjà données |
| **« Terminée » se déduit** de la date de fin, dans le calendrier de l'AAN (US-015) | Rien à mettre à jour chaque nuit ; l'Epic 4 s'appuiera sur cette date |
| **Modifier ou retirer un créneau : l'administrateur seul** (US-016) | Les deux seules exceptions restent celles de `PRD.md` §2 |
| **Reporter une session décale ses créneaux**, ou refuse si l'un déborde (US-016) | Les horaires suivent la session sans tout ressaisir |
| **Chevauchement : un avertissement, pas un refus** (Q12) | Le CUFDC garde la main sur ses cas particuliers |
| **Le calendrier montre les sessions, pas les créneaux ; 3 par case** (US-017) | Une longue session ne doit pas noyer les autres |
| **Dates et heures prévues sans fuseau**, « aujourd'hui » selon Port-au-Prince (E3-8, US-014) | Une session de 8 h à 12 h reste de 8 h à 12 h ; le soir, l'UTC est déjà au lendemain |
| **« Prochains créneaux » sans le nom de la formation** sur chaque ligne (US-017, 2026-11-30) | Le module est déjà rangé sous le titre de sa formation ; écart avec la décision 6, accepté |

### Surprises

Ce qu'on croyait, et qui s'est révélé faux. Le détail est dans les notes de réalisation ; il n'y a pas eu de fichier dans `reviews/`.
- **« Aujourd'hui » n'est pas le même jour en UTC et à Port-au-Prince** : le soir, une demande reçue le jour même aurait été refusée comme « dans le futur ». Le serveur et l'interface calculent maintenant la date dans le fuseau de l'AAN (US-014).
- **Le journal ne savait pas écrire une heure** : aucun créneau ne pouvait s'enregistrer. Le test d'intégration l'a trouvé avant toute livraison (US-016).
- **Le journal racontait des créneaux ajoutés ensemble dans le désordre** ; ils s'enregistrent maintenant un par un, dans l'ordre des dates (US-016).
- **« Mercredi 9 Décembre »** : la classe `capitalize` mettait une majuscule à chaque mot ; seule la première lettre en prend une maintenant (US-016).
- **Un test de US-012 échouait de temps en temps** : l'aide qui fabrique un fichier ZIP de test prenait l'heure courante. Elle utilise une date fixe (US-017).
- **L'affinage de l'Epic citait deux statuts de session pour le filtre du calendrier** ; il y en a trois, puisque « terminée » se déduit (US-017, décision 3).

### Points ouverts

- **La liste des services de l'AAN** n'a toujours pas été fournie : le service demandeur se saisit en texte libre (Q4).
- **Les salles ne sont pas suivies** : deux sessions peuvent occuper la même salle sans avertissement (`PRD.md` §13).
- **Le formateur n'ouvre pas la fiche d'une session** ; il ne voit que ses créneaux des 30 prochains jours.
- **Le calendrier ne montre pas les heures** : elles sont sur la fiche de chaque session.

### Ensuite

**L'Epic 4, participants et suivi** (`epic-004-participants-and-tracking`, WS-04) : les participants, les inscriptions dans une session, les présences, les notes sur 100 et la remise des attestations. Il s'appuiera sur les sessions de cet Epic, et sur le statut « terminée » (après lui, seul l'administrateur ajoute un participant).

## Contributions à d'autres Workstreams

- **WS-05, le journal :** sa paire de specs est mise à jour (`ws-func-05-traceability.md`, `ws-tech-05-traceability.md`).
  - Deux nouveaux genres d'historique : `training_requests` et `training_sessions` ; les créneaux s'inscrivent sous leur session.
  - Le journal sait écrire une heure ; des lignes écrites ensemble s'enregistrent une par une quand leur ordre compte.
- **WS-02, « Mes modules » :** les prochains créneaux sous chaque module ; renvoi ajouté dans `ws-func-02-trainings-and-modules.md`.
- **WS-01, droits et menus :** les menus « Demandes de formation » et « Sessions et calendrier » mènent désormais à de vrais écrans. Le test des droits vérifie les rôles exacts des nouvelles routes.

## Contrôle de `PRD.md`, `SOLUTION_DESIGN.md` et `GLOSSARY.md`

Validé par l'administrateur le 2026-11-30 :
- `PRD.md` §3, étape 1 : la demande est **enregistrée dès sa réception**, puis validée ou refusée (le texte disait « validée puis enregistrée ») ; étape 2 : « dates de début et de fin » au lieu de « date et période » ;
- `PRD.md` §5 : la ligne « Enregistrer ou ajuster une demande » est scindée en trois (enregistrer, ajuster, valider ou refuser) ; le chef de service enregistre sans ajuster ;
- `PRD.md` §6 « Demandes et planification » : déclencheur de l'enregistrement corrigé ; trois capacités ajoutées (valider ou refuser une demande, reporter ou annuler une session, consulter le calendrier) ;
- `GLOSSARY.md`, **Demande de formation** : enregistrée dès sa réception, puis validée ou refusée ;
- `SOLUTION_DESIGN.md` §2 : WS-03 couvre aussi le calendrier ; §6, fiche Session : reportée ou annulée par le coordonnateur **ou l'administrateur**.

Le reste de `SOLUTION_DESIGN.md` §6 (demandes, sessions, créneaux, dates sans fuseau) avait été tenu à jour par US-014 à US-016 : relu, rien d'obsolète. `AGENTS.md` (phase actuelle) et `PLAN.md` (prochaines étapes) sont mis à jour avec la clôture.

## Où sont allées les règles de l'affinage

Voir la fin de [epic-003-refinement.md](epic-003-refinement.md).
