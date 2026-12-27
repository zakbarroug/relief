"""Brique 5 : recherche universitaire sur le logement et les quartiers, en plusieurs langues, pays par pays.
Usage : python b5_recherche.py <openalex|hal|openaire> <dossier_sortie> [ISO3 ...]
Sources ouvertes, interrogées par leur interface officielle. Reprend où il s'est arrêté (un fichier par pays)."""
import sys, os, re, json, time, gzip, urllib.request, urllib.parse, urllib.error
from b5_pays import PAYS

SUJET = {
 "en": ["informal settlement", "slum", "squatter settlement", "unplanned settlement", "shantytown", "affordable housing", "low-cost housing", "low-income housing", "social housing",
        "public housing", "mass housing", "housing estate", "housing scheme", "housing project", "housing programme", "housing program", "housing policy", "housing delivery", "urban housing",
        "housing affordability", "residential satisfaction", "slum upgrading", "sites and services", "satellite town", "gated community", "urban resettlement", "residential neighbourhood", "township", "peri-urban settlement", "urban renewal", "housing estates", "housing development"],
 "fr": ["bidonville", "habitat précaire", "quartier précaire", "habitat informel", "quartier informel", "habitat spontané", "quartier spontané", "habitat insalubre", "logement social", "logements sociaux",
        "logement abordable", "politique du logement", "accès au logement", "ville nouvelle", "villes nouvelles", "relogement", "recasement", "déguerpissement", "parcelles assainies", "quartiers périphériques", "restructuration urbaine", "quartier non loti", "promotion immobilière", "quartier", "lotissement", "habitat urbain", "foncier urbain"],
 "pt": ["musseque", "habitação social", "habitação", "assentamentos informais", "bairros informais", "bairro", "realojamento"],
 "es": ["vivienda social", "asentamientos informales", "barrios"],
 "ar": ["السكن الاجتماعي", "الإسكان الاجتماعي", "العشوائيات", "المناطق العشوائية", "السكن العشوائي", "السكن غير اللائق", "الأحياء القصديرية", "البناء الفوضوي", "أزمة السكن", "المدن الجديدة", "الأحياء السكنية", "سياسة الإسكان", "السياسة السكنية"],
 "af": ["informele nedersetting", "lae-koste behuising", "behuising"], "sw": ["makazi duni", "makazi holela", "makazi"], "ha": ["gidaje", "unguwa"],
 "am": ["ኮንዶሚኒየም", "የመኖሪያ ቤት"], "so": ["guryo", "xaafad"], "mg": ["trano"], "de": ["Slumsanierung", "Wohnungsbau", "informelle Siedlung"], "it": ["edilizia residenziale", "quartiere"], "nl": ["krottenwijk", "volkshuisvesting"]}
G = lambda L: "(" + " OR ".join('"%s"' % x if " " in x or "-" in x else x for x in L) + ")"
TOUT = [t for L in SUJET.values() for t in L]

def lire(u, essais=5):
    for k in range(essais):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "recherche-ouverte/1.0"}), timeout=60) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 414): raise SystemExit("%s %s" % (e.code, e.read()[:300]))
            time.sleep(4 * (k + 1))
        except Exception: time.sleep(4 * (k + 1))
    raise RuntimeError("abandon " + u[:200])

def resume(ix):
    if not ix: return ""
    m = sorted((p, w) for w, L in ix.items() for p in L); return " ".join(w for _, w in m)

def openalex(p, iso2, noms):
    base = "https://api.openalex.org/works?"; vus = {}
    for sorte, f in (("local", "title_and_abstract.search:%s,authorships.institutions.country_code:%s" % (G(TOUT), iso2)),
                     ("sujet", "title_and_abstract.search:%s AND %s" % (G(TOUT), G(noms)))):
        n = 1
        while n <= 50:  # sans clé, OpenAlex donne les 10 000 premiers résultats, page par page
            d = lire(base + urllib.parse.urlencode({"filter": f, "per_page": 200, "page": n,
                "select": "id,doi,title,publication_year,language,type,abstract_inverted_index,authorships,primary_location,open_access,cited_by_count,is_retracted"}))
            for r in d["results"]:
                if r["id"] in vus:
                    if vus[r["id"]]["sorte"] != sorte: vus[r["id"]]["sorte"] = "local+sujet"
                    continue
                inst = {(i["display_name"], i.get("country_code")) for a in r["authorships"] for i in a["institutions"]}
                vus[r["id"]] = {"source": "openalex", "pays": p, "sorte": sorte, "id": r["id"], "doi": r["doi"], "titre": r["title"], "annee": r["publication_year"], "langue": r["language"], "type": r["type"],
                    "resume": resume(r["abstract_inverted_index"]), "instituts": sorted(map(list, inst), key=str), "lien": (r["open_access"] or {}).get("oa_url") or r["doi"], "ouvert": (r["open_access"] or {}).get("is_oa"),
                    "revue": (((r["primary_location"] or {}).get("source")) or {}).get("display_name"), "citations": r["cited_by_count"], "retire": r["is_retracted"]}
            if n * 200 >= d["meta"]["count"]: break
            n += 1; time.sleep(.12)
        if d["meta"]["count"] > 10000: print(p, sorte, "TRONQUE", d["meta"]["count"], flush=True)
    return list(vus.values())

def hal(p, iso2, noms):
    vus = {}; pays = "title_t:%s OR abstract_t:%s OR keyword_t:%s" % ((G(noms),) * 3); lots = []
    for lg in ("fr", "en", "pt", "ar"): lots += [SUJET[lg][i:i + 9] for i in range(0, len(SUJET[lg]), 9)]
    for lot in lots:
        cur = "*"
        while True:
            d = lire("https://api.archives-ouvertes.fr/search/?" + urllib.parse.urlencode({"q": "title_t:%s OR abstract_t:%s OR keyword_t:%s" % ((G(lot),) * 3), "fq": pays,
                "rows": 500, "sort": "docid asc", "cursorMark": cur, "fl": "docid,title_s,abstract_s,producedDateY_i,docType_s,uri_s,fileMain_s,language_s,doiId_s,structName_s,structCountry_s,keyword_s,journalTitle_s,authorityInstitution_s"}))
            for r in d["response"]["docs"]:
                vus[r["docid"]] = {"source": "hal", "pays": p, "sorte": "sujet", "id": r.get("uri_s"), "doi": r.get("doiId_s"), "titre": " | ".join(r.get("title_s", [])), "annee": r.get("producedDateY_i"), "langue": (r.get("language_s") or [None])[0],
                    "type": r.get("docType_s"), "resume": " | ".join(r.get("abstract_s", []) + r.get("keyword_s", [])), "instituts": [[x, None] for x in sorted(set(r.get("structName_s", []) + r.get("authorityInstitution_s", [])))][:30],
                    "pays_instituts": sorted(set(r.get("structCountry_s", []))), "lien": r.get("fileMain_s") or r.get("uri_s"), "ouvert": bool(r.get("fileMain_s")), "revue": r.get("journalTitle_s")}
            if d["nextCursorMark"] == cur or len(d["response"]["docs"]) < 500: break
            cur = d["nextCursorMark"]
        time.sleep(.3)
    return list(vus.values())

# OpenAIRE accepte au plus quatre mots de liaison par requête : beaucoup de petites requêtes.
COURT = [["slum", "informal settlement", "squatter settlement", "shantytown"], ["affordable housing", "low-cost housing", "low-income housing", "social housing"], ["housing estate", "public housing", "housing policy", "housing project"],
         ["bidonville", "logement social", "quartiers précaires", "habitat informel"], ["ville nouvelle", "politique du logement", "relogement", "habitat spontané"], ["musseque", "habitação", "assentamentos informais", "bairro"], ["السكن", "الإسكان", "العشوائيات", "الأحياء القصديرية"]]
def openaire(p, iso2, noms):
    vus = {}
    for lot in COURT:
        ar = "ا" in "".join(lot); cible = [x for x in noms if (x[0] > "\u0600" and x[0] < "\u0700") == ar][:2 if ar else 6]
        for nom in cible:
            n = 1
            while n <= 10:
                d = lire("https://api.openaire.eu/graph/v2/researchProducts?" + urllib.parse.urlencode({"search": G(lot) + ' AND "%s"' % nom, "type": "publication", "pageSize": 100, "page": n}))
                R = d.get("results") or []
                for r in R:
                    ins = r.get("instances") or []; dois = [i["value"] for i in (r.get("pids") or []) if i.get("scheme") == "doi"]
                    vus[r["id"]] = {"source": "openaire", "pays": p, "sorte": "sujet", "id": r["id"], "doi": dois[0] if dois else None, "titre": r.get("mainTitle"), "annee": int((r.get("publicationDate") or "0")[:4]) or None,
                        "langue": (r.get("language") or {}).get("code"), "type": (ins[0].get("type") if ins else None), "resume": " | ".join(x for x in (r.get("descriptions") or []) if x), "instituts": [[o.get("legalName"), None] for o in (r.get("organizations") or [])],
                        "pays_instituts": sorted({c.get("code") for c in (r.get("countries") or []) if c.get("code")}), "lien": next((u for i in ins for u in (i.get("urls") or [])), None), "ouvert": (r.get("bestAccessRight") or {}).get("label") == "OPEN",
                        "revue": (r.get("container") or {}).get("name"), "depots": sorted({c.get("value") for c in (r.get("collectedFrom") or []) if c.get("value")})}
                if len(R) < 100: break
                n += 1
            time.sleep(.25)
    return list(vus.values())

if __name__ == "__main__":
    quoi, sortie = sys.argv[1:3]
    for p in (sys.argv[3:] or PAYS):
        f = "%s/%s_%s.jsonl.gz" % (sortie, quoi, p)
        if os.path.exists(f): continue
        iso2, noms = PAYS[p]; t = time.time()
        try: L = globals()[quoi](p, iso2, noms)
        except (RuntimeError, SystemExit) as e: print(p, "ECHEC", str(e)[:300], flush=True); continue
        with gzip.open(f + ".part", "wt") as h:
            for r in L: h.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.replace(f + ".part", f); print(p, len(L), "documents", round(time.time() - t), "s", flush=True)
