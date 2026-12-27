# Plan de recherche des sources

But : savoir ce qu'on a, ce qu'il manque, et quand on peut dire « on a fait le tour ». Chiffres du 27 décembre 2026.

## Où on en est

- **Quartiers documentés : environ 44 %.** Deux recherches séparées (travaux universitaires et Banque mondiale) ont trouvé 3 058 quartiers, dont 350 en commun. Ce recoupement donne un total probable d'environ 7 000 quartiers décrits quelque part. C'est un ordre de grandeur, sans doute trop bas : les deux sources regardent surtout les grandes villes.
- **Pays : 29 sur 54 passent le minimum** fixé plus bas. Cinq pays (Afrique du Sud, Nigeria, Kenya, Ghana, Tanzanie) font 48 % des quartiers documentés.
- **ONU-Habitat : à peine commencé.** Pris : leurs tableaux de chiffres et 35 rapports nationaux Habitat III. Pas lu : 463 publications sur l'Afrique.

## Quand dire « c'est fini » pour une source

1. Le catalogue entier de l'éditeur est listé, pas seulement ce qu'une recherche a fait remonter.
2. Chaque document a un état : lu, hors sujet, fermé, introuvable.
3. Les 50 derniers documents lus apportent moins de 5 % de quartiers nouveaux.

Pour toute la base : 80 % des quartiers estimés, et dans chaque pays au moins 10 quartiers documentés, 5 programmes placés sur la carte et 5 constats sur l'après. Un pays peut rester dessous si toutes ses sources ont été vues : on l'écrit.

## Les sources, par ordre de travail

| Ordre | Source | Déjà pris | Reste | Ce que ça apporte |
|---|---|---|---|---|
| 1 | **ONU-Habitat** | Tableaux de chiffres (46 pays), 35 rapports Habitat III | 463 publications : 93 profils de villes et de pays, 12 profils du logement, 73 titres sur le logement, le terrain ou les quartiers, puis le reste | Quartiers décrits ville par ville, surtout avant travaux |
| 2 | **Études universitaires ouvertes, en texte entier** | 67 692 repérées, résumés lus | 4 406 en accès libre parlent d'un programme de logement et de sa suite | Les trajectoires après construction : le cœur du projet |
| 3 | **Listes de chantiers des opérateurs nationaux** | 78 opérations algériennes, 11 679 projets sud-africains | Algérie (AADL), Égypte (SHMFF), Éthiopie, Maroc, Kenya, Tanzanie, Botswana, Maurice, puis les autres | Place sur la carte une partie des 540 programmes sans lieu |
| 4 | **Bilans des bailleurs** | Banque mondiale : 4 303 documents sur 4 343, 65 programmes lus à fond | Banque africaine de développement, AFD, BOAD, BEI, KfW, JICA, Shelter Afrique, Cities Alliance ; projets chinois localisés (AidData) | Avant et après, écrits par le financeur |
| 5 | **Statistiques par quartier** | Enquêtes DHS (44 pays), pas encore reliées aux quartiers ; recensements partiels (34 pays) | Relier DHS ; tableaux par quartier des instituts nationaux ; IPUMS ; enquêtes LSMS et MICS | Conditions de vie, à deux dates si possible |
| 6 | **Images annuelles du bâti** | Bâti 1985-2015, habitants 2000-2020 | Google Open Buildings 2,5D, 2016-2023 | Voir chaque quartier changer après la livraison |
| 7 | **Habitants des quartiers précaires (SDI)** | 1 277 lignes, 13 pays | Vérifier si leur base a été mise à jour | Quartiers décrits par leurs habitants |
| 8 | **Journaux officiels et tribunaux** | Algérie : 2 489 numéros | Les autres pays, en français, anglais, portugais et arabe | Dates, surfaces, terrains |
| 9 | **Presse locale et sites des promoteurs** | Rien de systématique | Seulement pour compléter un programme déjà connu | Date de livraison, prix |

Les lignes 1 et 6, la Banque mondiale et AidData ont été vérifiées. Pour les autres, le nombre de documents n'est pas encore connu : lister leur catalogue est la première tâche.

## Les pays à traiter en premier

25 pays sont sous le minimum : Algérie, Bénin, Botswana, Burundi, Cap-Vert, Centrafrique, Comores, Djibouti, Érythrée, Eswatini, Guinée, Guinée-Bissau, Guinée équatoriale, Libye, Mali, Mauritanie, Niger, São Tomé-et-Príncipe, Seychelles, Somalie, Soudan, Soudan du Sud, Tchad, Togo, Tunisie.

Le détail est dans `couverture_par_pays.csv`. Dans le catalogue d'ONU-Habitat, aucun titre ne porte sur 11 pays : Algérie, Centrafrique, Comores, Djibouti, Eswatini, Gabon, Guinée équatoriale, Mauritanie, Seychelles, Sierra Leone et Togo. Il existe des fiches pays à part, au moins pour la Centrafrique et les Comores. Pour le reste, il faudra passer par les bailleurs et les instituts nationaux.

## Ce qui est fermé

Le site de CAHF, openAFRICA et une partie d'energydata.info bloquent les robots. On ne contourne pas : on demande l'accord, ou une personne télécharge à la main. IPUMS et les microdonnées de la Banque mondiale demandent un compte personnel gratuit, et IPUMS interdit de redonner ses fichiers à d'autres.

## Refaire le compte

`briques/b7_onu_habitat_liste.py` lit le plan du site d'ONU-Habitat et classe les publications par pays d'après leur titre. Une publication sans nom de pays, de ville ou d'Afrique dans son titre n'est donc pas comptée. `briques/b7_couverture.py` refait le tableau par pays.
