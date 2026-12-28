"""Brique 12 : autres fichiers ouverts sur HDX. Burkina 2006 par village, Érythrée (lieux habités avec population), Kenya 1999 par location (pauvreté, logement précaire), Beira par bairro, Hargeisa par quartier (dont sites de relogement).
Usage : PYTHONPATH=<pyogrio, shapely, xlrd> python3 b12_hdx.py <dossier de travail>
->  base/localites_b12.parquet, base/mesures_b12.parquet, base/burkina_trajectoires.parquet, base/lieux_ocha.parquet (répertoires de lieux OCHA et GRID3), inv/controle_b12.csv
L'enquête de Hargeisa est publiée en fiches individuelles : ce script ne garde que des parts par quartier, et rien quand moins de 20 ménages ont répondu."""
import sys, re, glob, collections, unicodedata, warnings, openpyxl, numpy as np, pandas as pd, pyogrio, shapely
warnings.filterwarnings('ignore'); S = sys.argv[1]; H = S + '/neuf/nat6/f/hdx2/'; C = []; RES, LOG, HAB, ECO, VIE = 'Réseaux : eau, électricité, routes', 'Logement et habitat précaire', 'Habitants', 'Économie et emploi', 'Conditions de vie'
norm = lambda x: re.sub(r'[\W_]+', ' ', ''.join(c for c in unicodedata.normalize('NFD', str(x)) if unicodedata.category(c) != 'Mn').lower()).strip()
def shp(f): m, _, w, v = pyogrio.raw.read(f); d = pd.DataFrame(dict(zip(m['fields'], v))); return d, shapely.from_wkb(w)
# ---- Burkina Faso 2006
d = pd.read_excel(H + 'BFA_Liste_des_villages_du_recensement_2006_Burkina_Faso.xls', sheet_name='Feuil1', header=None); O = []; reg = prov = com = arr = None; T = {}; A = []
for r in d.itertuples(index=False):
    t = '' if r[0] != r[0] else str(r[0]).strip(); v = [None if x != x or not isinstance(x, (int, float)) else float(x) for x in r[1:]]
    if v[3] is None: continue
    if t == 'BURKINA FASO': nat = v
    elif t.startswith('REGION'): reg = t.split('-', 1)[1].strip()
    elif t.startswith('PROVINCE'): prov = t.split('-', 1)[1].strip(); com = arr = None
    elif t.startswith('COMMUNE'): com = re.sub(r'^COMMUNE (URBAINE DE|RURALE)\s*:?\s*(\d+\s*-)?', '', t).strip(' :-'); arr = None; T[prov, com] = T.get((prov, com), 0) + v[3]; mil = 'urbain' if 'URBAINE' in t else 'rural'
    elif t.startswith('ARROND'): arr = t.split('-', 1)[1].strip(); com = com or t
    else: n = re.sub(r'^\d+\s+', '', t); sec = 'SECTEUR' in n; O.append(('BFA', 2006, 'INSD, recensement 2006, population par village (HDX)', n, 'secteur urbain' if sec else 'village', f"COMMUNE: {com}" + (f' > {arr}' if arr else '') + f' > {prov} > {reg}', 'urbain' if sec else 'rural', v[3], v[1], v[2], v[0], v[5], v[6], v[7], prov, com))
b = pd.DataFrame(O, columns='iso3 annee source nom niveau parents milieu population hommes femmes menages ages_0_14 ages_15_64 ages_65_plus prov com'.split()); g = b.groupby(['prov', 'com']).population.sum(); faux = {k for k in g.index if k in T and abs(g[k] - T[k]) > .02 * T[k]}
b['controle'] = [('somme fausse' if (p, c) in faux else 'total juste') for p, c in zip(b.prov, b.com)]; C.append(('BFA', 'population 2006', len(b), b.population.sum(), nat[3])); C.append(('BFA', 'ménages 2006', len(b), b.menages.sum(), nat[0])); C.append(('BFA', 'communes dont la somme est fausse', len(faux), None, None))
# trajectoire 2006 -> 2019 : même commune, même nom, seul de son espèce des deux côtés ; les secteurs des villes ont été redécoupés, ils restent « à vérifier »
l = pd.read_parquet(S + '/base/localites_recensees.parquet'); l = l[l.iso3.eq('BFA') & l.annee.eq(2019)].copy(); l['com'] = l.parents.str.replace(r'^COMMUNE: | - (Rural|Urbain)e?$', '', regex=True); K = lambda x: x.com.map(norm) + '|' + x.nom.map(norm)
u, v = b[b.controle.eq('total juste')].copy(), l; u['k'], v['k'] = K(u), K(v); u, v = (x[~x.k.duplicated(keep=False)] for x in (u, v)); t = u.merge(v[['k', 'population', 'hommes', 'femmes']], on='k', suffixes=('_2006', '_2019')); ra = t.population_2019 / t.population_2006
t['a_verifier'] = (ra > 5) | (ra < .4) | t.niveau.eq('secteur urbain'); t['croissance_par_an'] = (ra ** (1 / 13) - 1).round(4); t[['nom', 'niveau', 'com', 'prov', 'population_2006', 'menages', 'population_2019', 'croissance_par_an', 'a_verifier']].to_parquet(S + '/base/burkina_trajectoires.parquet')
C.append(('BFA', 'villages suivis 2006-2019', int((~t.a_verifier).sum()), t[~t.a_verifier].population_2019.sum(), l.population.sum()))
# ---- Érythrée : lieux habités avec population (répertoire de mars 2002 et relevés de terrain) : inventaire, pas un recensement
e, w = shp(H + 'ERI_places.zip'); e = e[e.POPULATION > 0].reset_index(drop=True); E = pd.DataFrame({'iso3': 'ERI', 'annee': 2002, 'source': 'Répertoire des lieux d’Érythrée 2002 (' + e.SOURCE.fillna('?') + '), HDX', 'nom': e.LOCATION, 'niveau': 'lieu habité', 'parents': None, 'milieu': None, 'population': e.POPULATION.astype(float), 'controle': 'inventaire, sans total officiel', 'lon': e.POINT_X, 'lat': e.POINT_Y})
E = E[E.lon.between(36, 44) & E.lat.between(12, 18.5)].drop_duplicates(['nom', 'lon', 'lat', 'population']); C.append(('ERI', 'population 2002, lieux renseignés', len(E), E.population.sum(), None)); pd.concat([b.drop(columns=['prov', 'com']), E], ignore_index=True).to_parquet(S + '/base/localites_b12.parquet')
M = []; aj = lambda iso, an, src, lieu, niv, par, sec, th, cat, val, uni, stat, lon=None, lat=None, cp=True, n=None: M.append((iso, an, src, lieu, niv, par, sec, th, cat, float(val), uni, stat, lon, lat, cp, n))
for r in b[b.controle.eq('total juste')].itertuples():
    for c, q in (('ages_0_14', '0-14 ans'), ('ages_15_64', '15-64 ans'), ('ages_65_plus', '65 ans et plus')):
        x = getattr(r, c)
        if x == x and x is not None: aj('BFA', 2006, r.source, r.nom, r.niveau, r.parents, HAB, 'âge', q, x, 'personnes', 'compté')
# ---- Kenya 1999, par location (WRI et KNBS)
k = pd.read_csv(glob.glob(H + 'KEN_Poverty*.csv')[0]); 
for r in k.itertuples():
    for c, sec, th, q, uni, f in (('LOC_PPLE_A', HAB, 'habitants', 'total', 'personnes', 1), ('FGT0_ALL2', 'Pauvreté et richesse', 'pauvreté', 'part de pauvres', '%', 100), ('FGT1_ALL2', 'Pauvreté et richesse', 'pauvreté', 'écart de pauvreté', '%', 100), ('AVE_H3per', LOG, 'logement précaire', 'part de logements précaires', '%', 100), ('AREA_KM2', HAB, 'surface', 'km²', 'km²', 1)):
        x = getattr(r, c)
        if x == x and x >= 0: aj('KEN', 1999, 'WRI et KNBS, pauvreté et logement par location, 1999 (HDX)', r.LOCATION, 'location' if r.RURAL else 'location urbaine', str(r.LOCID), sec, th, q, x * f, uni, 'estimé' if 'FGT' in c else 'compté', cp=c not in ('AREA_KM2', 'LOC_PPLE_A'))
C.append(('KEN', 'population 1999 par location', len(k), k.LOC_PPLE_A.sum(), 28686607))
# ---- Beira et Dondo, par bairro
import pyproj; m, w = shp(H + 'x_MOZ_INGC_Beira_Bairros_Neighbourhoods/INGC_Beira_Bairros_Neighbourhoods/Bairros.shp'); p = shapely.centroid(w); X, Y = pyproj.Transformer.from_crs(32736, 4326, always_xy=True).transform(shapely.get_x(p), shapely.get_y(p)); src = 'INGC, bairros de Beira (HDX), recensement 1997 selon les totaux'
for r, x, y in zip(m.itertuples(), X, Y):
    for c, sec, th, q, uni in (('TOTAL', HAB, 'habitants', 'total', 'personnes'), ('HOUSES', LOG, 'nombre de logements', 'maisons', 'maisons'), ('FAMILIES', LOG, 'nombre de ménages', 'familles', 'ménages'), ('OCCUP', LOG, 'occupation', 'personnes par maison', 'personnes'), ('HSE_DENS', 'Bâti et quartiers', 'densité', 'maisons par hectare', 'par ha'), ('POP_DENS', HAB, 'densité', 'habitants par hectare', 'par ha'), ('Z975_1992', LOG, 'période d’arrivée ou de construction (libellé de la source incomplet)', '1975-1992', '%'), ('AFTER_1992', LOG, 'période d’arrivée ou de construction (libellé de la source incomplet)', 'après 1992', '%')):
        v = pd.to_numeric(getattr(r, c), errors='coerce')
        if v == v: aj('MOZ', 1997, src, r.NAME, 'bairro', 'Beira', sec, th, q, v, uni, 'compté', x, y)
C.append(('MOZ', 'Beira, population', len(m), m.TOTAL.sum(), 397368))
# ---- Hargeisa 2015 (JIPS) : parts par quartier
wb = openpyxl.load_workbook(glob.glob(S + '/neuf/nat6/f/hdx/SOM_Somalia_Hargesa*.xlsx')[0], read_only=True, data_only=True); L = {r[1]: r for r in wb['Metadata'].iter_rows(min_row=2, values_only=True)}; q = list(wb['Data'].iter_rows(values_only=True)); q = pd.DataFrame(q[1:], columns=q[0]).drop_duplicates('hargeisa179')
V = [(52, 60, VIE, 'alimentation et dépenses'), (98, 111, LOG, 'logement'), (113, 113, LOG, 'titre ou contrat'), (121, 124, LOG, 'environnement du logement'), (125, 126, RES, 'eau et déchets'), (127, 127, VIE, 'sécurité'), (133, 133, VIE, 'sécurité'), (151, 151, VIE, 'projet de départ'), (166, 168, ECO, 'emploi')]
Q = [(f'hargeisa{i}', s, th) for a, z, s, th in V for i in range(a, z + 1)]; relog = {}
for lieu, x in q[q.hargeisa26.notna() & ~q.hargeisa26.astype(str).str.contains('not living')].groupby('hargeisa26'):
    lieu = lieu.strip(); f = x.hargeisa27.astype(str).value_counts(normalize=True); relog[lieu] = (f.idxmax(), len(x)); poids = pd.to_numeric(x.hargeisa180, errors='coerce').fillna(0)
    for c, s, th in Q:
        y = x[c]; ok = y.notna(); n = int(ok.sum())
        if n < 20: continue
        z = pd.to_numeric(y, errors='coerce'); nom = L[c][3] + (f' ({L[c][4]})' if L[c][4] else '')
        if z.notna().sum() == n and z.nunique() > 6: aj('SOM', 2015, 'JIPS, enquête de Hargeisa 2015 (HDX)', lieu, 'quartier', 'Hargeisa', s, th, 'médiane : ' + nom, z.median(), 'valeur', 'sondage', n=n); continue
        for a, pw in poids[ok].groupby(y[ok].astype(str)).sum().items(): aj('SOM', 2015, 'JIPS, enquête de Hargeisa 2015 (HDX)', lieu, 'quartier', 'Hargeisa', s, th, f'{nom} : {a}', 100 * pw / max(poids[ok].sum(), 1e-9), '%', 'sondage', n=n)
print('Hargeisa, quartiers (site de relogement ?, ménages) :', relog)
m = pd.DataFrame(M, columns='iso3 annee source lieu niveau parents secteur theme categorie valeur unite statut lon lat compte menages_interroges'.split()); m.to_parquet(S + '/base/mesures_b12.parquet')
# ---- répertoires de lieux nommés
G = []; NOM = ['NAME', 'FULL_NAME_', 'FNAME', 'NOM', 'featureNam', 'PName1', 'LOCATION', 'TXCITY', 'FULL_NAME']
for f in sorted(glob.glob(H + '*.zip') + glob.glob(H + 'x_*/**/*.shp', recursive=True) + glob.glob(H + 'ETH_PopulatedAreas*.zip')):
    if re.search('(?i)bairros|admbnda|grid_3|towns|urban', f): continue
    try: e, w = shp(f)
    except Exception: continue
    c = next((x for x in NOM if x in e), None); iso = f.split('hdx2/')[1].lstrip('x_')[:3]
    if c is None or shapely.get_type_id(w)[0] not in (0, 4): continue
    if not np.nanmax(np.abs(shapely.get_x(shapely.centroid(w)))) <= 180:     # fichier en mètres : les degrés sont dans deux colonnes
        a, b_ = ('POINT_X', 'POINT_Y') if 'POINT_X' in e else ('LONG', 'LAT'); w = shapely.points(pd.to_numeric(e[a], errors='coerce'), pd.to_numeric(e[b_], errors='coerce')); print(f.split('/')[-1], 'positions lues dans', a, b_)
    p = shapely.centroid(w); assert np.nanmax(np.abs(shapely.get_x(p))) <= 180, f
    G.append(pd.DataFrame({'iso3': iso, 'nom': e[c].astype(str).str.strip(), 'adm1': next((e[x] for x in ('ADM1_NAME', 'admin1Name', 'ADM1_FR', 'ADM1_EN', 'Admin1Name', 'PREF_NOM') if x in e), None), 'adm2': next((e[x] for x in ('ADM2_NAME', 'admin2Name', 'ADM2_FR', 'ADM2_EN', 'Admin2Name', 'SPREF_NOM', 'DISTRICT_N') if x in e), None), 'lon': shapely.get_x(p), 'lat': shapely.get_y(p), 'source': 'OCHA (HDX), ' + f.split('/')[-1]}))
e, w = shp(glob.glob(S + '/neuf/nat6/f/grid3/*names*.gpkg')[0]); G.append(pd.DataFrame({'iso3': 'COD', 'nom': e.localite, 'adm1': e.province, 'adm2': e.zonesante, 'adm3': e.airesante, 'type': e.localitetype, 'lon': e.lon, 'lat': e.lat, 'source': 'GRID3 et ministère de la Santé de RD Congo, noms de localités v9, CC BY'}))
s = pd.read_excel(glob.glob(S + '/neuf/nat6/f/hdx/SOM_2022*Settlements.xlsx')[0], sheet_name=0); G.append(pd.DataFrame({'iso3': 'SOM', 'nom': s['Settlement name'], 'adm1': s['Region name'], 'adm2': s['District name'], 'type': s['Rural / Urban location'], 'lon': pd.to_numeric(s['X Longitude'], errors='coerce'), 'lat': pd.to_numeric(s['Y Latitude'], errors='coerce'), 'source': 'OIM, lieux habités de Somalie 2020-2022 (HDX)'}))
g = pd.concat(G, ignore_index=True); g = g[g.nom.notna() & g.lat.notna() & ~g.nom.isin(['None', 'nan', ''])].copy(); m = g.iso3.eq('SOM') & g.lat.gt(13) & g.lon.lt(13); g.loc[m, ['lon', 'lat']] = g.loc[m, ['lat', 'lon']].to_numpy(); n0 = len(g); g = g[(g.lon.abs() > .01) & (g.lat.abs() > .01) & ~(g.iso3.eq('SOM') & (g.lat.gt(13) | g.lon.lt(40)))]; print('Somalie, positions inversées remises :', int(m.sum()), '| positions nulles retirées :', n0 - len(g))
g['k'] = g.nom.map(norm); g = g.assign(a=g.lat.round(2), o=g.lon.round(2)).drop_duplicates(['iso3', 'k', 'a', 'o'])
o = pd.read_parquet(S + '/base/osm_lieux.parquet', columns=['iso3', 'name', 'lon', 'lat']); o = o[o.name.notna() & o.iso3.isin(g.iso3.unique())]; ix = {(i, norm(n), int(a * 20) + x, int(b_ * 20) + y) for i, n, a, b_ in zip(o.iso3, o.name, o.lat, o.lon) for x in (-1, 0, 1) for y in (-1, 0, 1)}
g['deja_osm'] = [(i, k, int(a * 20), int(b_ * 20)) in ix for i, k, a, b_ in zip(g.iso3, g.k, g.lat, g.lon)]; h = pd.concat([pd.read_parquet(S + '/base/lieux_places.parquet', columns=['nom', 'lon', 'lat']), pd.read_parquet(S + '/base/quartiers.parquet', columns=['nom', 'lon', 'lat'])]).dropna(); ix2 = {(norm(n), int(a * 20) + x, int(b_ * 20) + y) for n, a, b_ in zip(h.nom, h.lat, h.lon) for x in (-1, 0, 1) for y in (-1, 0, 1)}
g['deja_connu'] = g.deja_osm | pd.Series([(k, int(a * 20), int(b_ * 20)) in ix2 for k, a, b_ in zip(g.k, g.lat, g.lon)], index=g.index); from scipy.spatial import cKDTree     # noms en arabe ou en amharique dans OpenStreetMap : on compare les positions (moins de 1 km = déjà connu)
for i in ('LBY', 'SDN', 'ERI', 'ETH', 'DJI'):
    q = o[o.iso3.eq(i)]; m = g.iso3.eq(i); g.loc[m, 'deja_connu'] |= cKDTree(q[['lat', 'lon']]).query(g.loc[m, ['lat', 'lon']])[0] < .009
g.drop(columns=['a', 'o']).to_parquet(S + '/base/lieux_ocha.parquet'); print(g.groupby('iso3').agg(lieux=('nom', 'size'), nouveaux=('deja_connu', lambda x: int((~x).sum()))).T.to_string())
c = pd.DataFrame(C, columns='pays quoi lignes lu officiel'.split()); c.to_csv(S + '/inv/controle_b12.csv', index=False); print(c.to_string()); print(m.groupby(['iso3', 'secteur', 'niveau']).size().to_string())
