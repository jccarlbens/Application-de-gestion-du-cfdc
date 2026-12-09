---
created: 2026-11-30T00:00:00Z
updated: 2026-12-09T20:23:39Z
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
| Ajouter des créneaux à une session | — | ✅ | ✅ | — | ✅ | — |
| Modifier ou retirer un créneau | — | — | — | — | ✅ | — |
| Voir ses prochains créneaux dans « Mes modules » | — | — | — | ✅ | — | — |

**Rien ne s'efface** : supprimer masque une fiche (`ws-func-05-traceability.md`) ; un créneau retiré par l'administrateur disparaît de la fiche, et l'historique de la session garde son contenu. **Deux exceptions voulues** à la règle « seul l'administrateur modifie ce qui est enregistré » (`PRD.md` §2) : **ajuster une demande**, ses dates comprises, et **déclarer une session échouée**. Chaque changement est journalisé.

## Demandes de formation

Attention à l'homonyme : une **demande de formation** n'est pas une demande de correction (`ws-func-05-traceability.md`).

- **Elle s'enregistre dès sa réception, avec ses dates, et crée sa session** (US-039, 2026-12-09) : une demande, une session, enregistrées ensemble. Champs :
  - **service demandeur**, en texte libre (150 caractères), avec une case **interne à l'AAN / entreprise externe** : la liste des services n'a pas encore été fournie ;
  - **date de réception** : aujourd'hui par défaut, jamais dans le futur ;
  - **formation demandée**, prise dans le catalogue. Si elle n'y est pas, on la crée d'abord : le formulaire propose un lien « Nouvelle formation » ;
  - **nombre de participants prévu**, de 1 à 500 ;
  - **dates de début et de fin de la formation**, obligatoires : « Les dates de début et de fin de la formation sont obligatoires. », « La date de fin ne peut pas précéder la date de début. » ; elles remplacent la période souhaitée ;
  - **commentaire** (facultatif, 2 000).
- **Il n'y a ni validation ni refus** (US-033), **ni planification à part** (US-039) : la formation est ensuite faite, ou elle n'aura pas lieu, et la session est déclarée échouée (US-038).
- **Son état est celui de sa session**, calculé : **Planifiée**, **Terminée** (date de fin passée), **Échouée**. « Reçue », « Sans suite » et « Classer sans suite » n'existent plus.
- **Ajuster** reste possible dans tous les états, sauf **la formation**, qui ne change plus : « Cette demande a sa session : sa formation ne change plus. » **Changer ses dates déplace sa session**, aux limites d'un report :
  - une session échouée ne bouge plus : « Sa session est échouée : ses dates ne changent plus. » ;
  - une formation terminée : l'administrateur seul (« Cette formation est terminée : seul l'administrateur informatique peut changer ses dates. ») ;
  - ses créneaux **se décalent** du même nombre de jours que le début ; si l'un d'eux tomberait après la nouvelle date de fin, le changement est refusé : « Le créneau du 07/12/2026, décalé au 14/12/2026, tomberait après la nouvelle date de fin : raccourcissez moins la formation, ou demandez à l'administrateur de retirer ce créneau. » (sans « décalé au … » quand seule la fin change).
- **Supprimer une demande** (l'administrateur) emporte sa session, si personne n'y est inscrit (« sa session a des inscrits ») ; la restaurer ramène sa session et ses créneaux. Une session née d'une demande ne se supprime pas seule : « supprimez plutôt la demande ».
- **Écran « Demandes de formation »** : de la plus récente à la plus ancienne, filtrées par état (« Planifiée » par défaut ; Terminée, Échouée, Toutes), avec la date, le service, la formation, le nombre de participants et l'état. Sur téléphone, des cartes.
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

## Horaires : les créneaux

- **Un créneau** : une date dans les dates de la session, une heure de début et une heure de fin **au quart d'heure, entre 6 h et 22 h**, et un **module** facultatif de la formation de la session.
  - **Le formateur d'un créneau est celui, actuel, du module.** Si le formateur du module change, le créneau le suit. Un module « à désigner » donne un créneau sans formateur.
- **Ajouter** : le coordonnateur, le chef de service du CUFDC ou l'administrateur, à une session planifiée **ou terminée** (pour une formation déjà donnée), jamais à une session échouée.
  - **« Répéter chaque jour »** sur une plage de dates de la session, avec l'option **« jours ouvrables seulement »** (sans samedi ni dimanche).
- **Chevauchements :** un **avertissement**, jamais un refus, quand le formateur a déjà un autre créneau qui chevauche, dans n'importe quelle session non échouée, ou quand deux créneaux de la même session se chevauchent. L'avertissement nomme l'autre créneau : « Le même formateur est déjà pris : … (Groupe B) — mercredi 2 décembre 2026, 10 h 00 – 11 h 00 ». L'enregistrement reste fait. Les salles ne sont pas suivies (`PRD.md` §13).
- **Modifier ou retirer** un créneau : l'administrateur seul. Un créneau retiré disparaît de la fiche ; l'historique de la session garde son contenu et qui l'a retiré.
- **Sur la fiche**, les créneaux sont regroupés par jour (« Mercredi 9 décembre 2026 »), avec les heures, le module et le formateur actuel.

## Calendrier (« Sessions et calendrier »)

- **Une grille par mois**, du **lundi au dimanche**, complétée par les jours des mois voisins ; samedi et dimanche en grisé ; aujourd'hui mis en évidence.
- **Le mois affiché se garde dans l'adresse** (`/sessions?mois=2026-12`) ; le mois courant par défaut. Boutons « Mois précédent », « Mois suivant » et « Aujourd'hui ».
- **Une session paraît chaque jour où elle se tient**, avec son intitulé, son libellé et la couleur de son statut ; une session échouée est barrée. **Au plus 3 sessions par case**, puis « +N autres ».
- **Un clic sur un jour** liste toutes ses sessions sous la grille ; un clic sur une session ouvre sa fiche.
- **Filtres :** par **domaine**, et par **statut** : par défaut « Planifiées et terminées » (les échouées masquées) ; « Toutes », « Planifiées », « Terminées », « Échouées ».
- **Sur téléphone**, la liste des sessions du mois affiché remplace la grille, avec la même navigation et les mêmes filtres.
- Le calendrier montre les sessions, pas les créneaux : les heures sont sur la fiche de chaque session.
- **Une vue « Liste »** (US-028), à côté du calendrier, cherche les sessions par formation et sur une période libre : `functional-specs/ws-func-06-consultation.md` § Rechercher des sessions.

## Le formateur

- Il **n'ouvre ni les demandes, ni les sessions, ni le calendrier** (« Vous n'avez pas accès à cette page. »).
- Dans **« Mes modules »**, sous chaque module, **« Prochains créneaux »** : ceux des **30 prochains jours**, avec la date, les heures et le libellé de la session, sans lien vers la fiche ; ou « Aucun créneau dans les 30 prochains jours ». Les sessions échouées n'y figurent pas.
  - La formation n'est pas répétée sur chaque ligne : chaque module est déjà rangé sous le titre de sa formation (écart avec la décision 6 de US-017, accepté le 2026-11-30).
- Ses créneaux sont ceux des modules dont il est le formateur **actuel**.

## Historique

Chaque demande et chaque session a son historique, lisible par tous ceux qui voient la fiche. Le changement des dates s'inscrit dans l'historique de la session, pas dans celui de la demande. Exemples :
- « Demande enregistrée : Service de sûreté », « Demande ajustée : … » ; d'US-033 à US-039 : « Demande classée sans suite : … », « Classement sans suite levé (session planifiée) » ; la conversion d'US-033 : « Refus converti en classement sans suite : … », « Validation retirée : une demande reçue se planifie désormais directement » ; les entrées d'avant restent lisibles (« Demande validée », « Demande refusée (décision corrigée) : … ») ;
- « Session planifiée du 2 au 5 décembre 2026 » (à l'enregistrement de sa demande ; par « Conversion des données (US-039) » pour une demande d'avant), « Dates de la session changées : … », « Session échouée : Salle indisponible », « Session remise en « planifiée » (échec corrigé) » (une entrée d'avant US-038, `cancelled` et `cancel_reason`, se lit de même ; la conversion des sessions « annulées » en « échouées » est au journal, par « Conversion des données (US-038) ») ;
- les créneaux s'inscrivent dans l'historique de leur session : « Créneau ajouté », « Créneau décalé au … », « Créneau retiré ».
