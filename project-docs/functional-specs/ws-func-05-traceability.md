---
created: 2026-11-17T00:00:00Z
updated: 2026-12-11T00:41:06Z
---

# WS-05 — Corrections et traçabilité : comportement

**Répond à :** que garde l'application de chaque modification, qui peut la relire, et comment une erreur se corrige ou une fiche se supprime ?

> **Où commence cette spécification.** **Le journal des modifications** a été construit par l'Epic 1 (US-003, et le panneau « Historique » de US-009) et étendu par les Epics 2 à 4. **Les demandes de correction** et **les fiches supprimées** ont été construites par l'Epic 5 (US-021 à US-023).

**Implémentation :** `technical-specs/ws-tech-05-traceability.md`.

## Ce qui est gardé

- **Rien ne s'efface sans trace** (`PRD.md` §7). Une entrée de journal accompagne chaque création, modification et suppression d'une fiche. Elle indique :
  - la fiche visée ;
  - l'action ;
  - l'auteur ;
  - l'heure, en UTC ;
  - les valeurs **avant et après, en entier**.
- **La modification et sa trace s'enregistrent ensemble, ou pas du tout.**
- **L'auteur** est soit la personne connectée, soit un libellé :
  - « Ligne de commande (administrateur) » pour `create-admin`, `create-user` et `unblock-user` ;
  - « Titulaire du compte (lien de mot de passe) » quand la personne choisit son mot de passe par le lien ;
  - « Blocage automatique (5 échecs) ».
- **Les secrets n'y figurent jamais.** Un changement de mot de passe apparaît comme « [secret modifié] », sans aucune valeur ; les jetons des liens ne sont pas journalisés.
- **Personne ne peut modifier ni effacer le journal**, ni par l'application, ni directement dans la base.
- **Ce qui n'est pas dans ce journal :**
  - les **tentatives de connexion** ont leur propre registre, qui ne se modifie pas non plus ;
  - les sessions de connexion ne sont pas journalisées ;
  - le compte n'apparaît au journal que lorsqu'il est **bloqué**.
- **Les comptes créés avant US-003**, dont l'administrateur du serveur de test, n'ont pas de trace de leur création. C'était prévu et accepté : ce sont des données fictives.

## Qui relit quoi

- **L'historique d'une fiche** se voit dans l'ordre chronologique, par les rôles qui voient cette fiche :
  - un **compte** : l'administrateur et le coordonnateur ;
  - une **formation**, un **domaine**, un **sous-domaine**, une **demande de formation**, une **session**, un **participant** : tous les rôles sauf le formateur.
- **Une formation raconte aussi ses modules et ses documents** : « Module ajouté », « Formateur désigné », « Document déposé », « Document remplacé ».
- **Une session raconte aussi ses horaires** : « Horaire ajouté », « Horaire décalé au … » (et, depuis US-035, « Horaire modifié » quand on le déplace ou l’étire dans la grille) (quand les dates de sa demande changent ; avant US-039, quand la session était reportée), « Horaire retiré ». Un horaire retiré disparaît de la fiche, mais l'historique garde son contenu (`ws-func-03-requests-and-planning.md`).
- **Une session raconte aussi ses inscriptions** : « Participant inscrit : … », « Participant retiré : … — motif » (`ws-func-04-participants-and-tracking.md`). La fiche d'un participant ne raconte que sa création et ses corrections.
- **Les données personnelles** (NIF, CIN, téléphone…) restent en entier dans le journal, mais sont **masquées à la lecture** pour tout autre rôle que le coordonnateur et l'administrateur. Ce sont, depuis l'Epic 4, le NIF, le CIN et le téléphone d'un participant.
- **Le panneau « Historique »** écrit chaque entrée en phrase : date, auteur, ce qui a changé.
  - Exemples : « Compte créé (X09-09) », « Rôle ajouté : Formateur », « Intitulé modifié : « … » », « Sous-domaine renommé : « Civilité » devient « … » », « Formateur désigné pour « Vitesses » : Paul Michel (C03-15) », « Document déposé : « Cours.pdf » (module « Vitesses ») ».
  - **L'auteur est nommé « Prénom Nom (badge) » par le serveur, quel que soit le rôle du lecteur** (US-010) ; sinon, son libellé s'affiche (« Ligne de commande (administrateur) »…).
  - Un lien « Détails » montre l'avant et l'après de ce qui ne se traduit pas en phrase.
  - **Une fiche sans entrée** le dit : un compte créé avant le journal ; un domaine ou un sous-domaine « Chargé à l'installation ».
  - **Limite connue :** la direction ne lit pas la liste des formateurs ; un formateur qui n'est plus sur aucun module apparaît sans son nom, avec « Détails ».

## Corriger : les demandes de correction (Epic 5)

Attention à l'homonyme : une **demande de correction** n'est pas une **demande de formation**.

| Action | Secrétaire | Coordonnateur | Chef de service | Formateur | Admin informatique | Direction |
|---|---|---|---|---|---|---|
| Demander une correction ou une suppression, suivre et annuler ses demandes | ✅ | ✅ | ✅ | ✅ *(ses modules, ses sessions)* | — | — |
| Lire toutes les demandes | — | ✅ | — | — | ✅ | — |
| Valider ou refuser une demande ; supprimer et restaurer une fiche | — | — | — | — | ✅ | — |

- **L'administrateur corrige directement** (il est celui qui valide), avec les écrans existants ; chaque correction est journalisée. Les autres rôles passent par une demande.
- **Demander :** le bouton « Demander une correction » sur la fiche d'une formation, d'une demande de formation, d'une session ou d'un participant ; « Concerne » vise la fiche, ou ce qu'elle contient (les modules d'une formation ; les horaires et les inscrits d'une session). Le formateur le trouve sous ses modules (« Mes modules ») et ses sessions (« Mes sessions »). Une demande dit **modification** ou **suppression**, avec un texte libre (2 000 caractères) ; rien ne s'applique automatiquement.
- **Suivre :** « Mes demandes de correction », les plus récentes d'abord : ce qu'elles visent, leur statut (en attente, corrigée, refusée, annulée), la réponse de l'administrateur ou le motif d'un refus. Une demande en attente s'**annule** par son auteur ; elle reste visible. Sur la fiche, l'auteur lit « Vous avez une demande de correction en attente sur cette fiche. ».
- **Traiter :** le menu « Demandes de correction » (administrateur ; le coordonnateur lit sans décider), « En attente » par défaut, les plus anciennes d'abord. L'administrateur **valide** (« corrigée », avec un mot facultatif) ou **refuse** (motif obligatoire) ; la décision est **définitive**. Son accueil affiche « N demandes de correction en attente ».
  - Une demande de **suppression** d'une des cinq fiches se traite par « **Supprimer la fiche et valider** » ; celle d'un horaire ou d'un inscrit se valide après le geste habituel (retirer l'horaire, retirer l'inscrit).
- **Aucune notification :** le demandeur voit la décision en ouvrant l'application.
- **Qui lit une demande :** son auteur, l'administrateur, le coordonnateur. L'**historique de la fiche** dit le fait (« Correction demandée : … », « Demande de correction validée (corrigée) », « … refusée », « … annulée ») à tous ses lecteurs, mais le texte, le mot et le motif y sont « [masqué] » sauf pour le coordonnateur et l'administrateur.

## Supprimer : les fiches supprimées (Epic 5)

- **Supprimer masque une fiche, sans jamais l'effacer** : une formation, un module, une demande de formation, une session, un participant. L'administrateur seul, avec un motif.
- **Ce qui empêche une suppression** (le message dit pourquoi) : une formation qui a des sessions ou des demandes de formation ; une demande dont la session a des inscrits ; une session qui a des inscrits, ou qui naît d'une demande vivante (« supprimez plutôt la demande », US-039) ; un participant encore inscrit à une session (un doublon se retire d'abord de ses sessions) ; un module qui a des horaires.
- **Ce qui disparaît avec la fiche** : les modules et les documents d'une formation, les documents d'un module, les horaires d'une session, la session d'une demande de formation (US-039).
- **Une fiche supprimée** disparaît des listes, du calendrier, des recherches, des choix des formulaires, de « Mes modules » et de « Mes sessions » ; rien ne s'écrit plus sous elle. Un autre rôle qui ouvre son adresse lit « Cette fiche a été supprimée. » ; l'administrateur la voit avec un bandeau (« Fiche supprimée le … : motif ») et « Restaurer ».
- **Retrouver et restaurer :** la page « Fiches supprimées » (depuis l'écran des demandes de correction), les plus récentes d'abord, avec qui, quand, pourquoi. « Restaurer », avec un motif, rend la fiche et ce qui avait disparu avec elle ; une fiche ne se restaure qu'après sa fiche parente (la formation avant sa session).
- **L'historique** raconte la suppression et la restauration, chacune avec son motif (« Formation supprimée : … », « Session restaurée — … »).
- **Une fiche supprimée garde ses identifiants** : l'intitulé d'une formation reste pris, et le NIF ou le CIN d'un participant ne se réutilise pas (« … demandez à l'administrateur informatique de la restaurer »).

