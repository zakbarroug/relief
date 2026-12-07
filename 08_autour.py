"""Pays test France — étape 8 (axe 1) : pourquoi, à empreinte égale, une opération tourne bien ou mal ?

Hypothèse testée : ce qui s'est construit autour en même temps. On mesure, dans les 500 m, la croissance
des ménages hors logement social entre 2015 et 2021 (logements privés neufs ou réoccupés), rapportée aux
ménages de 2015. Une opération est dite « accompagnée » si ces ménages ont augmenté d'au moins 5 %.
Limite : la part de logement social de Filosofi vient de sources fiscales, à lire avec prudence.
Sorties : donnees/operations_autour.parquet, donnees/autour.csv
"""
from pathlib import Path
import numpy as np, pandas as pd
from scipy.spatial import cKDTree

ICI = Path(__file__).resolve().parent; rng = np.random.default_rng(42); pd.set_option('display.width', 260)
O = pd.read_parquet(ICI / 'donnees' / 'operations_predispositions.parquet'); T = pd.read_parquet(ICI / 'donnees' / 'temoins.parquet')
s = pd.read_parquet(ICI / 'donnees' / 'socle.parquet', columns=['x', 'y', 'men_15', 'logsoc_15', 'men_21', 'logsoc_21', 'prop_15', 'prop_21'])
arbre = cKDTree(s[['x', 'y']].to_numpy()); M = s[['men_15', 'logsoc_15', 'men_21', 'logsoc_21', 'prop_15', 'prop_21']].fillna(0).to_numpy()
def autour(d):
    som = np.array([M[v].sum(axis=0) for v in arbre.query_ball_point(d[['x', 'y']].to_numpy(), 500)])
    d['d_prive'] = 100 * ((som[:, 2] - som[:, 3]) - (som[:, 0] - som[:, 1])) / som[:, 0]
    d['d_proprietaires'] = 100 * (som[:, 5] - som[:, 4]) / som[:, 0]
    d['d_social'] = 100 * (som[:, 3] - som[:, 1]) / som[:, 0]
autour(O); autour(T)
O['contexte'] = pd.cut(O.d_prive, [-1e9, -2, 5, 15, 1e9], labels=['le privé recule (< −2 %)', 'stable (−2 à +5 %)', 'accompagnée (+5 à +15 %)', 'forte construction privée (> +15 %)'])
O.to_parquet(ICI / 'donnees' / 'operations_autour.parquet')
print(f'croissance des ménages hors logement social dans 500 m, 2015→2021 : opérations {O.d_prive.median():+.1f} % (médiane), témoins {T.d_prive.median():+.1f} %')
def ligne(nom, g):
    v = g.ecart_d_pauvrete.to_numpy(); boot = [rng.choice(v, len(v)).mean() for _ in range(500)]
    return {'groupe': nom, 'n': len(g), 'poids médian': g.poids.median(), 'écart de pauvreté': v.mean(), 'bas': np.percentile(boot, 2.5), 'haut': np.percentile(boot, 97.5),
            'forte hausse (%)': 100 * g.forte_hausse.mean(), 'évolution meilleure que les témoins (%)': 100 * (g.ecart_d_pauvrete < 0).mean(), 'une poche atteint le site (%)': 100 * g.poche_arrive.mean()}
rows = [ligne(str(k), g) for k, g in O.groupby('contexte', observed=True)]
for nom, m in [('programmes lourds (> 10 %)', O.poids > 10), ('quartier pauvre (> 20 %)', O.pauvrete_15 > 20), ('à moins de 1 km d\'une poche', O.dist_poche_15 <= 1000)]:
    for k, g in O[m].groupby(O.d_prive >= 5):
        rows.append(ligne(f"{nom} — {'accompagnée' if k else 'seule'}", g))
R = pd.DataFrame(rows); R.to_csv(ICI / 'donnees' / 'autour.csv', index=False, encoding='utf-8-sig'); print(R.round(2).to_string(index=False))
X = pd.DataFrame({'constante': 1.0, 'ménages hors social (+10 %)': O.d_prive.clip(-20, 60) / 10, 'poids du programme (×2)': np.log2(O.poids), 'part d\'intermédiaire (+10 pts)': O.part_inter / 10,
                  'pauvreté du quartier (+10 pts)': O.pauvrete_15 / 10, 'logement social du quartier (+10 pts)': O.social_15 / 10, 'à moins de 1 km d\'une poche': (O.dist_poche_15 <= 1000).astype(float)})
ok = X.notna().all(axis=1).to_numpy() & O.ecart_d_pauvrete.notna().to_numpy(); Xm, ym = X.to_numpy()[ok], O.ecart_d_pauvrete.to_numpy()[ok]
b = np.linalg.lstsq(Xm, ym, rcond=None)[0]; u = ym - Xm @ b; XtX = np.linalg.inv(Xm.T @ Xm); V = XtX @ (Xm.T * u ** 2) @ Xm @ XtX
print('\nToutes choses égales (écart de pauvreté vs témoins, points) :'); print(pd.DataFrame({'effet': b, 't': b / np.sqrt(np.diag(V))}, index=X.columns).round(2).to_string())
