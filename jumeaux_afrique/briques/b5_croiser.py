"""Brique 5 : quel document parle de quel quartier ?
Usage : python b5_croiser.py <dossier_travail> <recherche|banque|onu> <sortie.parquet>
Règles : le nom doit être écrit avec une majuscule, près d'un mot comme « quartier », « slum », « bairro », « حي » ; la ville doit être citée ; les noms
qui sont aussi des mots courants, des villes, des régions ou des pays sont écartés. Un quartier homonyme dans deux villes citées n'est pas compté."""
import sys, re, json, glob, gzip, unicodedata, collections, multiprocessing as mp, numpy as np, pandas as pd
from b5_pays import PAYS
T, quoi, sortie = sys.argv[1:4]
TOK = re.compile(r"[A-Za-zÀ-ɏḀ-ỿ0-9]+|[\u0600-\u06ff]+|[\u1200-\u135f]+")
def plat(x): return "".join(c for c in unicodedata.normalize("NFD", x) if not ("\u0300" <= c <= "\u036f")).lower()
AR = str.maketrans("أإآىة", "ااايه")
def norm(t): return plat(t) if t[0] < "\u0590" else re.sub(r"[\u064b-\u0652\u0640]", "", t).translate(AR)
INDICES = set("""quartier quartiers bidonville bidonvilles cite cites commune communes arrondissement lotissement banlieue ville faubourg habitat logement logements medina douar relogement
settlement settlements slum slums township townships neighbourhood neighbourhoods neighborhood neighborhoods suburb suburbs estate estates area areas community communities informal squatter housing shantytown upgrading ward wards residents compound compounds district location
bairro bairros musseque musseques habitacao assentamento zona barrio barrios nedersetting woonbuurt kebele condominium village villages
حي الحي احياء الاحياء منطقه المناطق العشوائيه عشوائيه مدينه ضاحيه القصديري سكان بلديه
ቀበሌ ሰፈር ኮንዶሚኒየም""".split())
GEN = set("""zone zones block bloc secteur sector section phase extension ext centre center central north south east west nord sud est ouest new old upper lower ancien ancienne nouveau nouvelle haut bas grand grande petit petite
market marche gare station airport aeroport port plage beach lake river hill hills park garden gardens university universite campus hospital hopital school ecole eglise church mosque mosquee police camp cantonment town city ville village
industrial industriel industrielle residential residentiel residentielle area estate quartier cite bairro township location informal settlement community a b c d e f g h i j k l m n o p q r s t u v w x y z i ii iii iv v vi and et of the de la le les du des da do dos das el al en sur
centro velha nova novo norte sul leste oeste cidade zona sede mission liberte independance independence indeps paix republique nations unies administrative administratif commercial commerciale government gra cbd downtown municipal
المجاوره بلوك منطقه حي قطاع مدينه مركز شارع قريه خدمات المنطقه الحي القديمه الجديده الشرقيه الغربيه الشماليه الجنوبيه الجامعه السوق السلام النور""".split())
CADRE = {"villes": None}

def charge():
    R = pd.read_parquet(T + "/rech/repertoire.parquet"); V = pd.read_parquet(T + "/rech/repertoire_villes.parquet")
    D = pd.read_parquet(T + "/src/divisions.parquet", columns=["nom", "noms", "country", "subtype"]); D = D[D.subtype.isin(["country", "region"])]
    interdits = {tuple(norm(t) for t in TOK.findall(n)) for v in PAYS.values() for n in v[1]}
    for n in D.nom.dropna(): interdits.add(tuple(norm(t) for t in TOK.findall(n)))
    for E in V.ecr:
        for e in E: interdits.add(tuple(norm(t) for t in TOK.findall(e)))
    garde = {("pikine",), ("guediawaye",), ("soweto",), ("khayelitsha",), ("yopougon",), ("abobo",), ("cazenga",), ("kibera",), ("mathare",), ("katutura",), ("balbala",), ("ettadhamen",), ("diamniadio",), ("rufisque",), ("tamesna",), ("tamansourt",), ("epworth",), ("chitungwiza",), ("kilamba",), ("mitchells", "plain"), ("keur", "massar"), ("ajegunle",), ("mushin",), ("tembisa",)}
    idx = collections.defaultdict(lambda: collections.defaultdict(list)); lieux = []; vu = {}
    for i, r in enumerate(R.itertuples()):
        cles = {tuple(norm(t) for t in TOK.findall(e)) for e in r.ecr}
        for k in cles:
            if not k or len("".join(k)) < 4 or all(t in GEN or t.isdigit() for t in k) or (k in interdits and k not in garde) or len(k) > 6: continue
            g = None
            for j in vu.get((r.iso3, k), []):  # même nom à moins de 6 km : même quartier
                if (r.lat != r.lat and lieux[j]["ville"]) or (abs(lieux[j]["lat"] - r.lat) < .055 and abs(lieux[j]["lon"] - r.lon) < .055): g = j; break
            if g is None:
                lieux.append({"iso3": r.iso3, "nom": r.nom, "cle": " ".join(k), "sorte": r.sorte, "lat": r.lat, "lon": r.lon, "ville": r.ville, "id": r.id}); g = len(lieux) - 1; vu.setdefault((r.iso3, k), []).append(g)
                idx[r.iso3][k[0]].append((k, g, {tuple(norm(t) for t in TOK.findall(e)) for e in r.villes}))
    return {p: dict(x) for p, x in idx.items()}, lieux

def contient(S, cles): return any((" " + " ".join(k) + " ") in S for k in cles if k)
IDX, LIEUX = charge(); NP = {p: [tuple(norm(t) for t in TOK.findall(n)) for n in v[1]] for p, v in PAYS.items()}

def analyse(a):
    did, pays, texte, mode = a; M = [m.group(0) for m in TOK.finditer(texte)]; N = [norm(t) for t in M]; S = " " + " ".join(N) + " "; res = collections.Counter(); ex = {}
    bas = {n for m, n in zip(M, N) if m[0] < "\u0590" and m[0].islower()}
    for p in pays:
        ix = IDX.get(p); 
        if not ix: continue
        cp = contient(S, NP[p]); cache = {}
        for i, n in enumerate(N):
            if not n: continue
            L = ix.get(n) or (ix.get(n[1:]) if n[0] in "وبلف" and len(n) > 4 else None)
            if not L: continue
            lat = M[i][0] < "\u0590"
            if lat and not (M[i][0].isupper() or M[i][0].isdigit()): continue
            best = max((len(k) for k, _, _ in L if (n,) + tuple(N[i + 1:i + len(k)]) == k or (k[0] != n and k[1:] == tuple(N[i + 1:i + len(k)]))), default=0)
            if not best: continue
            C = [(k, g, vs) for k, g, vs in L if len(k) == best and k[1:] == tuple(N[i + 1:i + best])]
            k = C[0][0]
            m0 = M[i]
            if lat and best == 1 and any(ch.isupper() for ch in m0[1:]):        # sigle (DaLA, NAFA) sauf si toute la ligne est en capitales
                vois = [x for x in M[max(0, i - 3):i] + M[i + 1:i + 4] if x[0] < "\u0590" and len(x) > 2]
                if not m0.isupper() or not vois or sum(x.isupper() for x in vois) < len(vois) * .6: continue
            if lat and best == 1 and n in bas: continue                         # écrit aussi en minuscule : mot courant
            if lat and best > 1 and not any(M[i + z][0].isupper() for z in range(1, best) if N[i + z] not in GEN and not N[i + z].isdigit()) and not all(N[i + z] in GEN or N[i + z].isdigit() for z in range(1, best)): continue
            fen = N[max(0, i - 7):i] + N[i + best:i + best + 7]
            if not any(t in INDICES for t in fen): continue
            bons = []
            for k2, g, vs in C:
                if g not in cache: cache[g] = contient(S, vs)
                if cache[g]: bons.append(g)
            if not bons and cp and len(C) == 1: bons = [C[0][1]]
            if len(bons) != 1: continue
            g = bons[0]; res[g] += 1
            if g not in ex: ex[g] = " ".join(M[max(0, i - 9):i + best + 9])
    seuil = 2 if mode == "banque" or (mode == "onu" and len(N) > 25000) else 1   # un gros rapport doit nommer le quartier deux fois
    return did, len(N), [(g, c, ex[g]) for g, c in res.items() if c >= seuil]

GARDE = {"soweto", "pikine", "kibera", "khayelitsha", "abobo", "mathare", "yopougon", "medina"}
GARDE_PAYS = {("ZAF", "alexandra"), ("NAM", "havana"), ("ZAF", "phoenix")}   # nom courant ailleurs, mais bien le quartier dans ce pays : extraits relus
def partout(a):
    """Noms du répertoire présents dans un texte, tous pays confondus : sert à repérer les noms passe-partout."""
    did, pays, texte, mode = a; M = [m.group(0) for m in TOK.finditer(texte[:400000])]; N = [norm(t) for t in M]; out = set()
    for i, n in enumerate(N):
        if n in TETES and (M[i][0] >= "\u0590" or M[i][0].isupper()):
            for k in TETES[n]:
                if k == tuple(N[i:i + len(k)]): out.add(" ".join(k))
    return pays, out
TETES = collections.defaultdict(set)
for _p, _x in IDX.items():
    for _t, _L in _x.items():
        for _k, _, _ in _L: TETES[_t].add(_k)
TETES = dict(TETES)

def corpus():
    if quoi == "banque":
        d = {}
        for l in open(T + "/recolte/f/journal.jsonl"):
            r = json.loads(l)
            if r["secteur"] == "rapports" and r["statut"] == "ok": d[r["fichier"]] = r
        INV = pd.read_csv(T + "/inv/textes_pays.csv") if False else None
        import b0_inventaire as b
        for f, r in d.items():
            ps = [b.NOM.get(b.net(x)) for x in (r["pays"] if isinstance(r["pays"], list) else [r["pays"]])]; yield f, [p for p in ps if p in PAYS], open(T + "/recolte/f/" + f, errors="replace").read()[:1500000], "banque"
    elif quoi == "onu":
        for r in json.load(open(T + "/unh/docs.json")):
            t = open(T + "/" + r["texte"], errors="replace").read()[:1500000]
            # sans les listes de participants, les remerciements et la bibliographie : on y trouve des noms de personnes
            t = "\n".join(x for x in re.split(r"\n\[page \d+\]\n", t) if not re.search(r"list of (?:participants|persons|contributors)|participants list|liste des (?:participants|personnes)|acknowledge?ments|remerciements|bibliograph|^\s*(?:references|références|referências)\b|acronyms|sigles et|lista de participantes", x[:260], re.I))
            t = re.sub(r"\b[A-Z][\w'’-]+(?:,| and [A-Z]\w+| et al\.?)? ?\(?(?:19|20)\d\d[a-z]?\b", " ", t)   # auteurs cités : « Mulenga 2002 »
            ps = [p for p in r["pays"] if p in PAYS]
            yield "onu/" + r["h"], ps or [p for p, v in PAYS.items() if sum(t.count(n) for n in v[1] if len(n) > 3) >= 8], t, "onu"
    else:
        D = pd.read_parquet(T + "/rech/documents.parquet", columns=["cle", "pays", "titre", "resume"])
        for r in D.itertuples(): yield r.cle, list(r.pays), (r.titre or "") + " . " + (r.resume or ""), "recherche"

if __name__ == "__main__":
    out = []; n = 0
    with mp.Pool(mp.cpu_count()) as P:
        for did, nt, L in P.imap_unordered(analyse, corpus(), chunksize=200 if quoi == "recherche" else 4):
            n += 1
            for g, c, e in L: out.append((did, g, c, e))
    ou = collections.defaultdict(set)
    with mp.Pool(mp.cpu_count()) as P:
        for ps, ks in P.imap_unordered(partout, corpus(), chunksize=200 if quoi == "recherche" else 4):
            if len(ps) == 1:
                for k in ks: ou[k].add(ps[0])
    X = pd.DataFrame(out, columns=["doc", "lieu", "mentions", "extrait"]); Y = pd.DataFrame(LIEUX); X = X.join(Y, on="lieu")
    X["autres_pays"] = [len(ou.get(k, set()) - {p}) for k, p in zip(X.cle, X.iso3)]; X["rejet"] = (X.autres_pays >= 4) & ~X.cle.isin(GARDE) & ~pd.Series([z in GARDE_PAYS for z in zip(X.iso3, X.cle)], index=X.index)
    X.loc[(X.cle == "medina") & (X.iso3 != "SEN"), "rejet"] = True
    X["genre"] = np.where(X.ville.notna() & ~X.sorte.eq("localité dans la ville") | X.sorte.eq("quartier précaire (SDI)"), "quartier", np.where(X.ville.notna(), "banlieue", "petite ville"))
    X.to_parquet(sortie); print("rejetés", X[X.rejet].groupby("nom").doc.nunique().sort_values(ascending=False).head(25).to_dict()); X = X[~X.rejet]; print(X.groupby("genre").lieu.nunique().to_dict())
    print(n, "documents lus,", X.doc.nunique(), "citent au moins un quartier,", X.lieu.nunique(), "quartiers,", X.iso3.nunique(), "pays")
