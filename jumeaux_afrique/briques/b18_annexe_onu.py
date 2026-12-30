"""Brique 18 : annexe statistique du World Cities Report 2026 (ONU-Habitat), pays d'Afrique. Une ligne = un pays, un indicateur, une année.
Ce sont des estimations nationales d'ONU-Habitat : échelle « pays », nature « estimation », jamais ramenées à un quartier.
Usage : python3 b18_annexe_onu.py <dossier_travail> <texte pdftotext -layout>   → base/onu_habitat_annexe_2026.parquet"""
import sys, re, collections, pandas as pd
S, F = sys.argv[1], sys.argv[2]
NOMS = {"Burundi":"BDI","Comoros":"COM","Djibouti":"DJI","Eritrea":"ERI","Ethiopia":"ETH","Kenya":"KEN","Madagascar":"MDG","Malawi":"MWI","Mauritius":"MUS","Mozambique":"MOZ","Rwanda":"RWA","Seychelles":"SYC","Somalia":"SOM","South Sudan":"SSD","Uganda":"UGA","United Republic of Tanzania":"TZA","Tanzania":"TZA","Zambia":"ZMB","Zimbabwe":"ZWE","Angola":"AGO","Cameroon":"CMR","Central African Republic":"CAF","Chad":"TCD","Congo":"COG","Democratic Republic of the Congo":"COD","Equatorial Guinea":"GNQ","Gabon":"GAB","Sao Tome and Principe":"STP","São Tomé and Príncipe":"STP","Algeria":"DZA","Egypt":"EGY","Libya":"LBY","Morocco":"MAR","Sudan":"SDN","Tunisia":"TUN","Botswana":"BWA","Eswatini":"SWZ","Lesotho":"LSO","Namibia":"NAM","South Africa":"ZAF","Benin":"BEN","Burkina Faso":"BFA","Cabo Verde":"CPV","Cape Verde":"CPV","Côte d'Ivoire":"CIV","Côte d’Ivoire":"CIV","Gambia":"GMB","Ghana":"GHA","Guinea":"GIN","Guinea-Bissau":"GNB","Liberia":"LBR","Mali":"MLI","Mauritania":"MRT","Niger":"NER","Nigeria":"NGA","Senegal":"SEN","Sierra Leone":"SLE","Togo":"TGO"}
NOMS |= {"Central African":"CAF","United Republic of":"TZA","United Republic":"TZA","Democratic Republic":"COD","Sao Tome":"STP"}      # noms coupés sur deux lignes dans les tables 3 et 4
A3, A4 = (2010, 2015, 2020, 2023), (2010, 2015, 2020, 2024)
T = {1: ([("parc de logements", "millions de logements"), ("manque de logements", "millions de logements"), ("ménages propriétaires", "%"), ("ménages locataires", "%"), ("âge du parc de logements", "années")], A3),
     2: ([("prix d'un logement rapporté au revenu annuel", "années de revenu"), ("habitants dont le logement prend plus de 30 % du revenu disponible (housing cost overburden)", "%"), ("ménages dont le loyer dépasse 30 % du revenu (rental affordability)", "%"), ("hausse annuelle de la valeur des logements", "%"), ("accès au crédit logement", "%")], A3),
     3: ([("part des citadins vivant en bidonville ou quartier informel", "%"), ("citadins vivant en bidonville ou quartier informel", "milliers de personnes")], A4),
     4: ([("logements à la structure sûre", "%"), ("logements en matériaux durables, en ville", "%"), ("logements surpeuplés, en ville", "%")], A3),
     5: ([("accès à l'électricité, en ville", "%"), ("accès à internet", "%")], A3)}
VAL = r"(?:\.\.\.|…|-|\d[\d,]*(?:\.\d+)?)"; nom = "|".join(sorted(map(re.escape, NOMS), key=len, reverse=True)); L = []; vus = set(); mauvais = []; tab = page = None
for l in open(F, errors="ignore"):
    if m := re.match(r"\[page (\d+)\]", l): page = int(m[1]); continue
    if m := re.search(r"Table (\d)[.:]", l): tab = int(m[1]); continue      # la « suite » de la table 6 est titrée « Table 5: Continued » dans le document
    if tab not in T: continue
    cols, ans = T[tab]; n = len(cols) * 4
    for m in re.finditer(rf"(?:^|\s{{2,}}|(?<=\s))({nom})\*?\s+((?:{VAL}\s*)+?)(?=\s{{3,}}[A-Z]|\s*$|\s+[A-Z][a-zé])", l.rstrip()):
        if l[:m.start(1)].rstrip().endswith(("Republic of the", "Papua New", "Equatorial", "New", "South")) and m[1] in ("Congo", "Guinea", "Sudan"): continue
        v = re.findall(VAL, m[2]); k = (tab, NOMS[m[1]])
        if len(v) != n: mauvais.append((tab, page, m[1], len(v), n, l.strip()[:200])); continue
        if k in vus: mauvais.append((tab, page, m[1], "déjà vu", n, l.strip()[:120])); continue
        vus.add(k)
        if tab == 3: v = ["..." if i < 4 and v[i + 4] in ("-", "...", "…") and float(x if x[0].isdigit() else 0) == 0 else x for i, x in enumerate(v)]      # 0 % sans population = donnée absente (Guinée-Bissau 2010)
        for i, x in enumerate(v):
            if x in ("...", "…", "-"): continue
            c = cols[i // 4]; L.append(dict(iso3=NOMS[m[1]], indicateur=c[0], unite=c[1], annee=ans[i % 4], valeur=float(x.replace(",", "")), nature="estimation", echelle="pays", tableau=tab, page_pdf=page, source="ONU-Habitat, World Cities Report 2026, annexe statistique", source_url="https://unhabitat.org/sites/default/files/2026/05/wcr_2026_statistical_annex.pdf"))
D = pd.DataFrame(L); SEC = {1: "Logement et habitat précaire", 2: "Prix", 3: "Logement et habitat précaire", 4: "Logement et habitat précaire", 5: "Réseaux : eau, électricité, routes"}
D["secteur"] = D.tableau.map(SEC); D["niveau"] = "pays"; D["compte"] = ~D.tableau.isin([3, 5])      # bidonvilles, électricité et internet : déjà comptés avec les séries de la Banque mondiale
print(len(D), "valeurs ;", D.groupby("tableau").iso3.nunique().to_dict()); 
for t in T: print("table", t, "pays absents :", sorted(set(NOMS.values()) - {k[1] for k in vus if k[0] == t}))
for x in mauvais: print("à voir", x)
D.to_parquet(S + "/base/onu_habitat_annexe_2026.parquet", index=False)
