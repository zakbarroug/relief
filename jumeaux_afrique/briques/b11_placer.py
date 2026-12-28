"""Brique 11 : placer sur la carte les localités des recensements (nom + parents administratifs), avec les lieux nommés d'OpenStreetMap (exports HOT/HDX, licence ODbL).
Usage : python3 -I b11_placer.py <dossier de travail> [ISO3,ISO3]
->  base/osm_lieux.parquet (lieux nommés et zones d'habitation, Afrique), base/localites_placees.parquet, inv/controle_placement.csv
Règle : on ne devine pas. « sûr » = même nom, même département ou commune. « probable » = nom presque identique dans la bonne commune, ou même nom seul dans la bonne région.
« nom unique » = aucun parent à comparer, mais le nom n'existe qu'une fois des deux côtés. Sinon, la localité prend le centre de sa commune (precision = commune), ou reste sans position."""
import sys, re, os, glob, math, unicodedata, collections
from concurrent.futures import ProcessPoolExecutor
import pandas as pd, numpy as np, struct
S = sys.argv[1]; O = S + '/neuf/osm_lieux/f/'
AR = re.compile('[\u0600-\u06ff]')
def cle(t):
    t = str(t)
    if AR.search(t): return re.sub(r'[^\u0621-\u064a0-9]', '', re.sub('[ىي]', 'ي', re.sub('[أإآٱ]', 'ا', t.replace('ة', 'ه').replace('ـ', '').replace('ؤ', 'و').replace('ئ', 'ي'))))
    t = t.lower().replace('ɓ', 'b').replace('ɗ', 'd').replace('ŋ', 'n').replace('ñ', 'n').replace('ɛ', 'e').replace('ɔ', 'o').replace('œ', 'oe').replace('ø', 'o')
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode())
SOU = [('ph', 'f'), ('tch', 'c'), ('ch', 'c'), ('sh', 'c'), ('dj', 'j'), ('di(?=[aou])', 'j'), ('ti(?=[aou])', 'c'), ('gu(?=[eiy])', 'g'), ('qu', 'k'), ('ck', 'k'), ('kh', 'k'), ('c(?=[aouklr]|$)', 'k'), ('q', 'k'), ('oo', 'u'), ('ou', 'u'), ('w', 'u'), ('ee', 'i'), ('y', 'i'), ('ij', 'i'), ('x', 's'), ('z', 's'), ('h', ''), (r'(.)\1+', r'\1'), ('(?<=.{3})[es]$', '')]
def son(k):
    if AR.search(k): return k.replace('ا', '') if len(k) > 5 else k
    for a, b in SOU: k = re.sub(a, b, k)
    return k
VIDE = re.compile(r"(?i)\b(commune|communaute rurale|c\.?r\.?|c\.?u\.?|c\.?a\.?|departement|arrondissement|region|cercle|sector|secteur|prefecture|province|wilaya|zone|wereda|woreda|rural|urban|urbain|town|state|county|payam|sub[- ]?county|town council|municipal|municipality|division|district council|district|city council|city|council|ville|de la|de|du|des|d['’]|l['’]|la|le)\b")
def parents(t):
    r = []
    for x in str(t).split('>'):
        x = x.strip()
        if not x: continue
        y = unicodedata.normalize('NFKD', x).encode('ascii', 'ignore').decode() if not AR.search(x) else x
        k = cle(VIDE.sub(' ', y)) or cle(x); r.append(son(k))
    return [x for x in r if len(x) > 2]
def noms(t):
    """un nom OSM peut réunir plusieurs écritures : « اولاد داود Oulad Daoud »"""
    t = str(t); r = [t] + re.split(r'[/;()]| - ', t)
    if AR.search(t): r += [' '.join(re.findall('[\u0600-\u06ff]+', t)), re.sub('[^\x20-\u024f]+', ' ', t)]
    return {cle(x) for x in r if len(cle(x)) > 2}
def lit_osm(p):
    f = O + p + '.parquet'
    if not os.path.exists(f): return None
    x = pd.read_parquet(f); b = pd.DataFrame(list(x['bbox'])); x['lon'] = (b.xmin + b.xmax).values / 2; x['lat'] = (b.ymin + b.ymax).values / 2
    def aire(g):                                               # surface d'un polygone WKB, en km² (projection locale)
        g = bytes(g); o = '<' if g[0] else '>'; ty = struct.unpack(o + 'I', g[1:5])[0] % 1000
        if ty not in (3, 6): return np.nan
        pos, tot, n = 5, 0., 1
        if ty == 6: n = struct.unpack(o + 'I', g[5:9])[0]; pos = 9
        for _ in range(n):
            if ty == 6: pos += 5
            nr = struct.unpack(o + 'I', g[pos:pos + 4])[0]; pos += 4
            for i in range(nr):
                m = struct.unpack(o + 'I', g[pos:pos + 4])[0]; pos += 4; c = np.frombuffer(g, dtype=o + 'f8', count=2 * m, offset=pos).reshape(-1, 2); pos += 16 * m
                X = (c[:, 0] - c[0, 0]) * 111.32 * math.cos(math.radians(c[0, 1])); Y = (c[:, 1] - c[0, 1]) * 110.57; a = abs(np.dot(X[:-1], Y[1:]) - np.dot(X[1:], Y[:-1])) / 2; tot += a if i == 0 else -a
        return tot
    x['surface_km2'] = [aire(g) for g in x['geom']]; x.insert(0, 'iso3', p)
    g = [c for c in ('iso3', 'id', 'name', 'name_en', 'name_fr', 'name_ar', 'name_pt', 'name_latin', 'place', 'landuse', 'population', 'adm1_name', 'adm2_name', 'adm3_name', 'adm4_name', 'lon', 'lat', 'surface_km2') if c in x]
    return x[g]
def km(a, b, c, d): return 111 * math.hypot((a - c) * math.cos(math.radians(b)), b - d)
MEME = {'TUN': 4, 'TZA': 3, 'ZWE': 3, 'CIV': 3, 'TGO': 3}           # pays où le recensement et les contours officiels ont le même niveau
def pays(a):
    p, L, lim = a; x = lit_osm(p); lim = lim.reset_index(drop=True); LP = [[son(cle(VIDE.sub(' ', str(v))) or cle(v)) for v in r if isinstance(v, str)] for r in lim[['adm1', 'adm2', 'adm3']].values]
    LN = [{son(cle(VIDE.sub(' ', str(v))) or cle(v)) for v in r if isinstance(v, str)} for r in lim[['nom', 'nom_local']].values]; ou = collections.defaultdict(list); fin = collections.defaultdict(list); ln = lim.niveau.values
    for i in range(len(lim)):
        for k in LN[i]:
            if ln[i] >= 2: ou[k].append(i)
        if MEME.get(p) == ln[i]:
            if p == 'ZWE': fin[son(cle(VIDE.sub(' ', str(lim.adm2[i])))) + '#' + str(lim.nom[i])].append(i)
            else: [fin[k].append(i) for k in LN[i]]
    if x is None or L is None or not len(L): return x, None, None
    q = x[x.name.notna() & (x.place.notna() | x.landuse.eq('residential'))].reset_index(drop=True); A = [c for c in ('adm1_name', 'adm2_name', 'adm3_name', 'adm4_name') if c in q]
    dur, mou = collections.defaultdict(set), collections.defaultdict(set); adm = [[(i + 1, son(cle(VIDE.sub(' ', str(v))) or cle(v))) for i, v in enumerate(r) if isinstance(v, str)] for r in q[A].values]
    C = [c for c in ('name', 'name_en', 'name_fr', 'name_ar', 'name_pt', 'name_latin') if c in q]
    for i, r in enumerate(q[C].values):
        for v in r:
            if isinstance(v, str):
                for k in noms(v): dur[k].add(i); mou[son(k)].add(i)
    lon, lat = q.lon.values, q.lat.values
    centre = collections.defaultdict(list)                      # commune -> positions de ses lieux
    for i, a_ in enumerate(adm):
        for n, k in a_:
            if n >= 2: centre[k, n].append(i)
    recens = collections.Counter(cle(n) for n in L.drop_duplicates(['nom', 'parents']).nom); R = []; niv = {(a_, b_): c_ for a_, b_, c_ in L[['nom', 'parents', 'niveau']].values}
    ancre = {}
    if p == 'MAR':                                              # parents en arabe, limites en français : la commune est d’abord cherchée comme lieu nommé
        gros = q.place.isin(['city', 'town', 'village', 'suburb']).values
        for par in L.parents.dropna().unique():
            k = cle(str(par).split('>')[-1]); c = [i for i in dur.get(k, ()) if gros[i]]
            if c and all(km(lon[c[0]], lat[c[0]], lon[j], lat[j]) < 5 for j in c): ancre[par] = c[0]
    def un(c):                                                  # les candidats sont-ils un seul lieu (à moins de 3 km) ?
        c = sorted(c); return c[0] if all(km(lon[c[0]], lat[c[0]], lon[j], lat[j]) < 3 for j in c[1:]) else None
    for nom, par in L[['nom', 'parents']].drop_duplicates().values:
        k = cle(nom); P = parents(par); sp = set(P); res = None
        def note(i): return max([n for n, v in adm[i] if v in sp] or [0])
        kf = (son(cle(VIDE.sub(' ', re.sub(r', ward.*', '', str(nom))))) + '#' + re.sub(r'.*ward *', '', str(nom))) if p == 'ZWE' else son(cle(VIDE.sub(' ', str(nom))) or k); c = fin.get(kf, ()) if niv.get((nom, par)) != 'village' else ()
        if c:
            z = {i: sum(v in sp for v in LP[i]) for i in c}; m = max(z.values()); c = [i for i in c if z[i] == m]
            if len(c) == 1 and (m >= 1 or (p == 'CIV' and recens[k] == 1)): i = c[0]; R.append((nom, par, lim.lon[i], lim.lat[i], 'contour', 'sûr' if m else 'probable', lim.code[i], None, None, lim.surface_km2[i])); continue
        if par in ancre and len(k) > 3:
            a_ = ancre[par]; c = [i for i in dur.get(k, ()) if km(lon[a_], lat[a_], lon[i], lat[i]) < 25]
            if c and un(c) is not None: j = un(c); R.append((nom, par, lon[j], lat[j], 'lieu', 'probable', q.id[j], q.place[j] if isinstance(q.place[j], str) else 'zone d’habitation', None, None)); continue
        for quoi, c in (('dur', dur.get(k, ())), ('mou', mou.get(son(k), ()))):
            if not c or len(k) < 3: continue
            s = {i: note(i) for i in c}; m = max(s.values())
            if m == 0: continue
            j = un([i for i in c if s[i] == m])
            if j is not None: res = (j, 'sûr' if quoi == 'dur' and m >= 2 else 'probable'); break
        if res is None and len(k) >= 7 and recens[k] == 1 and k in dur:
            j = un(dur[k])
            if j is not None and (not P or not any(v in sp for i in range(0, len(adm), max(1, len(adm) // 400)) for _, v in adm[i])): res = (j, 'nom unique')
        if res: j = res[0]; R.append((nom, par, lon[j], lat[j], 'lieu', res[1], q.id[j], q.place[j] if isinstance(q.place[j], str) else 'zone d’habitation', None, None)); continue
        for v in reversed(P):                                   # à défaut : le centre de la commune
            c = ou.get(v, ())
            if c:
                z = {i: (sum(w in sp for w in LP[i]), ln[i]) for i in c}; m = max(z.values()); c = [i for i in c if z[i] == m]
                if len(c) == 1:
                    i = c[0]; ray = math.sqrt((lim.surface_km2[i] or 0) / math.pi)
                    if ray <= 40: R.append((nom, par, lim.lon[i], lim.lat[i], 'commune' if ray <= 12 else 'arrondissement', 'centre de la commune ou de l’arrondissement', lim.code[i], None, round(ray, 1), None)); break
            n = next((n for n in (4, 3, 2) if len(centre.get((v, n), ())) >= 1), None)
            if n:
                c = centre[v, n]; mx, my = float(np.median(lon[c])), float(np.median(lat[c])); ray = float(np.percentile([km(lon[i], lat[i], mx, my) for i in c], 80)); 
                if ray <= 40: R.append((nom, par, mx, my, 'commune' if ray <= 12 else 'arrondissement', 'centre de la commune ou de l’arrondissement', None, None, round(ray, 1), None))
                break
    r = pd.DataFrame(R, columns='nom parents lon lat precision surete code_ou_id type_osm rayon_km surface_km2'.split()); r.insert(0, 'iso3', p)
    # essai de fiabilité : parmi les noms uniques des deux côtés, combien tombent dans la bonne région quand on peut le vérifier ?
    bon = tot = 0
    for nom, par in L[['nom', 'parents']].drop_duplicates().values:
        k = cle(nom)
        if len(k) >= 7 and recens[k] == 1 and k in dur:
            j = un(dur[k]); sp = set(parents(par))
            if j is not None and sp: tot += 1; bon += any(v in sp for _, v in adm[j])
    return x, r, (bon, tot)
if __name__ == '__main__':
    L = pd.concat([pd.read_parquet(S + '/base/localites_recensees.parquet'), pd.read_parquet(S + '/base/localites_nat5.parquet')], ignore_index=True); L = L[L.nom.notna()]
    P = sorted(f[:-8] for f in os.listdir(O) if f.endswith('.parquet')); choix = sys.argv[2].split(',') if len(sys.argv) > 2 else P
    A = pd.read_parquet(S + '/base/limites_admin.parquet'); Z = A.iloc[:0]; A = dict(list(A.groupby('iso3'))); G = dict(list(L.groupby('iso3'))); X, R, B = [], [], []
    with ProcessPoolExecutor(4) as e:
        for p, (x, r, t) in zip(choix, e.map(pays, [(p, G.get(p), A.get(p, Z)) for p in choix])):
            if x is not None: X.append(x)
            if r is not None: R.append(r); n = G[p].drop_duplicates(['nom', 'parents']); s = r.surete.value_counts(); B.append((p, len(n), int(r.precision.eq('contour').sum()), *[int(s.get(k, 0)) for k in ('sûr', 'probable', 'nom unique', 'centre de la commune ou de l’arrondissement')], t[0], t[1]))
    B = pd.DataFrame(B, columns='iso3 localites contour sur probable nom_unique centre_commune essai_bon essai_total'.split()); print(B.to_string())
    if len(sys.argv) > 2: sys.exit()
    B.to_csv(S + '/inv/controle_placement.csv', index=False); X = pd.concat(X, ignore_index=True); X['population'] = pd.to_numeric(X.population, errors='coerce'); X.to_parquet(S + '/base/osm_lieux.parquet'); r = pd.concat(R, ignore_index=True)
    faible = set(B[(B.essai_total >= 20) & (B.essai_bon < .85 * B.essai_total)].iso3); r = r[~(r.iso3.isin(faible) & r.surete.eq('nom unique'))]; print('« nom unique » refusé (moins de 85 % de bonnes régions) :', sorted(faible))
    m = L.merge(r, on=['iso3', 'nom', 'parents'], how='left'); m['precision'] = m.precision.fillna('sans position'); m.to_parquet(S + '/base/localites_placees.parquet')
    print(len(X), 'objets OSM ;', int((X.name.notna() & X.place.notna()).sum()), 'lieux nommés ;', int(X.landuse.eq('residential').sum()), 'zones d’habitation'); print(m.groupby('iso3').precision.value_counts().unstack(fill_value=0).to_string())
