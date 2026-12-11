---
created: 2026-12-02T00:00:00Z
updated: 2026-12-11T00:41:06Z
---

# WS-04 — Participants et suivi : comportement

**Répond à :** qui a suivi chaque session, comment on l'enregistre, et qui voit quoi des participants ?
**Construit par :** Epic 4 (US-018 à US-020).
**Implémentation :** `technical-specs/ws-tech-04-participants-and-tracking.md`. **Journal :** `ws-func-05-traceability.md`.

> **Ce que la V1 ne suit pas** (décidé le 2026-11-30, `PRD.md` §13) : les notes, les évaluations, les attestations et les certificats. Ils restent sur papier.

## Qui fait quoi

| Action | Secrétaire | Coordonnateur | Chef de service | Formateur | Admin informatique | Direction |
|---|---|---|---|---|---|---|
| Voir les inscrits d'une session, la liste et la fiche des participants, leur historique | ✅ | ✅ | ✅ | — | ✅ | ✅ |
| Voir le NIF, le CIN et le téléphone d'un participant | — | ✅ | — | — | ✅ | — |
| Inscrire un participant, retirer un absent (session planifiée) | ✅ | ✅ | ✅ | — | ✅ | — |
| Inscrire ou retirer sur une session terminée ; réinscrire une personne retirée | — | — | — | — | ✅ | — |
| Corriger la fiche d'un participant | — | — | — | — | ✅ | — |
| « Mes sessions » : ses sessions, ses horaires, les noms des inscrits | — | — | — | ✅ | — | — |

**Personne n'inscrit sur une session échouée.** Retirer un absent est la **troisième exception voulue** à la règle « seul l'administrateur modifie ce qui est enregistré » (`PRD.md` §2) ; chaque changement est journalisé.

## Participants

- **Un participant n'est pas un utilisateur :** il n'a pas de compte ; il est interne à l'AAN ou externe (une entreprise).
- **Sa fiche :**
  - nom et prénom (100 caractères), fonction (150) ;
  - interne ou externe, et un seul champ « Service » (interne) ou « Entreprise » (externe), en texte libre (150) ;
  - **NIF** (10 chiffres, écrit 000-000-000-0) et/ou **CIN** (10 chiffres, sans tiret) : au moins l'un des deux, chacun **unique** ; tirets et espaces sont acceptés à la saisie ;
  - **téléphone** facultatif, avec son **pays** (tous les pays, Haïti +509 par défaut), vérifié selon les règles du pays et affiché à sa manière (« +509 37 00 1234 »).
- **Données personnelles :** le NIF, le CIN et le téléphone ne sont visibles, une fois saisis, que du **coordonnateur** et de l'**administrateur** : ni à l'écran, ni dans les réponses du serveur, ni dans l'historique (« [masqué] ») pour les autres. La secrétaire les saisit mais ne les revoit pas.
- **Correction :** l'administrateur corrige tous les champs, avec les mêmes règles qu'à l'inscription ; le formulaire s'ouvre prérempli, pays du téléphone compris. Un numéro déjà pris par une autre personne est refusé : « Ce NIF est déjà celui d'une autre personne enregistrée. »

## Inscrire et retirer

- **Sur la fiche d'une session**, section « Participants » : « N inscrits », ou « N inscrits sur M prévus » si la session répond à une demande ; la liste des inscrits (nom, interne ou externe, service ou entreprise, fonction, « inscrit·e par ») ; les numéros pour le coordonnateur et l'administrateur.
- **Inscrire** une personne déjà enregistrée :
  - en tapant son **CIN ou son NIF** : l'application propose la personne (« Charles Rose — Externe — Digicel · Agente »), **sans réafficher le numéro** ;
  - ou en la cherchant **par nom ou prénom**, dès 2 lettres, sans tenir compte des accents ni des majuscules (10 résultats au plus, jamais de numéro).
- **Une personne inconnue** : « Remplir sa fiche » (le numéro tapé y est repris) ou « Nouvelle personne ». Elle est enregistrée et inscrite d'un même geste.
- **Le formulaire se vide après chaque inscription**, pour enchaîner une liste ; pas d'import de fichier.
- **Une personne inscrite est réputée présente.** Il n'y a pas de relevé de présence.
- **Retirer un absent** : un **motif** est obligatoire. La personne disparaît de la liste ; l'inscription reste en base, avec le motif, qui et quand ; l'historique de la session raconte « Participant inscrit : … » et « Participant retiré : … — motif ».
- **Refus en français :** une personne déjà inscrite à la session ; un numéro qui n'a pas 10 chiffres ou déjà pris ; un téléphone invalide pour son pays ; un retrait sans motif ; une session échouée ; une session terminée, sauf pour l'administrateur ; réinscrire une personne retirée, sauf pour l'administrateur.

## L'écran « Participants »

- **La liste** (menu « Participants ») : par nom, **50 à la fois**, puis « Afficher plus ». Chaque ligne : nom et prénom, interne ou externe, service ou entreprise, fonction, nombre de sessions suivies.
- **La recherche** filtre par nom ou prénom dès 2 lettres ; **10 chiffres** tapés (avec ou sans tirets) retrouvent la personne par son NIF ou son CIN, sans afficher le numéro à qui ne le voit pas.
- **La fiche** : fonction, service ou entreprise, « Enregistré par …, le … », les numéros pour le coordonnateur et l'administrateur, et ses **sessions** (formation, libellé, dates, statut), de la plus récente à la plus ancienne, chacune vers sa fiche. Une session dont la personne a été retirée n'y figure pas.
- **L'historique du participant** raconte sa fiche (« Participant enregistré », « Fiche corrigée : fonction ») ; ses inscriptions se racontent dans l'historique de chaque session.
- La recherche par formation ou par période, la vue d'ensemble et l'export restent à l'Epic 6.

## Le formateur : « Mes sessions »

- Un menu « **Mes sessions** », à côté de « Mes modules », pour le formateur seul.
- **Ses sessions** : celles, non échouées, où il a au moins un horaire d'un module dont il est le formateur **actuel**. D'abord celles **à venir ou en cours**, de la plus proche à la plus lointaine, sans limite dans le temps ; puis celles **terminées depuis 30 jours au plus**, de la plus récente à la plus ancienne. Un horaire sans module ne compte pas.
- **Pour chaque session** : formation, libellé, dates, statut ; ses horaires à lui (date, heures, module) ; « N inscrits » et les **prénoms et noms**, triés par nom, **rien d'autre**. Un inscrit retiré n'y figure pas.
- Il n'ouvre ni la fiche d'une session, ni la liste des participants.
