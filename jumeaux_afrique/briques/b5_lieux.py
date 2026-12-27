"""Brique 5 : répertoire des quartiers et lieux d'Afrique, avec toutes leurs écritures.
Usage : python b5_lieux.py <dossier_travail> <sortie.parquet>
Quartiers Overture + localités prises dans la ville + quartiers Wikidata + quartiers décrits par leurs habitants (SDI)."""
import sys, re, json, unicodedata, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from b5_pays import PAYS
T, sortie = sys.argv[1:3]
ISO = {v[0]: k for k, v in PAYS.items()}
def sans(x): return "".join(c for c in unicodedata.normalize("NFD", x) if unicodedata.category(c) != "Mn" or c > "\u0590")
ECR = [("lat", r"A-Za-zÀ-ɏḀ-ỿ"), ("ar", r"\u0600-\u06ff"), ("eth", r"\u1200-\u137f")]
ADM = re.compile(r"^(arrondissement|commune|commune d'arrondissement|département|sous-préfecture|préfecture d'arrondissements|préfecture|pachalik|municipality|municipio|município|district|sub-?county|ward|quartier|neighbou?rhood|bairro|cité|localité)\s+(?:(?:de la|de l'|de|du|des|d'|of|do|da)\s*)?", re.I)
def ecritures(noms):
    out = set()
    for n in noms:
        if not isinstance(n, str): continue
        for k, cl in ECR:
            for m in re.findall(r"[%s][%s0-9'’ʼ\-\. ]*" % (cl, cl), n):
                m = m.strip(" -.'’"); m = m.replace("’", "'").replace("ʼ", "'")
                if len(m) < 3: continue
                out.add(m); c = ADM.sub("", m).strip()
                if k == "lat" and len(c) >= 3: out.add(c[0].upper() + c[1:])
    return sorted(out)
def xyz(lon, lat):
    a, b = np.radians(lon), np.radians(lat); return np.c_[np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)] * 6371

d = pd.read_parquet(T + "/src/divisions.parquet"); d = d[d.country.isin(ISO)].copy(); d["iso3"] = d.country.map(ISO)
c = pd.read_parquet(T + "/base/cellules.parquet", columns=["lat", "lon", "urbain", "hab_10km"]); u = c[c.urbain == True]
arbre = cKDTree(xyz(u.lon.values, u.lat.values)); hab10 = u.hab_10km.values
# grandes villes
v = d[(d.subtype == "locality") & ((d["class"] == "city") | (d.population >= 1e5))].drop_duplicates(["iso3", "nom"]).reset_index(drop=True)
v["ecr"] = [ecritures([n] + [x[1] if len(x) > 1 else x[0] for x in (ns if ns is not None else [])]) for n, ns in zip(v.nom, v.noms)]
av = cKDTree(xyz(v.lon.values, v.lat.values)); print("villes", len(v))

q = d[d.subtype.isin(["macrohood", "neighborhood", "microhood"])].copy(); q["sorte"] = "quartier"
l = d[d.subtype.isin(["locality", "localadmin"])].copy(); dist, i = arbre.query(xyz(l.lon.values, l.lat.values)); l["h10"] = hab10[i]
l = l[(dist < 1.5) & ((l.h10 >= 150000) | (l["class"].isin(["town"])))]; l["sorte"] = "localité dans la ville"
w = [x for x in json.load(open(T + "/wd/lieux.json")) if x.get("c")]
W = pd.DataFrame({"iso3": [x["p"].rsplit("/", 1)[1] for x in w], "nom": [x.get("xLabel") for x in w], "wikidata": [x["x"].rsplit("/", 1)[1] for x in w], "c": [x["c"] for x in w]})
xy = W.c.str.extract(r"Point\(([-\d.eE]+) ([-\d.eE]+)\)").astype(float); W["lon"], W["lat"] = xy[0], xy[1]; W = W.dropna(subset=["lon", "nom"]); W = W[~W.nom.str.match(r"^Q\d+$")]
dv, iv = av.query(xyz(W.lon.values, W.lat.values)); W["iso3"] = v.iso3.values[iv]; W = W[dv < 400]; W["sorte"] = "quartier"; W["noms"] = None
S = []
SDI = {"kenya": "KEN", "tanzania": "TZA", "south africa": "ZAF", "nigeria": "NGA", "liberia": "LBR", "uganda": "UGA", "namibia": "NAM", "ghana": "GHA", "malawi": "MWI", "sierra leone": "SLE", "zambia": "ZMB", "zimbabwe": "ZWE", "swaziland": "SWZ"}
for x in open(T + "/sdi/quartiers.jsonl"):
    r = json.loads(x); m = re.search(r"Settlement:\s*\|([^|]+)", r["texte"]); g = r.get("geo") or []
    g = json.loads(g.replace("'", '"')) if isinstance(g, str) else g
    if m and g: S.append({"iso3": SDI.get(r["pays"].lower().replace("-", " ").replace("_", " ")), "nom": m.group(1).strip().title(), "lat": float(g[0][0]), "lon": float(g[0][1]), "sorte": "quartier précaire (SDI)", "noms": None, "id": "sdi:" + r["id"]})
S = pd.DataFrame(S)
# quartiers souvent cités par les chercheurs et absents des cartes ; position vide quand elle n'est pas sûre
import os
A = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "b5_ajouts.csv")); A["sorte"] = "quartier cité par la recherche"; A["noms"] = None; A["id"] = ["ajout:%s:%s" % t for t in zip(A.iso3, A.nom)]; A["ville_dite"] = A.ville
R = pd.concat([q, l, W, S, A], ignore_index=True)
R["ville_dite"] = R.ville_dite.where(R.ville_dite.notna(), None)
R = R[["ville_dite", "id", "iso3", "nom", "noms", "sorte", "subtype", "class", "population", "wikidata", "lon", "lat"]]
R["ecr"] = [ecritures([n] + ([x[1] if len(x) > 1 else x[0] for x in ns] if ns is not None and not isinstance(ns, float) else [])) for n, ns in zip(R.nom, R.noms)]
P = xyz(R.lon.fillna(0).values, R.lat.fillna(-60).values); vois = av.query_ball_point(P, 45)
vi = v.iso3.values; ve = v.ecr.values
R["villes"] = [sorted({e for j in L if vi[j] == p for e in ve[j]}) for L, p in zip(vois, R.iso3)]
dv, iv = av.query(P); R["ville"] = np.where((dv < 45) & (vi[iv] == R.iso3.values), v.nom.values[iv], None)
m = R.ville_dite.notna(); R.loc[m, "ville"] = R.ville_dite[m]; R["villes"] = [sorted(set(L) | {d}) if isinstance(d, str) else L for L, d in zip(R.villes, R.ville_dite)]
R = R[R.ecr.map(len) > 0].drop(columns="noms"); R.to_parquet(sortie)
v[["iso3", "nom", "ecr", "population", "lon", "lat"]].to_parquet(sortie.replace(".parquet", "_villes.parquet"))
print(len(R), R.sorte.value_counts().to_dict(), "pays", R.iso3.nunique(), "| avec ville", round(R.ville.notna().mean(), 2))
