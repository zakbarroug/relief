"""Brique 15 : relie les anciens constats à leur programme. Lien sûr = même pays, même document, même nom de programme (le même lecteur a écrit les deux).
Le reste part dans une liste à relire, rien n'est relié au jugé. Usage : python3 -W ignore b15_liens.py <dossier_travail>   → inv/liens_constats.csv, inv/liens_a_relire.csv"""
import sys, os, re, json, glob, unicodedata, collections, pandas as pd
os.chdir(sys.argv[1]); n = lambda s: re.sub(r"[\W_]+", " ", "".join(c for c in unicodedata.normalize("NFKD", str(s)) if not unicodedata.combining(c)).lower()).strip()
vide = lambda v: v is None or v != v or str(v).strip().lower() in ("", "nan", "none", "[]", "null")
C = pd.read_parquet("base/trajectoires.parquet"); E = pd.read_parquet("base/cahf_programmes.parquet"); W = pd.read_parquet("base/programmes_logement.parquet"); REG = pd.read_csv("inv/correspondance_id.csv", dtype=str, keep_default_na=False)
act = dict(zip(REG.cle, REG.id_actuel)); PJ = {}
for l in open("recolte/liste_rapports.jsonl"):
    x = json.loads(l)
    if m := re.search(r"D\d+", str(x.get("fichier"))): PJ[m[0]] = x.get("projet")
def doc(s):
    s = str(s)
    if m := re.search(r"rapports_bm/(D\d+)", s): return "bm " + str(PJ.get(m[1]) or m[1])
    return n(re.split(r",? page|,? p\. ?\d|\(https?:", s)[0])
PN = collections.defaultdict(list); DBL = set(); [PN[r.iso3, n(r.nom)].append(i) for i, r in E.iterrows() if vide(r.proche_de)]
F = collections.defaultdict(set); G = collections.defaultdict(set); V = {}
for t, d in (("cahf_programmes", E), ("programmes_logement", W)):
    for i, r in d.iterrows():
        j = i
        if t == "cahf_programmes" and not vide(r.get("proche_de")):      # fiche déjà écartée comme doublon : on suit la fiche gardée (« proche_de » = note puis nom)
            z = PN.get((r.iso3, n(str(r.proche_de).split(" ", 1)[1])), []); z = [k for k in z if n(E.ville[k]) == n(r.ville)] or z
            if len(z) != 1: continue
            j = z[0]; DBL.add(act.get(f"{t}:{j}"))
        c = act.get(f"{t}:{j}")
        if not c: continue
        dd = "bm " + str(r.projet) if t == "programmes_logement" else doc(r.source); F[r.iso3, dd, n(r.nom)].add(c); G[r.iso3, n(r.nom)].add(c); V[c] = n(r.get("ville") if t == "cahf_programmes" else r.get("villes"))
L, A = [], []
for i, r in C.iterrows():
    if vide(r.programme): continue
    k = F.get((r.iso3, doc(r.source), n(r.programme)), set()); regle = "même document et même nom"
    if len(k) > 1: k = {c for c in k if n(r.ville) and n(r.ville) == V[c]} or k; regle = "même document, même nom et même ville"
    if len(k) == 1: L.append((i, next(iter(k)), regle)); continue
    g = G.get((r.iso3, n(r.programme)), set()) if not k else k
    A.append((i, r.iso3, r.programme, r.ville, r.source, " ".join(sorted(g)), "plusieurs fiches du même document" if k else "même nom, autre document" if g else "aucune fiche de ce nom"))
pd.DataFrame(L, columns=["constat", "id_programme", "regle"]).to_csv("inv/liens_constats.csv", index=False); A = pd.DataFrame(A, columns=["constat", "iso3", "programme", "ville", "source", "fiches", "cas"]); A.to_csv("inv/liens_a_relire.csv", index=False)
print(len(C), "constats anciens |", len(L), "liés |", A.cas.value_counts().to_dict(), "| sans nom de programme", int(C.programme.map(vide).sum()))
