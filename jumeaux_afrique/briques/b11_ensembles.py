"""Brique 11 : les ensembles de logements dessinés et nommés dans OpenStreetMap (cités, résidences, estates, centralidades, مساكن…), et les programmes qu'ils permettent de placer.
Usage : python3 -I b11_ensembles.py <dossier de travail>   (après b11_placer.py et b6_cahf_lieux.py)
->  base/ensembles_logement.parquet (contour connu : surface, centre, nombre de logements écrit dans le nom), base/programmes_places_osm.parquet
Un programme n'est placé que si le nom de son quartier ou de son opération est celui d'une seule zone, à moins de 40 km de sa ville ; sans ville connue, le nom doit être seul dans le pays."""
import sys, re, json, math, unicodedata, collections, numpy as np, pandas as pd
S = sys.argv[1]
def norm(x): return re.sub(r'[\W_]+', ' ', ''.join(c for c in unicodedata.normalize('NFD', str(x)) if unicodedata.category(c) != 'Mn').lower()).strip()
T = [('logement social ou public', r"\b(hlm|sicap|aadl|lpp|lpl|lpa|opla|opgi|rdp|low ?cost|nhc|nssf|nhf|social housing|logements? socia\w+|economic housing|national housing|worker\w* housing|council)\b|مساكن|اسكان|إسكان|سكن اجتماعي"),
     ('cité, résidence ou lotissement', r"\b(cites?|residences?|lotissements?|logements?|logts|lgts|cooperatives?|operation|immeubles?|villas?)\b|عمار|تجزئة|إقامة|اقامة|شقق"),
     ('estate ou opération', r"\b(estates?|housing|gardens?|flats|courts?|condominiums?|condominios?|quarters|scheme|apartments?|homes|township|urbanizacao|conjunto|centralidade|compound)\b|كمبوند")]
PAS = r"\b(safari|lodge|hotel|resort|industrial|school|ecole|college|hospital|farm|ferme|prison|refugee|idp|refugies|military|militaire|army|police|caserne|barracks)\b"
o = pd.read_parquet(S + '/base/osm_lieux.parquet'); r = o[o.landuse.eq('residential') & o.name.notna()].copy(); r['n'] = r.name.map(lambda t: norm(t) if not re.search('[\u0600-\u06ff]', str(t)) else str(t) + ' ' + norm(t))
r['genre'] = r.n.map(lambda t: None if re.search(PAS, t) else next((g for g, p in T if re.search(p, t)), None)); e = r[r.genre.notna()].copy()
def nb(t):
    m = re.search(r"(?i)(\d[\d ]{0,5}\d)\s*(?:/\s*\d+\s*)?(?:logements?|logts?|lgts?|log\b|maisons|villas|units?|houses|plots|appartements|مسكن|شقة|وحدة|سكن)", str(t)); n = int(re.sub(r'\D', '', m[1])) if m else None
    return n if n and 8 <= n <= 30000 else None
e['logements_annonces'] = e.name.map(nb); e = e.rename(columns={'name': 'nom'}); e['logements_par_ha'] = (e.logements_annonces / (e.surface_km2 * 100)).round(0)
e = e[['iso3', 'nom', 'genre', 'logements_annonces', 'surface_km2', 'logements_par_ha', 'adm1_name', 'adm2_name', 'adm3_name', 'lon', 'lat', 'id']].reset_index(drop=True)
# ce que le satellite voit autour : le carré de 1 km qui contient l'ensemble (estimé : le carré est souvent plus grand que l'ensemble)
c = pd.read_parquet(S + '/base/cellules.parquet'); B = [f'bati_{a}' for a in range(1985, 2016, 5)]; H = ['hab_2000', 'hab_2010', 'hab_2020']; pas = 1 / 120
ix = collections.defaultdict(list)
for i, (a, b) in enumerate(zip(c.lat.values, c.lon.values)): ix[int(a * 20), int(b * 20)].append(i)
la, lo = c.lat.values, c.lon.values; J = []
for a, b in zip(e.lat, e.lon):
    k = [i for x in (-1, 0, 1) for y in (-1, 0, 1) for i in ix.get((int(a * 20) + x, int(b * 20) + y), ())]
    if not k: J.append(-1); continue
    d = np.hypot(la[k] - a, (lo[k] - b) * math.cos(math.radians(a))) * 111; m = int(d.argmin()); J.append(k[m] if d[m] <= .9 else -1)
J = np.array(J); v = c.loc[np.where(J < 0, 0, J), B + H + ['rwi', 'rang_richesse', 'centre_km']].reset_index(drop=True); v[J < 0] = np.nan; e = pd.concat([e, v], axis=1)
sauts = e[B].diff(axis=1).iloc[:, 1:]; gain = e.bati_2015 - e.bati_1985; e['part_du_carre'] = (e.surface_km2 / .86).clip(upper=1).round(3); e['periode_bati_du_carre'] = [None if not (g > 0) or t.isna().all() else (lambda j: f'{1985 + 5 * j}-{1990 + 5 * j}' if t.iloc[j] >= .35 * g else 'étalé')(int(np.nanargmax(t.values))) for g, (_, t) in zip(gain, sauts.iterrows())]
e['date_utilisable'] = e.part_du_carre.ge(.25) & e.periode_bati_du_carre.notna()          # sinon, la période est celle du voisinage, pas de l'ensemble
e['habitants_x_2000_2020'] = (e.hab_2020 / e.hab_2000.where(e.hab_2000 > 20)).round(2); e.to_parquet(S + '/base/ensembles_logement.parquet')
print('avec un carré suivi par satellite :', int((J >= 0).sum()), '| période où le bâti a le plus grandi :', e[e.date_utilisable].periode_bati_du_carre.value_counts().to_dict(), '(ensembles qui remplissent au moins un quart du carré :', int(e.date_utilisable.sum()), ')')
print(len(e), 'ensembles nommés ;', int(e.logements_annonces.notna().sum()), 'avec le nombre de logements ;', e.iso3.nunique(), 'pays'); print(e.groupby('genre').size().to_string()); print(e.iso3.value_counts().head(15).to_dict()); print('logements par ha, médiane', e.logements_par_ha.median())
# ---- programmes
MOU = r"\b(the|of|and|de|des|du|la|le|les|l|d|et|a|a|au|aux|en|projet|project|programme|program|logements?|housing|estate|cite|residence|ville nouvelle|new town|new city|city|quartier|parcelles?|assainies|viabilisees|sites?|services?|phase|extension|maisons?|immeubles?|social|sociaux|publics?|affordable|low|cost|scheme|opera\w+|lotissement|relogement|renovation|amelioration|urbaine?|nouveau|nouvelle)\b"
P = pd.read_parquet(S + '/base/cahf_programmes.parquet').reset_index(drop=True); X = pd.read_parquet(S + '/base/cahf_programmes_places.parquet'); deja = set(X[X.niveau.eq('quartier') & X.lat.notna()].programme); VI = X[X.niveau.eq('ville') & X.lat.notna()].groupby('programme')[['lat', 'lon']].first()
z = o[o.name.notna() & ~o.place.isin(['city'])].copy(); z['n'] = z.name.map(norm); I = collections.defaultdict(list)
for t in z.itertuples():
    ks = {t.n, re.sub(r' +', ' ', re.sub(MOU, ' ', t.n)).strip()}
    for k in ks:
        if len(k) >= 4 and not k.isdigit(): I[t.iso3, k].append(t)
km = lambda a, b, c, d: 111 * math.hypot(a - c, (b - d) * math.cos(math.radians(a))); O = []
for i, p in P.iterrows():
    if i in deja: continue
    try: q = json.loads(p.quartiers) if isinstance(p.quartiers, str) else []
    except ValueError: q = []
    nom = re.sub(r'\(.*?\)|,.*', ' ', str(p.nom)); ville = norm(p.ville) if isinstance(p.ville, str) else ''
    for x, sorte in [(x, 'quartier cité') for x in q] + [(nom, 'nom de l’opération')]:
        ks = [norm(x)] + ([re.sub(r' +', ' ', re.sub(MOU, ' ', norm(x))).strip()]); ks = [k for k in dict.fromkeys(ks) if len(k) >= 5 and k != ville and not k.isdigit()]; ok = False
        for k in ks:
            c = I.get((p.iso3, k), [])
            if i in VI.index: a, b = VI.loc[i]; c = [t for t in c if km(a, b, t.lat, t.lon) < 40]
            elif sorte != 'quartier cité' and len(k) < 7: continue
            if not c or any(km(c[0].lat, c[0].lon, t.lat, t.lon) > 3 for t in c): continue
            t = max(c, key=lambda t: (t.landuse == 'residential', t.surface_km2 if t.surface_km2 == t.surface_km2 else 0)); O.append((i, p.iso3, p.nom, 'quartier', t.name, t.lat, t.lon, t.surface_km2, t.id, sorte, 'avec ville' if i in VI.index else 'nom seul dans le pays')); ok = True; break
        if ok and sorte == 'nom de l’opération': break
R = pd.DataFrame(O, columns='programme iso3 nom niveau lieu lat lon surface_km2 id_osm par reserve'.split()).drop_duplicates(['programme', 'lieu']); R = R[R.lieu.map(norm) != R.programme.map(P.ville.map(norm))]; R.to_parquet(S + '/base/programmes_places_osm.parquet')
sans = set(X[X.lat.isna()].programme); print('programmes nouvellement placés au quartier :', R.programme.nunique(), '| dont sans aucune position avant :', len(set(R.programme) & sans), 'sur', len(sans)); print(R.sample(min(25, len(R)), random_state=4)[['iso3', 'nom', 'lieu', 'par', 'reserve']].to_string())
# le fichier des programmes placés garde une ligne par programme et par lieu : la position au quartier remplace celle de la ville ou du pays
X = X[~X.programme.isin(set(R.programme))]; N = R[['programme', 'iso3', 'nom', 'niveau', 'lieu', 'lat', 'lon']].assign(reserve='zone nommée d’OpenStreetMap (' + R.par + ', ' + R.reserve + ')'); X = pd.concat([X, N], ignore_index=True).sort_values('programme', kind='stable'); X.to_parquet(S + '/base/cahf_programmes_places.parquet'); print(X.drop_duplicates('programme').niveau.value_counts().to_dict())
