"""Pays test France — étape 1 : le socle. Une ligne par îlot de 200 m, quatre dates.

Sources déjà téléchargées : Filosofi carroyé 2015, 2017, 2019, 2021 (Insee), contours IRIS (IGN),
base des équipements 2025 (Insee) pour rattacher chaque commune à son aire d'attraction (agglomération).
Sortie : donnees/socle.parquet
"""
from pathlib import Path
import re
import numpy as np, pandas as pd
import pyarrow.parquet as pq

ICI = Path(__file__).resolve().parent
CODEX = ICI.parents[2]
VIAB = CODEX / '2026-11-06/files-mentioned-by-the-user-prompt/work/viabilite/data'
EMP = CODEX / '2026-12-01/housing-atlas-empreinte/donnees'
ID = re.compile(r'CRS3035RES200mN(\d+)E(\d+)')

base = [f'{v}_{y}' for y in (15, 17, 19, 21) for v in ('men', 'pauv', 'ind', 'logsoc', 'coll', 'prop', 'imp')]
s = pd.read_parquet(VIAB / 'panel.parquet', columns=['N', 'E'] + base)
geo = pd.read_parquet(EMP / 'carreaux_geo.parquet', columns=['N', 'E', 'insee_com', 'nom_com', 'code_iris'])
s = s.merge(geo, on=['N', 'E'], how='left')

def ne(idc):
    x = idc.str.extract(ID)
    return pd.to_numeric(x[0]).astype('int32').values, pd.to_numeric(x[1]).astype('int32').values

plus = ['men_1ind', 'men_5ind', 'men_fmp', 'ind_snv', 'men_surf', 'ind_0_3', 'ind_4_5', 'ind_6_10', 'ind_11_17', 'ind_18_24', 'ind_65_79', 'ind_80p']
d15 = pd.read_csv(VIAB / 'Filosofi2015_carreaux_200m_metropole.csv', dtype={'IdINSPIRE': str},
                  usecols=lambda c: c == 'IdINSPIRE' or c.lower() in plus)
d15['N'], d15['E'] = ne(d15.pop('IdINSPIRE')); d15.columns = [c.lower() + '_15' if c not in ('N', 'E') else c for c in d15.columns]
d21 = pq.read_table(VIAB / 'f2021.parquet', columns=['idcar_200m'] + plus).to_pandas()
d21['N'], d21['E'] = ne(d21.pop('idcar_200m')); d21.columns = [c + '_21' if c not in ('N', 'E') else c for c in d21.columns]
s = s.merge(d15.drop_duplicates(['N', 'E']), on=['N', 'E'], how='left').merge(d21.drop_duplicates(['N', 'E']), on=['N', 'E'], how='left')

b = pq.read_table(EMP / 'BPE25.parquet', columns=['DEPCOM', 'AAV2020', 'UU2020']).to_pandas().drop_duplicates('DEPCOM')
s = s.merge(b.rename(columns={'DEPCOM': 'insee_com', 'AAV2020': 'aav', 'UU2020': 'uu'}), on='insee_com', how='left')
s['x'] = s.E + 100; s['y'] = s.N + 100                       # centre de l'îlot, EPSG:3035
s.to_parquet(ICI / 'donnees' / 'socle.parquet')
print(len(s), 'îlots ;', s.aav.notna().mean().round(3), 'rattachés à une aire d\'attraction')
for y in (15, 17, 19, 21):
    print(f'20{y} : {s[f"men_{y}"].sum():,.0f} ménages, {100 * s[f"pauv_{y}"].sum() / s[f"men_{y}"].sum():.1f} % pauvres')
