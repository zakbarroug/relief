"""Brique 6 : le nombre retenu (prévu, livré, valeur) est-il écrit dans la phrase-preuve, ou au moins dans sa page ?
Usage : python -I b6_controle_nombres.py dossier_travail. Écrit cahf/controle_nombres.csv : les cas à relire à la main."""
import json, glob, re, os, sys, csv
os.chdir(sys.argv[1])
MOTS = {w: i for L in ("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen", "un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze", "um dois três quatro cinco seis sete oito nove dez") for i, w in enumerate(L.split(), 1)} | {"twenty": 20, "vingt": 20, "cent": 100, "hundred": 100, "thousand": 1000, "mille": 1000, "half": 50, "moitié": 50, "tiers": 33, "third": 33, "quart": 25, "quarter": 25, "metade": 50, "duas": 2, "uma": 1}
def nombres(t):
    N = set(); t = t.replace("\u00a0", " ").replace("\u202f", " ")
    J = re.findall(r"\d[\d.,'’]*\d|\d", t)
    for z in J + ["".join(m) for m in re.findall(r"(?<![\d.,])(\d{1,3})((?: \d{3})+)(?!\d)", t)]:
        z = z.replace(" ", "")
        for v in (re.sub(r"[.,'’]", "", z), z.replace(",", "."), z.replace(",", ""), z.replace(".", "").replace(",", ".")):
            try: N.add(float(v))
            except ValueError: pass
    return N | {float(MOTS[w]) for w in re.findall(r"\w+", t.lower()) if w in MOTS}
def dans(v, N): return any(abs(v - x * k) <= 1e-6 * abs(v) for x in N for k in (1, 1e3, 1e6, 1e9))
def pages(code):
    for p in (f"cahf/h3_sel/{code}.txt", f"cahf/src_txt/{code}.txt", f"unh/sel/{code}.txt"):
        if os.path.exists(p): return {int(a): b for a, b in re.findall(r"\[page (\d+)\]\n(.*?)(?=\n\[page \d+\]\n|\Z)", open(p, errors="replace").read(), re.S)}
    return {}
R, tot, preuve, page = [], 0, 0, 0
for f in sorted(glob.glob("cahf/src_lus/*.jsonl")):
    code = os.path.basename(f)[:-6]; PG = pages(code)
    for l in open(f):
        r = json.loads(l)
        for c in ("prevu", "livre") if r["sorte"] == "programme" else ("valeur",):
            v = r.get(c)
            if not v: continue
            tot += 1; a = " ".join([r["preuve"]] + [x["preuve"] for x in r.get("apres") or []])
            if dans(v, nombres(a)): preuve += 1
            elif dans(v, nombres(" ".join(PG.get(i, "") for i in {r.get("page")} | {x.get("page") for x in r.get("apres") or []} if i))): page += 1; R.append((code, "dans la page", c, v, r.get("nom") or r.get("fait"), r["preuve"], r.get("page")))
            else: R.append((code, "à relire" if PG else "page non disponible", c, v, r.get("nom") or r.get("fait"), r["preuve"], r.get("page")))
w = csv.writer(open("cahf/controle_nombres.csv", "w")); w.writerow("source verdict champ valeur objet preuve page".split()); w.writerows(R)
print(f"{tot} nombres : {preuve} dans la preuve, {page} dans la même page, {tot - preuve - page} à relire")
for r in R:
    if r[1] != "dans la page": print(*[str(x)[:150] for x in r], sep=" ¦ ")
