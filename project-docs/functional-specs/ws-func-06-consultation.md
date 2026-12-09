---
created: 2026-12-03T00:00:00Z
updated: 2026-12-09T16:35:14Z
---

# WS-06 — Consultation : comportement

**Répond à :** que montre la vue d'ensemble de l'unité, comment se comptent ses chiffres, et qui la voit ? Comment retrouver des sessions par formation et par période ? Que contient un export Excel ou PDF, et qui peut le faire ? Que montre la page d'accueil, à qui, et qui écrit son message ?

> **Où commence cette spécification.** **La vue d'ensemble** (US-027), **la recherche des sessions** (US-028), **les exports de listes** (US-029) et **le bilan de la vue d'ensemble** (US-030) ont été construits par l'Epic 6. **Le message d'accueil** (US-031) et **le tableau de bord de l'accueil** (US-032) viennent de l'Epic 8.

**Implémentation :** `technical-specs/ws-tech-06-consultation.md`.

## La vue d'ensemble de l'unité (US-027)

**Qui la voit :** le coordonnateur, le chef de service du CUFDC, l'administrateur informatique et la direction du CUFDC (menu « Vue d'ensemble », `/vue-ensemble`). La secrétaire et le formateur ne l'ont pas dans leur menu, et le serveur leur refuse les chiffres.

### La période

- **Le mois en cours par défaut**, dans le calendrier de l'AAN.
- **« Mois », « Trimestre », « Année »** : des périodes calendaires (un trimestre commence en janvier, avril, juillet ou octobre), avec « ‹ précédent » et « suivant › ».
- **« Du … au … »** : une période libre, bornes comprises. Un début après la fin est refusé : « Le début de la période doit précéder sa fin. »
- **La période est dans l'adresse** (`/vue-ensemble?du=AAAA-MM-JJ&au=AAAA-MM-JJ`) : un lien se partage, et un rechargement garde la période. Le mois en cours n'écrit rien dans l'adresse ; une date illisible ramène au mois en cours.

### Les chiffres de la période

| Chiffre | Définition |
|---|---|
| **Sessions tenues** | Les sessions **planifiées** (non annulées), **terminées** (date de fin avant aujourd'hui), dont la **date de fin** tombe dans la période. Une session sans inscrit compte |
| **Personnes formées** | Les **personnes distinctes** inscrites (non retirées) à ces sessions : une personne qui a suivi deux sessions compte une fois. Réparties en **internes** et **externes**, d'après le participant |
| **Inscriptions** | Les inscriptions non retirées à ces sessions |
| **Demandes reçues** | Les demandes de formation dont la **date de réception** tombe dans la période, quel que soit leur état. Réparties en internes et externes, d'après la demande |
| **Demandes à planifier** | Les demandes **reçues** (ni planifiées ni classées sans suite, US-033) **aujourd'hui**, quelle que soit la période |

- **Une session en cours ne compte pas encore** : elle comptera dans la période de sa date de fin, une fois finie.
- **Par domaine :** sessions tenues, personnes formées et inscriptions, le domaine d'une session étant celui de sa formation. **Une personne formée dans deux domaines compte dans chacun** ; le total des personnes formées, en haut, la compte une seule fois. L'écran le dit sous le tableau.
- **Les fiches supprimées ne comptent pas** : une formation, une demande, une session ou un participant supprimés (`ws-func-05-traceability.md`) disparaissent de tous les chiffres et des listes ; une session d'une formation supprimée aussi.

### Les deux listes

- **Demandes à planifier**, les plus anciennes d'abord : formation, service demandeur (interne ou externe), date de réception, nombre de participants prévus ; chaque ligne mène à la demande.
- **Sessions en cours et à venir** : les sessions planifiées **en cours aujourd'hui** ou qui **commencent dans les 30 jours**, quelle que soit la période ; dates, domaine, nombre d'inscrits (non retirés) ; chaque ligne mène à la session.
- **Un lien mène au calendrier des sessions** (US-017) : la vue d'ensemble n'en refait pas un second.

### Ce qui n'est pas journalisé

Consulter la vue d'ensemble est une lecture : rien n'est écrit au journal (ADR 6).

## Rechercher des sessions (US-028)

**Où :** « Sessions et calendrier », vue « Liste », à côté du calendrier. **Qui :** les rôles qui voient le calendrier, tous sauf le formateur.

- **Filtres :** formation (par ordre alphabétique), « du … au … », domaine, statut.
  - **La période vide montre toutes les dates.** Une seule borne laisse l'autre côté ouvert : « du 01/07/2026 » seul donne tout ce qui se tient depuis.
  - Une session apparaît si elle **touche** la période, même à cheval, comme au calendrier.
  - Le statut vaut par défaut « Planifiées et terminées » : les annulées sont masquées, comme au calendrier.
  - Un début après la fin est refusé à l'écran, sans interroger le serveur : « Le début de la période doit précéder sa fin. »
- **Chaque ligne** donne la formation, le libellé, les dates, le statut et le **nombre d'inscrits** (non retirés, participant non supprimé), et mène à la session. Le nombre de sessions trouvées s'affiche au-dessus.
- **L'ordre** des listes de sessions : à venir d'abord, les plus proches en tête, puis les passées, les plus récentes en tête.
- **La vue et les filtres sont dans l'adresse** (`/sessions?vue=liste&formation=…&du=…&au=…&domaine=…&statut=…`) : un lien se partage, un rechargement les garde, et le lien « Sessions » de la fiche d'une session ouverte depuis la liste y ramène, filtres compris. « Effacer les filtres » revient à la liste complète.
- **Sur téléphone**, des cartes remplacent le tableau.
- Les sessions supprimées n'y figurent pas.

## Exporter une liste en Excel ou en PDF (US-029)

**Où :** deux boutons « Excel » et « PDF », précédés de « Exporter : », au-dessus de trois listes. **Qui :** tout rôle qui voit la liste, donc tous sauf le formateur ; le serveur refuse le formateur (403).

| Liste | Où | Colonnes | En tête | Page PDF |
|---|---|---|---|---|
| **La liste des sessions** | vue « Liste » de « Sessions et calendrier » | Formation, Libellé, Domaine, Début, Fin, Statut, Inscrits | les filtres appliqués (formation, période, domaine, statut) et le nombre de sessions | A4 paysage |
| **Les participants d'une session** | section « Participants » de la session | Nom, Prénom, Interne / Externe, Organisation, Fonction, puis **NIF, CIN, Téléphone pour le coordonnateur et l'administrateur** | la formation, le libellé, les dates, le statut, le nombre d'inscrits | A4 paysage |
| **L'historique de formation d'un participant** | section « Sessions » de sa fiche | Formation, Libellé, Début, Fin, Statut | son nom, interne / externe, organisation, fonction (et ses numéros pour le coordonnateur et l'administrateur), le nombre de sessions | A4 portrait |

- **Un export montre ce que l'écran montre au rôle**, ni plus ni moins : la secrétaire n'a aucun NIF, CIN ni téléphone dans ses fichiers.
- **Les mêmes lignes qu'à l'écran :** la liste des sessions suit les filtres affichés ; les participants d'une session sont les inscrits actifs (un retiré n'y est pas) ; l'historique reprend toutes les sessions où la personne est inscrite, **annulées comprises**. Les fiches supprimées sont écartées.
- **Une fiche supprimée ne s'exporte pas**, administrateur compris : les boutons ne s'affichent pas sur une session ou un participant supprimés, et le serveur répond « Une fiche supprimée ne s'exporte pas. »
- **Le PDF :** « AAN — CUFDC » en haut de chaque page, le titre, l'en-tête ci-dessus, le tableau dont les titres de colonnes se répètent sur chaque page ; en pied de page, « Édité le JJ/MM/AAAA à HH:MM par Prénom Nom (badge) » (heure de l'AAN) et « Page N / M ». Pas de logo tant que le fichier n'est pas fourni.
- **L'Excel :** une feuille ; le titre, l'en-tête et la ligne « Édité le … » au-dessus ; une ligne de titres en gras, avec un filtre automatique et figée au défilement ; les dates sont de vraies dates (`JJ/MM/AAAA`), le nombre d'inscrits un nombre.
- **Les noms de fichiers**, sans accents ni espaces : `sessions-AAAA-MM-JJ` (date du jour), `participants-<formation>-<début de la session>`, `historique-<nom>-<prénom>`, en `.xlsx` ou `.pdf`.
- **Un export n'écrit rien au journal**, comme toute lecture.

## Exporter le bilan de la vue d'ensemble (US-030)

**Où :** deux boutons « Excel » et « PDF », précédés de « Exporter : », au-dessus des chiffres de la vue d'ensemble. Ils donnent le bilan de la **période affichée**. **Qui :** les rôles qui voient la vue d'ensemble (coordonnateur, chef de service, administrateur, direction) ; le serveur refuse la secrétaire et le formateur.

- **Le bilan reprend tout l'écran, dans son ordre et avec les mêmes chiffres :**
  1. « Chiffres de la période » : Indicateur, Total, Internes, Externes. Les lignes : sessions tenues, personnes formées, inscriptions, demandes reçues, demandes à planifier. Puis la note de définition.
  2. « Par domaine » : Domaine, Sessions tenues, Personnes formées, Inscriptions, avec sa note.
  3. « Demandes à planifier au JJ/MM/AAAA ».
  4. « Sessions en cours et à venir au JJ/MM/AAAA (30 jours) ».
- **Les deux dernières sections sont celles du jour de l'édition**, quelle que soit la période, comme à l'écran. **Leur titre porte cette date**, pour qu'on ne les prenne pas pour celles de la période dans le bilan d'un trimestre passé.
- La période est rappelée en tête : « Période : du JJ/MM/AAAA au JJ/MM/AAAA ». Un début après la fin est refusé ; les boutons ne s'affichent pas tant que la période est en erreur.
- **Le PDF :** A4 **portrait**, avec l'en-tête « AAN — CUFDC », « Édité le … par … » et « Page N / M » des listes (US-029). Chaque section a son titre ; sans graphique ni logo.
- **L'Excel :** **une feuille**, les sections à la suite. Chacune a son titre, sa ligne de titres en gras et sa note. Pas de filtre automatique : une feuille n'en a qu'un.
- **Le nom du fichier :** `bilan-AAAA-MM-JJ-au-AAAA-MM-JJ.xlsx` ou `.pdf`, d'après les dates de la période.
- Rien n'est écrit au journal.

## Le message d'accueil (US-031)

**Où :** un encadré en haut de la page d'accueil, sous le nom et les rôles de la personne connectée.

- **Un seul message**, écrit, remplacé ou vidé par le **coordonnateur seul**. L'administrateur informatique ne l'écrit pas ; le serveur refuse tout autre rôle.
- **Tous les rôles le lisent.** Le texte garde ses retours à la ligne ; il est affiché tel quel, jamais interprété comme du HTML. Dessous : « Mis à jour le 9 décembre 2026 par Rose Pierre ».
- **Message vide ou jamais écrit :** rien ne s'affiche pour les autres rôles. Le coordonnateur voit « Aucun message d'accueil n'est affiché » et le bouton « Écrire un message d'accueil ».
- **Écrire :** « Écrire un message d'accueil » ou « Modifier le message » ouvre le champ « Texte du message », avec le compte de caractères (**1 000 au plus**). Les espaces en tête et en fin sont retirés ; un texte vide vide le message.
- **L'historique :** « Historique du message », dépliable sous l'encadré, pour le **coordonnateur et l'administrateur informatique** seulement : « Message d'accueil écrit », « modifié » ou « vidé », avec l'avant et l'après.
- **Hors de la règle de modification de `PRD.md` §2 :** le message n'est pas une information enregistrée sur les formations. Il reste journalisé.

## Le tableau de bord de l'accueil (US-032)

**Où :** sur la page d'accueil, sous le bandeau de bienvenue (date du jour, « Bonjour, » suivi du nom, badge et rôles en étiquettes) et le message d'accueil ; deux colonnes sur ordinateur, une sur téléphone. Chaque bloc a son icône et sa couleur ; les nombres sont de **grandes tuiles** (le chiffre en gros, le libellé dessous), et chaque session porte un **badge de date** (jour et mois) et, si elle a commencé, l'étiquette « en cours ». **« Accès rapide » a disparu** (le menu suffit) ; **« État de l'application »** n'est plus qu'une ligne en bas, pour l'administrateur informatique seul.

**Chaque rôle ne voit que les blocs qu'il voit déjà ailleurs.** Le serveur n'envoie pas les autres.

| Bloc | Secrétaire | Coordonnateur | Chef de service | Formateur | Administrateur | Direction |
|---|---|---|---|---|---|---|
| Sessions à venir | toutes | toutes | toutes | les siennes | toutes | toutes |
| Activité récente | ✓ | ✓ | ✓ | — | ✓ | ✓ |
| Ce qui m'attend | mes corrections | demandes à planifier, mes corrections | mes corrections | mes corrections | corrections en attente, demandes à planifier | — |
| Chiffres du mois | — | ✓ | ✓ | — | ✓ | ✓ |

Une personne à plusieurs rôles reçoit l'union de ce que ses rôles permettent.

- **Sessions à venir :** les sessions **en cours aujourd'hui** et celles qui **commencent d'ici 7 jours**, les plus proches d'abord, **5 au plus** (« et N autres » s'il y en a davantage), puis « Voir le calendrier ». Annulées et supprimées exclues ; « aujourd'hui » est celui de l'AAN. Le formateur ne voit que celles où il a un horaire ; chaque session et le lien du bas mènent à « Mes sessions ».
- **Activité récente (7 derniers jours) :** les demandes de formation reçues, les sessions planifiées et les participants inscrits, **comptés par date d'enregistrement** dans l'application (et non par date de réception de la demande). Chaque nombre mène à sa liste, non filtrée : « Demandes de formation », la liste des sessions, « Participants ». Les fiches supprimées et les inscriptions retirées ne comptent pas ; une session annulée depuis compte, puisqu'elle a été planifiée.
- **Ce qui m'attend :** les demandes de formation **à planifier** (reçues, US-033 ; vers « Demandes de formation ») ; les demandes de correction **en attente** de l'administrateur (vers « Demandes de correction » ; c'est l'ancien compteur de l'accueil, qui n'apparaît plus qu'ici) ; **mes demandes de correction** en attente, et celles **répondues** (corrigées ou refusées) depuis 7 jours (vers « Mes demandes de correction »). Un nombre à zéro s'affiche quand même.
- **Chiffres du mois :** sessions tenues, personnes formées, demandes reçues du mois en cours, **calculés par la vue d'ensemble** et donc identiques à elle ; lien « Voir la vue d'ensemble ».
- **Rien de personnel :** le tableau de bord ne montre ni NIF, ni CIN, ni téléphone. Il n'est pas journalisé : il ne fait que lire.
