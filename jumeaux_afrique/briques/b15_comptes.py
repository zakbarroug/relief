"""Brique 15 : ajoute au compte général ce que la récolte de décembre 2026 apporte (une ligne = une donnée, doublons exclus).
Usage : python3 -W ignore b15_comptes.py <dossier_travail>   (après b0_comptes.py, copié en inv/comptes_avant_b14.csv, et b15_fusion.py)"""
import sys, os, re, json, glob, collections, pandas as pd
os.chdir(sys.argv[1]); A = pd.read_csv("inv/comptes_avant_b14.csv", keep_default_na=False); R = []; PAYS = set(A.pays)
def plus(s, l, nom, g):
    for p, n in g.items():
        if p in PAYS and n: R.append((s, l, nom, p, int(n)))
LOG = "Logement et habitat précaire"
P = pd.read_parquet("base/programmes_tous.parquet"); P = P[P.nouveau.astype(str).eq("True")]; niv = P.niveau.map({"site": "lieu", "quartier": "lieu", "commune": "lieu", "ville": "lieu", "région": "région"}).fillna("pays")
for l, g in P.groupby(niv): plus(LOG, l, "programmes de logement ajoutés en décembre 2026", g.iso3.value_counts())
K = pd.read_parquet("base/constats_tous.parquet"); K = K[K.nouveau.astype(str).eq("True")]; li = K.ville.notna() | K.quartiers.notna()
for l, g in K.groupby(li.map({True: "lieu", False: "pays"})): plus(LOG, l, "constats sur l'après ajoutés en décembre 2026", g.iso3.value_counts())
M = pd.read_parquet("base/mesures_locales.parquet"); nv = M.echelle.map({"quartier": "lieu", "maille de 1 km": "lieu", "programme": "lieu", "site": "lieu", "ville": "lieu", "commune": "région", "région": "région", "pays": "pays"}).fillna("pays")
NOMS = {"Prix": "loyers, prix du logement et du terrain, par ville et quartier", "Économie et emploi": "revenus, dépenses et emploi, par ville et quartier", "Réseaux : eau, électricité, routes": "trajets, transports et services, par ville et quartier", "Habitants": "habitants et ménages, tirés de documents lus", LOG: "occupation des logements, tirée de documents lus", "Conditions de vie": "autres mesures locales, tirées de documents lus"}
for (s, l), g in M.groupby([M.secteur, nv]): plus(s, l, NOMS[s], g.iso3.value_counts())
if os.path.exists("base/occupation_observee.parquet"):
    O = pd.read_parquet("base/occupation_observee.parquet"); O = O[O.compte.astype(str).eq("True")]; no = O.echelle.map({"site": "lieu", "tranche": "lieu", "programme": "lieu", "quartier": "lieu", "ville": "lieu", "commune": "région"}).fillna("pays")
    for l, g in O.groupby(no): plus(LOG, l, "logements occupés ou vides, observés à une date", g.iso3.value_counts())
Q = pd.read_parquet("base/equipements_dates.parquet"); Q = Q[Q.compte.astype(str).eq("True")]
for s, g in Q.groupby("secteur"): plus(s, "lieu", "équipements avec leur date d'ouverture ou de création", g.iso3.value_counts())
for f in sorted(glob.glob("base/r14_recensements*.parquet")):       # tableaux de recensement ouverts par les agents : colonnes iso3, secteur, niveau, compte
    x = pd.read_parquet(f); x = x[x.compte.astype(str).eq("True")]
    for (s, l), g in x.groupby(["secteur", "niveau"]): plus(s, l, "recensements par quartier (récolte de décembre 2026)", g.iso3.value_counts())
for f, nom, l in (("maroc_douars_2024", "Maroc 2024 par douar", "lieu"), ("maroc_centres_2014_2024", "Maroc par centre urbain (2014, 2024)", "lieu"), ("pauvrete_petits_territoires", "cartes officielles de pauvreté par petit territoire", None), ("suivi_projets_bm", "projets suivis tous les six mois (Banque mondiale)", None), ("onu_habitat_annexe_2026", "parc, manque et prix du logement par pays, 2010-2023 (ONU-Habitat 2026)", None)):
    if not os.path.exists(f"base/{f}.parquet"): continue
    x = pd.read_parquet(f"base/{f}.parquet")
    if "sexe" in x: x = x[x.sexe.astype(str).eq("ensemble")]; x = x.assign(iso3="MAR")      # les détails par sexe sont gardés, jamais comptés
    if "compte" in x: x = x[x.compte.astype(str).eq("True")]
    for (s, n), g in x.groupby([x.secteur.astype(str), x.niveau if "niveau" in x else pd.Series(l, index=x.index)]): plus(s, n, nom, g.iso3.value_counts())
N = pd.DataFrame(R, columns=["secteur", "niveau", "source", "pays", "n"]); T = pd.concat([A, N], ignore_index=True)[list(A.columns)]; T.to_csv("inv/comptes.csv", index=False)
print(N.groupby(["secteur", "source"]).n.sum().to_string()); print("avant", A.n.sum(), "ajout", N.n.sum(), "après", T.n.sum())
