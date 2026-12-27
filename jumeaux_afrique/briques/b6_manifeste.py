"""Brique 6 : la liste des rapports et des sites lus : ceux que CAHF cite (cite_par_cahf), et le reste de la série Habitat III (titre, année, adresse, texte).
Usage : python b6_manifeste.py <dossier_travail>   Écrit cahf/sources_lues.csv"""
import sys, os, json, pandas as pd
os.chdir(sys.argv[1] + "/cahf"); L = []
O = {os.path.basename(r["fichier"])[:-4]: r["adresse"] for r in json.load(open("sources_ouvertes.json")) if r["etat"] == "ok" and r["fichier"].endswith("pdf")}
for n, t, o, a in (("MOZ_ec5f183d", "Moçambique, perfil do sector da habitação", "ONU-Habitat", None), ("ERI_ffd37a7b", "Eritrea: National and Cities Urban Profile", "ONU-Habitat", 2008), ("CMR_bf8da4c9", "Le financement du logement au Cameroun", "Banque mondiale", 2020), ("GAB_b9414ac2", "Le financement du logement au Gabon", "Banque mondiale", 2020),
                   ("VERT_f22c3086", "Le financement du logement en République du Tchad", "Banque mondiale", 2020), ("NER_371855c8", "Niger Urbanization Review", "Banque mondiale", 2021)): L.append((n, t, o, a, O[n], f"src_txt/{n}.txt"))
for c, f, *_ in json.load(open("h3_sel.json")): L.append((f"H3_{c}", f"Rapport national Habitat III, {c[:3]}", "gouvernement, pour ONU-Habitat", None, "https://habitat3.org/wp-content/uploads/" + f, f"h3_sel/H3_{c}.txt"))
for c, t, u, f in (("MUS", "Ministry of Housing and Lands, Housing Division", "https://housing.govmu.org/Pages/Dept%20and%20Org/Divisions/Housing.aspx", "housing.govmu.org_e2939466.html.txt"), ("GMB", "SSHFC, Housing Finance", "https://www.sshfc.gm/housing-finance1", "sshfc.gm_ae6d8eb1.html.txt"),
                   ("SWZ", "Eswatini Housing Board, logements à louer et parcelles", "https://ehb.co.sz/products-services.php", "ehb.co.sz_6b4aafb4.html.txt+ehb.co.sz_80371f57.html.txt"), ("CMR", "MINHDU, logements sociaux (état 2013)", "https://www.minhdu.gov.cm/programmes/logements-sociaux-2/", "minhdu.gov.cm_e602b792.html.txt")): L.append((f"SITE_{c}", t, "site officiel", None, u, "+".join("sites_txt/" + x for x in f.split("+"))))
if os.path.exists("../unh/docs.json"):   # publications d'ONU-Habitat (b7_onu_habitat_*.py)
    for r in json.load(open("../unh/docs.json")):
        if os.path.exists(f"src_lus/UNH_{r['h']}.jsonl"): L.append((f"UNH_{r['h']}", r["titre"], "ONU-Habitat", r["annee"], r["url"], f"../unh/sel/UNH_{r['h']}.txt+../{r['texte']}"))   # l'extrait lu, puis le texte entier
X = pd.DataFrame(L, columns=["fichier", "titre", "organisation", "annee", "adresse", "texte"]); X["lu"] = [os.path.exists(f"src_lus/{n}.jsonl") for n in X.fichier]; X["cite_par_cahf"] = ~X.fichier.str.startswith(("H3_", "UNH_")) | X.fichier.isin(["H3_AGO", "H3_BEN", "H3_MDG"]); X.to_csv("sources_lues.csv", index=False); print(len(X), "sources,", int(X.lu.sum()), "lues")
