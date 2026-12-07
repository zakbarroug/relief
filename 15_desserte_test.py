"""Pays test France — étape 15 : la desserte change-t-elle la suite d'une opération ?

Avec les arrêts complets de l'étape 14 (OpenStreetMap + fichier national), on compare les 4 507 opérations de référence
selon leur desserte : nombre d'arrêts de bus dans 500 m, tramway ou métro à moins de 800 m, gare à moins de 1 km.
Résultat de décembre 2026 : 2,7 % des opérations n'ont aucun arrêt dans 500 m (l'ancien fichier en annonçait 13,7 %,
faute de connaître les réseaux de Lyon, Toulon, Annecy, Le Mans…). À poids, pauvreté de départ et taille d'agglomération
égaux, la proximité d'un tramway, d'un métro ou d'une gare va avec −2,4 ± 2,3 points de fortes hausses : un léger mieux,
à la limite de ce que la mesure distingue. Le nombre d'arrêts de bus ne change rien (+1,6 ± 3,3).
C'est pourquoi la fiche décrit les transports sans en faire un contrôle.
Sortie : donnees/desserte_test.csv
"""
import sys
import numpy as np, pandas as pd
import atlas_fr as A

sys.stdout.reconfigure(encoding='utf-8')
d = A.donnees(); O = d['O'].copy(); tr = d['transports']; xy = O[['x', 'y']].to_numpy()
O['bus'] = [len(v) for v in tr['bus'][1].query_ball_point(xy, 500)]
O['tous'] = O.bus + sum(np.array([len(v) for v in tr[m][1].query_ball_point(xy, 500)]) for m in tr if m != 'bus')
O['d_lourd'] = np.min([tr[m][1].query(xy)[0] for m in ('tram', 'metro', 'funi')], axis=0); O['d_gare'] = tr['train'][1].query(xy)[0]
O['lourd'] = ((O.d_lourd <= 800) | (O.d_gare <= 1000)).astype(float); O['peu'] = (O.bus <= 2).astype(float); O['lp'] = np.log2(O.poids); O['p15'] = O.pauvrete_15 / 10
print(f"Sans aucun arrêt dans 500 m : {100 * (O.tous == 0).mean():.1f} % des opérations (ancien fichier : {100 * (O.arrets_500m == 0).mean():.1f} %)")
print(f"Tramway ou métro à moins de 800 m : {100 * (O.d_lourd <= 800).mean():.1f} % ; gare à moins de 1 km : {100 * (O.d_gare <= 1000).mean():.1f} %")


def effet(g, y, variables):
    """Moindres carrés avec erreurs robustes : coefficient et marge à 95 % de chaque variable."""
    X = np.c_[np.ones(len(g)), *[g[v].to_numpy(float) for v in variables]]; b = np.linalg.lstsq(X, y, rcond=None)[0]; res = y - X @ b
    inv = np.linalg.inv(X.T @ X); se = np.sqrt(np.diag(inv @ (X.T * res ** 2) @ X @ inv)); return {v: (b[i + 1], 1.96 * se[i + 1]) for i, v in enumerate(variables)}


lignes = []
for a, b in ((0, 1000), (0, 2), (2, 5), (5, 10), (10, 1000)):
    g = O[(O.poids > a) & (O.poids <= b)]; variables = ['lp', 'p15', 'l_agglo', 'peu', 'lourd']
    fh, ec = effet(g, 100 * g.forte_hausse.to_numpy(float), variables), effet(g, g.ecart_d_pauvrete.to_numpy(float), variables)
    for v, nom in (('lourd', 'tramway, métro ou gare proche'), ('peu', 'deux arrêts de bus ou moins dans 500 m')):
        lignes.append({'poids (%)': 'tous' if b - a > 500 and a == 0 else f'{a} à {b}' if b < 1000 else f'plus de {a}', 'opérations': len(g), 'situation': nom, 'part des opérations (%)': 100 * g[v].mean(),
                       'fortes hausses (points)': fh[v][0], 'marge': fh[v][1], 'écart moyen (points)': ec[v][0], 'marge écart': ec[v][1]})
R = pd.DataFrame(lignes); R.to_csv(A.D / 'desserte_test.csv', index=False, encoding='utf-8-sig'); print(R.round(2).to_string(index=False))
