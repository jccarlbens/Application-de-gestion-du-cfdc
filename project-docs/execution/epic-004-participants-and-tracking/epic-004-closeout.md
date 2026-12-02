---
created: 2026-12-02T00:00:00Z
updated: 2026-12-02T15:41:33Z
---

# Clôture de l'Epic 004 — Participants et suivi

**Workstream :** WS-04 Participants et suivi ; contributions à WS-05 (le journal), WS-01 (menus) et WS-02 (« Mes modules »)
**Statut :** ✅ Terminé — clos le 2026-12-02
**Objectif :** pour chaque session, on sait qui y a participé.

Ce document fige ce que l'Epic a livré.
- **Le détail, user story par user story,** vit dans `project-docs/execution/EPIC_EXECUTION.md` et dans le fichier de chacune.
- **Le comportement et l'implémentation,** consolidés, sont dans `functional-specs/ws-func-04-participants-and-tracking.md` et `technical-specs/ws-tech-04-participants-and-tracking.md`.

## User stories livrées

| User story | Titre | Spec |
|---|---|---|
| US-018 | Inscrire des participants | [US-018.md](US-018.md) |
| US-019 | Écran « Participants » | [US-019.md](US-019.md) |
| US-020 | Participants du formateur | [US-020.md](US-020.md) |

Les 3 user stories sont ✅ Terminé ; vérifiées sur le serveur de test et validées par l'administrateur informatique le 2026-12-02.

## Suivi

- Milestone « Epic 4 — Participants et suivi » : 3 issues sur 3 fermées (#32 à #34). Milestone fermé le 2026-12-02.
- Pull requests fusionnées : [#35](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/35) (création et affinage de l'Epic, US-018), [#36](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/36) (US-019), [#37](https://github.com/jccarlbens/Application-de-gestion-du-cfdc/pull/37) (US-020).
- **Un incident de suivi :** la PR #36 a été fusionnée une seconde fois à la place de la #37 ; la #37 est restée ouverte un moment, et la branche a été reconstruite à partir du travail poussé (sans poussée forcée). Rien n'a été perdu ; US-020 a été testée une fois la #37 réellement fusionnée.

## Bilan pour l'équipe

### Livré

**Chaque session sait qui l'a suivie.**
- La secrétaire, le coordonnateur et le chef de service **inscrivent** les participants sur la fiche d'une session. Ils retrouvent une personne déjà enregistrée par son CIN, son NIF ou son nom, **sans voir ses numéros**, ou remplissent sa fiche (téléphone avec son pays). Le formulaire se vide après chaque inscription.
- Une personne inscrite est **réputée présente** ; un absent est **retiré avec un motif**.
- L'écran **« Participants »** liste tout le monde, avec une recherche par nom ou par numéro, et la fiche de chaque personne avec ses sessions et son historique. L'administrateur corrige une fiche.
- Le formateur voit, dans **« Mes sessions »**, ses sessions, ses créneaux et les **seuls noms** des inscrits.
- Le NIF, le CIN et le téléphone ne sont visibles que du coordonnateur et de l'administrateur : à l'écran, dans les réponses du serveur et dans l'historique.

Vérifié sur le serveur de test le 2026-12-02 : les trois user stories sont conformes.

### Qui a fait quoi

| Personne | Rôle dans l'Epic |
|---|---|
| `jccarlbens` | Auteur et administrateur informatique : réponses de l'affinage (dont le retrait des notes et des attestations), construction avec l'agent (commits à son nom), fusion des pull requests, tests sur le serveur et validation (2026-12-02) |
| `caleb17` | Relecteur demandé sur les pull requests #35, #36 et #37 |

Les issues n'avaient pas de personne assignée.

### Décisions

| Décision | Pourquoi |
|---|---|
| **Notes, évaluations, attestations et certificats hors de la V1** (2026-11-30) | Recentrer la V1 sur qui a suivi quelle formation ; ces documents restent sur papier |
| **Inscrit = présent ; un absent est retiré avec un motif**, par ceux qui inscrivent (troisième exception voulue) | Pas de relevé de présence à tenir ; le retrait garde une trace et sa raison |
| **Réinscrire une personne retirée : l'administrateur seul** | Revenir sur un retrait est une correction |
| **NIF et CIN : 10 chiffres, uniques** ; le NIF s'écrit 000-000-000-0 | Reconnaître la même personne d'une session à l'autre |
| **Retrouver par numéro sans le montrer** | La secrétaire saisit les données personnelles mais ne les revoit pas (`PRD.md` §7) |
| **Téléphone avec le choix du pays**, vérifié par la bibliothèque de Google | Des participants externes peuvent avoir un numéro étranger |
| **Le serveur masque**, pas seulement l'écran | Un écran qui cache un champ ne protège rien |
| **« Mes sessions » : les noms seuls** | Le formateur ne voit jamais les données personnelles |
| **Pas de chiffrement en base dans la V1** | Droits, masquage et réseau interne suffisent pour l'instant ; inscrit dans `NFR.md` |

### Surprises

Ce qu'on croyait, et qui s'est révélé faux. Le détail est dans les notes de réalisation ; il n'y a pas eu de fichier dans `reviews/`.
- **Le journal n'a pas de place pour un motif** : un retrait qui supprimait l'inscription aurait perdu sa raison. L'inscription est marquée « retirée » à la place (US-018).
- **Un doublon de numéro levait une erreur brute** : la base refuse dès l'écriture de la fiche, avant l'enregistrement final ; la traduction en français a dû remonter d'un cran (US-018).
- **La fiche d'un participant restait sur « Chargement… »** : un import manquait dans la route, et aucun test ne passait par elle. Trouvé par le parcours dans Chromium ; un test de route existe maintenant (US-019).
- **La couche `pages` a atteint le seuil de Steiger** (20 tranches) : deux pages ont été regroupées à chaque fois (`participants`, `trainer-space`) (US-019, US-020).
- **Une commande de déplacement (`git mv -k`) n'a rien fait sans le dire**, et un fichier a été supprimé avec son dossier ; il a été réécrit (US-019).

### Points ouverts

- **Pas d'import de liste** (Excel) : les participants se saisissent un par un.
- **Fusionner deux fiches** d'une même personne n'est pas prévu.
- **La couche `pages` est à 20 tranches** : la prochaine page demandera de regrouper, ou de décider un regroupement par domaine.
- **Pas de chiffrement** du NIF, du CIN et du téléphone en base (`NFR.md` § Sécurité).

### Ensuite

**L'Epic 5, demandes de correction** (`epic-005-corrections`, WS-05) : demander une modification ou une suppression, et sa validation par l'administrateur, avec l'historique visible. Il remplacera les corrections directes de l'administrateur que les Epics 2 à 4 avaient permises en attendant.

## Contributions à d'autres Workstreams

- **WS-05, le journal :** sa paire de specs est mise à jour. Le genre `participants` est lisible ; les champs personnels (NIF, CIN, téléphone) sont masqués pour les autres rôles ; les inscriptions s'inscrivent sous leur session.
- **WS-01, menus :** « Participants » mène à son écran ; « Mes sessions » est ajouté pour le formateur (`ws-func-01-accounts-and-access.md`).
- **WS-02, « Mes modules » :** la page vit désormais dans la tranche `pages/trainer-space`, à la même adresse.

## Contrôle de `PRD.md`, `SOLUTION_DESIGN.md`, `NFR.md`, `GLOSSARY.md` et `PLAN.md`

Validé par l'administrateur le 2026-12-02 :
- `PRD.md` §6 « Participants et inscriptions » : téléphone « facultatif, avec son pays » ; deux capacités ajoutées (retrouver et consulter un participant ; voir ses sessions, pour le formateur) ;
- `PRD.md` §6 « Consultation » et `PLAN.md` (Epic 6) : un participant se retrouve déjà par nom ou numéro ; la recherche par formation et par période vient avec l'Epic 6 ;
- `NFR.md` § Sécurité : pas de chiffrement des données personnelles en base dans la V1, et ce qui les protège ;
- `GLOSSARY.md`, **Formateur** : ses sessions et les seuls noms de leurs inscrits.

Le retrait des notes et des attestations avait été reporté dans `PRD.md`, `GLOSSARY.md`, `SOLUTION_DESIGN.md`, `NFR.md` et `PLAN.md` le 2026-11-30. `SOLUTION_DESIGN.md` §6 avait été tenu à jour par US-018 : relu, rien d'obsolète.

## Où sont allées les règles de l'affinage

Voir la fin de [epic-004-refinement.md](epic-004-refinement.md).
