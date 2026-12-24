# Relief

Outil d'aide à la décision pour les projets de logement social en France. Site public : https://relief.city.
Le README décrit la méthode et les fichiers, LISEZMOI.md les étapes de calcul et ce que l'outil peut affirmer.

## Avant de dire que c'est fini

- `ruff check .` et `python tests_serveur.py` : sans données, partout.
- `python tests_rapides.py` : le moteur, seulement là où se trouvent les fichiers `donnees/*.parquet` (le PC du propriétaire).
  Si les données manquent, dire que le moteur n'a pas été vérifié.
- Un bug corrigé vient avec un essai qui échouait avant la correction.

## Règles du projet

- Python 3.12 ou plus. Code et textes en français, style compact : ne pas reformater les fichiers existants.
- `site_relief/relief_en.html` est généré. Modifier `relief.html`, puis la paire correspondante dans `traduire_site.py`, puis lancer `python traduire_site.py`.
- Un texte affiché qui change dans la fiche ou l'outil change aussi en anglais (`atlas_en.py`, `traduire_outil.py`).
- Une copie de fichier `*.avant-*` ne sert plus : git garde l'historique.
- Tout module ajouté au serveur public doit figurer dans `CODE` de `preparer_hebergement.py`, sinon il manque en ligne.

## Ce que Relief a le droit d'affirmer

- Des associations avec des témoins appariés, jamais une cause.
- Les précédents illustrent ; ils ne prédisent pas mieux que le poids du programme (AUC 0,70 contre 0,72).
- Un chiffre public doit se retrouver dans `donnees/` ou dans une source citée.

## Données des visiteurs

- Le dépôt est public : jamais de demande d'étude, de journal d'activité, de clé ni de nom de prospect dans un commit.
- Ce que le site annonce doit être vrai dans le code. Un scan est noté avec sa commune, jamais son adresse ; ses données sont effacées après deux jours.
- Une nouvelle donnée collectée, un nouveau service tiers ou un nouveau cookie : passer par le skill `conformite-site`.

## Déploiement

`deploiement/deployer.sh` touche le site en ligne : seulement quand le propriétaire le demande.
