# Géolocalisation (rôle 7) : trouver OÙ est vraiment chaque programme
Liste : c1/listes/geo1.jsonl (programmes placés seulement à la ville, ou pas placés ; triés par utilité : `cle` les identifie, recopie-la toujours).
Le script automatique a déjà essayé les noms exacts et proches dans 622 744 noms de lieux. Toi, tu fais ce qu'il ne sait pas faire : ancien nom, nom local, traduction, sigle, transcription arabe ou amharique, quartier voisin cité dans un texte.
Méthode, du plus rapide au plus lent :
1. Chercher dans nos bases : base/osm_lieux.parquet, rech/repertoire.parquet, base/ensembles_logement.parquet, base/lieux_*.parquet (écris un petit script qui cherche des morceaux de nom et les autres graphies autour de la ville).
2. Chercher dans nos textes (c1/textes, recolte/f/rapports_bm, rech) la phrase qui dit où il est : « à 12 km au nord de », « le long de la route de », coordonnées, adresse, nom du quartier voisin.
3. Chercher sur le web (WebSearch, une recherche par programme au plus) : position donnée par un article, une fiche officielle ou Wikipédia.
Règles : on ne devine pas. Le lieu doit être dit par une source ou par un nom unique. Deux lieux possibles = pas placé, tu notes les deux. Vérifie toujours la distance à la ville (moins de 40 km, sauf ville nouvelle documentée). Le point est le centre du lieu nommé, pas celui du chantier.
Sortie, une ligne JSON par programme traité, dans c1/sorties_geo/<code>.jsonl :
{"cle","table","nom","trouve": true|false,"niveau":"site"|"quartier"|"commune","lieu","lat","lon","osm_id" (si tiré d'OSM),"a_un_perimetre": true|false,"autre_nom" (ancien nom ou autre graphie),"methode","source","source_url","preuve" (citation courte),"confiance":"forte"|"moyenne"|"faible","reserve"}
