# R&D : la base des quartiers africains, brique par brique

**Idée.** Plus on a de données, plus on trouve de jumeaux. On récolte d'abord tout ce qui existe sur les quartiers et leurs habitants, à l'échelle de l'Afrique. La carte vient ensuite. Le MCP, qui est l'offre commerciale, vient **à la toute fin** : on n'y touche pas pendant la R&D.

On ne fait plus de pilote sur quelques villes. Une donnée imparfaite entre dans la base si son défaut est écrit à côté.

| Brique | Contenu | État au 27 décembre 2026 |
|---|---|---|
| 0. Récolte et inventaire | Tout télécharger depuis les sources, garder l'origine, la date, la licence et l'empreinte de chaque fichier ; compter par secteur et par pays | **En place** : environ 10 500 fichiers, 32 millions de lignes utiles, 54 pays |
| 1. Socle | Une ligne par carré d'environ 1 km : bâti 1985-2015, habitants 2000-2020, richesse Meta, taille de la ville, noms des quartiers | **Faite** : 1 292 852 carrés dont 135 371 urbains ; 45 188 quartiers nommés ; richesse connue pour 96,4 % des carrés urbains |
| 1 bis. Infrastructures | Eau, électricité, routes, télécoms par pays, capitale et niveau de richesse (Banque mondiale, AICD) | **Faite** : 45 532 valeurs, 832 indicateurs, 53 pays, 1990-2008 |
| 2. Les gens | Enquêtes ménages DHS, tous les thèmes, et pauvreté multidimensionnelle | **Récoltée** : 1 850 565 valeurs DHS dont 1 672 457 par région, 44 pays, 236 enquêtes, 1986-2025 ; pauvreté MPI, 47 pays. Pas encore reliées aux carrés |
| 3. Informalité | Accès à la rue îlot par îlot (Million Neighborhoods Africa) ; quartiers décrits par leurs habitants (SDI) | **Îlots faits** : 5 613 645 îlots, dont 83 % rattachés à 525 595 carrés. SDI : 1 277 quartiers lus ; 179 pages n’ont pas pu être récupérées |
| 4. Logements | Programmes : quoi, où, quand, combien ; prix du logement | **Encore le point faible, mais couvert dans 54 pays.** 11 679 lignes localisées en Afrique du Sud ; 310 opérations étudiées ; 65 programmes de la Banque mondiale lus dans leurs bilans ; **1 128 programmes et 1 960 faits** tirés de l'annuaire CAHF, de 13 sources qu'il cite et de 35 rapports nationaux Habitat III (51 autres lignes sont des doublons probables, gardées et signalées) ; avec les 65 de la Banque mondiale, 575 programmes placés sur la carte : 214 dans leur quartier, 361 au centre de leur ville ; 2 624 chiffres CAHF vraiment nouveaux (prix, loyers, ciment, crédits) |
| 5. Textes | Décrets, journaux officiels, rapports, recherches des universités | **Bien avancée** : 67 692 travaux de recherche réunis en 14 langues et 4 096 rapports de la Banque mondiale ; 32 428 portent sur l'habitat ou un quartier africain ; **11 700 nomment un quartier précis ou un programme de logement**. Journal officiel algérien : 2 489 numéros, 78 opérations extraites. Neuf bibliothèques universitaires lues en entier ; celle de Maseno (Kenya) en partie, car des pages de son serveur ne répondent pas |
| 6. Trajectoires | Ce qui a changé après les logements | **Commencée** : 1 962 constats dans 51 pays, dont 1 007 avec un chiffre ou une enquête ; chacun garde sa phrase source. 371 constats sont placés sur la carte |
| 8 bis. Recensements par lieu | Population par village et quartier, instituts nationaux | **Commencée** : 15 pays, environ 133 000 lignes. Maroc 2014 : 21 203 douars avec logement, eau, école, emploi. Ouganda 2024 : 10 548 paroisses. Maroc par commune : 2004, 2014, 2024 |
| 8 ter. Projets d'aide | IATI (BAD et 1 400 organismes) et AidData : quoi, où, quand, combien | **Faite** : 62 741 lieux sans doublons ; 15 431 projets nouveaux sur la ville, le logement et les réseaux. Voir `IATI_BAD.md` |
| 8 quater. Villes et transports | Africapolis, Atlas of Urban Expansion, lignes de bus | **Faite** : 12 904 villes suivies de 1950 à 2020, 26 villes en détail, 37 126 arrêts dans 23 pays |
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

- **Constats sur l'après.** On compte ce que disent les textes, pas des réussites ou des échecs. Les études cherchent souvent un problème : le « moins bien » est surreprésenté. « Après » ne veut pas dire « à cause de ». Pour les recherches, seul le résumé a été lu, parfois coupé.
- **Travaux utiles.** Repérés par le titre et le résumé. Sur 100 citations tirées au hasard : 86 justes, 10 petites villes ou districts pris pour un quartier, 4 au mauvais endroit (cas corrigés ensuite). Le Kenya et l'Afrique du Sud dominent parce qu'on y publie beaucoup, souvent sur la santé.
- **Annuaire CAHF.** Chiffres nationaux : ils ne décrivent aucun quartier. Les prix en dollars suivent le taux de change noté par CAHF le 11 mars 2026 : prudence là où la monnaie est instable (Soudan, Soudan du Sud). CAHF prévient que ses éditions se comparent mal d'une année à l'autre. Les programmes peuvent se recouper : ne pas additionner les logements. Un même programme peut avoir deux chiffres selon la page (Kenya : 8 000 clés remises ou 10 107 logements livrés).
- **Sources citées par CAHF.** L'annuaire cite 2 848 adresses, rangées par pays dans `cahf_sources_citees`. Celles qui sont ouvertes et parlent de logement ont été lues : profils du logement (Mozambique, Cameroun, Gabon, Tchad, Niger, Érythrée), sites officiels (Maurice, Gambie, Eswatini, Cameroun), et la série des rapports nationaux Habitat III, dont CAHF cite trois exemplaires. Pour Habitat III, seules les pages qui parlent de logement avec des chiffres ont été lues ; ces rapports datent de 2014-2016 et sont écrits par les gouvernements. Le rapport du Niger est une image : lu par reconnaissance de caractères, quelques mots peuvent être abîmés.
- **Programmes sans point sur la carte (618 sur 1 193).** 540 n'ont aucun lieu dans les textes : 344 opérations décrites pour tout le pays ou par leur promoteur, 153 prêts et garanties, 43 lois, fonds ou plans. 45 ont un lieu vague (« petites villes ») ou absent de la carte des noms (Saglemi, Lac Rose, Bambilor). 33 ne sont connus que par leur région : `niveau` = région, position du centre ou de la capitale, jamais celle du chantier. Les lieux lus à la main sont dans `b6_lieux_a_la_main.csv`, avec une note.
- **Contrôle des nombres.** Sur 1 316 nombres relevés dans ces sources, 1 261 sont écrits dans la phrase-preuve, 21 dans la même page, et 34 sont à relire (`controle_nombres.csv`) : nombres écrits en lettres, sommes faites par nous, tableaux ou chiffres mal extraits du PDF. Pour la Libye, le texte arabe extrait ajoute un « 6 » dans les nombres ; la page 55 a été regardée à l'œil et confirme les valeurs.
- **Erreur corrigée le 27 décembre 2026.** Des cases vides de l'annuaire étaient lues comme le mot « nan ». 365 programmes et 205 constats sans ville comptaient donc à tort comme situés dans un lieu. Le total ne change pas, seul l'échelon était faux.
- **N'Djamena.** Les prix de terrain par quartier (2017) sont des tarifs de cession fixés par l'État, pas des prix de marché.
- **Chiffres du pays sur un quartier.** Dans `quartiers_enrichis`, les colonnes `pays_…` et `region_…` sont héritées : tous les quartiers d'un même pays y ont la même valeur. Elles servent à comparer des contextes, pas à départager deux quartiers de la même ville.
- **Évolution entre deux éditions CAHF.** 97 comparaisons sur 140 sont utilisables avec prudence ; 26 ne comparent pas la même maison, 17 sont à vérifier.
- **Quartiers placés sur la carte.** Un quartier cité n'est placé que si le nom et la ville concordent. Beaucoup de cités récentes manquent dans les répertoires (Vision City à Kigali, Phumlani au Cap) : dans les constats, plusieurs centaines de citations restent sans position pour cette raison, à placer une par une. Un sous-quartier absent (« Farcha Résidentiel ») prend la position de son quartier parent, et c'est écrit dans la colonne `statut`.
- **Prévu n'est pas livré.** Les deux nombres restent dans deux colonnes.

## Licences à surveiller

| Source | Condition |
|---|---|
| Million Neighborhoods Africa | ODbL : une base dérivée publiée doit rester sous la même licence |
| Cartes IDEAMAPS (Nairobi, Lagos, Kano, Accra…) | CC BY-NC : à retirer ou à négocier avant de vendre |
| SDI, Know Your City | Tous droits réservés : usage interne, accord à demander |
| Programmes sud-africains (HSDG) | Aucune licence indiquée : ne pas republier |
| Richesse Meta | À vérifier avant tout usage commercial |
| Annuaires CAHF 2024 et 2025-2026 | Tous droits réservés : usage interne, citer CAHF, accord à demander avant de diffuser ou de vendre |
| Rapports nationaux Habitat III, ONU-Habitat, sites des ministères | Documents publics : citer la source, vérifier avant de republier des extraits |
| IATI | Licence choisie par chaque organisme : regarder la colonne de l'éditeur avant de republier |
| AidData | Usage libre avec citation ; les bases d'un pays ont leurs propres conditions |
| Maroc par commune (machinemirror/morocco-census) | CC BY 4.0 : citer le HCP et le projet |
| Douars du Maroc, paroisses d'Ouganda, répertoires des instituts nationaux | Conditions à vérifier institut par institut (voir `registre_sources.csv`) |
| Africapolis | Citer OCDE/CSAO, Africapolis ; usage commercial à vérifier |
| Lignes de transport (Mobility Database) | Licence de chaque réseau, dans la colonne « licence » |
| Résumés de recherches et de mémoires | Droits des auteurs et des éditeurs : garder le lien et la référence, ne pas republier les résumés |

## Sites qui bloquent encore (testés le 27 décembre 2026)

La liste complète, avec les liens, est dans `registre_acces_restreints.csv`. Rien n'est contourné : ni robots interdits, ni certificat invalide, ni compte. `briques/b9_sites_fermes.py` met la liste à jour et en fait un tableau.

## Sources repérées pour la suite

Le plan complet, avec l'ordre de travail et la règle d'arrêt, est dans `PLAN_SOURCES.md`.

| Source | Apport | Accès |
|---|---|---|
| Bibliothèques universitaires fermées ou en panne | Mémoires locaux, surtout au Ghana, au Kenya, en Éthiopie et au Burkina Faso | Accord à demander, ou nouvel essai plus tard |
| Banque mondiale, microdonnées | Enquêtes de ville : Dar es Salaam, Durban, Antananarivo, villes du Kenya | Compte gratuit à créer par une personne |
| IPUMS | Échantillons de recensements dans une trentaine de pays, depuis les années 1970 | Compte à créer par une personne |
| Sites juridiques africains (AfricanLII et sites nationaux) | Journaux officiels | Consultation libre, usage non commercial : accord à demander avant de vendre |

## Brique 9 : les liens directs (27 décembre 2026)

Quinze liens testés un par un, règles écrites de chaque site lues avant tout téléchargement.

- **Six sites marchent** : INSEED Togo, GSS Ghana, CETUD (Dakar), pS-Eau, université d'Addis-Abeba, bibliothèque virtuelle de Côte d'Ivoire.
- **Sept restent fermés** et un fichier est en panne (São Tomé, bloqué au premier essai, s'est ouvert au second) : voir `registre_acces_restreints.csv`. Certains répondent techniquement, mais leurs règles écrites nous refusent : on ne les prend pas.

Ce qui entre dans la base :

- **Togo, recensement 2022** : 222 quartiers du Grand Lomé et 376 cantons. Somme lue : 8 095 498 habitants, exactement le chiffre officiel. Âges pour les 117 communes, 38 villes, types de logement par région. Le titre du tableau 100 dit « Binah 2 » pour Binah 1 : le nom est pris dans l'intertitre.
- **Ghana, recensement 2021** : 261 districts (eau, toilettes, enfants pauvres), 16 régions (logement, occupation, chantiers inachevés). Chaque ligne redonne son total.
- **Dakar** : mêmes questions en 2015 (EMTASUD) et 2019 (ESRBRT), donc un avant et un après sur 4 départements ; chiffres 2015 cités pour des zones proches des communes. Attention : la base de sondage change entre les deux enquêtes, un petit écart n'est pas une évolution.
- **Antananarivo** : 20 fokontany (population et densité 2017, projections), 6 arrondissements (2005, 2011, 2015). Le rapport juge lui-même ces registres peu fiables : le statut le dit.
- **Sénégal, ANSD** : collecte finie (1988, 2002, 2013, 2023), voir la brique 11.

Écarté : une base du CETUD qui contient les noms de personnes touchées par les travaux. Fichier supprimé, rien n'en est gardé.

## Brique 10 : Égypte, l'échelle du quartier sans payer (27 décembre 2026)

La version payante (East View) n'est pas contournée. Deux fichiers ouverts, CC BY 4.0, la remplacent en partie :

- **1996** ([CEDEJ et Géographie-cités](https://zenodo.org/records/13789329)) : 5 380 lieux avec contours, dont 713 quartiers de villes (294 au Caire). Population, instruction. Le fichier a trois colonnes de population : seule la dernière redonne le total officiel. Vingt-sept doublons et deux totaux de district retirés.
- **2017** ([université du Caire](https://zenodo.org/records/23269874)) : 4 962 villages, 54,6 millions d'habitants. Eau, égouts, gaz, pièces, salle de bain, école, établissements.
- **Trajectoire 1996-2017** : 3 678 villages reliés par leur nom, unique dans le gouvernorat. Croissance médiane : 58 %, contre 60 % pour le pays. Les liens où la population est divisée par plus de 2 ou multipliée par plus de 4 sont écartés.
- **Districts 2017** du Caire (46), d'Alexandrie (19) et de Gizeh (23) : noms, types et effectifs de l'échantillon viennent du catalogue du CAPMAS, et les sommes tombent juste à la personne près. La population par district est **estimée**, à environ 10 % près, et n'est pas comptée dans le total des données. Un district du Caire a 142 000 habitants (médiane), un quartier de 1996 en avait 9 400 : le district sert de contexte, pas de quartier jumeau.
- **Ce qui manque** : les quartiers des villes en 2017. Le nouveau site du CAPMAS liste ces fichiers, mais ils n'ont plus de lien.

## Brique 11 : la récolte de fin 2026, quartier par quartier
On ouvre une à une les sources repérées et jamais ouvertes. Chaque tableau est contrôlé par ses propres totaux ; une ligne qui ne tombe pas juste est gardée mais pas comptée.

| Pays | Ce qui est lu | Contrôle |
|---|---|---|
| Éthiopie 2007 | 15 340 kebeles (habitants, ménages, logements) ; environ 877 villes et leurs weredas : murs, toit, sol, eau, toilettes, éclairage, cuisine, loyer | tous les totaux de région tombent juste ; **Tigré absent** (fichier vide chez la Banque mondiale) |
| Zimbabwe 2022 | 1 962 wards, habitants et ménages | 15 178 979, total officiel exact |
| Guinée 2014 | 3 372 quartiers et districts | 344 totaux justes, 1 faux (20 lignes non comptées) |
| São Tomé 2012 | 465 localités, 15 tableaux | tous les totaux justes |
| Botswana 2011 | 343 villages : éclairage, cuisine, eau, emploi, lecture ; population 2001 de 122 villages | contrôle ligne par ligne ; toilettes gardées mais pas comptées (pas de total utilisable) |
| Côte d'Ivoire 2021 | 519 sous-préfectures et communes, habitants et ménages | 29 389 156 pour 29 389 150 (arrondis) |
| Niger | 35 966 villages, hameaux, campements et quartiers placés | position seulement, pas de population ; licence ODbL (à citer, partage à l'identique) |
| Rwanda | 14 823 villages avec contour et surface (limites, édition 2006) | codes tous uniques |
| Rwanda, secteurs | 416 secteurs en 2012, 404 en 2022, 305 en 2007-2008 : logement, eau, toilettes, éclairage, école, équipement | 2012 : 10 515 973 habitants et 2 424 898 ménages, exacts ; **Nyabihu 2022 absent du site** |
| Sénégal | 67 634 lignes de quartiers et villages (1988, 2013, 2023) : habitants, ménages, concessions ; communes en 2002 | 2013 : 13 508 715, exact ; 2023 : 18 125 122 pour 18 126 390 ; 1988 : 94 % lu |
| Études de ville | Kinshasa, Antananarivo, Bujumbura, Alger, Nouakchott, Lagos : tableaux par quartier ou commune | totaux refaits quand le tableau en donne un |
| Toute l'Afrique | 399 284 lieux nommés et 2 084 198 zones d'habitation (OpenStreetMap) ; 73 845 limites administratives | surfaces recalculées |

Partis pris : les tableaux éthiopiens de logement viennent du questionnaire long (un ménage sur cinq environ), ce sont donc des estimations du recensement. Les tableaux de religion, de nationalité et de langue ne sont pas pris : ils ne servent pas à comparer des quartiers.

### Les trajectoires
- **Sénégal** (`senegal_trajectoires.parquet`) : 16 743 quartiers et villages suivis de 2013 à 2023 (74 % des habitants de 2023), 6 099 depuis 1988. Un lieu n'est relié que si son nom est seul de son espèce ; chaque lien porte « sûr » ou « probable ». 851 autres sont marqués « à vérifier » (`a_verifier`) : le saut est trop grand, donc le découpage a changé, ou deux lieux portent le même nom (Médina de Cambérène et la Médina de Dakar). **Des liens faux restent possibles** : au plus 7 à 10 % entre 2013 et 2023, au plus 16 à 18 % entre 1988 et 2013, estimés en comparant avec des couples tirés au hasard. Pour un quartier choisi, vérifier le lien à la main.
- **Rwanda** (`rwanda_trajectoires.parquet`) : 293 secteurs avec trois dates. En 2007-2008, les habitants sont comptés, mais le logement vient d'un sondage. Les lignes recopiées d'un rapport à l'autre ne sont pas comptées (l'eau de Nyanza est celle de Muhanga).

### Placer les localités sur la carte
`b11_placer.py` ne devine pas. Il cherche d'abord le contour officiel, puis le lieu nommé dans la bonne commune, puis prend le centre de la commune. Chaque position dit sa précision (contour, lieu, commune, arrondissement) et sa sûreté. Contrôle au Maroc : 1 381 douars placés avec la vraie commune, 32 avec des communes mélangées. Quand le nom seul se trompe trop souvent (moins de 85 % de bonnes régions), il n'est pas utilisé.

### Les ensembles de logements
`ensembles_logement.parquet` : 5 546 cités, résidences et estates nommés, avec contour, dans 50 pays. 381 ont leur nombre de logements dans le nom. Le satellite ne donne la période de construction que pour 514 d'entre eux, ceux qui remplissent au moins un quart de leur carré de 1 km. Pour les autres, la période est celle du voisinage. OpenStreetMap est inégal : l'Égypte, l'Algérie et l'Afrique du Sud sont bien dessinées, d'autres pays très peu.

## Brique 12 : les fichiers ouverts de HDX jamais ouverts (28 décembre 2026)

La base passe de 34,0 à 35,4 millions de lignes. 52 sources de plus au registre (757 en tout).

**Recensements et enquêtes à l'échelle du quartier ou du village**
- **Burkina Faso 2006** : 8 679 villages et secteurs, avec ménages et trois groupes d'âge. Total lu 14 017 878, total officiel 14 017 262. **7 077 villages suivis de 2006 à 2019** (66 % de la population de 2006), liés par commune et nom. Au plus 9 % de liens faux, d'après une comparaison avec des liens tirés au hasard. Les secteurs des villes ont été redécoupés : ils restent « à vérifier ».
- **Libye 2006** : 667 quartiers (mahallas), type de logement, eau, égouts, cuisine, éclairage, âges. Totaux exacts.
- **Hargeisa 2015** (Somaliland) : 13 quartiers, dont 5 sites de relogement (Ayaha I à IV, Digale). Seulement des parts par quartier. Aucune fiche individuelle n'est gardée dans la base, et rien n'est donné quand moins de 20 ménages ont répondu. Les sites de relogement ne se ressemblent pas : la part de maisons en brique va de 10 à 77 %. Un seul passage d'enquête, donc un état, pas une trajectoire.
- **Beira** : 26 bairros (maisons, familles, densité). L'année 1997 est déduite des totaux, le fichier ne la dit pas.
- **Kenya 1999** : pauvreté (estimée) et logement précaire pour 2 432 locations.
- **Érythrée 2002** : 2 433 lieux habités avec une population. C'est un inventaire, pas un recensement.
- Plus large que le quartier, compté « région » : Nigeria 2006 (775 districts), Centrafrique 2003 (177 communes), RD Congo 2012 (148 territoires, sondage), Éthiopie 2007 (emploi et handicap ; logement du Tigré, dont le fichier officiel est abîmé), Soudan et Soudan du Sud 2008.

**Lieux vus du ciel et nommés**
- Contours bâtis de GRID3 dans 49 pays : 676 231 villes, bourgs et villages comptés, avec leur nombre de bâtiments et leur surface. 8,7 millions de hameaux gardés, pas comptés. Pas d'équivalent pour l'Algérie, l'Égypte, la Libye, le Maroc et la Tunisie.
- RD Congo : 311 096 îlots bâtis de villes, avec densité, taille des maisons, hauteur et verdure. Gardés, pas comptés : la base avait déjà des îlots pour ce pays.
- RD Congo : 9 720 aires de santé. Nigeria : 9 335 wards. Avec contours, écoles et centres de santé rattachés. Au Nigeria, le nombre de bâtiments par ward reste inconnu : une grande ville y est un seul contour.
- 230 990 noms de villages et quartiers absents de la base, dont 110 630 en RD Congo. Conditions de réutilisation à vérifier pour les répertoires OCHA (HDX écrit « autre »).
- Écoles et centres de santé : 97 432 centres et 115 013 écoles au Nigeria et en RD Congo. On ne compte que le surplus par rapport à la base.

**Partis pris** : le fichier des écoles du Nigeria a la moitié de ses lignes en double, retirées ; 11 706 centres de santé du Nigeria sans position, non repris ; El Fasher 2018 non repris (fiches individuelles sans quartier) ; le fichier des quartiers de Libye qui contient des noms et téléphones d'agents n'est pas utilisé.

## Brique 13 : le dossier unique (28 décembre 2026)

Tout ce qui est compté tient maintenant dans un seul dossier, prêt pour un dépôt privé : 521 tables, 1,2 Go, une table par source, rangées par secteur, avec un index Excel.

- **Relu en entier.** 1 603 fichiers d'origine relus. 2 lignes d'écart avec le compte, sur 16,4 millions (limites du Congo et de Madagascar, une ligne vide chacune).
- **Compte corrigé : 35 346 899 données, contre 35 398 487.** 51 588 lignes sorties : sept enquêtes ménage par ménage (camps de Somalie, déplacés de Sierra Leone, du Soudan et du Nigeria, énergie au Malawi, entretiens dans un quartier précaire d'Afrique du Sud, un jeu Zenodo d'entretiens), et des fichiers que la brique 12 avait déjà transformés en tables.
- **Aucune fiche individuelle, aucun contact.** Colonnes de téléphone, courriel, nom de président ou de directeur retirées ; courriels et numéros effacés dans les noms, adresses et textes.
- **Îlots en détail.** 4,66 millions d'îlots, un par ligne, et plus seulement le résumé par carré de 1 km.
- **Commerces et services** : le nom et la position de chaque lieu sont remis.
- **Limites.** Contours simplifiés à environ 10 m. Notes des bâtiments du Kenya arrondies à 3 décimales. Les tableaux Excel à plusieurs lignes de titre gardent des noms de colonnes imparfaits.

## Briques 14 et 15 : les données rares, lues document par document (28 décembre 2026)

Neuf rôles d'agents ont lu des rapports, des thèses, des recensements et des journaux officiels : anciens programmes, bilans urbains, thèses locales, emploi et trajets, prix et loyers, équipements datés, géolocalisation, vérification, sources à venir.

- **Règle d'entrée** (`b14_controle.py`) : une ligne n'entre que si sa citation se retrouve mot pour mot dans le texte lu, et si ses chiffres se lisent dans la citation.
- **Vérification** : deux relectures indépendantes, à la source. Chaque fois, 13 % des lignes tirées au hasard avaient une erreur, presque toujours l'année, le lieu ou la nature du chiffre, rarement le chiffre lui-même. Toutes les erreurs trouvées sont corrigées, et les mêmes fautes ont été cherchées dans toutes les lignes. Il en reste sûrement.
- **Doublons** : les paires de programmes qui se ressemblent sont relues une par une (« même », « un site dans l'autre », « différent »). Un site relié à son programme garde sa ligne et n'est jamais additionné.
- **Position** : un programme n'est « au quartier » que si le lieu est nommé par une source, ou si le nom est unique près de la ville.
- **Années** : une date d'accord de prêt n'est pas une date de chantier. Quand le texte ne donne pas l'année, la case reste vide.
- **Non retenu** : bâtiments un par un, prévisions, religion, nationalité, langue, fiches sur des personnes.

Ordre : `b14_consolider.py` → `b14_placer.py` → `b15_relations.py` → `b15_fusion.py` → `b15_comptes.py` → `b0_schema.py` → `b15_depot.py` (met à jour le dépôt privé). `b15_paires.py` et `b15_restes.py` listent les paires encore à relire. Consignes données aux lecteurs : `b14_consigne_agents.md`, `b14_lecture_*.md`, `b14_geolocalisation.md`, `b14_verification.md`.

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
python briques/b5_recherche.py openalex rech/brut        # puis hal, puis openaire
python briques/b5_universites.py rech/univ hote chemin_oai ISO3 pause_en_secondes
python briques/b5_lieux.py . rech/repertoire.parquet
python briques/b5_documents.py rech/brut rech/documents.parquet
python briques/b5_croiser.py . recherche rech/croise_recherche.parquet
python briques/b5_croiser.py . banque rech/croise_banque.parquet
python briques/b6_cahf_chiffres.py annuaire.pdf pages.json chiffres_2026.csv
python briques/b6_sites.py .              # sites officiels : Maurice, Gambie, Eswatini, Cameroun
python briques/b6_manifeste.py .          # liste des sources lues
python briques/b6_cahf_base.py .          # chiffres, programmes, faits, trajectoires
python briques/b6_rattacher.py .          # quartiers cités, placés sur la carte
python briques/b6_cahf_lieux.py .         # programmes placés : quartier, ville ou pays
python briques/b6_cahf_pays.py .          # prix en dollars, évolution entre éditions, contexte par pays
python briques/b6_cahf_sources.py .       # adresses citées par CAHF
python briques/b6_regions.py .            # logement par région (Maroc, recensement 2024)
python briques/b8_iati.py iati-data.zip out    # tout l'IATI, projets africains
python briques/b8_iati_tri.py out projets_bm.parquet projects.csv
python briques/b8_lieux_aide.py .         # IATI + AidData, sans doublons
python briques/b8_annuaires.py .          # population par village et quartier, 16 pays
python briques/b8_ouganda_2024.py .       # paroisses, 40 mesures
python briques/b8_maroc.py . morocco-census   # douars 2014, communes 2004-2024
python briques/b8_villes_transport.py .   # Africapolis, Atlas, arrêts de transport
python briques/b9_direct.py .            # Togo, Ghana, Dakar, Antananarivo : tableaux officiels
python briques/b10_egypte_districts.py . districts.xlsx   # après b10_egypte.py
python briques/b10_egypte.py .           # Égypte : villages 2017, quartiers et villages 1996
python -I briques/b11_recolte.py .       # Éthiopie, Zimbabwe, Guinée, São Tomé, Botswana, Côte d'Ivoire, Niger, Rwanda
python briques/b11_rwanda.py .            # secteurs du Rwanda 2007-2008, 2012, 2022 (lit aussi b11_rwanda08.py)
python -I briques/b11_villes.py .         # études de ville
python -I briques/b11_limites.py .        # limites administratives, 55 territoires
python -I briques/b11_placer.py .         # localités placées, lieux et zones d'OpenStreetMap
python -I briques/b11_senegal.py .        # Sénégal 1988-2023
python -I briques/b11_ensembles.py .      # cités et estates, programmes placés (après b6_cahf_lieux.py)
python briques/b12_uscb.py .              # tableaux du US Census Bureau ; b12_* : PYTHONPATH avec pyogrio, shapely, xlrd
python briques/b12_lieux_batis.py . 0/1   # contours bâtis, 48 pays (long : couper en 3 avec 0/3, 1/3, 2/3)
python briques/b12_grid3.py .             # RD Congo et Nigeria
python briques/b12_lieux_batis.py . fin   # réunit les pays
python briques/b12_hdx.py .               # Burkina 2006, Érythrée, Kenya 1999, Beira, Hargeisa, noms de lieux
python briques/b13_dossier.py . relief-afrique lire 0/3      # puis 1/3 et 2/3 ; après b0_comptes.py ; PYTHONPATH avec pyogrio, shapely, pyproj
python briques/b13_dossier.py . relief-afrique ilots       # un îlot par ligne
python briques/b13_dossier.py . relief-afrique ranger 0/2   # puis 1/2, puis tables, puis controle
python briques/b13_index.py . relief-afrique               # index.xlsx et LISEZ-MOI.md
python briques/b9_addis_abeba.py rech/univ   # notices de l'université d'Addis-Abeba
python briques/b8_registres.py . jumeaux_afrique   # registre des sources et des accès à demander
python briques/b6_quartiers_enrichis.py . # une ligne par quartier, avec tout ce qu'on en sait
python -I briques/b6_controle_nombres.py .
python briques/b5_synthese.py . rech/synth
```
Les données ne sont pas dans ce dépôt public : leurs licences diffèrent, et celle de Meta est à vérifier avant tout usage commercial.
