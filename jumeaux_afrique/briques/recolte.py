"""Récolteur : télécharge une liste de fichiers, garde la trace de tout. Usage : python recolte.py <liste.jsonl> <dossier> [parallele]

Chaque ligne de la liste : {"url", "fichier", "source", "licence", "secteur", "pays"}.
Le journal (journal.jsonl) note pour chaque fichier : statut, taille, empreinte, date. Un fichier déjà complet n'est pas repris.
"""
import sys, os, json, hashlib, subprocess, datetime, threading
from concurrent.futures import ThreadPoolExecutor
liste, dossier = sys.argv[1:3]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 5
os.makedirs(dossier, exist_ok=True); J = os.path.join(dossier, "journal.jsonl"); verrou = threading.Lock()
faits = {}
if os.path.exists(J):
    for l in open(J): r = json.loads(l); faits[r["fichier"]] = r
def un(x):
    d = os.path.join(dossier, x["fichier"]); a = faits.get(x["fichier"])
    if a and a["statut"] == "ok" and os.path.exists(d) and os.path.getsize(d) == a["octets"]: return "deja"
    os.makedirs(os.path.dirname(d), exist_ok=True); t = d + ".part"
    p = subprocess.run(["curl", "-sSL", "--fail", "--retry", "3", "--retry-delay", "4", "-m", "1500", "-o", t, "-w", "%{http_code}", x["url"]], capture_output=True, text=True)
    r = dict(x, date=datetime.datetime.utcnow().isoformat(timespec="seconds"))
    ok = p.returncode == 0 and os.path.exists(t) and os.path.getsize(t) > 0
    if ok and not x["fichier"].endswith((".html", ".xml")):       # une page d'excuse à la place du fichier n'est pas une donnée
        with open(t, "rb") as f: ok = not f.read(200).lstrip().lower().startswith((b"<!doctype html", b"<html"))
    if ok:
        h = hashlib.sha256()
        with open(t, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
        os.replace(t, d); r |= dict(statut="ok", octets=os.path.getsize(d), sha256=h.hexdigest())
    else:
        if os.path.exists(t): os.remove(t)
        r |= dict(statut="echec", octets=0, erreur=(p.stdout + " " + p.stderr.strip())[-200:])
    with verrou, open(J, "a") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return r["statut"]
X = [json.loads(l) for l in open(liste)]
with ThreadPoolExecutor(n) as e: R = list(e.map(un, X))
print({s: R.count(s) for s in set(R)})
