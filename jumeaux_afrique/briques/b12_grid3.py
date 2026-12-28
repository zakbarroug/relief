"""Brique 12 : RD Congo et Nigeria, données ouvertes de GRID3 (contours bâtis, îlots, aires de santé, wards, centres de santé, écoles).
Usage : PYTHONPATH=<pyogrio, shapely> python3 b12_grid3.py <dossier de travail>   (après b12_lieux_batis.py, avant son étape « fin »)
->  neuf/nat6/lieux_batis/COD.parquet (lieux habités, îlots regroupés), base/ilots_villes_rdc.parquet (un îlot par ligne, villes et bourgs), base/zones_locales.parquet (wards du Nigeria, aires de santé de RD Congo, avec ce qu'elles contiennent),
    base/equipements_grid3.parquet (écoles et centres de santé), inv/controle_grid3.csv
Les écoles et centres de santé sont des bâtiments publics : ni nom de personne, ni téléphone, ni courriel ne sont gardés."""
import sys, os, glob, zipfile, warnings, numpy as np, pandas as pd, pyogrio, shapely
warnings.filterwarnings('ignore'); S = sys.argv[1]; G = S + '/neuf/nat6/f/'; W = S + '/essai11/w/'; os.makedirs(W, exist_ok=True); C = []
def lire(f, col=None, geo=True, **k): m, _, w, v = pyogrio.raw.read(f, columns=col, read_geometry=geo, **k); return pd.DataFrame(dict(zip(m['fields'], v))), (shapely.from_wkb(w) if geo else None)
# ---- RD Congo : 1,15 million d'îlots -> lieux habités, et îlots des villes
f = G + 'grid3_extents/COD_grid3_cod_settlement_extents_v4.gpkg'; T = {'Built-up Area': 'ville ou bourg', 'Small Settlement Area': 'village', 'Hamlet': 'hameau'}; N = pyogrio.read_info(f)['features']; O = []
col = ['mgrs_code', 'extent_type', 'building_count', 'building_area_sum', 'block_area_sqm', 'building_area_median', 'gbuilding_mean_height', 'gbuilding_max_height', 'ndvi_mean', 'block_neighbor_count', 'composite_class']
for u in range(0, N, 80000):
    d, w = lire(f, col, skip_features=u, max_features=80000); p = shapely.centroid(w); x, y = shapely.get_x(p), shapely.get_y(p); d['lon'] = np.degrees(x / 6378137); d['lat'] = np.degrees(2 * np.arctan(np.exp(y / 6378137)) - np.pi / 2); O.append(d)
d = pd.concat(O, ignore_index=True); d['type'] = d.extent_type.map(T); d['p'] = d.block_area_sqm.clip(lower=1)
g = d.assign(a=d.lon * d.p, b=d.lat * d.p).groupby(['mgrs_code', 'type']).agg(batiments=('building_count', 'sum'), bati_m2=('building_area_sum', 'sum'), s=('block_area_sqm', 'sum'), p=('p', 'sum'), a=('a', 'sum'), b=('b', 'sum'), ilots=('p', 'size')).reset_index()
e = pd.DataFrame({'iso3': 'COD', 'id': g.mgrs_code, 'type': g.type, 'batiments': g.batiments.astype('int64'), 'bati_m2': g.bati_m2.round(), 'probabilite': np.nan, 'annee': 'v4', 'lon': (g.a / g.p).round(5), 'lat': (g.b / g.p).round(5), 'surface_km2': (g.s / 1e6).round(4)}); e.to_parquet(S + '/neuf/nat6/lieux_batis/COD.parquet'); C.append(('COD', 'lieux habités', len(e))); C.append(('COD', 'bâtiments', int(e.batiments.sum())))
v = d[d.type.eq('ville ou bourg') & d.building_count.gt(0)]; v = pd.DataFrame({'lieu': v.mgrs_code, 'batiments': v.building_count.astype('int32'), 'surface_m2': v.block_area_sqm.round(), 'part_batie': (100 * v.building_area_sum / v.block_area_sqm).round(1), 'maison_mediane_m2': v.building_area_median.round(1), 'hauteur_moyenne_m': v.gbuilding_mean_height.round(1), 'hauteur_max_m': v.gbuilding_max_height.round(1), 'verdure_ndvi': v.ndvi_mean.round(3), 'voisins': v.block_neighbor_count, 'classe_grid3': v.composite_class, 'lon': v.lon.round(5), 'lat': v.lat.round(5)}).reset_index(drop=True); v.to_parquet(S + '/base/ilots_villes_rdc.parquet'); C.append(('COD', 'îlots bâtis des villes et bourgs', len(v)))
# ---- équipements
h, _ = lire(G + 'grid3/NGA_GRID3_NGA_health_facility_v4.gpkg', geo=False); E = [pd.DataFrame({'iso3': 'NGA', 'genre': 'santé', 'nom': h.facility_name, 'type': h.facility_type, 'gestion': h.facility_ownership, 'lon': h.longitude, 'lat': h.latitude, 'source': 'GRID3 Nigeria, centres de santé v4, 2026, CC BY'})]
h, _ = lire(G + 'grid3/COD_GRID3_COD_health_facilities_v9_0.gpkg', geo=False); E.append(pd.DataFrame({'iso3': 'COD', 'genre': 'santé', 'nom': h.essnom1, 'type': h.esstype, 'gestion': h.categorie, 'lon': h.lon, 'lat': h.lat, 'source': 'GRID3 RD Congo, centres de santé v9, CC BY'}))
h, _ = lire(G + 'grid3/COD_GRID3_COD_schools_v1_0.gpkg', geo=False); E.append(pd.DataFrame({'iso3': 'COD', 'genre': 'école', 'nom': h.ecole, 'type': h.ecoletype, 'gestion': None, 'lon': h.lon, 'lat': h.lat, 'source': 'GRID3 RD Congo, écoles v1, 2022, CC BY (Haut-Katanga et Kasaï surtout)'}))
z = W + 'edu'; os.path.exists(z) or zipfile.ZipFile(G + 'grid3/NGA_NGA_Education.zip').extractall(z); h, w = lire(glob.glob(z + '/**/*.shp', recursive=True)[0]); num = lambda s: pd.to_numeric(s, errors='coerce').where(lambda x: x > 0)
E.append(pd.DataFrame({'iso3': 'NGA', 'genre': 'école', 'nom': h.name, 'type': h.category, 'gestion': h.management, 'lon': shapely.get_x(w), 'lat': shapely.get_y(w), 'eleves': num(h.no_of_stud), 'enseignants': num(h.no_of_teac), 'source': 'GRID3 et État nigérian, écoles, CC BY (sur HDX)'}))
E = pd.concat(E, ignore_index=True); E = E[E.lat.between(-14, 15) & E.lon.between(2, 32)].reset_index(drop=True); E['k'] = E.nom.astype(str).str.lower(); E = E[~E.assign(a=E.lat.round(3), o=E.lon.round(3)).duplicated(['iso3', 'genre', 'k', 'a', 'o'])].drop(columns='k').reset_index(drop=True)
E.loc[E.eleves > 10000, 'eleves'] = np.nan; E.loc[E.enseignants > 1000, 'enseignants'] = np.nan
for (i, k), n in E.groupby(['iso3', 'genre']).size().items(): C.append((i, k, n))
# ---- wards et aires de santé, avec ce qu'ils contiennent
Z = []; 
for a, i, nom, p1, p2, niv, src in (('NGA_GRID3_NGA_operational_wards_v4_0.gpkg', 'NGA', 'ward', 'lga', 'state', 'ward', 'GRID3 Nigeria, wards v4, 2026, CC BY-SA'), ('COD_health_areas_provinces.zip', 'COD', 'airesante', 'zonesante', 'province', 'aire de santé', 'GRID3 RD Congo, aires de santé v9, CC BY')):
    B = pd.read_parquet(f'{S}/neuf/nat6/lieux_batis/{i}.parquet', columns=['batiments', 'bati_m2', 'lon', 'lat', 'type']); Bp = shapely.points(B.lon, B.lat); X = E[E.iso3.eq(i)]; Xp = shapely.points(X.lon, X.lat)
    if i == 'COD': B2 = d[d.building_count.gt(0)]; B = B2.rename(columns={'building_count': 'batiments', 'building_area_sum': 'bati_m2'})[['batiments', 'bati_m2', 'lon', 'lat', 'type']]; Bp = shapely.points(B.lon, B.lat)
    if a.endswith('.zip'): q = zipfile.ZipFile(G + 'grid3/' + a); F = [x for x in q.namelist() if x.endswith('.gpkg')]; [os.path.exists(W + n) or q.extract(n, W) for n in F]; F = [W + n for n in F]
    else: F = [G + 'grid3/' + a]     # le zip par État oublie Benue, Cross River, Ebonyi, Plateau et Taraba
    for n in F:
        u, w = lire(n); w = shapely.make_valid(w); c = shapely.centroid(w); la = shapely.get_y(c); bb = shapely.total_bounds(w)
        r = pd.DataFrame({'iso3': i, 'nom': u[nom], 'niveau': niv, 'parent': u[p1], 'region': u[p2], 'lon': shapely.get_x(c).round(5), 'lat': la.round(5), 'surface_km2': (shapely.area(w) * 111.32 ** 2 * np.cos(np.radians(la))).round(3), 'source': src}); t = shapely.STRtree(w)
        def compte(P, D): m = (D.lon.between(bb[0], bb[2]) & D.lat.between(bb[1], bb[3])).to_numpy(); a_, b_ = t.query(P[m], predicate='within'); return b_, D[m].iloc[a_]
        b_, D = compte(Bp, B); r['batiments'] = np.bincount(b_, D.batiments, len(r)).astype(int); r['bati_m2'] = np.bincount(b_, D.bati_m2, len(r)).round()
        b_, D = compte(Xp, X); s = D.genre.eq('santé').to_numpy(); r['centres_sante'] = np.bincount(b_[s], minlength=len(r)); r['ecoles'] = np.bincount(b_[~s], minlength=len(r)); r['eleves_declares'] = np.bincount(b_[~s], D.eleves.fillna(0).to_numpy()[~s], len(r)).astype(int); Z.append(r)
Z = pd.concat(Z, ignore_index=True); Z.loc[Z.iso3.eq('COD'), ['ecoles', 'eleves_declares']] = np.nan   # écoles : seulement une partie de la RD Congo
Z.loc[Z.iso3.eq('NGA'), ['batiments', 'bati_m2']] = np.nan   # Nigeria : une grande ville est un seul contour, on ne sait pas répartir ses bâtiments entre wards
Z['batiments_par_ha'] = (Z.batiments / Z.surface_km2 / 100).round(2); Z.to_parquet(S + '/base/zones_locales.parquet'); E.to_parquet(S + '/base/equipements_grid3.parquet')
for i, x in Z.groupby('iso3'): C += [(i, 'zones locales', len(x)), (i, 'régions', x.region.nunique()), (i, 'dont sans bâtiment', int(x.batiments.eq(0).sum())), (i, 'bâtiments rattachés', int(x.batiments.sum())), (i, 'centres de santé rattachés', int(x.centres_sante.sum()))]
c = pd.DataFrame(C, columns=['pays', 'quoi', 'n']); c.to_csv(S + '/inv/controle_grid3.csv', index=False); print(c.to_string()); print(Z.sample(6, random_state=2).to_string()); 
