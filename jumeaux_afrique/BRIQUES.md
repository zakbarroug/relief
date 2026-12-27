# R&D : la base des quartiers africains, brique par brique

**Idée.** Plus on a de données, plus on trouve de jumeaux. On récolte d'abord tout ce qui existe sur les quartiers et leurs habitants, à l'échelle de l'Afrique. La carte vient ensuite. Le MCP, qui est l'offre commerciale, vient **à la toute fin** : on n'y touche pas pendant la R&D.

On ne fait plus de pilote sur quelques villes. Une donnée imparfaite entre dans la base si son défaut est écrit à côté.

| Brique | Contenu | État au 27 décembre 2026 |
|---|---|---|
| 0. Récolte et inventaire | Tout télécharger depuis les sources, garder l'origine, la date, la licence et l'empreinte de chaque fichier ; compter par secteur et par pays | **En place** : environ 10 500 fichiers, 29 millions de lignes utiles, 54 pays |
| 1. Socle | Une ligne par carré d'environ 1 km : bâti 1985-2015, habitants 2000-2020, richesse Meta, taille de la ville, noms des quartiers | **Faite** : 1 292 852 carrés dont 135 371 urbains ; 45 188 quartiers nommés ; richesse connue pour 96,4 % des carrés urbains |
| 1 bis. Infrastructures | Eau, électricité, routes, télécoms par pays, capitale et niveau de richesse (Banque mondiale, AICD) | **Faite** : 45 532 valeurs, 832 indicateurs, 53 pays, 1990-2008 |
| 2. Les gens | Enquêtes ménages DHS, tous les thèmes, et pauvreté multidimensionnelle | **Récoltée** : 1 850 565 valeurs DHS dont 1 672 457 par région, 44 pays, 236 enquêtes, 1986-2025 ; pauvreté MPI, 47 pays. Pas encore reliées aux carrés |
| 3. Informalité | Accès à la rue îlot par îlot (Million Neighborhoods Africa) ; quartiers décrits par leurs habitants (SDI) | **Îlots faits** : 5 613 645 îlots, dont 83 % rattachés à 525 595 carrés. SDI : 1 448 quartiers repérés, lecture en cours |
| 4. Logements | Programmes : quoi, où, quand, combien | **Point faible.** 11 679 lignes localisées en Afrique du Sud ; 310 opérations étudiées ; 3 307 projets et 4 096 rapports Banque mondiale à exploiter |
| 5. Textes | Décrets, journaux officiels, expropriations, lotissements | **Commencée** : 2 489 numéros du Journal officiel algérien, 1997-2026 ; 78 opérations de logement extraites |
| 6. Trajectoires | Ce qui a changé après les logements | Études repérées ; à tirer des rapports de fin de projet |
| 7. Jumeaux | Rapprocher les quartiers | Après les briques 2 à 6 |
| 8. Carte, puis MCP | Le produit | À la fin |

## Ce qu'il faut savoir sur les données

- **Compter n'est pas couvrir.** 73 % des lignes sont à l'échelle d'un lieu, mais elles sont très inégales d'un pays à l'autre. Une ligne = un chiffre, un lieu ou un résultat d'enquête à une date.
- **Richesse Meta.** Estimée par satellite et réseaux mobiles, pas mesurée, et relative à chaque pays. Bonne entre villes et régions, **trompeuse à l'intérieur d'une ville** : Makoko, Delft South, Cambérène et Sidi Moumen sortent parmi les plus riches. Ne jamais l'utiliser seule pour comparer deux quartiers. Absente pour le Soudan, le Soudan du Sud et l'essentiel de la Somalie. Le Maroc et l'Égypte viennent de fichiers séparés.
- **Part des habitants loin d'une rue.** Repère bien Kibera (0,94), Makoko (0,80) et Mathare (0,87). Deux pièges : Karen, quartier riche de Nairobi, sort à 1,00 car ses rues privées ne sont pas cartographiées ; Khayelitsha sort bas car ses rues sont tracées. À croiser avec la taille des bâtiments et la densité.
- **Habitants WorldPop.** Estimation qui répartit les habitants d'une commune sur la carte. Dans un quartier neuf, le chiffre peut être très en retard sur la réalité.
- **Bâti DLR.** S'arrête en 2015. Les dates anciennes sont moins sûres. Cas à vérifier : Kilamba, bâti trop tôt.
- **Noms Overture.** Très inégaux : 6 503 quartiers urbains en Égypte, 8 au Malawi.
- **Enquêtes DHS et MPI.** Chiffres régionaux. Les afficher pour un quartier sans le dire serait faux : statut « hérité ». Aucune donnée individuelle.
- **Journal officiel algérien.** Les numéros de 1997 à 2001 sont des images sans texte : à lire par reconnaissance de caractères.

## Licences à surveiller

| Source | Condition |
|---|---|
| Million Neighborhoods Africa | ODbL : une base dérivée publiée doit rester sous la même licence |
| Cartes IDEAMAPS (Nairobi, Lagos, Kano, Accra…) | CC BY-NC : à retirer ou à négocier avant de vendre |
| SDI, Know Your City | Tous droits réservés : usage interne, accord à demander |
| Programmes sud-africains (HSDG) | Aucune licence indiquée : ne pas republier |
| Richesse Meta | À vérifier avant tout usage commercial |

## Sources fermées aux robots, non contournées

CAHF (housingfinanceafrica.org), openAFRICA et une partie d'energydata.info affichent une page de vérification. citypopulation.de refuse les robots. Ces fichiers se prennent à la main ou avec l'accord de l'éditeur.

## Sources repérées pour la suite

| Source | Apport | Accès |
|---|---|---|
| CAHF, annuaire du financement du logement | Prix du logement le moins cher, loyers, crédits, par pays | À télécharger à la main |
| Banque mondiale, microdonnées | Enquêtes de ville : Dar es Salaam, Durban, Antananarivo, villes du Kenya | Compte gratuit à créer par une personne |
| IPUMS | Échantillons de recensements dans une trentaine de pays, depuis les années 1970 | Compte à créer par une personne |
| Sites juridiques africains (AfricanLII et sites nationaux) | Journaux officiels | Consultation libre, usage non commercial : accord à demander avant de vendre |

## Refaire les briques

```bash
python briques/recolte.py liste.jsonl dossier_recolte 4
python briques/b0_inventaire.py dossier_recolte/journal.jsonl dossier_recolte fichiers.jsonl
python briques/b0_comptes.py dossier_travail
python briques/b0_schema.py dossier_travail schema.html
python briques/b1_noms.py sources/divisions.parquet
python briques/b1_socle.py sources cellules_baties.parquet base
python briques/b1_carte.py base carte.png
python briques/b2_menages.py gens base
python briques/b2_menages_dhs.py dossier_recolte/menages menages_dhs_complet.parquet
python briques/b3_ilots.py dossier_mna base
```
Les données ne sont pas dans ce dépôt public : leurs licences diffèrent, et celle de Meta est à vérifier avant tout usage commercial.
