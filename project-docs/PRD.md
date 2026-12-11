---
created: 2026-11-09T00:00:00Z
updated: 2026-12-11T16:09:02Z
---

# PRD.md — CUFDC

**Répond à :** que construisons-nous, pour qui, pourquoi ?
**Dépend de :** rien — **c'est le premier document à remplir.** Le vocabulaire (`GLOSSARY.md`) se construit à partir de ce qui est décidé ici, et non l'inverse.

> **Statut : V1 du PRD, remplie avec l'utilisateur section par section (2026-11-10).** Toute modification ultérieure se note avec sa date et sa raison, sans effacer l'ancienne version.

**En une ligne :** l'application CUFDC retrace les formations que dispense l'Autorité Aéroportuaire Nationale (AAN) et aide à planifier leur calendrier.

---

## 1. Énoncé du produit

> 1. En une ou deux phrases, que fait réellement ce produit, et pour qui est-il ?
> 2. Quel problème réel résout-il ? En résout-il plus d'un, distinct, pour plus d'un public distinct ?
> 3. Pourquoi a-t-il besoin d'exister maintenant, pour cette personne, plutôt que d'être résolu autrement ?

**Ce que fait le produit.** L'application CUFDC retrace les formations que dispense l'Autorité Aéroportuaire Nationale (AAN), à travers sa Coordination de l'Unité de Formation et de Développement des Compétences (CUFDC). Pour chaque formation, elle conserve :
- ses **sessions** et leurs **participants** : une personne inscrite est réputée présente ; une personne qui ne vient pas est retirée de la session, avec un motif.

Les **notes**, les **évaluations**, les **attestations** et les **certificats** ne sont pas suivis dans la V1 (décidé le 2026-11-30, affinage de l'Epic 4 ; §13).

Les formations portent surtout sur la **sûreté et la sécurité** aéroportuaires, par exemple :
- la sensibilisation à la carte d'accès aéroportuaire ;
- la conduite sur le tarmac.

L'application joue deux rôles :
- une **base de données** des formations, à disposition des formateurs, des coordonnateurs et des chefs de service ;
- un **outil de planification** : programmer les sessions de formation et noter les formations demandées, afin d'affiner le calendrier.

**Pour qui.** Le personnel du CUFDC : les formateurs, les coordonnateurs et les chefs de service du CUFDC. Les participants, qu'ils soient internes à l'AAN ou externes (concessionnaires, etc.), n'utilisent pas l'application pour l'instant : ils sont enregistrés à la main par le personnel du CUFDC.

**Le problème résolu.** Aujourd'hui, tout est géré sur papier. Cela pose trois problèmes :
- **les pertes** : un document égaré efface l'historique de formation ;
- **la fiabilité** : les informations sur papier sont difficiles à vérifier et peuvent être erronées ;
- **la dépendance envers une personne** : le suivi repose sur une seule personne ; sans elle, l'information n'est plus accessible.

**Pourquoi maintenant.** Le projet répond à une demande de la direction du CUFDC, adjointe à la direction des ressources humaines de l'AAN.

## 2. Public

> 1. Qui va réellement utiliser ou croiser ceci, dans chacune de ses qualités distinctes — pas seulement l'utilisateur « principal » ?
> 2. Y a-t-il une logique derrière qui obtient l'accès et qui ne l'obtient pas ?
> 3. Quel public compte le plus si ses besoins entrent en conflit avec ceux d'un autre ?

**Les publics.** L'application connaît ces rôles :
- la **secrétaire** (plusieurs personnes peuvent avoir ce rôle), qui enregistre les informations : formations, sessions, participants ;
- le **coordonnateur**, qui supervise et planifie les sessions de formation, et qui voit tout ;
- les **chefs de service du CUFDC**, qui voient tout. Un chef de service extérieur au CUFDC, par exemple celui du service qui demande une formation, **n'a pas accès** à l'application ;
- les **formateurs**, qui voient leurs modules et les noms de leurs participants, et consultent les documents de cours (fichiers PDF, PowerPoint ou Word qu'ils déposent eux-mêmes sur leurs modules, depuis US-034) ;
- l'**administrateur informatique**, qui crée les comptes et effectue les modifications et les suppressions ;
- la **direction du CUFDC**, qui consulte les informations.

Les participants, internes à l'AAN ou externes, ne sont pas des utilisateurs : ils sont enregistrés par la secrétaire (§1).

**Qui obtient l'accès.** Seules les personnes autorisées accèdent à l'application. Ce sont l'administrateur informatique et le coordonnateur qui donnent l'autorisation.

**Qui peut modifier ou supprimer.** Une information déjà enregistrée ne se modifie ou ne se supprime que **par l'intermédiaire de l'administrateur informatique**, y compris quand la demande vient de la secrétaire, du coordonnateur ou d'un chef de service. La personne fait une **demande de modification ou de suppression dans l'application**, et l'administrateur informatique la valide. **L'administrateur, qui valide, corrige aussi directement** ; chacune de ses corrections est journalisée (affinage de l'Epic 5, 2026-12-02).

**Cinq exceptions, voulues** : la secrétaire et le coordonnateur **ajustent une demande de formation** ; l'ajustement change aussi les dates de la formation, que sa session suit (US-039, 2026-12-09) ; le coordonnateur **déclare une session échouée** (affinage de l'Epic 3, 2026-11-23 ; « échouée » plutôt qu'« annulée » depuis US-038, 2026-12-09) ; ceux qui inscrivent **retirent d'une session un inscrit qui n'est pas venu**, avec un motif (affinage de l'Epic 4, 2026-11-30) ; le coordonnateur, le chef de service du CUFDC et l'administrateur **organisent les horaires d'une session** à tout moment, la placent, la déplacent, l'étirent ou la retirent dans sa grille, tant qu'elle n'est ni échouée ni supprimée (US-035, 2026-12-11) ; la secrétaire, le coordonnateur, le chef de service du CUFDC et l'administrateur **préparent l'horaire type d'une formation** à tout moment, tant qu'elle n'est pas supprimée ; il est recopié dans la session de chaque nouvelle demande, sans toucher les sessions déjà créées (US-036, 2026-12-11). Chaque changement reste journalisé et visible dans l'historique.

**Le message d'accueil n'est pas concerné.** Il n'est pas une information enregistrée sur les formations : le coordonnateur l'écrit, le remplace ou le vide lui-même, et chaque changement est journalisé (US-031, 2026-12-09).

**En cas de conflit.** La **simplicité d'utilisation**, surtout pour la secrétaire qui saisit, passe avant le reste, par exemple avant le détail des bilans.

## 3. Scénario idéal de bout en bout

> 1. Décrivez, étape par étape, la meilleure expérience possible d'une personne réelle, du premier contact jusqu'au résultat qu'elle voulait.
> 2. Que faut-il qui soit vrai à chaque étape pour que ce scénario se produise réellement ?
> 3. À quel endroit de ce parcours l'expérience se briserait-elle aujourd'hui si rien de plus n'était construit ?

**Parcours d'une formation, de la demande à la session**
1. **La demande et ses dates.** Le service concerné envoie une requête administrative écrite à la coordination du CUFDC. Elle est **enregistrée dès sa réception**, avec les **dates de début et de fin** de la formation, et cet enregistrement **crée sa session** : une demande, une session ; il n'y a ni validation ni refus (US-033), ni planification à part (US-039, 2026-12-09). La secrétaire, le coordonnateur et l'administrateur peuvent l'ajuster, ses dates comprises : sa session suit.
2. **La session.** Elle est « planifiée », puis « terminée » une fois sa date de fin passée, ou « échouée » : le coordonnateur la déclare ainsi, avec un motif, si la formation n'aura pas lieu, et seulement jusqu'à la veille de son premier jour (US-038). L'état de la demande est celui de sa session.
3. **L'horaire.** Les chefs de service du CUFDC arrangent l'horaire.
4. **Les participants.** Le service demandeur fournit la liste de ses participants ; la secrétaire les enregistre.
5. **La présence.** Une personne inscrite est **réputée présente**. Si elle ne vient pas, elle est **retirée de la session**, avec un motif.

Les évaluations, les attestations et les certificats existent au CUFDC, mais restent **hors de l'application** dans la V1 (§13).

**Où le parcours se brise aujourd'hui.** Aucune étape ne bloque en particulier. Le risque est réparti sur tout le parcours : ce sont les problèmes du papier décrits au §1, c'est-à-dire les pertes, le manque de fiabilité et la dépendance envers une personne.


## 4. Tâches à accomplir (Jobs to Be Done)

> 1. Qu'est-ce que l'utilisateur essaie d'accomplir, indépendamment de toute fonctionnalité que vous pourriez construire ?
> 2. Pour chaque tâche, que fait l'utilisateur aujourd'hui sans ce produit ?
> 3. Quelle tâche, si elle reste non résolue, rend le produit entier sans objet ?

| Rôle | Ce qu'il cherche à accomplir | Aujourd'hui |
|---|---|---|
| Secrétaire | Tenir à jour les formations à venir et leurs participants | Sur papier |
| Coordonnateur | Avoir une vue d'ensemble de l'unité : le calendrier des sessions, le nombre de personnes formées par période | Sur papier |
| Chef de service du CUFDC | Suivre les formations, superviser les cours et les formateurs, organiser les horaires | Sur papier |
| Formateur | Voir ses modules, déposer et ouvrir leurs documents de cours | Sur papier |
| Administrateur informatique | Jouer le rôle de **sentinelle** : gérer les comptes, valider les demandes de modification et de suppression | — |

**La tâche indispensable.** Que l'application soit **simple à utiliser**. Si elle ne l'est pas, le personnel reviendra au papier, et le produit n'aura plus d'objet.

## 5. Expérience produit par paliers *(Conditionnelle — à sauter s'il n'y a qu'un seul palier d'accès ou de capacité)*

> 1. Ce produit a-t-il plus d'un palier d'accès ou de capacité ? Combien, concrètement ?
> 2. Que peut voir ou faire chaque palier que celui du dessous ne peut pas ?
> 3. Une frontière de palier relève-t-elle ici de la confiance et de la sécurité, ou simplement de la richesse fonctionnelle ?

**La section s'applique** : l'application connaît six rôles (§2), avec des droits différents.

| Action | Secrétaire | Coordonnateur | Chef de service du CUFDC | Formateur | Admin informatique | Direction du CUFDC |
|---|---|---|---|---|---|---|
| Enregistrer formations, participants, inscriptions | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ |
| Retirer un inscrit absent, avec un motif (session non terminée) | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ |
| Enregistrer une demande de formation | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ |
| Ajuster une demande de formation, ses dates comprises (une formation terminée : l'administrateur seul) | ✅ | ✅ | ❌ | ❌ | ✅ | ❌ |
| Déclarer une session échouée, avec un motif | ❌ | ✅ | ❌ | ❌ | ✅ | ❌ |
| Organiser les horaires | ❌ | ✅ | ✅ | ❌ | ✅ | ❌ |
| Tout consulter, sauf les données personnelles des participants | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ |
| Voir les données personnelles des participants (NIF, CIN, téléphone) une fois saisies | ❌ | ✅ | ❌ | ❌ | ✅ | ❌ |
| Ajouter ou retirer un participant d'une session terminée | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| Voir ses modules, leurs documents et les **noms** de ses participants | — | — | — | ✅ | — | — |
| Déposer des documents de cours (formateur : sur ses modules seulement, depuis US-034) | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ |
| Demander une modification ou une suppression (le formateur : sur ses modules et ses sessions) | ✅ | ✅ | ✅ | ✅ | — | ❌ |
| Valider cette demande | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| Supprimer ou restaurer une fiche (masquée, jamais effacée) | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| Créer des comptes | ❌ | ✅ | ❌ | ❌ | ✅ | ❌ |

**La saisie revient d'abord à la secrétaire.** Le coordonnateur, les chefs de service et l'administrateur informatique peuvent aussi saisir, mais c'est le rôle de la secrétaire.

**La « personne autorisée »** du §2 est la **direction du CUFDC**, qui consulte.

**Nature des frontières.** Elles relèvent de la **confiance** : seul l'administrateur informatique, la sentinelle, modifie ou supprime une information déjà enregistrée.

## 6. Ce que le produit peut faire

> 1. Listez les capacités concrètes qu'un utilisateur peut invoquer, une par ligne, avec des verbes simples.
> 2. Pour chaque capacité, qu'est-ce qui la déclenche, et quelle en est la sortie réelle ?
> 3. Y a-t-il une capacité que tout le monde supposera existante mais qui n'est en fait pas prévue ? Énoncez-la explicitement comme hors périmètre dès maintenant.

**Organisation des formations.** Une **formation** (par exemple « Conduite sur la rampe — niveau 1 ») contient plusieurs **modules** ; un module est un cours dispensé par un formateur. Une même formation peut être donnée **plusieurs fois par an**, chaque fois sous forme d'une **session**.

Qui peut utiliser chaque capacité : voir le tableau des droits au §5.

**Accès**

| Capacité | Déclencheur | Résultat |
|---|---|---|
| Se connecter | L'utilisateur fournit son **numéro de badge AAN** (format `B00-00`) et son mot de passe | Il accède aux écrans de son rôle ; un email le prévient de chaque connexion à son compte |
| Créer un compte | L'admin ou le coordonnateur renseigne une personne et son rôle | Un compte est créé ; il n'y a pas d'inscription libre |

**Formations, modules et documents**

| Capacité | Déclencheur | Résultat |
|---|---|---|
| Enregistrer une formation | Un utilisateur renseigne son intitulé, son sous-domaine (par exemple Sûreté-Sécurité › Conduite sur la rampe) et une description facultative | La formation existe dans le catalogue |
| Enregistrer un module | Un utilisateur l'ajoute à une formation et lui associe **un seul formateur** | Le module fait partie de la formation |
| Déposer un document de cours | Le formateur actuel joint un fichier PDF, PowerPoint ou Word à son module, ou remplace un document qu'il a déposé (US-034) | Le document est consultable par le formateur actuel du module et l'administrateur |
| Consulter ses modules et leurs documents | Un formateur est connecté | La liste de ses modules et leurs documents |

**Demandes et planification**

| Capacité | Déclencheur | Résultat |
|---|---|---|
| Enregistrer une demande de formation | Un service a envoyé une requête écrite à la coordination ; on saisit les dates de début et de fin de la formation | La demande et sa session, « planifiée », au calendrier (US-039) |
| Ajuster une demande | La secrétaire, le coordonnateur ou l'administrateur la modifie, ses dates comprises | La demande mise à jour ; sa session prend les nouvelles dates et ses horaires se décalent d'autant. Sa formation ne change plus |
| Déclarer une session échouée | Le coordonnateur déclare l'échec avec un motif, jusqu'à la veille de son premier jour | La session et sa demande « échouées », jamais supprimées ; leurs dates ne changent plus |
| Organiser les horaires | Un chef de service du CUFDC, le coordonnateur ou l'administrateur glisse les modules dans la grille de la session (7 h – 17 h, en demi-heures) | Les horaires de la session, avec leur formateur ; un avertissement si un formateur est déjà pris |
| Consulter le calendrier | Tout rôle sauf le formateur ouvre « Sessions et calendrier » | Les sessions du mois, filtrées par domaine et par statut ; le formateur voit ses prochains horaires dans « Mes modules » |

**Participants et inscriptions**

| Capacité | Déclencheur | Résultat |
|---|---|---|
| Enregistrer un participant | Le service demandeur a fourni sa liste ; la secrétaire saisit nom, prénom, NIF et/ou CIN, fonction, service ou entreprise, téléphone (facultatif, avec son pays) | Le participant existe, interne à l'AAN ou externe, et il est inscrit à la session |
| Retrouver et consulter un participant | Un utilisateur (sauf le formateur) cherche par nom ou par NIF / CIN | La liste des participants, et la fiche d'une personne avec ses sessions ; les numéros pour le coordonnateur et l'administrateur seulement |
| Voir ses sessions | Le formateur ouvre « Mes sessions » | Les sessions où il a un horaire, et les seuls noms des inscrits |
| Retirer un inscrit absent | La personne n'est pas venue | Elle est retirée de la session, avec un motif, et ne compte plus parmi les présents ; l'historique garde l'inscription et le retrait |

**Corrections**

| Capacité | Déclencheur | Résultat |
|---|---|---|
| Demander une modification ou une suppression | Un utilisateur repère une erreur dans une information déjà enregistrée | Une demande en attente pour l'admin |
| Suivre et annuler ses demandes | Le demandeur ouvre « Mes demandes de correction » | Le statut de chaque demande, la réponse ou le motif d'un refus ; une demande en attente s'annule |
| Valider ou refuser une demande de correction | L'admin examine la demande | L'information est corrigée ou supprimée, ou la demande est refusée avec un motif. **Supprimer** masque la fiche (qui, quand, pourquoi) sans jamais l'effacer, et seulement si rien n'en dépend |
| Restaurer une fiche supprimée | L'admin la retrouve dans « Fiches supprimées » | La fiche revient dans les listes, avec ce qui avait disparu avec elle ; l'historique garde la suppression et la restauration |

**Consultation**

| Capacité | Déclencheur | Résultat |
|---|---|---|
| Voir la vue d'ensemble de l'unité | Le coordonnateur, un chef de service, l'administrateur informatique ou la direction l'ouvre | Pour la période choisie : les sessions tenues, le nombre de personnes formées, les inscriptions, les demandes reçues, par domaine et interne / externe ; les sessions à venir ; un lien vers le calendrier des sessions |
| Rechercher | Un utilisateur indique un participant, une formation ou une période | Les résultats correspondants, dont l'historique de formation d'un participant. Un participant se retrouve par son nom ou son numéro, avec ses sessions (Epic 4) ; les sessions, par formation, période, domaine et statut (Epic 6) |
| Exporter | Un utilisateur choisit une liste ou un bilan (tous les rôles sauf le formateur ; le bilan, ceux de la vue d'ensemble) | Un fichier **Excel** ou **PDF**, au choix, qui contient ce que l'écran montre à son rôle |

**Notifications.** L'application n'envoie des emails que pour l'**accès** : le lien pour choisir son premier mot de passe à la création d'un compte, le mot de passe oublié, l'email à chaque connexion et l'email de blocage du compte. Elle n'envoie aucun SMS (la double authentification par email ou SMS a été abandonnée le 2026-12-03). Il n'y a pas d'autre notification dans la V1 : l'information circule de vive voix, comme aujourd'hui.

**Ce que tout le monde supposera, mais qui n'est pas prévu.**
- Les participants n'ont **pas de compte** : ils ne se connectent pas.
- L'application **ne suit pas** les notes, les attestations ni les certificats dans la V1 (§13).
- **Aucun paiement.**
- **Aucune notification** en dehors des emails d'accès (premier mot de passe, mot de passe oublié, connexion, blocage) : ni pour les demandes de correction, ni de rappel avant une session. Les participants ne sont pas convoqués par l'application.

## 7. Ce que le produit ne doit jamais faire

> 1. Qu'est-ce qui serait activement nuisible, gênant ou dangereux si ce produit le faisait, ne serait-ce qu'une fois ?
> 2. Y a-t-il des sujets, des données ou des actions qui doivent toujours être redirigés vers un humain plutôt que traités automatiquement ?
> 3. Quel est le pire détournement plausible, et ce document dit-il ce qui se passe si quelqu'un l'essaie ?

L'application ne doit **jamais** :
- **montrer au formateur les données personnelles des participants** (NIF, CIN, téléphone). Le formateur fait son cours et ne voit que les noms de ses participants. Une fois ces données saisies, **seuls le coordonnateur et l'administrateur informatique** peuvent les voir ; la secrétaire les saisit mais ne les revoit pas ;
- **effacer une information sans laisser de trace** : toute modification et toute suppression est conservée, avec qui l'a faite, quoi et quand ;
- **cacher l'historique** : l'historique des modifications d'une information reste visible ;
- **laisser inscrire une personne qui n'a pas suivi la formation** sans que cela se voie. Deux garde-fous :
  - une fois la session terminée, **seul l'administrateur informatique** peut encore y ajouter un participant ;
  - chaque inscription garde **le nom de la personne qui l'a faite**, et le coordonnateur peut le vérifier ;
- **faire sortir par un export** des données qu'un rôle ne voit pas à l'écran : un fichier Excel ou PDF contient ce que l'écran montre à la personne qui l'exporte, ni plus ni moins (Epic 6).

**Ce qui passe toujours par un humain.** Toute modification ou suppression d'une information déjà enregistrée passe par l'administrateur informatique (§2).

## 8. Voix et persona *(Conditionnelle — à sauter s'il n'y a aucune composante conversationnelle ou de voix de marque)*

> 1. Ce produit « parle »-t-il directement à quelqu'un — conversation, notifications, texte généré ? Si non, cette section ne s'applique pas.
> 2. Si oui, de qui est-ce la voix : celle d'une entreprise, d'un persona, la vôtre ?
> 3. Quel ton sonnerait faux pour ce produit, même en étant factuellement exact ?

**Non applicable.** L'application n'a ni composante conversationnelle ni voix de marque.

## 9. Modèle d'accès

> 1. Comment passe-t-on de « aucun accès » à « a l'accès » ? Qui l'approuve, si quelqu'un l'approuve ?
> 2. Qu'est-ce qui est stocké sur qui a l'accès, et qui peut le révoquer ?
> 3. Y a-t-il une différence entre « connecté » et « assez de confiance pour tout voir » ?

**Obtenir l'accès.** Il n'y a pas d'inscription libre. L'administrateur informatique ou le coordonnateur crée le compte d'un membre du personnel du CUFDC (§2).

**Se connecter.** L'utilisateur se connecte avec :
- son numéro de badge AAN (format `B00-00`) ;
- son mot de passe.

Il n'y a **pas de double authentification** (abandonnée le 2026-12-03) : à la place, **un email prévient le titulaire de chaque connexion** à son compte, avec la date, l'heure, le navigateur et l'adresse IP. Une connexion qui n'est pas la sienne se remarque ainsi tout de suite. Un email le prévient aussi quand son compte se bloque.

**Mot de passe oublié.** L'utilisateur le réinitialise lui-même, par email.

**Les rôles.** Une même personne peut avoir **plusieurs rôles**, par exemple chef de service et formateur. Seul l'**administrateur informatique** change les rôles.

**Retirer l'accès.** Quand une personne quitte le CUFDC ou change de poste, l'administrateur informatique **désactive** son compte. Le compte n'est pas supprimé : son historique reste.

**Déconnexion automatique.** Après **15 minutes** d'inactivité, l'utilisateur est déconnecté.

**Connecté ne veut pas dire tout voir.** Ce qu'un utilisateur voit dépend de son rôle (§5). Les données personnelles des participants restent réservées au coordonnateur et à l'administrateur informatique (§7).

## 10. Observabilité

> 1. Une fois en service, quelle est la première question à laquelle vous voudrez une réponse sur l'usage réel ?
> 2. De quoi auriez-vous besoin d'être alerté rapidement si quelque chose commençait à mal tourner ?
> 3. Qui regarde ces données, et à quelle fréquence ?

**L'usage à suivre.**
- **L'usage par la secrétaire** : saisit-elle vraiment tout dans l'application, ou le papier continue-t-il en parallèle ?
- **Le nombre de formations** enregistrées et suivies dans l'application.

**Les alertes, pour l'administrateur informatique.**
- plusieurs connexions échouées sur un même badge (tentative d'intrusion) ;
- l'application hors service ;
- les emails de sécurité (connexion, blocage, mot de passe oublié, premier mot de passe) qui ne partent plus ;
- de nombreuses suppressions en peu de temps.

**Qui regarde, et quand.** L'administrateur informatique consulte ces informations **chaque semaine**. Le coordonnateur et la direction du CUFDC les consultent **chaque mois**.

## 11. Critères de succès

> 1. Comment saurez-vous, concrètement, que ce produit fonctionne comme prévu ?
> 2. Le succès se mesure-t-il à l'usage, à un résultat pour l'utilisateur, ou à votre propre jugement ?
> 3. Quelle est la plus petite version du « succès » qui vaudrait quand même d'avoir été livrée ?

**L'application réussit si :**
1. **75 % des formations données pendant les 3 premiers mois** de service y sont enregistrées (par exemple, au moins 3 sessions sur 4) ;
2. l'historique et les informations d'une formation se retrouvent en **2 minutes au plus**.

**Qui juge.** La **direction du CUFDC** et les **utilisateurs**.

**Pas de version réduite.** Il n'y a pas de MVP : la V1 est une application **complète, viable et testable**, qui couvre toutes les capacités du §6.

**Les anciennes formations sur papier** sont ressaisies dans l'application **au fur et à mesure**, pour qu'elles puissent elles aussi être retracées.

## 12. Critères d'échec et bloquants de mise en service

> 1. Que faut-il qui soit vrai avant que ceci soit autorisé à passer en service, de façon non négociable ?
> 2. Qu'est-ce qui vous ferait le retirer après le lancement ?
> 3. Y a-t-il ici une différence entre « pas encore parfait » et « réellement bloquant » ?

**Conditions de mise en service, toutes non négociables :**
- l'email à chaque connexion et le mot de passe oublié fonctionnent ;
- les données personnelles des participants sont protégées comme le prévoit le §7 ;
- les utilisateurs ont été formés à l'application ;
- une sauvegarde des données est en place ;
- la direction du CUFDC a validé l'application.

**Ce qui ferait retirer l'application après son lancement :**
- une **fuite de données** ;
- une **interface trop difficile à utiliser** : le personnel reviendrait au papier ;
- une **application hors service**.

**« Pas encore parfait » ou « bloquant ».**
- **Tolérable au lancement :**
  - un export PDF à la mise en page imparfaite ;
  - un libellé maladroit ;
  - un indicateur secondaire absent de la vue d'ensemble.
- **Bloquant :**
  - toute fuite de données personnelles ;
  - une modification ou une suppression qui ne laisse pas de trace ;
  - une connexion impossible pour un compte valide ;
  - une recherche qui dépasse 2 minutes ;
  - une saisie si compliquée que la secrétaire garde le papier.

## 13. Hors périmètre — V1

> 1. Que ne construisez-vous délibérément pas encore, même si c'est connexe ?
> 2. Que répondriez-vous à quelqu'un qui demande « pourquoi ça ne fait pas X » pour chaque élément exclu ?
> 3. Y a-t-il ici quelque chose qu'un lecteur novice supposerait probablement inclus ?

La V1 ne comprend pas :
- **aucun paiement** ;
- **de comptes pour les participants** : la secrétaire les enregistre ;
- **les notes, les évaluations, les attestations et les certificats** (décidé le 2026-11-30) : une personne inscrite est réputée présente, et rien d'autre n'est suivi pour elle ; ces documents restent sur papier ;
- **de notifications**, sauf les emails de l'accès (premier mot de passe, mot de passe oublié, connexion, blocage) ;
- **de double authentification** ni **de SMS** (abandonnés le 2026-12-03, au profit d'un email à chaque connexion) ;
- **les convocations des participants** ;
- **d'application mobile** : la V1 est un **site web**, utilisable aussi sur téléphone connecté au réseau interne de l'AAN ;
- **d'accès depuis internet** : l'application reste sur le réseau interne de l'AAN ;
- **l'inscription des participants par les services demandeurs** eux-mêmes ;
- **le suivi des salles et du matériel** de formation ;
- **de lien avec un autre système de l'AAN** (ressources humaines, contrôle des badges…) ;
- **de mode hors ligne** : sans connexion internet, il faut attendre son retour pour saisir. C'est une amélioration envisagée pour plus tard.

## 14. Documents liés

> 1. De quels autres documents un nouveau lecteur a-t-il besoin, et dans quel ordre ?
> 2. Existe-t-il une carte canonique unique de tous les documents du projet, ou cette liste risque-t-elle de devenir une seconde copie qui dérive ?

**Ordre de lecture :** `PRD.md` → `NFR.md` → `SOLUTION_DESIGN.md` → `PLAN.md` → `GLOSSARY.md` → `PROJECT_WORKFLOW.md`.

**La carte de tous les documents** est tenue à un seul endroit, `AGENTS.md` (§ Carte des dossiers et § Renvois), pour ne pas en faire une seconde copie qui dériverait.

---
