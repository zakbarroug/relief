"""Pays test France — étape 5 : les prédispositions du quartier d'accueil.

Question : au-delà de l'arrivée de ménages modestes, le quartier avait-il des caractéristiques qui
annoncent une dégradation — ou au contraire une amélioration — après la livraison ?
Trois mesures, toutes par rapport aux points témoins de même profil :
  - l'entourage : pauvreté dans la couronne de 500 m à 1 km, là où rien n'a été livré ;
  - le programme lui-même après l'emménagement : pauvreté des îlots livrés entre 2019 et 2021
    (opérations de 2016-2017, donc occupées depuis deux ans au moins) ;
  - les poches de pauvreté : une poche atteint-elle le site, ou s'en éloigne-t-elle ?
Vitalité du quartier : équipements dans 500 m (commerces, services, santé, enseignement, sport-culture),
d'après la base des équipements 2025 — donc mesurée après coup, à lire comme un indice.
Sorties : donnees/predispositions.csv, donnees/operations_predispositions.parquet
"""
from pathlib import Path
import numpy as np, pandas as pd
import pyarrow.parquet as pq
from pyproj import Transformer
from scipy.spatial import cKDTree

ICI = Path(__file__).resolve().parent
EMP = ICI.parents[2] / '2026-12-01/housing-atlas-empreinte/donnees'
rng = np.random.default_rng(42); pd.set_option('display.width', 260)
O = pd.read_parquet(ICI / 'donnees' / 'operations_ecarts.parquet'); T = pd.read_parquet(ICI / 'donnees' / 'temoins.parquet')
s = pd.read_parquet(ICI / 'donnees' / 'socle.parquet', columns=['x', 'y', 'men_17', 'pauv_17', 'men_19', 'pauv_19', 'men_21', 'pauv_21'])

# --- vitalité : équipements dans 500 m
b = pq.read_table(EMP / 'BPE25.parquet', columns=['TYPEQU', 'LONGITUDE', 'LATITUDE', 'DEP']).to_pandas()
b = b[~b.DEP.astype(str).str.startswith('97')]
b['lon'], b['lat'] = pd.to_numeric(b.LONGITUDE, errors='coerce'), pd.to_numeric(b.LATITUDE, errors='coerce'); b = b.dropna(subset=['lon'])
b['x'], b['y'] = Transformer.from_crs(4326, 3035, always_xy=True).transform(b.lon.values, b.lat.values)
DOM = {'commerces': 'B', 'services': 'A', 'sante': 'D', 'enseignement': 'C', 'sport_culture': 'F'}
arbres = {k: cKDTree(b.loc[b.TYPEQU.str[0] == v, ['x', 'y']].to_numpy()) for k, v in DOM.items()}
tout = b[b.TYPEQU.str[0].isin(DOM.values())]; arbre_tout = cKDTree(tout[['x', 'y']].to_numpy()); types = tout.TYPEQU.to_numpy()
for d in (O, T):
    pts = d[['x', 'y']].to_numpy()
    for k, a in arbres.items():
        d['eq_' + k] = [len(v) for v in a.query_ball_point(pts, 500)]
    d['equipements'] = d[['eq_' + k for k in DOM]].sum(axis=1)
    d['diversite'] = [len(set(types[v])) for v in arbre_tout.query_ball_point(pts, 500)]
    d['vitalite'] = 1000 * (d.eq_commerces + d.eq_services + d.eq_sport_culture) / d.menages          # pour 1 000 ménages
seuils = T.vitalite.quantile([1 / 3, 2 / 3]).to_numpy()
for d in (O, T):
    d['quartier'] = np.select([d.vitalite <= seuils[0], d.vitalite <= seuils[1]], ['dortoir (peu d\'équipements)', 'intermédiaire'], 'vivant (bien équipé)')
print('vitalité (commerces, services, sport-culture pour 1 000 ménages) : tiers bas ≤ %.0f, tiers haut > %.0f' % tuple(seuils))

# --- le programme lui-même après l'emménagement (îlots à moins de 200 m du centre de l'opération)
arbre = cKDTree(s[['x', 'y']].to_numpy()); M = s[['men_17', 'pauv_17', 'men_19', 'pauv_19', 'men_21', 'pauv_21']].fillna(0).to_numpy()
som = np.array([M[v].sum(axis=0) if v else np.zeros(6) for v in arbre.query_ball_point(O[['x', 'y']].to_numpy(), 200)])
O['prog_men_19'] = som[:, 2]
O['prog_pauvrete_19'] = 100 * som[:, 3] / np.where(som[:, 2] > 0, som[:, 2], np.nan); O['prog_pauvrete_21'] = 100 * som[:, 5] / np.where(som[:, 4] > 0, som[:, 4], np.nan)
O['prog_d_1921'] = O.prog_pauvrete_21 - O.prog_pauvrete_19
ref_1921 = 100 * (s.pauv_21.sum() / s.men_21.sum() - s.pauv_19.sum() / s.men_19.sum())
O['prog_d_1921_net'] = O.prog_d_1921 - ref_1921                      # net de l'évolution nationale 2019-2021

# --- entourage et poches, en écart aux témoins
O['entourage'] = O.ecart_d_pauvrete_couronne
O['entourage_se_degrade'] = O.entourage > 1.5; O['entourage_s_ameliore'] = O.entourage < -1.5
O['poche_recule'] = (O.dist_poche_15 <= 300) & (O.dist_poche_21 > 300)
O['pauvrete_entourage_15'] = O.pauvrete_15_couronne
O['situation_poche'] = np.select([O.dist_poche_15 <= 300, O.dist_poche_15 <= 1000], ['dans ou contre une poche', 'à moins de 1 km d\'une poche'], 'loin de toute poche')
O['pauvrete_quartier'] = pd.cut(O.pauvrete_15, [0, 10, 20, 100], labels=['peu pauvre (< 10 %)', 'moyen (10–20 %)', 'pauvre (> 20 %)'])
O['social_quartier'] = pd.cut(O.social_15, [-1, 10, 30, 101], labels=['peu de logement social (< 10 %)', 'moyen (10–30 %)', 'très social (> 30 %)'])
O.to_parquet(ICI / 'donnees' / 'operations_predispositions.parquet')
recent = O[(O.annee <= 2017) & (O.prog_men_19 >= 40)]

def tableau(col):
    rows = []
    for k, g in O.groupby(col, observed=True):
        r_ = recent[recent[col] == k]
        rows.append({'prédisposition': k, 'opérations': len(g), 'entourage : écart de pauvreté': g.entourage.mean(),
                     'entourage se dégrade (%)': 100 * g.entourage_se_degrade.mean(), 'entourage s\'améliore (%)': 100 * g.entourage_s_ameliore.mean(),
                     'une poche atteint le site (%)': 100 * g.poche_arrive.mean(), 'programme après emménagement (pts, 2019→2021)': r_.prog_d_1921_net.mean(), 'n programme': len(r_)})
    return pd.DataFrame(rows)
res = []
for titre, col in [('Pauvreté du quartier avant', 'pauvrete_quartier'), ('Poches de pauvreté avant', 'situation_poche'), ('Logement social avant', 'social_quartier'), ('Vitalité du quartier', 'quartier')]:
    t = tableau(col); t.insert(0, 'famille', titre); res.append(t)
    print('\n' + titre); print(t.drop(columns='famille').round(2).to_string(index=False))
R = pd.concat(res); R.to_csv(ICI / 'donnees' / 'predispositions.csv', index=False, encoding='utf-8-sig')
# croisement : programme lourd × vitalité, et repère témoins
lourd = O[O.poids > 10]
print('\nProgrammes lourds (> 10 % des ménages) selon la vitalité :')
print(lourd.groupby('quartier').agg(n=('entourage', 'size'), entourage=('entourage', 'mean'), degrade=('entourage_se_degrade', lambda v: 100 * v.mean()), poche=('poche_arrive', lambda v: 100 * v.mean()), hausse_500m=('ecart_d_pauvrete', 'mean')).round(2).to_string())
print('\nrepère témoins — évolution de la pauvreté 2015→2021 dans 500 m selon la vitalité :', T.groupby('quartier').d_pauvrete.mean().round(2).to_dict())
print('repère témoins — selon la pauvreté de départ :', T.groupby(pd.cut(T.pauvrete_15, [0, 10, 20, 100])).d_pauvrete.mean().round(2).to_dict())
print(f'\nprogramme après emménagement : {len(recent)} opérations de 2016-2017 ; écart moyen 2019→2021 net de l\'évolution nationale : {recent.prog_d_1921_net.mean():+.2f} pt')
