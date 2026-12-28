"""Brique 12 : les lieux habités vus par satellite (GRID3, Settlement Extents v3, université Columbia, CC BY-SA, HDX) : un contour par ville, bourg ou hameau, avec le nombre de bâtiments.
Usage : PYTHONPATH=<pyogrio, shapely> python3 b12_lieux_batis.py <dossier de travail> [part/parts]   puis   ... <dossier> fin
->  neuf/nat6/lieux_batis/<ISO3>.parquet, puis base/lieux_batis.parquet (villes et bourgs ; les hameaux sont gardés par pays mais pas comptés)"""
import sys, glob, os, zipfile, shutil, collections, numpy as np, pandas as pd
S = sys.argv[1]; A = sys.argv[2] if len(sys.argv) > 2 else '0/1'; Z = S + '/neuf/nat6/lieux_batis/'; os.makedirs(Z, exist_ok=True)
if A == 'fin':
    d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(Z + '*.parquet'))], ignore_index=True); r = d.groupby(['iso3', 'type']).agg(n=('batiments', 'size'), batiments=('batiments', 'sum')).unstack(fill_value=0); r.to_csv(S + '/inv/controle_lieux_batis.csv')
    e = d[d.type.ne('hameau')].reset_index(drop=True); e.to_parquet(S + '/base/lieux_batis.parquet'); print(d.iso3.nunique(), 'pays', len(d), 'lieux', d.type.value_counts().to_dict(), '| bâtiments', int(d.batiments.sum())); print(r.to_string()); sys.exit()
import pyogrio, shapely
T = {'Built-up Area': 'ville ou bourg', 'Small Settlement Area': 'village', 'Hamlet': 'hameau'}; a, b = map(int, A.split('/'))
for k, f in enumerate(sorted(glob.glob(S + '/neuf/nat6/f/grid3_extents/*.zip'), key=os.path.getsize)):
    i = os.path.basename(f)[:3]
    if k % b != a or os.path.exists(Z + i + '.parquet') or i in ('SHN', 'REU', 'MYT'): continue
    t = f'{S}/essai11/g3_{i}'; os.makedirs(t, exist_ok=True); z = zipfile.ZipFile(f); n = [x for x in z.namelist() if x.endswith('.gpkg')][0]; z.extract(n, t); p = f'{t}/{n}'; L = pyogrio.list_layers(p)[0][0]; N = pyogrio.read_info(p, layer=L, force_feature_count=True)['features']; O = []
    for u in range(0, N, 60000):
        m, _, w, v = pyogrio.raw.read(p, layer=L, columns=['building_count', 'building_area', 'type', 'probability', 'date', 'mgrs_code'], skip_features=u, max_features=60000); c = list(m['fields']); w = shapely.from_wkb(w); la = shapely.get_y(q := shapely.centroid(w))
        O.append(pd.DataFrame({'iso3': i, 'id': v[c.index('mgrs_code')], 'type': pd.Series(v[c.index('type')]).map(lambda x: T.get(x, x)), 'batiments': v[c.index('building_count')], 'bati_m2': np.round(v[c.index('building_area')].astype(float)), 'probabilite': np.round(v[c.index('probability')].astype(float), 2), 'annee': v[c.index('date')], 'lon': shapely.get_x(q).round(5), 'lat': la.round(5), 'surface_km2': (shapely.area(w) * 111.32 ** 2 * np.cos(np.radians(la))).round(4)}))
    d = pd.concat(O, ignore_index=True); d.to_parquet(Z + i + '.parquet'); shutil.rmtree(t); print(i, N, d.type.value_counts().to_dict(), int(d.batiments.sum()), flush=True)
