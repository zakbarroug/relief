"""Pays test France — étape 14 : arrêts de transport d'OpenStreetMap.

Le fichier national de 2021 (étape 10) ignore des réseaux entiers (Lyon, Toulon, Annecy, Le Mans, Perpignan…).
OpenStreetMap les a, avec le mode (bus, tramway, métro, train) et le nom des stations.
1. Lecture de l'extrait France d'OpenStreetMap (fichier .osm.pbf, 6 Go, à télécharger à part :
   https://download.openstreetmap.fr/extracts/europe/france-latest.osm.pbf) ; seuls les points utiles sont lus.
2. Classement par mode ; les quais et les deux sens d'un même arrêt sont regroupés en un seul point.
3. Complément : les arrêts du fichier national de 2021 sans aucun arrêt OpenStreetMap à moins de 100 m.
Usage : python 14_arrets_osm.py chemin/vers/france-latest.osm.pbf   (la première fois ; les points lus sont gardés dans
        donnees/brut/arrets_osm_points.parquet, et les fois suivantes le fichier .osm.pbf n'est plus nécessaire)
Sortie : donnees/arrets_osm.parquet (x, y en Lambert européen, mode, nom, source).
"""
from pathlib import Path
import sys, time, unicodedata, re
import numpy as np, pandas as pd, pyogrio
from pyproj import Transformer
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.stdout.reconfigure(encoding='utf-8')
ICI = Path(__file__).resolve().parent; D = ICI / 'donnees'


def cle(nom):
    """Nom ramené à l'essentiel pour reconnaître deux quais d'une même station : sans parenthèses, sans accents, sans casse."""
    n = re.sub(r'\([^)]*\)', ' ', str(nom or '')); n = unicodedata.normalize('NFD', n).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', n).strip()


def regrouper(g, lien_nomme, lien_anonyme):
    """Fusionne les points d'un même arrêt : même nom à moins de `lien_nomme` mètres, ou sans nom à moins de `lien_anonyme`."""
    if len(g) < 2:
        return g[['x', 'y', 'mode', 'nom']]
    xy = g[['x', 'y']].to_numpy(); k = g.nom.map(cle).to_numpy(); paires = cKDTree(xy).query_pairs(lien_nomme, output_type='ndarray')
    if len(paires):
        i, j = paires[:, 0], paires[:, 1]; dist = np.hypot(*(xy[i] - xy[j]).T)
        ok = ((k[i] == k[j]) & (k[i] != '')) | ((k[i] == '') & (k[j] == '') & (dist <= lien_anonyme)); i, j = i[ok], j[ok]
    else:
        i = j = np.array([], dtype=int)
    _, lab = connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(len(g), len(g))), directed=False)
    g = g.assign(lab=lab, long=g.nom.fillna('').str.len())
    pos = g.groupby('lab')[['x', 'y']].mean(); noms = g.sort_values('long', ascending=False).groupby('lab').nom.first()
    return pos.assign(mode=g['mode'].iat[0], nom=noms).reset_index(drop=True)


if __name__ == '__main__':
    cache = D / 'brut' / 'arrets_osm_points.parquet'; t0 = time.time()
    if cache.exists():
        a = pd.read_parquet(cache)
    else:
        pyogrio.set_gdal_config_options({'OSM_CONFIG_FILE': str(D / 'osmconf_arrets.ini'), 'OGR_INTERLEAVED_READING': 'NO'})
        a = pyogrio.read_dataframe(Path(sys.argv[1]), layer='points', where="highway = 'bus_stop' OR railway IN ('tram_stop', 'station', 'halt')")
        a = pd.DataFrame({'id': a.osm_id, 'lon': a.geometry.x, 'lat': a.geometry.y, 'highway': a.highway.fillna(''), 'railway': a.railway.fillna(''),
                          'station': a.station.fillna(''), 'usage': a.usage.fillna(''), 'nom': a.name.fillna('')}).drop_duplicates('id')
        a = a[a.lat.between(41, 51.5) & a.lon.between(-5.5, 10)]                                # métropole et Corse
        cache.parent.mkdir(exist_ok=True); a.to_parquet(cache)
    print(f'OpenStreetMap : {len(a):,} points lus en {time.time() - t0:.0f} s')
    a['mode'] = np.select([a.highway == 'bus_stop', a.railway == 'tram_stop', a.station == 'subway', a.station.isin(['light_rail', 'tram']), a.station == 'funicular',
                           a.station.isin(['monorail', 'miniature']) | a.usage.isin(['tourism', 'leisure', 'industrial', 'military', 'test'])],
                          ['bus', 'tram', 'metro', 'tram', 'funi', ''], default='train')
    a = a[a['mode'] != ''].copy(); a['x'], a['y'] = Transformer.from_crs(4326, 3035, always_xy=True).transform(a.lon.to_numpy(), a.lat.to_numpy())
    print('OpenStreetMap, points bruts :', a['mode'].value_counts().to_dict())
    brut = cKDTree(a[['x', 'y']].to_numpy())
    liens = {'bus': (120, 40), 'tram': (250, 60), 'metro': (300, 80), 'funi': (250, 60), 'train': (400, 100)}
    o = pd.concat([regrouper(g, *liens[m]) for m, g in a.groupby('mode')], ignore_index=True).assign(source='osm')
    # une station sans nom à moins de 600 m d'une station nommée du même mode est un doublon de celle-ci (9 gares dans ce cas, dont Toulon)
    for m in ('train', 'tram', 'metro', 'funi'):
        nommees, anonymes = o[(o['mode'] == m) & (o.nom.fillna('') != '')], o[(o['mode'] == m) & (o.nom.fillna('') == '')]
        if len(nommees) and len(anonymes):
            o = o.drop(anonymes.index[cKDTree(nommees[['x', 'y']].to_numpy()).query(anonymes[['x', 'y']].to_numpy())[0] < 600])
    # complément : arrêts du fichier national de 2021 qu'OpenStreetMap n'a pas (surtout des cars en zone rurale), eux aussi regroupés
    n = pd.read_parquet(D / 'arrets.parquet')[['x', 'y']]; loin = brut.query(n.to_numpy())[0] > 100
    c = regrouper(n[loin].assign(mode='bus', nom=''), 60, 60).assign(source='pan2021')
    print(f'fichier national 2021 : {len(n):,} points, dont {loin.sum():,} sans arrêt OpenStreetMap à moins de 100 m → {len(c):,} arrêts ajoutés')
    o = pd.concat([o, c], ignore_index=True); o['nom'] = o.nom.fillna('').astype(str)
    o.to_parquet(D / 'arrets_osm.parquet'); print('arrêts retenus :', o.groupby(['mode', 'source']).size().to_dict(), '→', D / 'arrets_osm.parquet')
