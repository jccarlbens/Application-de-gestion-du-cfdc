---
created: 2026-12-03T00:00:00Z
updated: 2026-12-03T20:40:54Z
---

# Affinage de l'Epic 006 — Vue d'ensemble, recherche et export

**Statut :** ✅ Clos le 2026-12-03 — les règles ont déménagé (voir la fin) ; ce fichier reste l'histoire de l'affinage. Bilan : [epic-006-closeout.md](epic-006-closeout.md).
**Workstream :** WS-06 Consultation.
**Milestone GitHub :** « Epic 6 — Vue d'ensemble, recherche et export »

> L'Epic est clos : **ses règles ne vivent plus ici**, mais dans les documents du tableau « Où sont allées les règles », à la fin.

## Périmètre

`PRD.md` §6 « Consultation », §10 et §11 :
- **voir la vue d'ensemble de l'unité** : le calendrier des sessions, les demandes en attente, le nombre de personnes formées par période (coordonnateur, chef de service, direction) ;
- **rechercher** par participant, formation ou période, dont l'historique de formation d'un participant ;
- **exporter** une liste ou un bilan, en **Excel** ou en **PDF**, au choix.

**Objectif (`PLAN.md`) :** retrouver l'historique d'une formation ou d'un participant en moins de 2 minutes (`NFR.md` § Performance), et sortir un bilan pour la direction. C'est le **dernier Epic de la V1**.

## Constats

*Issus de la lecture des documents et du code, le 2026-12-03.*

| Id | Constat | Statut |
|---|---|---|
| E6-1 | **Le menu « Vue d'ensemble »** existe depuis US-007 (`/vue-ensemble`), pour le coordonnateur, le chef de service, l'administrateur et la direction, et mène à « Bientôt disponible ». La secrétaire ne l'a pas | Résolu — Q3 |
| E6-2 | **Une bonne part de la recherche existe déjà :** le calendrier des sessions filtre par mois, domaine et statut (`GET /training-sessions?from&to&domain_id&status`, US-017) ; la fiche d'une formation liste ses sessions ; « Participants » cherche par nom, prénom, NIF ou CIN, et la fiche d'un participant donne ses sessions (Epic 4) ; les demandes filtrent par statut. **Il manque** : chercher des sessions **par formation** et sur **une période libre** (plusieurs mois), en liste plutôt qu'en calendrier | Résolu — Q4 |
| E6-3 | **« Nombre de personnes formées par période »** n'est défini nulle part : une personne ou une inscription ? Une session compte-t-elle à sa date de début ou de fin ? Une session terminée seulement ? (« inscrit = présent », Epic 4 ; « terminée » se déduit de la date de fin) | Résolu — Q2 |
| E6-4 | **Aucun export n'existe.** `SOLUTION_DESIGN.md` §5 prévoit **openpyxl** (Excel) et **fpdf2** (PDF), mais aucun des deux n'est installé. **fpdf2 ne sait écrire les accents et « — » qu'avec une police TrueType embarquée** (les polices de base sont en latin-1) : il faudra livrer une police libre (par exemple DejaVu Sans) avec le backend | Constat — décision technique |
| E6-5 | **Les données personnelles** (NIF, CIN, téléphone) ne se voient que du coordonnateur et de l'administrateur (`PRD.md` §5, §7). Un export ne doit pas devenir le moyen de les sortir pour un autre rôle ; et un fichier exporté quitte l'application, hors de tout contrôle | Résolu — Q6 |
| E6-6 | **La couche `pages` est à 20 tranches**, la limite de Steiger (déjà touchée à l'Epic 5 et à US-006) : un nouvel écran doit rejoindre une tranche existante (par exemple `home`, qui porte déjà « Bientôt disponible ») ou en libérer une | Constat — décision technique |
| E6-7 | **Les lectures n'écrivent rien au journal** (ADR 6 : le journal suit les modifications). Exporter est une lecture | Résolu — Q6 |
| E6-8 | **Reste de la double authentification oublié à la clôture de l'Epic 7 :** `SOLUTION_DESIGN.md` §4 dit encore que le backend fait « l'envoi des codes » | Corrigé avec cet affinage |
| E6-9 | **Les fiches supprimées** (US-023) doivent être écartées de la vue d'ensemble, de la recherche et des exports, comme de toutes les lectures | Constat — règle existante |

## Questions ouvertes

| # | Question | Recommandation | Réponse |
|---|---|---|---|
| Q1 | **Que montre la vue d'ensemble ?** | Une page pour une **période choisie** (par défaut le mois en cours ; raccourcis mois, trimestre, année) : des compteurs (sessions tenues, personnes formées, inscriptions, demandes reçues et en attente), une répartition **par domaine** et **interne / externe**, la liste des **demandes en attente** et des **sessions à venir** (30 jours), et un lien vers le calendrier existant plutôt qu'un second calendrier | ✅ Oui (2026-12-03) |
| Q2 | **Comment compter les personnes formées ?** (E6-3) | Des **personnes distinctes** (un même participant, deux sessions = 1), inscrites (non retirées) à une session **terminée, non annulée, dont la date de fin tombe dans la période** ; le nombre d'inscriptions s'affiche à côté | ✅ Oui (2026-12-03) |
| Q3 | **Qui voit la vue d'ensemble ?** (E6-1) | **Inchangé** : coordonnateur, chef de service, administrateur, direction ; pas la secrétaire ni le formateur | ✅ Oui (2026-12-03) |
| Q4 | **La recherche par formation et par période** (E6-2) | Pas de nouvel écran : une **vue « Liste »** dans « Sessions et calendrier », à côté du calendrier, avec les filtres formation, période libre (du … au …), domaine et statut ; chaque ligne mène à la session, avec son nombre d'inscrits | ✅ Oui (2026-12-03) |
| Q5 | **Quoi exporter ?** | Quatre exports : le **bilan de la vue d'ensemble** pour la période ; la **liste des sessions** de la recherche ; la **liste des participants d'une session** ; l'**historique de formation d'un participant** | ✅ Les quatre (2026-12-03) |
| Q6 | **Données personnelles dans les exports** (E6-5, E6-7) | Un export ne contient **que ce que l'écran montre au rôle** : NIF, CIN et téléphone seulement pour le coordonnateur et l'administrateur, et seulement dans les listes de participants ; **pas d'entrée au journal** (une lecture) | ✅ Oui (2026-12-03) |
| Q7 | **Qui exporte ?** | Tout rôle qui voit la liste ou le bilan ; **pas le formateur** en V1 | ✅ Oui (2026-12-03) |
| Q8 | **L'apparence du PDF** | A4, en-tête « AAN — CUFDC », titre, période, « Édité le … par … », pagination ; **sans logo** tant qu'aucun fichier n'est fourni | ✅ Oui (2026-12-03) |

## Lot de user stories

*Validé par l'utilisateur le 2026-12-03.* Les numéros continuent ceux du projet (dernier : US-026).

| Ordre | User story | Périmètre en une ligne | Dépend de |
|---|---|---|---|
| 1 | US-027 Voir la vue d'ensemble de l'unité | Q1 à Q3 : page `/vue-ensemble`, période choisie, compteurs, répartitions par domaine et interne / externe, demandes en attente, sessions des 30 prochains jours, lien vers le calendrier | — |
| 2 | US-028 Rechercher les sessions par formation et par période | Q4 : vue « Liste » de « Sessions et calendrier », filtres formation, du … au …, domaine, statut ; nombre d'inscrits | — |
| 3 | US-029 Exporter une liste en Excel ou en PDF | Q5 à Q8 : le socle (openpyxl, fpdf2 et une police libre, en-tête et pied du PDF) ; la liste des sessions, les participants d'une session, l'historique d'un participant ; données personnelles comme à l'écran | US-028 (la liste des sessions) |
| 4 | US-030 Exporter le bilan de la vue d'ensemble | Q5 : le bilan de la période, en Excel ou en PDF | US-027, US-029 |

**Ordre de construction à deux :** US-027 et US-028 en parallèle ; puis US-029 ; US-030 en dernier.

**Décisions techniques :** l'écran de la vue d'ensemble rejoint la tranche `home` (E6-6) ; la police du PDF est livrée avec le backend (E6-4) ; les fichiers sont produits par le backend (`GET …/export?format=xlsx|pdf`), qui applique les droits du rôle.

## Où sont allées les règles

*Clôture du 2026-12-03.*

| Règle | Document qui la porte désormais |
|---|---|
| Q1 — la vue d'ensemble : période choisie (mois en cours par défaut ; mois, trimestre, année, libre), chiffres, par domaine et interne / externe, demandes en attente, sessions des 30 jours, lien vers le calendrier | `functional-specs/ws-func-06-consultation.md` § La vue d'ensemble ; `PRD.md` §6 |
| Q2 — personnes distinctes, sessions terminées, non annulées, comptées à leur date de fin ; inscriptions à côté | `functional-specs/ws-func-06-consultation.md` § Les chiffres de la période ; `technical-specs/ws-tech-06-consultation.md` § Backend |
| Q3 — qui voit la vue d'ensemble | `functional-specs/ws-func-06-consultation.md` ; `functional-specs/ws-func-01-accounts-and-access.md` (menus) ; `PRD.md` §6 |
| Q4 — la vue « Liste » de « Sessions et calendrier » et ses filtres | `functional-specs/ws-func-06-consultation.md` § Rechercher des sessions ; `functional-specs/ws-func-03-requests-and-planning.md` ; `PRD.md` §6 |
| Q5 — les quatre exports | `functional-specs/ws-func-06-consultation.md` § Exporter une liste, § Exporter le bilan ; `PRD.md` §6 |
| Q6 — un export contient ce que l'écran montre au rôle ; rien au journal | `PRD.md` §7 ; `functional-specs/ws-func-06-consultation.md` ; `technical-specs/ws-tech-06-consultation.md` (`BllExport` passe par les lectures de l'écran) ; `NFR.md` § Risques (le fichier qui quitte l'application) |
| Q7 — qui exporte (pas le formateur ; le bilan, les rôles de la vue d'ensemble) | `PRD.md` §6 ; `functional-specs/ws-func-06-consultation.md` |
| Q8 — l'apparence du PDF, sans logo | `functional-specs/ws-func-06-consultation.md` |
| E6-4 — police TrueType embarquée (Liberation Sans, SIL OFL) | `SOLUTION_DESIGN.md` §5 ; `technical-specs/ws-tech-06-consultation.md` |
| E6-6 — l'écran rejoint la tranche `home` (limite de 20 tranches) | `technical-specs/ws-tech-06-consultation.md` § Frontend |
| E6-9 — les fiches supprimées écartées des chiffres, des listes et des exports ; une fiche supprimée ne s'exporte pas | `functional-specs/ws-func-06-consultation.md` |
| Décisions des user stories (US-028 : borne seule, annulées masquées, filtres dans l'adresse ; US-029 : colonnes, orientation, noms de fichiers ; US-030 : listes du jour datées, Excel en une feuille) | la paire WS-06 |
