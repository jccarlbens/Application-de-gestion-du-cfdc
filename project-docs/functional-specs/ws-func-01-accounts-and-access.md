---
created: 2026-11-17T00:00:00Z
updated: 2026-12-11T16:44:08Z
---

# WS-01 — Comptes et accès : comportement

**Répond à :** que vit un membre du personnel du CUFDC, de la création de son compte à sa déconnexion ?
**Construit par :** Epic 1 (US-002, US-004, US-007, US-009), clos le 2026-11-17 ; Epic 7 (US-024, US-025, US-026, US-006). La double authentification (US-005, US-008) a été abandonnée le 2026-12-03 au profit d'un email à chaque connexion.
**Implémentation :** `technical-specs/ws-tech-01-accounts-and-access.md`. **Journal des actions sur les comptes :** `ws-func-05-traceability.md`.

## Les comptes

- **Pas d'inscription libre.** Seuls l'administrateur informatique et le coordonnateur créent des comptes.
  - L'administrateur peut donner n'importe quel rôle.
  - Le coordonnateur peut donner tous les rôles **sauf** « Administrateur informatique » : la case ne lui est même pas proposée.
  - Aucun autre rôle ne crée de compte.
- **Ce qu'on saisit :**
  - **numéro de badge** : **la lettre B**, deux chiffres, un tiret, deux chiffres, par exemple `B07-42` (précisé le 2026-12-03 : tous les badges AAN commencent par B ; avant, toute lettre était admise). Il est saisi en minuscules ou en majuscules et enregistré en majuscules ; il est unique ;
  - **prénom et nom**, séparés ;
  - **email**, obligatoire et unique ;
  - **téléphone**, facultatif ;
  - **un ou plusieurs rôles** parmi les six : Secrétaire, Coordonnateur, Chef de service du CUFDC, Formateur, Administrateur informatique, Direction du CUFDC.
- **Le premier mot de passe.** Le compte est créé **sans mot de passe**. La personne reçoit par email un **lien** valable **48 heures**, à usage unique. Il ouvre la page « Choisir mon mot de passe », qui ne demande pas d'être connecté.
  - Un lien expiré ou déjà utilisé affiche « Ce lien n'est plus valable : il a expiré ou a déjà servi. ».
  - **Une fois le mot de passe enregistré**, la personne arrive tout de suite sur la page de connexion, avec le bandeau vert « Votre mot de passe est enregistré. Connectez-vous avec votre numéro de badge. » ; le badge n'est pas prérempli. « Précédent » ne ramène pas au formulaire du lien. Le bandeau disparaît dès qu'une erreur de connexion s'affiche (US-024).
  - Si l'email ne part pas, **le compte n'est pas créé** : une erreur s'affiche et on recommence. Un compte sans mot de passe et sans lien ne pourrait plus servir, puisque rien ne se supprime.
- **Règle du mot de passe :** au moins 8 caractères, dont au moins un chiffre.
- **Mot de passe oublié** (US-006). L'écran de connexion propose « Mot de passe oublié ? », qui mène à une page où l'on saisit son numéro de badge.
  - **La réponse est toujours la même**, que le badge existe ou non : « Si ce numéro de badge correspond à un compte actif, un lien pour choisir un nouveau mot de passe vient d'être envoyé à son adresse email. Il est valable 1 heure. » L'email part après la réponse, pour que le temps de réponse ne trahisse rien non plus.
  - **Seul un compte actif** reçoit l'email « CUFDC — Réinitialiser votre mot de passe », y compris s'il n'a pas encore choisi de mot de passe. Un compte bloqué ou désactivé, un badge inconnu ne reçoivent rien : réinitialiser ne débloque pas.
  - **Le lien vaut 1 heure** et ne sert qu'une fois ; il ouvre la même page que le premier lien. **Un nouveau lien annule les précédents**, et **un compte reçoit au plus un email toutes les 5 minutes** ; au-delà, rien ne part et l'écran ne change pas.
  - **Après le nouveau mot de passe :** la page de connexion avec le bandeau de US-024 ; **toutes les sessions ouvertes du compte sont fermées** ; le changement est au journal, au nom de « Titulaire du compte (lien de mot de passe) » ; l'email « CUFDC — Votre mot de passe a été changé » (date et heure ; « Toutes vos sessions ouvertes ont été fermées. » ; « Si ce n'est pas vous, contactez l'administrateur informatique. ») part au titulaire, sans rien empêcher s'il échoue. Le premier mot de passe, lui, n'envoie pas cet email.
- **Seul l'administrateur informatique** change les rôles, désactive, réactive et débloque un compte, toujours après une confirmation à l'écran.
- **Le dernier administrateur actif** ne peut être ni désactivé ni privé de ce rôle : l'application ne reste jamais sans administrateur.
- **Un compte ne se supprime jamais.** Il se désactive, et son historique reste.
- **Le premier administrateur** se crée par la commande `create-admin`, une seule fois : elle refuse de s'exécuter si un administrateur existe déjà.
  - `create-user` crée d'autres comptes en ligne de commande.
  - `unblock-user` débloque un compte en ligne de commande.
  - `rename-badges` passe une fois pour toutes à la forme `B00-00` les badges créés avant la règle : seule la lettre devient B, sauf choix contraire (`--map`) ; rien ne change si deux comptes devaient finir avec le même badge. Chaque changement est au journal, et le titulaire reçoit l'email « CUFDC — Votre numéro de badge a changé » (nouveau et ancien badge ; « votre mot de passe ne change pas »). Ses sessions ouvertes restent valables.

## L'écran des comptes

Réservé à l'administrateur et au coordonnateur.

- **`/comptes`** : la liste triée par nom, avec le badge, le nom, les rôles et le statut. Le statut vaut « Actif », « Désactivé », « Bloqué » ou « En attente du mot de passe » (la personne n'a pas encore choisi son mot de passe). Sur téléphone, la liste s'affiche en cartes. Il n'y a pas de recherche : une dizaine de comptes suffit à trier par nom.
- **`/comptes/nouveau`** : le formulaire de création. Ensuite, la page affiche « Compte créé : un lien pour choisir le mot de passe a été envoyé à … ».
- **`/comptes/<numéro de badge>`** : la fiche du compte et son panneau « Historique », en phrases lisibles (`ws-func-05-traceability.md`).
  - L'administrateur y trouve les boutons « Modifier les rôles », « Désactiver » ou « Réactiver », et « Débloquer » pour un compte bloqué.
  - Le coordonnateur ne voit aucun de ces boutons.
- **Les refus du serveur** s'affichent en français : badge ou email déjà pris, dernier administrateur…

## La connexion

- **On se connecte avec son numéro de badge et son mot de passe**, sans code à saisir : la double authentification a été abandonnée le 2026-12-03 (US-026).
- **À chaque connexion réussie, un email prévient le titulaire** (US-026) :
  - objet « CUFDC — Nouvelle connexion à votre compte » ;
  - « Bonjour Marie, une connexion à votre compte (badge B07-42) a eu lieu le jeudi 3 décembre 2026 à 9 h 42. Navigateur : Chrome sur Windows. Adresse IP : 10.0.3.15. Si ce n'est pas vous, contactez l'administrateur informatique. » L'heure est celle de l'AAN ; un navigateur non reconnu s'appelle « navigateur inconnu » ;
  - **il ne retarde ni n'empêche la connexion** : s'il ne part pas, l'échec est noté dans les journaux du serveur ;
  - aucun email pour une connexion refusée ;
  - l'adresse IP et le navigateur ne sont conservés nulle part ailleurs que dans l'email.
- **Des identifiants faux** affichent toujours « Numéro de badge ou mot de passe incorrect. », sans dire lequel des deux est faux. Un numéro de badge inconnu prend le même temps de réponse qu'un mot de passe faux.
- **Un compte désactivé** n'est annoncé comme tel qu'à la personne qui a donné le bon mot de passe.
- **Blocage :** au **5e échec consécutif**, le compte est bloqué (US-025).
  - **À la 4e erreur**, un avertissement : « Numéro de badge ou mot de passe incorrect. Attention : encore une tentative erronée et votre compte sera bloqué. »
  - **Dès la 5e**, et ensuite **quel que soit le mot de passe** : « Votre compte est bloqué après 5 tentatives erronées consécutives. Contactez l'administrateur informatique pour le débloquer. »
  - **Un email part au titulaire, une seule fois**, au moment du blocage : objet « CUFDC — Votre compte est bloqué » ; la date et l'heure, le navigateur et l'adresse IP de la dernière tentative ; « Si ce n'est pas vous, contactez l'administrateur informatique. Seul l'administrateur peut débloquer votre compte. » Comme l'email de connexion, il ne retarde ni n'empêche rien.
  - **Ces messages révèlent qu'un badge existe** (un badge inconnu garde toujours le message générique) : risque accepté le 2026-12-03, sur le réseau interne, un badge n'étant pas un secret. Jusque-là, un compte bloqué ne s'annonçait qu'à qui donnait le bon mot de passe.
  - Seul l'administrateur le débloque, depuis la fiche du compte ou par `unblock-user`.
  - Une connexion réussie ou un déblocage remettent le compteur à zéro.
  - Il n'y a **pas de limite par adresse IP**. C'est un risque accepté pour la V1 (`NFR.md` § Risques).
- **La session expire après 15 minutes sans activité.** Chaque action la prolonge. Une session expirée ramène à l'écran de connexion avec « Votre session a expiré, reconnectez-vous. ».
- **« Se déconnecter »** ferme la session tout de suite.
- **Désactiver ou bloquer un compte** ferme immédiatement toutes ses sessions ouvertes.

## Les droits et les menus

- **Le serveur décide.** Chaque action est refusée (`403` « Votre rôle ne permet pas cette action. ») si aucun des rôles de la personne ne l'autorise, même quand l'interface a été contournée. Masquer un menu ne suffit jamais.
- **Accueil :**
  - « Connecté : Prénom Nom (badge) » ;
  - les rôles en français ;
  - des raccourcis vers les menus de la personne.
- **Menus.** Une personne ne voit que les menus de ses rôles ; avec plusieurs rôles, elle voit l'union de leurs menus.
  - Sur ordinateur, les menus forment une barre à gauche ; sur téléphone, ils s'ouvrent avec un bouton « Menu ».
  - « Demandes et planification » réunit deux onglets, « Demandes » et « Sessions » (US-037) ; le menu reste en évidence sur l'un comme sur l'autre, et sur la fiche d'une demande ou d'une session.
- **Pas de lien souligné** (US-037) : on clique des boutons, ou des éléments qui s'éclairent au survol. Dans un tableau, toute la ligne s'ouvre au clic ; sur téléphone, toute la carte. Le retour vers une liste est un bouton « ← … » en haut de la fiche.
  - Un menu dont l'écran n'existe pas encore mène à « Bientôt disponible ».
  - Une page qu'on n'a pas le droit de voir affiche « Vous n'avez pas accès à cette page. ».

| Menu | Secrétaire | Coordonnateur | Chef de service | Formateur | Admin informatique | Direction |
|---|---|---|---|---|---|---|
| Formations | ✅ | ✅ | ✅ | — | ✅ | ✅ |
| Mes modules | — | — | — | ✅ | — | — |
| Mes sessions | — | — | — | ✅ | — | — |
| Demandes et planification | ✅ | ✅ | ✅ | — | ✅ | ✅ |
| Calendrier | ✅ | ✅ | ✅ | — | ✅ | ✅ |
| Participants | ✅ | ✅ | ✅ | — | ✅ | ✅ |
| Mes demandes de correction | ✅ | ✅ | ✅ | ✅ | — | — |
| Demandes de correction | — | ✅ | — | — | ✅ | — |
| Comptes | — | ✅ | — | — | ✅ | — |
| Vue d'ensemble | — | ✅ | ✅ | — | ✅ | ✅ |

*Tableau validé le 2026-11-17 (US-007) ; « Mes sessions » ajouté le 2026-12-02 (US-020) ; « Mes demandes de correction » décidé le 2026-12-02 (affinage de l'Epic 5) ; « Demandes de correction » ouvert au coordonnateur le 2026-12-02 (US-022). Un Epic qui ajoute un écran le branche sur son menu ; s'il change un droit, il change ce tableau.*

## Le serveur de test

Il tourne sur Render, avec la base sur Neon, et **ne reçoit que des données fictives** : aucun vrai participant, NIF ou CIN. Les emails y partent par Brevo. Les vraies données n'arriveront que sur les serveurs de l'AAN, après l'Epic 7.
