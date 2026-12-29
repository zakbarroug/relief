"""Brique 15 : met au même format les doublons trouvés par le vérificateur (doublons*.jsonl) et par le placement (GEO). Usage : python3 b15_relations.py <dossier_travail> c1
Écrit c1/sorties_verif/relations_vq.jsonl et relations_geo.jsonl, lus par b15_fusion.py. Les doublons de mesures sont retirés par b14_consolider.py."""
import sys, os, json, glob; os.chdir(sys.argv[1]); c = sys.argv[2]; F = {}
def ligne(a, i):
    if a not in F: F[a] = [json.loads(x) if x.strip() else {} for x in open(f"{c}/sorties/{a}.jsonl")]
    return F[a][i - 1]
n = 0
with open(f"{c}/sorties_verif/relations_vq.jsonl", "w") as o:
    for f in sorted(glob.glob(f"{c}/sorties_verif/doublons*.jsonl")):
        for l in open(f):
            x = json.loads(l); g = x["garder"]; a = ligne(g["agent"], g["ligne"])
            for r in x["retirer"]:
                b = ligne(r["agent"], r["ligne"])
                if a.get("sorte") == b.get("sorte") == "programme": n += 1; o.write(json.dumps({"a": f"{c}:{g['agent']}:{g['ligne']}", "b": f"{c}:{r['agent']}:{r['ligne']}", "nom_a": a["nom"], "nom_b": b["nom"], "relation": "même", "raison": x["raison"]}, ensure_ascii=False) + "\n")
m = 0
with open(f"{c}/sorties_verif/relations_geo.jsonl", "w") as o:
    for l in open(f"{c}/doc/GEO1/doublons_programmes.jsonl"):
        x = json.loads(l); k = x["cles"]
        if x["lien"] != "même programme" or x["lieu"] == "Amui Djor": continue      # Amui Djor : une coopérative et une garantie de crédit, deux programmes
        for i in range(1, len(k)): m += 1; o.write(json.dumps({"a": k[0], "b": k[i], "nom_a": x["noms"][0], "nom_b": x["noms"][i], "relation": "même", "raison": "même lieu et même programme, vu en plaçant"}, ensure_ascii=False) + "\n")
print("paires de programmes : vérificateur", n, "| placement", m)
# liens entre fiches notés par les lecteurs des cycles suivants (cN/doc/<agent>/liens.jsonl, avec les clés de la base)
import csv; NOM = {x["cle"]: x["nom"] for x in csv.DictReader(open("inv/correspondance_id.csv"))} if os.path.exists("inv/correspondance_id.csv") else {}
import pandas as pd; E = pd.read_parquet("base/cahf_programmes.parquet", columns=["nom", "proche_de"]); NOM = {**{f"cahf_programmes:{i}": n for i, n in E.nom.items()}, **NOM}      # y compris les fiches fondues par ressemblance de nom : une relecture peut les séparer
for d in sys.argv[3:]:
    for f in sorted(glob.glob(f"{d}/doc/*/liens.jsonl")):
        L = [json.loads(l) for l in open(f) if l.strip()]
        for x in L: x["relation"] = {"partie de": "a dans b", "même opération": "même"}.get(x.get("relation"), x.get("relation"))
        ok = [x for x in L if x.get("a") in NOM and x.get("b") in NOM and x["a"] != x["b"] and x.get("relation") in ("même", "a dans b", "b dans a", "différent", "à vérifier")]; a = f.split("/")[-2]
        with open(f"{d}/sorties_verif/relations_{a}.jsonl", "w") as o:
            for x in ok: o.write(json.dumps({**x, "nom_a": NOM[x["a"]], "nom_b": NOM[x["b"]]}, ensure_ascii=False) + "\n")
        print("liens notés par", a, ":", len(ok), "sur", len(L))
