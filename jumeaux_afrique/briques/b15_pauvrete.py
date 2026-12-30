"""Brique 15 : cartes officielles de pauvreté par petit territoire (ward, commune, délégation, secteur urbain, localité).
Usage : python3 -W ignore b15_pauvrete.py <dossier_travail>   → base/pauvrete_petits_territoires.parquet
Entrée : c2/tables/pauvrete/*.jsonl, une ligne par lieu et par indicateur, écrites par les lecteurs de tableaux.
Une valeur est comptée une fois : les nombres dérivés (pauvres = taux × ménages), les populations déjà en base et les lieux identiques à leur parent sont gardés avec compte = faux."""
import sys, os, re, json, glob, unicodedata, pandas as pd
os.chdir(sys.argv[1]); R = [json.loads(l) for f in sorted(glob.glob("c2/tables/pauvrete/*.jsonl")) for l in open(f)]; D = pd.DataFrame(R)
SEC = {"Habitants", "École", "Économie et emploi", "Réseaux : eau, électricité, routes", "Pauvreté et richesse", "Logement et habitat précaire", "Conditions de vie", "Santé"}; assert set(D.secteur) <= SEC, set(D.secteur) - SEC
assert set(D.niveau) <= {"lieu", "région", "pays"} and D.valeur.notna().all() and set(D.nature) <= {"estimation", "recensement", "enquête"}
p = D.unite.eq("%"); assert D[p].valeur.between(0, 100).all(), D[p & ~D.valeur.between(0, 100)].head()
cle = ["iso3", "source", "region", "parent", "lieu", "code", "division", "indicateur", "groupe", "annee"]; d = D.duplicated(cle, keep=False); assert not d.any(), D[d].head(6).to_string()
K = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", str(s or "").lower()).encode("ascii", "ignore").decode())
L = pd.read_parquet("base/limites_admin.parquet"); P = {}
for r in L.itertuples():                                            # position : le même nom dans le même parent, sinon un nom unique dans le pays à ce niveau
    for par in (r.adm1, r.adm2, r.adm3): P.setdefault((r.iso3, r.niveau, K(par) if isinstance(par, str) else "", K(r.nom)), []).append((r.lon, r.lat, r.code))
    P.setdefault((r.iso3, r.niveau, "*", K(r.nom)), []).append((r.lon, r.lat, r.code))
ALIAS = json.load(open("c2/tables/pauvrete_alias.json")) if os.path.exists("c2/tables/pauvrete_alias.json") else {}
VIDE = (None, None, None, None)
def place(iso, niv, parent, lieu):
    if not niv: return VIDE
    a = ALIAS.get(iso, {}); n, q = a.get(lieu, lieu), a.get(parent, parent)
    for k in ((iso, int(niv), K(q), K(n)), (iso, int(niv), "*", K(n))):
        v = P.get(k)
        if v and len(set(v)) == 1: return v[0] + (0,)
    v = P.get((iso, int(niv) - 1, "*", K(q)))                       # à défaut, le centre du territoire au-dessus, et c'est écrit
    return v[0] + (1,) if v and len(set(v)) == 1 else VIDE
D["adm"] = D.adm.fillna(0).astype(int); D["parent_geo"] = D.parent_geo.fillna("")
U = D[["iso3", "adm", "parent_geo", "lieu_geo"]].drop_duplicates(); Z = {(a, b, c, e): place(a, b, c, e) for a, b, c, e in U.itertuples(index=False, name=None)}
g = [Z[k] for k in D[["iso3", "adm", "parent_geo", "lieu_geo"]].itertuples(index=False, name=None)]; D["lon"], D["lat"], D["code_limite"], D["haut"] = zip(*g)
D.loc[D.division.str.contains("secteur|partie rurale|localité") & (D.lieu != D.lieu_geo), "haut"] = 1
D.loc[D.iso3.eq("GMB") & D.division.eq("ward"), "haut"] = 1; D["position_source"] = D.haut.map({0: "centre du lieu (limite administrative du même nom)", 1: "centre du territoire au-dessus : commune, district ou province"}).where(D.lon.notna()); D["compte"] = D.compte.astype(bool)
m = D.pos_lon.notna(); D.loc[m, "lon"] = D.pos_lon[m]; D.loc[m, "lat"] = D.pos_lat[m]; D.loc[m, "position_source"] = "centre du lieu (milieu de ses quartiers et villages placés)"
D = D.drop(columns=["adm", "parent_geo", "lieu_geo", "haut", "pos_lon", "pos_lat"]); D.to_parquet("base/pauvrete_petits_territoires.parquet", index=False)
u = D.drop_duplicates(["iso3", "source", "region", "parent", "lieu", "code", "division"]); print(len(D), "valeurs dont", int(D.compte.sum()), "comptées ;", len(u), "lieux dont", int(u.position_source.astype(str).str.startswith("centre du lieu").sum()), "placés sur leur propre centre et", int(u.position_source.astype(str).str.startswith("centre du terr").sum()), "au niveau au-dessus")
print(D.groupby(["iso3", "source"]).agg(valeurs=("valeur", "size"), comptees=("compte", "sum"), placees=("lon", "count")).to_string()); print(u[u.lon.isna()].groupby(["iso3", "division"]).lieu.agg(["size", lambda s: list(s)[:14]]).to_string()[:6000])
