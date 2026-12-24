# Relief — pays test France

On choisit un site et un programme de logement social ; l'outil scanne le voisinage, lève des alertes
chiffrées, et rapproche le projet d'opérations déjà livrées sur des lieux de même empreinte, avec ce
qu'elles sont devenues. État au 1er décembre 2026.

## Utiliser l'outil

Depuis ce dossier, dans PowerShell :

```powershell
python interface.py
```

puis ouvrir http://127.0.0.1:8765. Un clic sur la carte place le site ; « Dessiner le terrain » permet de
cliquer chaque angle. On décrit le programme en texte libre (« Lire la description ») ou avec les quatre
nombres de logements. Le serveur garde les données en mémoire (environ 1,7 Go) : un scan prend moins
d'une seconde, une lecture de description 5 à 20 secondes.

En ligne de commande :

```powershell
python scan_parcelle.py "Rue Paul Doumer, Les Mureaux" --plus 80 --plai 40 --accession 60
python comparer.py "Rue Paul Doumer, Les Mureaux" "Rue de la Paroisse, Versailles" --plus 80 --plai 40
```

Les fiches s'écrivent dans `fiches/`.

## Vérifier que tout marche

```powershell
python tests_rapides.py --lecture   # 67 vérifications avec résultat attendu, sans navigateur ; demande les données
python tests_serveur.py             # le serveur public et le compteur, sans données : tourne partout
python test_interface.py            # huit gestes dans un vrai navigateur ; l'interface doit tourner
```

## Les fichiers

| Fichier | Rôle |
|---|---|
| `atlas_fr.py` | Le moteur : chargement des données, scan, alertes, fiche, comparaison |
| `cartes.py` | Carte du voisinage sur fond OpenStreetMap (tuiles gardées dans `donnees/tuiles`) |
| `lecture_ia.py` | Lecture d'une description libre par Claude : API si le compte a du crédit, sinon Claude Code (abonnement) |
| `interface.py`, `scan_parcelle.py`, `comparer.py` | Les trois façons de lancer un scan |
| `fiche.css` | Mise en page des fiches |
| `.env` | Clé API (non partagée) |

## Les étapes de calcul, dans l'ordre

Elles ne sont à relancer que si les données changent. Chacune lit les sorties des précédentes dans `donnees/`.

| Étape | Ce qu'elle produit |
|---|---|
| `01_socle.py` | 2,47 millions d'îlots de 200 m, quatre dates (2015, 2017, 2019, 2021) |
| `02_segregation.py` | Secteurs de concentration et indices de ségrégation par agglomération |
| `03_operations.py` | 4 507 opérations de 20 logements sociaux neufs ou plus (2016-2019), profil avant et devenir, points témoins |
| `04_rapprochement_test.py` | Comparaison aux témoins et test de la méthode sur des agglomérations mises de côté |
| `17_test_classement.py` | Test du moteur réellement affiché (bande de poids + 18 indicateurs, jumeaux sous seuil) contre le poids seul, devenir masqué, agglomérations mises de côté → `donnees/test_classement.csv` |
| `05_predispositions.py` | Prédispositions du quartier d'accueil, vitalité |
| `06_controle_et_tissu.py` | Programme comparé à des quartiers du même type ; équipements gagnés par commune |
| `08_autour.py` | Opération seule ou accompagnée de logements privés |
| `09_recul_long.py` | Onze ans de recul avec les îlots de 2010 |
| `10_emploi_transport.py` | Emplois dans 10 km, arrêts de transport dans 500 m |
| `11_sensibilite.py` | Les conclusions quand on bouge les seuils |
| `12_prive_copro.py` | Logements privés neufs vendus sur plan (mi-2021 à mi-2026) et copropriétés du registre national |
| `13_copro_test.py` | Les voisinages dominés par de grandes copropriétés de 1949-1974 se paupérisent-ils plus ? |

Il n'y a pas d'étape 07 : le scan d'une parcelle, d'abord numéroté ainsi, est devenu `scan_parcelle.py`.

## D'où viennent les données

Les étapes 01, 03 et 09 lisent des fichiers téléchargés dans deux autres dossiers de travail :
`Codex\2026-11-06\files-mentioned-by-the-user-prompt\work\viabilite\data` (Filosofi carroyé) et
`Codex\2026-12-01\housing-atlas-empreinte\donnees` (contours IRIS, base des équipements, répertoire des
logements sociaux). Le moteur lit aussi la base des équipements dans le second. Ces dossiers doivent rester en place.

Sources : Insee (Filosofi carroyé 2010 à 2021, recensement, base des équipements 2025, emplois au lieu de
travail 2021), SDES (répertoire des logements locatifs sociaux 2021), DGFiP (demandes de valeurs foncières géolocalisées), ANAH (registre national des copropriétés), transport.data.gouv.fr (arrêts, 2021),
anil.org et actionlogement.fr (plafonds de ressources 2026), ministère chargé du logement (avis des loyers 2026), Géoplateforme IGN (géocodage), OpenStreetMap (fond de carte).

## Ce que l'outil affirme, et sur quoi

| Contrôle | Résultat qui le fonde | Solidité |
|---|---|---|
| Poids du programme | Forte hausse de la pauvreté dans 5 % des opérations légères, 44 % des plus lourdes ; testé sur des agglomérations jamais vues | Tient pour des seuils de +2, +3 ou +4 points |
| Secteur de concentration | 19 % des opérations à 300 m – 1 km d'une poche sont rattrapées en six ans, contre 12 % des lieux sans programme à la même distance et 3 % au-delà | Tient pour neuf définitions d'une poche |
| Pente du quartier | Sans programme, les quartiers à plus de 20 % de ménages à bas revenus gagnent environ deux fois plus de pauvreté que les autres | Tient pour des seuils de 15, 20 ou 25 % |
| Mixité du programme | À poids comparable, moins de fortes hausses avec au moins 30 % de logement intermédiaire | Net sur six ans ; peu de cas sur onze ans |
| Opération seule ou accompagnée | En quartier à bas revenus, +0,1 point seule contre −1,4 point accompagnée de logements privés | En partie mécanique |
| Desserte et emploi | 20 % de fortes hausses sans arrêt dans 500 m, 14 % avec plus de cinq | Faible une fois le reste égal |
| Grandes copropriétés anciennes | Là où les copropriétés de 100 logements ou plus de 1949-1974 logent 30 % des ménages ou plus : +0,3 point de pauvreté en six ans, rattrapage par une poche dans 4,7 % des cas contre 2,3 % | Modeste ; rien en dessous de 30 % ; pas d'effet pour les copropriétés récentes |

## Limites connues

- Ce sont des associations avec des témoins appariés, pas des preuves de cause.
- Une partie de la hausse de pauvreté après livraison est mécanique : les ménages logés sont modestes.
- Six ans de recul pour la pauvreté mesurée ; onze ans seulement en position relative dans l'agglomération.
- Un site de moins de 50 ménages dans 500 m est mesuré sur 1 km ou 2 km et signalé comme isolé ; au-delà il est refusé. Aucune opération de référence ne ressemble vraiment à un terrain vide : la fiche le dit, elle ne le résout pas.
- Plafonds de ressources PLAI, PLUS et PLS de 2026 intégrés (arrêté du 19 décembre 2025, lus sur anil.org). Pour le PLI, montants de 2025 : plafond exact en zone A bis, fourchette ailleurs.
- Loyers maximaux de zone 2026 intégrés (avis des loyers du ministère, annexes 1, 6, 10 et 11) pour le PLAI, le PLUS et le PLS, avec la formule du coefficient de structure. La zone est certaine pour Paris, les communes I bis, les communes A bis et la Corse ; ailleurs l'outil affiche les valeurs possibles, le classement des autres communes n'étant pas intégré. Pas de loyer maximal pour le PLI dans ce document.
- Une adresse est cherchée dans la commune indiquée après la virgule ; si la rue n'y existe pas, le centre de la commune est pris et le libellé le dit. Une adresse sans commune qui existe dans plusieurs villes est refusée.
- Copropriétés et ventes sur plan sont affichées pour décrire le voisinage, sans alerte : le registre ouvert ne publie aucun signe fiable de fragilité (ni impayés, ni arrêtés de péril), et les ventes sur plan sous-comptent la construction privée.
- L'accès à l'emploi ne tient pas compte des temps de trajet ; les arrêts datent de 2021.
- La lecture par l'API n'a jamais été testée (compte sans crédit) ; seule la voie par l'abonnement l'a été.
