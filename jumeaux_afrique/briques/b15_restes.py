"""Brique 15 : les paires de fiches encore jamais relues. Usage : python3 b15_restes.py <dossier_travail> c1 <liste de paires.jsonl>   (sortie : une paire par bloc, à relire)"""
import sys, os, json, glob; os.chdir(sys.argv[1]); vu = set()
for f in glob.glob(f"{sys.argv[2]}/sorties_verif/relations*.jsonl"):
    for l in open(f): x = json.loads(l); vu |= {(x["a"], x["b"]), (x["b"], x["a"])}
k = 0
for x in map(json.loads, open(sys.argv[3])):
    if (x["a"], x["b"]) in vu: continue
    k += 1; print(k, x["a"], x["b"], x["iso3"], x["pourquoi"][:12], x["score"])
    for f in ("fiche_a", "fiche_b"): print("   ", " | ".join(str(x[f].get(q))[:150] for q in x[f] if q != "cle" and x[f].get(q) not in (None, "[]"))[:330])
