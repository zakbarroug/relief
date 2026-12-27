"""Brique 8 : les répertoires officiels de localités (recensements), réunis dans une seule table.
Usage : python3 b8_annuaires.py <dossier de travail>   (lit neuf/nat/f/<ISO3>, neuf/ansd/pages, écrit base/localites_recensees.parquet)
Une ligne = une localité (village, quartier, paroisse, îlot nommé…) x un recensement. Colonnes : population, hommes, femmes, menages quand la source les donne.
controle : 'somme juste' (hommes + femmes = total, écart nul), 'somme fausse' (écartée du compte : lecture douteuse), 'sans contrôle' (la source ne donne qu'un total)."""
import sys, re, glob, os, collections, pandas as pd
S = sys.argv[1]; F = S + '/neuf/nat/f/'; R = []; BILAN = {}
def nb(x):
    x = re.sub(r'[\s ,.]', '', x or ''); return int(x) if re.fullmatch(r'\d+', x) else (0 if x in ('-', '–', '') else None)
def aj(iso, an, src, nom, tot, h=None, f=None, men=None, niv='localité', parents=(), urbain=''):
    nom = re.sub(r'\s+', ' ', nom).strip(' .:-*'); 
    if len(nom) < 2 or tot is None or not re.search(r'[^\W\d_]', nom): return
    k = 'sans contrôle' if h is None or f is None else 'somme juste' if h + f == tot else 'somme fausse'
    R.append((iso, an, src, nom, niv, ' > '.join(p for p in parents if p)[:200], urbain, tot, h, f, men, k))
def lignes(p):
    for l in open(F + p, errors='replace'):
        l = l.rstrip('\n').replace('\f', ''); 
        if l.strip(): yield l
def coupe(l): return [x for x in re.split(r'\s{2,}', l.strip()) if x]
class Pile:                                         # parents retrouvés par le retrait des lignes
    def __init__(s): s.p = []
    def mets(s, ret, nom):
        while s.p and s.p[-1][0] >= ret: s.p.pop()
        q = [n for _, n in s.p]; s.p.append((ret, nom.strip())); return q
def elague(debut, pays, officiel):
    """Retire les lignes de total (région, commune…) : une ligne est un total si les lignes qui la suivent s'additionnent exactement à elle (population ET hommes).
    Preuve finale : la somme de ce qui reste, comparée à la population officielle du recensement."""
    X = R[debut:]; pile = []; garde = [True] * len(X); T = [x[7] for x in X]; H = [x[8] or 0 for x in X]
    for i in range(len(X) - 1, -1, -1):
        t = h = 0; k = len(pile)
        while k and t < T[i]: k -= 1; t += T[pile[k]]; h += H[pile[k]]
        if T[i] > 0 and t == T[i] and h == H[i] and len(pile) - k >= 1 and (len(pile) - k > 1 or T[i] >= 5000): garde[i] = False; del pile[k:]
        pile.append(i)
    R[debut:] = [x for x, g in zip(X, garde) if g]; s_ = sum(x[7] for x in R[debut:]); BILAN[pays] = (len(R) - debut, s_, officiel, round(100 * s_ / officiel, 1))
ret = lambda l: len(l) - len(l.lstrip())
NUM = r'(\d[\d ,.]*|-)'
def mali():
    reg = cer = com = ''
    for l in lignes('MLI/repvil09.txt'):
        m = re.match(r'\s*(REGION|CERCLE|DISTRICT|COM\.|COMMUNE|ARR)\b\.?(.*?)(?:\s{2,}|$)', l)
        if m:
            t = (m[1] + ' ' + m[2]).strip()
            if m[1] in ('REGION', 'DISTRICT'): reg, cer, com = t, '', ''
            elif m[1] == 'CERCLE': cer, com = t, ''
            else: com = t
            continue
        m = re.match(r'\s+(.+?)\s{2,}1\s+(U\b)?\s*(?:\*\*)?\s*((?:[A-Z]{1,4}\d+,?)+)?\s+(.*)$', l)
        if m:
            c = coupe(m[4]); n = [nb(x) for x in c[:5]]
            if len(n) == 5 and None not in n: aj('MLI', 2009, 'INSTAT, répertoire des villages RGPH 2009', m[1], n[2], n[0], n[1], n[3], 'quartier ou village' if m[2] else 'village', (reg, cer, com), 'urbain' if m[2] else 'rural')
def mali_1987():
    cer = arr = ''
    for l in lignes('MLI/repvil87.txt'):
        m = re.match(r'\s*(?:CERCLE\s*DE\s*:?\s*(\S.*?)\s{2,}\d*\s*)?ARRONDISSEMENT\s*DE\s*:?\s*(\S.*?)\s{2,}', l) or re.match(r'\s*CERCLE\s*DE\s*:?\s*(\S.*?)()\s{2,}', l)
        if m: cer = m[1] or cer; arr = m[2] or arr; continue
        m = re.match(r"\s*\S{1,4}\s+([A-Z][A-Z0-9 .'/\-()]+?)\s{2,}(?:[A-Z][A-Z0-9.,]*\s+)?(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*$", l)
        if m: aj('MLI', 1987, 'DNSI, répertoire des villages, recensement 1987 (scan)', m[1], int(m[6]), int(m[4]), int(m[5]), int(m[3]), 'village ou quartier', (cer, arr))
def burkina():
    com = ''; AD = {re.sub(r'\W', '', m).upper() for m in re.findall(r'(?m)^\s*(?:REGION|PROVINCE)\s*:?\s*(?:DE LA|DES|DU|DE L.|DE)?\s*([A-Z\-\' ]+?)\s*\.{4}', open(F + 'BFA/localites_2019.txt').read())} | {'PLATEAUCENTRAL', 'SUDOUEST', 'HAUTSBASSINS', 'BOUCLEDUMOUHOUN'}; vus = set()
    for l in lignes('BFA/localites_2019.txt'):
        c = coupe(l); 
        if len(c) < 8: continue
        n = [nb(x) for x in c[1:4]]
        if None in n: continue
        t = c[0].strip('"')
        if re.match(r'(REGION|PROVINCE|COMMUNE|ARRONDISSEMENT|BURKINA|Total|Rural|Urbain|ENSEMBLE)', t, re.I): com = t if re.match(r'COMMUNE|ARR', t) else com; continue
        if re.sub(r'\W', '', t).upper() in AD and n[2] > 60000: continue
        aj('BFA', 2019, 'INSD, fichier des localités RGPH 2019', t, n[2], n[0], n[1], None, 'secteur urbain' if t.startswith('SECTEUR') else 'village', (com,), 'urbain' if t.startswith('SECTEUR') else '')
def cameroun():
    dep = arr = urb = ''
    for l in lignes('CMR/villages_2005.txt'):
        m = re.match(r'\s*\d+\.\d+(?:\.\d+)?\.?\s*(DEPARTEMENT|ARRONDISSEMENT|DISTRICT)\s+(.*)', l)
        if m: 
            if m[1] == 'DEPARTEMENT': dep = 'DEPARTEMENT ' + m[2].strip()
            else: arr = m[1] + ' ' + m[2].strip()
            continue
        m = re.match(r'\s+(\S.*?)\s{3,}(\d+)\s+(\d+)\s+(\d+)\s*$', l)
        if not m or not arr or '....' in arr: continue
        if re.search(r'\b(VILLE|URBAIN)$', m[1]): urb = 'urbain'; continue
        if re.search(r'\bRURAL$', m[1]): urb = 'rural'; continue
        if arr and m[1].strip().upper() in arr.upper(): urb = ''; continue
        if re.match(r'(LAMIDAT|CANTON|SULTANAT)', m[1]) and int(m[2]) > 15000: continue      # chefferie entière : total de villages
        aj('CMR', 2005, 'BUCREP, répertoire des villages RGPH 2005', m[1], int(m[2]), int(m[3]), int(m[4]), None, 'quartier' if urb == 'urbain' else 'village', (dep, arr), urb)
def bissau():
    for p in sorted(glob.glob(F + 'GNB/*_2009.txt')):
        sect = ''; urb = ''; fini = False
        for l in lignes('GNB/' + os.path.basename(p)):
            if re.match(r'\s*Tabela 2', l): break
            m = re.match(r'\s*(\S.*?)\s{2,}(\d[\d ]*?)\s{2,}(\d[\d ]*?|-)\s{2,}(\d[\d ]*?|-)\s{2,}\d+,\d', l)
            if not m: continue
            t = m[1]
            if t.startswith('Sector'): sect = t; continue
            if re.search('- Urbano', t): urb = 'urbain'; continue
            if re.search('- Rural', t): urb = 'rural'; continue
            if re.match(r'Regi|Continente|Ilha|Insular|Total', t): continue
            aj('GNB', 2009, 'INE Guinée-Bissau, localités RGPH 2009', t, nb(m[2]), nb(m[3]), nb(m[4]), None, 'quartier' if re.search('Ba[ir]+[io]', t) else 'village', (os.path.basename(p)[:-9], sect), urb)
def gambie():
    P = Pile(); ok = False
    for l in lignes('GMB/settlements_2013.txt'):
        ok = ok or l.startswith('The Gambia')
        c = coupe(l); r = ret(l)
        if not ok or len(c) < 9 or re.match(r'(Settlement|Total|Table|Both|LGA|Name|The Gambia)', c[0]): continue
        t = re.match(r'[\d,]+', c[1]); q = P.mets(r, c[0])
        if t and r >= 2: aj('GMB', 2013, 'GBoS, localités recensement 2013', c[0], nb(t[0]), None, None, None, 'localité', q)
def soudan_sud():
    t = ''
    for l in lignes('SSD/boma_2008.txt'):
        m = re.match(r'\s*Table \d+:\s*(.+? State),\s*(.+? County),\s*(.+?)\s*$', l)
        if m: t = '' if '....' in l else (m[1], m[2], m[3]); continue
        m = re.match(r"\s*(\S.*?)\s{2,}(\d+)\s+(\d+)\s+(\d+)\s*$", l)
        if m and t and m[1] != 'Total': aj('SSD', 2008, 'NBS, population par boma 2008', m[1], int(m[4]), int(m[2]), int(m[3]), None, 'boma', t)
def botswana():
    for an, p, src in ((2022, 'BWA/localites_2022.txt', 'Statistics Botswana, villes, villages et localités 2022'), (2011, 'BWA/localites_2011.txt', 'Statistics Botswana, villes, villages et localités 2011')):
        dis = vil = ''
        for l in lignes(p):
            m = re.match(r'\s*(\d+(?:\s*-\s*\d+)?)\s*:\s*(.+?)\s{2,}' + r'([\d,]+|-)\s+([\d,]+|-)\s+([\d,]+|-)\s*$', l)
            if not m: continue
            n = [nb(m[i]) for i in (3, 4, 5)]; t = m[2]
            if 'Associated Localities' in t or not re.fullmatch(r'\d{3,}', m[1]): vil = re.sub(r' and Associated.*', '', t); continue
            aj('BWA', an, src, re.sub(r'^(Village|Town|City)\s+', '', t), *n, None, 'village ou localité', (vil,))
def kenya():
    P = Pile(); X = []
    for l in lignes('KEN/vol1_1999.txt'):
        m = re.match(r"(\s*)([A-Z][A-Z0-9 .'’/\-()&,]*?)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+[\d.,]+\s+[\d,]+\s*$", l)
        if m: X.append((len(m[1]), m[2], nb(m[5]), nb(m[3]), nb(m[4]), nb(m[6])))
    for k, (r, t, T, h, f, men) in enumerate(X):         # une ligne suivie d'une ligne plus en retrait est un total
        q = P.mets(r, t); suiv = X[k + 1][0] if k + 1 < len(X) else 0
        if suiv <= r and r >= 2 and T < 150000: aj('KEN', 1999, 'KNBS, recensement 1999, volume 1', t, T, h, f, men, 'sous-location', q[-3:])
def ouganda():
    for p in sorted(glob.glob(F + 'UGA/paroisses2014_*.txt')):
        P = Pile()
        for l in lignes('UGA/' + os.path.basename(p)):
            c = coupe(l); r = ret(l)
            if len(c) not in (5, 6) or r > 20: continue
            n = [nb(x) for x in c[1:5]]
            if None in n: continue
            q = P.mets(r, c[0])
            if r >= 2 and not re.search(r'Division$|District$|Sub ?-?County$|Town Council$|Municipality$|Region$|Municipal Council$', c[0], re.I): aj('UGA', 2014, 'UBOS, population par paroisse 2014', c[0], n[2], n[0], n[1], n[3], 'paroisse', q[-3:])
def tanzanie():
    d = ''
    for l in lignes('TZA/wards2022_1b.txt'):
        if '....' in l: continue
        m = re.match(r'\s*Table\s+\d+\.\s*0', l); d = '' if m else d
        m = re.match(r'\s*\d+\.\d+\s+([A-Z][A-Z \-\']+COUNCIL)', l); d = m[1].title() if m else d
        m = re.match(r"\s*\d+\.\s+(\S.*?)\s{2,}([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+\d+\s+([\d,]+)\s+[\d.]+\s*$", l)
        if m and d and not re.search(r'(District|Municipal|City|Town)$', m[1]): aj('TZA', 2022, 'NBS, population par ward 2022', m[1], nb(m[2]), nb(m[3]), nb(m[4]), nb(m[5]), 'ward', (d,))
def civ():
    for l in lignes('CIV/repertoire_1975.txt'):
        m = re.search(r"^\s*\d[\d ]{1,3}\s+([A-Z][A-Z'\- ]{2,}?)\s{2,}.*?([\d][\d. ]*\d|\d+)\s{2,}([\d][\d. ]*\d|\d+)\s{2,}([\d][\d. ]*\d|\d+)\s*$", l)
        if m: aj('CIV', 1975, 'recensement 1975, répertoire des localités (scan)', m[1], nb(m[4]), nb(m[2]), nb(m[3]), None, 'village')
def benin():
    for p in sorted(glob.glob(F + 'BEN/1979_*.txt')):
        com = ''
        for l in lignes('BEN/' + os.path.basename(p)):
            m = re.match(r'\s*(\d+)\s*[.,]\s*(\S.*?)\s{2,}(\d+)\s+(\d+)\s+(\d+[.,]\d+)\s*$', l)
            if not m: continue
            if re.match(r'C\.? ?[UR]', m[2]): com = m[2]; continue
            men, pop, t = int(m[3]), int(m[4]), float(m[5].replace(',', '.'))
            if men and abs(pop / men - t) <= .06: aj('BEN', 1979, 'INSAE, villages et quartiers, recensement 1979 (scan)', m[2], pop, None, None, men, 'quartier ou village', (os.path.basename(p)[5:-4], com))
def tunisie():
    import openpyxl
    s = openpyxl.load_workbook(F + 'TUN/secteurs_2024.xlsx', read_only=True)['Population']; C = collections.defaultdict(collections.Counter)
    for i, r in enumerate(s.iter_rows(values_only=True)):
        if i and r[9]: C[r[9], r[10], r[7], r[4]][r[14]] += int(r[20] or 0)
    for (k, a, b, g), c in C.items(): aj('TUN', 2024, 'INS, population par secteur 2024', str(a), c['M'] + c['F'], c['M'], c['F'], None, 'secteur (imada)', (g, b))
def maroc():
    import openpyxl
    w = openpyxl.load_workbook(F + 'MAR/douars_2014.xlsx', read_only=True); s = next(x for x in w.worksheets if (x.max_row or 0) > 1000)
    for i, r in enumerate(s.iter_rows(values_only=True, max_col=60)):
        if i < 4 or not r[0]: continue
        v = [x for x in r if x is not None]; p = r[8]
        if str(p).strip().isdigit(): aj('MAR', 2014, 'HCP, douars RGPH 2014', str(r[6]), int(p), None, None, None, 'douar', (str(r[1]), str(r[2]), str(r[4])), 'rural')
def togo():
    # INSEED, RGPH-5 2022, livret 1 : cantons, et QUARTIERS pour le Grand Lomé (préfectures du Golfe et d'Agoè-Nyivé) ; puis les villes (tableau à part)
    actif = quartier = ville = False; pref = com = coupee = ''; moitie = False
    for l in lignes('TGO/inseed_6616.txt'):
        if '....' in l: continue
        m = re.match(r"\s*Tableau\s+(\d+)\s*:(.*)", l)
        if m: actif = 'quartiers' in m[2] or 'cantons' in m[2]; quartier = 'quartiers' in m[2]; ville = 'villes' in m[2]; coupee = ''; continue
        if re.match(r'\s*(Distribution spatiale|[IVX]+\.\s|Carte \d)', l): actif = actif and 'Distribution' in l; continue
        m = re.search(r"préfecture\s+(?:de la|du|des|de|d['’])\s*([A-ZÉÈ][^()]*?)(?: par sexe|\(|$)", l)
        if m and actif: pref = m[1].strip(); continue
        if not actif: continue
        m = re.match(r"\s*(\S.*?)??\s{2,}(\d{1,3}(?: \d{3})*)\s{2,}(\d{1,3}(?: \d{3})*)\s{2,}(\d{1,3}(?: \d{3})*)\s*$", l)
        if not m:                                    # nom coupé en deux : première moitié avant les chiffres, seconde après
            t = l.strip()
            if moitie: R[-1] = R[-1][:3] + (R[-1][3] + ' ' + t,) + R[-1][4:]; moitie = False; continue
            coupee = '' if re.search(r'Sexe|Commune|COMMUNE /|Masculin', t) else t; continue
        nom = m[1] or coupee; moitie = not m[1]; coupee = ''
        if re.match(r'COMMUNE|LACS \d', nom): com = nom; moitie = False; continue
        if nom.startswith('TOTAL') or not nom: moitie = False; continue
        aj('TGO', 2022, 'INSEED, RGPH-5 2022, population par quartier et canton', nom, nb(m[4]), nb(m[2]), nb(m[3]), None, 'quartier' if quartier else 'canton', (pref, com))
def senegal():
    import csv
    for p in sorted(glob.glob(S + '/neuf/ansd/pages/*.csv')):
        for r in csv.reader(open(p, encoding='utf-8')):
            if len(r) == 11 and r[9].isdigit(): aj('SEN', int(r[10]), 'ANSD, population par quartier et village', r[4], int(r[9]), nb(r[7]), nb(r[8]), nb(r[6]), 'quartier ou village', (r[0], r[1], r[2], r[3]))
OFF = dict(togo=8095498, mali_1987=7696348, botswana=4384513, mali=14528662, burkina=20505155, cameroun=17463836, bissau=899080, gambie=1857181, soudan_sud=8260490, kenya=28686607, ouganda=34634650, tanzanie=61741120, tunisie=11972169, maroc=13415803)
if __name__ == '__main__':
    choix = sys.argv[2].split(',') if len(sys.argv) > 2 else None
    for fn in (mali, mali_1987, burkina, cameroun, bissau, gambie, soudan_sud, botswana, kenya, ouganda, tanzanie, civ, benin, tunisie, maroc, togo, senegal):
        n = len(R)
        if choix and fn.__name__ not in choix: continue
        try: fn()
        except Exception as e: print(fn.__name__, 'ERREUR', type(e).__name__, str(e)[:150])
        o = OFF.get(fn.__name__)
        if fn.__name__ in ('burkina', 'cameroun', 'bissau', 'botswana'): elague(n, fn.__name__, o)
        elif o: x = sum(r[7] for r in R[n:]); BILAN[fn.__name__] = (len(R) - n, x, o, round(100 * x / o, 1))
    T = pd.DataFrame(R, columns='iso3 annee source nom niveau parents milieu population hommes femmes menages controle'.split()).drop_duplicates()
    for k, v in BILAN.items(): print(k, 'localités %d | population lue %d | officielle %d | %.1f %%' % v)
    T.to_parquet(S + ('/base/localites_recensees.parquet' if not choix else '/neuf/nat/essai.parquet'))
    print(T.groupby(['iso3', 'annee', 'controle']).agg(n=('nom', 'size'), pop=('population', 'sum')).to_string()); print('total', len(T), 'pays', T.iso3.nunique())
