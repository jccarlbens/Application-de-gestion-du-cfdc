---
created: 2026-11-09T00:00:00Z
updated: 2026-12-03T20:40:54Z
---

# NFR.md — CUFDC

**Répond à :** quel niveau de qualité ce produit doit-il atteindre ?
**Dépend de :** `PRD.md` (document compagnon, et non un sous-ensemble de celui-ci).

> **Statut : structure de départ.** Modèle ISO 25010, générique — il y a peu à généraliser ici, mais chaque question mérite quand même une vraie réponse pour CE projet, et non une réponse générique qui conviendrait à n'importe quel projet.
>
> **Note sur le sigle.** `NFR` veut dire *Non-Functional Requirements* — les exigences non fonctionnelles. Le nom du fichier reste en anglais, comme tous les chemins de ce kit.

---

## Performance

> 1. Quel temps de réponse donnerait à un utilisateur réel l'impression que c'est cassé ?
> 2. Y a-t-il un moment de charge de pointe connu ?
> 3. Que mesure-t-on réellement — le temps de chargement d'une page, la latence d'une API, autre chose ?

- **Seuil de l'inacceptable :** ouvrir une page ou enregistrer une saisie ne prend **jamais plus de 5 secondes**.
- **Recherche :** l'historique et les informations d'une formation se retrouvent en **2 minutes au plus**, gestes de l'utilisateur compris (`PRD.md` §11).
- **Pointes de charge :** elles dépendent des demandes de formation, par exemple une formation avec beaucoup de participants à saisir d'un coup.
- **Utilisateurs simultanés :** **10** au maximum.

## Fiabilité et disponibilité

> 1. Que signifie « en panne » pour ce produit, précisément ?
> 2. Une indisponibilité est-elle acceptable, et quand ?
> 3. Quel est le plan si une dépendance dont ceci dépend tombe ?

- **Disponibilité :** l'application est accessible **24 h/24, 7 j/7**.
- **Panne tolérée :** au plus **une heure** avant que ce soit grave. Une application hors service est un motif de retrait (`PRD.md` §12).
- **Coupure d'internet :** pouvoir continuer à saisir **hors ligne**, puis envoyer les saisies au retour de la connexion, serait intéressant, mais c'est une **amélioration ultérieure**, hors de la V1.
- **Si l'envoi des emails tombe :**
  - la **connexion continue** : l'email de connexion et celui de blocage partent après la réponse, et leur échec n'est noté que dans les journaux du serveur ;
  - **le mot de passe oublié ne marche plus**, et la création d'un compte échoue (son lien ne part pas) ; la personne attend le retour du service d'emails (§ Risques).

## Capacité de montée en charge

> 1. Que se passe-t-il si l'usage est multiplié par dix du jour au lendemain ?
> 2. Quelle ressource s'épuise la première ?
> 3. La montée en charge est-elle ici un risque réel à court terme, ou une hypothèse pour la V1 ?

**Pas de montée en charge prévue.** L'application sert le personnel du CUFDC, une dizaine de personnes, et aucune extension à d'autres directions ou aéroports de l'AAN n'est envisagée. La montée en charge n'est pas un risque pour la V1.

## Sécurité

> 1. Quelle est la chose la plus sensible que ce système détient ?
> 2. Qui ne doit jamais pouvoir y accéder ?
> 3. Quel est le pire scénario de compromission, et est-il survivable ?

**Ce que le système détient de plus sensible :** les données personnelles des participants (NIF, CIN, téléphone).

**Qui ne doit jamais y accéder :** toute personne extérieure au CUFDC, y compris un chef de service d'un autre service de l'AAN. Au sein du CUFDC, les données personnelles ne sont visibles que du coordonnateur et de l'administrateur informatique, une fois saisies (`PRD.md` §7).

**Le pire scénario :** une fuite de données personnelles. C'est un motif de retrait de l'application (`PRD.md` §12).

**Les mesures :**
- **Connexion** par numéro de badge AAN et mot de passe ; **un email au titulaire à chaque connexion** et quand son compte se bloque (la double authentification a été abandonnée le 2026-12-03).
- **Mot de passe :** au moins **8 caractères**, dont au moins un chiffre ; **aucun changement obligatoire** à intervalle fixe.
- **Blocage :** après **5 échecs** de connexion, le compte est bloqué ; seul l'**administrateur informatique** le débloque.
- **Déconnexion automatique** après 15 minutes d'inactivité.
- **Traçabilité :** chaque modification et chaque suppression garde qui, quoi et quand.
- **Hébergement :** sur les **serveurs de l'AAN**, gérés par le **service informatique de l'AAN**.
- **Données personnelles en base :** le NIF, le CIN et le téléphone **ne sont pas chiffrés** dans la V1. Ils sont protégés par les droits, par le serveur qui les retire de ses réponses pour les autres rôles, par le masquage dans l'historique et par l'hébergement sur le réseau interne de l'AAN. À revoir si l'AAN l'exige (clôture de l'Epic 4, 2026-12-02).

## Utilisabilité et accessibilité

> 1. Qui pourrait avoir du mal à utiliser ceci tel que conçu — appareil, langue, capacités ?
> 2. Y a-t-il une norme d'accessibilité minimale visée ?
> 3. Quelle est la tâche la plus simple qu'un utilisateur novice doit pouvoir accomplir sans aide ?

**La simplicité d'utilisation est l'exigence première** (`PRD.md` §2 et §4) : une interface difficile ferait revenir le personnel au papier, et c'est un motif de retrait (`PRD.md` §12).

- **Langue :** l'interface est en **français** seulement.
- **Prise en main :** une **formation** des utilisateurs suffit ; pas d'aide à l'écran ni de guide exigés. Cette formation est une condition de mise en service (`PRD.md` §12).
- **Test du novice :** un nouvel utilisateur sait **inscrire un participant à une session** sans aide.
- **Accessibilité :** pas de norme visée ; un texte **lisible** et bien contrasté suffit.

## Compatibilité

> 1. Sur quels environnements (navigateurs, appareils, systèmes d'exploitation) ceci doit-il réellement fonctionner ?
> 2. Y a-t-il un environnement explicitement non pris en charge ?
> 3. Faut-il interopérer avec un système existant ?

- **Appareils :** les **ordinateurs Windows** du CUFDC, des postes **pas très récents**. L'application est un site web, utilisable aussi sur téléphone (`PRD.md` §13), mais l'ordinateur est l'usage principal.
- **Système et navigateurs :** **Windows 10**, avec **Google Chrome** et **Microsoft Edge**. Les autres navigateurs ne sont pas pris en charge.
- **Interopérabilité :** aucune. L'application n'est reliée à aucun autre système de l'AAN (`PRD.md` §13).

## Conformité et aspects juridiques

> 1. Quelle réglementation s'applique à ces données ou à ce public ?
> 2. Quel consentement ou quelle information est légalement exigé avant de collecter des données ?
> 3. Qui est responsable si cela tourne mal ?

- **Réglementation :** aucune loi ni règle particulière de l'AAN ou de l'aviation civile ne s'applique aux données ou à la conservation des dossiers de formation, à la connaissance de l'équipe.
- **Information des participants :** les participants sont **informés** que leurs données personnelles (NIF, CIN, téléphone) sont enregistrées ; ils en sont informés **oralement**.
- **Responsable des données :** la **coordination du CUFDC**.

## Maintenabilité

> 1. À quel point est-il facile, pour une personne future — y compris vous-même plus tard — de modifier ceci sans danger ?
> 2. Quel est le plan pour maintenir la documentation en phase avec le code ?
> 3. Y a-t-il une suite de tests, et que couvre-t-elle réellement ?

- **Qui maintient :** l'**administrateur informatique**, qui est aussi l'auteur du projet, avec un **partenaire de travail** qui peut le remplacer.
- **Documentation :** elle suit le code selon `PROJECT_WORKFLOW.md` (§ Quel document mettre à jour, et quand).
- **Tests :** l'application doit être **testable** (`PRD.md` §11). *(à préciser dans `SOLUTION_DESIGN.md` et `PROJECT_WORKFLOW.md` : quels tests, et quand ils tournent)*

## Portabilité

> 1. Ceci pourrait-il déménager chez un autre hébergeur sans réécriture complète ?
> 2. Y a-t-il quelque chose de codé en dur pour un fournisseur unique qui ne devrait pas l'être ?

L'application doit pouvoir **changer de serveur sans réécriture** : vers un autre serveur de l'AAN, ou chez un hébergeur externe. Rien ne doit être codé en dur pour un serveur ou un fournisseur précis (adresses, fournisseur d'emails) ; tout cela passe par la configuration.

## Observabilité et supervision

> 1. De quoi voudriez-vous être alerté immédiatement en cas de panne ?
> 2. Qu'est-ce qui est journalisé aujourd'hui, par rapport à ce qui devrait l'être ?
> 3. Qui surveille cela réellement ?

Repris de `PRD.md` §10, qui reste la source.
- **Alertes immédiates, pour l'administrateur informatique :** plusieurs connexions échouées sur un même badge, application hors service, emails de sécurité qui ne partent plus, nombreuses suppressions en peu de temps.
- **Journalisé :** chaque connexion (réussie ou échouée), chaque modification et chaque suppression, avec qui, quoi et quand (`PRD.md` §7).
- **Qui surveille :** l'administrateur informatique chaque semaine ; le coordonnateur et la direction du CUFDC chaque mois, pour l'usage.

## Reprise après sinistre et sauvegardes

> 1. Quel est le pire scénario de perte de données, et comment vous en remettriez-vous ?
> 2. À quelle fréquence les données sont-elles sauvegardées, et une restauration a-t-elle déjà été réellement testée ?
> 3. Quelle perte de données (RPO) et quelle indisponibilité (RTO) sont acceptables ?

- **Sauvegarde :** **chaque jour**, sous la responsabilité de l'**administrateur informatique**. Une sauvegarde en place est une condition de mise en service (`PRD.md` §12).
- **Perte de données acceptable (RPO) :** **deux journées** de saisie au plus.
- **Indisponibilité acceptable (RTO) :** **une heure** au plus (§ Fiabilité).
- **Restauration :** une restauration est testée **avant la mise en service**, puis **une fois par mois**.

## Risques et mesures d'atténuation

> 1. Qu'est-ce qui risque le plus de mal tourner avant la livraison ?
> 2. Pour chaque risque, quel est le plan s'il se produit malgré tout ?
> 3. De quel risque, s'il se produisait, serait-il le plus difficile de se relever ?

| Risque | Plan |
|---|---|
| **Dépendance envers une seule personne** : l'administrateur informatique valide les corrections, débloque les comptes, fait les sauvegardes et maintient l'application. C'est le problème même que l'application doit supprimer (`PRD.md` §1) | Un **partenaire de travail** peut le remplacer ; la documentation du projet doit lui suffire pour reprendre |
| **Accès aux serveurs de l'AAN** difficile ou lent à obtenir auprès du service informatique | Développer et faire tester sur un **hébergement temporaire**, puis migrer vers les serveurs de l'AAN (§ Portabilité) |
| **Essais de nombreux numéros de badge** sur le serveur de test, public sur internet : le blocage après 5 échecs protège chaque compte, mais pas contre l'essai de beaucoup de comptes différents | **Risque accepté** pour la V1 (US-004, décision 5B) : aucune limite par adresse IP. Le serveur de test ne contient que des données fictives ; les serveurs de l'AAN seront sur le réseau interne. À revoir si l'application devait un jour être joignable depuis internet |
| **Pas de double authentification** : un mot de passe volé suffit pour entrer | **Choix du 2026-12-03** (Epic 7) : un email prévient le titulaire de chaque connexion, avec la date, le navigateur et l'adresse IP ; il signale une connexion qui n'est pas la sienne à l'administrateur, qui désactive le compte. L'application reste sur le réseau interne |
| **Les messages d'avertissement et de blocage révèlent qu'un badge existe** (à la 4e et à la 5e erreur ; un badge inconnu garde le message générique) | **Risque accepté** le 2026-12-03 (US-025) : sur le réseau interne, un badge n'est pas un secret ; le blocage après 5 échecs reste la protection |
| **Le service d'emails en panne** empêche le mot de passe oublié, et l'administrateur n'a aucun moyen de redonner un mot de passe | **Risque accepté** le 2026-12-03 : la personne attend le retour du service d'emails ; la connexion, elle, continue (§ Fiabilité) |
| **Un fichier exporté quitte l'application** : une fois téléchargé, rien ne contrôle où va une liste de participants ou un bilan | **Risque accepté** le 2026-12-03 (Epic 6) : l'export ne contient que ce que l'écran montre au rôle (NIF, CIN et téléphone seulement pour le coordonnateur et l'administrateur) ; le formateur n'exporte rien ; le PDF porte « Édité le … par … », qui dit qui l'a sorti |

## Dépendances

> 1. De quels services externes, bibliothèques ou personnes ceci dépend-il pour fonctionner ?
> 2. Que se passe-t-il si l'un devient indisponible ou change son API ?
> 3. Y a-t-il parmi eux un point de défaillance unique ?

| Dépendance | Si elle devient indisponible |
|---|---|
| **Serveurs de l'AAN**, gérés par le service informatique de l'AAN | L'application est hors service ; à rétablir en une heure au plus (§ Fiabilité) |
| **Service d'envoi d'emails** (premier mot de passe, mot de passe oublié, emails de connexion et de blocage) | La connexion continue ; le mot de passe oublié et la création de comptes attendent son retour (§ Fiabilité) |
| **L'administrateur informatique**, mainteneur | Son partenaire de travail le remplace (§ Risques) |

**Point de défaillance unique :** les serveurs de l'AAN.

---
