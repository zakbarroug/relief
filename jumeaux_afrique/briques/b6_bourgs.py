"""Brique 6 : retrouve une ville, un village ou un lieu-dit par son nom (Overture, src2/divisions.parquet). À importer depuis le dossier de travail."""
import re, collections, unicodedata, numpy as np, pandas as pd
def norm(x): return re.sub(r"[\W_]+", " ", "".join(c for c in unicodedata.normalize("NFD", str(x)) if unicodedata.category(c) != "Mn").lower()).strip()
PETITS = {"MUS", "SYC", "STP", "COM", "CPV", "GMB", "SWZ", "DJI", "GNQ", "LSO"}   # petits pays : un nom seul suffit
# villes et bourgs Overture : position exacte ; en cas d'homonymes, la plus grande ville, sinon on ne choisit pas
from b5_pays import PAYS
A2 = {v[0]: k for k, v in PAYS.items()}; O = pd.read_parquet("src2/divisions.parquet", filters=[("subtype", "==", "locality")]); O = O[(O.subtype == "locality") & O.country.isin(A2)]; RG = {"city": 3, "town": 2, "village": 1}; OV = collections.defaultdict(list)
for r in O.itertuples():
    for n in {norm(z) for z in [r.nom, *([y[1] for y in r.noms if len(y) == 2] if isinstance(r.noms, np.ndarray) else [])]} - {""}: OV[A2[r.country], n].append((RG.get(r[7], 0), r.population if r.population == r.population else 0, r.lat, r.lon))
def bourg(p, n):
    z = sorted(OV.get((p, n), []), reverse=True)
    if not z: return None
    haut = [x for x in z if x[0] == z[0][0]]
    if len(haut) > 1 and not haut[0][1] and max(111 * np.hypot(x[2] - z[0][2], x[3] - z[0][3]) for x in haut) > 20: return None
    return z[0][2:] + (z[0][0],)
