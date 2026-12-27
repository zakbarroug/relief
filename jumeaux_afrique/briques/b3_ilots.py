"""Brique 3 : l'informalité. Résume les îlots de Million Neighborhoods Africa (ODbL) dans les carrés de la brique 1.

Usage : python b3_ilots.py <dossier_mna> <dossier_base>
Complexité k = nombre de bâtiments à traverser pour rejoindre la rue. k élevé = quartier sans accès direct à la rue.
C'est un signe de manque d'équipement, pas une preuve d'illégalité ni de pauvreté. Un îlot compte dans le carré où tombe son centre.
"""
import sys, numpy as np, pandas as pd, pyarrow.parquet as pq
from scipy.spatial import cKDTree
SRC, BASE = sys.argv[1:3]
lit = lambda i, c: pq.read_table(f"{SRC}/part{i}.parquet", columns=c).to_pandas()
d = pd.concat([lit(0, ["block_geohash", "country_code"]), lit(1, ["block_area_m2", "building_area_m2", "building_count"]), lit(2, ["k_complexity"]),
               lit(3, ["landscan_population_un", "worldpop_population_un"]), lit(4, ["nearest_external_street_meters"]), lit(5, ["agglosname", "class_urban_nonurban"])], axis=1)
# géocode à 18 caractères : les 10 premiers suffisent (moins de 1 m)
A = np.full(128, 255, np.uint8); A[[ord(x) for x in "0123456789bcdefghjkmnpqrstuvwxyz"]] = np.arange(32)
g = A[np.frombuffer("".join(d.block_geohash.str[:10]).encode(), np.uint8).reshape(-1, 10)]
bits = ((g[:, :, None] >> np.array([4, 3, 2, 1, 0])) & 1).reshape(len(g), 50)
p = 2.0 ** -np.arange(1, 26)
# Attention : la source a encodé (longitude, latitude) à l'envers. Le premier axe du géocode porte donc la latitude.
d["lat"] = -180 + 360 * (bits[:, 0::2] @ p + 2.0 ** -26); d["lon"] = -90 + 180 * (bits[:, 1::2] @ p + 2.0 ** -26)
d = d[d.building_count > 0].reset_index(drop=True)
xyz = lambda la, lo: np.c_[np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.cos(np.radians(la)) * np.sin(np.radians(lo)), np.sin(np.radians(la))] * 6371
c = pd.read_parquet(f"{BASE}/cellules.parquet")
r, i = cKDTree(xyz(c.lat, c.lon)).query(xyz(d.lat, d.lon), workers=-1)
print("ilots batis", len(d), "| rattaches a moins de 1 km", round((r < 1).mean() * 100, 1), "%")
iso = dict(zip("SEN KEN NGA ZAF ETH GHA CIV TZA MAR COD".split(), "SN KE NG ZA ET GH CI TZ MA CD".split()))
v = d.country_code.map(iso); ok = v.notna() & (r < 1); accord = (c.pays.values[i][ok] == v[ok]).mean()
print("controle : pays de l'ilot = pays du carre", round(accord * 100, 1), "%"); assert accord > .95
d["cel"] = i; e = d[r < 1].copy()
pop = e.worldpop_population_un.clip(lower=0).fillna(0)
e["pop"], e["k4"], e["kp"] = pop, pop * (e.k_complexity >= 4), pop * e.k_complexity.clip(upper=30)
a = e.groupby("cel").agg(ilots=("pop", "size"), batiments=("building_count", "sum"), bati_m2=("building_area_m2", "sum"), ilots_m2=("block_area_m2", "sum"),
                         hab_ilots=("pop", "sum"), k4=("k4", "sum"), kp=("kp", "sum"), k_max=("k_complexity", "max"), agglo=("agglosname", "first"))
a["part_sans_rue"] = np.where(a.hab_ilots >= 50, a.k4 / a.hab_ilots.clip(lower=1), np.nan)      # part des habitants à 4 bâtiments ou plus de la rue
a["k_moyen"] = np.where(a.hab_ilots >= 50, a.kp / a.hab_ilots.clip(lower=1), np.nan)
a["taille_batiment_m2"] = a.bati_m2 / a.batiments
a["emprise"] = (a.bati_m2 / a.ilots_m2).clip(upper=1)
a = a.drop(columns=["k4", "kp"]).reset_index(); a["lat"], a["lon"] = c.lat.values[a.cel], c.lon.values[a.cel]; a["pays"] = c.pays.values[a.cel]
a["urbain"] = c.urbain.values[a.cel]
a.to_parquet(f"{BASE}/ilots.parquet")
print("carres renseignes", len(a), "| urbains", int(a.urbain.sum()), "sur", int(c.urbain.sum()))
q = pd.read_parquet(f"{BASE}/quartiers.parquet"); T = cKDTree(xyz(a.lat, a.lon)); u = a[a.urbain]
for n, la, lo in [("Makoko", 6.496, 3.39), ("Kibera", -1.312, 36.788), ("Mathare", -1.26, 36.857), ("Khayelitsha", -34.04, 18.68), ("Sandton", -26.107, 28.057), ("Karen Nairobi", -1.32, 36.70), ("Dakar Plateau", 14.67, -17.436), ("Pikine", 14.752, -17.392), ("Cosmo City", -26.02, 27.93)]:
    x = a.iloc[T.query(xyz(np.array([la]), np.array([lo])))[1][0]]; rg = (u.part_sans_rue < x.part_sans_rue).mean()
    print(f"{n:14} part sans rue {x.part_sans_rue:.2f} | k moyen {x.k_moyen:.1f} | batiment {x.taille_batiment_m2:.0f} m2 | rang Afrique urbaine {rg:.2f}")
