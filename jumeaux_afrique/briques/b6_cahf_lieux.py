"""Brique 6 : place les programmes de l'annuaire CAHF, au quartier si possible, sinon à la ville, sinon au pays.
Usage : python b6_cahf_lieux.py <dossier_travail>   (après b6_cahf_base.py et b6_rattacher.py)
Écrit base/cahf_programmes_places.parquet : une ligne par programme et par lieu, avec « niveau » (quartier, ville, région, pays).
Les cas que la machine ne sait pas lire sont dans b6_lieux_a_la_main.csv, avec une note. Région : position de son centre ou de sa capitale, jamais celle du chantier."""
import sys, os, re, json, collections, unicodedata, numpy as np, pandas as pd
os.chdir(sys.argv[1]); ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
def norm(x): return re.sub(r"[\W_]+", " ", "".join(c for c in unicodedata.normalize("NFD", str(x)) if unicodedata.category(c) != "Mn").lower()).strip()
def ecr(v):
    if isinstance(v, (list, tuple, np.ndarray)):
        for y in v: yield from ecr(y)
    elif isinstance(v, str) and v: yield v
R = pd.read_parquet("rech/repertoire.parquet"); C = pd.read_parquet("base/quartiers.parquet", columns=["id", "hab_10km", "centre_km"]).set_index("id")
# centre d'une ville : médiane des quartiers rattachés à cette ville, en gardant ceux du cœur dense
V = collections.defaultdict(list)
for r in R[R.sorte == "quartier"].itertuples():
    for n in {norm(z) for v in (r.ville, r.ville_dite) for z in ecr(v)} - {""}: V[r.iso3, n].append((r.lat, r.lon))
W = collections.defaultdict(list)
for r in R[R.sorte == "quartier"].itertuples():
    for n in {norm(z) for z in ecr(r.villes)} - {""}: W[r.iso3, n].append((r.lat, r.lon))
N = collections.defaultdict(list)
for r in R.itertuples():
    for n in {norm(z) for z in [r.nom, *ecr(r.ecr)]} - {""}: N[r.iso3, n].append((r.lat, r.lon))
VO = {"addis abeba": "addis ababa", "le caire": "cairo", "le cap": "cape town", "alger": "algiers", "tunis": "tunis", "mogadiscio": "mogadishu", "khartoum": "khartoum", "ville du cap": "cape town", "alexandrie": "alexandria", "n djamena": "n djamena", "nouvelle capitale administrative": "new administrative capital", "zouerate": "zouerat", "massaoua": "massawa"}
from b6_bourgs import bourg, PETITS
AJ = pd.read_csv(os.path.join(ICI, "b6_villes.csv")) if os.path.exists(os.path.join(ICI, "b6_villes.csv")) else pd.DataFrame(columns=["iso3", "ville", "lat", "lon"]); AJ = {(a.iso3, norm(a.ville)): (a.lat, a.lon) for a in AJ.itertuples()}
def ville(p, x):
    n = norm(re.sub(r"\(.*?\)", " ", x)); n = VO.get(n, n)
    if (p, n) in AJ: return (*AJ[p, n], "")
    b = bourg(p, n)
    if b: return b[0], b[1], "" if b[2] >= 2 else "petit lieu, position à vérifier"
    for I in (V, W, N):
        z = I.get((p, n)) or I.get((p, n.replace(" city", "")))
        if z:
            a = np.array(z); m = np.median(a, axis=0); d = 111 * np.hypot(a[:, 0] - m[0], a[:, 1] - m[1])
            if I is N and d.max() > 25: return None   # plusieurs lieux de ce nom : on ne choisit pas
            return m[0], m[1], "centre estimé d'après ses quartiers"
    return None
P = pd.read_parquet("base/cahf_programmes.parquet").reset_index(drop=True); Q = pd.read_parquet("base/lieux_cites.parquet"); Q = Q[(Q.table == "cahf_programmes") & Q.lat.notna()]
vide = lambda v: v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip().lower() in ("", "nan", "none")
L, rate = [], collections.Counter(); MAIN = {k: g for k, g in pd.read_csv(os.path.join(ICI, "b6_lieux_a_la_main.csv")).groupby(["iso3", "nom"])}; vus = set()
for i, r in P.iterrows():
    base = {"programme": i, "iso3": r.iso3, "nom": r.nom}; q = Q[Q.ligne == i]
    if len(q): L += [{**base, "niveau": "quartier", "lieu": z.lieu, "lat": z.lat, "lon": z.lon} for z in q.itertuples()]; continue
    if (r.iso3, r.nom) in MAIN: vus.add((r.iso3, r.nom)); L += [{**base, "niveau": z.niveau, "lieu": z.lieu, "lat": z.lat, "lon": z.lon, "reserve": "à la main" + (" : " + z.note if isinstance(z.note, str) else "")} for z in MAIN[r.iso3, r.nom].itertuples()]; continue
    ok = False
    # le quartier cité porte le nom d'une localité : on l'accepte dans un petit pays, ou à moins de 40 km de la ville citée
    vc = None if vide(r.ville) else ville(r.iso3, re.split(r",|;|/", re.sub(r"\(.*?\)", " ", r.ville))[0])
    for x in ([] if vide(r.quartiers) else json.loads(r.quartiers)):
        c = bourg(r.iso3, norm(x)) or bourg(r.iso3, re.sub(r" \d+$", "", norm(x)))
        if c and ((vc and 111 * np.hypot(c[0] - vc[0], (c[1] - vc[1]) * np.cos(np.radians(c[0]))) < 40) or (not vc and r.iso3 in PETITS)): L.append({**base, "niveau": "ville" if c[2] >= 2 else "quartier", "lieu": x, "lat": c[0], "lon": c[1], "reserve": "localité du même nom"}); ok = True
    # programme réparti sur plusieurs villes, écrites dans la liste des quartiers (« Luwero, Masindi »)
    if not ok and vide(r.ville):
        for x in ([] if vide(r.quartiers) else json.loads(r.quartiers)):
            n = norm(re.sub(r"\(.*?\)", " ", x)); n = VO.get(n, n); c = (*AJ[r.iso3, n], 2) if (r.iso3, n) in AJ else bourg(r.iso3, n)
            if c and c[2] >= 2: L.append({**base, "niveau": "ville", "lieu": re.sub(r" *\(.*?\)", "", x), "lat": c[0], "lon": c[1], "reserve": "ville citée dans la liste des lieux"}); ok = True
    if not ok and not vide(r.ville):
        t = r.ville; par = re.findall(r"\((.*?)\)", t); mor = [x for x in re.split(r"\s*(?:,|;|/| et | and )\s*", re.sub(r"\(.*?\)", " ", t)) if x.strip()]
        for x in mor + ([] if mor and any(ville(r.iso3, m) for m in mor) else [z.replace("Grand ", "") for z in par]):
            c = ville(r.iso3, x)
            if c: L.append({**base, "niveau": "ville", "lieu": x.strip(), "lat": c[0], "lon": c[1], "reserve": c[2]}); ok = True
            else: rate[r.iso3, x.strip()] += 1
    if not ok: L.append({**base, "niveau": "pays", "lieu": None, "lat": None, "lon": None})
print("lieux à la main non utilisés", sorted(set(MAIN) - vus)); X = pd.DataFrame(L); X.to_parquet("base/cahf_programmes_places.parquet")
print(X.groupby("niveau").programme.nunique().to_dict(), "programmes |", X[X.lat.notna()].iso3.nunique(), "pays avec un programme placé"); print("villes non trouvées", len(rate), rate.most_common(90))
# les programmes de la Banque mondiale, au niveau de leurs villes
M = pd.read_parquet("base/programmes_logement.parquet").reset_index(drop=True); K = []
for i, r in M.iterrows():
    for x in ([] if vide(r.villes) else json.loads(r.villes)):
        c = next((c for z in [re.sub(r"\(.*?\)", " ", x).strip(), *re.findall(r"\((.*?)\)", x)] if (c := ville(r.iso3, z))), None)
        if c: K.append({"programme": i, "iso3": r.iso3, "nom": r.nom, "niveau": "ville", "lieu": x, "lat": c[0], "lon": c[1], "reserve": c[2]})
        else: print("Banque mondiale, ville non trouvée", r.iso3, x)
K = pd.DataFrame(K); K.to_parquet("base/programmes_banque_places.parquet"); print("Banque mondiale :", K.programme.nunique(), "programmes placés sur", len(M))
