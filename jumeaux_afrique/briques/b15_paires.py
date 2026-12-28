"""Brique 15 : paires de fiches qui parlent peut-être du même programme, à relire une par une.
Usage : python3 -W ignore b15_paires.py <dossier_travail> <sortie.jsonl>   (après b15_fusion.py)"""
import sys, os, re, json, unicodedata, collections, pandas as pd
os.chdir(sys.argv[1]); P = pd.read_parquet("base/programmes_tous.parquet"); N = pd.read_parquet("base/r14_programmes.parquet")
sans = lambda x: "".join(c for c in unicodedata.normalize("NFD", str(x)) if unicodedata.category(c) != "Mn").lower()
V = set("de des du la le les l d et en a au aux dans par pour avec the of and for in programme project projet projets logements logement housing sociaux social premier deuxieme troisieme first second third urbain urban amelioration parcelles viabilisees viabilisee equipees assainies development developpement site sites scheme estate cite quartier quartiers phase maisons agent national nationale banque mondiale bilan".split())
m = lambda n: {w for w in re.sub(r"\W+", " ", sans(n)).split() if w not in V and len(w) > 3 and not w.isdigit()}
P["m"] = [m(a) | m(re.sub(r'[\[\]"]', " ", str(b)) if isinstance(b, str) else "") for a, b in zip(P.nom, P.anciens_noms)]; P["q"] = P.quartiers.map(lambda q: {sans(z) for z in re.findall(r'"([^"]+)"', str(q))})
fr = collections.defaultdict(collections.Counter)
for r in P.itertuples(): fr[r.iso3].update(r.m)
def f(r): return {k: (None if v is None or v != v else v if isinstance(v, (int, float)) else str(v)[:260]) for k, v in dict(cle=r.cle, nom=r.nom, anciens_noms=r.anciens_noms, ville=r.ville, quartiers=r.quartiers, type=r.type, porteur=r.porteur, debut=r.annee_debut, fin=r.annee_fin, prevu=r.prevu, livre=r.livre, unite=r.unite, date_livre=r.date_livre, source=r.source, preuve=r.preuve).items() if not (v is None or v != v)}
out = []; vus = set(); ident = {r.id: r for r in P.itertuples()}
for r in P.itertuples():                                       # rattachements posés par la machine
    b = ident.get(r.fait_partie_de)
    if b is not None: out.append((9, b, r, "rattaché par la machine"))
for iso, g in P.groupby("iso3"):
    G = list(g.itertuples())
    for i in range(len(G)):
        for j in range(i + 1, len(G)):
            a, b = G[i], G[j]
            if not (a.nouveau or b.nouveau) or a.fait_partie_de == b.id or b.fait_partie_de == a.id: continue
            va, vb = sans(a.ville), sans(b.ville); c = a.m & b.m; memeville = va == vb or va in vb or vb in va or "none" in (va, vb)
            if not c or not memeville: continue
            rare = sum(1 / fr[iso][w] ** .5 for w in c); s = 4 * len(c) / max(1, len(a.m | b.m)) + 2 * rare + (1 if a.q & b.q else 0) + (1 if a.livre == b.livre and a.livre == a.livre else 0) + (1 if a.prevu == b.prevu and a.prevu == a.prevu else 0) + (.7 if a.annee_debut == b.annee_debut else 0)
            if s >= 3.6: out.append((s, a, b, "ressemblance"))
out.sort(key=lambda z: -z[0]); R = [{"a": x.cle, "b": y.cle, "iso3": y.iso3, "pourquoi": w, "score": round(float(s), 1), "fiche_a": f(x), "fiche_b": f(y)} for s, x, y, w in out if (x.cle, y.cle) not in vus and not vus.add((x.cle, y.cle))]
open(sys.argv[2], "w").write("\n".join(json.dumps(x, ensure_ascii=False) for x in R)); print(len(R), "paires,", sum(x["pourquoi"][0] == "r" and "machine" in x["pourquoi"] for x in R), "rattachements"); print(pd.Series([x["iso3"] for x in R]).value_counts().head(12).to_dict())
