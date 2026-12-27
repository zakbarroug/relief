"""Brique 8 : tri des projets IATI. Garde tout, et marque ce qui concerne la ville et le logement.
Usage : python3 b8_iati_tri.py <dossier out de b8_iati.py> <projets Banque mondiale .parquet ou -> <AidData projects.csv ou ->
Sorties : projets_villes.parquet, lieux_villes.parquet, documents_villes.parquet, tri.csv (comptes).
theme : logement > quartier > ville > reseaux (eau, assainissement, déchets, transport, énergie) ; '' = autre.
Le thème vient du code secteur déclaré par le bailleur (preuve 'secteur') ou, à défaut, du titre (preuve 'titre').
Un projet qui ne parle de logement ou de quartier précaire que dans sa description a la preuve 'description' : gardé, jamais compté."""
import sys, re, pandas as pd
D, WB, AD = sys.argv[1], sys.argv[2], sys.argv[3]
A = pd.read_parquet(D + '/activites.parquet'); L = pd.read_parquet(D + '/lieux.parquet'); K = pd.read_parquet(D + '/documents.parquet')
n0 = len(A)
A = A.sort_values('maj').drop_duplicates('id', keep='last')      # même identifiant dans deux fichiers : la version la plus récente
SEC = {'logement': {'16030', '16040'}, 'ville': {'43030', '43031', '43032'}, 'reseaux': None}
def codes(s): return {x.split(':')[1] for x in s.split() if x.split(':')[0] in ('1', '') and len(x.split(':')) > 1}
R = lambda *p: re.compile(r'\b(?:' + '|'.join(p) + r')', re.I)
T = {'logement': R('logements?', r'habitat (?:social|urbain|insalubre|précaire|économique)', r'housing\b', r'low.?cost hous', r'affordable hous', r'home ?ownership', r'habitação', r'vivienda', r'wohnung', r'wohnraum', r'mortgage', r'hypoth[eé]caire', r'crédit immobilier', r'shelter afrique', r'refinancement hypoth', r'new towns?\b', r'villes? nouvelles?'),
     'quartier': R('bidonvilles?', r'slums?\b', r'informal settlements?', r'quartiers? (?:pr[eé]caires?|informels?|spontan|sous|d.favoris|populaire|p[eé]riph|difficile|non lotis?)', r'settlement upgrading', r'urban upgrading', r'community upgrading', r'restructuration (?:de|des|du|urbaine)? ?(?:quartier|bidon|zone)', r'r[eé]habilitation (?:de|des|du) quartier', r'townships?\b', r'bairros?\b', r'neighbou?rhoods?\b', r'\bquartiers?\b', r'armenviertel', r'peri.?urban', r'p[eé]ri.?urbain'),
     'ville': R(r'urban', r'urbain', r'\bcit(?:y|ies)\b', r'\bvilles?\b', r'municipal', r'stadt', r'st[äa]dt', r'\bcidades?\b', r'ciudad', r'metropoli', r'm[eé]tropol', r'land (?:tenure|titling|administration|registration)', r'\bfoncier', r'cadastr')}
HORS = re.compile(r'census|recensement|\bGSO\b|utilities|\bcondo\b|censo|countries enabled to adopt|household survey|zensus|volksz[äa]hlung|staff hous|logements? (?:du|de|des|pour le) personnel|academia ciudadana', re.I)
FORT = re.compile(r'logements? (?:soci|abordable|[ée]conomique)|affordable hous|low.?(?:cost|income) hous|social hous|slum upgrad|bidonville|informal settlement|quartiers? (?:pr[ée]caire|informel)|housing (?:units?|finance|project)', re.I)
def theme(r):
    c = codes(r.secteurs); t = '' if HORS.search(r.titre) or r.editeur == 'state' else r.titre
    if c & SEC['logement']: return 'logement', 'secteur'
    if T['logement'].search(t): return 'logement', 'titre'
    if T['quartier'].search(t): return 'quartier', 'titre'
    if c & SEC['ville']: return 'ville', 'secteur'
    if T['ville'].search(t): return 'ville', 'titre'
    if any(x[:2] == '14' or x[:3] in ('210', '230', '231', '232', '233', '234', '235', '236') for x in c): return 'reseaux', 'secteur'
    if FORT.search(r.description or ''): return 'mention', 'description'
    return '', ''
A[['theme', 'preuve']] = [theme(r) for r in A.itertuples()]
# hors sujet connus : abris d'urgence humanitaires (secteur 72040/72010 sans code logement)
A['urgence'] = A.secteurs.str.contains(r'\b1:7[24]\d{3}') & (A.preuve != 'secteur')
P = lambda s: s.str.extract(r'\b(P\d{6})\b')[0]
A['code_bm'] = P(A.id).where(A.editeur.isin(['worldbank', 'aiddata', 'ifcwbg']) | A.id.str.startswith('44000'))
A['deja'] = ''
if WB != '-':
    w = set(pd.read_parquet(WB, columns=['id']).id.astype(str)); A.loc[A.code_bm.isin(w), 'deja'] = 'base Banque mondiale'
if AD != '-':
    a = pd.read_csv(AD, dtype=str); col = [c for c in a.columns if a[c].astype(str).str.fullmatch(r'P\d{6}').mean() > .5]
    A.loc[(A.deja == '') & A.code_bm.isin(set(a[col[0]])) if col else [False] * len(A), 'deja'] = 'AidData Banque mondiale'
# liens déclarés : un projet dont le parent est aussi dans la liste est une partie du parent
ids = set(A.id); A['parent'] = [next((x.split(':', 1)[1] for x in (r or '').split(' | ') if x.startswith('1:') and x.split(':', 1)[1] in ids), '') for r in A.lies]
V = A[A.theme != ''].copy()
A[['id', 'editeur', 'titre', 'pays', 'theme', 'preuve', 'deja', 'maj']].to_parquet(D + '/index_tous.parquet')
# doublon probable : même pays, même titre (mots utiles), même année de départ, autre éditeur ou autre ligne
an = V.debut_reel.where(V.debut_reel != '', V.debut_prevu).str[:4]
cle = V.titre.str.lower().str.replace(r'[^a-zà-ÿ0-9 ]', ' ', regex=True).str.split().map(lambda m: ' '.join(sorted({x for x in m if len(x) > 3})))
V['annee'] = an; g = V.assign(c=V.pays + '|' + an + '|' + cle).sort_values(['n_lieux', 'n_transactions'], ascending=False)
prem = g.groupby('c').id.transform('first'); ok = cle.reindex(g.index).str.count(' ') >= 2
V['proche_de'] = prem.where((prem != g.id) & ok, '').reindex(V.index)
V['compte'] = (V.deja == '') & (V.proche_de == '') & ~V.parent.isin(set(V.id)) & ~V.urgence & (V.preuve != 'description')
V.to_parquet(D + '/projets_villes.parquet'); LV = L[L.id.isin(V.id)].drop_duplicates(['id', 'lieu', 'lat', 'lon']); LV.to_parquet(D + '/lieux_villes.parquet'); K[K.id.isin(V.id)].drop_duplicates(['id', 'url']).to_parquet(D + '/documents_villes.parquet')
print('projets lus', n0, '| identifiants uniques', len(A), '| ville et logement', len(V), '| nouveaux comptés', V.compte.sum())
print(V.groupby('theme').agg(tous=('id', 'size'), nouveaux=('compte', 'sum')).to_string()); print(V.groupby(['theme', 'preuve']).size().to_dict())
print('écartés du compte : déjà là', (V.deja != '').sum(), V.deja.value_counts().to_dict(), 'doublon', (V.proche_de != '').sum(), 'partie d un parent', V.parent.isin(set(V.id)).sum(), 'urgence', V.urgence.sum())
pt = LV[LV.lat.notna()]; print('lieux', len(LV), 'avec point', len(pt), 'exacts', (pt.exactitude == '1').sum(), 'projets avec point', pt.id.nunique())
x = V[V.compte & (V.editeur != 'afdb')]; print(V[V.compte & V.theme.isin(['logement', 'quartier'])].editeur.value_counts().head(25).to_dict())
b = V[V.editeur == 'afdb']; print('BAD', len(b), b.theme.value_counts().to_dict())
c = V[V.compte].assign(p=lambda d: d.pays.str.split('|')).explode('p'); t = c[c.p != ''].pivot_table(index='p', columns='theme', values='id', aggfunc='count', fill_value=0); t.to_csv(D + '/tri.csv'); print(len(t), 'pays', t.sum(axis=1).sort_values().head(8).to_dict())
