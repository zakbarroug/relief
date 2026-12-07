"""Pays test France — étape 10 (axe 5) : accès à l'emploi et aux transports.

Emplois : recensement 2021, emplois au lieu de travail par commune (Insee), placés au centre habité de la
commune ; on compte les emplois dans 5 km et 10 km du site. Mesure grossière : pas de temps de trajet.
Transports : arrêts recensés par le Point d'accès national (transport.data.gouv.fr, état 2021) dans 500 m.
Sorties : donnees/emplois_communes.parquet, donnees/arrets.parquet, donnees/emploi_transport.csv,
          donnees/operations_acces.parquet
"""
from pathlib import Path
import zipfile
import numpy as np, pandas as pd, pyogrio
from pyproj import Transformer
from scipy.spatial import cKDTree

ICI = Path(__file__).resolve().parent; D = ICI / 'donnees'; pd.set_option('display.width', 260); rng = np.random.default_rng(42)
if not (D / 'emplois_communes.parquet').exists():
    z = zipfile.ZipFile(D / 'emploi2021.zip'); e = pd.read_csv(z.open(z.namelist()[0]), sep=';', dtype={'CODGEO': str}, usecols=['NIVGEO', 'CODGEO', 'NB'])
    e = e.groupby('CODGEO').NB.sum().rename('emplois')
    s = pd.read_parquet(D / 'socle.parquet', columns=['x', 'y', 'insee_com', 'men_21']).dropna(subset=['insee_com'])
    s['w'] = s.men_21.fillna(0) + 0.01
    c = s.assign(wx=s.x * s.w, wy=s.y * s.w).groupby('insee_com')[['wx', 'wy', 'w']].sum()
    c = pd.DataFrame({'x': c.wx / c.w, 'y': c.wy / c.w, 'menages': c.w}).join(e, how='inner')
    c.to_parquet(D / 'emplois_communes.parquet')
    print(f'emplois : {len(c)} communes rattachées, {c.emplois.sum():,.0f} emplois sur {e.sum():,.0f} dans le fichier')
if not (D / 'arrets.parquet').exists():
    a = pyogrio.read_dataframe(D / 'arrets.gpkg', columns=['id'], where="route_id IS NULL")
    a = a[a.geometry.geom_type == 'Point']
    x, y = Transformer.from_crs(4326, 3035, always_xy=True).transform(a.geometry.x.values, a.geometry.y.values)
    a = pd.DataFrame({'x': x, 'y': y}).round(0).drop_duplicates()
    a = a[np.isfinite(a.x) & np.isfinite(a.y)]; a.to_parquet(D / 'arrets.parquet'); print(f'arrêts : {len(a):,} points distincts')
c = pd.read_parquet(D / 'emplois_communes.parquet'); a = pd.read_parquet(D / 'arrets.parquet')
tc, ta = cKDTree(c[['x', 'y']].to_numpy()), cKDTree(a[['x', 'y']].to_numpy()); emp, men = c.emplois.to_numpy(), c.menages.to_numpy()
def acces(d):
    pts = d[['x', 'y']].to_numpy()
    for km in (5, 10):
        v = tc.query_ball_point(pts, km * 1000)
        d[f'emplois_{km}km'] = [emp[i].sum() for i in v]
        d[f'emplois_par_menage_{km}km'] = [emp[i].sum() / max(men[i].sum(), 1) for i in v]
    d['arrets_500m'] = [len(v) for v in ta.query_ball_point(pts, 500)]
O = pd.read_parquet(D / 'operations_autour.parquet'); T = pd.read_parquet(D / 'temoins.parquet'); acces(O); acces(T)
O.to_parquet(D / 'operations_acces.parquet')
print('opérations : emplois dans 10 km (médiane) %.0f ; arrêts dans 500 m (médiane) %.0f ; sans aucun arrêt %.0f %%' % (O.emplois_10km.median(), O.arrets_500m.median(), 100 * (O.arrets_500m == 0).mean()))
print('témoins    : emplois dans 10 km (médiane) %.0f ; arrêts dans 500 m (médiane) %.0f ; sans aucun arrêt %.0f %%' % (T.emplois_10km.median(), T.arrets_500m.median(), 100 * (T.arrets_500m == 0).mean()))
O['emploi'] = pd.qcut(O.emplois_par_menage_10km, 3, labels=['peu d\'emplois autour', 'moyen', 'beaucoup d\'emplois autour'])
O['desserte'] = pd.cut(O.arrets_500m, [-1, 0, 5, 1e6], labels=['aucun arrêt', '1 à 5 arrêts', 'plus de 5 arrêts'])
rows = []
for col in ('emploi', 'desserte'):
    for k, g in O.groupby(col, observed=True):
        v = g.ecart_d_pauvrete.to_numpy(); boot = [rng.choice(v, len(v)).mean() for _ in range(500)]
        rows.append({'groupe': str(k), 'n': len(g), 'écart de pauvreté': v.mean(), 'bas': np.percentile(boot, 2.5), 'haut': np.percentile(boot, 97.5), 'forte hausse (%)': 100 * g.forte_hausse.mean(),
                     'entourage': g.entourage.mean(), 'une poche atteint le site (%)': 100 * g.poche_arrive.mean(), 'poids médian': g.poids.median(), 'pauvreté du quartier': g.pauvrete_15.mean()})
R = pd.DataFrame(rows); R.to_csv(D / 'emploi_transport.csv', index=False, encoding='utf-8-sig'); print(R.round(2).to_string(index=False))
X = pd.DataFrame({'constante': 1.0, 'emplois par ménage dans 10 km (×2)': np.log2(O.emplois_par_menage_10km.clip(lower=0.05)), 'aucun arrêt dans 500 m': (O.arrets_500m == 0).astype(float),
                  'plus de 5 arrêts': (O.arrets_500m > 5).astype(float), 'poids du programme (×2)': np.log2(O.poids), 'pauvreté du quartier (+10 pts)': O.pauvrete_15 / 10,
                  'part d\'intermédiaire (+10 pts)': O.part_inter / 10, 'taille de l\'agglomération (×10)': np.log10(O.agglo_menages)})
for cible, nom in (('ecart_d_pauvrete', 'écart de pauvreté dans 500 m'), ('entourage', 'entourage')):
    ok = X.notna().all(axis=1).to_numpy() & O[cible].notna().to_numpy(); Xm, ym = X.to_numpy()[ok], O[cible].to_numpy()[ok]
    b = np.linalg.lstsq(Xm, ym, rcond=None)[0]; u = ym - Xm @ b; XtX = np.linalg.inv(Xm.T @ Xm); V = XtX @ (Xm.T * u ** 2) @ Xm @ XtX
    print(f'\nToutes choses égales — {nom} :'); print(pd.DataFrame({'effet': b, 't': b / np.sqrt(np.diag(V))}, index=X.columns).round(2).to_string())
