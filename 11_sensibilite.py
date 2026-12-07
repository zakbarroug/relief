"""Pays test France — étape 11 : les conclusions tiennent-elles si on bouge les seuils ?

A. Définition d'une poche de pauvreté : seuil de 25, 30 ou 35 % de ménages pauvres par îlot, et taille
   minimale de 300, 400 ou 600 ménages. On regarde si l'alerte « proximité d'une poche » survit.
B. Seuil de « quartier pauvre » : 15, 20 ou 25 %. On regarde si la pente plus forte survit.
C. Seuil de « forte hausse » : 2, 3 ou 4 points. On regarde si le poids du programme discrimine toujours.
Sortie : donnees/sensibilite.csv
"""
from pathlib import Path
import sys
import numpy as np, pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ICI = Path(__file__).resolve().parent; D = ICI / 'donnees'; pd.set_option('display.width', 250)
s = pd.read_parquet(D / 'socle.parquet', columns=['N', 'E', 'x', 'y', 'aav', 'men_15', 'pauv_15', 'men_21', 'pauv_21'])
O = pd.read_parquet(D / 'operations_acces.parquet'); T = pd.read_parquet(D / 'temoins.parquet')
po, pt = O[['x', 'y']].to_numpy(), T[['x', 'y']].to_numpy()


def poches(annee, seuil, minimum):
    men = s[f'men_{annee}'].fillna(0).to_numpy(); pauv = np.minimum(s[f'pauv_{annee}'].fillna(0).clip(lower=0).to_numpy(), men)
    idx = np.where((men >= 5) & (pauv / np.maximum(men, 1e-9) >= seuil))[0]
    pos = {(n, e): i for i, (n, e) in enumerate(zip(s.N.to_numpy()[idx], s.E.to_numpy()[idx]))}; li, co = [], []
    for (n, e), i in pos.items():
        for dn in (-200, 0, 200):
            for de in (-200, 0, 200):
                j = pos.get((n + dn, e + de))
                if j is not None and j != i:
                    li.append(i); co.append(j)
    _, lab = connected_components(coo_matrix((np.ones(len(li)), (li, co)), shape=(len(idx), len(idx))), directed=False)
    taille = pd.Series(men[idx]).groupby(lab).sum(); garde = np.isin(lab, taille.index[taille >= minimum])
    return idx[garde], int((taille >= minimum).sum()), float(100 * pauv[idx[garde]].sum() / pauv.sum())


rows = []
for seuil in (0.25, 0.30, 0.35):
    for minimum in (300, 400, 600):
        i15, n15, _ = poches(15, seuil, minimum); i21, n21, part21 = poches(21, seuil, minimum)
        a15, a21 = cKDTree(s[['x', 'y']].to_numpy()[i15]), cKDTree(s[['x', 'y']].to_numpy()[i21])
        d15, d21 = a15.query(po)[0], a21.query(po)[0]; t15, t21 = a15.query(pt)[0], a21.query(pt)[0]
        arrive = (d15 > 300) & (d21 <= 300); proche = (d15 > 300) & (d15 <= 1000); loin = d15 > 1000
        tem = (t15 > 300) & (t21 <= 300); tproche = (t15 > 300) & (t15 <= 1000)
        rows.append({'seuil de pauvreté': f'{seuil:.0%}', 'ménages minimum': minimum, 'poches 2015': n15, 'poches 2021': n21, 'part des pauvres en poche 2021': part21,
                     'opérations à 300 m–1 km': int(proche.sum()), 'rattrapées (300 m–1 km)': 100 * arrive[proche].mean(), 'rattrapées (> 1 km)': 100 * arrive[loin].mean(),
                     'témoins rattrapés (300 m–1 km)': 100 * tem[tproche].mean() if tproche.sum() else np.nan, 'témoins rattrapés (tous)': 100 * tem.mean()})
A = pd.DataFrame(rows); print('A. Définition d\'une poche :'); print(A.round(1).to_string(index=False))
print('\nB. Pente selon le seuil de « quartier pauvre » (points témoins, évolution de la pauvreté 2015 → 2021 dans 500 m) :')
B = []
for cut in (15, 20, 25):
    B.append({'seuil': f'{cut} %', 'quartiers au-dessus': T[T.pauvrete_15 > cut].d_pauvrete.mean(), 'quartiers en dessous': T[T.pauvrete_15 <= cut].d_pauvrete.mean(), 'n au-dessus': int((T.pauvrete_15 > cut).sum())})
B = pd.DataFrame(B); B['rapport'] = B['quartiers au-dessus'] / B['quartiers en dessous']; print(B.round(2).to_string(index=False))
print('\nC. Part d\'opérations en « forte hausse » selon le seuil retenu et le poids du programme :')
C = []
for cut in (2, 3, 4):
    f = O.ecart_d_pauvrete > cut
    C.append({'seuil': f'+{cut} points', 'poids < 2 %': 100 * f[O.poids < 2].mean(), 'poids 2–10 %': 100 * f[(O.poids >= 2) & (O.poids <= 10)].mean(), 'poids > 10 %': 100 * f[O.poids > 10].mean(), 'toutes': 100 * f.mean()})
C = pd.DataFrame(C); C['rapport lourd / léger'] = C['poids > 10 %'] / C['poids < 2 %']; print(C.round(1).to_string(index=False))
pd.concat({'poche': A, 'quartier pauvre': B, 'forte hausse': C}).to_csv(D / 'sensibilite.csv', encoding='utf-8-sig')
