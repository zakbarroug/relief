"""Brique 6 : ce que disent les sites officiels cités par CAHF (Maurice, Gambie, Eswatini, Cameroun).
Usage : python b6_sites.py <dossier_travail>   Écrit cahf/src_lus/SITE_<pays>.jsonl, au même format que les textes lus."""
import sys, os, re, html, json
os.chdir(sys.argv[1] + "/cahf"); net = lambda s: re.sub(r"\s+", " ", re.sub("[\u200b\ufeff]", "", html.unescape(re.sub("<[^>]+>", " ", s)))).strip()
def ecrire(n, L):
    open(f"src_lus/SITE_{n}.jsonl", "w").write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in L)); print(n, sum(x["sorte"] == "programme" for x in L), "programmes,", sum(len(x.get("apres") or []) for x in L), "constats,", sum(x["sorte"] == "fait" for x in L), "faits")
def P(iso, nom, q, typ, preuve, ville=None, porteur=None, deb=None, fin=None, prevu=None, livre=None, unite="logements", date=None, prix=None, statut="terminé", apres=()):
    return {"sorte": "programme", "iso3": iso, "nom": nom, "ville": ville, "quartiers": q, "porteur": porteur, "type": typ, "annee_debut": deb, "annee_fin": fin, "prevu": prevu, "livre": livre, "unite": unite, "date_livre": date, "prix": prix, "statut": statut, "apres": list(apres), "preuve": preuve, "page": 1}
A = lambda theme, constat, sens, mesure, preuve: {"theme": theme, "constat": constat, "sens": sens, "mesure": mesure, "preuve": preuve, "page": 1}
F = lambda iso, lieu, theme, fait, v, u, a, preuve: {"sorte": "fait", "iso3": iso, "lieu": lieu, "theme": theme, "fait": fait, "valeur": v, "unite": u, "annee": a, "preuve": preuve, "page": 1}
# Maurice : quatre tableaux de la page du ministère, un site par ligne
t = open("sites/housing.govmu.org_e2939466.html", encoding="utf8", errors="replace").read(); T = [[[net(c) for c in re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", r)] for r in re.findall(r"(?is)<tr.*?</tr>", x)] for x in re.findall(r"(?is)<table.*?</table>", t)]
ent = lambda v: int(re.sub(r"\D", "", v)); lieu = lambda s: re.sub(r"^H ermitage", "Hermitage", re.sub(r"\s*(?:\(.*?\)|–.*|,.*|\bPhase.*)", "", s)).strip(); num = lambda s: re.sub(r"\s+\d$|\s+II$", "", lieu(s)); L = []
for i, org, liv in ((1, "NHDC", 0), (2, "NSLD", 0), (8, None, 1)):
    o = org; s = 0
    for r in T[i]:
        if len(r) == 1: o = "NHDC" if "NHDC" in r[0] else "NSLD" if "NSLD" in r[0] else o
        if len(r) != 3 or not r[0].isdigit(): continue
        n = ent(r[2]); s += n; L.append(P("MUS", f"Logements {o} de {r[1].replace('H ermitage', 'Hermitage')}", [num(r[1])], "logements construits", " ".join(r[1:]), porteur=o, prevu=None if liv else n, livre=n if liv else None, statut="terminé" if liv else "en cours", date=None))
    print("tableau", i, "somme", s)
soin = {}
for i in (5, 6):
    d = ""
    for r in T[i][1:]:
        if len(r) == 4: d = r[1]; r = r[2:]
        if len(r) == 2 and r[0] != "TOTAL": soin.setdefault(r[0].strip(" ,"), []).append((d, ent(r[1]), " ".join(r), i))
FRT = {"Rehab": "réseau d’eaux usées refait", "Roof waterproofing and Paint": "toits à étancher et immeubles à repeindre", "Roof waterproofing and Rem": "toits à étancher et réparations", "Constr": "drainage et bassin contre les inondations"}
for s, w in soin.items():
    q = re.sub(r"\s*\(.*|\s+-.*", "", s); ap = [A("entretien", f"Cité de {s} : {next(v for k, v in FRT.items() if d.startswith(k))}, {n} logements ({'travaux terminés' if i == 5 else 'travaux en cours'}).", "mitigé", True, p) for d, n, p, i in w]
    L.append(P("MUS", f"Réhabilitation de la cité de {s}", [q], "amélioration de quartier", w[0][2], porteur="NHDC", prevu=w[0][1] if w[0][3] == 6 else None, livre=w[0][1] if w[0][3] == 5 else None, statut="terminé" if w[0][3] == 5 else "en cours", apres=ap))
L.append(F("MUS", "pays entier", "statut d'occupation", "19 442 familles possèdent une ancienne maison CHA ; depuis 2007 l’État leur vend le terrain.", 19442, "maisons", None, "There are 19,442 owners of ex-CHA houses across the island"))
ecrire("MUS", L)
# Gambie : les cités de la SSHFC
o = "SSHFC"; ecrire("GMB", [
 P("GMB", "Bakoteh Housing Project", ["Bakoteh"], "logements construits", "The Bakoteh Housing Project (1980 â€“ 1983)", "Serekunda", o, 1980, 1983, livre=200, date=1983),
 P("GMB", "Kanifing East Site and Services Scheme", ["Kanifing"], "parcelles viabilisées", "Kanifing East Site and Services Scheme (1985 â€“ 1989)", "Serekunda", o, 1985, 1989, livre=743, unite="parcelles", date=1989, apres=[A("qui habite", "Kanifing East : plus de la moitié des bénéficiaires gagnaient moins de 500 dalasis par mois en 1985-1986.", "neutre", True, "with over 50% earning less than D500.00 per month (1985/86)")]),
 P("GMB", "Brusubi, phase 1", ["Brusubi"], "parcelles viabilisées", "BRUSUBI PHASE I: comprises 1006 Residential Serviced Plots", "Serekunda", o, 1995, 2003, livre=1006, unite="parcelles"),
 P("GMB", "Brusubi, extension de la phase 1", ["Brusubi"], "logements construits", "BRUSUBI PHASE I Ext 66 complete housing units, 39 residential Serviced plots", "Serekunda", o, 1995, 2003, livre=66),
 P("GMB", "Brusubi, phase 2", ["Brusubi"], "parcelles viabilisées", "BRUSUBI PHASE 2: comprises 605 Residential Serviced plots, 100 Core housing units, 100 complete housing units", "Serekunda", o, 1995, 2003, livre=605, unite="parcelles"),
 P("GMB", "Brusubi, extension de la phase 2", ["Brusubi"], "parcelles viabilisées", "BRUSUBI PHASE II Ext. comprises of 735 Residential plots", "Serekunda", o, 1995, None, livre=735, unite="parcelles"),
 P("GMB", "Tujereng Housing Project", ["Tujereng"], "parcelles viabilisées", "The Tujereng Project comprises 1515 residential plots, 11 Business plots 94 plots earmarked for the development of complete housing units", None, o, prevu=1515, unite="parcelles", statut="en cours"),
 P("GMB", "Jabang Housing Project", ["Jabang"], "parcelles viabilisées", "The Jabang Project has a total of 817 residential plots, 29 Business plots and 39 plots reserved for the development of complete housing units", None, o, prevu=817, unite="parcelles", statut="en cours"),
 P("GMB", "Brikama Jamisa Housing Project", ["Jamisa"], "parcelles viabilisées", "The Brikama Jamisa Project is composed of 354 residential plots, 42 Business Plots and 70 Plots set aside for complete housing units", "Brikama", o, prevu=354, unite="parcelles", statut="en cours")])
# Eswatini : le parc locatif public et les lotissements
o = "Eswatini Housing Board"; ecrire("SWZ", [
 P("SWZ", "Immeubles locatifs de Matsapha", ["Matsapha"], "location", "The Matsapha Estate, holding 580 units and 1 shop", "Matsapha", o, livre=580, prix="1 795 à 6 255 emalangeni par mois", apres=[
   A("qui habite", "Prévus pour les salariés, les immeubles accueillent aussi des indépendants et quelques entreprises, faute de logements à louer.", "neutre", False, "due to the growth of the economy and scarcity of rental units the Eswatini Housing Board now accommodate self-employed Emaswati"),
   A("entretien", "L’office dit avoir entretenu les immeubles de façon régulière depuis plus de 35 ans (déclaration du propriétaire).", "mieux", False, "Having been entrusted with managing the Estate for more than 35 years. Housing Board has ensured a consistent upkeep of the units")]),
 P("SWZ", "Immeubles locatifs de Mbabane", [], "location", "580 units in Matsapha and 453 units in Mbabane", "Mbabane", o, livre=453, prix="1 795 à 6 255 emalangeni par mois"),
 P("SWZ", "Maisons de ville de Mbangweni", ["Mbangweni"], "location", "increased the rental units in 2010 by constructing 4 blocks of 8 units at Mbangweni", "Mbabane", o, 2010, 2010, livre=32, date=2010),
 P("SWZ", "Woodlands Extension 2", ["Woodlands"], "parcelles viabilisées", "EHB developed this second phase offering a total of 283 plots with an average size of 1000sqm", "Mbabane", o, prevu=283, unite="parcelles", statut="en cours", apres=[A("occupation", "Woodlands, première phase : toutes les parcelles étaient vendues en 2015.", "mieux", True, "following the first phase of Woodlands Township which was sold out in 2015")])])
# Cameroun : les deux grands sites, état 2013
o = "MINHDU"; ecrire("CMR", [
 P("CMR", "Logements sociaux d’Olembé, première phase (état 2013)", ["Olembé"], "logements construits", "A Yaoundé/Olembé, Une 1ère phase des travaux porte sur la construction de 500 logements par 13 PME nationales (soit 80 logements témoins achevés", "Yaoundé", o, prevu=500, livre=80, statut="en cours"),
 P("CMR", "Logements sociaux de Mbanga Bakoko (état 2013)", ["Mbanga Bakoko"], "logements construits", "A Douala/Mbanga Bakoko, 1.175 logements sont en cours de construction par 23 PME nationales", "Douala", o, prevu=1175, statut="en cours"),
 F("CMR", "Olembé, Yaoundé", "production de logements", "À Olembé, 500 logements mis en vente en septembre 2013 : 400 de type T4 (99 à 105 m²) et 100 de type T5 (121 à 123 m²).", 500, "logements", 2013, "Nous avons 400 logements T4 et 100 logements T5"),
 F("CMR", "Mbanga Bakoko, Douala", "production de logements", "À Mbanga Bakoko, 435 logements T4 et 740 logements T5 mis en vente en 2013.", 1175, "logements", 2013, "nous avons 435 logements T4 et 740 logements T5")])
