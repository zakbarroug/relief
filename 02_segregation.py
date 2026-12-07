"""Pays test France — étape 2 : poches de pauvreté et indices de ségrégation, 2015 et 2021.

Poche de pauvreté : groupe d'îlots de 200 m qui se touchent, chacun avec au moins 30 % de ménages
pauvres, totalisant au moins 400 ménages. Définition de travail, proche dans l'esprit des quartiers
prioritaires (concentration de bas revenus sur un territoire d'au moins 1 000 habitants).
Indices par agglomération (aire d'attraction) :
  - dissimilarité : part des ménages pauvres qui devraient changer d'îlot pour une répartition égale ;
  - isolement : part de ménages pauvres dans l'îlot d'un ménage pauvre moyen ;
  - part des ménages pauvres vivant dans une poche.
Sorties : donnees/ilots_poches.parquet, donnees/poches.parquet, donnees/agglomerations.csv
"""
from pathlib import Path
import numpy as np, pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ICI = Path(__file__).resolve().parent
s = pd.read_parquet(ICI / 'donnees' / 'socle.parquet')
SEUIL, MENAGES_MIN = 0.30, 400
out = s[['N', 'E', 'x', 'y', 'aav', 'insee_com', 'nom_com']].copy(); poches = []; agg = []
for y in (15, 21):
    men, pauv = s[f'men_{y}'].fillna(0).to_numpy(), s[f'pauv_{y}'].fillna(0).clip(lower=0).to_numpy()
    pauv = np.minimum(pauv, men)
    pauvre = (men >= 5) & (pauv / np.maximum(men, 1e-9) >= SEUIL)
    idx = np.where(pauvre)[0]; pos = {(n, e): i for i, (n, e) in enumerate(zip(s.N.to_numpy()[idx], s.E.to_numpy()[idx]))}
    li, co = [], []
    for (n, e), i in pos.items():
        for dn in (-200, 0, 200):
            for de in (-200, 0, 200):
                j = pos.get((n + dn, e + de))
                if j is not None and j != i:
                    li.append(i); co.append(j)
    ncomp, lab = connected_components(coo_matrix((np.ones(len(li)), (li, co)), shape=(len(idx), len(idx))), directed=False)
    g = pd.DataFrame({'lab': lab, 'men': men[idx], 'pauv': pauv[idx], 'x': s.x.to_numpy()[idx], 'y': s.y.to_numpy()[idx], 'aav': s.aav.to_numpy()[idx], 'com': s.nom_com.to_numpy()[idx]})
    p = g.groupby('lab').agg(menages=('men', 'sum'), pauvres=('pauv', 'sum'), ilots=('men', 'size'), x=('x', 'mean'), y=('y', 'mean'),
                             aav=('aav', 'first'), commune=('com', lambda v: v.mode().iat[0] if v.notna().any() else None))
    p = p[p.menages >= MENAGES_MIN].copy(); p['annee'] = 2000 + y; p['taux'] = 100 * p.pauvres / p.menages
    garde = np.isin(lab, p.index)
    col = np.full(len(s), -1, dtype='int64'); col[idx[garde]] = lab[garde]
    out[f'poche_{y}'] = col
    poches.append(p.reset_index().rename(columns={'lab': 'poche'}))
    d = pd.DataFrame({'aav': s.aav.to_numpy(), 'men': men, 'pauv': pauv, 'poche': col >= 0}).dropna(subset=['aav'])
    d = d[d.men > 0]; d['non'] = d.men - d.pauv
    T = d.groupby('aav')[['men', 'pauv', 'non']].transform('sum')
    d['diss'] = (d.pauv / T.pauv - d.non / T.non).abs(); d['iso'] = (d.pauv / T.pauv) * (d.pauv / d.men); d['pp'] = d.pauv * d.poche
    a = d.groupby('aav').agg(menages=('men', 'sum'), pauvres=('pauv', 'sum'), dissimilarite=('diss', 'sum'), isolement=('iso', 'sum'), en_poche=('pp', 'sum'))
    a['dissimilarite'] *= 50; a['isolement'] *= 100; a['taux_pauvrete'] = 100 * a.pauvres / a.menages; a['part_pauvres_en_poche'] = 100 * a.en_poche / a.pauvres
    agg.append(a[['menages', 'taux_pauvrete', 'dissimilarite', 'isolement', 'part_pauvres_en_poche']].add_suffix(f'_{y}'))
    print(f'20{y} : {len(p)} poches, {p.menages.sum():,.0f} ménages dont {p.pauvres.sum():,.0f} pauvres ({100 * p.pauvres.sum() / pauv.sum():.1f} % des ménages pauvres du pays)')
out.to_parquet(ICI / 'donnees' / 'ilots_poches.parquet')
pd.concat(poches).to_parquet(ICI / 'donnees' / 'poches.parquet')
A = agg[0].join(agg[1]); A = A[A.menages_21 >= 50000].sort_values('menages_21', ascending=False)
for k in ('dissimilarite', 'isolement', 'part_pauvres_en_poche', 'taux_pauvrete'):
    A['evol_' + k] = A[k + '_21'] - A[k + '_15']
A.to_csv(ICI / 'donnees' / 'agglomerations.csv', encoding='utf-8-sig')
pd.set_option('display.width', 250)
print(A[['menages_21', 'taux_pauvrete_21', 'dissimilarite_15', 'dissimilarite_21', 'isolement_21', 'part_pauvres_en_poche_15', 'part_pauvres_en_poche_21']].head(15).round(1).to_string())
P = pd.concat(poches); print('\nplus grandes poches 2021 :'); print(P[P.annee == 2021].nlargest(8, 'menages')[['commune', 'menages', 'taux', 'ilots']].round(1).to_string(index=False))
