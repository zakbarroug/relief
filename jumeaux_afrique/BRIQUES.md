# R&D : la base des quartiers africains, brique par brique

**Idée.** Plus on a de données, plus on trouve de jumeaux. On récolte d'abord tout ce qui existe sur les quartiers et leurs habitants, à l'échelle de l'Afrique. La carte vient ensuite. Le MCP, qui est l'offre commerciale, vient **à la toute fin** : on n'y touche pas pendant la R&D.

On ne fait plus de pilote sur quelques villes. Une donnée imparfaite entre dans la base si son défaut est écrit à côté.

| Brique | Contenu | État au 27 décembre 2026 |
|---|---|---|
| 1. Socle | Une ligne par carré d'environ 1 km : bâti 1985-2015, habitants 2000-2020, richesse Meta, taille de la ville, noms des quartiers | **Faite** : 1 292 852 carrés dont 135 371 urbains ; 45 188 quartiers nommés |
| 2. Les gens | Enquêtes ménages : eau, électricité, école, natalité, pauvreté | **En partie** : 245 552 valeurs DHS, 43 pays, 1986-2025 ; pauvreté MPI, 47 pays. Par région, pas encore reliées aux carrés |
| 3. Informalité | Accès à la rue îlot par îlot (Million Neighborhoods Africa), profils de quartiers précaires (SDI) | À télécharger |
| 4. Logements | Programmes : quoi, où, quand, combien | Afrique du Sud : 11 679 lignes localisées ; 310 opérations étudiées ; rapports Banque mondiale |
| 5. Textes | Décrets, journaux officiels, expropriations, lotissements, en français, anglais, arabe, portugais | Sources repérées |
| 6. Trajectoires | Ce qui a changé après les logements | Études repérées, dont Michaels et al. 2021 (Tanzanie) |
| 7. Jumeaux | Rapprocher les quartiers | Après les briques 2 à 6 |
| 8. Carte, puis MCP | Le produit | À la fin |

## Ce qu'il faut savoir sur les données

- **Richesse Meta.** Estimée par satellite et réseaux mobiles, pas mesurée. Relative à chaque pays : on utilise un rang national. Absente pour l'Égypte, le Maroc, le Soudan, le Soudan du Sud et l'essentiel de la Somalie. Un essai précédent d'un autre modèle satellite voyait mal les écarts entre quartiers d'une même ville : à recouper avec les enquêtes.
- **Habitants WorldPop.** Estimation qui répartit les habitants d'une commune sur la carte. Dans un quartier neuf, le chiffre peut être très en retard sur la réalité.
- **Bâti DLR.** S'arrête en 2015. Les dates anciennes sont moins sûres. Cas à vérifier : Kilamba, bâti trop tôt.
- **Noms Overture.** Très inégaux : 6 503 quartiers urbains en Égypte, 8 au Malawi.
- **Enquêtes DHS et MPI.** Chiffres régionaux. Les afficher pour un quartier sans le dire serait faux : statut « hérité ». Aucune donnée individuelle.

## Sources repérées pour la suite

| Source | Apport | Accès |
|---|---|---|
| Million Neighborhoods Africa (université de Chicago) | 5,4 millions d'îlots, Afrique subsaharienne | Libre, licence ODbL, fichier d'environ 8 Go |
| Know Your City (SDI) | Profils de quartiers précaires faits par les habitants | Site à consulter, licence à vérifier |
| Banque mondiale, microdonnées | Enquêtes de ville : Dar es Salaam, Durban, Antananarivo, villes du Kenya ; évaluation des quartiers informels sud-africains | Compte gratuit à créer par une personne |
| IPUMS | Échantillons de recensements dans une trentaine de pays, depuis les années 1970 | Compte à créer par une personne |
| GRID3 | Contours des zones habitées, écoles, santé, quartiers du Nigeria | Libre, CC BY ou CC BY-SA |
| Sites juridiques africains (AfricanLII et sites nationaux) | Journaux officiels | Consultation libre, usage non commercial : accord à demander avant de vendre |
| Journaux officiels nationaux | Décrets en français et en arabe | Pays par pays |

## Refaire les briques

```bash
python briques/b1_noms.py sources/divisions.parquet
python briques/b1_socle.py sources cellules_baties.parquet base
python briques/b1_carte.py base carte.png
python briques/b2_menages.py gens base
```
Les données ne sont pas dans ce dépôt public : leurs licences diffèrent, et celle de Meta est à vérifier avant tout usage commercial.
