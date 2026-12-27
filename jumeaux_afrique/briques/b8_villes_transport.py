"""Brique 8 : villes et transports. Africapolis (population des agglomérations 1950-2020), Atlas of Urban Expansion (densités, rues, îlots), lignes de transport GTFS.
Usage : python3 b8_villes_transport.py <dossier de travail>
Les projections (2025-2050) d'Africapolis sont gardées dans le fichier d'origine mais jamais comptées : Relief ne prédit pas."""
import sys, json, csv, re, glob, io, os, zipfile, collections, pandas as pd
S = sys.argv[1]; N = S + '/neuf/'
j = json.load(open(N + 'afpolis/africapolis_agglomeration.json')); d = pd.DataFrame(j); print('Africapolis colonnes', len(d.columns), [c for c in d.columns if '20' not in c and '19' not in c])
pop = [c for c in d if re.fullmatch(r'Population_(19\d0|20[01]\d|2020)', c)]; sup = [c for c in d if re.fullmatch(r'Built up_20(15|20)', c)]
x = d[['Agglomeration_ID', 'Agglomeration_Name', 'ISO3', 'Longitude', 'Latitude'] + pop + sup].copy()
for c in pop + sup: x[c] = pd.to_numeric(x[c], errors='coerce').where(lambda v: v > 0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import b0_inventaire as inv
x = x[x.ISO3.isin(inv.PAYS)]; x.columns = [c.lower().replace(' ', '_') for c in x.columns]; x.to_parquet(S + '/base/villes_africapolis.parquet')
n = x[[c.lower().replace(' ', '_') for c in pop + sup]]; print('villes', len(x), 'pays', x.iso3.nunique(), 'valeurs mesurées', int(n.notna().sum().sum())); print('population urbaine 2020', int(x.population_2020.sum()), '| villes suivies depuis 1950', int(x.population_1950.notna().sum()), '| depuis 1980', int(x.population_1980.notna().sum()))
# Atlas of Urban Expansion
R = []; NOMS = dict(inv.NOM); NOMS['congo dem rep'] = 'COD'
for f in ('Areas_and_Densities_Table_1', 'Blocks_and_Roads_Table_1', 'Blocks_and_Roads_Table_2'):
    r = list(csv.reader(open(N + f'atlas/{f}.csv', errors='replace'))); h1, h2 = r[0], r[1]; cur = ''; H = []
    for a, b in zip(h1, h2): cur = a.strip() or cur; H.append((cur, b.strip()))
    for l in r[2:]:
        p = NOMS.get(inv.net(l[1])) if len(l) > 3 else None
        if p:
            for (a, b), v in list(zip(H, l))[5:]:
                if v.strip() and v.strip() not in ('-', 'N/A'): R.append((p, l[0].strip(), l[3], l[4], f, a, b, v.strip()))
A = pd.DataFrame(R, columns='iso3 ville lat lon tableau mesure periode valeur'.split()); A.to_parquet(S + '/base/atlas_expansion_urbaine.parquet'); print('Atlas', len(A), 'valeurs', A.ville.nunique(), 'villes', A.iso3.nunique(), 'pays')
# GTFS : arrêts et lignes, en ne gardant qu'une version par réseau et seulement les points d'Afrique
import numpy as np
from scipy.spatial import cKDTree
c = pd.read_parquet(S + '/base/cellules.parquet', columns=['lat', 'lon', 'pays']); c = c[c.pays.notna()]
def xyz(a, o): a, o = np.radians(np.asarray(a, float)), np.radians(np.asarray(o, float)); return 6371 * np.c_[np.cos(a) * np.cos(o), np.cos(a) * np.sin(o), np.sin(a)]
arbre = cKDTree(xyz(c.lat, c.lon)); G = []; J = {l.split('\t')[0]: l.rstrip('\n').split('\t') for l in open(N + 'gtfs/journal.tsv')}
for f in sorted(glob.glob(N + 'gtfs/z/*.zip')):
    i = os.path.basename(f)[:-4]; m = J.get(i, [''] * 8)
    try:
        z = zipfile.ZipFile(f); nm = {os.path.basename(n): n for n in z.namelist()}; s = pd.read_csv(z.open(nm['stops.txt']), dtype=str, encoding='utf-8-sig', on_bad_lines='skip'); s.columns = s.columns.str.strip()
        nr = sum(1 for _ in z.open(nm['routes.txt'])) - 1 if 'routes.txt' in nm else 0
    except Exception as e: print(i, m[1:4], 'illisible', type(e).__name__, str(e)[:60]); continue
    s['lat'] = pd.to_numeric(s.stop_lat, errors='coerce'); s['lon'] = pd.to_numeric(s.stop_lon, errors='coerce'); s = s[s.lat.notna() & s.lon.notna()]
    if not len(s): continue
    k, q = arbre.query(xyz(s.lat, s.lon)); s['iso3'] = pd.Series(c.pays.values[q], index=s.index).map(lambda v: v if len(v) == 3 else inv.ISO2.get(v, '')); s = s[(k < 30) & (s.iso3 != '')]
    print(i, m[1], m[2][:20], '|', m[3][:40], '|', m[4], '| arrêts', len(s), 'lignes', nr)
    G.append(s.assign(reseau=i, exploitant=m[3], statut=m[4], licence=m[5], nom=s.get('stop_name', ''))[['iso3', 'reseau', 'exploitant', 'statut', 'licence', 'nom', 'lat', 'lon']])
G = pd.concat(G); n = len(G); G['r'] = G.lat.round(4).astype(str) + G.lon.round(4).astype(str); G = G.sort_values('statut').drop_duplicates(['iso3', 'r']).drop(columns='r'); G.to_parquet(S + '/base/arrets_transport.parquet'); print('arrêts', n, '->', len(G), 'points différents,', G.iso3.nunique(), 'pays', G.iso3.value_counts().to_dict())
