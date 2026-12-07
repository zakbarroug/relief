"""Pays test France — étape 9 (axe 3) : onze ans de recul.

Opérations de 20 logements sociaux neufs ou plus livrées de 2011 à 2014, suivies de 2010 à 2015 puis 2021.
Les revenus de 2010 (Insee, données carroyées 200 m) ne sont pas mesurés comme ceux de 2015-2021 :
« ménages à bas revenus » avant impôts et prestations, diffusés par groupes d'îlots. On ne compare donc
pas des taux, mais la position du voisinage dans son agglomération : indice 100 = même concentration de
ménages modestes que l'agglomération la même année.
Sorties : donnees/operations_long.parquet, donnees/recul_long.csv
"""
from pathlib import Path
import glob, re
import numpy as np, pandas as pd, pyogrio
from pyproj import Transformer
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

ICI = Path(__file__).resolve().parent; D = ICI / 'donnees'; rng = np.random.default_rng(42); pd.set_option('display.width', 260)
RPLS = ICI.parents[2] / '2026-12-01/housing-atlas-empreinte/donnees/rpls2021/Open_Data/Region'
s = pd.read_parquet(D / 'socle.parquet', columns=['x', 'y', 'aav', 'men_15', 'pauv_15', 'men_21', 'pauv_21']); s = s[s.aav.notna()].reset_index(drop=True)
arbre = cKDTree(s[['x', 'y']].to_numpy())
c = pyogrio.read_dataframe(D / '200m-carreaux-metropole/car_m.dbf', columns=['idINSPIRE', 'idk', 'ind_c'], read_geometry=False)
r_ = pyogrio.read_dataframe(D / '200m-rectangles-metropole/rect_m.dbf', columns=['idk', 'men', 'men_basr', 'men_coll', 'men_prop', 'men_1ind', 'ind_r'], read_geometry=False)
c = c.merge(r_, on='idk'); ne = c.idINSPIRE.str.extract(r'N(\d+)E(\d+)')
c['x'], c['y'] = pd.to_numeric(ne[1]) + 100, pd.to_numeric(ne[0]) + 100
k = c.ind_c / c.ind_r.replace(0, np.nan)
for v in ('men', 'men_basr', 'men_coll', 'men_prop', 'men_1ind'):
    c[v + '_c'] = c[v] * k
c = c.dropna(subset=['men_c']).reset_index(drop=True)
c['aav'] = s.aav.to_numpy()[arbre.query(c[['x', 'y']].to_numpy())[1]]
print(f'2010 : {len(c):,} îlots, {c.men_c.sum():,.0f} ménages, {100 * c.men_basr_c.sum() / c.men_c.sum():.1f} % à bas revenus')
a10 = c.groupby('aav')[['men_c', 'men_basr_c']].sum(); a10 = (a10.men_basr_c / a10.men_c).rename('t10')
ag = s.groupby('aav')[['men_15', 'pauv_15', 'men_21', 'pauv_21']].sum(); ag['t15'], ag['t21'] = ag.pauv_15 / ag.men_15, ag.pauv_21 / ag.men_21; ag = ag.join(a10)
arbre10 = cKDTree(c[['x', 'y']].to_numpy()); M10 = c[['men_c', 'men_basr_c', 'men_coll_c', 'men_prop_c', 'men_1ind_c']].to_numpy(); M = s[['men_15', 'pauv_15', 'men_21', 'pauv_21']].fillna(0).to_numpy()

fr = [pd.read_csv(f, sep=';', dtype=str, encoding='latin-1', usecols=['X', 'Y', 'LOCAT', 'CONSTRUCT', 'QUALITE_XY', 'TYPECONST', 'FINAN']) for f in sorted(glob.glob(str(RPLS / '*.csv'))) if 'REG0' not in f]
r = pd.concat(fr); r['locat'], r['constr'] = pd.to_numeric(r.LOCAT, errors='coerce'), pd.to_numeric(r.CONSTRUCT, errors='coerce')
r = r[r.locat.between(2009, 2020) & (r.locat - r.constr).between(-1, 1) & r.QUALITE_XY.isin(['11', '12', '21']) & (r.TYPECONST != 'E')]
r['xl'], r['yl'] = pd.to_numeric(r.X.str.replace(',', '.'), errors='coerce'), pd.to_numeric(r.Y.str.replace(',', '.'), errors='coerce'); r = r.dropna(subset=['xl'])
r['x'], r['y'] = Transformer.from_crs(2154, 3035, always_xy=True).transform(r.xl.values, r.yl.values)
r['N'], r['E'] = (np.floor(r.y / 200) * 200).astype('int32'), (np.floor(r.x / 200) * 200).astype('int32'); r['inter'] = r.FINAN.isin(['14', '16'])
neufs = cKDTree(r[['x', 'y']].to_numpy()); ops = []
for an, g in r[r.locat.between(2011, 2014)].groupby('locat'):
    cc = g.groupby(['N', 'E']).size().reset_index(name='n'); pos = {(n, e): i for i, (n, e) in enumerate(zip(cc.N, cc.E))}; li, co = [], []
    for (n, e), i in pos.items():
        for dn in (-200, 0, 200):
            for de in (-200, 0, 200):
                j = pos.get((n + dn, e + de))
                if j is not None:
                    li.append(i); co.append(j)
    _, lab = connected_components(coo_matrix((np.ones(len(li)), (li, co)), shape=(len(cc), len(cc))), directed=False)
    g = g.merge(cc.assign(op=lab)[['N', 'E', 'op']], on=['N', 'E'])
    o = g.groupby('op').agg(logements=('x', 'size'), x=('x', 'mean'), y=('y', 'mean'), part_inter=('inter', 'mean')); o['annee'] = int(an); ops.append(o[o.logements >= 20])
O = pd.concat(ops).reset_index(drop=True); O['part_inter'] *= 100

def mesurer(P):
    pts = P[['x', 'y']].to_numpy(); out = P.copy()
    a = np.array([M10[v].sum(axis=0) if v else np.zeros(5) for v in arbre10.query_ball_point(pts, 500)])
    b = np.array([M[v].sum(axis=0) if v else np.zeros(4) for v in arbre.query_ball_point(pts, 500)])
    out['aav'] = s.aav.to_numpy()[arbre.query(pts)[1]]; g = ag.reindex(out.aav)
    out['menages_10'] = a[:, 0]; nz = lambda v: np.where(v > 0, v, np.nan)
    out['indice_10'] = 100 * (a[:, 1] / nz(a[:, 0])) / g.t10.to_numpy(); out['indice_15'] = 100 * (b[:, 1] / nz(b[:, 0])) / g.t15.to_numpy(); out['indice_21'] = 100 * (b[:, 3] / nz(b[:, 2])) / g.t21.to_numpy()
    out['collectif_10'] = 100 * a[:, 2] / nz(a[:, 0]); out['proprietaires_10'] = 100 * a[:, 3] / nz(a[:, 0]); out['seuls_10'] = 100 * a[:, 4] / nz(a[:, 0])
    out['agglo_menages'] = g.men_15.to_numpy(); out['neufs_800m'] = [len(v) for v in neufs.query_ball_point(pts, 800)]
    for p, (u, w) in {'d_1015': ('indice_10', 'indice_15'), 'd_1521': ('indice_15', 'indice_21'), 'd_1021': ('indice_10', 'indice_21')}.items():
        out[p] = out[w] - out[u]
    return out
O = mesurer(O); O['poids'] = 100 * O.logements / O.menages_10.replace(0, np.nan)
suite = cKDTree(r.loc[r.locat.between(2015, 2020), ['x', 'y']].to_numpy())
O['neufs_apres'] = [len(v) for v in suite.query_ball_point(O[['x', 'y']].to_numpy(), 500)]
T = mesurer(c[c.men_c >= 15].sample(200000, random_state=42)[['x', 'y']].reset_index(drop=True)); T = T[T.neufs_800m == 0]
COV = ['indice_10', 'collectif_10', 'proprietaires_10', 'seuls_10', 'lm', 'la']
for d in (O, T):
    d['lm'] = np.log(d.menages_10.clip(lower=1)); d['la'] = np.log(d.agglo_menages); d['classe'] = pd.cut(d.agglo_menages, [0, 50e3, 200e3, 1e6, 1e9], labels=False)
O = O[(O.menages_10 >= 100)].dropna(subset=COV + ['d_1021', 'poids']).copy(); T = T[T.menages_10 >= 100].dropna(subset=COV + ['d_1021']).copy()
for p in ('d_1015', 'd_1521', 'd_1021'):
    O['ecart_' + p] = np.nan
for k_, g in O.groupby('classe'):
    t = T[T.classe == k_]; sc = StandardScaler().fit(pd.concat([g[COV], t[COV]]))
    idx = NearestNeighbors(n_neighbors=5).fit(sc.transform(t[COV])).kneighbors(sc.transform(g[COV]), return_distance=False)
    for p in ('d_1015', 'd_1521', 'd_1021'):
        O.loc[g.index, 'ecart_' + p] = g[p].to_numpy() - np.nanmean(t[p].to_numpy()[idx], axis=1)
O.to_parquet(D / 'operations_long.parquet')
print(f'{len(O):,} opérations 2011-2014 suivies, {len(T):,} témoins ; indice 2010 moyen : {O.indice_10.mean():.0f} (opérations)')
rows = []
def ligne(nom, g):
    row = {'groupe': nom, 'n': len(g), 'indice 2010': g.indice_10.mean()}
    for p, lab in (('ecart_d_1015', '2010→2015'), ('ecart_d_1521', '2015→2021'), ('ecart_d_1021', '2010→2021')):
        v = g[p].dropna().to_numpy(); boot = [rng.choice(v, len(v)).mean() for _ in range(500)]
        row[lab] = v.mean(); row[lab + ' bas'] = np.percentile(boot, 2.5); row[lab + ' haut'] = np.percentile(boot, 97.5)
    return row
rows.append(ligne('toutes', O))
O['dose'] = pd.cut(O.poids, [0, 2, 5, 10, 20, 1e5], labels=['< 2 %', '2–5 %', '5–10 %', '10–20 %', '> 20 %'])
rows += [ligne('poids ' + str(k_), g) for k_, g in O.groupby('dose', observed=True)]
seules = O[O.neufs_apres == 0]
rows += [ligne('sans autre livraison dans 500 m de 2015 à 2020', seules), ligne('avec d\'autres livraisons ensuite', O[O.neufs_apres > 0]),
         ligne('sans autre livraison, poids > 10 %', seules[seules.poids > 10]), ligne('sans autre livraison, poids < 5 %', seules[seules.poids < 5])]
rows += [ligne('voisinage déjà concentré en 2010 (indice > 150)', O[O.indice_10 > 150]), ligne('voisinage peu modeste en 2010 (indice < 75)', O[O.indice_10 < 75]),
         ligne('poids > 10 %, sans intermédiaire', O[(O.poids > 10) & (O.part_inter == 0)]), ligne('poids > 10 %, ≥ 30 % d\'intermédiaire', O[(O.poids > 10) & (O.part_inter >= 30)])]
R = pd.DataFrame(rows); R.to_csv(D / 'recul_long.csv', index=False, encoding='utf-8-sig')
print('Écart d\'indice de concentration par rapport aux témoins (points d\'indice ; 100 = niveau de l\'agglomération) :'); print(R.round(1).to_string(index=False))
