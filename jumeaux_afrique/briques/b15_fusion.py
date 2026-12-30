"""Brique 15 : réunit l'ancien et le nouveau, sans rien effacer.
Usage : python3 -W ignore b15_fusion.py <dossier_travail> c1 [c2 …]   (après b14_consolider.py et b14_placer.py)
Écrit base/programmes_tous, constats_tous, mesures_locales, equipements_dates (.parquet) et inv/avant_apres.json.
Règles : une valeur ancienne n'est jamais remplacée ; un champ vide peut être rempli par un nouveau document, et « complements » dit lequel, avec sa citation.
Position : la plus fine et la mieux prouvée gagne (site, quartier, commune, ville, région, pays)."""
import sys, os, re, json, glob, collections, pandas as pd, numpy as np
os.chdir(sys.argv[1]); CY = sys.argv[2:]
vide = lambda v: v is None or v != v or (isinstance(v, str) and v.strip().lower() in ("", "nan", "none", "[]", "null", "{}"))
nb = lambda v: float(v) if not vide(v) and re.fullmatch(r"-?\d+(\.\d+)?", str(v).strip()) else None
js = lambda v: json.loads(v) if isinstance(v, str) and v[:1] in "[{" else v
CH = ["prevu", "commence", "livre", "occupe", "unite", "annee_debut", "annee_fin", "date_livre", "annee_pret", "debut_prevu", "hectares", "prix", "loyer", "typologies", "financement", "cible", "attribution", "relogement", "retards", "statut"]
NUM = ["prevu", "commence", "livre", "occupe", "annee_debut", "annee_fin", "date_livre", "annee_pret", "debut_prevu", "hectares"]
RANG = {"site": 5, "quartier": 4, "commune": 3, "ville": 2, "région": 1, "pays": 0}
E0 = pd.read_parquet("base/cahf_programmes.parquet"); W0 = pd.read_parquet("base/programmes_logement.parquet"); N0 = pd.read_parquet("base/r14_programmes.parquet"); L = {}
E0.loc[E0.nom.eq("Prêts d'amélioration des maisons à Chinsapo"), "ville"] = "Lilongwe"      # Chinsapo est à Lilongwe, pas à Blantyre
SEPARES = {int(x[z].split(":")[1]) for c in CY for f in glob.glob(f"{c}/sorties_verif/relations*.jsonl") for l in open(f) for x in [json.loads(l)] if x["relation"] in ("différent", "a dans b", "b dans a") for z in "ab" if x[z].startswith("cahf_programmes:")}
SEPARES &= set(E0.index[E0.proche_de.notna()]); print("fiches CAHF fondues par ressemblance de nom, séparées à la relecture :", sorted(SEPARES))
for i, r in E0[E0.proche_de.isna() | E0.index.isin(SEPARES)].iterrows():
    L["cahf_programmes", i] = {"origine": r.origine, "iso3": r.iso3, "nom": r.nom, "anciens_noms": None, "ville": r.ville, "quartiers": r.quartiers, "type": r.type, "porteur": r.porteur, **{c: r.get(c) for c in CH}, "source": r.source, "source_url": None, "page": r.page, "preuve": r.preuve, "nouveau": False}
for i, r in W0.iterrows():
    p, l = js(r.prevu) if not vide(r.prevu) else {}, js(r.livre) if not vide(r.livre) else {}; p, l = p if isinstance(p, dict) else {}, l if isinstance(l, dict) else {}
    u = next((k for k in ("logements", "parcelles") if p.get(k) or l.get(k)), None)
    L["programmes_logement", i] = {"origine": "Banque mondiale (bilans lus)", "iso3": r.iso3, "nom": r.nom, "ville": ", ".join(js(r.villes) or []) if not vide(r.villes) else None, "quartiers": json.dumps([q["nom"] if isinstance(q, dict) else q for q in js(r.quartiers)], ensure_ascii=False) if not vide(r.quartiers) else None, "type": r.type, "porteur": None,
        "prevu": p.get(u) if u else None, "livre": l.get(u) if u else None, "unite": u, "annee_debut": None, "annee_pret": r.annee_debut, "annee_fin": r.annee_fin, "source": f"Banque mondiale, projet {r.projet}", "source_url": None, "preuve": p.get("preuve"), "remarque": r.get("doutes"), "autres_quantites": json.dumps({"parcelles": {"prevu": p.get("parcelles"), "livre": l.get("parcelles")}}, ensure_ascii=False) if u == "logements" and (p.get("parcelles") or l.get("parcelles")) else None, "nouveau": False}
CLE = {i: f"{r.cycle}:{r.agent}:{int(r.ligne)}" for i, r in N0.iterrows()}
def ligne_neuve(r): return {"origine": f"cycle {r.cycle}, agent {r.agent}", "iso3": r.iso3, "nom": r.nom, "anciens_noms": r.anciens_noms, "ville": r.ville, "remarque": r.get("remarque") if not vide(r.get("remarque")) else r.get("note"), "quartiers": r.quartiers if not vide(r.quartiers) else json.dumps([r.quartier], ensure_ascii=False) if not vide(r.quartier) else None, "type": r.type, "porteur": r.porteur, **{c: r.get(c) for c in CH}, "source": r.source, "source_url": r.source_url, "page": r.page, "preuve": r.preuve, "nouveau": True, "verifie": r.get("verifie"), "total": True if r.get("echelle_fiche") == "total" or re.match(r"TOTAL|Total ", str(r.get("remarque") or "")) else None}
# liens entre fiches : « même » = une seule fiche ; « partie » = un site ou une phase d'un programme (gardé à part, relié, jamais fondu dedans) ; « différent ».
# Les paires relues une par une (sorties_verif/relations*.jsonl) font foi. Sinon : même nom presque à la lettre = même programme ; le reste = partie, sans recopier de chiffre.
import difflib, unicodedata
sans = lambda x: re.sub(r"[\W_]+", " ", "".join(c for c in unicodedata.normalize("NFD", str(x)) if unicodedata.category(c) != "Mn").lower()).strip()
REL = {}; NOMR = {}
for c in CY:
    for f in sorted(glob.glob(f"{c}/sorties_verif/relations*.jsonl"), key=lambda z: (bool(re.search(r"relations\d+", z)), z)):      # les relectures à l'unité (relations1, 2…) passent en dernier et l'emportent
        for l in open(f):
            x = json.loads(l); REL[x["a"], x["b"]] = x["relation"]; NOMR[x["a"]] = x.get("nom_a"); NOMR[x["b"]] = x.get("nom_b"); REL[x["b"], x["a"]] = {"a dans b": "b dans a", "b dans a": "a dans b"}.get(x["relation"], x["relation"])
cl = lambda k: CLE[k[1]] if k[0] == "r14_programmes" else f"{k[0]}:{k[1]}"; ici = {}
for k in L: ici[cl(k)] = k
for i, r in N0.iterrows(): L["r14_programmes", i] = ligne_neuve(r); ici[CLE[i]] = ("r14_programmes", i)
par_nom = {}; LUS = {}
for i, r in N0.iterrows(): [par_nom.setdefault((r.cycle, r.agent, z), []).append(("r14_programmes", i)) for z in {r.nom, r.get("nom_lu") if not vide(r.get("nom_lu")) else r.nom}]; LUS["r14_programmes", i] = r.get("nom_lu")
def trouve(c_, nom):                     # une clé peut avoir glissé si l'agent a retiré une ligne : le nom fait foi
    k = ici.get(c_)
    if k is not None and (vide(nom) or k in L and nom in (L[k]["nom"], LUS.get(k))): return k
    v = par_nom.get((*c_.split(":")[:2], nom), []); return v[0] if len(v) == 1 else None
suivi = {k: k for k in L}; parent = {}; AUTO = []
def tete(k):
    while suivi[k] != k: k = suivi[k]
    return k
def lier(a, b, rel, relu=False):                      # b rejoint a (le plus ancien garde sa fiche)
    a, b = tete(a), tete(b)
    if a == b: return
    if rel == "même":
        if not L[a]["nouveau"] and not L[b]["nouveau"] and not relu: return            # deux anciennes fiches : fondues seulement si la paire a été relue
        if L[a]["nouveau"] and not L[b]["nouveau"]: a, b = b, a
        suivi[b] = a
    elif rel == "b dans a": parent.setdefault(b, a)
    elif rel == "a dans b": parent.setdefault(a, b)
for i, r in N0.iterrows():
    for col in ("double_de", "proche_de"):
        if vide(r[col]): continue
        t, k = ("r14_programmes", int(r[col].split()[1])) if col == "double_de" else (r[col].split()[0], int(r[col].split()[1])); a, b = (t, k), ("r14_programmes", i)
        if a not in L or a == b: continue
        rel = REL.get((cl(a), cl(b)))
        if rel is None:
            x, y = sans(L[a]["nom"]), sans(L[b]["nom"]); q = difflib.SequenceMatcher(None, x, y).ratio(); RG = r"\d+|\b(?:premi\w+|deuxieme|second\w*|troisieme|quatrieme|cinquieme|first|third|fourth|i|ii|iii|iv|v|zone \w+|bis|old|new|nord|sud|est|ouest|north|south|east|west)\b"
            rel = "même" if q > .96 and re.findall(RG, x) == re.findall(RG, y) else "différent" if q > .8 and re.findall(RG, x) != re.findall(RG, y) else "b dans a"
            AUTO.append((rel, round(q, 2), cl(a), L[a]["nom"], cl(b), L[b]["nom"]))
        lier(a, b, rel)
for (x, y), rel in REL.items():
    if x < y and (kx := trouve(x, NOMR.get(x))) and (ky := trouve(y, NOMR.get(y))): lier(kx, ky, rel, True)
PNOM = collections.defaultdict(set); [PNOM[L[k]["iso3"], sans(L[k]["nom"])].add(tete(k)) for k in L]
for i, r in N0.iterrows():                 # tranche annoncée par le lecteur (« partie_de ») : reliée seulement si un seul programme du pays porte ce nom
    k = ("r14_programmes", i); v = PNOM.get((r.iso3, sans(r.get("partie_de"))), set()) - {tete(k)} if not vide(r.get("partie_de")) else set()
    if len(v) == 1 and tete(k) not in parent: parent[tete(k)] = next(iter(v))
BRUT = {k: dict(L[k]) for k in L}; FAUX = set()      # les nombres tels que lus, avant fusion et corrections
comp = collections.defaultdict(list)
FAM = {z: "logement" for z in ("maison", "villa", "appartement", "unit", "logi", "fogo", "habitation", "unité")}      # maisons, villas, appartements : des logements. Les parcelles restent à part.
def un(u):
    z = re.sub(r"[^a-zé]", "", str(u).lower().split(" ")[0]).rstrip("s"); return FAM.get(z, z)
def unite_libre(o): return vide(o.get("unite")) or all(vide(o.get(z)) for z in ("prevu", "commence", "livre", "occupe"))      # une unité sans aucun nombre ne bloque rien
for b in [k for k in L if suivi[k] != k]:
    a = tete(b); o, r = L[a], L[b]
    for c in CH:                          # un nombre n'est repris que si l'unité est la même, ou si l'ancien n'en avait aucune
        if vide(r.get(c)) or not vide(o.get(c)) or (c == "statut" and str(r[c]) == "inconnu"): continue
        if c in ("prevu", "commence", "livre", "occupe", "unite") and not vide(o.get("unite")) and not vide(r.get("unite")) and un(o["unite"]) != un(r["unite"]): continue
        comp[a].append({"champ": c, "valeur": str(r[c]), "source": r["source"], "url": r["source_url"], "preuve": r["preuve"]}); o[c] = r[c]
    if b in parent and a not in parent and tete(parent[b]) != a: parent[a] = parent[b]
for k in L:                           # une fin reprise d'une autre fiche ne peut pas précéder le début
    if suivi[k] == k and comp.get(k) and nb(L[k].get("annee_debut")) and nb(L[k].get("annee_fin")) and nb(L[k]["annee_fin"]) < nb(L[k]["annee_debut"]) and any(z["champ"] == "annee_fin" for z in comp[k]): L[k]["annee_fin"] = None; comp[k] = [z for z in comp[k] if z["champ"] != "annee_fin"]
CLE_ID = dict(zip(*(lambda d: (d.id, d.cle))(pd.read_csv("inv/correspondance_id.csv", dtype=str, keep_default_na=False)))) if os.path.exists("inv/correspondance_id.csv") else {}
DEC = []; CONF = []                        # journal des décisions : chaque correction garde sa preuve
def note(k, champ, av, ap, dec, par, x): DEC.append({"cle": cl(k), "nom": L[k]["nom"], "iso3": L[k]["iso3"], "champ": champ, "avant": None if vide(av) else str(av), "apres": None if vide(ap) else str(ap), "decision": dec, "relecture": par, "explication": x.get("explication") or x.get("raison") or x.get("perimetre"), "preuve": x.get("preuve"), "page": x.get("page"), "source": x.get("source"), "certitude": x.get("certitude") or x.get("confiance")})
eg = lambda a, b: (vide(a) and vide(b)) or str(a).strip() == str(b).strip() or (nb(a) is not None and nb(a) == nb(b))
for c in CY:
    for f in sorted(glob.glob(f"{c}/sorties_verif/corrections_*.jsonl")):
        for l in open(f):
            x = json.loads(l); k = ici.get(x.get("cle")); par = os.path.basename(f)[12:-6]
            if k is None: print("correction sans fiche", x.get("cle")); continue
            k = tete(k); ch, dec = x.get("champ"), x.get("decision") or "corrigé"
            if ch == "fait_partie_de":      # lien vers le programme plus large, donné par clé ou par identifiant
                m = ici.get(x.get("nouvelle")) or ici.get(CLE_ID.get(x.get("nouvelle")))
                if m is not None and dec == "corrigé" and tete(m) != k: parent[k] = tete(m)
                L[k]["_lien"] = None; note(k, "_lien", None, x.get("nouvelle"), dec, par, x); DEC[-1]["champ"] = ch; L[k].pop("_lien"); continue
            if ch not in L[k]:
                if ch not in CH: print("correction hors fiche, gardée au journal :", x.get("cle"), ch); L[k]["_x"] = None; note(k, ch, x.get("ancienne"), x.get("nouvelle"), "à reporter à la main : " + dec, par, x); L[k].pop("_x"); continue
                L[k][ch] = None
            if dec != "corrigé": note(k, ch, L[k][ch], L[k][ch], dec, par, x); continue
            if not eg(L[k][ch], x.get("ancienne")): note(k, ch, L[k][ch], x.get("nouvelle"), "non appliquée : la valeur en base n'est plus celle qui a été lue", par, x); continue
            if x.get("motif") != "mise à jour": FAUX.add((k, ch, str(nb(L[k][ch]))))
            note(k, ch, L[k][ch], x.get("nouvelle"), "corrigé", par, x); v = x.get("nouvelle"); L[k][ch] = None if vide(v) else nb(v) if ch in NUM and nb(v) is not None else v
def boucles():                       # deux programmes ne peuvent pas se contenir l'un l'autre : l'arc sans relecture est retiré, sinon le dernier
    for k in list(parent):
        vu = [tete(k)]
        while vu[-1] in parent:
            m = tete(parent[vu[-1]])
            if m in vu:
                arcs = [(a, tete(parent[a])) for a in vu[vu.index(m):]]; x = next((a for a, b in arcs if REL.get((cl(a), cl(b))) not in ("a dans b",)), arcs[-1][0])
                print("boucle de liens, arc retiré :", cl(x), "dans", cl(tete(parent[x]))); parent.pop(x); return True
            vu.append(m)
    return False
CO = pd.read_parquet("base/r14_complements.parquet") if os.path.exists("base/r14_complements.parquet") else pd.DataFrame()
for x in CO.to_dict("records"):            # une case vide est remplie ; une case déjà pleine n'est jamais écrasée : le désaccord est noté
    k = ici.get(x["cle"])
    if k is None or (sans(x.get("nom")) != sans(L[k]["nom"]) and difflib.SequenceMatcher(None, sans(x.get("nom")), sans(L[k]["nom"])).ratio() < .8): print("complément sans fiche", x["cle"], x.get("nom")); continue
    k = tete(k); o = L[k]; ch = js(x["champs"])
    if not vide(o.get("unite")) and not vide(ch.get("unite")) and unite_libre(o) and un(o["unite"]) != un(ch["unite"]) and any(not vide(ch.get(z)) for z in ("prevu", "commence", "livre", "occupe")): o["unite"] = ch["unite"]
    for c, v in ch.items():
        if vide(v) or c not in o: continue
        if isinstance(v, list): v = json.dumps(v, ensure_ascii=False)
        if vide(o.get(c)) or (c == "statut" and str(o[c]) == "inconnu"):
            if c in ("prevu", "commence", "livre", "occupe") and not unite_libre(o) and not vide(ch.get("unite")) and un(o["unite"]) != un(ch["unite"]): CONF.append((cl(k), o["nom"], c, None, v, f"autre unité ({ch['unite']} au lieu de {o['unite']})", x["source"], x.get("page"), x["preuve"], x.get("publication"), x.get("perimetre"))); continue
            o[c] = nb(v) if c in NUM and nb(v) is not None else v; comp[k].append({"champ": c, "valeur": str(v), "source": x["source"], "url": x.get("source_url"), "preuve": x["preuve"]})
        elif not eg(o[c], v) and c not in ("quartiers", "ville", "type", "porteur", "statut", "unite"): CONF.append((cl(k), o["nom"], c, o[c], v, "autre valeur", x["source"], x.get("page"), x["preuve"], x.get("publication"), x.get("perimetre")))
pd.DataFrame(CONF, columns=["cle", "nom", "champ", "valeur_en_base", "autre_valeur", "cas", "source", "page", "preuve", "publication", "perimetre"]).to_csv("inv/desaccords.csv", index=False)
print("compléments", len(CO), "| désaccords notés", len(CONF), "| décisions de relecture", len(DEC))
PUBL = {("r14_programmes", i): v for i, v in N0.publication.items()}
# occupation : une observation = une ligne, reliée à sa fiche seulement si le lecteur a donné la clé
OC = pd.read_parquet("base/r14_occupation.parquet") if os.path.exists("base/r14_occupation.parquet") else pd.DataFrame()
if len(OC):
    dec_ = lambda x: x["cle"] if not vide(x.get("cle")) and x["cle"] in ici else None; OC["cle"] = [cl(tete(ici[z])) if (z := dec_(x)) else None for x in OC.to_dict("records")]
    nx = lambda v: sans(v)[:120]; OC["double"] = OC.assign(a=OC.iso3, b=OC.preuve.map(nx), c=OC.numerateur.fillna(-1), d=OC.part_pct.fillna(-1), e=OC.etat).duplicated(["a", "b", "c", "d", "e"])
    for x in OC[~OC.double & OC.cle.notna() & OC.numerateur.notna() & OC.etat.eq("occupés") & OC.echelle.isin(["site", "tranche", "programme"]) & ~OC.nature.isin(["estimation"]) & ~OC.denominateur_est.eq("enquêtés")].sort_values("annee_observation").to_dict("records"):
        k = tete(ici[x["cle"]]); o = L[k]
        if not vide(o.get("unite")) and un(o["unite"]) != un(x.get("unite_numerateur")): continue
        if vide(o.get("occupe")) or "annee_occupe" in o or eg(o["occupe"], x["numerateur"]): o["occupe"], o["annee_occupe"] = x["numerateur"], x["annee_observation"]; comp[k] = [z for z in comp[k] if z["champ"] != "occupe"] + [{"champ": "occupe", "valeur": str(x["numerateur"]), "annee": x["annee_observation"], "perimetre": x["perimetre"], "source": x["source"], "url": x.get("source_url"), "preuve": x["preuve"]}]
# tous les nombres connus pour un programme, un par source : la fiche n'en montre qu'un, la table les garde tous (« mis à la place » n'efface rien)
QTE = ("prevu", "commence", "livre", "occupe"); ND = []
for k, o in BRUT.items():
    for c in QTE:
        if nb(o.get(c)) is not None and (tete(k), c, str(nb(o[c]))) not in FAUX: ND.append({"cle": cl(tete(k)), "champ": c, "valeur": nb(o[c]), "unite": o.get("unite"), "annee_etat": None, "perimetre": o["nom"] if tete(k) != k else None, "source": o.get("source"), "source_url": o.get("source_url"), "page": o.get("page"), "preuve": o.get("preuve"), "publication": PUBL.get(k), "origine": "fiche fondue" if tete(k) != k else "fiche"})
for x in CO.to_dict("records"):
    if x["cle"] in ici: ND += [{"cle": cl(tete(ici[x["cle"]])), "champ": c, "valeur": nb(v), "unite": js(x["champs"]).get("unite") or L[tete(ici[x["cle"]])].get("unite"), "annee_etat": None, "perimetre": x.get("perimetre"), "source": x["source"], "source_url": x.get("source_url"), "page": x.get("page"), "preuve": x["preuve"], "publication": x.get("publication"), "origine": "complément"} for c, v in js(x["champs"]).items() if c in QTE and nb(v) is not None]
if len(OC): ND += [{"cle": x["cle"], "champ": "occupe", "valeur": x["numerateur"], "unite": x["unite_numerateur"], "annee_etat": x["annee_observation"], "perimetre": x["perimetre"], "source": x["source"], "source_url": x.get("source_url"), "page": x.get("page"), "preuve": x["preuve"], "publication": x.get("publication"), "origine": "occupation"} for x in OC[~OC.double & OC.cle.notna() & OC.numerateur.notna() & OC.etat.eq("occupés")].to_dict("records")]
ND = pd.DataFrame(ND); ND = ND.drop_duplicates(["cle", "champ", "valeur", "unite", "preuve"]).reset_index(drop=True)
pd.DataFrame(AUTO, columns=["relation", "q", "a", "nom_a", "b", "nom_b"]).to_csv(f"{CY[-1]}/paires_automatiques.csv", index=False)
parent = {tete(k): tete(v) for k, v in parent.items() if tete(k) != tete(v)}
while boucles(): pass
fondus = {k: tete(k) for k in L if suivi[k] != k}
TOUS = {k: L[k]["nom"] for k in L}
for k in fondus: L.pop(k)
ou = lambda k: fondus.get(k, k)
# positions
PLA = collections.defaultdict(list); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from b11_placer import cle as cle_lieu; PV = json.load(open("inv/points_villes.json")); BOUGE = {}
def ville_juste(iso, lieu, la, lo):      # point de ville faux (homonyme) : on prend celui vérifié avec OpenStreetMap et Africapolis
    v = PV.get(f"{iso}|{cle_lieu(re.sub(r'[(].*?[)]', ' ', str(lieu)).split(',')[0])}")
    if v is None or la is None or 111.2 * np.hypot(v[0] - la, (v[1] - lo) * np.cos(np.radians(la))) <= 12: return la, lo
    BOUGE[iso, str(lieu)] = (la, lo, *v); return v
def pos(k, niv, lieu, la, lo, osm=None, km2=None, sur="sûr", par=None):
    if k in L:
        if niv == "ville": la, lo = ville_juste(L[k]["iso3"], lieu, nb(la), nb(lo))
        PLA[k].append((RANG.get(niv, 0) + (0 if sur != "faible" else -.5), {"niveau": niv, "lieu": lieu, "lat": nb(la), "lon": nb(lo), "osm_id": osm if not vide(osm) else None, "surface_km2": nb(km2), "surete": sur, "place_par": par}))
for r in pd.read_parquet("base/cahf_programmes_places.parquet").itertuples(): pos(("cahf_programmes", r.programme), r.niveau, r.lieu, r.lat, r.lon, sur="probable" if not vide(r.reserve) and "probable" in str(r.reserve) else "sûr", par="placement d'origine")
for r in pd.read_parquet("base/programmes_places_osm.parquet").itertuples(): pos(("cahf_programmes", r.programme), r.niveau, r.lieu, r.lat, r.lon, r.id_osm, r.surface_km2, par="OpenStreetMap")
for r in pd.read_parquet("base/programmes_banque_places.parquet").itertuples(): pos(("programmes_logement", r.programme), r.niveau, r.lieu, r.lat, r.lon, par="placement d'origine")
for r in pd.read_parquet("base/r14_places.parquet").itertuples():
    pos(ou((r.table, r.ligne)), r.niveau, r.lieu, r.lat, r.lon, r.osm_id, r.surface_km2, r.sur, "nom de lieu")
geo = {}
for c in CY:
    for f in sorted(glob.glob(f"{c}/sorties_geo/*.jsonl")):
        for l in open(f):
            x = json.loads(l); geo[x["cle"]] = x      # la dernière ligne écrite pour une clé fait foi
perdu = []
for x in geo.values():
    if not x.get("trouve") or nb(x.get("lat")) is None: continue
    k = ici.get(x["cle"])
    if x["cle"].startswith("c") and ":" in x["cle"] and not x["cle"].startswith("cahf") and x.get("nom") not in (TOUS.get(k), LUS.get(k)): v_ = par_nom.get((*x["cle"].split(":")[:2], x.get("nom")), []); k = v_[0] if len(v_) == 1 else None
    if k is None: perdu.append(x["cle"]); continue
    k = ou(k)
    if x.get("force"): PLA[k] = []
    if x["niveau"] == "commune" and re.search(r"centre de la ville|la ville de|le bourg", x.get("reserve") or ""): x["niveau"] = "ville"      # le centre d'une ville n'est pas un quartier
    if k: pos(k, x["niveau"], x.get("lieu"), x["lat"], x["lon"], x.get("osm_id"), None, {"forte": "sûr", "moyenne": "probable", "faible": "faible"}.get(x.get("confiance"), "probable"), "recherche un par un")
print("points de ville corrigés :", BOUGE); print("positions sans programme :", perdu); C0 = pd.read_parquet("base/trajectoires.parquet"); K0 = pd.read_parquet("base/r14_constats.parquet"); K0 = K0[~K0.deja.astype(str).eq("True")]
nap = collections.Counter(ou(("r14_programmes", int(float(x)))) for x in K0.r14)
R = []
for n, (k, r) in enumerate(L.items(), 1):
    p = max(PLA.get(k, [(0, {"niveau": "pays", "lieu": None, "lat": None, "lon": None})]), key=lambda z: z[0])[1]
    if p["niveau"] in RANG and RANG[p["niveau"]] >= 2 and p.get("lat") is None: p = {"niveau": "pays", "lieu": p.get("lieu")}
    r.update(p); r["n_points"] = len({(z[1]["lat"], z[1]["lon"]) for z in PLA.get(k, []) if z[1]["lat"] is not None}); r["complements"] = json.dumps(comp[k], ensure_ascii=False) if comp.get(k) else None; r["constats_nouveaux"] = nap.get(k, 0); [r.setdefault(z, None) for z in ("annee_occupe", "autres_quantites", "remarque", "verifie", "total")]; r["cle"] = cl(k); r["fait_partie_de"] = cl(ou(parent[k])) if k in parent and ou(parent[k]) != k else None; R.append({"id": f"P{n:05d}", "table": k[0], "ligne": k[1], **r})
DATES = ("annee_debut", "annee_fin", "date_livre", "annee_pret", "debut_prevu")
for r in R: r["periode_texte"] = " ; ".join(f"{c} : {r[c]}" for c in DATES if not vide(r.get(c)) and nb(r[c]) is None) or None      # « années 1980 », « après 1959 » : gardé en clair, la colonne chiffrée reste vide
P = pd.DataFrame(R)
for c in NUM + ["annee_occupe", "lat", "lon", "surface_km2", "page"]: P[c] = pd.to_numeric(P[c], errors="coerce")
for c in ("annee_debut", "annee_fin", "date_livre", "annee_pret", "debut_prevu"): P.loc[~P[c].between(1900, 2060), c] = np.nan
for c in P.columns:
    if P[c].dtype == object and c not in ("nouveau",): P[c] = P[c].map(lambda v: None if vide(v) else v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else str(v))
# identifiants stables : un programme garde son numéro d'une version à l'autre ; une fiche fondue ou retirée garde le sien dans la correspondance, jamais réutilisé
REG = pd.read_csv("inv/correspondance_id.csv", dtype=str, keep_default_na=False) if os.path.exists("inv/correspondance_id.csv") else pd.DataFrame(columns=["id", "cle", "etat", "id_actuel", "nom"])
vieux = dict(zip(REG.cle, REG.id)); der = max([int(x[1:]) for x in REG.id] or [0]); neuf_id = {}
for c in P.cle:
    if c in vieux: neuf_id[c] = vieux[c]
    else: der += 1; neuf_id[c] = f"P{der:05d}"
P["id"] = P.cle.map(neuf_id); assert P.id.is_unique; versk = {cl(k): cl(v) for k, v in fondus.items()}; noms = dict(zip(P.cle, P.nom)); G = []
for c, i, n in list(zip(REG.cle, REG.id, REG.nom)) + [(c, i, noms[c]) for c, i in neuf_id.items() if c not in vieux]:
    G.append((i, c, "actif", i, noms[c]) if c in neuf_id else (i, c, "fondu", neuf_id[versk[c]], n) if versk.get(c) in neuf_id else (i, c, "retiré", "", n))
pd.DataFrame(G, columns=["id", "cle", "etat", "id_actuel", "nom"]).to_csv("inv/correspondance_id.csv", index=False); IDA = {g_[1]: g_[3] for g_ in G}; IDI = {g_[0]: g_[3] for g_ in G}
D_ = pd.DataFrame(DEC, columns=["cle", "nom", "iso3", "champ", "avant", "apres", "decision", "relecture", "explication", "preuve", "page", "source", "certitude"]); D_.insert(0, "id", D_.cle.map(IDA)); D_.to_csv("inv/decisions.csv", index=False)
if len(OC):                              # la clé d'abord ; sinon le même lecteur a écrit la fiche sous ce nom ; sinon une seule fiche du pays porte exactement ce nom
    NP = collections.defaultdict(set); [NP[L[k]["iso3"], sans(L[k]["nom"])].add(IDA.get(cl(k))) for k in L if IDA.get(cl(k))]
    def idoc(r):
        if IDA.get(r.cle): return IDA[r.cle]
        if vide(r.programme): return None
        v = par_nom.get((r.cycle, r.agent, r.programme), []); z = {IDA.get(cl(k)) for k in v} - {None} or NP.get((r.iso3, sans(r.programme)), set()); return next(iter(z)) if len(z) == 1 else None
    OC["id_programme"] = [idoc(r) for r in OC.itertuples()]
if len(OC): OC.insert(0, "id_observation", "O:" + OC.cycle.astype(str) + ":" + OC.agent.astype(str) + ":" + OC.ligne.astype(str)); OC[~OC.double].drop(columns=["sorte", "double"]).to_parquet("base/occupation_observee.parquet")
ND.insert(0, "id_programme", ND.cle.map(lambda c: IDA.get(c) or None)); ND["n_valeurs"] = ND.groupby(["cle", "champ"]).valeur.transform("nunique")
for c in ("publication", "page"): ND[c] = ND[c].map(lambda v: None if vide(v) else str(v)[:4] if c == "publication" else str(v))
for c in ("source", "preuve", "perimetre", "unite", "source_url"): ND[c] = ND[c].map(lambda v: None if vide(v) else str(v))
ND.to_parquet("base/nombres_par_source.parquet"); print("nombres par source", len(ND), "| programmes avec plusieurs valeurs pour un même champ", ND[ND.n_valeurs > 1].cle.nunique())
idc = dict(zip(P.cle, P.id)); P["fait_partie_de"] = P.fait_partie_de.map(lambda v: idc.get(v)); P.to_parquet("base/programmes_tous.parquet")
idp = {(a, b): c for a, b, c in zip(P.table, P.ligne, P.id)}
# constats sur l'après : anciens puis nouveaux
LI = pd.read_csv("inv/liens_constats.csv").set_index("constat") if os.path.exists("inv/liens_constats.csv") else pd.DataFrame(columns=["id_programme", "regle"]); LN = {}      # liens des anciens constats : même document et même nom, puis relecture un par un
for c in CY:
    for f in sorted(glob.glob(f"{c}/sorties_verif/liens_*.jsonl")):
        for l in open(f): x = json.loads(l); LN[int(x["constat"])] = x
nouv_ = {(r["iso3"], sans(r["nom"])): r["id"] for r in P[["iso3", "nom", "id"]].to_dict("records")}
def lien(i):
    if i in LI.index: return IDI.get(LI.id_programme[i]) or None, LI.regle[i]
    x = LN.get(i)
    if x is None or x["decision"] not in ("lien", "parent", "nouveau"): return None, None
    z = IDA.get(x.get("cle")) if not vide(x.get("cle")) else nouv_.get((C0.iso3[i], sans(x.get("nom_nouveau"))))
    return (z, {"lien": "relu", "parent": "relu : programme plus large", "nouveau": "relu"}[x["decision"]] + (" (probable)" if x.get("certitude") == "probable" else "")) if z else (None, None)
A = C0.assign(nouveau=False, id_programme=[lien(i)[0] for i in C0.index], lien=[lien(i)[1] for i in C0.index]); B = K0.assign(nouveau=True, lien="même lecteur", id_programme=[idp.get(ou(("r14_programmes", int(float(x))))) for x in K0.r14]); K = pd.concat([A, B[[c for c in B.columns if c not in ("r14", "deja")]]], ignore_index=True)
for c in ("annee", "annee_document", "page"): K[c] = pd.to_numeric(K[c], errors="coerce")
for c in K.columns:
    if K[c].dtype == object: K[c] = K[c].map(lambda v: None if vide(v) else str(v) if not isinstance(v, bool) else v)
import hashlib      # identifiant stable d'un constat : tiré de son contenu
K["id_constat"] = ["C" + hashlib.sha1("|".join(str(z) for z in t).encode()).hexdigest()[:12] for t in zip(K.iso3, K.programme, K.constat, K.preuve, K.source)]; n_ = K.groupby("id_constat").cumcount(); K["id_constat"] += n_.map(lambda x: f"-{x}" if x else "")
K.to_parquet("base/constats_tous.parquet")
# chiffres locaux
SECT = {"peuplement": "Habitants", "ménage": "Habitants", "mobilité résidentielle": "Habitants", "vacance": "Logement et habitat précaire", "occupation du logement": "Logement et habitat précaire", "statut d'occupation": "Logement et habitat précaire", "loyer": "Prix", "prix du logement": "Prix", "prix du terrain": "Prix", "coût de construction": "Prix", "coût de raccordement": "Prix", "revenu": "Économie et emploi", "dépense": "Économie et emploi", "crédit": "Économie et emploi", "emploi": "Économie et emploi",
        "déplacement": "Réseaux : eau, électricité, routes", "transport": "Réseaux : eau, électricité, routes", "service": "Réseaux : eau, électricité, routes", "autre": "Conditions de vie"}
M = pd.read_parquet("base/r14_mesures.parquet"); M = M[~M.double.astype(str).eq("True")].copy(); M["table_origine"] = "lecture de documents"; X = []
# tableur communal du Maroc (HCP, 2024) : 380 communes étaient déjà en base par une autre voie ; on ne garde que les arrondissements et les centres urbains
mc = pd.read_parquet("base/maroc_communes_2004_2024.parquet", columns=["annee", "code", "indicateur"]); mc = set(mc[mc.annee.astype(float).eq(2024) & mc.indicateur.eq("uh_occupied")].code.astype(str))
dj = M.iso3.eq("MAR") & M.source_url.astype(str).str.contains("hcp.ma/file/246208") & M.preuve.astype(str).str.extract(r"^\s*(\d+)")[0].isin(mc); print("mesures déjà en base, retirées :", int(dj.sum())); M = M[~dj]
DOM = {"maroc_referentiel_prix_dgi": None, "annonces_loyers_prix_par_maille": None, "afrique_du_sud_revenus_depenses_2023": "dépense", "senegal_bareme_terrains_1988_2010": "prix du terrain", "harare_loyers_municipaux_2025_2026": "loyer", "ibadan_loyers_habitat_informel_2014_2024": "loyer", "ouganda_indice_prix_logement": "prix du logement", "afrique_du_sud_indice_prix_logement": "prix du logement"}
for f, dom in DOM.items():
    for c in CY:
        p = f"{c}/doc/PX/{f}.parquet"
        if not os.path.exists(p): continue
        d = pd.read_parquet(p); d["domaine"] = dom or d.indicateur.map(lambda t: "prix du terrain" if "terrain" in str(t) else "loyer" if "loyer" in str(t).lower() else "coût de construction" if "construction" in str(t) else "prix du logement"); d["table_origine"] = f
        d["echelle"] = "maille de 1 km" if "maille" in f else np.where(d.quartier.map(vide), "ville", "quartier"); d.loc[d.iso3.notna() & d.ville.map(vide) & d.quartier.map(vide), "echelle"] = "pays"; X.append(d)
# les mêmes prix lus d'abord ligne par ligne (PX), puis repris en entier dans une table : on garde la table ; et doublons entre lecteurs, relus un par un
XT = {(str(u), float(v), float(y) if pd.notna(y) else None) for d in X for u, v, y in zip(d.source_url, pd.to_numeric(d.valeur, errors="coerce"), pd.to_numeric(d.annee, errors="coerce")) if pd.notna(v)}
nb = lambda z: None if vide(z) or pd.isna(pd.to_numeric(z, errors="coerce")) else float(z)
dt = pd.Series([a == "PX" and (str(u), nb(v), nb(y)) in XT for a, u, v, y in zip(M.agent, M.source_url, M.valeur, M.annee)], index=M.index)
DBL = {json.loads(l)["retirer"] for c in CY for f in glob.glob(f"{c}/sorties_verif/doubles_mesures*.jsonl") for l in open(f) if l.strip()}
dd = (M.cycle.astype(str) + ":" + M.agent.astype(str) + ":" + M.ligne.astype(str)).isin(DBL); print("mesures en double, retirées : déjà dans une table", int(dt.sum()), "| relues", int(dd.sum()), "sur", len(DBL)); M = M[~dt & ~dd]
M = pd.concat([M, *X], ignore_index=True); M["secteur"] = M.domaine.map(SECT).fillna("Conditions de vie")
for c in ("valeur", "annee", "page", "publication", "lat", "lon"): M[c] = pd.to_numeric(M[c], errors="coerce") if c in M else np.nan
for c in M.columns:
    if M[c].dtype == object: M[c] = M[c].map(lambda v: None if vide(v) else str(v))
M = M[M.valeur.notna()]; M.to_parquet("base/mesures_locales.parquet")
if len(OC):      # une observation d'occupation tirée d'une phrase déjà rangée comme constat ou comme mesure n'est pas comptée une deuxième fois
    n9 = lambda v: re.sub(r"[\W_]+", "", sans(v))[:90]; vu = {(a, n9(b)) for a, b in zip(M.iso3, M.preuve)} | {(a, n9(b)) for a, b in zip(K.iso3, K.preuve)}
    z = pd.read_parquet("base/occupation_observee.parquet"); z["compte"] = [(a, n9(b)) not in vu for a, b in zip(z.iso3, z.preuve)]; z.to_parquet("base/occupation_observee.parquet"); print("occupation observée", len(z), "| comptées en plus", int(z.compte.sum()), "| reliées à une fiche", int(z.id_programme.notna().sum()))
# équipements datés : les barrages agricoles sont gardés mais pas comptés
Z = []; S2 = {"santé": "Santé", "école": "École", "enseignement supérieur": "École", "transport": "Réseaux : eau, électricité, routes", "énergie et eau": "Réseaux : eau, électricité, routes", "commerce": "Commerces et services", "sport et culture": "Commerces et services", "quartier ou cité": "Bâti et quartiers"}
def gen(t):
    t = str(t).lower()
    for s, p in (("santé", r"sant|hôpit|hopit|health|hosp|clin|materni|dispens"), ("enseignement supérieur", r"univers|supérieur|formation|institut|facult"), ("école", r"école|ecole|lycée|collège|educ|school|crèche"), ("énergie et eau", r"eau|électri|electri|assain|barrage|dam|central|power|energy|water|sanit|drain|éclair|gaz|réseau|station"), ("transport", r"route|gare|tram|métro|bus|train|port|pont|transport|rail|voirie|aéro|autorout|ligne|road"), ("commerce", r"march|commer|zone d'activ|industr")):
        if re.search(p, t): return s
    return "autre"
for c in CY:
    p = f"{c}/doc/EQ/equipements_dates.parquet"
    if os.path.exists(p):
        d = pd.read_parquet(p); d["categorie"] = np.where(d.source.eq("ROR v2.5"), "enseignement supérieur", d.genre.astype(str).add(" ").add(d.detail.astype(str)).map(gen)); d["compte"] = ~d.source.str.startswith("GDAT"); Z.append(d.rename(columns={"id": "id_source"}))
    p = f"{c}/doc/EQ/ecoles_algerie.parquet"
    if os.path.exists(p): d = pd.read_parquet(p); d = d[d.etat.eq("créé")]; Z.append(pd.DataFrame({"iso3": "DZA", "nom": d.nom, "genre": d.genre, "ville": d.commune, "detail": d.adresse, "mise_en_service": d.annee_ouverture.astype("Int64").astype(str), "date_dit": "rentrée du décret", "lat": d.lat, "lon": d.lon, "lieu_precision": d.lieu_precision, "id_source": d.decret, "source": "Journal officiel de la République algérienne", "categorie": "école", "compte": True}))
    p = f"{c}/doc/EQ/formation_algerie.parquet"
    if os.path.exists(p): d = pd.read_parquet(p); Z.append(pd.DataFrame({"iso3": "DZA", "nom": d.get("nom"), "ville": d.get("commune"), "genre": "centre de formation", "creation": d.get("date_decret"), "source": "Journal officiel de la République algérienne", "categorie": "enseignement supérieur", "compte": True}))
    p = f"{c}/doc/WD/wikidata_equipements.parquet"
    if os.path.exists(p): d = pd.read_parquet(p); d = d[~d.deja_dans_equipements]; Z.append(d.rename(columns={"genre": "categorie", "genres": "genre", "id": "id_source", "url": "source_url"}).assign(compte=True))
q = pd.read_parquet("base/r14_equipements.parquet"); q = q[~(q.iso3.eq("DZA") & q.genre.isin(["collège", "lycée"]) & q.agent.eq("EQ"))]
Z.append(q.rename(columns={"mis_en_service": "mise_en_service", "finance": "engagement", "construit": "achevement"}).assign(categorie=q.genre.map(gen), compte=True))
Q = pd.concat(Z, ignore_index=True); DT = [c for c in ("annonce", "engagement", "contractualise", "debut_chantier", "achevement", "mise_en_service", "ouverture", "creation", "fin_prevue") if c in Q]
for c in Q.columns:
    if Q[c].dtype == object: Q[c] = Q[c].map(lambda v: None if vide(v) or str(v) == "<NA>" else str(v))
Q["secteur"] = Q.categorie.map(S2).fillna("Réseaux : eau, électricité, routes"); Q["date_reelle"] = Q[[c for c in ("mise_en_service", "ouverture", "achevement", "creation") if c in Q]].bfill(axis=1).iloc[:, 0]; Q = Q[Q[DT].notna().any(axis=1) & Q.iso3.isin(set(pd.read_csv("inv/comptes_avant_b14.csv", usecols=["pays"], keep_default_na=False).pays))]; Q.to_parquet("base/equipements_dates.parquet")
# documents d'où vient au moins un fait (documents_lus) : un même document peut avoir deux adresses ou deux copies, on les réunit ; les fiches de bases de données (AidData) et les projets déjà lus ne comptent pas
F = pd.concat([pd.read_parquet(f"base/r14_{t}.parquet").reindex(columns=["fichier", "source_url", "source", "iso3", "agent"]) for t in ("programmes", "constats", "mesures", "equipements")]); par = {}
def rac(x):
    while par.setdefault(x, x) != x: x = par[x]
    return x
nu = lambda u: re.sub(r"^https?://(www\.)?", "", str(u)).split("#")[0].rstrip("/"); vus_ = set()
for f, u, so in F[["fichier", "source_url", "source"]].drop_duplicates().itertuples(index=False):
    if "aiddata" in str(f).lower() or "aiddata" in str(u).lower(): continue
    k = [x for x in (None if vide(f) else "f:" + f, None if vide(u) else "u:" + nu(u)) if x] or ["s:" + str(so)]
    for y in k[1:]: par[rac(y)] = rac(k[0])
    vus_.add(k[0])
documents_lus = len({rac(x) for x in vus_}); DOCS = pd.DataFrame(sorted({(rac(k), k) for k in par}), columns=["document", "adresse"]); DOCS.to_csv("inv/documents_lus_decembre.csv", index=False)
T0 = json.load(open("rech/synth/totaux.json")); lus0 = T0["lus_banque"] + T0["lus_recherche"]
# avant / après
dec = lambda s: (s // 10 * 10).dropna().astype(int).value_counts().sort_index().to_dict()
P["an"] = P.annee_debut.fillna(P.annee_pret).fillna(P.debut_prevu).fillna(P.date_livre).fillna(P.annee_fin); lieu = P.niveau.isin(["site", "quartier"]); O = P[~P.nouveau.astype(bool)]
anc = pd.read_parquet("base/cahf_programmes_places.parquet"); anc = anc[anc.programme.isin(E0.index[E0.proche_de.isna()])]; bq = pd.read_parquet("base/programmes_banque_places.parquet"); q0 = anc[anc.niveau.eq("quartier")].programme.nunique() + bq[bq.niveau.eq("quartier")].programme.nunique()
v0 = len(set(anc[anc.niveau.eq("ville")].programme) - set(anc[anc.niveau.eq("quartier")].programme)) + len(set(bq[bq.niveau.eq("ville")].programme) - set(bq[bq.niveau.eq("quartier")].programme))
J = {"programmes": [int(E0.proche_de.isna().sum()) + len(W0), len(P)], "dont sites ou phases reliés à un programme": int(P.fait_partie_de.notna().sum()), "fiches fondues": len(fondus), "au quartier": [q0, int(lieu.sum())], "à la ville": [v0, int(P.niveau.isin(["ville", "commune"]).sum())], "avec livre": [int(pd.to_numeric(E0[E0.proche_de.isna()].livre, errors="coerce").notna().sum()), int(P.livre.notna().sum())], "prevu et livre": [int(E0[E0.proche_de.isna()][["prevu", "livre"]].apply(pd.to_numeric, errors="coerce").notna().all(axis=1).sum()), int((P.prevu.notna() & P.livre.notna()).sum())], "avec occupe": [0, int(P.occupe.notna().sum())],
     "constats": [len(C0), len(K)], "documents": [lus0, lus0 + documents_lus], "decennies_avant": dec(O[~O.complements.notna()].an), "decennies_apres": dec(P.an), "avec date": [int(pd.to_numeric(E0[E0.proche_de.isna()].annee_debut, errors="coerce").notna().sum()), int(P.annee_debut.notna().sum())], "avec perimetre": int(P.osm_id.notna().sum()), "mesures locales": len(M), "mesures au quartier": int(M.echelle.isin(["quartier", "maille de 1 km"]).sum()), "equipements dates": int(Q.compte.astype(bool).sum()), "equipements non comptes": int((~Q.compte.astype(bool)).sum()), "champs completes": sum(map(len, comp.values())), "programmes completes": len(comp)}
json.dump(J, open("inv/avant_apres.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(J, ensure_ascii=False, indent=1)); print(Q.groupby(["compte", "categorie"]).size().to_string()); print(M.groupby("secteur").size().to_string())
