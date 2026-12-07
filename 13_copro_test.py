"""Pays test France — étape 13 : les voisinages dominés par de grandes copropriétés anciennes se paupérisent-ils plus ?

Faute de signe de fragilité dans le registre ouvert, on teste la taille et l'âge. Lieux étudiés : les points
témoins de l'étape 3 (aucun logement social neuf à moins de 800 m de 2014 à 2020), pour ne pas mélanger avec
l'effet des programmes sociaux. Pour chacun : part des ménages logés dans une grande copropriété (100 logements
ou plus) construite de 1949 à 1974, dans les 500 m. Chaque lieu exposé est comparé à 5 lieux non exposés de même
profil en 2015 et de même taille d'agglomération.
Contrôle : même calcul avec les grandes copropriétés construites depuis 2001, qui ne devraient pas montrer le même effet.
Sortie : donnees/copro_test.csv
"""
from pathlib import Path
import sys
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ICI = Path(__file__).resolve().parent; D = ICI / 'donnees'; rng = np.random.default_rng(42); pd.set_option('display.width', 250)
T = pd.read_parquet(D / 'temoins.parquet'); c = pd.read_parquet(D / 'coproprietes.parquet', columns=['x', 'y', 'logements', 'periode'])
SITE = ['pauvrete_15', 'ecart_agglo_15', 'niveau_vie_relatif_15', 'social_15', 'collectif_15', 'proprietaires_15', 'seuls_15',
        'familles_nombreuses_15', 'monoparentaux_15', 'jeunes_15', 'ages_15', 'l_menages', 'l_agglo', 'l_poche']
T['l_menages'] = np.log(T.menages); T['l_agglo'] = np.log(T.agglo_menages); T['l_poche'] = np.log1p(T.dist_poche_15)
T['classe'] = pd.cut(T.agglo_menages, [0, 50e3, 200e3, 1e6, 1e9], labels=False)
T = T.dropna(subset=SITE + ['d_pauvrete', 'd_decrochage']).reset_index(drop=True)
T['poche_arrive'] = (T.dist_poche_15 > 300) & (T.dist_poche_21 <= 300)
pts = T[['x', 'y']].to_numpy()

def part(masque):
    g = c[masque]; arbre = cKDTree(g[['x', 'y']].to_numpy()); lg = g.logements.to_numpy()
    return np.array([lg[v].sum() for v in arbre.query_ball_point(pts, 500)]) / T.menages.to_numpy() * 100

grande = c.logements >= 100
T['anciennes'] = part(grande & c.periode.isin(['DE_1949_A_1960', 'DE_1961_A_1974']))
T['recentes'] = part(grande & c.periode.isin(['DE_2001_A_2010', 'A_COMPTER_DE_2011']))
T['toutes'] = part(c.logements > 0)
print(f'{len(T):,} lieux sans logement social neuf ; {100 * (T.anciennes > 0).mean():.1f} % ont une grande copropriété de 1949-1974 dans les 500 m ; {100 * (T.anciennes >= 30).mean():.1f} % en sont dominés (30 % des ménages ou plus)')
print(f'part des ménages en copropriété dans 500 m (toutes copropriétés) : médiane {T.toutes.median():.0f} %')

def comparer(col, seuils, noms):
    rows = []; non = T[T[col] == 0]
    for (lo, hi), nom in zip(seuils, noms):
        e = T[(T[col] > lo) & (T[col] <= hi)]; d = {k: [] for k in ('d_pauvrete', 'd_decrochage')}; pa, pc, n = [], [], 0
        for k_, g in e.groupby('classe'):
            t = non[non.classe == k_]
            if len(t) < 50:
                continue
            sc = StandardScaler().fit(pd.concat([g[SITE], t[SITE]]))
            idx = NearestNeighbors(n_neighbors=5).fit(sc.transform(t[SITE])).kneighbors(sc.transform(g[SITE]), return_distance=False)
            for k in d:
                d[k] += list(g[k].to_numpy() - t[k].to_numpy()[idx].mean(axis=1))
            pa += list(g.poche_arrive.to_numpy()); pc += list(t.poche_arrive.to_numpy()[idx].mean(axis=1)); n += len(g)
        v = np.array(d['d_pauvrete']); boot = [rng.choice(v, len(v)).mean() for _ in range(1000)]
        rows.append({'exposition': nom, 'lieux': n, 'pauvreté 2015 (%)': e.pauvrete_15.mean(), 'écart de pauvreté 2015→2021': v.mean(), 'bas': np.percentile(boot, 2.5), 'haut': np.percentile(boot, 97.5),
                     'écart de décrochage': np.mean(d['d_decrochage']), 'rattrapés par une poche (%)': 100 * np.mean(pa), 'témoins rattrapés (%)': 100 * np.mean(pc)})
    return pd.DataFrame(rows)

seuils = [(0, 10), (10, 30), (30, 1000)]; noms = ['moins de 10 % des ménages', '10 à 30 %', '30 % ou plus']
A = comparer('anciennes', seuils, noms); B = comparer('recentes', seuils, noms)
print('\nGrandes copropriétés de 1949-1974, par rapport à des lieux de même profil sans grande copropriété ancienne :'); print(A.round(2).to_string(index=False))
print('\nContrôle — grandes copropriétés construites depuis 2001 :'); print(B.round(2).to_string(index=False))
pd.concat({'1949-1974': A, 'depuis 2001': B}).to_csv(D / 'copro_test.csv', encoding='utf-8-sig')
brut = T.groupby(pd.cut(T.anciennes, [-1, 0, 10, 30, 1000], labels=['aucune', '< 10 %', '10–30 %', '≥ 30 %']), observed=True).agg(n=('d_pauvrete', 'size'), pauvrete_2015=('pauvrete_15', 'mean'), evolution=('d_pauvrete', 'mean'))
print('\nPour mémoire, sans appariement (évolution brute de la pauvreté) :'); print(brut.round(2).to_string())
