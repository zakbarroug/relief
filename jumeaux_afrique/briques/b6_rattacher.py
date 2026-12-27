"""Brique 6 : place sur la carte les quartiers cités par les constats et les programmes.
Usage : python b6_rattacher.py <dossier_travail>
Ajoute à base/trajectoires.parquet, base/cahf_programmes.parquet et base/programmes_logement.parquet la table base/lieux_cites.parquet
(une ligne = un quartier cité par un constat ou un programme). Règle : même pays, même nom, et ville cohérente ; un nom présent à plusieurs endroits sans ville pour trancher reste sans position."""
import sys, os, re, json, collections, unicodedata, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(sys.argv[1]); from b6_bourgs import bourg, PETITS
import types
def norm(x):
    x = "".join(c for c in unicodedata.normalize("NFD", str(x)) if unicodedata.category(c) != "Mn").lower()
    x = re.sub(r"\((.*?)\)", " ", x); x = re.sub(r"[\W_]+", " ", x).strip()
    return re.sub(r"^(quartier|cite|commune de|commune|bairro|township|ville nouvelle|new town|ksar) (d |de |du |des |la |le )?|( township| estate| informal settlement| slum| settlement| new town| neighbourhood)$", "", x).strip()
R = pd.read_parquet("rech/repertoire.parquet"); I = collections.defaultdict(list)
def ecr(v):
    if isinstance(v, (list, tuple, np.ndarray)):
        for y in v: yield from ecr(y)
    elif isinstance(v, dict):
        for y in v.values(): yield from ecr(y)
    elif isinstance(v, str) and v: yield v
for r in R.itertuples():
    for n in {norm(z) for z in [r.nom, *ecr(r.ecr)]} - {""}: I[r.iso3, n].append(r)
A = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "b5_ajouts.csv"))
for r in A.itertuples(): I[r.iso3, norm(r.nom)].append(r)
GRANDES = {(r.iso3, norm(z)) for r in R.itertuples() for v in (r.ville, r.villes, r.ville_dite) for z in ecr(v)} - {(p, n) for p, n in [("ZAF", "soweto"), ("ZAF", "khayelitsha"), ("ZAF", "tembisa"), ("ZAF", "mitchells plain"), ("SEN", "pikine")]}   # grands quartiers comptés comme des villes par la source
def km(a, b): return 111 * np.hypot(a.lat - b.lat, (a.lon - b.lon) * np.cos(np.radians(a.lat)))
def place(p, q, ville):
    C = I.get((p, norm(q)), []); v = norm(ville or "")
    if (p, norm(q)) in GRANDES: return None, "ville entière"
    if not C:
        # localité du même nom : dans un petit pays, ou à moins de 40 km de la ville citée
        o = bourg(p, norm(q)); w = bourg(p, norm(re.split(r"\s*[,;/]\s*", ville)[0])) if v else None
        if o and ((w and 111 * np.hypot(o[0] - w[0], (o[1] - w[1]) * np.cos(np.radians(o[0]))) < 40) or (not v and p in PETITS)):
            return (None, "ville entière") if o[2] >= 2 else (types.SimpleNamespace(nom=q, lat=o[0], lon=o[1]), "placé, localité du même nom")
        # sous-quartier (« Farcha Résidentiel », « Chagoua 1 et 2 ») : position du quartier parent, signalée comme approchée
        m = re.sub(r"( (administratif|traditionnel|residentiel|industriel|ancien|nouveau|nord|sud|est|ouest|centre|north|south|east|west|extension|phase|expansao|i{1,3}|iv|v|\d+[a-z]?|et|and))+$", "", norm(q))
        if v and m != norm(q) and len(m) > 3 and (p, m) in I and (p, m) not in GRANDES:
            c, s = place(p, m, ville)
            if c is not None: return c, "placé, quartier parent"
        return None, "nom absent du répertoire"
    vv = lambda r: " ".join(norm(z) for z in [*ecr(getattr(r, "ville", None)), *ecr(getattr(r, "villes", None)), *ecr(getattr(r, "ville_dite", None))])
    if v:
        # la ville citée doit être celle du lieu, ou à moins de 40 km d'un lieu de ce nom
        T_ = [t for x in re.split(r"\s*[,;/]\s*", ville) for t in I.get((p, norm(x)), [])]
        D = [r for r in C if any(w and w in vv(r) for w in [norm(x) for x in re.split(r"\s*[,;/]\s*", ville)]) or any(km(r, t) < 40 for t in T_)]
        if D: C = D
        elif T_ or len(C) > 1: return None, "autre ville"
        else: return None, "ville citée inconnue, à vérifier"
    if max(km(C[0], r) for r in C) > 15: return None, "nom présent à plusieurs endroits"
    return C[0], "placé" if v else "placé, ville non citée"
L = []
def lire(x):
    if x is None or (isinstance(x, float) and np.isnan(x)): return []
    try: y = json.loads(x)
    except Exception: y = [x]
    return [z for z in (y if isinstance(y, list) else [y]) if isinstance(z, str) and z.strip() and z.strip().lower() not in ("nan", "none")]
for f, nom, col in (("trajectoires", "programme", "ville"), ("cahf_programmes", "nom", "ville"), ("programmes_logement", "nom", "villes")):
    d = pd.read_parquet(f"base/{f}.parquet").reset_index(drop=True)
    for i, r in d.iterrows():
        v = ", ".join(lire(r.get(col))); Q = lire(r.get("quartiers"))
        if f == "cahf_programmes" and not Q: Q = [r["nom"]] if place(r.iso3, r["nom"], v)[0] is not None and v else []
        for q in Q:
            q1 = re.split(r",| \(", q)[0]; m = re.search(r"\(([^)]+)\)", q); w = v
            # « Manzese (Dar es Salaam) » : la ville écrite entre parenthèses est la bonne, si c'est bien une ville connue
            if m and ((r.iso3, norm(m[1])) in GRANDES or bourg(r.iso3, norm(m[1]))): w = m[1]
            c, s = place(r.iso3, q1, w); L.append((f, i, r.iso3, r.get(nom), q, w, None if c is None else c.nom, None if c is None else float(c.lat), None if c is None else float(c.lon), s))
# faits chiffrés propres à un quartier : « Quartier (Ville) » ou « Quartier, Ville »
d = pd.read_parquet("base/cahf_faits.parquet").reset_index(drop=True)
for i, r in d[d.lieu.ne("pays entier")].iterrows():
    m = re.match(r"(.+?)\s*(?:\((.+)\)|,\s*(.+))$", str(r.lieu))
    if m: c, s = place(r.iso3, m[1], m[2] or m[3]); L.append(("cahf_faits", i, r.iso3, None, m[1], m[2] or m[3], None if c is None else c.nom, None if c is None else float(c.lat), None if c is None else float(c.lon), s))
X = pd.DataFrame(L, columns=["table", "ligne", "iso3", "programme", "quartier_cite", "ville_citee", "lieu", "lat", "lon", "statut"]); X.to_parquet("base/lieux_cites.parquet")
print(X.groupby(["table", "statut"]).size().to_string()); ok = X[X.lat.notna()]
print("quartiers cités", X.groupby(["iso3", "quartier_cite"]).ngroups, "| placés", ok.groupby(["iso3", "lieu"]).ngroups, "dans", ok.iso3.nunique(), "pays | constats avec un quartier placé", ok[ok.table == "trajectoires"].ligne.nunique())
