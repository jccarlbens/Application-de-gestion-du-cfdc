---
created: 2026-12-02T00:00:00Z
updated: 2026-12-03T13:10:34Z
---

# Affinage de l'Epic 005 — Demandes de correction

**Statut :** ✅ Clos le 2026-12-02 avec l'Epic ([epic-005-closeout.md](epic-005-closeout.md)). Ce fichier reste comme l'histoire de l'affinage ; **ses règles ont déménagé** (voir la fin).
**Workstream :** WS-05 Corrections et traçabilité.
**Milestone GitHub :** « Epic 5 — Demandes de correction »

> Tant que l'Epic était ouvert, ses règles vivaient ici. Depuis la clôture, **ce fichier n'est plus la référence** : voir « Où sont allées les règles ».

## Périmètre

`PRD.md` §2 (« Qui peut modifier ou supprimer »), §5, §6 « Corrections » et §7 :
- **demander** une modification ou une suppression d'une information déjà enregistrée ;
- la **valider ou la refuser** : l'administrateur informatique seul ;
- garder **l'historique visible** : la demande, la décision, et ce qui a changé.

Le journal des modifications (l'autre moitié de WS-05) existe depuis l'Epic 1 (US-003). Hors de cet Epic : la vue d'ensemble, la recherche et l'export (Epic 6) ; la double authentification (Epic 7).

Attention à l'homonyme : une **demande de correction** n'est pas une **demande de formation** (`GLOSSARY.md`).

## Constats

*Issus de la lecture des documents et du code, le 2026-12-02.*

| Id | Constat | Statut |
|---|---|---|
| E5-1 | **L'administrateur corrige déjà directement**, depuis l'Epic 2, en attendant cet Epic : formations et modules (`PUT`), formateur d'un module, domaines et sous-domaines, décision sur une demande de formation, session terminée (report) et annulée (remise en « planifiée »), créneaux (modifier, retirer), fiche d'un participant, réinscription d'un retiré, comptes. Chaque correction est journalisée. Il faut décider si ces corrections directes restent | Résolu — Q1 |
| E5-2 | **Rien ne se supprime aujourd'hui**, sauf un créneau. Le PRD parle de « demande de suppression » : une formation en double, une session saisie par erreur, un participant enregistré deux fois. Il n'existe aucun mécanisme de suppression ni de fiche « supprimée » | Résolu — Q4 |
| E5-3 | **`SOLUTION_DESIGN.md` §6** décrit la fiche « Demande de correction » : fiche visée, modification ou suppression, changement proposé, demandeur, décision de l'administrateur. Elle ne dit pas si le « changement proposé » est un texte libre ou un champ et sa nouvelle valeur | Résolu — Q2 |
| E5-4 | **Le menu « Demandes de correction »** existe depuis US-007, **pour l'administrateur seul**, et mène à « Bientôt disponible ». Or la secrétaire, le coordonnateur, le chef de service et le formateur peuvent demander (`PRD.md` §5) : il leur faut un endroit pour demander et suivre leurs demandes | Résolu — Q5 |
| E5-5 | **Aucune notification** n'est prévue (`PRD.md` §6) : le demandeur ne saura qu'en ouvrant l'application que sa demande a été traitée | Résolu — Q6 |
| E5-6 | **Le formateur peut demander** (`PRD.md` §5), mais il ne voit que ses modules, leurs documents et ses sessions. Il ne peut viser que ce qu'il voit | Résolu — Q3 |
| E5-7 | **Les écrans ont déjà un panneau « Historique »** commun (WS-05) : la demande et sa décision peuvent s'y lire, si elles s'inscrivent sous la fiche visée | Résolu — Q7 |
| E5-8 | **Nom de la table** : `correction_requests`, pour éviter l'homonyme avec `training_requests` | Constat — décision technique |
| E5-9 | **Les comptes** se gèrent déjà par l'administrateur et le coordonnateur (US-009) : une demande de correction sur un compte n'a pas l'air utile | Résolu — Q3 |

## Questions ouvertes

| # | Question | Recommandation | Réponse |
|---|---|---|---|
| Q1 | **Les corrections directes de l'administrateur** (E5-1) restent-elles ? | **Oui** : l'administrateur est celui qui valide ; ses corrections directes restent, journalisées. Les autres rôles passent par une demande || ✅ Oui (2026-12-02) |
| Q2 | **Forme d'une demande** | **Texte libre** (ce qui est faux, ce qu'il faut à la place) avec un **lien vers la fiche visée**, choisie depuis la fiche elle-même (bouton « Demander une correction »). L'administrateur applique la correction avec les écrans existants, puis **valide** la demande (« corrigée ») ou la **refuse** avec un motif. Pas d'application automatique d'un « champ → nouvelle valeur » || ✅ Oui (2026-12-02) |
| Q3 | **Quelles fiches** peuvent faire l'objet d'une demande ? | Formation, module, demande de formation, session (et ses créneaux), participant, inscription. **Pas** les comptes (déjà gérés par l'administrateur et le coordonnateur), ni les domaines. Le formateur : seulement ses modules et ses sessions || ✅ Oui (2026-12-02) |
| Q4 | **Supprimer** : quoi, et comment ? | Une suppression **masque** la fiche (« supprimée », avec qui, quand, pourquoi), sans effacer la ligne : elle disparaît des listes, l'historique la garde, l'administrateur peut la retrouver. Seulement pour une fiche **sans dépendances** : une formation sans session, une session sans inscrit, une demande de formation sans session, un participant sans inscription, un module sans créneau. Sinon, refus avec un message clair || ✅ Oui (2026-12-02) |
| Q5 | **Où demander et suivre** | Le bouton « Demander une correction » sur chaque fiche visée ; un menu **« Mes demandes de correction »** pour suivre les siennes (en attente, corrigée, refusée et son motif) ; le menu « Demandes de correction » de l'administrateur liste toutes les demandes, en attente d'abord || ✅ Oui (2026-12-02) |
| Q6 | **Prévenir le demandeur** ? | Non (`PRD.md` §6 : aucune notification hors accès) : il voit le statut dans « Mes demandes de correction », et un compteur « N en attente » s'affiche à l'administrateur sur l'accueil || ✅ Oui (2026-12-02) |
| Q7 | **Historique visible** | La demande et sa décision s'inscrivent dans l'**historique de la fiche visée** (« Correction demandée par … », « Correction validée » ou « refusée : motif »), en plus des modifications elles-mêmes || ✅ Oui (2026-12-02) |
| Q8 | **Qui voit une demande** ? | Son demandeur, l'administrateur, et le coordonnateur (qui voit tout) ; pas les autres demandeurs || ✅ Oui (2026-12-02) |
| Q9 | **Retirer sa demande** avant décision ? | Oui : le demandeur l'**annule** tant qu'elle est en attente ; elle reste visible, « annulée » || ✅ Oui (2026-12-02) |

## Lot de user stories proposé

*Validé par l'utilisateur le 2026-12-02.* Les numéros continuent ceux du projet (dernier : US-020).

| Ordre | User story | Périmètre en une ligne | Dépend de |
|---|---|---|---|
| 1 | US-021 Demander une correction | Bouton « Demander une correction » sur les fiches visées ; texte libre ; « Mes demandes de correction » (suivre, annuler) ; historique de la fiche | — |
| 2 | US-022 Traiter les demandes de correction | Écran de l'administrateur : toutes les demandes, en attente d'abord ; valider (« corrigée ») ou refuser avec un motif ; compteur sur l'accueil | US-021 |
| 3 | US-023 Supprimer une fiche | Suppression par l'administrateur (directe ou à la suite d'une demande) : la fiche est masquée, jamais effacée ; seulement sans dépendances ; listes et historique | US-022 pour le lien avec une demande |

**Ordre de construction à deux :** US-021 d'abord ; puis US-022 et US-023 en parallèle (le lien entre une suppression et une demande se branche en dernier).

## Où sont allées les règles

*Clôture du 2026-12-02.*

| Règle | Document qui la porte désormais |
|---|---|
| Q1 — l'administrateur corrige aussi directement | `PRD.md` §2 ; `AGENTS.md` § Conventions ; `functional-specs/ws-func-05-traceability.md` § Corriger |
| Q2 — texte libre lié à la fiche, rien d'automatique, valider ou refuser | `SOLUTION_DESIGN.md` §6 ; `functional-specs/ws-func-05-traceability.md` § Corriger |
| Q3 — les fiches visées ; le formateur : ses modules et ses sessions | `PRD.md` §5 ; `functional-specs/ws-func-05-traceability.md` § Corriger |
| Q4 — supprimer masque, jamais n'efface ; dépendances qui bloquent ; restauration | `PRD.md` §5 et §6 ; `GLOSSARY.md` (Fiche supprimée) ; `SOLUTION_DESIGN.md` §6 ; `AGENTS.md` ; `functional-specs/ws-func-05-traceability.md` § Supprimer |
| Q5 — « Mes demandes de correction », écran de l'administrateur | `PRD.md` §6 ; `functional-specs/ws-func-01-accounts-and-access.md` (menus) ; `functional-specs/ws-func-05-traceability.md` |
| Q6 — pas de notification ; compteur sur l'accueil de l'administrateur | `functional-specs/ws-func-05-traceability.md` § Corriger |
| Q7, Q8 — l'historique dit le fait ; le texte se lit par l'auteur, l'administrateur, le coordonnateur | `functional-specs/ws-func-05-traceability.md` ; `technical-specs/ws-tech-05-traceability.md` |
| Q9 — annuler sa demande en attente | `PRD.md` §6 ; `functional-specs/ws-func-05-traceability.md` § Corriger |
| E5-8 — `correction_requests` contre l'homonyme | `technical-specs/ws-tech-05-traceability.md` |
| Décisions des user stories (US-021 à US-023), dont « seules les inscriptions actives bloquent un participant » | la paire WS-05 |

