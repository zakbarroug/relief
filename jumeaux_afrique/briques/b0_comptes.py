"""Brique 0, suite : le tableau secteur x pays x niveau.

Usage : python b0_comptes.py <dossier_travail>
Écrit inv/comptes.csv (secteur, niveau, source, pays, n) et inv/textes.csv.
Écartés du compte : doublons, modèles de bâtiments (GEM), réseau d'amitiés Facebook (hors sujet),
bases de la Banque mondiale déjà contenues dans les indicateurs récents (emploi, Afrique 2012), images satellite.
"""
import sys, os, re, json, gzip, collections, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b0_inventaire as b
os.chdir(sys.argv[1]); C = collections.Counter()
def pays(x):
    x = str(x); return x if x in b.PAYS else b.ISO2.get(x) or b.NOM.get(b.net(x))
def plus(sect, niv, src, p, n=1):
    p = pays(p)
    if p and n: C[sect, niv, src, p] += int(n)

# Lieux : carrés de 1 km, îlots, noms, services
c = pd.read_parquet("base/cellules.parquet", columns=["lat", "lon", "pays", "rwi", "hab_2020"])
for p, g in c.groupby("pays"):
    plus("Bâti et quartiers", "lieu", "carrés de 1 km, bâti 1985-2015", p, len(g))
    plus("Habitants", "lieu", "carrés de 1 km, habitants 2000-2020", p, g.hab_2020.notna().sum())
    plus("Pauvreté et richesse", "lieu", "indice de richesse Meta, par carré", p, g.rwi.notna().sum())
for p, n in pd.read_parquet("base/ilots.parquet", columns=["pays", "ilots"]).groupby("pays").ilots.sum().items(): plus("Bâti et quartiers", "lieu", "îlots et accès à la rue", p, n)
for p, n in pd.read_parquet("base/quartiers.parquet", columns=["country"]).country.value_counts().items(): plus("Bâti et quartiers", "lieu", "quartiers nommés", p, n)
s = pd.read_parquet("base/services_overture.parquet", columns=["pays", "base"])
E = s.base.fillna("").str.contains("school|learning|education|college|university")
H = s.base.fillna("").str.contains("hospital|clinic|doctor|health|pharmacy|dentist|medical|maternity")
for sect, m in (("École", E & ~H), ("Santé", H), ("Commerces et services", ~E & ~H)):
    for p, n in s[m].pays.value_counts().items(): plus(sect, "lieu", "lieux Overture", p, n)
from scipy.spatial import cKDTree
def xyz(a, o): a, o = np.radians(np.asarray(a, float)), np.radians(np.asarray(o, float)); return 6371 * np.c_[np.cos(a) * np.cos(o), np.cos(a) * np.sin(o), np.sin(a)]
w = {x["x"]: re.findall(r"-?\d+\.?\d*(?:E-?\d+)?", x["c"])[:2] for x in json.load(open("wd/lieux.json")) if x.get("c")}
w = pd.DataFrame([v for v in w.values() if len(v) == 2], columns=["lon", "lat"]).astype(float)
i = cKDTree(xyz(c.lat, c.lon)).query(xyz(w.lat, w.lon))[1]
for p, n in pd.Series(c.pays.values[i]).value_counts().items(): plus("Bâti et quartiers", "lieu", "quartiers Wikidata", p, n)

# Ménages : DHS complet, sans doublons
d = pd.read_parquet("base/menages_dhs_complet.parquet", columns=["ISO3", "portee"])
for (p, r), n in d.groupby(["ISO3", "portee"]).size().items(): plus("Conditions de vie", "région" if r == "region" else "pays", "enquêtes ménages DHS", p, n)

# Banque mondiale, API : on ne compte pas les séries déjà présentes dans les indicateurs
import polars as pl
DEJA = set(pl.read_csv("recolte/f/economie/world-bank-combined-indicators-for-senegal/indicators_sen.csv", infer_schema=False, ignore_errors=True)["Indicator Code"].to_list())
for f, sect, niv in (("sante_par_richesse", "Santé", "pays"), ("equite_sante", "Santé", "pays"), ("findex", "Économie et emploi", "pays"), 
                     ("protection_sociale", "Pauvreté et richesse", "pays"), ("energie_pour_tous", "Réseaux : eau, électricité, routes", "pays"), ("population_regions", "Habitants", "région"), ("pauvrete_regions", "Pauvreté et richesse", "région")):
    p = f"bm/api_{f}.jsonl.gz"
    if os.path.exists(p):
        n = collections.Counter(re.split(r"[._ ]", x[0])[0] for x in map(json.loads, gzip.open(p, "rt")) if x[1] not in DEJA or "regions" in f)
        for k, v in n.items(): plus(sect, niv, f"Banque mondiale, {f.replace('_', ' ')}", k, v)

for p, n in pd.read_parquet("base/infrastructures_aicd.parquet", columns=["iso3"]).iso3.value_counts().items(): plus("Réseaux : eau, électricité, routes", "pays", "infrastructures africaines AICD, 1990-2009", p, n)

# Fichiers récoltés : règle = (début du chemin, morceau à garder, secteur, niveau, nom)
RES = "Réseaux : eau, électricité, routes"
REGLES = [("economie/world-bank", "", "Économie et emploi", "pays", "indicateurs Banque mondiale"), ("economie/hdro", "", "Économie et emploi", "pays", "développement humain (PNUD)"),
 ("education/unesco", "_data_", "École", "pays", "UNESCO"), ("eau/wpdx", "enhanced", RES, "lieu", "points d'eau WPDx"), ("prix/wfp-food-prices-for", "prices", "Prix", "lieu", "prix sur les marchés (PAM)"),
 ("prix/", "real-time", "Prix", "lieu", "prix sur les marchés, temps réel"), ("population/cod-ps", "", "Habitants", "région", "recensements et projections"), ("population/", "languages", "Habitants", "région", "langues"),
 ("limites/", "", "Bâti et quartiers", "région", "limites administratives"), ("services/", "road", RES, "lieu", "routes"), ("services/", "", "Santé", "lieu", "centres de santé"),
 ("risques/ucdp", "", "Risques", "lieu", "conflits localisés"), ("risques/", "", "Risques", "pays", "déplacements et catastrophes"), ("pauvrete/", "_mpi", "Pauvreté et richesse", "région", "pauvreté multidimensionnelle"),
 ("logement/unhabitat", "", "Logement et habitat précaire", "pays", "ONU-Habitat"), ("logement/", "", "Logement et habitat précaire", "pays", "bidonvilles et croissance des villes"),
 ("menages/", "", "Conditions de vie", "région", "recensements du Kenya et autres")]
T, Z, vus = collections.Counter(), [], set()
for l in open("inv/fichiers.jsonl"):
    r = json.loads(l); f = r["fichier"]; g = os.path.basename(f); n = {k: v for k, v in r["lignes"].items() if k != "?"}
    if r["secteur"] == "rapports":
        for p in r["pays"]: T["rapports Banque mondiale", p] += r["documents"]
        continue
    if r["secteur"] in ("zenodo", "energydata", "maroc", "divers"):
        k = (r["secteur"], tuple(sorted(n.items())))             # mêmes lignes, même pays : une autre version du même jeu
        if not n or k in vus: continue
        vus.add(k); t = f.split('/', 1)[1].lower()
        if r["secteur"] == "maroc": s_, v_ = ("École", "lieu") if "etablissement" in t or "eleve" in t or "scol" in t else ("Santé", "lieu") if "sante" in t or "soins" in t else ("Logement et habitat précaire", "région")
        elif r["secteur"] == "zenodo": s_, v_ = "Logement et habitat précaire", "lieu"
        elif r["secteur"] == "energydata":
            s_, v_ = (RES, "lieu") if re.search("transport|road|power|transformer|electricity-t|transmission", t) and "cluster" not in t else ("Risques", "lieu") if "flood" in t else ("Santé", "lieu") if "health" in t else ("Bâti et quartiers", "lieu")
        else:
            if "fragile" in t or "afdb" in t: continue            # compilations anciennes d'indicateurs déjà comptés
            if "covid" in t: s_, v_ = "Santé", "région"
            elif "water" in t or "electric" in t: s_, v_ = RES, "lieu"
            elif "displace" in t or "idp" in t or "earth" in t: s_, v_ = "Risques", "région"
            elif "poverty" in t or "income" in t: s_, v_ = "Pauvreté et richesse", "région"
            else: s_, v_ = "Habitants", "région"
        for p, v in n.items(): plus(s_, v_, {"maroc": "data.gov.ma", "zenodo": "jeux de recherche (Zenodo)", "energydata": "energydata.info", "divers": "autres fichiers HDX"}[r["secteur"]], p, v)
        continue
    for deb, mot, s_, v_, nom in REGLES:
        if f.startswith(deb) and mot in f:
            if "world-bank-combined" in f and "indicators_" not in g: break
            for p, v in n.items(): plus(s_, v_, nom, p, v)
            break

# Logement : profils SDI, programmes
for l in open("sdi/quartiers.jsonl"): plus("Logement et habitat précaire", "lieu", "bidonvilles décrits par leurs habitants (SDI)", json.loads(l)["pays"].replace("-", " "))
plus("Logement et habitat précaire", "lieu", "programmes de logement sud-africains", "ZAF", 11679)
for p, n in pd.read_csv("tout/peuplement/relief_peuplement/relief_peuplement/donnees/operations.csv").pays.value_counts().items(): plus("Logement et habitat précaire", "lieu", "opérations étudiées", p, n)
x = pd.read_parquet("base/cahf_chiffres.parquet"); x = x[(x.statut != "absent") & ~x.deja_en_base]
for p, n in x.iso3.value_counts().items(): plus("Logement et habitat précaire", "pays", "marché du logement (CAHF, éditions 2024 et 2025-2026)", p, n)
for p, n in pd.read_parquet("base/regions_logement.parquet").iso3.value_counts().items(): plus("Logement et habitat précaire", "région", "logement par région (recensements)", p, n)
for f, nom in (("cahf_programmes", "programmes décrits par CAHF, ses sources et Habitat III"), ("cahf_faits", "faits tirés de CAHF, ses sources et Habitat III"), ("programmes_logement", "programmes de la Banque mondiale lus"), ("trajectoires", "constats sur l'après")):
    x = pd.read_parquet(f"base/{f}.parquet"); x = x[x.proche_de.isna()] if "proche_de" in x else x; vil = x["lieu"].ne("pays entier") if f == "cahf_faits" else (x["villes"].fillna("[]").str.len() > 2) if f == "programmes_logement" else x.ville.fillna("").ne("") | (x.quartiers.fillna("[]").str.len() > 2)
    if f == "cahf_programmes":   # l'échelon vient du placement : quartier ou ville, région, pays
        z = pd.read_parquet("base/cahf_programmes_places.parquet").drop_duplicates("programme").set_index("programme").niveau.reindex(x.index).map({"quartier": "lieu", "ville": "lieu", "région": "région", "pays": "pays"})
        for (p, l), n in x.groupby(["iso3", z]).size().items(): plus("Logement et habitat précaire", l, nom, p, n)
        continue
    for (p, l), n in x.groupby(["iso3", vil]).size().items(): plus("Logement et habitat précaire", "lieu" if l else "pays", nom, p, n)
plus("Logement et habitat précaire", "région", "décrets logement (Algérie)", "DZA", len(pd.read_csv("jo/operations_logement_dz.csv")))
for p in json.load(open("bm/projets_bm.json")).values():
    for k in p.get("countrycode") or []:
        if pays(k): T["projets Banque mondiale", pays(k)] += 1
T["Journal officiel", "DZA"] += len([x for x in os.listdir("jo/dz") if x.endswith(".pdf")])

t = pd.DataFrame([(*k, v) for k, v in C.items()], columns=["secteur", "niveau", "source", "pays", "n"]); t.to_csv("inv/comptes.csv", index=False)
x = pd.DataFrame([(*k, v) for k, v in T.items()], columns=["type", "pays", "n"]); x.to_csv("inv/textes.csv", index=False)
t = t.assign(niv=t.niveau)
print("total", t.n.sum(), "| pays", t.pays.nunique()); print(t.pivot_table(index="secteur", columns="niv", values="n", aggfunc="sum", fill_value=0).assign(total=lambda z: z.sum(axis=1), nb_pays=t.groupby("secteur").pays.nunique()))
print(t.groupby(["secteur", "source"]).n.sum().to_string()); print(x.groupby("type").n.sum().to_dict())
print(t.groupby("pays").n.sum().sort_values().to_dict())
