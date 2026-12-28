"""Brique 15 : contrôle des positions des programmes : bon pays, distance à la ville. Usage : python3 -W ignore b15_controle_points.py <dossier_travail>"""
import sys, os, re, unicodedata, numpy as np, pandas as pd; from scipy.spatial import cKDTree
os.chdir(sys.argv[1]); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from b0_inventaire import ISO2
P = pd.read_parquet("base/programmes_tous.parquet"); q = P[P.lat.notna()].copy(); c = pd.read_parquet("base/cellules.parquet", columns=["lat", "lon", "pays"]); t = cKDTree(c[["lon", "lat"]].values)
d, i = t.query(q[["lon", "lat"]].values, k=8); pays = [{ISO2.get(str(z), str(z)) for z in c.pays.values[j]} for j in i]; q["vu"] = [" ".join(sorted(z)) for z in pays]; q["loin"] = d[:, 0]
M = q[[r.iso3 not in z and r.loin < 1 for r, z in zip(q.itertuples(), pays)]]      # les petites îles n'ont pas de carrés : non contrôlées ici; print(len(q), "placés | autre pays :", len(M)); print(M[["cle", "iso3", "vu", "ville", "nom", "lieu", "lat", "lon"]].to_string(max_colwidth=45))
n = lambda s: re.sub(r"[\W_]+", " ", "".join(z for z in unicodedata.normalize("NFD", str(s)) if unicodedata.category(z) != "Mn").lower()).strip()
V = pd.read_parquet("base/villes_africapolis.parquet"); V = V.rename(columns={"latitude": "lat", "longitude": "lon"}).assign(k=V.agglomeration_name.map(n)); h = lambda a, b, x, y: 111 * np.hypot(a - x, (b - y) * np.cos(np.radians(a)))
G = V.groupby(["iso3", "k"])[["lat", "lon"]].apply(lambda z: z.values).to_dict(); O = []
for r in q.itertuples():
    g = G.get((r.iso3, n(r.ville)))
    if g is not None and (m := min(h(r.lat, r.lon, a, b) for a, b in g)) > 45: O.append((round(m), r.cle, r.iso3, r.ville, str(r.nom)[:60], r.lieu, r.niveau, round(r.lat, 3), round(r.lon, 3)))
print("loin de leur ville :", len(O)); print(pd.DataFrame(sorted(O, reverse=True)).to_string() if O else "")
