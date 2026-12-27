"""Brique 9 : notices de l'université d'Addis-Abeba, par la liste publique des titres (l'entrepôt OAI du site est vide).
Usage : python3 -I b9_addis_abeba.py <dossier_sortie>    Reprend à la dernière page lue. Auteur non gardé."""
import sys, os, re, json, time, urllib.request
S = sys.argv[1]; f = S + "/etd.aau.edu.et.jsonl"; etat = f + ".suite"
p = int(open(etat).read()) if os.path.exists(etat) and open(etat).read().strip().isdigit() else 0
if p == 0 and os.path.exists(f): os.remove(f)
ratés = 0; total = None
while total is None or p < total:
    try:
        q = urllib.request.Request("https://etd.aau.edu.et/server/api/discover/browses/title/items?size=100&page=%d" % p, headers={"User-Agent": "Mozilla/5.0 (compatible; research-reader/1.0)"})
        with urllib.request.urlopen(q, timeout=90) as r: d = json.load(r)
        ratés = 0
    except Exception as e:
        ratés += 1; print("raté", p, str(e)[:100], flush=True)
        if ratés > 5: sys.exit(1)
        time.sleep(10 * ratés); continue
    total = d["page"]["totalPages"]
    with open(f, "a") as h:
        for x in d.get("_embedded", {}).get("items", []):
            m = x["metadata"]; t = lambda k: [v["value"].strip() for v in m.get(k, []) if v.get("value")]
            an = re.findall(r"(?:19|20)\d\d", " ".join(t("dc.date.issued")))
            h.write(json.dumps({"source": "universite", "depot": "etd.aau.edu.et", "pays": "ETH", "id": "https://etd.aau.edu.et/handle/" + str(x.get("handle")), "titre": x.get("name"), "annee": int(an[0]) if an else None,
                "langue": (t("dc.language.iso") or [None])[0], "type": (t("dc.type") or [None])[0], "resume": " | ".join(t("dc.description.abstract"))[:12000], "sujets": t("dc.subject"),
                "editeur": (t("dc.publisher") or [None])[0], "lien": "https://etd.aau.edu.et/handle/" + str(x.get("handle"))}, ensure_ascii=False) + "\n")
    p += 1; open(etat, "w").write(str(p))
    if p % 10 == 0: print(p, "sur", total, flush=True)
    time.sleep(1)
print("fini", d["page"]["totalElements"], flush=True)
