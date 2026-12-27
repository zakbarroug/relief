"""Brique 5 : programmes de logement connus, pays par pays, et nombre de documents qui en parlent.
Usage : python b5_programmes.py <dossier_travail> <sortie.csv>
La liste des noms est dressée à la main ; un programme sans document trouvé reste à zéro et n'est pas montré."""
import sys, re, json, collections, unicodedata, pandas as pd
import b0_inventaire as b
T, sortie = sys.argv[1:3]
def plat(x): return re.sub(r"\s+", " ", re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", x)).lower().replace("’", "'"))
P = """ZAF|Logements RDP|rdp hous|reconstruction and development program\\w* hous|hop-huis|rdp settlement|rdp-hous|state-subsidi[sz]ed hous
ZAF|Breaking New Ground (BNG)|breaking new ground|bng hous
ZAF|N2 Gateway, Le Cap|n2 gateway
ZAF|Cosmo City, Johannesburg|cosmo city
ZAF|Cato Manor, Durban|cato manor.{0,90}(?:hous|upgrad|redevelop|renewal|settlement)|(?:hous|upgrad|redevelop|renewal).{0,60}cato manor|\\bcmda\\b
ZAF|Alexandra Renewal Project|alexandra renewal
ZAF|Logement social locatif|social housing institution|social rental hous|social housing regulatory|\\bshra\\b
ZAF|People's Housing Process|people's housing process|self-help hous
ZAF|Amélioration des quartiers (UISP)|uisp|upgrading of informal settlements program|in[- ]situ upgrading
KEN|KENSUP, dont Kibera Soweto East|kensup|kenya slum upgrading|soweto east
KEN|KISIP|kisip|kenya informal settlements improvement
KEN|Affordable Housing Programme (Boma Yangu)|affordable housing program|boma yangu|big four agenda
KEN|Dandora, parcelles assainies|dandora.{0,90}(?:site|hous|upgrad|plot)|(?:site|hous|upgrad|plot).{0,60}dandora
KEN|Umoja, Buruburu, Kayole|(?:umoja|buru ?buru|kayole).{0,60}(?:estate|hous|upgrad|scheme)|(?:estate|hous|upgrad|scheme).{0,40}(?:umoja|buru ?buru|kayole)
KEN|Mathare 4A|mathare 4a
NGA|Festac Town, Lagos|festac
NGA|Logements Jakande, Lagos|jakande
NGA|National Housing Fund|national housing fund|federal mortgage bank
NGA|Federal Housing Authority|federal housing authority|gwarinpa
NGA|Lagos HOMS|lagos ?homs|lagos home ownership
NGA|National Housing Programme|national housing program
NGA|Démolition de Maroko|maroko
NGA|Satellite Town, Lagos|satellite town.{0,40}(?:lagos|ojo\\b|amuwo)
EGY|Programme de logement social|social housing (?:program|project|fund)|الإسكان الاجتماعي|الاسكان الاجتماعي|sakan masr|سكن مصر
EGY|National Housing Programme (2005-2011)|national housing program|ibni baitak|ابني بيتك|mubarak (?:national|youth)
EGY|Villes nouvelles du désert|new towns?|new cit(?:y|ies)|المدن الجديدة|6th? of october|10th of ramadan|new cairo|القاهرة الجديدة
EGY|Al-Asmarat, Le Caire|asmarat|الأسمرات
EGY|Haram City|haram city
ETH|Condominiums IHDP|condominium|ihdp|integrated housing development|ኮንዶሚኒየም
ETH|Kebele houses|kebele hous
DZA|AADL, location-vente|\\baadl\\b|location[- ]vente|وكالة عدل|وكاله عدل|سكنات عدل|سكن عدل|برنامج عدل|صيغة عدل|البيع بالايجار|البيع بالإيجار
DZA|Logement social public (LPL)|logements? socia|social hous(?:ing|es)\\b|السكن الاجتماعي|السكنات الاجتماعية|public hous
DZA|Logement promotionnel (LPP, LSP, LPA)|\\blpp\\b|\\blsp\\b|\\blpa\\b|logements? promotionnel|promotionnel aid|السكن الترقوي|التساهمي
DZA|Ali Mendjeli, Constantine|ali mend?jell?i|علي منجلي
DZA|ZHUN, grands ensembles|zhun|grands? ensembles?
DZA|Sidi Abdellah, Alger|sidi abdell?ah|سيدي عبد الله
DZA|Relogement des bidonvilles d'Alger|relog|إعادة الإسكان|اعادة الاسكان|resorption|القصديرية
MAR|Villes sans bidonvilles|villes? sans bidonvilles?|cities without slums|slum[- ]free cit|\\bvsb\\b|مدن بدون صفيح
MAR|Tamansourt et Tamesna|tamansourt|tamesna|chrafate|lakhyayta
MAR|Al Omrane, ANHI|al omrane|\\banhi\\b
MAR|Logement social (dont 250 000 DH)|250[ .]?000 (?:dh|dirham)|logements? socia|social hous(?:ing|es)\\b
TUN|Réhabilitation (ARRU, Ettadhamen)|\\barru\\b|ettadhamen|rehabilitation des quartiers|pnrqp|quartiers populaires
TUN|Logement social (SNIT, SPROLS, FOPROLOS)|\\bsnit\\b|sprols|foprolos|logements? socia
SEN|Parcelles Assainies, Dakar|parcelles assainies|sites and services
SEN|SICAP et HLM|\\bsicap\\b|\\bhlm\\b
SEN|Diamniadio, ville nouvelle|diamniadio
SEN|Plan Jaxaay|jaxaay
SEN|100 000 logements|100[ .]?000 logements|cent mille logements
CIV|SICOGI et SOGEFIHA|sicogi|sogefiha
CIV|Programme présidentiel de logements sociaux|programme presidentiel|logements? (?:socia|economiques)
CMR|SIC et MAETUR|maetur|societe immobiliere du cameroun|\\bsic\\b
CMR|Nylon, Douala|nylon.{0,80}(?:restructur|upgrad|amenag|hous|quartier|zone)|(?:quartier|zone|restructur).{0,40}nylon
GHA|Saglemi et Borteyman|saglemi|borteyman
GHA|SSNIT, State Housing|\\bssnit\\b|state housing co|public housing
RWA|Relogement de Bannyahe à Busanza|bannyahe|kangondo|busanza|kibiraro
RWA|Imidugudu, villages modèles|imidugudu|model village|villagi[sz]ation|grouped settlement
RWA|Plan de Kigali, logement abordable|kigali master plan|affordable hous
AGO|Kilamba et centralidades|kilamba|centralidade|new cit(?:y|ies)|novas? cidades?
AGO|Zango, relogement|zango|panguila|realojamento
MOZ|Relogement du pont de Katembe|(?:ponte|bridge|reassent|resettl).{0,90}[ck]atembe|[ck]atembe.{0,90}(?:ponte|bridge|reassent|resettl)
MOZ|Fundo de Habitação, Intaka|fundo para o fomento|\\bffh\\b|intaka.{0,60}(?:casa|habita|hous)
TZA|20 000 parcelles, Dar es Salaam|20[ ,.]?000 plots
TZA|Sites and services (Sinza…)|sites? and services?|\\bsinza\\b(?! river)
TZA|National Housing Corporation|national housing corporation|\\bnhc\\b
TZA|Logements Michenzani, Zanzibar|michenzani|ng'?ambo
UGA|Namuwongo|namuwongo
UGA|Masese, Jinja|masese
ZMB|Lusaka, amélioration et parcelles|(?:squatter|settlement|slum|compound) upgrading|sites? and services?
ZWE|Garikai / Hlalani Kuhle|garikai|hlalani
ZWE|Murambatsvina|murambatsvina|restore order
ZWE|Coopératives d'habitat|housing cooperative
MWI|Traditional Housing Areas|traditional housing area
BEN|Logements sociaux, Ouèdo|ouedo|20[ .]?000 logements|logements? socia
TGO|Logements sociaux, Lomé|mokpokpo|logements? socia
NER|SONUCI et logements sociaux|sonuci|logements? socia
GAB|Logements sociaux, Libreville|logements? socia
COG|Logements sociaux, Brazzaville|logements? socia
GIN|Logements sociaux, Conakry|logements? socia
LBY|Logement public|public hous|social hous(?:ing|es)\\b|الاسكان العام|السكن العام
GMB|Kanifing, parcelles viabilisées|sites? and services?|kanifing (?:east|layout)|(?:plots?|layout).{0,60}kanifing
BDI|Bujumbura, parcelles et aménagement|sites? and services?|ecosat|parcelles viabilisees|gasenyi
MWI|Mzuzu, Blantyre, amélioration|slum upgrading|informal settlement upgrading
BWA|Self Help Housing (SHHA)|self[- ]help hous|shha
NAM|Mass Housing Programme|mass hous
NAM|Build Together, Shack Dwellers|build together|shack dwellers
BFA|Lotissements de Ouagadougou|lotissement|non[- ]lotis?|zaca
BFA|Bassinko et logements sociaux|bassinko|logements? (?:socia|economiques)
MLI|Logements sociaux de Bamako|logements? socia|attbougou
MRT|Relogement des kebbas, Nouakchott|kebbe|kebba|gazra|el mina
SDN|Khartoum, relogement de déplacés|(?:relocat|resettl).{0,120}(?:khartoum|omdurman)|(?:khartoum|omdurman).{0,120}(?:relocat|resettl)
LSO|Maseru, habitat à bas coût|low[- ]cost hous|low[- ]income hous|khubetsoana|thamaes
MUS|Cités ouvrières (CHA, NHDC)|\\bnhdc\\b|central housing authority|cites? (?:ouvriere|edc|cha\\b)|housing estate
CPV|Casa para Todos|casa para todos""".split("\n")
L = []
for x in P:
    p, n, *m = x.split("|"); L.append((p, n, re.compile("|".join(plat(z) if "\\" not in z else z for z in m))))
par = collections.defaultdict(list)
for p, n, m in L: par[p].append((n, m))
D = pd.read_parquet(T + "/rech/documents.parquet"); H = re.compile(r"hous|settle|slum|estate|town|dwell|logement|habitat|quartier|bidonville|urban|habita|bairro|سكن|اسكان|إسكان|مدينة|حي")
R = collections.defaultdict(lambda: [set(), set(), 0]); ouvre = {}
for r in D.itertuples():
    ps = [p for p in r.pays if p in par]
    if not ps: continue
    s = plat((r.titre or "") + " . " + (r.resume or ""))
    if not H.search(s): continue
    for p in ps:
        for n, m in par[p]:
            if m.search(s): R[(p, n)][0].add(r.cle); R[(p, n)][2] += r.suite
d = {}
for l in open(T + "/recolte/f/journal.jsonl"):
    r = json.loads(l)
    if r["secteur"] == "rapports" and r["statut"] == "ok": d[r["fichier"]] = r
for f, r in d.items():
    ps = [b.NOM.get(b.net(x)) for x in (r["pays"] if isinstance(r["pays"], list) else [r["pays"]])]; ps = [p for p in ps if p in par]
    if not ps: continue
    s = plat(open(T + "/recolte/f/" + f, errors="replace").read()[:1200000])
    for p in ps:
        for n, m in par[p]:
            k = 0
            for _ in m.finditer(s):
                k += 1
                if k >= 3: R[(p, n)][1].add(f); break
X = pd.DataFrame([(p, n, len(R[(p, n)][0]), len(R[(p, n)][1]), R[(p, n)][2]) for p, n, _ in L], columns=["iso3", "programme", "recherche", "banque", "dont_apres"]); X["documents"] = X.recherche + X.banque
X.sort_values(["iso3", "documents"], ascending=[True, False]).to_csv(sortie, index=False)
if __name__ == "__main__": print(X.sort_values("documents", ascending=False).to_string())
