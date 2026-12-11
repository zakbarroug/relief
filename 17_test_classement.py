"""Pays test France — étape 17 : test du moteur de précédents réellement affiché par la fiche.

Même découpage que l'étape 4 (30 % des agglomérations mises de côté, par empreinte du code AAV), devenir des
opérations de test masqué. Pour chaque opération de test, on lance la sélection d'atlas_fr telle quelle :
bande de poids [p/2, 2p] (sinon les 60 plus proches en log poids), distance standardisée sur les 18 indicateurs
JUMEAU, puis les 20 plus proches (groupe élargi de la fiche) et les jumeaux (40 plus proches sous SEUIL_JUMEAU).
Le score d'une opération = part de fortes hausses parmi ses précédents. On compare au poids du programme seul.

    python 17_test_classement.py        → donnees/test_classement.csv
"""
import hashlib
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

sys.stdout.reconfigure(encoding='utf-8'); warnings.filterwarnings('ignore')
import atlas_fr as A

ICI = Path(__file__).resolve().parent
PROG = ['l_poids', 'part_plai', 'part_inter', 'part_collectif', 'l_logements']         # variables de programme du test de l'étape 4
O = A.donnees()['O'].dropna(subset=A.JUMEAU + PROG + ['ecart_d_pauvrete', 'forte_hausse']).reset_index(drop=True)
h = np.array([int(hashlib.sha256(str(a).encode()).hexdigest()[:8], 16) % 100 for a in O.aav]); te = h < 30
Tr, Te = O[~te].reset_index(drop=True), O[te].reset_index(drop=True)
fa, ft = Tr.forte_hausse.to_numpy().astype(float), Te.forte_hausse.to_numpy().astype(float); ea = Tr.ecart_d_pauvrete.to_numpy()
print(f'{len(Tr)} opérations pour apprendre, {len(Te)} dans des agglomérations mises de côté ; forte hausse dans {100 * ft.mean():.1f} % des cas')


def moteur(cles, bande_poids=True, seuil=None):
    """Scores du moteur de la fiche : moyenne de fortes hausses parmi les 20 plus proches (ou les jumeaux sous seuil)."""
    mu, sd = Tr[cles].mean(), Tr[cles].std(); Z = (Tr[cles] - mu) / sd; scores, tailles = [], []
    for _, r in Te.iterrows():
        b = Tr[(Tr.poids >= r.poids / 2) & (Tr.poids <= r.poids * 2)] if bande_poids else Tr
        if len(b) < 60:
            b = Tr.assign(e=(np.log(Tr.poids) - np.log(r.poids)).abs()).nsmallest(60, 'e')
        ec = (Z.loc[b.index] - (r[cles].astype(float) - mu) / sd).abs().astype(float); dist = np.sqrt((ec ** 2).sum(axis=1).astype(float))
        idx = dist.nsmallest(20).index if seuil is None else dist.nsmallest(40).index[ec.max(axis=1).loc[dist.nsmallest(40).index] <= seuil]
        tailles.append(len(idx)); scores.append(fa[idx].mean() + 1e-6 * ea[idx].mean() if len(idx) else np.nan)
    return np.array(scores), np.array(tailles)


def voisins(cles):
    sc = StandardScaler().fit(Tr[cles]); idx = NearestNeighbors(n_neighbors=20).fit(sc.transform(Tr[cles])).kneighbors(sc.transform(Te[cles]), return_distance=False)
    return fa[idx].mean(axis=1) + 1e-6 * ea[idx].mean(axis=1), np.full(len(Te), 20)


methodes = {
    'poids du programme seul': (Te.l_poids.to_numpy(), np.zeros(len(Te))),
    'étape 4 : 20 voisins sur profil + programme': voisins(A.SITE + PROG),
    'fiche : groupe élargi (bande de poids + 18 indicateurs, 20 plus proches)': moteur(A.JUMEAU),
    'fiche : jumeaux (40 plus proches sous le seuil)': moteur(A.JUMEAU, seuil=A.SEUIL_JUMEAU),
    'variante : profil seul dans la bande de poids': moteur(A.SITE),
    'variante : 18 indicateurs + programme': moteur(A.JUMEAU + PROG),
    'variante : 18 indicateurs + part PLAI et intermédiaire': moteur(A.JUMEAU + ['part_plai', 'part_inter']),
}
res = []
for nom, (s, n) in methodes.items():
    ok = ~np.isnan(s); q = np.quantile(s[ok], .75)
    res.append({'méthode': nom, 'auc': roc_auc_score(ft[ok], s[ok]), 'forte hausse parmi les 25 % les plus à risque': 100 * ft[ok][s[ok] >= q].mean(),
                'opérations couvertes (%)': 100 * ok.mean(), 'précédents par opération': n[ok].mean()})
R = pd.DataFrame(res)

# l'écart entre deux méthodes est-il dans le bruit ? rééchantillonnage apparié des opérations de test
rng = np.random.default_rng(0); ref = methodes['fiche : groupe élargi (bande de poids + 18 indicateurs, 20 plus proches)'][0]; ecarts = {}
for nom, (s, _) in methodes.items():
    if nom.startswith('fiche : groupe'):
        continue
    ok = ~np.isnan(s) & ~np.isnan(ref); d = []
    for _ in range(1000):
        i = rng.integers(0, ok.sum(), ok.sum()); y = ft[ok][i]
        if y.min() < y.max():
            d.append(roc_auc_score(y, s[ok][i]) - roc_auc_score(y, ref[ok][i]))
    ecarts[nom] = (np.mean(d), np.percentile(d, 2.5), np.percentile(d, 97.5))
R['écart d’AUC avec le groupe élargi'] = [f'{ecarts[n][0]:+.3f} [{ecarts[n][1]:+.3f} ; {ecarts[n][2]:+.3f}]' if n in ecarts else '' for n in R['méthode']]
R.to_csv(ICI / 'donnees' / 'test_classement.csv', index=False, encoding='utf-8-sig')
print(R.round(3).to_string(index=False))
print("\nLecture : le moteur affiché repère les fortes hausses à peu près comme le poids seul ; les précédents montrent des cas comparables, ils ne prédisent pas mieux que le poids.")
