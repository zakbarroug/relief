"""Brique 5 : notices des bibliothèques d'universités africaines, par le protocole OAI fait pour la collecte.
Usage : python b5_universites.py <dossier_sortie> <hôte> <chemin_oai> <ISO3|-> <secondes_entre_deux_pages>
Notices seulement (titre, résumé, auteur non gardé). Reprend à la dernière page lue."""
import sys, os, re, json, time, gzip, urllib.request, urllib.parse, xml.etree.ElementTree as X
sortie, hote, chemin, iso3, pause = sys.argv[1:6]; pause = float(pause)
f = "%s/%s.jsonl" % (sortie, hote); etat = f + ".suite"; base = "https://%s/%s?" % (hote, chemin if chemin.endswith("oai2d") else chemin + "/request")
suite = open(etat).read() if os.path.exists(etat) else None
if suite == "FINI": sys.exit()
O = "{http://www.openarchives.org/OAI/2.0/}"; D = "{http://purl.org/dc/elements/1.1/}"; n = 0; echecs = 0; saut = 0
while True:
    q = {"verb": "ListRecords", "resumptionToken": suite} if suite else {"verb": "ListRecords", "metadataPrefix": "oai_dc"}
    try:
        with urllib.request.urlopen(base + urllib.parse.urlencode(q), timeout=90) as r: b = r.read()
        x = X.fromstring(re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", b)); echecs = 0
    except Exception as e:
        echecs += 1; print("raté", echecs, str(e)[:120], flush=True)
        m = re.match(r"(.*/)(\d+)$", suite or "")
        if echecs >= 3 and m:   # une notice abîmée bloque la page : on saute 100 notices et on le dit
            suite = m[1] + str(int(m[2]) + 100); saut += 1; print("page sautée, reprise à", suite, flush=True); echecs = 0
            if saut > 25: sys.exit(1)
            continue
        if echecs > 6: sys.exit(1)
        time.sleep(8 * echecs); continue
    with open(f, "a") as h:
        for r in x.iter(O + "record"):
            t = lambda k: [e.text.strip() for e in r.iter(D + k) if e.text and e.text.strip()]
            if not t("title"): continue
            an = [int(m[0]) for d in t("date") for m in [re.findall(r"(?:19|20)\d\d", d)] if m]
            h.write(json.dumps({"source": "universite", "depot": hote, "pays": iso3, "id": next((i for i in t("identifier") if i.startswith("http")), None) or r.find(O + "header/" + O + "identifier").text, "titre": " | ".join(t("title")), "annee": min(an) if an else None,
                "langue": (t("language") or [None])[0], "type": (t("type") or [None])[0], "resume": " | ".join(t("description"))[:12000], "sujets": t("subject"), "editeur": (t("publisher") or [None])[0], "lien": next((i for i in t("identifier") if i.startswith("http")), None)}, ensure_ascii=False) + "\n"); n += 1
    s = x.find(".//" + O + "resumptionToken"); suite = s.text if s is not None and s.text else None
    open(etat, "w").write(suite or "FINI")
    if n % 500 < 100: print(n, "sur", s.get("completeListSize") if s is not None else "?", flush=True)
    if not suite: print("fini", n, flush=True); break
    time.sleep(pause)
