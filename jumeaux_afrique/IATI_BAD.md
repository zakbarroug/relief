# La Banque africaine de développement dans l'IATI, comparée à MapAfrica

MapAfrica affiche une page de vérification contre les robots. On ne la contourne pas. On a donc pris la copie officielle : le [service de téléchargement en masse de l'IATI](https://bulk-data.iatistandard.org/), qui garde les fichiers XML publiés par la BAD. Lecture du 27 décembre 2026.

## Ce qu'on a

| | BAD dans l'IATI |
|---|---|
| Fichiers | 57 |
| Projets | 4 920, dans les 54 pays, de 1967 à 2026 |
| Lieux avec un point | 14 968 : 5 053 exacts, 9 915 approchés |
| Projets avec au moins un point | 3 741 (76 %) |
| Titre, dates, montant engagé | presque 100 % |
| Date de fin réelle | 75 % |
| Montant décaissé | 88 % |
| Liens vers des documents | 55 244, dont 37 970 différents |
| Projets sur le logement ou un quartier | 16 |
| Projets urbains | 118 |
| Eau, électricité, routes, transports | 1 626 |

La BAD finance donc peu de logement en direct. Elle sert surtout à dater les routes, l'eau et l'électricité arrivées autour d'un quartier.

## Ce qui manque

| Trou | Détail |
|---|---|
| Lieux avant 2000 | Dans les années 1980 et 1990, un projet sur trois a un point. Depuis 2000, presque tous en ont un |
| Libye | Un seul projet |
| Projets sur plusieurs pays | 840 projets sans pays précis |
| Position | Deux points sur trois sont approchés : centre d'une ville ou d'une région, pas le chantier |

## Écart avec MapAfrica

La BAD écrit elle-même que [les deux bases ne sont pas strictement identiques](https://mapafrica.afdb.org/en/docs). On ne peut pas les comparer projet par projet sans l'export de MapAfrica. Seule comparaison possible, sur les totaux publiés :

| | Projets | Lieux |
|---|---|---|
| Chiffres donnés par l'IATI en octobre 2024, [étude de cas sur la BAD](https://iatistandard.org/en/about/case-studies/measuring-sustainable-development-across-africa/) | plus de 5 500 | 17 000 |
| Notre lecture, décembre 2026 | 4 920 | 14 968 |
| Écart | environ 600 en moins | environ 2 000 en moins |

Ces chiffres d'octobre 2024 ont été lus dans un résultat de recherche, pas sur la page elle-même. L'écart peut venir de projets retirés, de fichiers vides comme celui de la Libye, ou d'une autre façon de compter. On ne sait pas laquelle de ces raisons compte le plus.

**Pour trancher :** une personne ouvre MapAfrica, télécharge l'export CSV, et `briques/b8_iati.py` donne la liste à comparer, avec le même numéro de projet.

## Les autres bailleurs

Tout l'IATI a été lu, pas seulement la BAD : 13 831 fichiers, 325 211 projets en Afrique, 1 398 organismes. 24 958 parlent de ville, de logement ou de réseaux. Une fois retirés les projets déjà connus par la Banque mondiale ou AidData (736), les doublons probables (2 370), les morceaux d'un même projet (6 430) et l'aide d'urgence, il reste **15 431 projets nouveaux**. Avec les bases d'AidData, cela fait 62 741 lieux.

Trois précautions :
- un pays vide sur la carte peut être un pays dont les bailleurs publient peu ;
- un point « région » ne décrit pas un quartier : il est gardé, jamais présenté comme un quartier ;
- un montant engagé n'est pas un montant dépensé : les deux sont dans des colonnes séparées.
