"""Brique 17 : lit les tableaux d'indicateurs des rapports de suivi de la Banque mondiale (un rapport tous les six mois par projet).
Usage : python3 -W ignore b17_suivi_bm.py <dossier_travail>   Lit c2/doc/ISR/txt/<projet>_<date>_<id>.txt, écrit base/suivi_projets_bm.parquet.
Une ligne = une valeur mesurée, d'un indicateur, à une date. Les valeurs de départ et les objectifs sont à côté, jamais comptés.
Quatre mises en page : 2010 (A0), 2011-2014 (A), 2014-2024 (B), 2024 et après (C)."""
import sys, os, re, glob, json, collections, unicodedata, pandas as pd
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(sys.argv[1]); D = "c2/doc/ISR/"
DT = r"\d{1,2}-[A-Z][a-z]{2,3}-\d{4}"; MY = r"[A-Z][a-z]{2}/\d{4}"
BRUIT = re.compile(r"Public Disclosure|^\s*Page \d+ of|Report No|^\s*The World Bank\b|Implementation Status|PHIND|^\s*\d{1,2}/\d{1,2}/\d{4}|Page \d+ of \d+")
def jetons(l): return [(m.start(), m.end(), m.group().strip()) for m in re.finditer(r"\S+(?: \S+)*", l)]
def ranger(J, X):                      # chaque morceau va dans la colonne la plus proche
    R = [None] * len(X)
    for a, b, t in J:
        i = min(range(len(X)), key=lambda i: min(abs(a - X[i][0]), abs((a + b) / 2 - (X[i][0] + X[i][1]) / 2)))
        R[i] = t if R[i] is None else R[i] + " " + t
    return R
prop = lambda s: re.sub(r"\s+", " ", re.sub(r"^[\W_]+", "", s or "")).strip()
def lire_A0(L):
    O = []; i = 0
    while i < len(L):
        if re.search(r"Indicator Name\s+Value\s+Value\s+Value", L[i]):
            X = [(m.start(), m.end() + 6) for m in re.finditer("Value", L[i])]; nom = []; v = [None] * 3; d = [None] * 3; k = i + 1; etat = "v"
            while k < len(L) and k < i + 40 and not re.match(r"\s*(Indicator|Type)\s{3,}", L[k]):
                if not BRUIT.search(L[k]):
                    J = jetons(L[k]); g = [j for j in J if j[0] < X[0][0] - 4]; r = [j for j in J if j[0] >= X[0][0] - 4]; nom += [j[2] for j in g]
                    if r and all(j[2] == "Date" for j in r): etat = "d"
                    elif r: (v if etat == "v" else d)[:] = [a if a is not None else b for a, b in zip(v if etat == "v" else d, ranger(r, X))]
                k += 1
            u = next((m.group(1) for z in L[k:k + 4] if (m := re.match(r"\s*\w+ Indicator\w*(?: \w+)?\s{3,}(\w+)", z))), None)
            O.append((" ".join(nom), u, v[0], d[0], None, None, v[1], d[1], v[2], d[2], None)); i = k
        else: i += 1
    return O
def lire_A(L):
    O = []; V = [i for i, l in enumerate(L) if re.search(r"\s(?:Value)\s{2,}\S", l) and not re.search("Value.*Value", l)]
    for n, i in enumerate(V):
        x = re.search(r"\sValue\s{2,}", L[i]).start() + 1; fin = V[n + 1] if n + 1 < len(V) else i + 25; g = []; u = None; dl = None; com = []; ux = None
        for k in range(i, min(fin, i + 30)):
            if BRUIT.search(L[k]) or re.search(r"Indicator Name|Data on Financial|Intermediate Results|Project Development Objective Ind", L[k]):
                if re.search(r"Data on Financial|Intermediate Results|Indicator Name|Project Development Objective Ind", L[k]): break
                continue
            for a, b, t in jetons(L[k]):
                if a < x - 1 and k == i:
                    if a > x - 40 and a > 60 or re.fullmatch(r"Number|Percentage|Text|Yes/No|Hectare.*|Kilomet.*|Amount.*|Days|Months|Cubic.*|Metric.*|Square.*", t): u, ux = t, a
                    elif not re.fullmatch(r"[^\w]{1,2}", t): g.append(t)
                elif a < x - 1 and (ux is None or a < ux - 3) and not re.fullmatch(r"Sub Type|Breakdown|Supplemental|[^\w]{1,2}", t): g.append(t)
            if dl is None and k > i and re.search(r"\sDate\s", L[k]) : dl = L[k]
        J = [j for j in jetons(L[i]) if j[0] > x + 3]; Q = [j for j in jetons(dl or "") if j[0] > x + 3]; X = [(a, b) for a, b, t in Q] if len(Q) == 3 else [(a, b) for a, b, t in J] if len(J) == 3 else None
        if X is None: continue
        v, d = ranger(J, X), ranger(Q, X); O.append((" ".join(g), u, v[0], d[0], None, None, v[1], d[1], v[2], d[2], "sous" if any("Sub Type" in z for z in L[i:min(fin, i + 4)]) else None))
    return O
def lire_B(L):
    O = []; H = [i for i, l in enumerate(L) if re.search(r"Baseline\s+Actual \(Previous\)\s+Actual \(Current\)", l)]
    for n, i in enumerate(H):
        h = L[i]; X = [(m.start(), m.end()) for m in re.finditer(r"Baseline|Actual \(Previous\)|Actual \(Current\)|End Target|Target", h)][:4]; nom = []; k = i - 1; av = H[n - 1] if n else -1; vides = 0
        while k > av and k > i - 16:
            if L[k].strip() == "" : vides += 1
            elif PIED.match(L[k]): pass
            elif BRUIT.search(L[k]) or re.match(r"\s*(Value|Date|Comments?|Unit of)\b", L[k]):
                if nom or not re.search("Page|World Bank|Disclosure|Implementation", L[k]): break
            else:
                if nom and vides > 1 and re.search(r"\((?:[^()]|\([^()]*\))*\)\s*$", " ".join(nom)) and (nom[0][:1].isupper() or nom[0][:1] in "►#%"): break
                nom.insert(0, L[k].strip()); vides = 0
                if nom[0].startswith("►") or nom[0][:1] in "\uf0be\uf075": break
            k -= 1
        s = prop(" ".join(nom)); m = re.search(r"\(((?:[^()]|\([^()]*\))*)\)\s*$", s); u = m.group(1).split(",")[0].strip() if m else None; so = "sous" if m and re.search("Breakdown|Supplement", m.group(1)) else None; s = s[:m.start()].strip() if m else s; v = d = [None] * 4
        for l in L[i + 1:(H[n + 1] if n + 1 < len(H) else i + 14)][:14]:
            if (m := re.match(r"\s*Value\b", l)) and v == [None] * 4: v = ranger([j for j in jetons(l) if j[0] > m.end()], X) if len(X) == 4 else v
            elif (m := re.match(r"\s*Date\b", l)): d = ranger([j for j in jetons(l) if j[0] > m.end()], X) if len(X) == 4 else d; break
        if v[1] is not None or v[2] is not None: O.append((s, u, v[0], d[0], v[1], d[1], v[2], d[2], v[3], d[3], so))
    return O
FIN_C = re.compile(r"\((?:Number|Percentage|Text|Yes/No|Hectare\(?Ha\)?|Hectares?|Kilomet[a-z]+(?:\(km\))?|Amount\([^)]*\)|Days|Months|Hours|Years|Cubic[^()]*(?:\([^)]*\))?[^()]*|Metric[^()]*(?:\([^)]*\))?|Square[^()]*(?:\([^)]*\))?[^()]*|Megawatt[^()]*(?:\([^)]*\))?|[A-Z][^()]{0,25}(?:\([^)]{1,15}\))?(?:/\w+)?)\)\s*$")
TETE_C = r"Value\s+Month/Year\s+Value\s+Date\s+Value\s+Date\s+Value\s+Month/Year"; PIED = re.compile(r"\s*[A-Z][a-z]{2} \d\d, \d{4}\s+Page|\s*.{5,140}\(P\d{6}\)\s*$|\s*P\d{6}\s*$")
VAL = r"(?:-?[\d,.]+%?|Yes|No|N/A|--?)"; DAT = f"(?:{DT}|{MY})"
def decouper(L):
    H = [i for i, l in enumerate(L) if re.search(TETE_C, l)] + [len(L)]
    for n, i in enumerate(H[:-1]):
        T = []
        for l in L[i + 1:H[n + 1]]:
            if re.search(r"Data on Financial|Performance-Based Conditions|^\s*\d\. [A-Z]|Disbursement Link|DATA ON FINANCIAL", l): break
            if l.strip() and not BRUIT.search(l) and not PIED.match(l) and not re.fullmatch(r"\s*(Baseline.*|Indicator Name|Actual.*|Closing Period)\s*", l): T.append(l)
        yield L[i], T
def lire_C(L):
    O = []; mal = nt = 0
    for h, T in decouper(L):
        nt += 1; X = [(m.start(), m.end()) for m in re.finditer(r"Value|Month/Year|Date", h)]; x0 = X[0][0]; lig = {}
        for i, l in enumerate(T):
            J = [(m.start(), m.end(), m.group()) for m in re.finditer(r"\S+", l) if m.start() >= x0 - 14]
            while J and not re.fullmatch(f"{VAL}|{DAT}", J[0][2]) and J[0][0] < x0 + 4: J = J[1:]
            if len(J) >= 3 and all(re.fullmatch(f"{VAL}|{DAT}", j[2]) for j in J): lig[i] = J
            elif len(re.findall(DAT, l)) >= 2: lig[i] = None      # valeurs en toutes lettres
        if not lig: continue
        xl = min([J[0][0] for J in lig.values() if J] or [x0 - 8]) - 1; noms = []; cour = []; R = []
        for i, l in enumerate(T):
            if i in lig: R.append((len(noms), lig[i]))
            g = re.sub(r"Comments on\b.*|achieving targets.*", "", l[:xl]).strip()
            if g:
                cour.append(g); s = " ".join(cour)
                if FIN_C.search(s): noms.append(s); cour = []
        if len(noms) != len(R): mal += 1; continue      # un nom de trop ou de moins : le tableau n'est pas pris, plutôt que d'être mal lu
        for s, (_, J) in zip(noms, R):
            if not J: continue
            v = [None] * 8
            for a_, b_, z in J:
                ks = (1, 3, 5, 7) if re.fullmatch(DAT, z) else (0, 2, 4, 6); k = min(ks, key=lambda k: abs((a_ + b_) / 2 - (X[k][0] + X[k][1]) / 2)); v[k] = z if v[k] is None else v[k]
            m = FIN_C.search(s); O.append((prop(s[:m.start()]), m.group().strip()[1:-1], *v, None))
    return O, (mal, nt)
def lire_D(L, connus):                 # 2026 : colonnes perdues, une valeur suivie de sa date ; le nom doit être connu par un autre rapport du même projet
    O = []; mal = nt = 0; RL = re.compile(rf"^\s*({VAL}) ({MY}) ({VAL}) ({DAT}) ({VAL}) ({DAT}) ({VAL}) ({MY})\s*$")
    for h, T in decouper(L):
        nt += 1; R = []; noms = []; cour = []
        for l in T:
            if (m := RL.match(l)): R.append(m.groups()); continue
            cour.append(l.strip()); s = " ".join(cour)
            if FIN_C.search(s): noms.append(s); cour = []
        if len(noms) != len(R): mal += 1; continue
        for s, v in zip(noms, R):
            m = FIN_C.search(s); q = cle(s[:m.start()]); c = max((k for k in connus if q.endswith(k)), key=len, default=None)
            if c: O.append((connus[c], m.group().strip()[1:-1], *v, None))
            elif "omments on" not in s: O.append((prop(s[:m.start()]), m.group().strip()[1:-1], *v, None))
    return O, (mal, nt)
cle = lambda s: re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKD", str(s)).lower())
def un(f, connus=None):
    p, da, idd = os.path.basename(f)[:-4].split("_"); t = open(f, errors="replace").read(); L = t.replace("\f", "\n").split("\n"); mal = (0, 0)
    if connus is not None: fo = "D"; O, mal = lire_D(L, connus)
    elif re.search(r"Value\s+Month/Year", t): fo = "D" if re.search(r"^Value Month/Year Value Date", t, re.M) else "C"; O, mal = lire_C(L) if fo == "C" else ([], (0, 0))
    elif re.search(r"Baseline\s+Actual \(Previous\)\s+Actual \(Current\)", t): fo = "B"; O = lire_B(L)
    elif re.search(r"Core\s+Unit of Measure", t): fo = "A"; O = lire_A(L)
    elif re.search(r"Indicator Name\s+Value\s+Value\s+Value", t): fo = "A0"; O = lire_A0(L)
    else: fo = "?"; O = []
    return [(p, da, idd, fo, *o) for o in O], (p, da, idd, fo, len(O), *mal)
def nombre(s):
    if s is None: return None
    s = re.sub(r"[%$€~≈<>\s]|USD|US|people|persons|households|units", "", str(s))
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?|-?\d+(\.\d+)?|-?\d*\.\d+", s): return float(s.replace(",", ""))
    return None
MO = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
def jour(s):
    s = str(s or "")
    if (m := re.search(r"(\d{1,2})-([A-Z][a-z]{2})[a-z]?-(\d{4})", s)) and m[2] in MO: return f"{m[3]}-{MO[m[2]]:02d}-{int(m[1]):02d}"
    if (m := re.search(r"([A-Z][a-z]{2})/(\d{4})", s)) and m[1] in MO: return f"{m[2]}-{MO[m[1]]:02d}"
    return None
if __name__ == "__main__":
    import pickle, hashlib; F = sorted(glob.glob(D + "txt/*.txt")); v = hashlib.md5(open(os.path.abspath(__file__), "rb").read().split(b"if __name__")[0]).hexdigest()
    ca = pickle.load(open(D + "cache.pkl", "rb")) if os.path.exists(D + "cache.pkl") else {}; ca = ca["z"] if ca.get("v") == v else {}      # un rapport déjà lu par la même version n'est pas relu
    with ProcessPoolExecutor(4) as ex: ca.update(zip(G, ex.map(un, G, chunksize=20))) if (G := [f for f in F if f not in ca]) else None
    pickle.dump({"v": v, "z": ca}, open(D + "cache.pkl", "wb")); connus = collections.defaultdict(dict)
    for a, _ in ca.values(): [connus[r[0]].setdefault(cle(r[4]), r[4]) for r in a if len(r[4]) > 8]
    Z = [un(f, connus[os.path.basename(f).split("_")[0]]) if ca[f][1][3] == "D" else ca[f] for f in F]
    R = [r for a, _ in Z for r in a]; J = pd.DataFrame([b for _, b in Z], columns=["projet", "publication", "id_doc", "forme", "n", "tableaux_non_lus", "tableaux"]); J.to_csv(D + "lecture.csv", index=False)
    X = pd.DataFrame(R, columns=["projet", "publication", "id_doc", "forme", "indicateur", "unite", "v0", "d0", "vp", "dp", "va", "da", "vt", "dt", "x"])
    X.to_pickle(D + "brut.pkl"); print(len(F), "rapports |", len(X), "lignes d'indicateurs |", J.groupby("forme").agg(rapports=("n", "size"), sans=("n", lambda s: int((s == 0).sum())), lignes=("n", "sum"), ratés=("tableaux_non_lus", "sum"), tableaux=("tableaux", "sum")).to_string())
    # table : une ligne = un indicateur, à une date
    X = X[X.indicateur.str.len().between(4, 420) & ~X.indicateur.str.contains(r"\((?:Number|Percentage|Number of people|Yes/No|Text|Hectare\(Ha\)|Kilometers)\) ")].copy(); X["indicateur"] = X.indicateur.str.replace(r"^(?:IN\d{6,}\s*)+", "", regex=True).str.strip(); par = None; doc = None; P_ = []      # « Addis-Abeba » seul ne veut rien dire : on garde l'indicateur au-dessus
    for i_, n_, s_ in zip(X.id_doc, X.indicateur, X.x):
        if i_ != doc: doc, par = i_, None
        if s_ != "sous": par = n_; P_.append(None)
        else: P_.append(par)
    X["indicateur_principal"] = P_; X["k"] = X.indicateur_principal.fillna("").map(cle) + "|" + X.indicateur.map(cle)
    B = pd.concat([X.assign(valeur_lue=X[v], date_mesure=X[d], etat=e) for v, d, e in (("va", "da", "actuel"), ("vp", "dp", "précédent"))], ignore_index=True); B["valeur_lue"] = B.valeur_lue.replace({"Y": "Yes", "N": "No"}); B = B[B.valeur_lue.notna() & ~B.valeur_lue.isin(["--", "-", "N/A"])]
    B["date_precise"] = B.date_mesure.map(jour).notna(); B["date_mesure"] = B.date_mesure.map(jour); B = B[B.date_precise | B.etat.eq("actuel")]      # sans date de mesure : la date du rapport, et c'est dit
    B.loc[~B.date_precise, "date_mesure"] = B.publication; B["valeur"] = B.valeur_lue.map(nombre); B["ordre"] = B.etat.eq("précédent"); B = B.sort_values(["projet", "k", "date_mesure", "ordre", "publication"])
    B["vk"] = B.valeur.astype(str).where(B.valeur.notna(), B.valeur_lue); B = B.drop_duplicates(["projet", "k", "date_mesure", "vk"]); B["valeurs_a_cette_date"] = B.groupby(["projet", "k", "date_mesure"]).vk.transform("nunique")
    META = pd.read_pickle(D + "isr.pkl").drop_duplicates("id").set_index("id"); import b0_inventaire as inv
    B["nom_projet"] = B.id_doc.map(META.nom); B["pays_lu"] = B.id_doc.map(META.pays); B["source_url"] = B.id_doc.map(META.pdf); AUT = {"Swaziland,Eswatini": "SWZ", "Congo, Democratic Republic of": "COD", "Congo, Republic of": "COG", "Egypt, Arab Republic of": "EGY", "Gambia, The": "GMB", "Somalia, Federal Republic of": "SOM", "Eswatini": "SWZ", "Cote d'Ivoire": "CIV", "Cabo Verde": "CPV", "Sao Tome and Principe": "STP", "Central African Republic": "CAF", "South Sudan": "SSD"}
    B["iso3"] = B.pays_lu.map(lambda s: AUT.get(s) or inv.NOM.get(inv.net(s)))
    HU = r"drainage project|gabes|marine|coastal (?:zone|resources|water|development)|land and water|sustainable land|rural access|rural mobility|agribusiness|land bank|water security|watershed|climate resilience|economic corridor|roads and bridges|trade|corridor"; UR = r"urban|cit(?:y|ies)|munic|hous|slum|settlement|refugee|displac|maputo|lagos|dakar|metropol"
    nm = B.nom_projet.fillna("").str.lower(); hp = nm.str.contains(HU) & ~nm.str.contains(UR); print("projets ruraux, agricoles ou côtiers laissés de côté :", B[hp].projet.nunique()); B = B[~hp]
    SEC = [("Logement et habitat précaire", r"hous|slum|dwelling|shelter|\bplots?\b|resettl|relocat|land tenure|land title|land certificate|titles? (?:issued|delivered)|mortgage|home|tenure|living condition|upgrad.*(?:settlement|neighbo)|settlement|building permit"),
           ("Risques", r"flood|erosion|landslide|disaster|drain|climate|resilien|early warning|coast"), ("École", r"school|classroom|student|pupil|teacher|educat|literacy|enrol"), ("Santé", r"health|hospital|clinic|malaria|vaccin|nutrition|birth|covid|medical"),
           ("Réseaux : eau, électricité, routes", r"water|sanita|sewer|latrine|toilet|waste|road|street|transport|traffic|\bbus|\bbrt\b|passenger|commut|travel|electri|power|energy|light|connection|bridge|kilomet|\bkm\b|rail|vehicle|trip|walk|sidewalk|accident|fatalit|pollut|emission|landfill|garbage|desludg|septage|utilit|broadband|internet"),
           ("Économie et emploi", r"job|employ|income|business|enterprise|\bsme|firm|livelihood|loan|credit|invest|market|trade|revenue|wage|apprentic|cash transfer|person[- ]?days|skills|train"), ("Conditions de vie", r"benefici|people|household|women|female|youth|refugee|safety net|satisf|resident|citizen|communit|living")]
    tx = (B.indicateur_principal.fillna("") + " " + B.indicateur).str.lower(); B["secteur"] = None
    for s, r in SEC: B.loc[B.secteur.isna() & tx.str.contains(r), "secteur"] = s
    B.loc[B.secteur.isna(), "secteur"] = "Conditions de vie"; hors = ~tx.str.contains("|".join(r for _, r in SEC))
    GEST = tx.str.contains(r"\baudit|procurement|financial statement|manual|project implementation unit|\bpiu\b|\bpcu\b|guideline|staff|steering committee|workshop|study|studies|strategy|report|website|database|plans? (?:prepared|adopted|approved)|grievance|complaint|m&e|monitoring|disburse|budget|institution|capacity|regulat|\blaw\b|decree|policy|agency|audited")
    B["compte"] = B.valeur.notna() & ~GEST & ~hors & B.iso3.notna() & B.valeurs_a_cette_date.eq(1) & ~(B.valeur.eq(0) & B.v0.map(nombre).fillna(0).eq(0));      # « 0 » tant que rien n'a commencé : gardé, pas compté
    B["niveau"] = "pays"; B["echelle"] = "projet entier (déclaré par le projet)"
    T = pd.DataFrame({"iso3": B.iso3, "projet": B.projet, "nom_projet": B.nom_projet, "secteur": B.secteur, "indicateur": B.indicateur, "indicateur_principal": B.indicateur_principal, "unite": B.unite, "date_mesure": B.date_mesure, "date_precise": B.date_precise, "valeur": B.valeur, "valeur_lue": B.valeur_lue, "valeurs_a_cette_date": B.valeurs_a_cette_date,
        "valeur_depart": B.v0, "date_depart": B.d0.map(jour), "objectif": B.vt, "date_objectif": B.dt.map(jour), "publication": B.publication, "source": "Banque mondiale, rapport de suivi " + B.id_doc, "source_url": B.source_url, "echelle": B.echelle, "niveau": B.niveau, "compte": B.compte}).sort_values(["iso3", "projet", "indicateur_principal", "indicateur", "date_mesure"], na_position="first").reset_index(drop=True)
    T.to_parquet("base/suivi_projets_bm.parquet", index=False); print("lignes", len(T), "| comptées", int(T.compte.sum()), "| projets", T.projet.nunique(), "| pays", T.iso3.nunique(), "| sans pays", B[B.iso3.isna()].groupby("pays_lu").size().to_dict(), "| deux valeurs à la même date", int((T.valeurs_a_cette_date > 1).sum()))
    print(T.groupby("secteur").compte.agg(["size", "sum"]).to_string())
