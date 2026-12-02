---
created: 2026-11-30T00:00:00Z
updated: 2026-11-30T16:41:24Z
---

# Affinage de l'Epic 004 — Participants et suivi

**Statut :** 🟡 Ouvert — affinage confirmé le 2026-11-30 ; user stories US-018 à US-020 créées (#32 à #34).
**Workstream :** WS-04 Participants et suivi.
**Milestone GitHub :** « Epic 4 — Participants et suivi »

> Tant que l'Epic est ouvert, **ses règles vivent ici**. À la clôture, chacune part vers le document qui possède les règles de son genre.

## Périmètre

`PRD.md` §3 (parcours, étapes 4 à 7), §5, §6 « Participants, présences et évaluations » et §7 :
- les **participants**, internes à l'AAN ou externes, qui n'ont pas de compte ;
- leur **inscription** dans une session, avec qui l'a faite ;
- la **présence** : une personne inscrite est **réputée présente** ; un absent est **retiré** de la session, avec un motif ;
- les **noms de ses participants** pour le formateur.

**Retiré de la V1 le 2026-11-30** (réponse à l'affinage) : les notes, les évaluations, les attestations et les certificats. Ils restent sur papier ; `PRD.md` §13 les range hors périmètre.

Hors de cet Epic : les demandes de correction (Epic 5) ; la vue d'ensemble, la recherche et l'export (Epic 6) ; la double authentification (Epic 7).

## Constats

*Issus de la lecture des documents et du code, le 2026-11-30.*

| Id | Constat | Statut |
|---|---|---|
| E4-1 | **La secrétaire saisit les données personnelles mais ne les revoit pas** (`PRD.md` §7). Or le NIF ou le CIN « sert à reconnaître une même personne d'une session à l'autre » (`GLOSSARY.md`) : pour réinscrire quelqu'un, la secrétaire doit retrouver la personne **sans voir** son NIF ni son CIN | Résolu — Q1 |
| E4-2 | **Le format du NIF et du CIN n'est écrit nulle part.** Sans format, une même personne saisie « 001-234-567-8 » puis « 0012345678 » ferait deux participants | Résolu — Q2 |
| E4-3 | **« Les noms de ses participants » du formateur n'est pas défini** : un formateur enseigne des modules, pas des sessions. Ses participants sont-ils ceux des sessions où il a un créneau ? Le formateur n'ouvre pas la fiche d'une session (US-015) | Résolu — Q7 |
| E4-4 | **Corriger une présence, une note ou une date de remise** contredit la règle générale (seul l'administrateur modifie, `PRD.md` §2) ; les demandes de correction n'arrivent qu'avec l'Epic 5. À l'Epic 2, on avait distingué **compléter** (un champ encore vide) et **modifier** (administrateur) | Résolu — Q4 : il n'y a plus de présence, de note ni de remise à compléter |
| E4-5 | **Après une session terminée, seul l'administrateur ajoute un participant** (`PRD.md` §7). Le statut « terminée » existe et se déduit déjà (US-015) ; une session **annulée** n'est pas couverte | Résolu — Q3 |
| E4-6 | **Une liste de participants se saisit d'un coup** (`NFR.md` : pointes de charge ; test du novice : inscrire un participant sans aide). Rien ne dit s'il faut importer un fichier (Excel) | Résolu — Q6 |
| E4-7 | **Le journal sait déjà masquer des champs personnels** (`AuditPolicy(personal=...)`, US-003) : les NIF, CIN et téléphones seront gardés en entier au journal, mais masqués à la lecture pour tout autre rôle que le coordonnateur et l'administrateur (`ws-func-05-traceability.md`). **Il faut aussi les masquer dans l'API** : un écran qui cache un champ ne suffit pas | Constat |
| E4-8 | **Le menu « Participants » existe** depuis US-007, pour tous les rôles sauf le formateur ; il mène à « Bientôt disponible ». La recherche d'un participant et son historique de formation sont à l'Epic 6 (`PRD.md` §6 « Consultation ») | Résolu — Q8 |
| E4-9 | **Le chiffrement des données personnelles en base** n'est demandé nulle part (`NFR.md` § Sécurité : hébergement sur les serveurs de l'AAN). Le serveur de test ne contient que des données fictives | Constat — rien à faire dans cet Epic, sauf avis contraire |
| E4-10 | **Le nom des tables** doit éviter les homonymes : `participants`, et `enrollments` pour les inscriptions (la « session » d'une inscription est une `training_session`) | Constat — décision technique |
| E4-11 | **Une demande prévoit un nombre de participants** (US-014). Une session peut en inscrire plus ou moins : rien ne dit s'il faut avertir | Résolu — Q9 |
| E4-12 | **Le certificat** est remis « sur demande » (`PRD.md` §3) ; rien ne dit s'il suppose la réussite (50/100) ou seulement la présence | Sans objet — certificats hors V1 |

## Questions ouvertes

| # | Question | Recommandation | Réponse |
|---|---|---|---|
| Q1 | **Retrouver un participant sans montrer son NIF ni son CIN** à la secrétaire | En inscrivant, la secrétaire **tape** le NIF ou le CIN. S'il est connu, l'application propose « Marie Joseph (externe, Digicel) — déjà enregistrée » sans réafficher le numéro, et l'inscrit. Sinon, elle saisit la fiche complète. Elle cherche aussi par nom, sans voir les numéros || ✅ Oui (2026-11-30) |
| Q2 | **Format du NIF et du CIN** | Ne garder que les **chiffres** (tirets et espaces retirés), et vérifier la longueur : NIF à **10 chiffres** ; CIN : donnez-moi sa longueur, ou j'accepte de 10 à 17 chiffres. Chacun **unique** parmi les participants. Dites-moi si ces formats sont justes || ✅ **CIN : 10 chiffres, sans tiret, unique. NIF : 10 chiffres, écrit 000-000-000-0**, unique. On garde les chiffres seuls et on affiche le NIF avec ses tirets |
| Q3 | **Quand inscrire** | Une session **planifiée** (à venir ou en cours) : secrétaire, coordonnateur, chef de service, administrateur ; une session **terminée** : l'administrateur seul (`PRD.md` §7) ; une session **annulée** : personne. Chaque inscription garde qui l'a faite et quand || ✅ Oui |
| Q4 | **Présences, notes, remises : compléter et corriger** | Comme à l'Epic 2 : **compléter** (un champ encore vide) est permis à ceux qui enregistrent ; **modifier** une valeur déjà saisie, ou **retirer** une inscription, est réservé à l'administrateur, journalisé, en attendant l'Epic 5 || ✅ Remplacé : il n'y a plus rien à compléter. **Un absent est retiré de la session, avec un motif**, par ceux qui inscrivent (troisième exception voulue, `PRD.md` §2) ; après une session terminée, l'administrateur seul. Le retiré **disparaît de la liste** ; l'historique garde l'inscription, le retrait et le motif |
| Q5 | **Conditions** de la présence, de la note et des remises | La présence se saisit à partir du **premier jour** de la session. La note (**entier de 0 à 100**, commentaire facultatif) seulement pour un participant **présent** ; « réussi » se déduit (≥ 50). L'**attestation** seulement pour un présent ; le **certificat** pour un présent, **sans condition de note** (il est « sur demande »). La date de remise ne peut pas être dans le futur || ✅ Remplacé : **pas de relevé de présence** (un inscrit est réputé présent) ; **notes, évaluations, attestations et certificats hors V1** |
| Q6 | **Saisir une liste d'un coup** | Pas d'import de fichier dans cet Epic : un formulaire rapide sur la fiche de la session, qui garde la page ouverte et se vide après chaque inscription, et un **relevé de présence en une fois** (une case par inscrit). L'import Excel pourra venir plus tard (Could) || ✅ Oui : formulaire rapide, pas d'import |
| Q7 | **Les participants du formateur** | Une page **« Mes sessions »**, à côté de « Mes modules », qui liste les sessions où il a au moins un créneau (à venir et des 30 derniers jours), avec les **noms** des inscrits seulement (prénom, nom), sans aucune autre donnée || ✅ Oui |
| Q8 | **L'écran « Participants »** | Une liste des participants (nom, interne ou externe, service ou entreprise), avec une recherche **par nom**, et la fiche d'un participant : ses inscriptions (formation, session, présence, note, remises) et son historique. Les numéros et le téléphone n'apparaissent qu'au coordonnateur et à l'administrateur. La recherche avancée reste à l'Epic 6 || ✅ Oui |
| Q9 | **Plus d'inscrits que prévu** par la demande | Afficher « 32 inscrits sur 40 prévus » sur la fiche de la session, sans avertissement ni refus || ✅ Oui |
| Q10 | **Fiche d'un participant** : modifier son nom, sa fonction ou son téléphone | Comme le reste : l'administrateur seul, journalisé, en attendant l'Epic 5. Une fonction ou un service qui change d'une session à l'autre (une promotion) : on garde la fiche telle quelle || ✅ Oui |

## Lot de user stories proposé

*Revu le 2026-11-30 après les réponses (notes et attestations retirées) ; validé par l'utilisateur le même jour.* Les numéros continuent ceux du projet (dernier : US-017).

| Ordre | User story | Périmètre en une ligne | Dépend de |
|---|---|---|---|
| 1 | US-018 Inscrire des participants | Sur la fiche d'une session : inscrire une personne déjà enregistrée (retrouvée par NIF, CIN ou nom, sans réafficher ses numéros) ou nouvelle (fiche complète) ; formulaire rapide ; liste des inscrits et « N inscrits sur M prévus » ; qui a inscrit ; retirer un absent avec un motif ; session terminée : administrateur ; données personnelles masquées par le serveur | — |
| 2 | US-019 Écran « Participants » | Le menu « Participants » : liste et recherche par nom, fiche d'un participant avec ses sessions et son historique ; numéros et téléphone pour le coordonnateur et l'administrateur seulement ; correction de la fiche par l'administrateur | US-018 |
| 3 | US-020 Participants du formateur | Page « Mes sessions » : les sessions où le formateur a au moins un créneau (à venir et des 30 derniers jours), avec les seuls prénoms et noms des inscrits | US-018 |

**Ordre de construction à deux :** US-018 d'abord ; puis US-019 et US-020 en parallèle.
