"""Brique 5 : réunir les documents des trois catalogues, sans doublon, et dire de quoi ils parlent.
Usage : python b5_documents.py <dossier_brut> <sortie.parquet>"""
import sys, re, json, glob, gzip, unicodedata, collections, pandas as pd
from b5_pays import PAYS
from b5_recherche import SUJET
DIA = re.compile("[\u0300-\u036f]+"); PON = re.compile(r"[^\w]+")
def plat(x):
    if not x.isascii(): x = DIA.sub("", unicodedata.normalize("NFD", x))
    return PON.sub(" ", x.lower()).strip()
ISO = {v[0]: k for k, v in PAYS.items()}
AMB = {"praia", "guinea", "niger", "chad", "mali", "kano", "tete", "jos"}
NOMS = {p: [" " + plat(n) + " " for n in v[1]] for p, v in PAYS.items()}
# Noms de villes qui sont aussi des mots ou des lieux ailleurs : ne comptent que si le pays est cité à côté
AMB = {plat(x) for x in "Tema|Fez|Beira|Goma|Tete|Pemba|Adama|Huye|Jos|Mahé|Oran|Maun|Kayes|Minna|Buea|Gulu|Mbale|Kindia|Labé|Toliara|Abuja Brasil|Cape Coast|Matola|Manzini|Livingstone Zambia|Musanze|Giza|Alexandria|Tripoli|Benin City|Gondar|Dessie|Sousse|Rabat|Agadez|Kano|Enugu|Jinja|Balbala|Epworth|Abomey|Victoria|Kara Togo|Mansoura|Chad|Western Cape|Eastern Cape|Ngozi|Gitega|Kenema|Makeni|سوسة|باتنة|تونس|Mali|RDC|Tunis".split("|")} - {plat(x) for x in "Tunis|تونس|Kano|Enugu|Rabat|Balbala|Benin City|Mali|Chad|RDC|Agadez|Western Cape|Eastern Cape|Epworth|Abomey".split("|")}
SUR = {p: [n for n in L if n.strip() not in AMB] for p, L in NOMS.items()}
BRESIL = [" brasil", " brazil", " fortaleza ", " sao paulo ", " rio de janeiro ", " bahia ", " porto alegre ", " minas gerais ", " parana ", " recife ", " florianopolis ", " belo horizonte ", " curitiba "]
LOG = [" " + plat(t) for L in SUJET.values() for t in L if plat(t) not in ("township", "quartier", "bairro", "barrios", "trano", "quartiere", "makazi", "unguwa", "xaafad", "lotissement")]
PROG = [" " + plat(x) for x in """affordable housing|low cost housing|low income housing|social housing|public housing|mass housing|housing scheme|housing project|housing program|housing deliver|housing estate|housing development|slum upgrading|sites and services|rdp hous|condominium|logement soci|logements soci|logement abordable|logements abordables|logement economique|logements economiques|politique du logement|ville nouvelle|villes nouvelles|relogement|recasement|parcelles assainies|habitacao social|realojamento|centralidade|السكن الاجتماعي|الإسكان الاجتماعي|المدن الجديدة|إعادة الإسكان|سياسة الإسكان|السياسة السكنية|lae koste behuising|gidaje|ኮንዶሚኒየም""".split("|")]
SUITE = [" " + plat(x) for x in """resident |residents |household|beneficiar|occupant|satisfaction|impact|effect|outcome|livelihood|relocat|resettle|displace|segregation|menage|habitants|beneficiaire|effets |trajectoire|appropriation|transformation|moradores|efeitos|أثر|تأثير|رضا|سكان""".split("|")]
def a(s, L): return any(x in s for x in L)
D = {}; parcle = {}; lus = collections.Counter()
for f in sorted(glob.glob(sys.argv[1] + "/*.jsonl.gz")):
    for l in gzip.open(f, "rt"):
        r = json.loads(l); lus[r["source"]] += 1
        if not r["titre"] or r.get("retire"): continue
        r["titre"] = re.sub(r"<[^>]+>", " ", r["titre"]); r["resume"] = re.sub(r"<[^>]+>", " ", r["resume"] or "")[:12000]
        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", (r["doi"] or "").lower()) or None; tt = plat(r["titre"].split(" | ")[0]); t = tt if len(tt) > 25 else tt + str(r["annee"])
        c = parcle.get(("d", doi)) if doi else None
        if c is None: c = parcle.get(("t", t))
        if c is None: c = len(D); D[c] = {"titre": r["titre"], "resume": "", "annee": r["annee"], "langue": None, "type": r["type"], "doi": doi, "lien": r["lien"], "ouvert": False, "revue": r.get("revue"), "sources": set(), "pays_req": set(), "local": set(), "instituts": set(), "id": r["id"]}
        if doi: parcle[("d", doi)] = c
        parcle[("t", t)] = c; d = D[c]
        if len(r["resume"]) > len(d["resume"]): d["resume"] = r["resume"]
        d["sources"].add(r["source"]); d["pays_req"].add(r["pays"]); d["ouvert"] |= bool(r["ouvert"]); d["langue"] = d["langue"] or r["langue"]; d["lien"] = d["lien"] or r["lien"]
        for n, cc in r["instituts"]:
            if n: d["instituts"].add(n)
            if cc in ISO: d["local"].add(ISO[cc])
        for cc in r.get("pays_instituts") or []:
            if cc.upper() in ISO: d["local"].add(ISO[cc.upper()])
HAB = [" " + plat(x) for x in """quartier|bidonville|logement|habitat|urbain|urbanis|lotissement|housing|slum|informal settlement|township|neighbourhood|neighborhood|squatter|residential|dwelling|urban |peri urban|سكن|إسكان|حي |أحياء|عمران|حضري|مدينة|behuising|nedersetting""".split("|")]
for f in sorted(glob.glob(sys.argv[1] + "/../univ/*.jsonl")):
    for l in open(f):
        r = json.loads(l); lus["universites"] += 1; s = " " + plat(r["titre"] + " . " + r["resume"] + " . " + " . ".join(r["sujets"])) + " "
        if not a(s, HAB) or not r["titre"]: continue
        tt = plat(r["titre"].split(" | ")[0]); t = tt if len(tt) > 25 else tt + str(r["annee"]); c = parcle.get(("t", t))
        if c is None: c = len(D); parcle[("t", t)] = c; D[c] = {"titre": r["titre"], "resume": "", "annee": r["annee"], "langue": r["langue"], "type": r["type"], "doi": None, "lien": r["lien"], "ouvert": True, "revue": None, "sources": set(), "pays_req": set(), "local": set(), "instituts": set(), "id": r["id"]}
        d = D[c]; d["sources"].add("universites"); d["depot"] = r["depot"]
        if len(r["resume"]) > len(d["resume"]): d["resume"] = r["resume"]
        if r["editeur"]: d["instituts"].add(r["editeur"])
        if r["pays"] != "-": d["local"].add(r["pays"]); d["depot_pays"] = r["pays"]
L3 = {"eng": "en", "fra/fre": "fr", "fre": "fr", "fra": "fr", "por": "pt", "ara": "ar", "spa": "es", "afr": "af", "ita": "it", "deu/ger": "de", "dut/nld": "nl", "nld": "nl", "und": None, "UNKNOWN": None}
out = []
for c, d in D.items():
    s = " " + plat(d["titre"] + " . " + d["resume"]) + " "; ti = " " + plat(d["titre"]) + " "
    s2 = s.replace("republic of guinea", " "); cites = [p for p, m in SUR.items() if a(s2, m)]
    if a(s2, BRESIL) and len(cites) == 1 and not a(ti, SUR[cites[0]]): continue   # Brésil qui cite l'Afrique en passant
    tit = [p for p in cites if a(ti, SUR[p])]
    pays = tit or (cites if len(cites) <= 3 else [])          # au-delà de trois pays : comparaison générale, non attribuée
    if not cites and d.get("depot_pays"): pays = [d["depot_pays"]]   # thèse d'une université locale sans autre pays cité
    out.append({"cle": c, **{k: d[k] for k in ("titre", "resume", "annee", "type", "doi", "lien", "ouvert", "revue", "id")}, "langue": L3.get(d["langue"], d["langue"]), "sources": sorted(d["sources"]), "depot": d.get("depot"), "pays": pays, "pays_cites": cites, "local": sorted(d["local"]),
        "instituts": sorted(d["instituts"])[:40], "logement": a(s, LOG), "programme": a(s, PROG), "suite": a(s, PROG) and a(s, SUITE), "these": bool(re.search(r"thes|diss|TH[EÈ]SE|HDR|MEM", str(d["type"]), re.I))})
o = pd.DataFrame(out); o.to_parquet(sys.argv[2])
print("lus", dict(lus), "| uniques", len(o), "| logement", o.logement.sum(), "| attribués à un pays", (o.logement & (o.pays.map(len) > 0)).sum(), "| programmes", (o.programme & (o.pays.map(len) > 0)).sum(), "| thèses", o[o.logement].these.sum())
