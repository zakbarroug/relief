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
# Hors compte : les enquêtes ménage par ménage ou personne par personne (jamais de fiche individuelle dans la base), et les fichiers que la brique 12 a transformés en tables.
HORS = re.compile(r"reach_som_dataset_ksm|_socioeconomicimpact_idps_|zenodo/10108308/|zenodo/24982366/|700_malawienergyaccess"
                  r"|(democratic-republic-of-the-congo|central_african_republic|sudan|libya|ethiopia|nigeria)_uscb_|liste-des-villages-du-recensement-2006|percentage-of-poor-housing-at-location|beira_bairros|moz_admbnda_adm4")
T, Z, vus = collections.Counter(), [], set(); FC = []                 # FC : les fichiers d'origine comptés, pour b13_dossier.py
for l in open("inv/fichiers.jsonl"):
    r = json.loads(l); f = r["fichier"]
    if HORS.search(f): continue
    g = os.path.basename(f); n = {k: v for k, v in r["lignes"].items() if k != "?"}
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
        FC.append((f, s_, v_, {"maroc": "data.gov.ma", "zenodo": "jeux de recherche (Zenodo)", "energydata": "energydata.info", "divers": "autres fichiers HDX"}[r["secteur"]], sum(v for p, v in n.items() if pays(p)), " ".join(r["pays"])))
        continue
    for deb, mot, s_, v_, nom in REGLES:
        if f.startswith(deb) and mot in f:
            if "world-bank-combined" in f and "indicators_" not in g: break
            for p, v in n.items(): plus(s_, v_, nom, p, v)
            if n: FC.append((f, s_, v_, nom, sum(v for p, v in n.items() if pays(p)), " ".join(r["pays"])))
            break
pd.DataFrame(FC, columns=["fichier", "secteur", "niveau", "source", "lignes", "pays"]).to_csv("inv/fichiers_comptes.csv", index=False)

# Logement : profils SDI, programmes
for l in open("sdi/quartiers.jsonl"): plus("Logement et habitat précaire", "lieu", "bidonvilles décrits par leurs habitants (SDI)", json.loads(l)["pays"].replace("-", " "))
plus("Logement et habitat précaire", "lieu", "programmes de logement sud-africains", "ZAF", 11679)
for p, n in pd.read_csv("tout/peuplement/relief_peuplement/relief_peuplement/donnees/operations.csv").pays.value_counts().items(): plus("Logement et habitat précaire", "lieu", "opérations étudiées", p, n)
x = pd.read_parquet("base/cahf_chiffres.parquet"); x = x[(x.statut != "absent") & ~x.deja_en_base]
for p, n in x.iso3.value_counts().items(): plus("Logement et habitat précaire", "pays", "marché du logement (CAHF, éditions 2024 et 2025-2026)", p, n)
for p, n in pd.read_parquet("base/regions_logement.parquet").iso3.value_counts().items(): plus("Logement et habitat précaire", "région", "logement par région (recensements)", p, n)
for f, nom in (("cahf_programmes", "programmes décrits par CAHF, ses sources, Habitat III et ONU-Habitat"), ("cahf_faits", "faits tirés de CAHF, ses sources, Habitat III et ONU-Habitat"), ("programmes_logement", "programmes de la Banque mondiale lus"), ("trajectoires", "constats sur l'après")):
    x = pd.read_parquet(f"base/{f}.parquet"); x = x[x.proche_de.isna()] if "proche_de" in x else x; vil = x["lieu"].ne("pays entier") if f == "cahf_faits" else (x["villes"].fillna("[]").str.len() > 2) if f == "programmes_logement" else x.ville.fillna("").ne("") | (x.quartiers.fillna("[]").str.len() > 2)
    if f == "cahf_programmes":   # l'échelon vient du placement : quartier ou ville, région, pays
        z = pd.read_parquet("base/cahf_programmes_places.parquet").drop_duplicates("programme").set_index("programme").niveau.reindex(x.index).map({"quartier": "lieu", "ville": "lieu", "région": "région", "pays": "pays"})
        for (p, l), n in x.groupby(["iso3", z]).size().items(): plus("Logement et habitat précaire", l, nom, p, n)
        continue
    for (p, l), n in x.groupby(["iso3", vil]).size().items(): plus("Logement et habitat précaire", "lieu" if l else "pays", nom, p, n)
plus("Logement et habitat précaire", "région", "décrets logement (Algérie)", "DZA", len(pd.read_csv("jo/operations_logement_dz.csv")))
# Brique 8 : recensements par localité, projets d'aide, villes, transports. Les détails par sexe sont gardés dans les fichiers, jamais comptés.
LOGT, VIE8 = "Logement et habitat précaire", "Conditions de vie"
x = pd.read_parquet("base/localites_recensees.parquet"); x = x[(x.controle != "somme fausse") & (x.iso3 != "MAR")]      # Maroc : compté avec les douars
for c in ("population", "menages"):
    for p, n in x[x[c].notna()].iso3.value_counts().items(): plus("Habitants", "lieu", "recensements par village et quartier", p, n)
x = pd.read_parquet("base/ouganda_2024_paroisses.parquet"); x = x[[c for c in x.columns if not re.search(r"_h$|_f$|^hommes$|^femmes$|^region$|^district$|^nom$|^parent$|^menages_t", c)]].notna().sum()
for c, n in x.items():
    s_ = RES if re.match("eau_|lumiere", c) else LOGT if re.match("toilettes|defecation", c) else "École" if re.match("jamais|hors_e|pop_[136]", c) else "Économie et emploi" if re.match("chom|neet|men_subs|men_pdm", c) else VIE8 if re.match("telephone|internet|men_|assurance", c) else "Habitants"
    plus(s_, "lieu", "Ouganda 2024 par paroisse", "UGA", int(n))
x = pd.read_parquet("base/maroc_douars_2014.parquet", columns=["secteur", "sexe"])
for s_, n in x[x.sexe == "ensemble"].secteur.astype(str).value_counts().items(): plus(s_, "lieu", "Maroc 2014 par douar", "MAR", n)
for s_, n in pd.read_parquet("base/maroc_communes_2004_2024.parquet", columns=["secteur"]).secteur.value_counts().items(): plus(s_, "région", "Maroc par commune (2004, 2014, 2024)", "MAR", n)
x = pd.read_parquet("base/villes_africapolis.parquet")
for c in x.columns:
    if re.match("population|built", c):
        for p, n in x[x[c].notna()].iso3.value_counts().items(): plus("Bâti et quartiers" if c[0] == "b" else "Habitants", "lieu", "villes d'Africapolis (1950-2020)", p, n)
for p, n in pd.read_parquet("base/atlas_expansion_urbaine.parquet").iso3.value_counts().items(): plus("Bâti et quartiers", "lieu", "Atlas of Urban Expansion", p, n)
for p, n in pd.read_parquet("base/arrets_transport.parquet").iso3.value_counts().items(): plus(RES, "lieu", "arrêts de transport (GTFS)", p, n)
# Brique 9 : tableaux officiels pris par lien direct. Comptés : toutes zones confondues (ni détail par sexe, ni détail urbain/rural, gardés dans le fichier).
x = pd.read_parquet("base/mesures_instituts.parquet"); x = x[(x.sexe == "ensemble") & ((x.milieu == "ensemble") | x.iso3.isin(["SEN", "MDG"]) | (x.niveau == "ville"))]
for (p, s_, l), n in x.groupby(["iso3", "secteur", "niveau"]).size().items(): plus(s_, "région" if l in ("région", "département", "commune", "district", "arrondissement") and p != "SEN" or l == "département" else "lieu", "tableaux officiels par lien direct (2026)", p, n)
# Brique 10 : Égypte, villages 2017 et quartiers, villes et villages 1996. Détails par sexe gardés, pas comptés.
x = pd.read_parquet("base/mesures_egypte.parquet"); x = x[x.compte]
for s_, n in x.groupby("secteur").size().items(): plus(s_, "lieu", "recensements d'Égypte par village et quartier (1996, 2017)", "EGY", n)
# Brique 11 : recensements par quartier et village ouverts fin 2026 (Éthiopie 2007, Guinée 2014, Zimbabwe 2022, São Tomé 2012, Botswana 2011, Côte d'Ivoire 2021).
x = pd.read_parquet("base/localites_nat5.parquet"); x = x[x.controle == "total juste"]
for c in ("population", "menages", "logements"):
    for (p, l), n in x[x[c].notna()].assign(l=lambda t: t.niveau.eq("sous-préfecture").map({True: "région", False: "lieu"})).groupby(["iso3", "l"]).size().items(): plus(LOGT if c == "logements" else "Habitants", l, "recensements par quartier et village (récolte de fin 2026)", p, n)
for p, n in pd.read_parquet("base/lieux_places.parquet").iso3.value_counts().items(): plus("Bâti et quartiers", "lieu", "villages et quartiers placés sur la carte", p, n)
x = pd.read_parquet("base/mesures_nat5.parquet"); x = x[x.compte]
for (p, s_, l), n in x.assign(l=x.niveau.astype(str).eq("wereda").map({True: "région", False: "lieu"})).groupby(["iso3", "secteur", "l"], observed=True).size().items(): plus(s_, l, "recensements par quartier et village (récolte de fin 2026)", p, n)
# Rwanda : secteurs administratifs (environ 30 000 habitants, donc « région »), 2007-2008, 2012 et 2022. Études de ville : communes = région, quartiers = lieu.
x = pd.read_parquet("base/rwanda_secteurs.parquet"); x = x[x.compte]
for s_, n in x.secteur.value_counts().items(): plus(s_, "région", "Rwanda, profils par secteur 2007-2022", "RWA", n)
x = pd.read_parquet("base/mesures_villes.parquet"); x = x[x.compte]
for (p, s_, l), n in x.assign(l=x.niveau.eq("commune").map({True: "région", False: "lieu"})).groupby(["iso3", "secteur", "l"]).size().items(): plus(s_, l, "études de ville par quartier (JICA et autres)", p, n)
# Sénégal : concessions (parcelles habitées) par quartier et village, 1988, 2013, 2023 ; 2002 par commune seulement. Habitants et ménages sont déjà comptés plus haut.
x = pd.read_parquet("base/senegal_localites.parquet"); plus(LOGT, "lieu", "Sénégal, concessions par quartier et village", "SEN", int(((x.annee != 2002) & x.concessions.gt(0)).sum()))
x = pd.read_parquet("base/senegal_communes.parquet"); plus("Habitants", "région", "Sénégal, communes en 2002", "SEN", int(x.population_2002.notna().sum() + x.menages_2002.notna().sum())); plus(LOGT, "région", "Sénégal, communes en 2002", "SEN", int(x.concessions_2002.notna().sum()))
# Brique 12 : tableaux du Bureau du recensement américain (HDX), Burkina 2006, Érythrée 2002, Kenya 1999, Beira, Hargeisa ; contours bâtis, noms de lieux, wards, équipements (GRID3, OCHA).
x = pd.read_parquet("base/mesures_uscb.parquet"); x = x[x.compte]
for (p, s_, l), n in x.groupby(["iso3", "secteur", "echelle"], observed=True).size().items(): plus(s_, l, "recensements par quartier et commune (US Census Bureau, HDX)", p, n)
x = pd.read_parquet("base/localites_b12.parquet"); x = x[x.controle != "somme fausse"]
for c in ("population", "menages"):
    for p, n in x[x[c].notna()].iso3.value_counts().items(): plus("Habitants", "lieu", "recensements par village (HDX, brique 12)", p, n)
x = pd.read_parquet("base/mesures_b12.parquet"); x = x[x.compte]
for (p, s_, l), n in x.assign(l=x.niveau.eq("location").map({True: "région", False: "lieu"})).groupby(["iso3", "secteur", "l"]).size().items(): plus(s_, l, "enquêtes et recensements par quartier (HDX, brique 12)", p, n)
for p, n in pd.read_parquet("base/lieux_batis.parquet", columns=["iso3"]).iso3.value_counts().items(): plus("Bâti et quartiers", "lieu", "villes, bourgs et villages vus du ciel (GRID3)", p, n)   # les hameaux sont gardés, pas comptés
x = pd.read_parquet("base/lieux_ocha.parquet"); x = x[~x.deja_connu & ~x.type.isin(["Avenue", "Bloc", "Îlot"])]
for p, n in x.iso3.value_counts().items(): plus("Bâti et quartiers", "lieu", "villages et quartiers nommés (OCHA, GRID3, OIM)", p, n)
x = pd.read_parquet("base/zones_locales.parquet"); x = x.assign(n=1 + x.batiments.notna())      # surface, et bâtiments en RD Congo
for p, n in x.groupby("iso3").n.sum().items(): plus("Bâti et quartiers", "lieu", "wards et aires de santé (surface, bâtiments)", p, n)
x = pd.read_parquet("base/equipements_grid3.parquet")                       # on suppose que tout ce que la base avait déjà y est : on ne compte que le surplus
for (p, g), n in x.groupby(["iso3", "genre"]).size().items():
    s_ = "Santé" if g == "santé" else "École"; plus(s_, "lieu", f"{'centres de santé' if g == 'santé' else 'écoles'} de GRID3, en plus", p, max(0, n - C[s_, "lieu", "lieux Overture", p] - C[s_, "lieu", "centres de santé", p]))
for c in ("eleves", "enseignants"): plus("École", "lieu", "élèves et enseignants par école (Nigeria)", "NGA", int(x[c].notna().sum()))
# OpenStreetMap : lieux nommés (sauf ceux déjà dans « quartiers nommés », au même nom et à moins de 1 km environ, et sauf Niger et Rwanda déjà placés) ; zones d'habitation d'au moins 1 ha, une ligne par zone (sa surface).
o = pd.read_parquet("base/osm_lieux.parquet", columns=["iso3", "id", "name", "place", "landuse", "lon", "lat", "surface_km2"]); q = pd.read_parquet("base/quartiers.parquet", columns=["nom", "lon", "lat"])
deja = {(str(n).lower(), round(a * 50) + i, round(b * 50) + j) for n, a, b in q.values for i in (-1, 0, 1) for j in (-1, 0, 1)}
x = o[o.name.notna() & o.place.notna() & ~o.iso3.isin(["NER", "RWA"])]; x = x[[(str(n).lower(), round(a * 50), round(b * 50)) not in deja for n, a, b in x[["name", "lon", "lat"]].values]]
for p, n in x.iso3.value_counts().items(): plus("Bâti et quartiers", "lieu", "lieux nommés d'OpenStreetMap", p, n)
e = pd.read_parquet("base/ensembles_logement.parquet")                       # cités, résidences, estates nommés : comptés en logement, pas une deuxième fois en zones
for p, n in e.iso3.value_counts().add(e[e.logements_annonces.notna()].iso3.value_counts(), fill_value=0).items(): plus(LOGT, "lieu", "ensembles de logements nommés (OpenStreetMap)", p, n)
for p, n in o[o.landuse.eq("residential") & o.surface_km2.ge(.01) & ~o.id.isin(set(e.id))].iso3.value_counts().items(): plus("Bâti et quartiers", "lieu", "zones d'habitation d'OpenStreetMap (surface)", p, n)
# Projets d'aide : une ligne par projet et par point ; sans point, une ligne pour le pays. Une simple mention du logement n'est pas comptée.
x = pd.read_parquet("base/projets_aide_lieux.parquet"); x = x[x.iso3.notna() & ~x.pays_different.astype(bool)]; th = lambda t: LOGT if t in ("logement", "quartier", "ville") else RES if t == "reseaux" else None
q = pd.read_parquet("base/projets_aide.parquet"); q = q[q.compte.astype(bool)]
for (p, t, l), n in x.assign(theme=x.theme.fillna("")).groupby(["iso3", "theme", "precision"]).size().items():
    if th(t): plus(th(t), "lieu" if l in ("exact", "commune", "ville") else "pays" if l == "pays" else "région", "projets d'aide localisés (IATI, AidData)", p, n)
for (p, t), n in q[~q.id.isin(set(x.id))].groupby(["pays", "theme"]).size().items():
    if th(t) and pays(p): plus(th(t), "pays", "projets d'aide sans point (IATI)", p, n)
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
