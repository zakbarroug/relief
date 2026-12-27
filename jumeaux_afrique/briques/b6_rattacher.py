"""Brique 6 : place sur la carte les quartiers cités par les constats et les programmes.
Usage : python b6_rattacher.py <dossier_travail>
Ajoute à base/trajectoires.parquet, base/cahf_programmes.parquet et base/programmes_logement.parquet la table base/lieux_cites.parquet
(une ligne = un quartier cité par un constat ou un programme). Règle : même pays, même nom, et ville cohérente ; un nom présent à plusieurs endroits sans ville pour trancher reste sans position."""
import sys, os, re, json, collections, unicodedata, numpy as np, pandas as pd
os.chdir(sys.argv[1])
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
    if not C: return None, "nom absent du répertoire"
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
            q1 = re.split(r",| \(", q)[0]; c, s = place(r.iso3, q1, v); L.append((f, i, r.iso3, r.get(nom), q, v, None if c is None else c.nom, None if c is None else float(c.lat), None if c is None else float(c.lon), s))
X = pd.DataFrame(L, columns=["table", "ligne", "iso3", "programme", "quartier_cite", "ville_citee", "lieu", "lat", "lon", "statut"]); X.to_parquet("base/lieux_cites.parquet")
print(X.groupby(["table", "statut"]).size().to_string()); ok = X[X.lat.notna()]
print("quartiers cités", X.groupby(["iso3", "quartier_cite"]).ngroups, "| placés", ok.groupby(["iso3", "lieu"]).ngroups, "dans", ok.iso3.nunique(), "pays | constats avec un quartier placé", ok[ok.table == "trajectoires"].ligne.nunique())
