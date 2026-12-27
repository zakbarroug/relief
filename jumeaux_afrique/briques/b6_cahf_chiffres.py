"""Brique 6 : annuaire CAHF 2025-2026, tableaux « Key Figures » des 54 pays.
Usage : python b6_cahf_chiffres.py <annuaire.pdf> <pages.json> <sortie.csv>
Le PDF est fourni par l'utilisateur (tous droits réservés CAHF, usage interne, citer la source)."""
import sys, os, re, json, collections, pandas as pd, pdfplumber
pdf, pages, sortie = sys.argv[1:4]; P = json.load(open(pages)); K = sortie + ".mots.json"   # mots gardés pour relancer vite
if os.path.exists(K): M = json.load(open(K))
else:
    d = pdfplumber.open(pdf); M = {i: [{k: w[k] for k in ("x0", "top", "size", "text")} for w in d.pages[a + 5].extract_words(keep_blank_chars=True, x_tolerance=1.5, extra_attrs=["size"])] for i, a in P.items() if a < 287}; json.dump(M, open(K, "w"))
C = [  # indicateur, motif du libellé, unité
 ("taux_de_change_usd", r"^exchange rate", "monnaie locale par USD"), ("population", r"^total population", "habitants"), ("menages", r"^total households", "ménages"), ("croissance_population_pct", r"^population growth", "%"), ("urbanisation_taux_pct", r"^urbani[sz]ation rate", "%"),
 ("population_urbaine", r"^urban individuals|^urban population(?! living)", "habitants"), ("population_urbaine_pct", r"^percent urban|^percentage urban", "%"), ("taille_menage", r"^avg household size|^average household size", "personnes"), ("taille_menage_urbain", r"^urban$", "personnes"), ("taille_menage_b50", r"^b50", "personnes"),
 ("pib_usd", r"^gdp \(current", "USD"), ("croissance_pib_pct", r"^gdp growth", "%"), ("pib_habitant_usd", r"^gdp per capita", "USD"), ("taux_bon_tresor_pct", r"^treasury", "%"), ("prime_risque_pct", r"^risk premium", "%"), ("inflation_pct", r"^inflation rate", "%"), ("gini", r"^gini", "indice"), ("idh", r"^hdi", "indice"), ("pauvrete_3usd_pct", r"^poverty", "%"),
 ("chomage_pct", r"^unemployment", "%"), ("emploi_informel_pct", r"^informal employment", "%"), ("femmes_emploi_formel_pct", r"^percentage of women (?:participating|in) ", "%"), ("femmes_emploi_informel_pct", r"^informal,|^informal$|^informal \[|^informal 20", "%"), ("salaire_minimum", r"^minimum wage", "monnaie locale"), ("macon_jour", r"^daily rate for a mason", "monnaie locale"), ("charpentier_jour", r"^carpenter", "monnaie locale"),
 ("deficit_logements", r"^reported housing backlog|^housing backlog", "logements"), ("population_urbaine_bidonvilles_pct", r"^percentage of urban population living in slums", "%"), ("electricite_pct", r"^access to electricity", "%"), ("assainissement_base_pct", r"^basic sanitation", "%"), ("eau_base_pct", r"^(?:basic )?(?:drinking )?water|^basic drinking", "%"), ("date_politique_logement", r"^date of the current", "année"),
 ("banques", r"^number of registered banks", "nombre"), ("microfinances", r"^micro ?-?lenders", "nombre"), ("taux_pret_pct", r"^average lending", "%"), ("taux_hypothecaire_pct", r"^mortgage interest rate", "%"), ("taux_aides", r"^are interest rates", "oui ou non"), ("adultes_pret_logement_pct", r"^percentage of adult population", "%"), ("prets_hypothecaires_nombre", r"^number of residential mortgages", "prêts"), ("prets_hypothecaires_valeur", r"^value of residential mortgages", "monnaie locale"), ("prets_pib_pct", r"^ratio of mortgages", "%"),
 ("logements_neufs_an", r"^total number of newly built", "logements"), ("part_grands_promoteurs_pct", r"^estimated percentage of housing built", "%"), ("part_autoconstruction_pct", r"^from household|^(?:from )?(?:household|small[- ]scale|incremental|small and)", "%"), ("part_autres_pct", r"^other$|^other \[", "%"), ("prix_neuf_min_promoteur_urbain", r"^price of the cheapest", "monnaie locale"), ("surface_neuf_min_m2", r"^size of that cheapest", "m²"), ("loyer_mensuel_neuf_min", r"^typical monthly rental", "monnaie locale"), ("loyer_1_chambre", r"^(?:avg|average) rental", "monnaie locale"),
 ("femmes_proprietaires_pct", r"^percentage of women who own", "%"), ("ciment_50kg", r"^price of a 50", "monnaie locale"), ("tole_m2", r"^price of 0\.5", "monnaie locale"), ("nd_gain", r"^ability to withstand", "indice"), ("population_basse_altitude_pct", r"^population living in areas", "%"), ("projets_edge", r"^number of edge", "projets"), ("logements_edge", r"^homes", "logements"), ("energie_renouvelable_pct", r"^renewable", "%")]
DEBUT = re.compile("|".join(m.replace("^", "^") for n, m, u in C if n not in ("taille_menage_urbain", "taille_menage_b50", "femmes_emploi_informel_pct", "part_autres_pct", "logements_edge", "eau_base_pct", "assainissement_base_pct", "taux_aides", "pauvrete_3usd_pct", "microfinances", "charpentier_jour", "idh", "croissance_pib_pct", "urbanisation_taux_pct", "menages", "population_urbaine_pct", "part_autoconstruction_pct")))
V = re.compile(r"\d[\d\s\u00a0\u202f,]*(?:\.\d+)?")
def simple(v):
    if not re.search(r"\d", v) or v.count("%") > 1: return None
    a = V.findall(v)
    if len([z for z in a if z.strip()]) > 1 and re.search(r"\d\s*(?:-|–|to)\s*[A-Z$€£₦]*\s*\d", v): return None   # fourchette : gardée en texte
    x = re.sub(r"[\s\u00a0\u202f]", "", a[0])
    x = x.replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", x) else x.replace(",", ".") if x.count(",") == 1 and "." not in x else x.replace(",", "")
    try: n = float(x)
    except ValueError: return None
    k = re.search(r"(?<![a-z])(trillion|billion|million|thousand)\b|\d\s*(tn|bn|k)\b", v, re.I)
    if k: n *= {"trillion": 1e12, "tn": 1e12, "billion": 1e9, "bn": 1e9, "million": 1e6, "thousand": 1e3, "k": 1e3}.get((k[1] or k[2]).lower(), 1)
    return -n if re.match(r"^\s*[-−–]\s*\d", v) else n
R = []; B = []
for iso, a in P.items():
    if a >= 287: continue
    W = M[iso]
    W = [w for w in W if w["x0"] > 285 and 6.4 < w["size"] < 7.6 and w["x0"] - 311 > -12 and w["top"] > 90]
    fin = min([w["top"] for w in W if w["text"].strip().startswith("NB:")] or [760]); W = [w for w in W if w["top"] < fin]
    c = collections.Counter(round(w["x0"]) for w in W if w["x0"] > 440 and re.search(r"\d|--|Yes|No", w["text"])); xv = c.most_common(1)[0][0]
    L = collections.defaultdict(lambda: [[], []])
    for w in sorted(W, key=lambda w: (w["top"], w["x0"])):
        y = next((k for k in L if abs(k - w["top"]) < 2.6), w["top"]); L[y][w["x0"] >= xv - 3].append((w["x0"], w["text"].strip()))
    L = {y: [" ".join(t for _, t in sorted(z)) for z in v] for y, v in L.items()}
    O = []; buf = ""; pend = ""
    for y in sorted(L):
        g, v = (z.strip() for z in L[y])
        if buf and DEBUT.search(g.lower()): O.append([buf, ""]); buf = ""
        if v and not g and not buf and not O: pend = v + " "
        elif v and not g and not buf and O: O[-1][1] += " " + v
        elif v: O.append([(buf + " " + g).strip(), pend + v]); buf = ""; pend = ""
        else:
            buf = (buf + " " + g).strip()
    vus = set()
    for lab, val in O:
        la = [z.strip() for z in lab.split("|") if z.strip()]; va = [z.strip() for z in val.split("|")]
        if len(va) < len(la): va += [""] * (len(la) - len(va)); 
        an = re.findall(r"\b(20[0-2]\d)\b", lab)
        for i, l in enumerate(la):
            k = next((n for n, m, u in C if re.search(m, l.lower())), None)
            if not k: B.append((iso, "libellé inconnu", l, va[i])); continue
            if k in vus: B.append((iso, "doublon", l, va[i])); continue
            vus.add(k); y = re.findall(r"\b(20[0-2]\d)\b", l) or an[-1:]; s = va[i]; u = next(u for n, m, u in C if n == k)
            vide = not s or s in ("--", "-", "–", "- -", "n/a", "N/A"); R.append((iso, k, "2025-2026", y[0] if y else None, s, None if vide else simple(s), u, "absent" if vide else "extrait", a, l))
        if len([z for z in val.split("|")]) != len(la): B.append((iso, "nombre de cases", lab, val))
    for n, m, u in C:
        if n not in vus: B.append((iso, "manque", n, ""))
D = pd.DataFrame(R, columns=["iso3", "indicateur", "edition", "annee", "valeur_source", "valeur_simple", "unite", "statut", "page", "libelle"]); D.to_csv(sortie, index=False)
print(D.iso3.nunique(), "pays", len(D), "cases", (D.statut == "extrait").sum(), "renseignées", D.valeur_simple.notna().sum(), "numériques")
print(collections.Counter(b[1] for b in B)); print(collections.Counter(b[2] for b in B if b[1] == "manque").most_common(20))
for b in [b for b in B if b[1] != "manque"][:45]: print(b)
