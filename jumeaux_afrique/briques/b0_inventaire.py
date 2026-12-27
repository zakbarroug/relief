"""Brique 0 : l'inventaire. Compte ce qui a été récolté, par fichier, par secteur et par pays.

Usage : python b0_inventaire.py <journal.jsonl> <dossier_recolte> <sortie.jsonl>
Une donnée = une ligne : un chiffre, un lieu ou une enquête à une date. Les images satellite et les
documents sont comptés à part. Les fichiers identiques (même empreinte) ne sont comptés qu'une fois.
Reprise possible : un fichier déjà compté n'est pas relu.
"""
import sys, os, re, io, json, zipfile, collections, struct, unicodedata
from concurrent.futures import ProcessPoolExecutor, as_completed

PAYS = {  # iso3 : iso2, noms (français, anglais, variantes)
 "DZA": "DZ|algeria|algerie", "AGO": "AO|angola", "BEN": "BJ|benin", "BWA": "BW|botswana", "BFA": "BF|burkina faso", "BDI": "BI|burundi",
 "CMR": "CM|cameroon|cameroun", "CPV": "CV|cape verde|cabo verde|cap vert", "CAF": "CF|central african republic|republique centrafricaine|centrafrique|central africa republic",
 "TCD": "TD|chad|tchad", "COM": "KM|comoros|comores", "COG": "CG|congo|congo rep|republic of the congo|congo republic|congo brazzaville",
 "COD": "CD|democratic republic of the congo|congo dem rep|congo democratic republic|drc|dr congo|democratic republic congo|rdc|republique democratique du congo|congo the democratic republic of the",
 "CIV": "CI|cote d ivoire|ivory coast", "DJI": "DJ|djibouti", "EGY": "EG|egypt|egypte|egypt arab rep", "GNQ": "GQ|equatorial guinea|guinee equatoriale",
 "ERI": "ER|eritrea|erythree", "SWZ": "SZ|eswatini|swaziland|kingdom of eswatini", "ETH": "ET|ethiopia|ethiopie", "GAB": "GA|gabon", "GMB": "GM|gambia|gambie|gambia the|the gambia",
 "GHA": "GH|ghana", "GIN": "GN|guinea|guinee", "GNB": "GW|guinea bissau|guinee bissau", "KEN": "KE|kenya", "LSO": "LS|lesotho", "LBR": "LR|liberia",
 "LBY": "LY|libya|libye", "MDG": "MG|madagascar", "MWI": "MW|malawi", "MLI": "ML|mali", "MRT": "MR|mauritania|mauritanie", "MUS": "MU|mauritius|maurice|ile maurice",
 "MAR": "MA|morocco|maroc", "MOZ": "MZ|mozambique", "NAM": "NA|namibia|namibie", "NER": "NE|niger", "NGA": "NG|nigeria", "RWA": "RW|rwanda",
 "STP": "ST|sao tome and principe|sao tome et principe|sao tome principe", "SEN": "SN|senegal", "SYC": "SC|seychelles", "SLE": "SL|sierra leone", "SOM": "SO|somalia|somalie",
 "ZAF": "ZA|south africa|afrique du sud", "SSD": "SS|south sudan|soudan du sud", "SDN": "SD|sudan|soudan", "TZA": "TZ|tanzania|tanzanie|united republic of tanzania|tanzania united republic of",
 "TGO": "TG|togo", "TUN": "TN|tunisia|tunisie", "UGA": "UG|uganda|ouganda", "ZMB": "ZM|zambia|zambie", "ZWE": "ZW|zimbabwe"}
def net(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", s).strip()
NOM, ISO2 = {}, {}
for i, v in PAYS.items():
    a, *n = v.split("|"); ISO2[a] = i; NOM[i.lower()] = i
    for x in n: NOM[x] = i
LONGS = sorted((n for n in NOM if len(n) > 3), key=len, reverse=True)
def pays_du_titre(t):
    t, r = f" {net(t)} ".replace(" papua new guinea ", " | "), set()
    for n in LONGS:
        if f" {n} " in t: r.add(NOM[n]); t = t.replace(f" {n} ", " | ")
    return r

INUTILE = re.compile(r"metadata|metadonn|dictionar|readme|codebook|indicatorlist|_hxl\.|license|us_counties|dataset-notes", re.I)
DOCS, IMAGES = {".txt", ".pdf", ".docx", ".doc", ".pptx", ".rtf", ".md"}, {".tif", ".tiff", ".img"}

def compte(df, seul):
    """Compte les lignes, par pays si une colonne le dit."""
    n = df.height
    if n and seul: return {seul: n}
    ech = df.head(3000)
    best = None
    for c in df.columns[:60]:
        v = [x for x in ech[c].to_list() if x not in (None, "")]
        if len(v) < max(1, .5 * ech.height): continue
        pays = re.search(r"iso|country|pays|adm0|admin0", str(c), re.I)
        ok = sum(1 for x in v if net(x) in NOM or (pays and str(x) in ISO2)) / len(v)
        if pays and ok >= .03 or ok >= .9:
            if best is None or ok > best[0]: best = (ok, c)
    if not best: return {"?": n}
    r = collections.Counter()
    for val, k in df[best[1]].value_counts().iter_rows():
        p = NOM.get(net(val)) or ISO2.get(str(val)) if val is not None else None
        if p: r[p] += k                       # les pays hors d'Afrique ne sont pas comptés
    return dict(r)

def table(o, ext, seul):
    import polars as pl
    if ext in (".csv", ".tsv"):
        tete = o[:4000] if isinstance(o, bytes) else open(o, "rb").read(4000)
        l1 = tete.split(b"\n")[0]; sep = max((b",", b";", b"\t", b"|"), key=l1.count).decode()
        df = pl.read_csv(o, separator=sep, infer_schema=False, ignore_errors=True, truncate_ragged_lines=True, encoding="utf8-lossy", quote_char='"')
        if df.height and str(df.row(0)[0] or "").startswith("#"): df = df.slice(1)   # ligne de balises HXL
        return compte(df, seul)
    from python_calamine import CalamineWorkbook
    r = collections.Counter(); wb = CalamineWorkbook.from_filelike(io.BytesIO(o)) if isinstance(o, bytes) else CalamineWorkbook.from_path(o)
    for f in wb.sheet_names:
        if INUTILE.search(f): continue
        L = [x for x in wb.get_sheet_by_name(f).to_python() if sum(1 for y in x if y != "") >= 2]
        if len(L) < 2: continue
        df = pl.DataFrame({f"{i}_{str(h)[:30]}": [str(x[i]) if i < len(x) else "" for x in L[1:]] for i, h in enumerate(L[0])})
        for k, v in compte(df, seul).items(): r[k] += v
    return dict(r)

def un(rec, base):
    f = os.path.join(base, rec["fichier"]); out = dict(fichier=rec["fichier"], secteur=rec["secteur"], lignes={}, images=0, documents=0, erreurs=[])
    P = {NOM.get(net(p)) for p in rec.get("pays") or []} - {None}
    if rec["secteur"] == "maroc": P = {"MAR"}
    if len(P) != 1:
        t = pays_du_titre(str(rec.get("titre")) + " " + str(rec.get("res")))
        if len(t) == 1 and len(P) == 0: P = t
    if len(P) != 1:                             # le pays est parfois écrit dans le nom du fichier : lby_relative_wealth_index.csv
        t = {x for x in re.split(r"[_\-.]", os.path.basename(f).lower()) if x.upper() in PAYS}
        if len(t) == 1: P = {t.pop().upper()}
    seul = next(iter(P)) if len(P) == 1 else None
    out["pays"] = sorted(P); r = collections.Counter()
    def traite(nom, ouvre, taille, prof=0):
        ext = os.path.splitext(nom)[1].lower()
        if INUTILE.search(os.path.basename(nom)) or "__MACOSX" in nom: return
        try:
            if ext in DOCS: out["documents"] += 1
            elif ext in IMAGES: out["images"] += 1
            elif ext in (".csv", ".tsv", ".xlsx", ".xls", ".xlsm"):
                for k, v in table(ouvre(True), ext, seul).items(): r[k] += v
            elif ext == ".dbf":
                h = ouvre(False).read(32); r[seul or "?"] += struct.unpack("<I", h[4:8])[0]
            elif ext in (".geojson", ".json"):
                n, reste, fl = 0, b"", ouvre(False)
                while b := fl.read(1 << 22):
                    b = reste + b; n += len(re.findall(rb'"type"\s*:\s*"Feature"', b)); reste = b[-40:] if len(b) > 40 else b""
                r[seul or "?"] += n
            elif ext == ".gpkg" and not prof:
                import pyogrio
                for c, _ in pyogrio.list_layers(f): r[seul or "?"] += max(0, pyogrio.read_info(f, layer=c)["features"])
            elif ext == ".zip" and prof < 2:
                z = zipfile.ZipFile(f if not prof else io.BytesIO(ouvre(True)))
                for i in z.infolist():
                    if i.is_dir(): continue
                    traite(i.filename, lambda tout, i=i, z=z: z.read(i) if tout else z.open(i), i.file_size, prof + 1)
        except Exception as e: out["erreurs"].append(f"{nom[-60:]} : {type(e).__name__} {str(e)[:80]}")
    traite(f, lambda tout: f if tout else open(f, "rb"), rec["octets"])
    out["lignes"] = dict(r); return out

if __name__ == "__main__":
    J, BASE, SORTIE = sys.argv[1:4]
    d, vus = {}, set()
    for l in open(J):
        r = json.loads(l)
        if r["statut"] == "ok" and r["fichier"].split("/")[1].find("dhs-") != 0: d[r["fichier"]] = r   # DHS : compté sans doublons par la brique 2
    faits = {json.loads(l)["fichier"] for l in open(SORTIE)} if os.path.exists(SORTIE) else set()
    F = []
    for r in d.values():
        if r.get("sha256") in vus: continue
        vus.add(r.get("sha256"))
        if r["fichier"] not in faits and os.path.exists(os.path.join(BASE, r["fichier"])): F.append(r)
    F.sort(key=lambda r: r["octets"])
    with ProcessPoolExecutor(3) as e, open(SORTIE, "a") as h:
        for i, t in enumerate(as_completed([e.submit(un, r, BASE) for r in F])):
            try: h.write(json.dumps(t.result(), ensure_ascii=False) + "\n"); h.flush()
            except Exception as x: print("perdu :", type(x).__name__, x, flush=True)
    print("compté", len(F), "fichiers")
