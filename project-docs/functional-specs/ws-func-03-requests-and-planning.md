---
created: 2026-11-30T00:00:00Z
updated: 2026-12-11T16:44:08Z
---

# WS-03 — Demandes et planification : comportement

**Répond à :** comment une demande de formation devient-elle une session datée, avec ses horaires, et que voit chacun au calendrier ?
**Construit par :** Epic 3 (US-014 à US-017) ; revu par US-033 et US-039 (Epic 8).
**Implémentation :** `technical-specs/ws-tech-03-requests-and-planning.md`. **Journal :** `ws-func-05-traceability.md`.

## Qui fait quoi

| Action | Secrétaire | Coordonnateur | Chef de service | Formateur | Admin informatique | Direction |
|---|---|---|---|---|---|---|
| Voir les demandes, les sessions, leurs horaires, le calendrier et leurs historiques | ✅ | ✅ | ✅ | — | ✅ | ✅ |
| Enregistrer une demande de formation | ✅ | ✅ | ✅ | — | ✅ | — |
| Ajuster une demande, ses dates comprises (pas sa formation) | ✅ | ✅ | — | — | ✅ | — |
| Changer les dates d'une formation terminée, remettre une session échouée en « planifiée » | — | — | — | — | ✅ | — |
| Déclarer une session échouée (jusqu'à la veille de son premier jour) | — | ✅ | — | — | ✅ | — |
| Placer, déplacer, étirer, retirer un horaire (la grille) | — | ✅ | ✅ | — | ✅ | — |
| Voir ses prochains horaires dans « Mes modules » | — | — | — | ✅ | — | — |

**Rien ne s'efface** : supprimer masque une fiche (`ws-func-05-traceability.md`) ; un horaire retiré disparaît de la grille, et l'historique de la session garde son contenu. **Trois exceptions voulues** à la règle « seul l'administrateur modifie ce qui est enregistré » (`PRD.md` §2) : **ajuster une demande**, ses dates comprises, **déclarer une session échouée** et **organiser les horaires** (US-035). Chaque changement est journalisé.

## Demandes de formation

Attention à l'homonyme : une **demande de formation** n'est pas une demande de correction (`ws-func-05-traceability.md`).

- **Elle s'enregistre dès sa réception, avec ses dates, et crée sa session** (US-039, 2026-12-09) : une demande, une session, enregistrées ensemble. Champs :
  - **service demandeur**, en texte libre (150 caractères), avec une case **interne à l'AAN / entreprise externe** : la liste des services n'a pas encore été fournie ;
  - **date de réception** : aujourd'hui par défaut, jamais dans le futur ;
  - **formation demandée**, prise dans le catalogue. Si elle n'y est pas, on la crée d'abord : le formulaire propose un lien « Nouvelle formation » ;
  - **nombre de participants prévu**, de 1 à 500 ;
  - **dates de début et de fin de la formation**, obligatoires : « Les dates de début et de fin de la formation sont obligatoires. », « La date de fin ne peut pas précéder la date de début. » ; elles remplacent la période souhaitée ;
  - **commentaire** (facultatif, 2 000).
- **L'horaire type de la formation est recopié dans sa session** (US-036, 2026-12-11), dans le même enregistrement : le jour N de l'horaire type tombe sur le N-ième jour du lundi au vendredi à partir du premier jour de la session (une session qui commence un jeudi : jeudi = jour 1, vendredi = jour 2, lundi = jour 3) ; le week-end est sauté.
  - Ce qui ne tient pas dans les jours ouvrables de la session n'est pas recopié ; une session plus longue garde ses jours en plus vides.
  - **Juste après l'enregistrement**, la fiche de la demande dit combien d'horaires ont été recopiés (avec « Voir la session »), quels jours de l'horaire type ne l'ont pas été (« La session est plus courte que l'horaire type : jours 4 et 5 non recopiés. »), et les **chevauchements** découverts : le même formateur déjà pris dans une autre session, à la même heure. Rien n'est refusé.
  - L'horaire recopié s'ajuste ensuite dans la grille de la session, sans toucher à l'horaire type.
- **Il n'y a ni validation ni refus** (US-033), **ni planification à part** (US-039) : la formation est ensuite faite, ou elle n'aura pas lieu, et la session est déclarée échouée (US-038).
- **Son état est celui de sa session**, calculé : **Planifiée**, **Terminée** (date de fin passée), **Échouée**. « Reçue », « Sans suite » et « Classer sans suite » n'existent plus.
- **Ajuster** reste possible dans tous les états, sauf **la formation**, qui ne change plus : « Cette demande a sa session : sa formation ne change plus. » **Changer ses dates déplace sa session**, aux limites d'un report :
  - une session échouée ne bouge plus : « Sa session est échouée : ses dates ne changent plus. » ;
  - une formation terminée : l'administrateur seul (« Cette formation est terminée : seul l'administrateur informatique peut changer ses dates. ») ;
  - ses horaires **se décalent** du même nombre de jours que le début ; si l'un d'eux tomberait après la nouvelle date de fin, le changement est refusé : « L'horaire du 07/12/2026, décalé au 14/12/2026, tomberait après la nouvelle date de fin : raccourcissez moins la formation, ou retirez d'abord cet horaire. » (sans « décalé au … » quand seule la fin change).
- **Supprimer une demande** (l'administrateur) emporte sa session, si personne n'y est inscrit (« sa session a des inscrits ») ; la restaurer ramène sa session et ses horaires. Une session née d'une demande ne se supprime pas seule : « supprimez plutôt la demande ».
- **Onglet « Demandes » de « Demandes et planification »** (`/demandes`, l'onglet par défaut du menu ; US-037) : de la plus récente à la plus ancienne, filtrées par état (« Planifiée » par défaut ; Terminée, Échouée, Toutes), avec la date, le service, la formation, le nombre de participants et l'état. L'état choisi se garde dans l'adresse (`?etat=failed`, `?etat=toutes`…). Toute la ligne ouvre la demande ; sur téléphone, des cartes. « Nouvelle demande » est en tête des deux onglets, pour qui enregistre les demandes.
- **La fiche d'une demande** montre les dates de la formation, qui mènent à sa session ; « Modifier » change aussi les dates.
- **Les données d'avant** ont été converties : avant US-033, une demande refusée devenait « Sans suite » ; à US-039, chaque demande sans session a reçu une session d'un jour, à sa date de réception, au journal (« Conversion des données (US-039) »).

## Sessions

Attention à l'homonyme : une **session de formation** n'est pas une session de connexion.

- **Elle naît de sa demande** (US-039) : la formation et les dates de la demande ; plus de « Planifier une session », ni de libellé saisi (les libellés d'avant restent affichés).
  - **Durée indéterminée** : un jour ou trois mois ; seule la fin ne peut pas précéder le début.
  - **Dates passées permises**, pour enregistrer une formation déjà donnée.
- **Statut affiché :** « Planifiée », « Terminée » ou « Échouée ».
  - **« Terminée » se déduit** : la date de fin est passée, dans le calendrier de l'AAN. Une session qui finit aujourd'hui est encore « Planifiée ».
- **Ses dates se changent en modifiant sa demande** (§ Demandes de formation) ; la fiche le dit. « Reporter » n'existe plus.
- **Annuler** avec un motif : la session reste visible, « Annulée ». Elle ne revient pas à « planifiée », sauf correction par l'administrateur (« annulation corrigée »).
- **La fiche d'une session** : formation, libellé (s'il en a un), dates, statut, demande d'origine, horaires, historique. La fiche d'une formation liste ses sessions.

## Horaires : la grille de la session

Avant US-035, un horaire s'appelait un « créneau » et se saisissait par un formulaire ; le mot a disparu de l'interface et du code (la table `session_slots` est devenue `schedule_blocks`).

- **Un horaire** : une date dans les dates de la session, une heure de début et une heure de fin **à l'heure ou à la demi-heure, entre 7 h et 17 h**, et un **module** facultatif de la formation de la session (« Sans module » sinon). Une journée peut garder des heures vides : 7 h – 17 h est l'amplitude possible, pas une journée à remplir.
  - **Le formateur d'un horaire est celui, actuel, du module.** Si le formateur du module change, l'horaire le suit. Un module « à désigner » donne un horaire sans formateur.
- **La grille**, sur la fiche de la session : **une semaine à la fois**, du lundi au vendredi, en **cases d'une demi-heure** de 7 h à 17 h, les heures marquées ; les jours hors de la session sont grisés ; « Semaine précédente / suivante ». **Samedi et dimanche** sont repliés derrière « Afficher le week-end », et montrés d'office si la semaine a un horaire ce jour-là. Chaque horaire est un bloc qui porte le module, son formateur et les heures ; deux horaires qui se chevauchent se rangent côte à côte. Sur téléphone, la grille défile à l'horizontale, pas la page.
- **Organiser** (coordonnateur, chef de service du CUFDC, administrateur), **à tout moment**, même une session commencée ou terminée, tant qu'elle n'est ni échouée ni supprimée (US-035, **exception voulue**, `PRD.md` §2) :
  - **glisser** un module de la liste (ou « Sans module ») sur une case : un horaire d'une demi-heure ; ou **cliquer une case vide** et y choisir le module ;
  - **déplacer** un bloc en le glissant (sa durée reste ; il ne sort pas de la grille) ; **l'allonger ou le raccourcir** par sa poignée du bas (au moins une demi-heure) ;
  - **le retirer** (×), après confirmation ;
  - **au clavier** : une case vide se clique ; sur un bloc ou sa poignée, Espace le prend, les flèches le déplacent d'un jour ou d'une demi-heure, Espace le pose, Échap annule. À la souris et au doigt, le geste est le même.
  - Le serveur refuse un horaire qui ne tombe pas sur la grille : « Un horaire commence et finit à l'heure ou à la demi-heure, entre 7 h et 17 h. »
- **« Hors de la grille »** : les horaires enregistrés avant US-035 qui ne tombent pas sur la grille (au quart d'heure, avant 7 h ou après 17 h) restent tels quels, listés sous la grille, où l'on peut les retirer.
- **Chevauchements :** un **avertissement**, jamais un refus, quand le formateur a déjà un autre horaire qui chevauche, dans n'importe quelle session non échouée, ou quand deux horaires de la même session se chevauchent. L'avertissement nomme l'autre horaire : « Le même formateur est déjà pris : … (Groupe B) — mercredi 2 décembre 2026, 10 h 00 – 11 h 00 ». L'enregistrement reste fait. Les salles ne sont pas suivies (`PRD.md` §13).
- Un horaire retiré disparaît de la grille ; l'historique de la session garde son contenu et qui l'a retiré. La secrétaire et la direction voient la grille sans geste.

## Calendrier (menu « Calendrier »)

- **Une grille par mois**, du **lundi au dimanche**, complétée par les jours des mois voisins ; samedi et dimanche en grisé ; aujourd'hui mis en évidence.
- **Le mois affiché se garde dans l'adresse** (`/calendrier?mois=2026-12`) ; le mois courant par défaut. Une ancienne adresse `/sessions?mois=…` mène au même mois du calendrier (US-037). Boutons « Mois précédent », « Mois suivant » et « Aujourd'hui ».
- **Une session paraît chaque jour où elle se tient**, avec son intitulé, son libellé et la couleur de son statut ; une session échouée est barrée. **Au plus 3 sessions par case**, puis « +N autres ».
- **Un clic sur un jour** liste toutes ses sessions sous la grille ; un clic sur une session ouvre sa fiche, dont le bouton « ← Calendrier » ramène au même mois.
- **Filtres :** par **domaine**, et par **statut** : par défaut « Planifiées et terminées » (les échouées masquées) ; « Toutes », « Planifiées », « Terminées », « Échouées ».
- **Sur téléphone**, la liste des sessions du mois affiché remplace la grille, avec la même navigation et les mêmes filtres.
- Le calendrier montre les sessions, pas les horaires : les heures sont sur la fiche de chaque session.
- **La liste des sessions** (US-028) est l'onglet « Sessions » de « Demandes et planification » depuis US-037 : `functional-specs/ws-func-06-consultation.md` § Rechercher des sessions.

## Le formateur

- Il **n'ouvre ni les demandes, ni les sessions, ni le calendrier** (« Vous n'avez pas accès à cette page. »).
- Dans **« Mes modules »**, sous chaque module, **« Prochains horaires »** : ceux des **30 prochains jours**, avec la date, les heures et le libellé de la session, sans lien vers la fiche ; ou « Aucun horaire dans les 30 prochains jours ». Les sessions échouées n'y figurent pas.
  - La formation n'est pas répétée sur chaque ligne : chaque module est déjà rangé sous le titre de sa formation (écart avec la décision 6 de US-017, accepté le 2026-11-30).
- Ses horaires sont ceux des modules dont il est le formateur **actuel**.

## Historique

Chaque demande et chaque session a son historique, lisible par tous ceux qui voient la fiche. Le changement des dates s'inscrit dans l'historique de la session, pas dans celui de la demande. Exemples :
- « Demande enregistrée : Service de sûreté », « Demande ajustée : … » ; d'US-033 à US-039 : « Demande classée sans suite : … », « Classement sans suite levé (session planifiée) » ; la conversion d'US-033 : « Refus converti en classement sans suite : … », « Validation retirée : une demande reçue se planifie désormais directement » ; les entrées d'avant restent lisibles (« Demande validée », « Demande refusée (décision corrigée) : … ») ;
- « Session planifiée du 2 au 5 décembre 2026 » (à l'enregistrement de sa demande ; par « Conversion des données (US-039) » pour une demande d'avant), « Dates de la session changées : … », « Session échouée : Salle indisponible », « Session remise en « planifiée » (échec corrigé) » (une entrée d'avant US-038, `cancelled` et `cancel_reason`, se lit de même ; la conversion des sessions « annulées » en « échouées » est au journal, par « Conversion des données (US-038) ») ;
- les horaires s'inscrivent dans l'historique de leur session : « Horaire ajouté », « Horaire décalé au … » (et, depuis US-035, « Horaire modifié » quand on le déplace ou l’étire dans la grille), « Horaire retiré » ; les horaires recopiés de l'horaire type (US-036) y entrent comme « Horaire ajouté », sous l'auteur de la demande.
