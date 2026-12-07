"""Pays test France — étape 4 : rapprochement avec des témoins, puis test de la méthode.

A. Chaque opération est comparée à 5 points témoins de profil voisin en 2015 (même taille d'agglomération).
B. Test : sur des agglomérations mises de côté, peut-on dire à l'avance quelles opérations seront suivies
   d'une forte hausse de pauvreté (plus de 3 points de plus que leurs témoins) ?
Sorties : donnees/operations_ecarts.parquet, donnees/effets.csv, donnees/test_methode.csv
"""
from pathlib import Path
import hashlib
import numpy as np, pandas as pd
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import RidgeCV, LogisticRegressionCV
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

ICI = Path(__file__).resolve().parent
O = pd.read_parquet(ICI / 'donnees' / 'operations.parquet'); T = pd.read_parquet(ICI / 'donnees' / 'temoins.parquet')
rng = np.random.default_rng(42); pd.set_option('display.width', 250)
SITE = ['pauvrete_15', 'ecart_agglo_15', 'niveau_vie_relatif_15', 'social_15', 'collectif_15', 'proprietaires_15', 'seuls_15',
        'familles_nombreuses_15', 'monoparentaux_15', 'jeunes_15', 'ages_15', 'l_menages', 'l_agglo', 'l_poche']
PROG = ['l_poids', 'part_plai', 'part_inter', 'part_collectif', 'l_logements']
for d in (O, T):
    d['l_menages'] = np.log(d.menages); d['l_agglo'] = np.log(d.agglo_menages); d['l_poche'] = np.log1p(d.dist_poche_15)
    d['classe_agglo'] = pd.cut(d.agglo_menages, [0, 50e3, 200e3, 1e6, 1e9], labels=False)
O['l_poids'] = np.log(O.poids); O['l_logements'] = np.log(O.logements)
O = O.dropna(subset=SITE + PROG + ['d_pauvrete', 'd_decrochage']).copy(); T = T.dropna(subset=SITE + ['d_pauvrete', 'd_decrochage']).copy()
CIBLES = ['d_pauvrete', 'd_decrochage', 'd_pauvrete_couronne', 'd_menages']
for c in CIBLES:
    O['ecart_' + c] = np.nan
O['temoins_pauvrete_15'] = np.nan
for k, g in O.groupby('classe_agglo'):
    t = T[T.classe_agglo == k]; sc = StandardScaler().fit(pd.concat([g[SITE], t[SITE]]))
    idx = NearestNeighbors(n_neighbors=5).fit(sc.transform(t[SITE])).kneighbors(sc.transform(g[SITE]), return_distance=False)
    for c in CIBLES:
        O.loc[g.index, 'ecart_' + c] = g[c].to_numpy() - np.nanmean(t[c].to_numpy()[idx], axis=1)
    O.loc[g.index, 'temoins_pauvrete_15'] = t.pauvrete_15.to_numpy()[idx].mean(axis=1)
O['poche_arrive'] = (O.dist_poche_15 > 300) & (O.dist_poche_21 <= 300)
O['forte_hausse'] = O.ecart_d_pauvrete > 3
O.to_parquet(ICI / 'donnees' / 'operations_ecarts.parquet')
print(f'{len(O)} opérations ; pauvreté 2015 : {O.pauvrete_15.mean():.1f} % (opérations) / {O.temoins_pauvrete_15.mean():.1f} % (témoins appariés)')

def ligne(nom, g):
    v = g.ecart_d_pauvrete.to_numpy(); boot = [rng.choice(v, len(v)).mean() for _ in range(500)]
    return dict(groupe=nom, n=len(g), ecart_pauvrete=v.mean(), bas=np.percentile(boot, 2.5), haut=np.percentile(boot, 97.5), ecart_decrochage=g.ecart_d_decrochage.mean(),
                ecart_couronne=g.ecart_d_pauvrete_couronne.mean(), forte_hausse_pct=100 * g.forte_hausse.mean(), poche_arrive_pct=100 * g.poche_arrive.mean())
rows = [ligne('toutes', O)]
O['dose'] = pd.cut(O.poids, [0, 2, 5, 10, 20, 1e4], labels=['< 2 %', '2–5 %', '5–10 %', '10–20 %', '> 20 %'])
rows += [ligne('poids ' + str(k), g) for k, g in O.groupby('dose', observed=True)]
rows += [ligne('dans ou à moins de 300 m d\'une poche en 2015', O[O.dist_poche_15 <= 300]), ligne('entre 300 m et 1 km d\'une poche', O[(O.dist_poche_15 > 300) & (O.dist_poche_15 <= 1000)]),
         ligne('à plus de 1 km de toute poche', O[O.dist_poche_15 > 1000]),
         ligne('quartier déjà > 40 % de logement social', O[O.social_15 > 40]), ligne('quartier < 10 % de logement social', O[O.social_15 < 10]),
         ligne('sans logement intermédiaire', O[O.part_inter == 0]), ligne('≥ 30 % de logement intermédiaire', O[O.part_inter >= 30]),
         ligne('poids > 10 % et sans intermédiaire', O[(O.poids > 10) & (O.part_inter == 0)]), ligne('poids > 10 % et ≥ 30 % d\'intermédiaire', O[(O.poids > 10) & (O.part_inter >= 30)])]
E_ = pd.DataFrame(rows); E_.to_csv(ICI / 'donnees' / 'effets.csv', index=False, encoding='utf-8-sig')
print('\nA. Écarts 2015 → 2021 par rapport aux témoins (points de pauvreté, rayon de 500 m) :'); print(E_.round(2).to_string(index=False))
Tm = T.sample(20000, random_state=1); print('\nrepère, points témoins : poche arrivée à moins de 300 m dans %.1f %% des cas' % (100 * ((Tm.dist_poche_15 > 300) & (Tm.dist_poche_21 <= 300)).mean()))

# ------------------------------------------------------------------ B. test sur des agglomérations mises de côté
h = np.array([int(hashlib.sha256(str(a).encode()).hexdigest()[:8], 16) % 100 for a in O.aav]); te = h < 30
X = O[SITE + PROG]; sc = StandardScaler().fit(X[~te]); Xa, Xt = sc.transform(X[~te]), sc.transform(X[te])
y = O.ecart_d_pauvrete.to_numpy(); ya, yt = y[~te], y[te]; fa, ft = O.forte_hausse.to_numpy()[~te], O.forte_hausse.to_numpy()[te]
print(f'\nB. Test : {(~te).sum()} opérations pour apprendre, {te.sum()} dans des agglomérations mises de côté ; forte hausse dans {100 * ft.mean():.1f} % des cas')
res = []
def noter(nom, score, pred=None):
    r = dict(methode=nom)
    if pred is not None:
        r['erreur_moyenne'] = np.abs(pred - yt).mean(); r['r2'] = 1 - ((pred - yt) ** 2).sum() / ((yt - ya.mean()) ** 2).sum()
    r['auc'] = roc_auc_score(ft, score)
    for q, lab in ((0.9, '10 % les plus à risque'), (0.75, '25 % les plus à risque')):
        r['forte hausse parmi les ' + lab] = 100 * ft[score >= np.quantile(score, q)].mean()
    res.append(r)
noter('aucune information (moyenne)', rng.random(te.sum()), np.full(te.sum(), ya.mean()))
noter('poids du programme seul', O.l_poids.to_numpy()[te])
idx = NearestNeighbors(n_neighbors=20).fit(Xa).kneighbors(Xt, return_distance=False)
noter('20 opérations les plus ressemblantes (rapprochement)', fa[idx].mean(axis=1) + 1e-6 * ya[idx].mean(axis=1), ya[idx].mean(axis=1))
m = RidgeCV(alphas=np.logspace(-2, 3, 11)).fit(Xa, ya); noter('régression sur le profil et le programme', m.predict(Xt), m.predict(Xt))
g = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, random_state=0).fit(Xa, fa); noter('modèle appris (repère du plafond)', g.predict_proba(Xt)[:, 1])
R = pd.DataFrame(res); R.to_csv(ICI / 'donnees' / 'test_methode.csv', index=False, encoding='utf-8-sig'); print(R.round(2).to_string(index=False))
print('\npoids de chaque variable dans la régression (écart de pauvreté par écart-type) :'); print(pd.Series(m.coef_, index=SITE + PROG).sort_values(key=abs, ascending=False).round(2).head(10).to_string())
