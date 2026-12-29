"""Brique 16 : Maroc, recensement de 2024 (HCP). 1) villages (douars) de 2024 ; 2) centres urbains en 2014 et 2024 : habitants, ménages, logement, réseaux, école, emploi, transport, logements occupés ou vides.
Usage : python3 b16_maroc_2024.py <dossier de travail> <dossier des fichiers HCP>
Fichiers HCP (hcp.ma/file/...) : 245768 douars 2024, 242671 indicateurs 2024, 246208 parc de logements urbains 2024, 248301 transport vers le travail 2024, 245650 migrations 2024, 242341 population légale 2024, 230057 population légale 2014, 230042 et 230045 indicateurs 2014.
Sorties : base/maroc_douars_2024.parquet et base/maroc_centres_2014_2024.parquet, une ligne par valeur. Non pris : nationalité et langues. Les cases masquées ou sans objet sont retirées, jamais remplacées."""
import sys, re, glob, json, pandas as pd
S, F = sys.argv[1], sys.argv[2]
HAB, VIE, ECO, EMP, LOG, RES = 'Habitants', 'Conditions de vie', 'École', 'Économie et emploi', 'Logement et habitat précaire', 'Réseaux : eau, électricité, routes'
fichier = {}
for l in open(S + '/c1/journal.jsonl'):
    x = json.loads(l); m = re.search(r'hcp\.ma/file/(\d+)', x['url'])
    if m and x['statut'] == 'ok': fichier[m[1]] = S + '/' + x['fichier']
def num(v):
    try: v = float(str(v).replace('\xa0', '').replace(' ', '').replace(',', '.')); return v if v == v else None
    except ValueError: return None
propre = lambda t: re.sub(r'\s+', ' ', re.sub(r'[\u0600-\u06FF][^A-Za-zÀ-ÿ]*', '', re.split(r'[—_]{2,}', str(t))[-1])).strip(' -—\n')
def entetes(d, a, b):
    """Une case fusionnée vaut pour les colonnes suivantes, tant que rien ne change au-dessus."""
    E, cur = [], [''] * (b - a)
    for j in range(d.shape[1]):
        for i in range(b - a):
            v = d.iat[a + i, j]
            if isinstance(v, str) and v.strip() and not re.fullmatch(r'\d', v.strip()): cur[i] = propre(v); cur[i + 1:] = [''] * (b - a - i - 1)
        E.append(' | '.join(x for x in cur if x))
    return E
def lire(n, feuille): return pd.read_excel(fichier[n], sheet_name=feuille, header=None, dtype=str)
# 1) villages de 2024
V, lieu = [], {}
for k, sec in ((0, lambda j: VIE if j in (17, 19, 20, 21, 22) else HAB), (1, lambda j: LOG if j < 18 else RES)):
    d = lire('245768', k); E = entetes(d, 1, 3); n = 0
    for r in d.iloc[3:].itertuples(index=False):
        c = str(r[0]).strip()
        if not re.fullmatch(r'\d{9,13}', c): continue
        n += 1; lieu.setdefault(c, tuple(str(x).strip() for x in r[1:8]))
        for j in range(8 if k == 0 else 10, d.shape[1]):
            if 'Nationalité' in E[j]: continue
            v = num(r[j])
            if v is not None: V.append((c, sec(j), re.sub(r'\s*\(%\)', '', E[j]), 'ensemble', v))
    print('feuille', k, 'villages', n, [e for j, e in enumerate(E) if j > 7][:20])
D = pd.DataFrame(V, columns='code secteur indicateur sexe valeur'.split()); D[['region', 'province', 'cercle', 'commune', 'fraction', 'douar', 'type']] = pd.DataFrame([lieu[c] for c in D.code], index=D.index)
p = D[D.indicateur.eq('Population')]; print('villages', D.code.nunique(), '| habitants', int(p.valeur.sum()), '(ruraux officiels 2024 : 13 718 222) | valeurs', len(D), '| doublons', D.duplicated(['code', 'indicateur']).sum())
pc = D[D.indicateur.str.contains(r'\|')]; print('parts hors de 0-100 :', int(((pc.valeur < 0) | (pc.valeur > 100.5)).sum()))
for c in D.columns.drop('valeur'): D[c] = D[c].astype('category')
D.to_parquet(S + '/base/maroc_douars_2024.parquet')
# 2) centres urbains
def secteur(t):
    t = t.lower()
    if re.search(r'transport|réseau|eaux usées|déchets|électricité|eau courante|route', t) and 'cuisson' not in t: return RES
    if re.search(r'cuisson|équipements ménagers|matrimonial|mariage|handicap|fécondité|descendance|parité', t): return VIE
    if re.search(r'scolar|analphab|étude|alphab', t): return ECO
    if re.search(r'activité|chômage|actif|active|profession', t): return EMP
    if re.search(r'logement|occupation|pièce|matériaux|cuisine|w\.-c|bain', t) and 'population' not in t: return LOG
    return HAB
R, noms = [], {}
SEXE = {'Ensemble': 'ensemble', 'Masculin': 'hommes', 'Féminin': 'femmes'}
def prendre(annee, n, feuille, a, b, code, nom, source, prefixe=''):
    d = lire(n, feuille); E = entetes(d, a, b); vu = 0; sx = 'ensemble'
    S_ = []
    for j in range(d.shape[1]):
        t = ' '.join(str(x) for x in d.iloc[:b, j] if isinstance(x, str)); h = str(d.iat[0, j]).strip()
        m = re.search(r'Sexe : (Ensemble|Masculin|Féminin)', t) or (re.match(r'(?:(Ensemble) des deux sexes|(Masculin|Féminin))$', h) if annee == 2014 else None)
        if m: sx = SEXE[next(x for x in m.groups() if x)]
        S_.append(sx)
    for r in d.iloc[b:].itertuples(index=False):
        if not re.search(r'dont\s+(le\s+)?centre', str(r[nom]), re.I): continue
        c = re.sub(r'\D', '', str(r[code])).lstrip('0'); vu += 1; N = re.sub(r"(?i)^\s*dont\s+(le\s+)?centre\s*(urbain\s*)?(de\s+|d'|du\s+|des\s+)?:?\s*", '', str(r[nom])).strip(); noms.setdefault(c, {})[annee] = N
        for j in range(nom + 1, d.shape[1]):
            e = re.sub(r'^(Sexe : )?(Ensemble des deux sexes|Ensemble|Masculin|Féminin)\s*(\||$)\s*', '', E[j]); e = re.sub(r'^Population sédentaire active occupée âgée de.*?\|\s*', '', e); e = re.sub(r'^(Sexe : )?(Ensemble|Masculin|Féminin)\s*\|\s*', '', e); e = re.sub(r'\s*\(%\)|\s*%', '', e).strip()
            if not e or re.search(r'[Ll]angue|lues|Arabe|arabe', e) or e.endswith('| Total') or 'Milieu de résidence' in e: continue
            v = num(r[j])
            if v is not None: R.append((annee, c, secteur(prefixe + e), prefixe + e, S_[j], v, source))
    print(annee, n, feuille, 'centres', vu)
prendre(2014, '230042', 'Indic.Ensemble', 0, 2, 6, 7, 'HCP, RGPH 2014, indicateurs communaux, ménages')
prendre(2014, '230045', 'Indic.Ensemble', 0, 3, 6, 7, 'HCP, RGPH 2014, indicateurs communaux, individus')
prendre(2024, '242341', 0, 5, 7, 6, 0, 'HCP, RGPH 2024, population légale')
prendre(2024, '242671', 'Population', 1, 3, 0, 1, 'HCP, RGPH 2024, indicateurs démographiques et socioéconomiques')
prendre(2024, '242671', 'Ménages', 0, 2, 0, 1, 'HCP, RGPH 2024, indicateurs démographiques et socioéconomiques')
prendre(2024, '246208', 0, 1, 5, 0, 1, 'HCP, RGPH 2024, parc de logements urbains')
prendre(2024, '248301', 'Ensemble', 1, 4, 0, 1, 'HCP, RGPH 2024, transport entre domicile et travail')
x = pd.ExcelFile(fichier['245650']).sheet_names
for i, t in enumerate(('durée de vie', 'dix dernières années', 'cinq dernières années')): prendre(2024, '245650', x[i], 1, 2, 0, 1, 'HCP, RGPH 2024, migration interne', f'Migration interne, {t} | ')
R = pd.DataFrame(R, columns='annee code secteur indicateur sexe valeur source'.split())
R = R[~R.indicateur.isin(['Code géographique', 'Marocains', 'Étrangers', 'Etrangers'])]      # nationalité : non prise
MEME = {'Population et ménages | Population municipale': 'Population municipale', 'Population municipale | Pop_municipale': 'Population municipale', 'Population et ménages | Ménage': 'Ménages', 'Ménages | Ménages population': 'Ménages', 'Population et ménages | Taille moyenne': 'Taille moyenne des ménages', 'Taille moyenne des ménages | Taille moyenne': 'Taille moyenne des ménages', 'Population': 'Population légale',
        "Taux d'occupation": "Nombre moyen de personnes par pièce d'habitation"}
R['indicateur'] = R.indicateur.replace(MEME)
# même mesure sous deux libellés : le nom commun sert à comparer 2014 et 2024 ; le libellé publié reste dans « indicateur »
def commun(e):
    e = e.replace('’', "'")
    for a, b in (('Répartition selon le groupe d\'âges quinquennal', 'Âge'), ('Âge quinquennal', 'Âge'), ('75 ans ou plus', '75 ans et plus'), ('Autres équipements ménagers | ', 'Équipement | '), ('Mode de cuisson fréquemment utilisé', 'Cuisson'), ('Combustible de cuisson utilisé', 'Cuisson'), ('Bois énergie', 'Bois'),
                 ("Niveau d'études dans l'enseignement général", "Niveau d'études"), ("Aucun niveau d'études", 'Néant'), ('Équipements de base du logement', 'Confort'), ('Disponibilité des éléments essentiels de confort', 'Confort'), ("Statut d'occupation du logement", "Statut d'occupation"),
                 ("Réseau public d'assainissement", 'Réseau public'), ('Camion de la commune / Camion privé', 'Camion commun ou privé'), ('État matrimonial des 15 ans et plus', 'État matrimonial'), ('Marié.e', 'Marié'), ('Divorcé.e', 'Divorcé'), ('Veuf.ve', 'Veuf'), ('Âge moyen singulier au mariage', 'Âge moyen au premier mariage'),
                 ('Type de logement | Logement de type rural', 'Type de logement | Logement rural'), ('Type de logement | Habitat sommaire', 'Type de logement | Maison sommaire ou bidonville'), ('Type de logement | Maison sommaire / Bidonville', 'Type de logement | Maison sommaire ou bidonville'), ('Type de logement | Villa / Étage de villa', 'Type de logement | Villa'),
                 ('Fécondité | Indice synthétique de fécondité', 'Fécondité'), ('Indicateur conjoncturel de fécondité', 'Fécondité'), ('Fécondité | Parité moyenne à 45-49 ans', 'Descendance finale des femmes'), ("Taux net d'activité", "Taux d'activité"), ("Taux d'activité des 15 ans et plus", "Taux d'activité"),
                 ('Ancienneté du logement', 'Âge du logement'), ('Entre 10 et 19 ans', '10-19 ans'), ('Entre 20 et 49 ans', '20-49 ans'), ('50 ans ou plus', '50 ans et plus'), ("Taux d'analphabétisme des 10 ans et plus", "Taux d'analphabétisme")): e = e.replace(a, b)
    return e
R['mesure'] = R.indicateur.map(commun); R = R.drop_duplicates(['annee', 'code', 'mesure', 'sexe', 'valeur'])
db = R[R.duplicated(['annee', 'code', 'indicateur', 'sexe'], keep=False)]; print('même indicateur, deux valeurs :', len(db)); print(db.groupby(['annee', 'indicateur', 'sexe']).size().head(20).to_string())
# noms de commune et de province
d, g = lire('242341', 0), lire('230057', 0); C = {}
for code, nom in [*zip(d.iloc[7:, 6], d.iloc[7:, 0]), *zip(g.iloc[5:, 0], g.iloc[5:, 1])]:
    c = re.sub(r'\D', '', str(code)).lstrip('0')
    if c: C.setdefault(c, re.sub(r"^(Commune|Province|Préfecture|Région|Arrondissement) (de l'|de |d')?|^(Province|Préfecture|Cercle)\s*:\s*|\s*\((Mun|Arr)\.?\)", '', str(nom).split(' (milieu')[0]).strip())
# même centre, code changé entre 2014 et 2024 (les cercles ont été redécoupés) : même province, même commune dans le code, même nom
import unicodedata, difflib
cle = lambda s: re.sub(r'[^a-z]', '', unicodedata.normalize('NFKD', str(s).lower()).encode('ascii', 'ignore').decode()).replace('ouled', 'oulad')
neuf = {c for c, n in noms.items() if 2024 in n}; lien = {}
for c in [c for c, n in noms.items() if 2024 not in n]:
    q = [k for k in neuf if 2014 not in noms[k] and k[:-6] == c[:-6] and difflib.SequenceMatcher(None, cle(noms[k][2024]), cle(noms[c][2014])).ratio() > .8]
    if len(q) == 1: lien[c] = q[0]
print('codes changés, reliés', len(lien), '| sans suite', [noms[c][2014] for c in noms if 2024 not in noms[c] and c not in lien])
R['code_publie'] = R.code; R['code'] = R.code.replace(lien)
R['centre'] = [noms[c].get(2024, noms[c].get(2014)) for c in R.code]; R['commune'] = [C.get(c[:-1]) for c in R.code]; R['province'] = [C.get(c[:-5]) for c in R.code]
R.to_parquet(S + '/base/maroc_centres_2014_2024.parquet')
print('centres', R.groupby('annee').code.nunique().to_dict(), '| aux deux dates', len(set(R[R.annee == 2014].code) & set(R[R.annee == 2024].code)), '| valeurs', len(R), R.groupby(['annee', 'secteur']).size().to_dict(), '| sans commune', R[R.commune.isna()].code.nunique(), '| sans province', R[R.province.isna()].code.nunique())
