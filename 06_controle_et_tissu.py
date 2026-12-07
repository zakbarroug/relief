"""Pays test France — étape 6.

A. Le programme s'appauvrit-il plus vite dans un quartier fragile, une fois retirée la dérive propre à ce
   type de quartier ? Évolution 2019 → 2021 des îlots du programme (opérations 2016-2017) moins celle de
   5 points témoins de même profil de quartier en 2015.
B. Avant / après sur le tissu urbain : types d'équipements présents dans la commune en 2015, 2020 et 2025
   (Insee, série harmonisée ; le fichier indique la présence de chaque type, pas le nombre d'équipements). Communes de 300 à 20 000 ménages où les opérations pèsent au moins 2 % des ménages,
   comparées à des communes semblables sans opération.
Sorties : donnees/controle_programme.csv, donnees/tissu_urbain.csv
"""
from pathlib import Path
import zipfile
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

ICI = Path(__file__).resolve().parent; rng = np.random.default_rng(42); pd.set_option('display.width', 260)
O = pd.read_parquet(ICI / 'donnees' / 'operations_predispositions.parquet'); T = pd.read_parquet(ICI / 'donnees' / 'temoins.parquet')
SITE = ['pauvrete_15', 'ecart_agglo_15', 'niveau_vie_relatif_15', 'social_15', 'collectif_15', 'proprietaires_15', 'seuls_15',
        'familles_nombreuses_15', 'monoparentaux_15', 'jeunes_15', 'ages_15', 'l_menages', 'l_agglo', 'l_poche']
T['l_menages'] = np.log(T.menages); T['l_agglo'] = np.log(T.agglo_menages); T['l_poche'] = np.log1p(T.dist_poche_15)
T['classe_agglo'] = pd.cut(T.agglo_menages, [0, 50e3, 200e3, 1e6, 1e9], labels=False); T = T.dropna(subset=SITE + ['pauvrete_19', 'pauvrete_21'])
T['d1921'] = T.pauvrete_21 - T.pauvrete_19
O['temoins_d1921'] = np.nan
for k, g in O.groupby('classe_agglo'):
    t = T[T.classe_agglo == k]; sc = StandardScaler().fit(pd.concat([g[SITE], t[SITE]]))
    idx = NearestNeighbors(n_neighbors=5).fit(sc.transform(t[SITE])).kneighbors(sc.transform(g[SITE]), return_distance=False)
    O.loc[g.index, 'temoins_d1921'] = t.d1921.to_numpy()[idx].mean(axis=1)
O['prog_net'] = O.prog_d_1921 - O.temoins_d1921
R = O[(O.annee <= 2017) & (O.prog_men_19 >= 40) & O.prog_net.notna()].copy()
print(f'A. {len(R)} opérations de 2016-2017. Programme 2019→2021 : {R.prog_d_1921.mean():+.2f} pt ; quartiers témoins de même profil : {R.temoins_d1921.mean():+.2f} pt ; écart {R.prog_net.mean():+.2f} pt')
rows = []
for titre, col in [('Pauvreté du quartier avant', 'pauvrete_quartier'), ('Poches de pauvreté avant', 'situation_poche'), ('Logement social avant', 'social_quartier'), ('Vitalité du quartier', 'quartier')]:
    for k, g in R.groupby(col, observed=True):
        v = g.prog_net.to_numpy(); boot = [rng.choice(v, len(v)).mean() for _ in range(1000)]
        rows.append({'famille': titre, 'prédisposition': k, 'n': len(g), 'programme': g.prog_d_1921.mean(), 'témoins du même type de quartier': g.temoins_d1921.mean(),
                     'écart': v.mean(), 'bas': np.percentile(boot, 2.5), 'haut': np.percentile(boot, 97.5), 'pauvreté du programme en 2019': g.prog_pauvrete_19.mean()})
A = pd.DataFrame(rows); A.to_csv(ICI / 'donnees' / 'controle_programme.csv', index=False, encoding='utf-8-sig'); print(A.round(2).to_string(index=False))
X = pd.DataFrame({'constante': 1.0, 'quartier : pauvreté 2015 (+10 pts)': R.pauvrete_15 / 10, 'dans ou contre une poche': (R.dist_poche_15 <= 300).astype(float),
                  'à moins de 1 km d\'une poche': ((R.dist_poche_15 > 300) & (R.dist_poche_15 <= 1000)).astype(float), 'quartier : logement social (+10 pts)': R.social_15 / 10,
                  'quartier dortoir': R.quartier.str.startswith('dortoir').astype(float), 'quartier vivant': R.quartier.str.startswith('vivant').astype(float),
                  'programme : pauvreté 2019 (+10 pts)': R.prog_pauvrete_19 / 10, 'poids du programme (×2)': np.log2(R.poids), 'part d\'intermédiaire (+10 pts)': R.part_inter / 10, 'part de PLAI (+10 pts)': R.part_plai / 10})
ok = X.notna().all(axis=1).to_numpy(); Xm, ym = X.to_numpy()[ok], R.prog_net.to_numpy()[ok]
beta = np.linalg.lstsq(Xm, ym, rcond=None)[0]; u = ym - Xm @ beta; XtX = np.linalg.inv(Xm.T @ Xm); V = XtX @ (Xm.T * u ** 2) @ Xm @ XtX
print('\nToutes choses égales (écart du programme aux témoins, points en deux ans ; |t| > 2 = net) :')
print(pd.DataFrame({'effet': beta, 't': beta / np.sqrt(np.diag(V))}, index=X.columns).round(2).to_string())

# ------------------------------------------------------------------ B. tissu urbain par commune
s = pd.read_parquet(ICI / 'donnees' / 'socle.parquet', columns=['x', 'y', 'insee_com', 'aav', 'men_15', 'pauv_15', 'logsoc_15', 'men_21'])
O['insee_com'] = s.insee_com.to_numpy()[cKDTree(s[['x', 'y']].to_numpy()).query(O[['x', 'y']].to_numpy())[1]]
C = s.groupby('insee_com').agg(menages=('men_15', 'sum'), pauv=('pauv_15', 'sum'), social=('logsoc_15', 'sum'), menages_21=('men_21', 'sum'), aav=('aav', 'first'))
C['pauvrete'] = 100 * C.pauv / C.menages; C['social_pct'] = 100 * C.social / C.menages; C['logements_ops'] = O.groupby('insee_com').logements.sum().reindex(C.index).fillna(0)
C['poids'] = 100 * C.logements_ops / C.menages
z = zipfile.ZipFile(ICI / 'donnees' / 'bpe_evolution_com.zip')
b = pd.read_csv(z.open(z.namelist()[0]), sep=';', dtype={'GEO': str}, usecols=['TIME_PERIOD', 'GEO', 'FACILITY_TYPE', 'OBS_VALUE'])
b['dom'] = b.FACILITY_TYPE.str[0].map({'A': 'services', 'B': 'commerces', 'C': 'enseignement', 'D': 'sante', 'F': 'sport_culture'})
e = b.dropna(subset=['dom']).groupby(['GEO', 'TIME_PERIOD', 'dom']).OBS_VALUE.sum().unstack(['TIME_PERIOD', 'dom']).fillna(0)
e.columns = [f'{d}_{y}' for y, d in e.columns]
for y in (2015, 2020, 2025):
    e[f'tous_{y}'] = e[[c for c in e.columns if c.endswith(str(y)) and not c.startswith('tous')]].sum(axis=1)
C = C.join(e, how='inner'); C = C[(C.menages >= 300) & (C.menages <= 20000)].copy()
DOMS = ['tous', 'commerces', 'services', 'sante', 'enseignement', 'sport_culture']
for d in DOMS:
    C[f'niv_{d}'] = C[f'{d}_2015']                                   # nombre de types d'équipements présents
    for y in (2020, 2025):
        C[f'd_{d}_{y}'] = C[f'{d}_{y}'] - C[f'{d}_2015']                # types d'équipements gagnés ou perdus
C['d_menages'] = 100 * (C.menages_21 / C.menages - 1)
tr = C[C.poids >= 2]; ct = C[C.logements_ops == 0]
cov = ['pauvrete', 'social_pct', 'niv_tous', 'niv_commerces']; f = lambda d: np.c_[d[cov].to_numpy(), np.log(d.menages)]
sc = StandardScaler().fit(f(C)); idx = NearestNeighbors(n_neighbors=5).fit(sc.transform(f(ct))).kneighbors(sc.transform(f(tr)), return_distance=False)
print(f'\nB. {len(tr)} communes avec opérations (≥ 2 % des ménages), {len(ct)} communes témoins sans opération ; types présents en 2015 : {tr.niv_tous.mean():.1f} / {ct.niv_tous.to_numpy()[idx].mean():.1f}')
rows = []
cibles = [f'd_{d}_{y}' for d in DOMS for y in (2020, 2025)] + ['d_menages']
for c in cibles:
    d = tr[c].to_numpy() - ct[c].to_numpy()[idx].mean(axis=1); boot = [rng.choice(d, len(d)).mean() for _ in range(1000)]
    rows.append({'indicateur': c, 'communes avec opérations': tr[c].mean(), 'témoins': ct[c].to_numpy()[idx].mean(), 'écart': d.mean(), 'bas': np.percentile(boot, 2.5), 'haut': np.percentile(boot, 97.5)})
B = pd.DataFrame(rows); B.to_csv(ICI / 'donnees' / 'tissu_urbain.csv', index=False, encoding='utf-8-sig'); print(B.round(2).to_string(index=False))
d = tr.d_tous_2025.to_numpy() - ct.d_tous_2025.to_numpy()[idx].mean(axis=1)
print('\npart des communes avec opérations qui gagnent nettement plus d\'équipements que leurs témoins (> +10 pour 1 000 ménages) : %.0f %% ; nettement moins (< −10) : %.0f %%' % (100 * (d > 10).mean(), 100 * (d < -10).mean()))
