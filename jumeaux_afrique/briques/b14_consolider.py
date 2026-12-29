"""Brique 14 : range les récoltes des agents (c1/sorties/*.jsonl, puis c2/…) sans toucher à l'existant.
Usage : python3 -W ignore b14_consolider.py <dossier_travail> c1 [c2 …]
Écrit base/r14_programmes, r14_constats, r14_mesures, r14_equipements, r14_sources, r14_acces (.parquet) et c1/bilan.json.
Une ligne n'entre que si le contrôle (controle.py : la citation se retrouve dans le texte, les chiffres se lisent dans la citation) ne lui reproche rien.
« proche_de » = programme déjà connu : la ligne reste, mais n'est pas comptée comme programme nouveau ; « complete » = champs qu'elle ajoute à l'ancien."""
import sys, os, re, json, glob, difflib, unicodedata, collections, pandas as pd
os.chdir(sys.argv[1]); CY = sys.argv[2:]; sys.path.insert(0, "c1"); import controle
sans = lambda x: "".join(c for c in unicodedata.normalize("NFD", str(x)) if unicodedata.category(c) != "Mn").lower()
VIDES = set("de des du la le les l d et en a au aux the of and for in programme program project projet projets logements logement housing sociaux social abordables affordable cite estate quartier phase scheme".split())
mots = lambda x: [w for w in re.sub(r"[\W_]+", " ", sans(x)).split() if w not in VIDES]
L = collections.defaultdict(list); rejet = collections.Counter(); dep = collections.Counter()
def fautes(f):      # contrôle d'un fichier ; le résultat est gardé tant que le fichier ne change pas
    import io, contextlib, pickle, hashlib; k = f"{os.path.dirname(os.path.dirname(f))}/_controle/{os.path.basename(f)}.{hashlib.md5(open(f, 'rb').read() + open(controle.__file__, 'rb').read() + (open("c2/controle.py", 'rb').read() if os.path.exists("c2/controle.py") else b"")).hexdigest()[:12]}"
    if os.path.exists(k): return f, pickle.load(open(k, "rb"))
    X_ = {i: json.loads(l) for i, l in enumerate(open(f), 1) if l.strip()}; O_ = {i for i, x in X_.items() if x.get("sorte") in ("occupation", "complement")}
    with contextlib.redirect_stdout(io.StringIO()): b = {z[0] for z in controle.main(f, False)} - O_      # ces deux sortes ont leur propre contrôle
    if O_:
        import importlib.util as iu; sp = iu.spec_from_file_location("controle2", "c2/controle.py"); c2 = iu.module_from_spec(sp); sp.loader.exec_module(c2); os.path.basename(f); b |= {i for i in O_ if c2.voir(X_[i])}
    os.makedirs(os.path.dirname(k), exist_ok=True); pickle.dump(b, open(k, "wb")); return f, b
import multiprocessing as mp
with mp.Pool(3) as po: BAD = dict(po.imap_unordered(fautes, sorted((f for c in CY for f in glob.glob(f"{c}/sorties/*.jsonl")), key=os.path.getsize, reverse=True)))
URLBM = {m_[0]: x["url"] for x in map(json.loads, open("recolte/liste_rapports.jsonl")) if (m_ := re.search(r"D\d{5,}", str(x.get("fichier"))))} if os.path.exists("recolte/liste_rapports.jsonl") else {}
for c in CY:
    for f in sorted(f for f in BAD if f.startswith(f"{c}/")):      # la liste contrôlée, pas un fichier arrivé entre-temps
        bad = BAD[f]
        for i, l in enumerate(open(f), 1):
            if not l.strip(): continue
            if i in bad: rejet[f] += 1; continue
            r = {k: None if v != v else v for k, v in json.loads(l).items()}; r["nom_lu"] = r.get("nom")
            if not r.get("source_url") and (d_ := re.search(r"D\d{5,}", str(r.get("fichier")))): r["source_url"] = URLBM.get(d_[0])
            r["agent"] = os.path.basename(f)[:-6]; r["cycle"] = c; r["_l"] = i; L[r["sorte"]].append(r); dep[r["agent"], r["sorte"]] += 1
# corrections du vérificateur (rôle 8) : appliquées seulement si la ligne est bien celle qu'il a lue (même repère)
VER = collections.defaultdict(list); LU = set(); ap_ok = ap_non = 0
net0 = lambda s: re.sub(r"[\W_]+", "", sans(s))
for c in CY:
    for f in sorted(glob.glob(f"{c}/sorties_verif/VQ*.jsonl")):
        for l in open(f):
            v = json.loads(l)
            LU.add((c, v["agent"], v["ligne"]))
            if v.get("verdict") in ("à corriger", "à retirer"): VER[c, v["agent"], v["ligne"]].append(v)
# mesures et équipements écrits deux fois (même document lu par deux agents, ou même chiffre dans deux rapports) : une seule ligne reste ; les programmes en double sont fondus par b15_fusion.py
sorte_ = {(r["cycle"], r["agent"], r["_l"]): r for s0 in L for r in L[s0]}; dbl = set(); dbl_non = 0
for c in CY:
    for f in sorted(glob.glob(f"{c}/sorties_verif/doublons*.jsonl")):
        for l in open(f):
            x = json.loads(l); g = sorte_.get((c, x["garder"]["agent"], x["garder"]["ligne"]))
            if g is None or net0(x.get("repere") or "")[:25] not in net0(json.dumps(g, ensure_ascii=False)): dbl_non += 1; continue
            dbl |= {(c, y["agent"], y["ligne"]) for y in x["retirer"] if (b := sorte_.get((c, y["agent"], y["ligne"]))) is not None and b["sorte"] != "programme" and (y["agent"], y["ligne"]) != (g["agent"], g["_l"])}
for s0 in list(L): L[s0] = [r for r in L[s0] if (r["cycle"], r["agent"], r["_l"]) not in dbl]
print("mesures en double retirées", len(dbl), "| paires non retrouvées", dbl_non)
for s0 in list(L):
    K0 = []
    for r in L[s0]:
        garde = True; r["verifie"] = "relu, juste" if (r["cycle"], r["agent"], r["_l"]) in LU else "pas encore relu"
        for v in VER.get((r["cycle"], r["agent"], r["_l"]), []):      # plusieurs relectures peuvent toucher la même ligne : appliquées dans l'ordre
            rep = net0(v.get("repere") or ""); corps = net0(json.dumps(r, ensure_ascii=False))
            if rep and rep[:25] not in corps: ap_non += 1; continue
            ap_ok += 1; r["verifie"] = "corrigé à la relecture"
            if v["verdict"] == "à retirer": garde = False; break
            if "annee_debut" in (v.get("correction") or {}) and r.get("annee_debut") and re.search(r"prêt|crédit|accord|entrée en vigueur|financement", f"{v.get('type_erreur')} {v.get('explication')}"): r.setdefault("annee_pret", r["annee_debut"])      # l'année du prêt reste connue, à part
            for k, x in (v.get("correction") or {}).items():
                if k in ("apres", "constats") and isinstance(x, list) and all(isinstance(z, dict) for z in x): r["apres"] = x
                elif (g := re.fullmatch(r"apres\[(\d+)\]\.(\w+)", k)):
                    if int(g[1]) < len(r.get("apres") or []): r["apres"][int(g[1])][g[2]] = x
                elif k not in ("apres", "constats"): r[k] = x
        if garde: K0.append(r)
    L[s0] = K0
print("corrections appliquées", ap_ok, "| repère différent, non appliquées", ap_non)
vide = lambda v: v is None or v != v or (isinstance(v, str) and v.strip().lower() in ("", "nan", "none", "[]", "null"))
def liste(q):
    if not isinstance(q, (list, tuple)) and vide(q): return []
    if isinstance(q, str):
        try: q = json.loads(q)
        except Exception: q = [q]
    return [x for x in (q if isinstance(q, (list, tuple)) else [q]) if isinstance(x, str)]
def fiche(r):
    q = liste(r.get("quartiers")) + ([r["quartier"]] if isinstance(r.get("quartier"), str) else [])
    return [mots(r.get("nom"))] + [mots(x) for x in liste(r.get("anciens_noms"))], " ".join(mots(re.sub(r"\(.*?\)", " ", str(r.get("ville") or "")))), {" ".join(mots(re.sub(r"\(.*?\)", " ", x))) for x in q} - {""}
def nb(x):
    try: return float(x)
    except (TypeError, ValueError): return 0
AN = re.compile(r"(?:19|20)\d\d$")
def meme(r, A, o, B):
    (na, v, q), (nc, w, k) = A, B
    if v and w and v not in w and w not in v: return False
    for a in na:
        for c in nc:
            com = {x for x in set(a) & set(c) if len(x) > 3 or x.isdigit()}; fort = {x for x in com if not AN.match(x)}
            if not fort: continue
            ra = difflib.SequenceMatcher(None, " ".join(sorted(a)), " ".join(sorted(c))).ratio()
            if q and k and ra < .95 and max(len(q), len(k)) < 4 and not any(x in y or y in x for x in q for y in k): continue
            if ra > .82 or (len(fort) > 1 and len(fort) >= .75 * min(len(set(a)), len(set(c)))): return True
            if (v and v == w) and any(nb(r.get(z)) >= 20 and nb(r.get(z)) == nb(o.get(y)) for z in ("livre", "prevu") for y in ("livre", "prevu")): return True
    return False
E0 = pd.read_parquet("base/cahf_programmes.parquet"); W0 = pd.read_parquet("base/programmes_logement.parquet"); S0 = pd.read_parquet("base/ensembles_logement.parquet")
OLD = collections.defaultdict(list)
for i, r in E0[E0.proche_de.isna()].iterrows(): OLD[r.iso3].append((f"cahf_programmes {i}", r.to_dict()))
for i, r in W0.iterrows(): d = r.to_dict(); d["ville"] = ", ".join(liste(d.get("villes"))) if d.get("villes") else None; OLD[r.iso3].append((f"programmes_logement {i}", d))
OLD = {k: [(n, d, fiche(d)) for n, d in v] for k, v in OLD.items()}
CH = ["prevu", "commence", "livre", "occupe", "annee_debut", "annee_fin", "date_livre", "annee_pret", "debut_prevu", "hectares", "prix", "loyer", "typologies", "financement", "cible", "attribution", "relogement", "retards"]
NEW = collections.defaultdict(list); C = []
for i, r in enumerate(L["programme"]):
    A = fiche(r); r["proche_de"] = r["double_de"] = None; r["complete"] = []
    for n, o, B in OLD.get(r["iso3"], []):
        if meme(r, A, o, B): r["proche_de"] = f"{n} | {o.get('nom')}"; r["complete"] = [c for c in CH if not vide(r.get(c)) and vide(o.get(c))]; break
    for j, o, B in NEW[r["iso3"]]:
        if meme(r, A, o, B): r["double_de"] = f"r14 {j} | {o.get('nom')}"; break
    NEW[r["iso3"]].append((i, r, A)); ap = r.pop("apres", None) or []; r["n_apres"] = len(ap)
    for a in ap: C.append({"iso3": r["iso3"], "programme": r.get("nom"), "ville": r.get("ville"), "quartiers": liste(r.get("quartiers")), "r14": i, "origine": "cycle " + r["cycle"], "source": r.get("source"), "source_url": r.get("source_url"), "annee_document": r.get("publication"), "licence": r.get("licence"), "confiance": r.get("confiance"), "agent": r["agent"], **a})
# constats déjà en base : même pays, même citation
net = lambda s: re.sub(r"[\W_]+", "", sans(s)); T0 = pd.read_parquet("base/trajectoires.parquet"); vus = {(a, net(b)[:90]) for a, b in zip(T0.iso3, T0.preuve)}; n = len(C); D = []
for c in C:
    k = (c["iso3"], net(c.get("preuve"))[:90]); c["deja"] = k in vus; vus.add(k); D.append(c)
M = []; vm = set()
for r in L["mesure"]:
    k = (r["iso3"], net(r.get("ville")), net(r.get("quartier")), net(r.get("indicateur")), net(r.get("groupe")), r.get("valeur"), r.get("annee")); r["double"] = k in vm; vm.add(k); M.append(r)
txt = lambda v: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else None if vide(v) else str(v)
def sort(nom, R, nombres=()):
    if not R: return pd.DataFrame()
    d = pd.DataFrame(R).rename(columns={"_l": "ligne"})
    for c in d.columns:
        if c in nombres: d[c] = pd.to_numeric(d[c], errors="coerce")
        elif d[c].dtype != bool: d[c] = d[c].map(txt)
    d.to_parquet(f"base/r14_{nom}.parquet"); return d
P = sort("programmes", L["programme"], ("prevu", "commence", "livre", "occupe", "annee_debut", "annee_fin", "date_livre", "annee_pret", "debut_prevu", "hectares", "lat", "lon", "publication", "page", "n_apres")); K = sort("constats", D, ("annee", "page", "annee_document", "r14")); Z = sort("mesures", M, ("valeur", "annee", "page", "publication")); Q = sort("equipements", L["equipement"], ("lat", "lon", "page", "publication")); U = sort("sources", L["source"]); X = sort("acces", L["acces"])
OC = sort("occupation", L["occupation"], ("numerateur", "denominateur", "part_pct", "livre_au_meme_endroit", "annee_observation", "publication", "page")); CO = sort("complements", L["complement"], ("publication", "page"))
neufs = P[P.proche_de.isna() & P.double_de.isna()] if len(P) else P
B = {"rejetees": dict(rejet), "programmes_lignes": len(P), "programmes_nouveaux": len(neufs), "programmes_completes": int((P.proche_de.notna() & (P.complete != "[]")).sum()) if len(P) else 0, "avant_1990": int(((neufs.annee_debut < 1990) | (neufs.date_livre < 1990) | (neufs.annee_fin < 1990)).sum()) if len(P) else 0,
     "constats_nouveaux": int((~K.deja).sum()) if len(K) else 0, "mesures": int((~Z.double).sum()) if len(Z) else 0, "mesures_quartier": int((~Z.double & Z.echelle.eq("quartier")).sum()) if len(Z) else 0, "equipements": len(Q), "sources": len(U), "acces": len(X), "occupation": len(OC), "complements": len(CO), "par_agent": {f"{a} {s}": n for (a, s), n in sorted(dep.items())}}
json.dump(B, open(f"{CY[-1]}/bilan.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(B, ensure_ascii=False, indent=1))
