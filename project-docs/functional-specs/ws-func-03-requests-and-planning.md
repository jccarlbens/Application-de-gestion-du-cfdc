---
created: 2026-11-30T00:00:00Z
updated: 2026-12-09T16:35:14Z
---

# WS-03 — Demandes et planification : comportement

**Répond à :** comment une demande de formation devient-elle une session datée, avec ses horaires, et que voit chacun au calendrier ?
**Construit par :** Epic 3 (US-014 à US-017).
**Implémentation :** `technical-specs/ws-tech-03-requests-and-planning.md`. **Journal :** `ws-func-05-traceability.md`.

## Qui fait quoi

| Action | Secrétaire | Coordonnateur | Chef de service | Formateur | Admin informatique | Direction |
|---|---|---|---|---|---|---|
| Voir les demandes, les sessions, leurs horaires, le calendrier et leurs historiques | ✅ | ✅ | ✅ | — | ✅ | ✅ |
| Enregistrer une demande de formation | ✅ | ✅ | ✅ | — | ✅ | — |
| Ajuster une demande (sa formation, seulement tant qu'aucune session vivante n'y répond) | ✅ | ✅ | — | — | ✅ | — |
| Classer une demande sans suite, avec un motif | — | ✅ | — | — | ✅ | — |
| Planifier une session, la reporter, l'annuler | — | ✅ | — | — | ✅ | — |
| Reporter une session terminée, remettre une session annulée en « planifiée » | — | — | — | — | ✅ | — |
| Ajouter des créneaux à une session | — | ✅ | ✅ | — | ✅ | — |
| Modifier ou retirer un créneau | — | — | — | — | ✅ | — |
| Voir ses prochains créneaux dans « Mes modules » | — | — | — | ✅ | — | — |

**Rien ne se supprime**, sauf un créneau retiré par l'administrateur, dont l'historique de la session garde le contenu. **Deux exceptions voulues** à la règle « seul l'administrateur modifie ce qui est enregistré » (`PRD.md` §2) : **ajuster une demande**, et **reporter ou annuler une session**. Chaque changement est journalisé.

## Demandes de formation

Attention à l'homonyme : une **demande de formation** n'est pas une demande de correction (`ws-func-05-traceability.md`).

- **Elle s'enregistre dès sa réception**, « Reçue ». Champs :
  - **service demandeur**, en texte libre (150 caractères), avec une case **interne à l'AAN / entreprise externe** : la liste des services n'a pas encore été fournie ;
  - **date de réception** : aujourd'hui par défaut, jamais dans le futur ;
  - **formation demandée**, prise dans le catalogue. Si elle n'y est pas, on la crée d'abord : le formulaire propose un lien « Nouvelle formation » ;
  - **nombre de participants prévu**, de 1 à 500 ;
  - **période souhaitée** (facultative, 100 caractères) et **commentaire** (facultatif, 2 000).
- **Il n'y a ni validation ni refus** (US-033, 2026-12-09) : une demande reçue se planifie directement ; une formation est ensuite faite, ou elle échoue avant son début.
- **Son état se calcule**, il ne se saisit pas :
  - **Reçue** : aucune session vivante, et pas classée sans suite ;
  - **Planifiée** : au moins une session planifiée ou terminée ;
  - **Sans suite** : classée sans suite, ou toutes ses sessions ont échoué (jusqu'à US-038 : ont été annulées).
- **Classer sans suite** : le coordonnateur ou l'administrateur, pour une demande qui ne sera pas planifiée, avec un **motif obligatoire**. La fiche montre « Classée sans suite : nom — motif ». Refusé pour une demande planifiée (« Cette demande a des sessions planifiées : elle ne se classe pas sans suite. »), déjà classée, ou supprimée. **Planifier ensuite une session lève le classement**, au journal.
- **Ajuster** reste possible dans tous les états, sauf **la formation**, qui ne change plus dès qu'une session vivante répond à la demande : « Cette demande a des sessions : sa formation ne change plus. »
- **Écran « Demandes de formation »** : de la plus récente à la plus ancienne, filtrées par état (« Reçue » par défaut ; Planifiée, Sans suite, Toutes), avec la date, le service, la formation, le nombre de participants et l'état. Sur téléphone, des cartes.
- **La fiche d'une demande** montre ses sessions et, pour le coordonnateur et l'administrateur, le bouton « Planifier une session » sur toute demande non supprimée.
- **Les anciennes décisions** (avant US-033) ont été converties : une demande refusée est devenue « Sans suite », avec son motif, son auteur et sa date ; une demande en attente ou validée n'a plus rien d'enregistré, son état se calcule.

## Sessions

Attention à l'homonyme : une **session de formation** n'est pas une session de connexion.

- **Planifier** : une formation, une date de début, une date de fin, un **libellé** facultatif (« Groupe A »), une demande d'origine facultative.
  - **Durée indéterminée** : un jour ou trois mois ; seule la fin ne peut pas précéder le début.
  - **Dates passées permises**, pour enregistrer une formation déjà donnée.
  - **Depuis une demande** : toute demande non supprimée, reçue ou classée sans suite (qu'elle rouvre) ; la session prend **sa formation**, sans pouvoir la changer. Une demande peut donner plusieurs sessions (par exemple 40 personnes en deux groupes) ; une session répond à une demande au plus.
  - On planifie depuis la fiche d'une demande, depuis la fiche d'une formation, ou depuis le calendrier.
- **Statut affiché :** « Planifiée », « Terminée » ou « Annulée ».
  - **« Terminée » se déduit** : la date de fin est passée, dans le calendrier de l'AAN. Une session qui finit aujourd'hui est encore « Planifiée ».
- **Reporter** une session planifiée non terminée : de nouvelles dates. Ses créneaux **se décalent** du même nombre de jours que le début. Si l'un d'eux tomberait après la nouvelle date de fin, le report est refusé : « Le créneau du 07/12/2026, décalé au 14/12/2026, tomberait après la nouvelle date de fin : raccourcissez moins la session, ou demandez à l'administrateur de retirer ce créneau. » Une session terminée ne se reporte plus, sauf par l'administrateur.
- **Annuler** avec un motif : la session reste visible, « Annulée ». Elle ne revient pas à « planifiée », sauf correction par l'administrateur (« annulation corrigée »).
- **La fiche d'une session** : formation, libellé, dates, statut, demande d'origine, horaires, historique. Les fiches d'une formation et d'une demande listent leurs sessions.

## Horaires : les créneaux

- **Un créneau** : une date dans les dates de la session, une heure de début et une heure de fin **au quart d'heure, entre 6 h et 22 h**, et un **module** facultatif de la formation de la session.
  - **Le formateur d'un créneau est celui, actuel, du module.** Si le formateur du module change, le créneau le suit. Un module « à désigner » donne un créneau sans formateur.
- **Ajouter** : le coordonnateur, le chef de service du CUFDC ou l'administrateur, à une session planifiée **ou terminée** (pour une formation déjà donnée), jamais à une session annulée.
  - **« Répéter chaque jour »** sur une plage de dates de la session, avec l'option **« jours ouvrables seulement »** (sans samedi ni dimanche).
- **Chevauchements :** un **avertissement**, jamais un refus, quand le formateur a déjà un autre créneau qui chevauche, dans n'importe quelle session non annulée, ou quand deux créneaux de la même session se chevauchent. L'avertissement nomme l'autre créneau : « Le même formateur est déjà pris : … (Groupe B) — mercredi 2 décembre 2026, 10 h 00 – 11 h 00 ». L'enregistrement reste fait. Les salles ne sont pas suivies (`PRD.md` §13).
- **Modifier ou retirer** un créneau : l'administrateur seul. Un créneau retiré disparaît de la fiche ; l'historique de la session garde son contenu et qui l'a retiré.
- **Sur la fiche**, les créneaux sont regroupés par jour (« Mercredi 9 décembre 2026 »), avec les heures, le module et le formateur actuel.

## Calendrier (« Sessions et calendrier »)

- **Une grille par mois**, du **lundi au dimanche**, complétée par les jours des mois voisins ; samedi et dimanche en grisé ; aujourd'hui mis en évidence.
- **Le mois affiché se garde dans l'adresse** (`/sessions?mois=2026-12`) ; le mois courant par défaut. Boutons « Mois précédent », « Mois suivant » et « Aujourd'hui ».
- **Une session paraît chaque jour où elle se tient**, avec son intitulé, son libellé et la couleur de son statut ; une session annulée est barrée. **Au plus 3 sessions par case**, puis « +N autres ».
- **Un clic sur un jour** liste toutes ses sessions sous la grille ; un clic sur une session ouvre sa fiche.
- **Filtres :** par **domaine**, et par **statut** : par défaut « Planifiées et terminées » (les annulées masquées) ; « Toutes », « Planifiées », « Terminées », « Annulées ».
- **Sur téléphone**, la liste des sessions du mois affiché remplace la grille, avec la même navigation et les mêmes filtres.
- Le coordonnateur et l'administrateur y trouvent le bouton « Planifier une session ».
- Le calendrier montre les sessions, pas les créneaux : les heures sont sur la fiche de chaque session.
- **Une vue « Liste »** (US-028), à côté du calendrier, cherche les sessions par formation et sur une période libre : `functional-specs/ws-func-06-consultation.md` § Rechercher des sessions.

## Le formateur

- Il **n'ouvre ni les demandes, ni les sessions, ni le calendrier** (« Vous n'avez pas accès à cette page. »).
- Dans **« Mes modules »**, sous chaque module, **« Prochains créneaux »** : ceux des **30 prochains jours**, avec la date, les heures et le libellé de la session, sans lien vers la fiche ; ou « Aucun créneau dans les 30 prochains jours ». Les sessions annulées n'y figurent pas.
  - La formation n'est pas répétée sur chaque ligne : chaque module est déjà rangé sous le titre de sa formation (écart avec la décision 6 de US-017, accepté le 2026-11-30).
- Ses créneaux sont ceux des modules dont il est le formateur **actuel**.

## Historique

Chaque demande et chaque session a son historique, lisible par tous ceux qui voient la fiche. Exemples :
- « Demande enregistrée : Service de sûreté », « Demande ajustée : … », « Demande classée sans suite : Le service a renoncé », « Classement sans suite levé (session planifiée) » ; la conversion d'US-033 : « Refus converti en classement sans suite : … », « Validation retirée : une demande reçue se planifie désormais directement » ; les entrées d'avant restent lisibles (« Demande validée », « Demande refusée (décision corrigée) : … ») ;
- « Session planifiée du 2 au 5 décembre 2026 », « Session reportée : … », « Session annulée : Salle indisponible », « Session remise en « planifiée » (annulation corrigée) » ;
- les créneaux s'inscrivent dans l'historique de leur session : « Créneau ajouté », « Créneau décalé au … », « Créneau retiré ».
