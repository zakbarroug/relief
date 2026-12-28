"""Brique 13 : le dossier unique. Range tout ce qui est compté dans un seul dossier, une table par source, classée par secteur, avec un index.
Usage : PYTHONPATH=<pyogrio, shapely> python3 b13_dossier.py <dossier de travail> <sortie> lire k/n     lit les fichiers d'origine comptés par b0_comptes.py (inv/fichiers_comptes.csv), une partie k sur n
        … b13_dossier.py <dossier de travail> <sortie> ranger k/n     réunit par source, puis « tables » ajoute les tables de base/, et « controle » vérifie et réunit l'index
Règles : seulement les lignes d'Afrique ; aucune colonne de téléphone, courriel ou nom de contact ; contours simplifiés à environ 10 m ; aucun fichier au-dessus de 90 Mo."""
import sys, os, re, io, csv, json, gzip, glob, zipfile, shutil, tempfile, hashlib, unicodedata, warnings, collections
import numpy as np, polars as pl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from b0_inventaire import NOM, ISO2, INUTILE, net, pays_du_titre, PAYS
warnings.filterwarnings("ignore"); S, OUT, MODE = sys.argv[1:4]; P = S + "/essai13/"; os.makedirs(P, exist_ok=True)
PRIVE = re.compile(r"phone|^tel$|^tel[_ ]|t[ée]l[ée]phone|mobile_?n|e-?mail|^contact|contact_|whatsapp|respond[ea]nt|enumerator|interviewer|officer.?in|submitter", re.I)
slug = lambda x: re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower()).strip("_")
def noms(L):   # noms de colonnes propres et uniques
    v, o = collections.Counter(), []
    for i, h in enumerate(L): h = str(h).strip().strip('"\ufeff')[:80] or f"colonne_{i + 1}"; v[h.lower()] += 1; o.append(h if v[h.lower()] == 1 else f"{h}__{v[h.lower()]}")
    return o
def pays_colonne(df, seul):   # même règle que le comptage de la brique 0
    if seul: return df.with_columns(pl.lit(seul).alias("iso3_relief"))
    best = None; ech = df.head(3000)
    for c in df.columns[:60]:
        v = [x for x in ech[c].to_list() if x not in (None, "")]
        if len(v) < max(1, .5 * ech.height): continue
        p = re.search(r"iso|country|pays|adm0|admin0", str(c), re.I); ok = sum(1 for x in v if net(x) in NOM or (p and str(x) in ISO2)) / len(v)
        if (p and ok >= .03 or ok >= .9) and (best is None or ok > best[0]): best = (ok, c)
    if not best: return None
    m = {v: NOM.get(net(v)) or ISO2.get(str(v)) for v in df[best[1]].unique().to_list() if v is not None}
    return df.with_columns(pl.col(best[1]).replace_strict(m, default=None, return_dtype=pl.String).alias("iso3_relief")).filter(pl.col("iso3_relief").is_not_null())
def formes(p, couche=None):   # shapefile, dbf, geojson ou gpkg : attributs, centre, contour simplifié
    import pyogrio, shapely, pyproj
    m, _, w, v = pyogrio.raw.read(p, layer=couche); d = {n: [None if x is None or x != x else str(x) for x in a.tolist()] for n, a in zip(noms(m["fields"]), v)}; n = len(v[0]) if len(v) else (len(w) if w is not None else 0)
    if w is not None and n:
        g = shapely.from_wkb(w, on_invalid="ignore"); t = shapely.get_type_id(g); crs = m.get("crs")
        if crs and "4326" not in crs:
            try: T = pyproj.Transformer.from_crs(crs, 4326, always_xy=True); g = shapely.transform(g, lambda a: np.c_[T.transform(a[:, 0], a[:, 1])])
            except Exception: pass
        c = shapely.centroid(g); d["lon_centre"], d["lat_centre"] = (np.round(f(c), 6).tolist() for f in (shapely.get_x, shapely.get_y))
        if not np.isin(t, [0, -1]).all(): d["contour_wkb"] = [None if x is None else x for x in shapely.to_wkb(shapely.simplify(shapely.set_precision(g, 1e-6, mode="pointwise"), 1e-4), output_dimension=2).tolist()]
    return pl.DataFrame(d, strict=False, schema_overrides={k: pl.String for k in d if k not in ("lon_centre", "lat_centre", "contour_wkb")}) if d else pl.DataFrame({"objet": [str(i) for i in range(n)]})
def lire(f, seul):
    O = []
    def traite(nom, src, prof=0):          # src : chemin, ou octets si on est dans un zip
        ext = os.path.splitext(nom)[1].lower()
        if INUTILE.search(os.path.basename(nom)) or "__MACOSX" in nom: return
        if ext in (".csv", ".tsv"):
            tete = src[:4000] if isinstance(src, bytes) else open(src, "rb").read(4000); sep = max((b",", b";", b"\t", b"|"), key=tete.split(b"\n")[0].count).decode()
            df = pl.read_csv(src, separator=sep, infer_schema=False, ignore_errors=True, truncate_ragged_lines=True, encoding="utf8-lossy", quote_char='"')
            if df.height and str(df.row(0)[0] or "").startswith("#"): df = df.slice(1)
            df.columns = noms([re.sub(r"_duplicated_\d+$", "", c) for c in df.columns]); O.append((nom, df))
        elif ext in (".xlsx", ".xls", ".xlsm"):
            from python_calamine import CalamineWorkbook as W; w = W.from_filelike(io.BytesIO(src)) if isinstance(src, bytes) else W.from_path(src)
            for s in w.sheet_names:
                if INUTILE.search(s): continue
                L = [x for x in w.get_sheet_by_name(s).to_python() if sum(1 for y in x if y != "") >= 2]
                if len(L) > 1: h = noms(L[0]); O.append((f"{nom}#{s}", pl.DataFrame({c: [None if i >= len(x) or x[i] == "" else str(x[i]) for x in L[1:]] for i, c in enumerate(h)}, schema={c: pl.String for c in h})))
        elif ext == ".zip" and prof < 2:
            z = zipfile.ZipFile(src if isinstance(src, str) else io.BytesIO(src)); t = tempfile.mkdtemp(dir=P)
            for i in z.infolist():
                e = os.path.splitext(i.filename)[1].lower()
                if i.is_dir() or "__MACOSX" in i.filename: continue
                if e in (".dbf", ".geojson", ".json"):
                    if INUTILE.search(os.path.basename(i.filename)): continue
                    b = os.path.splitext(i.filename)[0]; base = hashlib.md5(b.encode()).hexdigest()[:12]
                    for j in z.infolist():
                        q, x = os.path.splitext(j.filename)
                        if q == b and x.lower() in ((".dbf", ".shp", ".shx", ".prj", ".cpg") if e == ".dbf" else (e,)): open(f"{t}/{base}{x.lower()}", "wb").write(z.read(j))
                    p = f"{t}/{base}" + (".shp" if e == ".dbf" and os.path.exists(f"{t}/{base}.shp") and os.path.exists(f"{t}/{base}.shx") else e)
                    if e != ".dbf" and b'"Feature"' not in open(p, "rb").read(1 << 16): continue
                    O.append((i.filename, formes(p)))
                elif e in (".csv", ".tsv", ".xlsx", ".xls", ".xlsm", ".zip"): traite(i.filename, z.read(i), prof + 1)
            shutil.rmtree(t)
        elif ext in (".geojson", ".json", ".dbf") and isinstance(src, str): O.append((nom, formes(src)))
        elif ext == ".gpkg" and isinstance(src, str):
            import pyogrio
            for c, _ in pyogrio.list_layers(src): O.append((f"{nom}#{c}", formes(src, c)))
    traite(f, f); R = []
    for nom, df in O:
        if not df.height: continue
        x = pays_colonne(df, seul)
        if x is None or not x.height: continue
        x = x.drop([c for c in x.columns if PRIVE.search(c)]); x = x.select([c for c in x.columns if x[c].null_count() < x.height or c == "iso3_relief"]); R.append((nom, x))
    return R
if MODE == "lire":
    a, b = map(int, sys.argv[4].split("/")); J = {}
    for l in open(S + "/recolte/journal.jsonl") if os.path.exists(S + "/recolte/journal.jsonl") else open(S + "/recolte/f/journal.jsonl"):
        r = json.loads(l)
        if r["statut"] == "ok": J[r["fichier"]] = r
    F = sorted(csv.DictReader(open(S + "/inv/fichiers_comptes.csv")), key=lambda r: -os.path.getsize(S + "/recolte/f/" + r["fichier"]))
    for r in F[a::b]:
        k = hashlib.md5(r["fichier"].encode()).hexdigest()[:16]
        if os.path.exists(P + k + ".json"): continue
        p = r["pays"].split(); seul = p[0] if len(p) == 1 else None
        try: R = lire(S + "/recolte/f/" + r["fichier"], seul); err = ""
        except Exception as e: R, err = [], f"{type(e).__name__} {str(e)[:120]}"
        for i, (nom, x) in enumerate(R): x.write_parquet(f"{P}{k}_{i}.parquet", compression="zstd")
        n = sum(x.height for _, x in R); json.dump(dict(r, cle=k, tables=[nom.split("/recolte/f/")[-1] for nom, _ in R], lues=n, erreur=err, titre=(J.get(r["fichier"]) or {}).get("titre")), open(P + k + ".json", "w"), ensure_ascii=False)
        if n != int(r["lignes"]) or err: print("ÉCART", r["source"][:22], r["fichier"][-70:], "compté", r["lignes"], "lu", n, err, flush=True)
    print("FIN", a, b, flush=True); sys.exit()
# ---------------------------------------------------------------- îlots : un îlot par ligne (Million Neighborhoods Africa), mêmes règles que la brique 3
if MODE == "ilots":
    import pandas as pd, pyarrow.parquet as pq; from scipy.spatial import cKDTree
    lit = lambda i, c: pq.read_table(f"{S}/mna/part{i}.parquet", columns=c).to_pandas()
    d = pd.concat([lit(0, ["block_geohash", "country_code"]), lit(1, ["block_area_m2", "building_area_m2", "building_count"]), lit(2, ["k_complexity"]), lit(3, ["worldpop_population_un"]), lit(4, ["nearest_external_street_meters"]), lit(5, ["agglosname", "class_urban_nonurban"])], axis=1)
    d = d[d.building_count > 0].reset_index(drop=True); A = np.full(128, 255, np.uint8); A[[ord(x) for x in "0123456789bcdefghjkmnpqrstuvwxyz"]] = np.arange(32)
    g = A[np.frombuffer("".join(d.block_geohash.str[:10]).encode(), np.uint8).reshape(-1, 10)]; b = ((g[:, :, None] >> np.array([4, 3, 2, 1, 0])) & 1).reshape(len(g), 50); p = 2.0 ** -np.arange(1, 26)
    d["lat"] = -180 + 360 * (b[:, 0::2] @ p + 2.0 ** -26); d["lon"] = -90 + 180 * (b[:, 1::2] @ p + 2.0 ** -26); del g, b
    xyz = lambda la, lo: np.c_[np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.cos(np.radians(la)) * np.sin(np.radians(lo)), np.sin(np.radians(la))] * 6371
    c = pd.read_parquet(S + "/base/cellules.parquet", columns=["lat", "lon"]); q, _ = cKDTree(xyz(c.lat, c.lon)).query(xyz(d.lat, d.lon), workers=3, distance_upper_bound=1); d = d[q < 1]
    o = pl.DataFrame({"iso3": d.country_code.tolist(), "lon": d.lon.round(5).values, "lat": d.lat.round(5).values, "surface_m2": d.block_area_m2.round().astype("int64").values, "bati_m2": d.building_area_m2.round().astype("int64").values, "batiments": d.building_count.astype("int32").values,
                      "k_acces_rue": d.k_complexity.astype("float32").values, "habitants_worldpop": d.worldpop_population_un.round(1).astype("float32").values, "rue_la_plus_proche_m": d.nearest_external_street_meters.round().astype("float32").values, "milieu": d.class_urban_nonurban.astype(str).tolist(), "agglomeration": [None if x != x else x for x in d.agglosname.astype(object)]})
    o.sort(["iso3", "lat", "lon"]).write_parquet(P + "ilots_detail.pq", compression="zstd", compression_level=12); print("îlots", o.height, os.path.getsize(P + "ilots_detail.pq") / 1e6); sys.exit()
# ---------------------------------------------------------------- ranger
import pandas as pd
DOS = {"Bâti et quartiers": "01_bati_et_quartiers", "Économie et emploi": "02_economie_et_emploi", "Logement et habitat précaire": "03_logement", "Prix": "04_prix", "Habitants": "05_habitants_et_recensements", "Conditions de vie": "06_conditions_de_vie",
       "École": "07_ecole", "Réseaux : eau, électricité, routes": "08_eau_electricite_routes", "Commerces et services": "09_commerces_et_services", "Pauvreté et richesse": "10_pauvrete_et_richesse", "Santé": "11_sante", "Risques": "12_risques", "aide": "13_programmes_et_projets", "textes": "14_recherches_et_rapports"}
PAR_FICHIER = {"jeux de recherche (Zenodo)", "energydata.info", "autres fichiers HDX", "data.gov.ma", "limites administratives"}
COND = {"indicateurs Banque mondiale": "CC BY 4.0", "UNESCO": "CC BY-IGO", "prix sur les marchés (PAM)": "CC BY-IGO", "prix sur les marchés, temps réel": "CC BY 4.0", "points d'eau WPDx": "CC BY 4.0", "limites administratives": "selon le pays, souvent CC BY-IGO", "routes": "domaine public", "ONU-Habitat": "à citer, voir HDX", "pauvreté multidimensionnelle": "voir HDX",
        "jeux de recherche (Zenodo)": "selon le jeu, voir la page Zenodo (numéro dans la colonne fichier_source)", "energydata.info": "selon le jeu, souvent CC BY 4.0", "autres fichiers HDX": "selon le jeu, voir HDX", "data.gov.ma": "ODbL (données publiques du Maroc)"}
I = []; MAX = 90e6
def nombres(d):   # texte -> nombre quand toute la colonne en est un ; les codes qui commencent par 0 restent du texte
    o = []; gros = d.height > 1e6 and len(d.columns) > 40                                                     # très grande table de notes centrées : 3 décimales suffisent
    for c in d.columns:
        s = d[c]
        if s.dtype != pl.String or c in ("iso3_relief", "fichier_source"): continue
        v = s.str.strip_chars(); v = pl.select(pl.when(v == "").then(None).otherwise(v)).to_series(); n = v.len() - v.null_count()
        if not n or v.str.contains(r"^[-+]?0\d").any(): continue
        x = v.cast(pl.Float64, strict=False)
        if x.len() - x.null_count() == n and x.is_finite().fill_null(True).all():
            if x.abs().max() < 2 ** 53 and (x == x.round(0)).fill_null(True).all(): x = x.cast(pl.Int64)
            elif gros and c not in ("latitude", "longitude"): x = x.round(3).cast(pl.Float32)
            o.append(x.alias(c))
    return d.with_columns(o) if o else d
MAIL, TEL = r"[\w.+-]+@[\w-]+(\.[\w-]+)+", r"(\+|\b00)(2[0-9]{2}|20|27)[ .-]?[0-9]([ .-]?[0-9]){6,}"
def sans_contact(d):   # efface les courriels partout, et les numéros de téléphone écrits dans un nom ou une adresse
    T = [c for c, t in d.schema.items() if t == pl.String]; e = [pl.col(c).str.replace_all(MAIL, "").alias(c) if not re.match(r"nom|name|operator|addr|adresse|physical|description|titre", c, re.I) else pl.col(c).str.replace_all(MAIL, "").str.replace_all(TEL, "").alias(c) for c in T]
    return d.with_columns(e) if e else d
def ecrire(d, dossier, nom, source, comptees, echelle="", cond="", note="", contenu=""):
    d = sans_contact(d)
    q = f"{OUT}/donnees/{dossier}"; os.makedirs(q, exist_ok=True); p = f"{q}/{nom}.parquet"; d.write_parquet(p, compression="zstd", compression_level=12); t = os.path.getsize(p); F = [p]
    if t > MAX:
        k = int(t // (MAX * .8)) + 1; os.remove(p); F = []; h = d.height // k + 1
        for i in range(k): F.append(f"{q}/{nom}_partie{i + 1}.parquet"); d.slice(i * h, h).write_parquet(F[-1], compression="zstd", compression_level=12)
    c = next((x for x in ("iso3", "iso3_relief", "ISO3", "country", "pays", "Country ISO3") if x in d.columns), None); pa = sorted({ISO2.get(str(x)) or (x if x in PAYS else None) or NOM.get(net(x)) for x in (d[c].explode() if isinstance(d.schema[c], pl.List) else d[c]).drop_nulls().unique().to_list()} - {None}) if c else []
    a = next((x for x in d.columns if re.fullmatch(r"annee|ann[ée]e|year|surveyyear|yr", x, re.I)), None); an = pd.to_numeric(d[a].cast(pl.String).to_pandas(), errors="coerce").dropna() if a else []; an = an[(an > 1900) & (an < 2101)] if len(an) else an
    for f in F: assert os.path.getsize(f) < 100e6, f
    I.append(dict(dossier=dossier, table=nom, contenu=contenu or source, source=source, lignes=d.height, lignes_comptees=comptees, pays=len(pa) or "", codes_pays=" ".join(pa) if 0 < len(pa) < 12 else "", de=int(min(an)) if len(an) else "", a=int(max(an)) if len(an) else "", echelle=echelle, fichiers=len(F), taille_mo=round(sum(map(os.path.getsize, F)) / 1e6, 2), colonnes=", ".join(d.columns)[:600], conditions=cond, note=note))
if MODE == "ranger":
    META = {}                                                                # titre, licence et numéro de chaque fichier, tels que notés à la récolte
    for l in open(S + "/recolte/f/journal.jsonl"):
        m = json.loads(l); META[m["fichier"]] = m
    CLAIR = {"UNESCO": "Indicateurs de l'UNESCO sur l'école, par pays", "ONU-Habitat": "Indicateurs ONU-Habitat : habitat précaire, ville, transport, eau", "routes": "Routes du Nigeria, tronçon par tronçon, avec contour", "langues": "Langues parlées par région", "indicateurs Banque mondiale": "Grands indicateurs de la Banque mondiale, par pays et par année", "centres de santé": "Centres de santé, avec position (OpenStreetMap et autres)", "conflits localisés": "Conflits localisés (UCDP)"}
    def droits(L, d):   # licences notées à la récolte ; sinon la règle générale
        v = list(dict.fromkeys(str(META.get(t[0]["fichier"], {}).get("licence") or "").strip() for t in L)); v = [x for x in v if x and x != "None"]; return " ; ".join(v[:4]) + (" ; …" if len(v) > 4 else "") if v else d
    ka, kb = map(int, sys.argv[4].split("/")); G = collections.defaultdict(list); PRIVE2 = re.compile(PRIVE.pattern + r"|changeset_user|osm_user|^user$|^uid$|directeur|directrice|g[ée]rant|propri[ée]taire|^fax|_fax|^gsm|pr[ée]nom|chair(man|person)|هاتف|رئيس|البريد|المسؤول|المدير(?!ي)", re.I)
    dedans = lambda r, nom: r["fichier"] + ("" if re.sub(r"\W", "", nom) == re.sub(r"\W", "", r["fichier"]) else " > " + re.sub(r"(?<![.])(csv|dbf|geojson|xlsx|xls|gpkg|json)(#|$)", r".\1\2", nom.split("/")[-1] if "#" not in nom else nom.split("#")[-1]))
    for j in sorted(glob.glob(P + "*.json")):
        r = json.load(open(j))
        for i, nom in enumerate(r["tables"]): G[r["secteur"], r["source"], r["niveau"]].append((r, nom, f"{P}{r['cle']}_{i}.parquet"))
    for (s, src, niv), L in sorted(G.items(), key=lambda g: -sum(os.path.getsize(t[2]) for t in g[1]))[ka::kb]:
        lit = lambda t: (lambda x: x.drop([c for c in x.columns if PRIVE2.search(c)]))(pl.read_parquet(t[2])).with_columns(pl.lit(dedans(t[0], t[1])).alias("fichier_source"))
        if src not in PAR_FICHIER: d = nombres(pl.concat([lit(t) for t in L], how="diagonal_relaxed")); ecrire(d, DOS[s], slug(src), src, d.height, niv, droits(L, COND.get(src, "voir HDX")), contenu=CLAIR.get(src, "")); continue
        H = collections.defaultdict(list)                    # jeux très différents : une table par ensemble de colonnes
        lim = src == "limites administratives"
        niveau = lambda t: re.sub(r"(csv|dbf|geojson|json|xlsx|gpkg|shp)$|[^a-z0-9]", "", re.sub(r"^[a-z]{3}_", "", t[1].split("/")[-1].lower()))
        zen = src.startswith("jeux de recherche"); sujet = lambda t: re.split(r" in |: ", t[0]["titre"] or "")[0] if "Modelled" in (t[0]["titre"] or "") else t[0]["titre"] or ""
        for t in L: H[niveau(t) if lim else "|".join([sujet(t) if zen else ""] + sorted(pl.read_parquet_schema(t[2])))].append(t)
        vus = set(); autres = sorted({n for a, b, n in G if (a, b) == (s, src)}); suf = "" if niv == autres[0] else "_" + slug(niv)   # deux échelles pour une même source : deux noms
        for h, t in H.items():
            r, nom, _ = t[0]; f0 = re.sub(r"^[0-9a-f]{8}_|^\d+_", "", os.path.splitext(os.path.basename(r["fichier"]))[0]); d0 = os.path.dirname(r["fichier"]).split("/")[-1]
            f0, d0 = (slug(re.sub(r"_20(?!\d)", " ", z)) for z in (f0, d0)); mots = set(d0.split("_"))
            b = h if lim else (slug(sujet(t[0]))[:80] if zen else f0[:80] if src == "data.gov.ma" else (d0 if set(f0.split("_")) <= mots else d0 + "__" + "_".join(z for z in f0.split("_") if z not in mots))[:80]).strip("_") + suf; b = b if len(b) > 3 else slug(d0)[:60] if len(slug(d0)) > 3 else "titre_en_arabe_" + (re.findall(r"\d+", os.path.basename(r["fichier"])) or ["1"])[0]; k, i = b, 2
            while k in vus: k = f"{b}_{i}"; i += 1
            vus.add(k); d = nombres(pl.concat([lit(x) if lim else lit(x).with_columns(pl.lit(x[0]["titre"]).alias("jeu")) for x in t], how="diagonal_relaxed")); tt = list(dict.fromkeys(x[0]["titre"] for x in t if x[0]["titre"]))
            ecrire(d, DOS[s] + "/" + slug(src), k, src, d.height, niv, droits(t, COND.get(src, "")), "contours simplifiés à environ 10 m (colonne contour_wkb)" if "contour_wkb" in d.columns else "", contenu=f"Limites officielles des pays d'Afrique : {h}" if lim else " ; ".join(tt[:3]) + (f" ; et {len(tt) - 3} autres" if len(tt) > 3 else ""))
    pd.DataFrame(I).to_csv(f"{P}index_fichiers{ka}.csv", index=False); print("FIN", ka, len(I), flush=True)
if MODE in ("tables", "controle"): exec(open(os.path.dirname(os.path.abspath(__file__)) + "/b13_tables.py").read())
