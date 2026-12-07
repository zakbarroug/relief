"""Pays test France — étape 3 : les opérations livrées, leur profil avant et leur devenir.

Opération = logements sociaux neufs mis en location la même année (2016 à 2019) dans des îlots qui se
touchent, au moins 20 logements. Source : répertoire des logements sociaux (RPLS 2021, SDES).
Pour chaque opération et pour des points témoins sans logement social neuf :
  - profil AVANT (2015) dans un rayon de 500 m, position dans l'agglomération, distance à la poche la plus proche ;
  - DEVENIR (2015 → 2021) dans les 500 m et dans la couronne 500 m – 1 km.
Sorties : donnees/operations.parquet, donnees/temoins.parquet
"""
from pathlib import Path
import glob
import numpy as np, pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ICI = Path(__file__).resolve().parent
RPLS = ICI.parents[2] / '2026-12-01/housing-atlas-empreinte/donnees/rpls2021/Open_Data/Region'
rng = np.random.default_rng(42)
s = pd.read_parquet(ICI / 'donnees' / 'socle.parquet').join(pd.read_parquet(ICI / 'donnees' / 'ilots_poches.parquet')[['poche_15', 'poche_21']])
s = s[s.aav.notna()].reset_index(drop=True)
arbre = cKDTree(s[['x', 'y']].to_numpy())
# niveau de l'agglomération en 2015 et 2021, pour situer chaque lieu par rapport à sa ville
A = s.groupby('aav').agg(men15=('men_15', 'sum'), pauv15=('pauv_15', 'sum'), men21=('men_21', 'sum'), pauv21=('pauv_21', 'sum'), snv15=('ind_snv_15', 'sum'), ind15=('ind_15', 'sum'))
A['tp15'], A['tp21'], A['nv15'] = 100 * A.pauv15 / A.men15, 100 * A.pauv21 / A.men21, A.snv15 / A.ind15

# ------------------------------------------------------------------ logements neufs
fr = []
for f in sorted(glob.glob(str(RPLS / '*.csv'))):
    if 'REG0' in f:
        continue                                              # outre-mer : hors du carroyage métropolitain
    fr.append(pd.read_csv(f, sep=';', dtype=str, encoding='latin-1', usecols=['X', 'Y', 'LOCAT', 'CONSTRUCT', 'FINAN', 'PLG_QP', 'QUALITE_XY', 'TYPECONST', 'SURFHAB']))
r = pd.concat(fr)
r['locat'], r['constr'] = pd.to_numeric(r.LOCAT, errors='coerce'), pd.to_numeric(r.CONSTRUCT, errors='coerce')
r = r[r.locat.between(2014, 2020) & (r.locat - r.constr).between(-1, 1) & r.QUALITE_XY.isin(['11', '12', '21']) & (r.TYPECONST != 'E')]
r['xl'], r['yl'] = pd.to_numeric(r.X.str.replace(',', '.'), errors='coerce'), pd.to_numeric(r.Y.str.replace(',', '.'), errors='coerce')
r = r.dropna(subset=['xl', 'yl'])
r['x'], r['y'] = Transformer.from_crs(2154, 3035, always_xy=True).transform(r.xl.values, r.yl.values)
r['N'], r['E'] = (np.floor(r.y / 200) * 200).astype('int32'), (np.floor(r.x / 200) * 200).astype('int32')
r['plai'] = r.FINAN.isin(['10', '11']); r['inter'] = r.FINAN.isin(['14', '16']); r['qpv'] = r.PLG_QP.str.startswith('QP', na=False)
r['coll'] = r.TYPECONST == 'C'; r['surf'] = pd.to_numeric(r.SURFHAB, errors='coerce')
print(f'{len(r):,} logements sociaux neufs localisés, mis en location de 2014 à 2020')
neufs = cKDTree(r[['x', 'y']].to_numpy())                    # tous les logements neufs 2014-2020, pour écarter les témoins

ops = []
for an, g in r[r.locat.between(2016, 2019)].groupby('locat'):
    c = g.groupby(['N', 'E']).size().reset_index(name='n'); pos = {(n, e): i for i, (n, e) in enumerate(zip(c.N, c.E))}
    li, co = [], []
    for (n, e), i in pos.items():
        for dn in (-200, 0, 200):
            for de in (-200, 0, 200):
                j = pos.get((n + dn, e + de))
                if j is not None:
                    li.append(i); co.append(j)
    _, lab = connected_components(coo_matrix((np.ones(len(li)), (li, co)), shape=(len(c), len(c))), directed=False)
    g = g.merge(c.assign(op=lab)[['N', 'E', 'op']], on=['N', 'E'])
    o = g.groupby('op').agg(logements=('x', 'size'), x=('x', 'mean'), y=('y', 'mean'), part_plai=('plai', 'mean'), part_inter=('inter', 'mean'),
                            part_qpv=('qpv', 'mean'), part_collectif=('coll', 'mean'), surface=('surf', 'mean'))
    o['annee'] = int(an); ops.append(o[o.logements >= 20])
O = pd.concat(ops).reset_index(drop=True)
for c in ('part_plai', 'part_inter', 'part_qpv', 'part_collectif'):
    O[c] *= 100
print(f'{len(O):,} opérations de 20 logements ou plus (2016-2019), {O.logements.sum():,} logements, médiane {O.logements.median():.0f}')

# ------------------------------------------------------------------ profils et devenir
V15 = ['men_15', 'pauv_15', 'ind_15', 'logsoc_15', 'coll_15', 'prop_15', 'men_1ind_15', 'men_5ind_15', 'men_fmp_15', 'ind_snv_15', 'jeunes_15', 'ages_15']
s['jeunes_15'] = s[['ind_0_3_15', 'ind_4_5_15', 'ind_6_10_15', 'ind_11_17_15']].sum(axis=1); s['ages_15'] = s[['ind_65_79_15', 'ind_80p_15']].sum(axis=1)
V = V15 + ['men_21', 'pauv_21', 'ind_21', 'logsoc_21', 'ind_snv_21', 'men_17', 'pauv_17', 'men_19', 'pauv_19']
M = s[V].fillna(0).to_numpy()
poche15, poche21 = cKDTree(s.loc[s.poche_15 >= 0, ['x', 'y']].to_numpy()), cKDTree(s.loc[s.poche_21 >= 0, ['x', 'y']].to_numpy())

def mesurer(P):
    pts = P[['x', 'y']].to_numpy(); t = cKDTree(pts); n = len(P)
    def somme(r0, r1):
        m = t.sparse_distance_matrix(arbre, r1, output_type='coo_matrix')
        ok = m.data >= r0
        W = coo_matrix((np.ones(ok.sum()), (m.row[ok], m.col[ok])), shape=(n, len(s))).tocsr()
        return pd.DataFrame(W @ M, columns=V, index=P.index)
    out = P.copy()
    _, plus_proche = arbre.query(pts); out['aav'] = s.aav.to_numpy()[plus_proche]; out['commune'] = s.nom_com.to_numpy()[plus_proche]
    a = A.reindex(out.aav)
    for nom, (r0, r1) in {'': (0, 500), '_couronne': (500, 1000)}.items():
        d = somme(r0, r1)
        out['menages' + nom] = d.men_15
        for y in (15, 17, 19, 21):
            out[f'pauvrete_{y}{nom}'] = 100 * d[f'pauv_{y}'] / d[f'men_{y}'].replace(0, np.nan)
        out['ecart_agglo_15' + nom] = out['pauvrete_15' + nom] - a.tp15.to_numpy()
        out['ecart_agglo_21' + nom] = out['pauvrete_21' + nom] - a.tp21.to_numpy()
        out['d_pauvrete' + nom] = out['pauvrete_21' + nom] - out['pauvrete_15' + nom]
        out['d_decrochage' + nom] = out['ecart_agglo_21' + nom] - out['ecart_agglo_15' + nom]
        if nom == '':
            out['social_15'] = 100 * d.logsoc_15 / d.men_15.replace(0, np.nan); out['social_21'] = 100 * d.logsoc_21 / d.men_21.replace(0, np.nan)
            out['collectif_15'] = 100 * d.coll_15 / d.men_15.replace(0, np.nan); out['proprietaires_15'] = 100 * d.prop_15 / d.men_15.replace(0, np.nan)
            out['seuls_15'] = 100 * d.men_1ind_15 / d.men_15.replace(0, np.nan); out['familles_nombreuses_15'] = 100 * d.men_5ind_15 / d.men_15.replace(0, np.nan)
            out['monoparentaux_15'] = 100 * d.men_fmp_15 / d.men_15.replace(0, np.nan); out['jeunes_15'] = 100 * d.jeunes_15 / d.ind_15.replace(0, np.nan)
            out['ages_15'] = 100 * d.ages_15 / d.ind_15.replace(0, np.nan)
            out['niveau_vie_relatif_15'] = 100 * (d.ind_snv_15 / d.ind_15.replace(0, np.nan)) / a.nv15.to_numpy()
            out['d_menages'] = 100 * (d.men_21 / d.men_15.replace(0, np.nan) - 1)
    out['dist_poche_15'] = poche15.query(pts)[0]; out['dist_poche_21'] = poche21.query(pts)[0]
    out['agglo_menages'] = a.men15.to_numpy(); out['agglo_pauvrete_15'] = a.tp15.to_numpy()
    out['neufs_800m'] = [len(v) for v in neufs.query_ball_point(pts, 800)]
    return out

O = mesurer(O)
O['poids'] = 100 * O.logements / O.menages.replace(0, np.nan)
O = O[(O.menages >= 100)]
O.to_parquet(ICI / 'donnees' / 'operations.parquet')
cand = s[(s.men_15 >= 20)].sample(250000, random_state=42)[['x', 'y']].reset_index(drop=True)
T = mesurer(cand); T = T[(T.neufs_800m == 0) & (T.menages >= 100)]
T.to_parquet(ICI / 'donnees' / 'temoins.parquet')
print(f'{len(O):,} opérations mesurées ; {len(T):,} points témoins sans logement social neuf à moins de 800 m')
pd.set_option('display.width', 250)
print(O[['logements', 'poids', 'menages', 'pauvrete_15', 'ecart_agglo_15', 'social_15', 'd_pauvrete', 'd_decrochage', 'dist_poche_15', 'part_plai', 'part_inter', 'part_qpv']].describe().loc[['mean', '25%', '50%', '75%']].round(1).to_string())
print('témoins :', T[['pauvrete_15', 'social_15', 'd_pauvrete', 'd_decrochage']].mean().round(2).to_dict())
