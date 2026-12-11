---
created: 2026-11-09T00:00:00Z
updated: 2026-12-11T16:09:02Z
---

# GLOSSARY.md — CUFDC

**Répond à :** que veut dire ce terme ? — à consulter dès qu'un mot est ambigu, une fois rempli.
**Dépend de :** rien pour la section « Workstream, Epic et Milestone » (générique, déjà présente) ; de `PRD.md`, et surtout de `PLAN.md`, pour tout le reste.

> **Statut : V1, rempli avec l'utilisateur le 2026-11-10.** Les termes du langage aéroportuaire, ainsi que les listes des domaines et des services, seront ajoutés plus tard. Ajoutez un terme **avant** de l'employer ailleurs.

---

## Acteurs et rôles

| Terme | Définition |
|---|---|
| **Secrétaire** | Rôle qui saisit les informations : formations, sessions, participants. Plusieurs personnes peuvent l'avoir |
| **Coordonnateur** | Rôle qui supervise les sessions de formation (il les déclare échouées au besoin), voit tout, y compris les données personnelles des participants, et peut créer des comptes |
| **Chef de service du CUFDC** | Rôle qui suit les formations, supervise cours et formateurs et organise les horaires. **Toujours un chef de service du CUFDC** : le chef du service qui demande une formation n'a pas accès à l'application |
| **Formateur** | Rôle limité : il voit ses modules, dépose et remplace leurs documents de cours (US-034), ses sessions (celles où il a un horaire) et les seuls noms de leurs inscrits |
| **Administrateur informatique** | La « sentinelle » : crée, désactive et débloque les comptes, change les rôles, valide les demandes de correction, fait les sauvegardes |
| **Direction du CUFDC** | Rôle qui consulte tout, sauf les données personnelles des participants. C'est la « personne autorisée » des premiers échanges |
| **Participant** | Personne qui suit une formation. **N'est pas un utilisateur** : il n'a pas de compte et la secrétaire l'enregistre |
| **Participant interne / externe** | Interne : agent de l'AAN. Externe : personne d'une entreprise extérieure, par exemple un concessionnaire |
| **Service demandeur** | Service de l'AAN (ou entreprise) qui adresse une demande de formation à la coordination et fournit la liste de ses participants. Il n'a pas accès à l'application |
| **Utilisateur** | Membre du personnel du CUFDC qui a un compte. Une même personne peut avoir **plusieurs rôles** |

> **Questions à se poser :**
> 1. Qui ou quoi touche ce système, et chacun a-t-il besoin de capacités, d'accès ou de niveaux de confiance différents ?
> 2. Y a-t-il un mot (comme « utilisateur » ou « agent ») qui pourrait désigner deux choses différentes selon le contexte, ici ? Faut-il le scinder en deux termes ?
> 3. Y a-t-il des modes ou des intentions distincts dans lesquels un même acteur peut se trouver, et qui méritent d'être nommés séparément ?

---

## Composants du système

| Terme | Définition |
|---|---|
| **`frontend`** | L'interface React que le personnel ouvre dans son navigateur |
| **`backend`** | L'API FastAPI : sessions de connexion, droits, règles, journal, exports, envoi des emails |
| **Serveur de test / de production** | Les deux installations Docker Compose sur les serveurs de l'AAN : la première pour essayer, la seconde en service |
| **Double authentification (2FA)** | *Abandonnée le 2026-12-03.* Un code reçu par email ou SMS après le mot de passe ; elle n'a jamais été construite. Remplacée par l'**email de connexion** |
| **Email de connexion** | L'email envoyé au titulaire à chaque connexion réussie à son compte : date, heure, navigateur, adresse IP, « Si ce n'est pas vous… » (US-026) |
| **Session de connexion** | La preuve, gardée par le serveur, qu'un utilisateur s'est connecté ; elle expire après 15 minutes d'inactivité. **À ne pas confondre avec une session de formation** |

> **Questions à se poser :**
> 1. Quelles sont les pièces exécutables ou déployables indépendamment de ce système ?
> 2. Deux composants portent-ils des noms assez proches pour être confondus ? Qu'est-ce qui distingue chacun en une phrase ?
> 3. Y a-t-il un découpage naturel qui mérite d'être nommé comme catégorie (public contre privé, permanent contre à la demande) ?

---

## Magasins de données

| Terme | Définition |
|---|---|
| **Base de données** | PostgreSQL, la seule source de vérité |
| **Dossier des documents** | Le volume disque où sont stockés les fichiers des documents de cours |
| **Journal** | La trace de chaque modification et suppression : qui, quoi, quand, avant, après. Rien n'y est jamais effacé |

> **Questions à se poser :**
> 1. Où l'information persiste-t-elle réellement, et combien de magasins distincts y a-t-il ?
> 2. Un magasin détient-il plus d'une sorte de donnée qui mériterait d'être nommée séparément ?
> 3. Quel magasin, s'il était perdu, causerait le plus de dommages ?

---

## Vocabulaire du domaine

| Terme | Définition |
|---|---|
| **AAN** | Autorité Aéroportuaire Nationale |
| **CUFDC** | Coordination de l'Unité de Formation et de Développement des Compétences de l'AAN, rattachée à la direction des ressources humaines. **Appelée CFDC** (Centre de Formation et de Développement des Compétences) jusqu'au 2026-11-30 ; on dit « le CUFDC » |
| **Formation** | Un programme du catalogue, par exemple « Conduite sur la rampe — niveau 1 », rangée dans Sûreté-Sécurité › Conduite sur la rampe. Elle se range dans un sous-domaine et contient plusieurs modules. Elle peut être donnée plusieurs fois par an |
| **Domaine** | Le premier niveau de classement des formations : « Sûreté-Sécurité », « Accueil ». Chaque domaine contient des sous-domaines. Liste tenue par l'administrateur |
| **Sous-domaine** | Le second niveau de classement, à l'intérieur d'un domaine : par exemple « Conduite sur la rampe » (Sûreté-Sécurité) ou « Protocole » (Accueil). Une formation se range dans un seul sous-domaine |
| **Module** | Un cours d'une formation, dispensé par **un seul** formateur, avec ses documents de cours |
| **Session** (de formation) | Une occurrence datée d'une formation, sur un ou plusieurs jours, **sans durée maximale** (décidé le 2026-11-24, US-015). Elle naît de sa demande de formation, à ses dates (US-039, 2026-12-09) : une demande, une session. Ses dates changent quand on ajuste la demande ; le coordonnateur peut la déclarer échouée, jusqu'à la veille de son premier jour (US-038) ; supprimer la demande l'emporte, et la restaurer la ramène |
| **Horaire** (`schedule_block`) | Une plage d'une session, placée dans sa grille : une date, une heure de début et une heure de fin (à l'heure ou à la demi-heure, entre 7 h et 17 h), et éventuellement le module enseigné, dont le formateur actuel est celui de l'horaire. « Les horaires » d'une session sont l'ensemble de ses horaires. Le mot remplace **créneau**, abandonné à US-035 (2026-12-11) : ne plus l'employer |
| **Horaire type** (`schedule_template_block`) | Les horaires d'une **formation**, en jours numérotés (jour 1, jour 2…, jusqu'au jour 30) plutôt qu'en dates, préparés dans la même grille que ceux d'une session (US-036). Il est **recopié** dans la session de chaque nouvelle demande de formation : le jour N tombe sur le N-ième jour du lundi au vendredi à partir du premier jour de la session ; ce qui n'y tient pas n'est pas recopié. Modifier l'horaire type ne change pas les sessions déjà créées, et l'horaire recopié s'ajuste ensuite dans la session |
| **Demande de formation** | La requête administrative écrite d'un service demandeur, enregistrée dès sa réception. Elle se saisit avec les dates de début et de fin de la formation, et crée sa session (US-039) ; il n'y a ni validation ni refus (US-033), ni « période souhaitée » |
| **État d'une demande** | Celui de sa session, jamais saisi (US-039) : **Planifiée**, **Terminée** (date de fin passée), **Échouée** (appelée « annulée » avant US-038). Les anciens « en attente », « validée », « refusée » (avant US-033), « reçue » et « sans suite » (US-033) n'existent plus, ni « classer sans suite » ni « demande à planifier » |
| **Inscription** | Un participant dans une session, avec qui l'a inscrit. Une personne inscrite est **réputée présente** ; si elle ne vient pas, elle est **retirée** de la session, avec un motif (l'historique garde tout) |
| **Présence** | Il n'y a pas de relevé de présence : être inscrit à une session, c'est y être présent ; un absent est retiré (décidé le 2026-11-30) |
| **Évaluation** | Une note sur 100 et des commentaires. **Hors de la V1** (décidé le 2026-11-30) : l'application ne la suit pas |
| **Attestation** | Preuve de participation, remise aux participants présents. Produite et suivie **hors de l'application** dans la V1 (décidé le 2026-11-30) |
| **Certificat** | Document remis en plus de l'attestation, **sur demande**. Produit et suivi **hors de l'application** dans la V1 (décidé le 2026-11-30) |
| **Demande de correction** | Demande, faite dans l'application, de modifier ou de supprimer une information déjà enregistrée. Seul l'administrateur la valide. **À ne pas confondre avec une demande de formation** |
| **Fiche supprimée** | Une fiche que l'administrateur a supprimée : elle disparaît des listes, mais n'est jamais effacée ; on garde qui l'a supprimée, quand et pourquoi, et l'historique la montre. Seule une fiche dont rien ne dépend se supprime (décidé le 2026-12-02) |
| **Données personnelles** | Le NIF, le CIN et le téléphone d'un participant. Visibles seulement du coordonnateur et de l'administrateur après saisie |
| **NIF / CIN** | Numéro d'identification fiscale (10 chiffres, écrit 000-000-000-0) / carte d'identification nationale (10 chiffres, sans tiret). Au moins l'un des deux est obligatoire ; chacun est unique et sert à reconnaître une même personne d'une session à l'autre |
| **Langage aéroportuaire** | *Termes à ajouter plus tard, fournis par l'utilisateur.* |
| **Badge AAN** | Le numéro de badge du personnel, au format `B00-00` (il commence toujours par B), qui sert d'identifiant de connexion |

> **Questions à se poser :**
> 1. Quels noms récurrents ou noms de processus une personne extérieure interpréterait-elle de travers sans définition ?
> 2. Quels termes reviennent sans arrêt dans les conversations sur ce projet sans être évidents à partir du mot seul ?
> 3. Y a-t-il un terme emprunté à un champ plus large qui signifie ici quelque chose de plus étroit ?

---

## Workstream, Epic et Milestone

*Générique — à réutiliser tel quel.*

- **Workstream** = *quel domaine fonctionnel*. Ne se termine jamais. Peut être revisité par un Epic ultérieur. Identifiant : `WS-NN` (deux chiffres).
- **Epic** = *quand, et quelle quantité à la fois*. Étape de construction séquentielle et bornée dans le temps. Identifiant : `epic-NNN-name` (dossier à trois chiffres).
- **Milestone** = *ce qui est livré*. La représentation GitHub d'un Epic — et non un quatrième concept distinct.

> **Question à se poser :** ce projet a-t-il véritablement besoin des trois axes, ou est-il assez petit pour que deux d'entre eux se confondent en un seul ? Quels sont les Workstreams réels de ce projet, indépendamment de l'ordre dans lequel ils seront construits ?

**Dans CUFDC :** les six Workstreams (`WS-01` à `WS-06`) sont définis dans `SOLUTION_DESIGN.md` §2, les six Epics dans `PLAN.md`. Chaque Epic devient un Milestone sur le tableau GitHub « CUFDC » n° 4.

---

## Documents du projet

*Générique — simple renvoi.*

Le document canonique listant tous les autres documents du projet : voir `PRD.md` § Documents liés.

---
