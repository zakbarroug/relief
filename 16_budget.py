"""Étape 16 — données du volet « loyers, taux d'effort et reste à vivre ».

Lit les fichiers publics rangés dans donnees/brut (un dossier par source) et écrit :
  donnees/budget_communes.parquet  zone de loyer (I/II/III et A bis/A/B1/B2/C), loyer de marché, revenus de la commune
  donnees/budget_iris.parquet      déciles de niveau de vie par quartier Insee (IRIS)
Les barèmes (aide au logement, hypothèses) sont dans donnees/budget_2026.json, écrit à la main avec ses sources.

Usage : python -I 16_budget.py
"""
from pathlib import Path
import sys
import pandas as pd
import pyarrow.parquet as pq

sys.stdout.reconfigure(encoding='utf-8')
D = Path(__file__).resolve().parent / 'donnees'; B = D / 'brut'
NA = ['s', 'nd', 'ns', 'so', 'c', '']


def csv(chemin, **k):
    for enc in ('utf-8', 'latin-1'):
        try:
            return pd.read_csv(chemin, sep=';', encoding=enc, dtype=str, **k)
        except UnicodeDecodeError:
            continue
    raise SystemExit(f'illisible : {chemin}')


def nombre(s):
    return pd.to_numeric(s.where(~s.isin(NA)).str.replace(',', '.', regex=False), errors='coerce')


# 1. zones de loyer
z = pd.read_excel(B / 'zonage_123' / 'zonage_123.xls', header=None, skiprows=1, dtype=str, engine='xlrd').iloc[:, :3]
z.columns = ['insee_com', 'nom', 'zone_123']; z = z.dropna(subset=['insee_com'])
z['insee_com'] = z.insee_com.str.strip().str.zfill(5); z['zone_123'] = z.zone_123.str.strip().map({'01': 'I', '01 bis': 'I bis', '02': 'II', '03': 'III'})
print('zonage I/II/III :', len(z), z.zone_123.value_counts(dropna=False).to_dict())
a = csv(B / 'zonage_abc_2026' / 'zonage_abc.csv'); a.columns = ['insee_com', 'dep', 'nom', 'zone_abc']
a['zone_abc'] = a.zone_abc.str.strip().replace({'Abis': 'A bis', 'A BIS': 'A bis'})
print('zonage ABC :', len(a), a.zone_abc.value_counts(dropna=False).to_dict())

# 2. loyers de marché (carte des loyers 2025 : annonces, charges comprises, € par m²)
L = None
for cle, fichier in (('app', 'pred-app-mef-dhup.csv'), ('app12', 'pred-app12-mef-dhup.csv'), ('app3', 'pred-app3-mef-dhup.csv'), ('mai', 'pred-mai-mef-dhup.csv')):
    t = csv(B / 'loyers_marche_2025' / fichier)
    u = pd.DataFrame({'insee_com': t.INSEE_C.str.zfill(5), f'loyer_{cle}': nombre(t.loypredm2), f'loyer_{cle}_bas': nombre(t['lwr.IPm2']), f'loyer_{cle}_haut': nombre(t['upr.IPm2']),
                      f'loyer_{cle}_maille': t.TYPPRED.eq('maille'), f'loyer_{cle}_obs': nombre(t.nbobs_com), f'loyer_{cle}_r2': nombre(t.R2_adj)}).drop_duplicates('insee_com')
    L = u if L is None else L.merge(u, on='insee_com', how='outer')
print('loyers de marché :', len(L), 'communes ; médiane appartements', round(L.loyer_app.median(), 2), '€/m²')

# 3. revenus : commune (Filosofi 2021, revenu disponible par unité de consommation, € par an)
c = csv(B / 'filosofi_com_2021' / 'FILO2021_DISP_COM.csv')
R = pd.DataFrame({'insee_com': c.CODGEO.str.zfill(5), 'rev_d1': nombre(c.D121), 'rev_q1': nombre(c.Q121), 'rev_med': nombre(c.Q221), 'rev_q3': nombre(c.Q321), 'rev_d9': nombre(c.D921)})
print('revenus communes :', len(R), '; médiane connue', int(R.rev_med.notna().sum()), '; 1er décile connu', int(R.rev_d1.notna().sum()))
m = csv(B / 'filosofi_com_2021' / 'FILO2021_DISP_METROPOLE.csv')
print('France métropolitaine : niveau de vie médian', m.Q221.iat[0], '€ par an → seuil de bas revenus (60 %)', round(0.6 * float(m.Q221.iat[0])), '€ par an')

com = z[['insee_com', 'zone_123']].merge(a[['insee_com', 'zone_abc']], on='insee_com', how='outer').merge(L, on='insee_com', how='outer').merge(R, on='insee_com', how='outer')
com.to_parquet(D / 'budget_communes.parquet', index=False)

# 4. revenus : quartiers Insee (IRIS, communes de 5 000 habitants ou plus)
i = csv(B / 'filosofi_iris_2021' / 'BASE_TD_FILO_IRIS_2021_DISP.csv')
I = pd.DataFrame({'iris': i.IRIS.str.zfill(9), 'tp60': nombre(i.DISP_TP6021), **{f'd{k}': nombre(i[f'DISP_D{k}21']) for k in (1, 2, 3, 4, 6, 7, 8, 9)}, 'd5': nombre(i.DISP_MED21),
                  'q1': nombre(i.DISP_Q121), 'q3': nombre(i.DISP_Q321), 'part_aides_logement': nombre(i.DISP_PPLOGT21)})
I.to_parquet(D / 'budget_iris.parquet', index=False)
print('quartiers Insee :', len(I), '; médiane connue', int(I.d5.notna().sum()), '; 1er décile connu', int(I.d1.notna().sum()))

# 5. recouvrement avec le fond de carte
s = pq.read_table(D / 'socle.parquet', columns=['insee_com', 'code_iris', 'men_21']).to_pandas()
s = s[s.men_21.fillna(0) > 0]; tot = s.men_21.sum()
arr = lambda x: x.where(~x.str[:3].isin(['751']), '75056').where(~x.str[:4].isin(['6938']), '69123').where(~x.str[:3].isin(['132']), '13055')
for nom, col, table, cle in (('zone I/II/III', 'zone_123', com, 'insee_com'), ('zone ABC', 'zone_abc', com, 'insee_com'), ('loyer de marché', 'loyer_app', com, 'insee_com'),
                             ('revenu médian commune', 'rev_med', com, 'insee_com'), ('1er décile commune', 'rev_d1', com, 'insee_com')):
    ok = set(table.loc[table[col].notna(), cle]); direct = s.insee_com.astype(str).isin(ok); via = arr(s.insee_com.astype(str)).isin(ok)
    print(f'  {nom:24} : {100 * s.men_21[direct].sum() / tot:5.1f} % des ménages couverts ; {100 * s.men_21[direct | via].sum() / tot:5.1f} % en rattachant les arrondissements à leur commune')
ok = set(I.loc[I.d5.notna(), 'iris']); print(f"  {'déciles par quartier':24} : {100 * s.men_21[s.code_iris.astype(str).isin(ok)].sum() / tot:5.1f} % des ménages couverts ; exemples de codes du fond :", s.code_iris.dropna().astype(str).head(3).tolist())
