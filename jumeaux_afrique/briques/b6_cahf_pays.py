"""Brique 6 : le marché du logement de chaque pays, tiré des deux éditions CAHF, en monnaie locale et en dollars.
Usage : python b6_cahf_pays.py <dossier_travail>   (après b6_cahf_base.py)
Écrit base/cahf_montants.parquet (une ligne = un montant), base/cahf_evolution.parquet (2024 -> 2025-2026) et base/contexte_logement_pays.parquet (une ligne par pays).
Ces chiffres sont nationaux : rattachés à un quartier, ils gardent le statut « hérité du pays »."""
import sys, os, re, numpy as np, pandas as pd
os.chdir(sys.argv[1]); C = pd.read_parquet("base/cahf_chiffres.parquet"); C = C[C.statut != "absent"]; DOUTE = {("SLE", "salaire_minimum")}   # « SLE7200 000 » : 7 200 ou 7 200 000, illisible sans la source
MONT = {"prix_neuf_min_promoteur_urbain": (800, 400000), "prix_median_national": (2000, 600000), "loyer_mensuel_neuf_min": (8, 3000), "loyer_1_chambre": (5, 2500), "ciment_50kg": (2.5, 30), "tole_m2": (1, 30), "macon_jour": (1, 80), "charpentier_jour": (1, 80), "cout_construction_m2": (40, 3000), "salaire_minimum": (150, 9000)}
MUL = [(r"(?:billion|bn)\b", 1e9), (r"(?:million|m)(?![²2a-zé])", 1e6), (r"(?:thousand|k)\b", 1e3)]
def nombres(t):
    out = []
    for m in re.finditer(r"(\d{1,3}(?:[ \u00a0\u202f,]\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*(billion|bn|million|m(?![²2a-z/])|thousand|k\b)?", t, re.I):
        v = float(re.sub(r"[ \u00a0\u202f,]", "", m[1])); u = (m[2] or "").lower()
        out.append(v * (1e9 if u in ("billion", "bn") else 1e6 if u in ("million", "m") else 1e3 if u in ("thousand", "k") else 1))
    return out
TX = C[(C.indicateur == "taux_de_change_usd") & (C.edition == "2025-2026")].set_index("iso3").valeur_simple.to_dict(); L = []
for r in C[C.indicateur.isin(MONT)].itertuples():
    t = str(r.valeur_source); us = re.findall(r"US\$\s?([\d \u00a0\u202f,\.]*\d(?:\s*(?:million|billion|m\b))?)", t); hors = re.sub(r"\([^)]*US\$[^)]*\)", " ", t)
    per = 260 if re.search(r"/\s*day|per day", t, re.I) else 2340 if re.search(r"/\s*hour|per hour", t, re.I) else 12 if re.search(r"/\s*month|per month", t, re.I) else 1
    per = per if r.indicateur == "salaire_minimum" else 1; hors = re.sub(r"\b\d{1,3}\s?m²|\bper\b.*|/.*", " ", hors)
    loc = [v for v in nombres(hors) if v > 0] if not re.match(r"\s*US\$", t) else []; loc = loc[:2] if re.search(r"\d\s*(?:-|–|to)\s*\D{0,6}\d", hors) else loc[:1]
    if us: usd = [v for u in us[:2] for v in nombres(u)[:1]]; meth = "dollars donnés par CAHF"
    elif loc and TX.get(r.iso3): usd = [v / TX[r.iso3] for v in loc]; meth = "taux du 11 mars 2026"
    else: usd, meth = [], "non converti"
    lo, hi = MONT[r.indicateur]; m = float(np.mean(usd)) * per if usd else None; ml = float(np.mean(loc)) * per if loc else None
    st = "a_verifier" if (r.iso3, r.indicateur) in DOUTE or r.statut == "a_verifier" or m is None or not lo <= m <= hi else "extrait"
    L.append((r.iso3, r.indicateur, r.edition, t, ml, m, min(usd) * per if len(usd) > 1 else None, max(usd) * per if len(usd) > 1 else None, meth, {260: "jour x 260", 2340: "heure x 2 340", 12: "mois x 12"}.get(per, ""), st, r.source))
X = pd.DataFrame(L, columns=["iso3", "indicateur", "edition", "valeur_source", "montant_local", "montant_usd", "usd_min", "usd_max", "methode", "annualise", "statut", "source"]); X.to_parquet("base/cahf_montants.parquet")
print(len(X), "montants |", X.statut.value_counts().to_dict()); print(X[X.statut == "a_verifier"][["iso3", "indicateur", "edition", "valeur_source", "montant_usd"]].to_string())
# évolution entre les éditions, en monnaie locale, seulement si les deux valeurs sont saines
A, B = (X[(X.edition == e) & X.montant_local.notna()].drop_duplicates(["iso3", "indicateur"]).set_index(["iso3", "indicateur"]) for e in ("2024", "2025-2026")); E = A[["montant_local", "montant_usd", "valeur_source", "statut"]].join(B[["montant_local", "montant_usd", "valeur_source", "statut"]], lsuffix="_2024", rsuffix="_2026", how="inner").reset_index()
S = C[C.indicateur == "surface_neuf_min_m2"].copy(); S["s"] = [(nombres(re.sub(r"m[²2]?$", "", str(v).strip())) or [None])[0] for v in S.valeur_source]; S = S.pivot_table(index="iso3", columns="edition", values="s", aggfunc="first")
E["variation_pct"] = 100 * (E.montant_local_2026 / E.montant_local_2024 - 1); s1, s2 = E.iso3.map(S.get("2024", pd.Series(dtype=float))), E.iso3.map(S.get("2025-2026", pd.Series(dtype=float))); px = E.indicateur == "prix_neuf_min_promoteur_urbain"
E["variation_m2_pct"] = np.where(px, 100 * ((E.montant_local_2026 / s2) / (E.montant_local_2024 / s1) - 1), np.nan)
mon = E.montant_local_2026 / E.montant_local_2024; E["lecture"] = np.where((E.statut_2024 == "a_verifier") | (E.statut_2026 == "a_verifier") | (mon > 3) | (mon < 1 / 3), "à vérifier", np.where(px & ((s1 / s2 > 1.25) | (s1 / s2 < .8)), "pas la même maison (surface différente)", "comparable avec prudence"))
E.to_parquet("base/cahf_evolution.parquet"); print("évolution", len(E), E.lecture.value_counts().to_dict()); k = E[E.lecture == "comparable avec prudence"]; print(k.groupby("indicateur").variation_pct.describe()[["count", "25%", "50%", "75%"]].round(1).to_string())
# une ligne par pays : la valeur la plus récente et saine, avec son édition
O = X[X.statut == "extrait"].sort_values("edition"); W = O.groupby(["iso3", "indicateur"]).tail(1); D = W.pivot(index="iso3", columns="indicateur", values="montant_usd").add_suffix("_usd"); D = D.join(W.pivot(index="iso3", columns="indicateur", values="edition").add_suffix("_edition"))
GARDE = ["taux_hypothecaire_tableau_pct", "duree_pret_ans", "part_depenses_logement_pct", "part_maison_infirmiere_pct", "part_maison_enseignant_pct", "acces_services_pct", "bidonvilles_tableau_pct", "taille_menage", "taille_menage_urbain", "part_autoconstruction_pct", "deficit_logements", "logements_formels_acheves_annuels", "date_politique_logement", "surface_neuf_min_m2"]
N = C[C.indicateur.isin(GARDE) & C.valeur_simple.notna()].sort_values("edition").groupby(["iso3", "indicateur"]).tail(1); D = D.join(N.pivot(index="iso3", columns="indicateur", values="valeur_simple"), how="outer")
D["prix_m2_usd"] = D.prix_neuf_min_promoteur_urbain_usd / D.surface_neuf_min_m2.where(D.surface_neuf_min_m2.between(15, 400)); D["annees_salaire_minimum"] = D.prix_neuf_min_promoteur_urbain_usd / D.salaire_minimum_usd; D["statut"] = "national, à hériter"; D = D.reset_index(); D.to_parquet("base/contexte_logement_pays.parquet")
print(len(D), "pays,", D.shape[1], "colonnes"); print(D[["prix_neuf_min_promoteur_urbain_usd", "prix_m2_usd", "loyer_mensuel_neuf_min_usd", "loyer_1_chambre_usd", "ciment_50kg_usd", "tole_m2_usd", "macon_jour_usd", "cout_construction_m2_usd", "annees_salaire_minimum"]].describe().round(1).to_string())
