"""Brique 6 : une ligne par quartier nommé, avec ce qu'on sait du lieu, de sa ville et de son pays.
Usage : python b6_quartiers_enrichis.py <dossier_travail>
Écrit base/quartiers_enrichis.parquet. Colonnes « pays_... » : chiffres nationaux CAHF, statut « hérité du pays », jamais une mesure du quartier.
Colonnes « ville_... » : programmes CAHF situés à moins de 25 km. Colonnes « quartier_... » : ce qui parle de ce quartier précis."""
import sys, os, numpy as np, pandas as pd
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(sys.argv[1]); from b5_pays import PAYS
A2 = {v[0]: k for k, v in PAYS.items()}; q = pd.read_parquet("base/quartiers.parquet"); q.insert(1, "iso3", q.country.map(A2)); q = q[q.iso3.notna()].drop(columns=["noms"]).reset_index(drop=True)
xyz = lambda la, lo: np.c_[np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.cos(np.radians(la)) * np.sin(np.radians(lo)), np.sin(np.radians(la))] * 6371
T = cKDTree(xyz(q.lat.values, q.lon.values))
# ce qui parle du quartier précis
c = pd.read_parquet("rech/synth/citations.parquet"); q["quartier_travaux"] = q.id.map(c.groupby("id").doc.nunique()).fillna(0).astype(int)
l = pd.read_parquet("base/lieux_cites.parquet"); l = l[(l.table == "trajectoires") & l.lat.notna()]; d, i = T.query(xyz(l.lat.astype(float).values, l.lon.astype(float).values)); l = l.assign(id=q.id.values[i], d=d); q["quartier_constats_apres"] = q.id.map(l[l.d < .3].groupby("id").ligne.nunique()).fillna(0).astype(int)
p = pd.read_parquet("base/cahf_programmes_places.parquet"); p = p[p.lat.notna() & p.niveau.isin(["quartier", "ville"])].reset_index(drop=True); pq = p[p.niveau == "quartier"]; d, i = T.query(xyz(pq.lat.astype(float).values, pq.lon.astype(float).values)); s = pq.assign(id=q.id.values[i], d=d); s = s[s.d < .3].groupby("id").nom.agg(lambda v: "; ".join(sorted(set(v)))); q["quartier_programmes_cahf"] = q.id.map(s)
fa = pd.read_parquet("base/cahf_faits.parquet").reset_index(drop=True); l = pd.read_parquet("base/lieux_cites.parquet"); l = l[(l.table == "cahf_faits") & l.lat.notna()]; d, i = T.query(xyz(l.lat.astype(float).values, l.lon.astype(float).values)); s = l.assign(id=q.id.values[i], d=d, fait=fa.fait.values[l.ligne.values]); s = s[s.d < .3].groupby("id").fait.agg(lambda v: " | ".join(sorted(set(v)))); q["quartier_faits"] = q.id.map(s); print("quartiers avec un fait chiffré propre", int(q.quartier_faits.notna().sum()))
# programmes de la même ville
V = [set() for _ in range(len(q))]
for r, z in zip(p.itertuples(), T.query_ball_point(xyz(p.lat.astype(float).values, p.lon.astype(float).values), 25)):
    for k in z:
        if q.iso3.values[k] == r.iso3: V[k].add(r.nom)
q["ville_programmes_cahf_n"] = [len(v) for v in V]; q["ville_programmes_cahf"] = ["; ".join(sorted(v)) or None for v in V]
# contexte national
P = pd.read_parquet("base/contexte_logement_pays.parquet").drop(columns=["statut"]); P = P[[c for c in P.columns if not c.endswith("_edition")]].rename(columns=lambda c: c if c == "iso3" else "pays_" + c.replace("_usd", "_usd")); q = q.merge(P, on="iso3", how="left"); q["pays_statut"] = "hérité du pays (CAHF)"
# contexte régional, quand un tableau officiel existe
G = pd.read_parquet("base/regions_logement.parquet"); G["c"] = "region_" + G.indicateur + "_" + G.annee.astype(str); G = G[~G.indicateur.str.contains("_pays_pct")].pivot(index="code_region", columns="c", values="valeur").reset_index().rename(columns={"code_region": "region"}); q = q.merge(G, on="region", how="left"); print("quartiers avec un contexte régional", int(q[G.columns[1]].notna().sum()))
q.to_parquet("base/quartiers_enrichis.parquet"); print(len(q), "quartiers,", q.shape[1], "colonnes,", q.iso3.nunique(), "pays")
print("avec prix du logement (hérité du pays)", int(q.pays_prix_neuf_min_promoteur_urbain_usd.notna().sum()), "| avec un programme CAHF dans la ville", int((q.ville_programmes_cahf_n > 0).sum()), "| programme CAHF dans le quartier même", int(q.quartier_programmes_cahf.notna().sum()), "| cités par un travail", int((q.quartier_travaux > 0).sum()), "| avec un constat sur l'après", int((q.quartier_constats_apres > 0).sum()))
print(q[(q.quartier_travaux > 5) & (q.quartier_constats_apres > 0) & (q.ville_programmes_cahf_n > 0)][["iso3", "nom", "quartier_travaux", "quartier_constats_apres", "ville_programmes_cahf_n", "pays_prix_neuf_min_promoteur_urbain_usd"]].sort_values("quartier_travaux", ascending=False).head(15).to_string())
