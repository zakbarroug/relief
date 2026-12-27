"""Brique 1 : le socle. Une ligne par cellule africaine d'environ 1 km, et une ligne par quartier nommé.

Usage : python b1_socle.py <dossier_sources> <cellules_baties.parquet> <dossier_sortie>
Sources attendues dans <dossier_sources> :
  rwi.csv              Relative Wealth Index, Meta (HDX), tuiles de 2,4 km, vers 2018
  wp2000/2010/2020.tif WorldPop, habitants par km2 (CC BY 4.0)
  divisions.parquet    noms de lieux Overture Maps (extrait par b1_noms.py)
cellules_baties : bâti 1985-2015 compté sur World Settlement Footprint Evolution (DLR, CC BY 4.0).
"""
import sys, numpy as np, pandas as pd, rasterio
from rasterio.windows import from_bounds
from scipy.spatial import cKDTree

SRC, BATI, OUT = sys.argv[1:4]
AFRIQUE = set("""DZ AO BJ BW BF BI CV CM CF TD KM CG CD CI DJ EG GQ ER SZ ET GA GM GH GN GW KE LS LR LY MG MW ML MR MU
MA MZ NA NE NG RW ST SN SC SL SO ZA SS SD TZ TG TN UG ZM ZW EH RE YT""".split())

def xyz(lat, lon):
    """Position sur la sphère, en km : la distance entre voisins reste juste partout."""
    a, o = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return 6371 * np.c_[np.cos(a) * np.cos(o), np.cos(a) * np.sin(o), np.sin(a)]

c = pd.read_parquet(BATI)
B = [f"b{a}" for a in range(1985, 2016, 5)]
for b in B:                                   # part bâtie des terres, en %
    c["bati_" + b[1:]] = (c[b] / c.terre.clip(lower=1) * 100).astype("float32")
c = c[["lat", "lon", "terre"] + ["bati_" + b[1:] for b in B]].reset_index(drop=True)
P = xyz(c.lat, c.lon)

# Pays et lieu le plus proche
d = pd.read_parquet(f"{SRC}/divisions.parquet")
# On cherche le lieu le plus proche parmi TOUS les pays : sinon Gaza ou l'Andalousie passent pour l'Afrique.
lieux = d[d.subtype.isin(["locality", "neighborhood", "macrohood", "microhood"])].reset_index(drop=True)
d = d[d.country.isin(AFRIQUE)].reset_index(drop=True)
dist, i = cKDTree(xyz(lieux.lat, lieux.lon)).query(P, workers=-1)
c["pays"], c["lieu"], c["lieu_km"] = lieux.country.values[i], lieux.nom.values[i], dist.astype("float32")
c.loc[c.lieu_km > 25, ["pays", "lieu"]] = None
hors = c.pays.notna() & ~c.pays.isin(AFRIQUE)
print("cellules hors d'Afrique retirees", int(hors.sum()), c[hors].pays.value_counts().head(6).to_dict())
c = c[~hors].reset_index(drop=True); P = xyz(c.lat, c.lon)

# Habitants : somme des mailles WorldPop sur la fenêtre 3 x 3 divisée par 9, pour absorber le décalage des grilles
for a in (2000, 2010, 2020):
    with rasterio.open(f"{SRC}/wp{a}.tif") as r:
        w = from_bounds(-26, -36, 58, 38, r.transform).round_offsets().round_lengths()
        m, t = r.read(1, window=w), r.window_transform(w)
        vide = r.nodata
    m = np.where((m == vide) | (m < 0) | ~np.isfinite(m), 0, m).astype("float32")
    l = ((c.lat.values - t.f) / t.e).astype(int); k = ((c.lon.values - t.c) / t.a).astype(int)
    s = np.zeros(len(c), "float32")
    for dl in (-1, 0, 1):
        for dk in (-1, 0, 1):
            s += m[np.clip(l + dl, 0, m.shape[0] - 1), np.clip(k + dk, 0, m.shape[1] - 1)]
    c[f"hab_{a}"] = s / 9

# Pauvreté relative de Meta : la tuile la plus proche, à moins de 2,5 km
r = pd.read_csv(f"{SRC}/rwi.csv")
r = r[r.latitude.between(-36, 38) & r.longitude.between(-26, 58)].reset_index(drop=True)
dist, i = cKDTree(xyz(r.latitude, r.longitude)).query(P, workers=-1)
ok = dist < 2.5
c["rwi"] = np.where(ok, r.rwi.values[i], np.nan).astype("float32")
c["rwi_erreur"] = np.where(ok, r.error.values[i], np.nan).astype("float32")

# L'indice de Meta est relatif à chaque pays : on garde un rang parmi les cellules URBAINES du même pays
c["urbain"] = (c.hab_2020 >= 1500) | (c.bati_2015 >= 25)
u = c.urbain & c.rwi.notna()
c.loc[u, "rang_richesse"] = c[u].groupby("pays").rwi.rank(pct=True).astype("float32")

# Taille de la ville : habitants dans un rayon de 10 km ; distance au point le plus bâti de ce rayon
uu = np.flatnonzero(c.urbain.values); tu = cKDTree(P[uu]); h, bt = c.hab_2020.values[uu], c.bati_2015.values[uu]
pop10, centre = np.zeros(len(uu), "float32"), np.zeros(len(uu), "float32")
for n in range(0, len(uu), 5000):
    for j, v in enumerate(tu.query_ball_point(P[uu[n:n + 5000]], 10, workers=-1)):
        v = np.asarray(v); pop10[n + j] = h[v].sum()
        centre[n + j] = np.linalg.norm(np.average(P[uu[v]], axis=0, weights=h[v] + 1) - P[uu[n + j]])
c.loc[c.index[uu], "hab_10km"] = pop10; c.loc[c.index[uu], "centre_km"] = centre
c.to_parquet(f"{OUT}/cellules.parquet")

# Quartiers nommés, rattachés à leur cellule
q = d[d.subtype.isin(["neighborhood", "macrohood", "microhood"])].reset_index(drop=True)
dist, i = cKDTree(P).query(xyz(q.lat, q.lon), workers=-1)
q["cellule"] = np.where(dist < 1.0, i, -1)
q["noms"] = q.noms.map(lambda v: "|".join(f"{a}:{b}" for a, b in v) if v is not None else None)
q = q.join(c.drop(columns=["lat", "lon", "pays", "lieu", "lieu_km"]), on="cellule")
q.to_parquet(f"{OUT}/quartiers.parquet")

print("cellules", len(c), "| urbaines", int(c.urbain.sum()), "| avec indice de richesse", round(100 * c[c.urbain].rwi.notna().mean(), 1), "%")
print("habitants (millions)", {a: round(float(c[f"hab_{a}"].sum() / 1e6)) for a in (2000, 2010, 2020)})
print("urbaines sans richesse, par pays", c[c.urbain & c.rwi.isna()].pays.value_counts().head(8).to_dict())
print("quartiers nommes", len(q), "| rattaches", int((q.cellule >= 0).sum()), "| urbains", int(q.urbain.fillna(False).astype(bool).sum()), "| pays", q.country.nunique())
print(q[q.urbain.fillna(False).astype(bool)].country.value_counts().to_dict())
