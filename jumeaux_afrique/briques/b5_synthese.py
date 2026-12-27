"""Brique 5 : par pays, combien de rapports et de recherches apportent quelque chose, et sur quels quartiers et programmes.
Usage : python b5_synthese.py <dossier_travail> <dossier_sortie>
Un document « utile » nomme un quartier précis ou un programme de logement connu."""
import sys, os, re, json, glob, collections, unicodedata, pandas as pd
sys.argv, (T, S) = ["b5_programmes", sys.argv[1], sys.argv[2] + "/programmes.csv"], sys.argv[1:3]
import b5_programmes as pg   # refait aussi le compte des programmes
from b5_pays import PAYS
plat = pg.plat
MEME = {"guguletu": "gugulethu", "kibra": "kibera", "kibera dc": "kibera", "mukuru kwa njenga": "mukuru", "mukuru kwa reuben": "mukuru", "mukuru kayaba": "mukuru", "bwaise iii": "bwaise", "bwaise ii": "bwaise", "nyalenda a": "nyalenda", "nyalenda b": "nyalenda",
    "thembisa": "tembisa", "port bouet": "port bouet", "mitchell s plain": "mitchells plain", "katembe": "catembe", "ali mendjli": "ali mendjeli", "علي منجلي": "ali mendjeli", "ben m sick": "ben m sik", "boudghen": "boudghene", "kroo": "kroo bay", "krootown": "kroo bay", "bankoni": "banconi", "chamanculo c": "chamanculo", "chamanculo a": "chamanculo", "chamanculo b": "chamanculo", "chamanculo d": "chamanculo",
    "maxaquene a": "maxaquene", "maxaquene b": "maxaquene", "maxaquene c": "maxaquene", "maxaquene d": "maxaquene", "mavalane a": "mavalane", "mavalane b": "mavalane", "kisenyi i": "kisenyi", "kisenyi ii": "kisenyi", "kisenyi iii": "kisenyi", "enugu south": "obeagu", "cato crest": "cato manor"}
# une ville ou un district entier n'est pas un quartier
VILLES = """RWA gasabo,nyarugenge,kicukiro,nyagatare,karongi,rubavu,ruhango,rusizi,musanze,huye|TZA kinondoni,ilala,ubungo,temeke|COD kivu|NGA ikot,gwagwalada,abraka,daura|ETH woldia,goba,sebeta,burayu,arada wolaita|MWI machinga,chikwawa,dowa,liwonde,thyolo,nkhata bay
ZWE norton,ruwa,chitungwiza|MDG rova,ambohimalaza,ambohidratrimo|BFA bagre,beguedo,garango,boussouma|BEN dangbo,djidja,glazoue,bonou,grand popo,adjarra,kande,hongode|BWA moshupa,thamaga,ramotswa|GHA akosombo,agona|SLE port loko|LSO mazenod,thaba bosiu|MAR jdid,massa
TUN jendouba,zaghouan|UGA tororo,makindye,nakawa|GMB brikama,jambur,gunjur|NER tillabery|CMR yaounde i,yaounde ii,yaounde iii,yaounde iv,yaounde v,yaounde vi,yaounde vii,douala iv,douala v,douala iii,douala ii,douala i|BDI mukaza,mutimbuzi,gihanga|SWZ matsapha,ezulwini,piggs peak|NAM ongwediva,build together|DZA saada,el hadjar|CIV taabo,kokrenou|ZAF mtubatuba,mandela|LBY awjilah|CPV assomada|DJI arta|MLI sanankoroba,baguineda|GIN coyah|SEN rufisque""".replace("\n", "|")
NOMS = {"ali mendjeli": "Ali Mendjeli", "casbah": "Casbah d’Alger", "ksar": "Ksar", "sidi salem": "Sidi Salem", "heliopolis": "Héliopolis", "al rehab city": "Al Rehab", "الاسمرات": "Al-Asmarat", "old cairo": "Vieux Caire", "islamic cairo": "Caire islamique", "السيده زينب": "Sayeda Zeinab", "bole": "Bole", "yeka": "Yeka",
    "lafto": "Lafto", "ayat": "Ayat", "lideta": "Lideta", "el mina": "El Mina", "ettadhamen": "Ettadhamen", "douar hicher": "Douar Hicher", "jebel lahmar": "Jebel Lahmar", "saida manoubia": "Saïda Manoubia", "ennasr": "Ennasr", "burri": "Burri", "ambouli": "Ambouli", "obeagu": "Obeagu", "chamanculo": "Chamanculo",
    "maxaquene": "Maxaquene", "mavalane": "Mavalane", "kroo bay": "Kroo Bay", "abdiaziz": "Abdiaziz", "khan al khalili": "Khan al-Khalili", "sebkha": "Sebkha", "الهواري": "El Hawari", "جنزور": "Janzour", "حجاره": "Hajara", "halfaouine": "Halfaouine", "kenana": "Kenana", "shambat al hilla": "Shambat"}
VI = {"kibera": "Nairobi", "mukuru": "Nairobi", "bwaise": "Kampala", "abobo": "Abidjan", "port bouet": "Abidjan", "marcory": "Abidjan", "ali mendjeli": "Constantine", "mtendere": "Lusaka", "philippi": "Le Cap", "khayelitsha": "Le Cap", "soweto": "Johannesburg", "kinama": "Bujumbura", "kamenge": "Bujumbura", "ngagara": "Bujumbura",
    "hopley": "Harare", "epworth": "Harare", "pikine": "Dakar", "diamniadio": "Dakar", "keur massar": "Dakar", "parcelles assainies": "Dakar", "guediawaye": "Dakar", "mushin": "Lagos", "agege": "Lagos", "kiyovu": "Kigali", "biryogo": "Kigali", "kimisagara": "Kigali", "bannyahe": "Kigali", "ettadhamen": "Tunis", "douar hicher": "Tunis", "tamesna": "Rabat"}
FAUX = {("ZAF", x) for x in "manor|metro|post|point|union|workers|action|mandela|ridge|high|central|west|heights|village|kwazulu|university|durban north|newlands|low cost|main|pretoria north|umhlanga|sandton|campus".split("|")} | {("NGA", x) for x in "akwa|gra|union|federal|post|mainland|university|niger|bida|kano|dala|mission".split("|")} | {("KEN", x) for x in "b valley|embakasi south|railways|technology|post|highway|kenya|county".split("|")} | {("DZA", "الدراسه"), ("GHA", "low cost"), ("MAR", "hassan"), ("GHA", "ghana"), ("ETH", "ethiopia"), ("SEN", "fass")}
for bloc in VILLES.split("|"): FAUX |= {(bloc[:3], z) for z in bloc[4:].split(",")}
def joli(n, cle):
    m = re.match(r"[A-Za-zÀ-ɏ][A-Za-zÀ-ɏ0-9'’ \-\.]*", n); x = (m.group(0) if m else n).strip(" -.")
    x = re.sub(r"^(Quartier|Cité|Commune de|Bairro|Arrondissement de|Commune d'arrondissement de|cite|QUARTIER) ", "", x)
    if len(x) < 3: x = n
    if x.isupper() or x.islower(): x = x.title()
    return x[:28]
Q = []
for f, k in (("croise_recherche", "recherche"), ("croise_banque", "banque"), ("croise_onu", "onu")):
    if not os.path.exists(f"{T}/rech/{f}.parquet"): continue
    x = pd.read_parquet(f"{T}/rech/{f}.parquet"); x = x[~x.rejet & (x.genre != "petite ville")].copy(); x["origine"] = k; x["doc"] = x.doc.astype(str); Q.append(x)
Q = pd.concat(Q, ignore_index=True); Q = Q[~((Q.iso3 == "SEN") & (Q.cle == "medina") & Q.extrait.str.contains("dina Gounas", case=False))].reset_index(drop=True); Q = Q[pd.Series([not re.search(re.escape(str(n)) + r"\s+(?:(?:District|Local|Metropolitan|Rural|Regional)\s+)*Municipality", e, re.I) for n, e in zip(Q.nom, Q.extrait)], index=Q.index) & ~((Q.iso3 == "EGY") & (Q.nom == "شبرا"))].reset_index(drop=True)   # une commune entière, ou Choubra du Caire placée à Damanhour
Q["c"] = Q.cle.map(lambda c: MEME.get(c, c)); Q = Q[[(p, c) not in FAUX for p, c in zip(Q.iso3, Q.c)]]
Q["ville2"] = Q.ville.fillna(""); Q["drech"] = Q.doc.where(Q.origine == "recherche"); Q["donu"] = Q.doc.where(Q.origine == "onu")
g = Q.groupby(["iso3", "c"]).agg(documents=("doc", "nunique"), recherche=("drech", "nunique"), onu=("donu", "nunique"), nom=("nom", lambda s: s.value_counts().index[0]), ville=("ville2", lambda s: s.value_counts().index[0]), lat=("lat", "median"), lon=("lon", "median")).reset_index()
g["nom"] = [NOMS.get(c) or joli(n, c) for n, c in zip(g.nom, g.c)]; g["ville"] = [VI.get(c, v) for c, v in zip(g.c, g.ville)]; g["banque"] = g.documents - g.recherche - g.onu; g = g.sort_values(["iso3", "documents"], ascending=[True, False]); g.to_csv(S + "/quartiers_documentes.csv", index=False)
Q.drop(columns=["ville2", "drech", "donu"]).to_parquet(S + "/citations.parquet"); D = pd.read_parquet(T + "/rech/documents.parquet"); D["cle"] = D.cle.astype(str); qd = collections.defaultdict(set)
for d, p in zip(Q.doc, Q.iso3): qd[p].add(d)
pd_ = collections.defaultdict(set)
for (p, n), (a, b, _) in pg.R.items(): pd_[p] |= {str(z) for z in a} | b
tot = collections.defaultdict(set); log = collections.defaultdict(set)
for c, ps, l, pr in zip(D.cle, D.pays, D.logement, D.programme):
    for p in ps:
        if l or c in qd[p]: tot[p].add(c)
        if pr: log[p].add(c)
for f, r in pg.d.items():
    for y in (r["pays"] if isinstance(r["pays"], list) else [r["pays"]]):
        p = pg.b.NOM.get(pg.b.net(y))
        if p in PAYS: tot[p].add(f)
ONU = {"onu/" + r["h"]: r for r in json.load(open(T + "/unh/docs.json"))} if os.path.exists(T + "/unh/docs.json") else {}
for c, r in ONU.items():
    for p in r["pays"]:
        if p in PAYS: tot[p].add(c)
Y = pd.read_parquet(T + "/base/trajectoires.parquet"); Y = Y[Y.iso3.isin(PAYS)]; sui = Y.iso3.value_counts().to_dict()
sens = Y.sens.replace({"neutre": "mitigé"}); th = {t: sens[Y.theme == t].value_counts().to_dict() for t in Y.theme.unique()}
CP = pd.read_parquet(T + "/base/cahf_programmes.parquet"); CP = CP[CP.proche_de.isna()]; BM = pd.read_parquet(T + "/base/programmes_logement.parquet"); OP = pd.read_csv(T + "/tout/peuplement/relief_peuplement/relief_peuplement/donnees/operations.csv").pays.map(lambda z: pg.b.NOM.get(pg.b.net(z), z)).value_counts()
dec = collections.Counter(CP.iso3) + collections.Counter(BM.iso3); J = {"constats": len(Y), "mesures": int((Y.mesure == "True").sum()), "lus_banque": len(BM), "lus_recherche": sum(1 for f in glob.glob(T + "/rech/lus/abs*.jsonl") for _ in open(f)), "programmes_decrits": len(CP) + len(BM), "programmes_cahf": len(CP), "bibliotheques": sum(os.path.getsize(f) > 0 for f in glob.glob(T + "/rech/univ/*.jsonl"))}
X = pd.DataFrame([{"iso3": p, "documents": len(tot[p]), "sur_programmes": len(log[p]), "nomment_quartier": len(qd[p]), "utiles": len(qd[p] | pd_[p]), "utiles_banque": sum(z.startswith("rapports") for z in qd[p] | pd_[p]), "quartiers": int((g.iso3 == p).sum()), "quartiers_5": int(((g.iso3 == p) & (g.documents >= 5)).sum()), "programmes_decrits": dec[p], "constats_apres": sui.get(p, 0)} for p in PAYS])
X.to_csv(S + "/synthese_pays.csv", index=False)
print(X.sort_values("utiles", ascending=False).to_string()); print(X.drop(columns="iso3").sum().to_dict(), "documents uniques", len(set().union(*tot.values())), "utiles uniques", len(set().union(*[qd[p] | pd_[p] for p in PAYS])))
# liste des travaux utiles, avec leurs quartiers et leurs programmes
qt, pt = collections.defaultdict(set), collections.defaultdict(set); nom = dict(zip(zip(g.iso3, g.c), g.nom))
for d, p, c in zip(Q.doc, Q.iso3, Q.c): qt[d].add(f"{nom[p, c]} ({p})")
for (p, n), (a, b, _) in pg.R.items():
    for z in {str(y) for y in a} | b: pt[z].add(f"{n} ({p})")
u = set(qt) | set(pt); W = D[D.cle.isin(u)][["cle", "titre", "annee", "type", "langue", "lien", "doi"]].copy(); W["origine"] = "recherche"
W = pd.concat([W, pd.DataFrame([{"cle": f, "titre": (re.search(r'"docna": ?"(.*?)"\}', str(pg.d[f].get("titre"))) or [0, pg.d[f].get("titre")])[1], "annee": str(pg.d[f].get("date_doc"))[:4], "type": pg.d[f].get("res"), "lien": pg.d[f].get("url"), "origine": "Banque mondiale"} for f in u if f in pg.d]), pd.DataFrame([{"cle": f, "titre": ONU[f]["titre"], "annee": str(ONU[f]["annee"] or ""), "type": "publication", "lien": ONU[f]["url"], "origine": "ONU-Habitat"} for f in u if f in ONU])], ignore_index=True)
W["quartiers"] = ["; ".join(sorted(qt[c])) for c in W.cle]; W["programmes"] = ["; ".join(sorted(pt[c])) for c in W.cle]; W.astype({"annee": str}).to_csv(S + "/travaux_utiles.csv", index=False); print("travaux utiles listés", len(W))
J.update(documents=len(set().union(*tot.values())), utiles=len(set().union(*[qd[p] | pd_[p] for p in PAYS]))); json.dump({**J, "themes": th}, open(S + "/totaux.json", "w"), ensure_ascii=False); print(J)
