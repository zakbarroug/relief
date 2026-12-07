"""Pays test France — étape 12 : logements privés neufs et copropriétés, pour enrichir le profil du voisinage.

A. Ventes sur plan (ventes en l'état futur d'achèvement) d'appartements et de maisons, mi-2021 à 2025,
   d'après les « Demandes de valeurs foncières géolocalisées » (DGFiP, data.gouv.fr). Une ligne par vente :
   date, prix, surface, nombre de logements, position.
B. Copropriétés du Registre national d'immatriculation des copropriétés (ANAH, data.gouv.fr) : position,
   nombre de logements, époque de construction, mandat de syndic, aides et plans publics.
Sorties : donnees/ventes_sur_plan.parquet, donnees/coproprietes.parquet
"""
from pathlib import Path
import sys
import numpy as np, pandas as pd, requests
from pyproj import Transformer

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ICI = Path(__file__).resolve().parent; D = ICI / 'donnees'; BRUT = D / 'brut'; BRUT.mkdir(exist_ok=True)
VERS = Transformer.from_crs(4326, 3035, always_xy=True)
API = 'https://www.data.gouv.fr/api/1/datasets/'


def telecharger(url, nom):
    f = BRUT / nom
    if not f.exists():
        print('téléchargement', nom, flush=True)
        with requests.get(url, stream=True, timeout=600) as r:
            r.raise_for_status(); tmp = f.with_suffix(f.suffix + '.part')
            with open(tmp, 'wb') as o:
                for bloc in r.iter_content(1 << 20):
                    o.write(bloc)
            tmp.rename(f)
    return f


# ------------------------------------------------------------------ A. ventes sur plan
if not (D / 'ventes_sur_plan.parquet').exists():
    res = requests.get(API + 'demandes-de-valeurs-foncieres-geolocalisees/', timeout=60).json()['resources']
    fichiers = sorted({r['url'] for r in res if r['url'].endswith('.csv.gz') and '/full-' in r['url']})
    cols = ['id_mutation', 'date_mutation', 'nature_mutation', 'valeur_fonciere', 'code_commune', 'type_local', 'surface_reelle_bati', 'longitude', 'latitude']
    morceaux = []
    for url in fichiers:
        f = telecharger(url, 'dvf_' + url.rsplit('/', 1)[1])
        for bloc in pd.read_csv(f, usecols=cols, dtype={'code_commune': str, 'id_mutation': str}, chunksize=500_000, low_memory=False):
            b = bloc[(bloc.nature_mutation == "Vente en l'état futur d'achèvement") & bloc.type_local.isin(['Appartement', 'Maison'])]
            morceaux.append(b)
        print(f.name, sum(len(m) for m in morceaux), 'lignes de logements vendus sur plan', flush=True)
    v = pd.concat(morceaux).dropna(subset=['longitude', 'latitude'])
    v = v[~v.code_commune.str.startswith('97')]
    g = v.groupby('id_mutation').agg(date=('date_mutation', 'first'), prix=('valeur_fonciere', 'first'), surface=('surface_reelle_bati', 'sum'), logements=('type_local', 'size'),
                                     appartements=('type_local', lambda s: (s == 'Appartement').sum()), lon=('longitude', 'mean'), lat=('latitude', 'mean'), commune=('code_commune', 'first')).reset_index()
    g['x'], g['y'] = VERS.transform(g.lon.values, g.lat.values); g['annee'] = g.date.str[:4].astype(int)
    g['prix_m2'] = np.where((g.surface > 9) & (g.prix > 0), g.prix / g.surface, np.nan)
    g.loc[(g.prix_m2 < 800) | (g.prix_m2 > 25000) | (g.logements > 3), 'prix_m2'] = np.nan      # ventes en bloc ou valeurs aberrantes : prix non retenu
    g.to_parquet(D / 'ventes_sur_plan.parquet')
    print(f'{len(g):,} ventes sur plan, {g.logements.sum():,} logements, de {g.date.min()} à {g.date.max()} ; prix médian {g.prix_m2.median():,.0f} €/m² sur {g.prix_m2.notna().sum():,} ventes')
    print(g.groupby('annee').logements.sum().to_dict())

# ------------------------------------------------------------------ B. copropriétés
if not (D / 'coproprietes.parquet').exists():
    res = requests.get(API + 'registre-national-dimmatriculation-des-coproprietes/', timeout=60).json()['resources']
    csvs = [r for r in res if r.get('format') == 'csv' and r['title'].lower().startswith('fichier t') and (r.get('filesize') or 0) > 1e8]
    dernier = sorted(csvs, key=lambda r: r['url'])[-1]; print('registre retenu :', dernier['title'], flush=True)
    f = telecharger(dernier['url'], 'rnic.csv')
    entete = pd.read_csv(f, nrows=0).columns.tolist(); print(len(entete), 'colonnes ; fin de liste :', entete[55:])
    veux = ['numero_d_immatriculation', 'commune', 'nom_d_usage_de_la_copropriete', 'long', 'lat', 'type_de_syndic_benevole_professionnel_non_connu', 'mandat_en_cours_dans_la_copropriete',
            'nombre_total_de_lots', 'nombre_de_lots_a_usage_d_habitation', 'periode_de_construction', 'code_qp_2024', 'copro_dans_acv', 'copro_dans_pvd', 'copro_dans_pdp', 'copro_aidee',
            'syndicat_principal_ou_syndicat_secondaire', 'residence_service']
    c = pd.read_csv(f, usecols=[k for k in veux if k in entete], dtype=str, low_memory=False)
    c.columns = [{'numero_d_immatriculation': 'id', 'nom_d_usage_de_la_copropriete': 'nom', 'type_de_syndic_benevole_professionnel_non_connu': 'syndic', 'mandat_en_cours_dans_la_copropriete': 'mandat',
                  'nombre_total_de_lots': 'lots', 'nombre_de_lots_a_usage_d_habitation': 'logements', 'periode_de_construction': 'periode', 'code_qp_2024': 'qpv',
                  'syndicat_principal_ou_syndicat_secondaire': 'principal'}.get(k, k) for k in c.columns]
    for k in ('long', 'lat', 'lots', 'logements'):
        c[k] = pd.to_numeric(c[k], errors='coerce')
    print('valeurs rencontrées —', {k: c[k].value_counts(dropna=False).head(8).to_dict() for k in ('mandat', 'periode', 'syndic', 'copro_aidee', 'copro_dans_pdp') if k in c})
    n0 = len(c); c = c.dropna(subset=['long', 'lat']); c = c[c.lat.between(41, 52) & c.long.between(-6, 10) & (c.logements.fillna(0) > 0)]
    c['x'], c['y'] = VERS.transform(c.long.values, c.lat.values)
    c.to_parquet(D / 'coproprietes.parquet')
    print(f'{n0:,} copropriétés au registre ; {len(c):,} localisées en métropole avec des logements, {c.logements.sum():,.0f} logements ; {(c.logements >= 100).sum():,} de 100 logements ou plus')
print('fait')
