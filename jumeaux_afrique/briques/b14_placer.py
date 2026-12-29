"""Brique 14 : place au quartier les programmes qui ne l'étaient pas, anciens et nouveaux, avec tous les noms de lieux déjà en base.
Usage : PYTHONPATH=pylib python3 -W ignore b14_placer.py <dossier_travail>   ->  base/r14_places.parquet
Règle : on ne devine pas. Nom identique (sans accents ni mots vides), à moins de 40 km de la ville citée, et un seul endroit possible (tous les points de ce nom tiennent dans 4 km).
Deuxième passe : même son ou écriture très proche (Imbaba / Embaba), à moins de 40 km de la ville, un seul endroit possible : « probable ».
Sans ville citée : seulement si le nom est long et n'existe qu'à un endroit du pays, et porte sur une zone bâtie nommée. Le point est le centre du lieu nommé, pas celui du chantier."""
import sys, re, os, json, glob, collections, unicodedata, numpy as np, pandas as pd
os.chdir(sys.argv[1]); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b11_placer import cle, son
import difflib, functools
VID = re.compile(r"(?i)\b(quartiers?|neighbou?rhoods?|bairros?|estates?|cit[ée]s?|city|housing|scheme|projet|project|programme|program|phase|logements?|lotissements?|r[ée]sidences?|social|sociaux|affordable|township|new town|ville nouvelle(?: de| d')?|nouvelle ville|extension|site|de|du|des|la|le|les|of|the|at|in|à|a)\b|\b(?:19|20)\d\d\b|\(.*?\)")
PETIT = {"centre", "center", "town", "nord", "sud", "est", "ouest", "north", "south", "east", "west", "airport", "aeroport", "centreville", "downtown", "medina", "plateau", "marche", "market", "gare", "station", "industrial", "zoneindustrielle"}
def cles(x):
    k = {cle(x), cle(re.sub(r"\(.*?\)", " ", str(x))), cle(VID.sub(" ", str(x)))}; return {z for z in k if len(z) > 3 and z not in PETIT and not z.isdigit()}
GEN = {"youth", "youthhousing", "youthhousinglogementspourlesjeunes", "mubarakyouthhousing", "logementsdelanationalhousingcorporation", "national", "nationalhousingcorporation", "workers", "public", "publics", "municipal", "salam", "alsalam", "nasser", "independence", "independance", "liberte", "unity", "hope", "peace", "newtown", "slum", "camp", "jeunes", "peri", "urbain", "urban"}
vide = lambda v: v is None or v != v or str(v).strip().lower() in ("", "nan", "none", "[]")
def lst(q):
    if vide(q): return []
    try: q = json.loads(q) if isinstance(q, str) and q[:1] == "[" else q
    except Exception: pass
    return [q] if isinstance(q, str) else [x for x in q if isinstance(x, str)]
# 1. tous les noms, avec leur sorte
G = collections.defaultdict(list)
def aj(iso, nom, lat, lon, s, idt=None, km2=None):
    if vide(nom): return
    for z in re.split(r"[/;]| - ", str(nom))[:4]:
        k = cle(z)
        if len(k) > 3: G[iso, k].append((lat, lon, s, idt, km2))
        k2 = cle(VID.sub(" ", z))
        if k2 != k and len(k2) > 4: G[iso, k2].append((lat, lon, s, idt, km2))
O = pd.read_parquet("base/osm_lieux.parquet"); ZB = O.landuse.isin(["residential", "commercial", "retail"]); O = O[ZB | O.place.isin(["suburb", "neighbourhood", "quarter", "village", "hamlet", "town", "city", "locality", "borough", "isolated_dwelling", "city_block", "island"])]
for c in ("name", "name_en", "name_fr", "name_pt", "name_latin"):
    if c in O:
        x = O[O[c].notna()]
        for a in zip(x.iso3, x[c], x.lat, x.lon, np.where(x.landuse.isin(["residential", "commercial", "retail"]), "zone", x.place.fillna("lieu")), x.id, x.surface_km2): aj(a[0], a[1], a[2], a[3], a[4], a[5], a[6])
R = pd.read_parquet("rech/repertoire.parquet")
for r in R.itertuples():
    for n in {r.nom, *[z for z in (r.ecr if r.ecr is not None else [])]}: aj(r.iso3, n, r.lat, r.lon, "quartier", r.id)
for r in pd.read_parquet("base/lieux_places.parquet").itertuples(): aj(r.iso3, r.nom, r.lat, r.lon, "lieu", r.code)
for r in pd.read_parquet("base/lieux_ocha.parquet").itertuples(): aj(r.iso3, r.nom, r.lat, r.lon, "lieu", None)
for r in pd.read_parquet("base/ensembles_logement.parquet").itertuples(): aj(r.iso3, r.nom, r.lat, r.lon, "zone", r.id, r.surface_km2)
# 2. les villes
A = pd.read_parquet("base/villes_africapolis.parquet"); V = {}
for r in A.sort_values("population_2015").itertuples():
    for z in re.split(r"[/;\[\]]", str(r.agglomeration_name)):      # deux villes du même nom : la plus peuplée
        k = (r.iso3, cle(z)); p = r.population_2015 if r.population_2015 == r.population_2015 else 0
        if k not in V or p > (V[k][2] or 0): V[k] = (r.latitude, r.longitude, p)
PL = pd.read_parquet("base/cahf_programmes_places.parquet")
# OpenStreetMap départage : si une ville (« city », sinon « town ») porte ce nom à plus de 12 km du point retenu, on prend la ville d'OpenStreetMap
OV = collections.defaultdict(list)
for r in O[O.place.isin(["city", "town"]) & O.name.notna()].itertuples():
    for c in ("name", "name_fr", "name_en", "name_pt", "name_latin"):
        for z in re.split(r"[/;]| - ", str(getattr(r, c, None) or "")):
            if cle(z): OV[r.iso3, cle(z)].append((r.place != "city", r.lat, r.lon))
km_ = lambda a, b: 111.2 * np.hypot(a[0] - b[0], (a[1] - b[1]) * np.cos(np.radians(a[0])))
MAIN = {("KEN", cle("Mavoko")): (-1.4561, 36.9783), ("RWA", cle("Kigali")): (-1.9500, 30.0588)}      # Mavoko = Athi River ; Kigali : centre-ville
def juste(k, p):
    if k in MAIN: return MAIN[k]
    c = OV.get(k)
    if not c or min(km_(p, z[1:]) for z in c) <= 12: return p
    v = [z for z in c if not z[0]] or c; return v[0][1:] if max(km_(v[0][1:], z[1:]) for z in v) < 12 else p      # une seule ville possible
for k in list(V): V[k] = (*juste(k, V[k][:2]), V[k][2])
for r in PL[PL.niveau.eq("ville") & PL.lat.notna()].itertuples():
    k = (r.iso3, cle(r.lieu)); p = juste(k, (r.lat, r.lon))
    if k in V and (V[k][2] or 0) > 100000 and km_(p, V[k]) > 60: continue      # le point d'Africapolis est le milieu de l'agglomération : il ne sert qu'à repérer un homonyme
    V[k] = (*p, None)
json.dump({f"{a}|{b}": [round(float(v[0]), 5), round(float(v[1]), 5)] for (a, b), v in V.items()}, open("inv/points_villes.json", "w"))
def villes(iso, t):
    if vide(t): return []
    m = [x for x in re.split(r"\s*(?:,|;|/| et | and | e )\s*", re.sub(r"\(.*?\)", " ", str(t))) if x.strip()] + re.findall(r"\((.*?)\)", str(t))
    return [V[iso, cle(x)][:2] for x in m if (iso, cle(x)) in V]
km = lambda a, b: 111.2 * np.hypot(a[0] - b[0], (a[1] - b[1]) * np.cos(np.radians(a[0])))
def place(iso, noms, vs, seul):
    for n, d_ou in noms:
        for k in sorted(cles(n), key=len, reverse=True):
            if (iso, k) in V or k in GEN: continue                       # nom d'une ville : ce n'est pas un quartier
            c = G.get((iso, k), [])
            if d_ou == "nom du programme": c = [z for z in c if z[2] in ("zone", "suburb", "neighbourhood", "quarter", "quartier", "borough")]
            if vs: c = [z for z in c if min(km(z, v) for v in vs) < 40]
            elif not (seul and len(k) >= 8): continue
            if not c: continue
            z = [x for x in c if x[2] == "zone"]; u = [x for x in c if x[2] in ("suburb", "neighbourhood", "quarter", "quartier", "borough")]
            for g, dit in ((c, ""), (u, "plusieurs lieux de ce nom : quartier gardé"), (z, "plusieurs lieux de ce nom : zone bâtie gardée")):
                if not g or (not vs and not z): continue
                m = (float(np.median([x[0] for x in g])), float(np.median([x[1] for x in g])))
                if max(km(x, m) for x in g) <= 4:
                    b = max(z, key=lambda x: x[4] or 0) if z else g[0]; return {"lieu": n, "lat": m[0], "lon": m[1], "d_ou": d_ou, "osm_id": b[3], "surface_km2": b[4] if z else None, "reserve": dit or None, "sur": "sûr" if vs and not dit else "probable"}
    return None
ART = re.compile(r"^(?:el|al|ad|ar|as|at|az|ez|an|esh|ash|es)(?=.{4})"); ORD = [("sixth", "6"), ("6th", "6"), ("tenth", "10"), ("10th", "10"), ("fifteenth", "15"), ("15th", "15"), ("first", "1"), ("octobre", "october"), ("6of", "6"), ("10of", "10")]
@functools.lru_cache(None)
def phon(k):
    for a, b in ORD: k = k.replace(a, b)
    return son(ART.sub("", k)).replace("e", "i").replace("u", "o")
PA = {}
def autour(iso, vs):
    if iso not in PA:
        L = [(k[1], *z) for k, v in G.items() if k[0] == iso for z in v]; PA[iso] = (L, np.array([(z[1], z[2]) for z in L], dtype=float).reshape(-1, 2))
    L, a = PA[iso]; o = set()
    for v in vs: o |= set(np.where(111.2 * np.hypot(a[:, 0] - v[0], (a[:, 1] - v[1]) * np.cos(np.radians(v[0]))) < 40)[0].tolist())
    return [L[i] for i in o]
def proche(iso, noms, vs):
    pts = autour(iso, vs) if vs else []
    for n, d_ou in noms:
        for k in sorted(cles(n), key=len, reverse=True):
            if len(k) < 5 or (iso, k) in V or k in GEN or (k != cle(n) and len(k) < 7): continue
            f = phon(k); c = [z for z in pts if len(f) > 3 and phon(z[0]) == f] or [z for z in pts if len(k) > 6 and abs(len(z[0]) - len(k)) < 3 and z[0][:1] == k[:1] and not re.search(r"\d", z[0] + k) and difflib.SequenceMatcher(None, z[0], k).ratio() >= .9]
            if not c or len({phon(z[0]) for z in c}) > 2: continue
            m = (float(np.median([x[1] for x in c])), float(np.median([x[2] for x in c])))
            if max(km(x[1:3], m) for x in c) <= 4: return {"lieu": n, "lat": m[0], "lon": m[1], "d_ou": d_ou, "osm_id": c[0][4], "surface_km2": None, "reserve": "écriture proche : " + c[0][0], "sur": "probable"}
    return None
out = []
def passe(table, i, r, deja):
    if deja: return
    q = [(x, "quartier cité") for x in lst(r.get("quartiers")) + ([r["quartier"]] if not vide(r.get("quartier")) else [])]
    n = [(x, "nom du programme") for x in [r["nom"], *lst(r.get("anciens_noms"))] if not vide(x)] if str(r.get("type")) in ("logements construits", "ville nouvelle", "parcelles viabilisées", "location", "relogement", "None", "nan") else []
    vs = villes(r["iso3"], r.get("ville") if not vide(r.get("ville")) else ", ".join(lst(r.get("villes"))))
    trouve = [p for x in q if (p := place(r["iso3"], [x], vs, False))] or ([p] if (p := place(r["iso3"], n, vs, True)) else [])
    if not trouve and vs: trouve = [p for x in q if (p := proche(r["iso3"], [x], vs))]
    for p in trouve: out.append({"table": table, "ligne": i, "iso3": r["iso3"], "nom": r["nom"], "niveau": "quartier", **p})
    if not trouve and not vs and not vide(r.get("ville")) and table != "cahf_programmes":      # petite ville absente d'Africapolis : point d'OpenStreetMap, s'il n'y en a qu'un
        c = OV.get((r["iso3"], cle(str(r["ville"]))), []); vs = [c[0][1:]] if c and max(km_(c[0][1:], z[1:]) for z in c) < 12 else []
    if not trouve and vs and table != "cahf_programmes": out.append({"table": table, "ligne": i, "iso3": r["iso3"], "nom": r["nom"], "niveau": "ville", "lieu": r.get("ville"), "lat": vs[0][0], "lon": vs[0][1], "d_ou": "ville citée", "sur": "sûr"})
E0 = pd.read_parquet("base/cahf_programmes.parquet").reset_index(drop=True); fait = set(PL[PL.niveau.eq("quartier")].programme)
for i, r in E0.iterrows(): passe("cahf_programmes", i, r.to_dict(), i in fait or not vide(r.proche_de))
W = pd.read_parquet("base/programmes_logement.parquet").reset_index(drop=True)
for i, r in W.iterrows(): passe("programmes_logement", i, r.to_dict(), False)
if os.path.exists("base/r14_programmes.parquet"):
    N = pd.read_parquet("base/r14_programmes.parquet").reset_index(drop=True)
    for i, r in N.iterrows():
        d = r.to_dict()
        if d.get("lat") == d.get("lat") and d.get("lat") is not None and d.get("precision") == "quartier": out.append({"table": "r14_programmes", "ligne": i, "iso3": r.iso3, "nom": r.nom, "niveau": "quartier", "lieu": r.nom, "lat": r.lat, "lon": r.lon, "d_ou": "position donnée par la source", "sur": "sûr"})
        else: passe("r14_programmes", i, d, False)
X = pd.DataFrame(out); X.to_parquet("base/r14_places.parquet"); print(X.groupby(["table", "niveau", "sur"]).ligne.nunique().to_string()); print("noms", len(G))
