"""Brique 11 : les recensements par quartier et village trouvés en ouvrant les sources repérées (fin 2026).
Usage : python3 -I b11_recolte.py <dossier de travail>
Lit neuf/nat5/f (Éthiopie 2007, Guinée 2014, Zimbabwe 2022, Botswana 2011, Côte d'Ivoire 2021, lieux du Niger et du Rwanda) et neuf/nat/f/STP (São Tomé et Príncipe 2012).
Écrit base/localites_nat5.parquet (population), base/mesures_nat5.parquet (logement, eau, énergie, école, emploi) et inv/controle_nat5.csv.
Règle : aucun chiffre corrigé. Chaque tableau est contrôlé par ses propres totaux ; une ligne qui ne tombe pas juste est gardée dans le fichier avec compte = False."""
import re, sys, os, glob, collections, unicodedata, difflib, pandas as pd
S = sys.argv[1]; N5 = S + '/neuf/nat5/f/'; LOC = []; MES = []; CTL = []
LOG, EAU, ECO, ECOLE, HAB, VIE = 'Logement et habitat précaire', 'Réseaux : eau, électricité, routes', 'Économie et emploi', 'École', 'Habitants', 'Conditions de vie'
lit = lambda p: open(p, errors='replace').read()
def loc(iso, an, src, nom, tot, h=None, f=None, men=None, log=None, niv='localité', parents=(), milieu='', controle='total juste'):
    LOC.append((iso, an, src, re.sub(r'\s+', ' ', nom).strip(' .:*'), niv, ' > '.join(p for p in parents if p), milieu, tot, h, f, men, log, controle))
def mes(iso, an, src, nom, niv, parents, milieu, sect, theme, cat, val, sexe, compte): MES.append((iso, an, src, nom, niv, ' > '.join(p for p in parents if p), milieu, sect, theme, cat, val, sexe, compte))
def ctl(pays, quoi, lignes, lu, officiel): CTL.append((pays, quoi, lignes, lu, officiel)); print(f'{pays} | {quoi} | {lignes} lignes | lu {lu:,} | officiel {officiel:,} | écart {lu - officiel:,}')

# ---------------------------------------------------------------- Éthiopie, recensement de 2007 (CSA), 21 volumes régionaux
ETH = N5 + 'ETH/rec2007/'; SE = 'CSA, recensement 2007'
nbe = lambda x: 0 if x in ('-', '–') else float(x.replace(',', '')) if '.' in x else int(x.replace(',', ''))
VAL = r'(?:\d[\d,]*(?:\.\d+)?|-)'
# colonnes de chaque tableau du logement : (secteur, thème, catégories dont la somme fait le total, colonnes de fin non comptées)
E8 = {
 '8.1': (LOG, 'type de logement', ['ordinaire', 'de fortune', 'mobile', 'autre'], []),
 '8.2': (LOG, 'murs', ['bois et boue', 'bois et chaume ou bois seul', 'pierre et boue', 'pierre et ciment', 'parpaings enduits', 'parpaings nus', 'briques', 'tôle', 'roseau ou bambou', 'briques de terre', 'autre'], []),
 '8.3': (LOG, 'toit', ['tôle', 'béton ou ciment', 'chaume', 'bois et boue', 'bambou ou roseau', 'bâche plastique', 'amiante', 'autre'], []),
 '8.4': (LOG, 'plafond', ['aucun', 'tissu', 'bambou ou roseau', 'aggloméré ou bois dur', 'parquet', 'planches', 'béton ou ciment', 'bâche plastique', 'autre'], []),
 '8.5': (LOG, 'sol', ['terre', 'bambou ou roseau', 'planches', 'parquet', 'chape de ciment', 'dalles plastiques', 'carreaux de ciment ou brique', 'céramique ou marbre', 'autre'], []),
 '8.6': (LOG, 'nombre de pièces', ['1', '2', '3', '4', '5', '6', '7', '8 et plus'], ['pièces au total', 'pièces par logement']),
 '8.7': (EAU, 'eau de boisson', ['robinet dans le logement', 'robinet dans la cour, privé', 'robinet dans la cour, partagé', 'robinet hors de la cour', 'puits ou source protégés', 'puits ou source non protégés', 'rivière, lac, mare'], []),
 '8.9': (EAU, 'toilettes', ['aucune', 'chasse d’eau privée', 'chasse d’eau partagée', 'latrine améliorée privée', 'latrine améliorée partagée', 'latrine à fosse privée', 'latrine à fosse partagée'], []),
 '8.11': (LOG, 'ménages par logement', ['1', '2', '3 et plus'], ['ménages au total', 'ménages par logement']),
 '8.12': (LOG, 'âge du logement', None, []),
 '8.13': (LOG, 'statut d’occupation', ['propriétaire', 'logé gratuitement', 'loué au kebele', 'loué à l’agence publique du logement', 'loué à une autre organisation', 'loué à un particulier', 'occupé contre complément de loyer'], []),
 '8.14': (LOG, 'cuisine', ['aucune', 'traditionnelle, dedans', 'traditionnelle, dehors', 'moderne, dedans', 'moderne, dehors'], []),
 '8.15': (LOG, 'cuisine (rural)', ['aucune', 'traditionnelle, dedans, privée', 'traditionnelle, dedans, partagée', 'traditionnelle, dehors, privée', 'traditionnelle, dehors, partagée', 'moderne, dedans, privée', 'moderne, dedans, partagée', 'moderne, dehors, privée', 'moderne, dehors, partagée'], []),
 '8.16': (EAU, 'combustible de cuisine (rural)', ['électricité', 'gaz', 'kérosène', 'charbon de bois', 'bois', 'bouse', 'biogaz', 'autre'], []),
 '8.17': (EAU, 'combustible de cuisine', ['électricité', 'gaz', 'kérosène', 'charbon de bois', 'bois', 'bouse', 'biogaz', 'autre'], []),
 '8.18': (EAU, 'salle d’eau', ['aucune', 'baignoire privée', 'baignoire partagée', 'douche privée', 'douche partagée', 'pièce vide pour se laver'], []),
 '8.19': (EAU, 'éclairage', ['électricité, compteur privé', 'électricité, compteur partagé', 'électricité sans compteur', 'solaire', 'lanterne', 'biogaz', 'lampe à pétrole', 'bougie', 'bois'], []),
 '8.20': (VIE, 'équipement', None, []),
 '8.21': (EAU, 'déchets', ['ramassés par la municipalité', 'ramassés par un privé', 'jetés en plein air', 'jetés à la rivière', 'enterrés ou brûlés', 'autre'], []),
 '8.23': (LOG, 'personnes par logement', ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10 et plus'], ['personnes au total', 'personnes par logement']),
 '8.24': (LOG, 'bétail dans la pièce où l’on dort (rural)', ['oui', 'non', 'pas de bétail'], [])}
TITRES = [('Type of Housing Unit', '8.1'), ('Material of Wall', '8.2'), ('Material of Roof', '8.3'), ('Material of Ceiling', '8.4'), ('Material of Floor', '8.5'), ('Number of Rooms', '8.6'), ('Source of Drinking', '8.7'), ('Toilet', '8.9'), ('Number of House?holds', '8.11'), ('Years Since', '8.12'),
          ('Tenure', '8.13'), ('Kitchen.*Rural', '8.15'), ('Kitchen', '8.14'), ('Fuel.*Rural', '8.16'), ('Fuel', '8.17'), ('Bathing', '8.18'), ('Lighting', '8.19'), ('Radio', '8.20'), ('Waste', '8.21'), ('Number of Persons', '8.23'), ('Livestock', '8.24')]     # le numéro change d'un volume à l'autre : c'est le titre qui décide
PLUSIEURS = {'8.16', '8.17'}                         # plusieurs réponses possibles : la somme dépasse le total, c'est normal
def genre(n):
    n = n.upper().strip()
    if re.search('COUNTRY TOTAL|ESPECIAL|SPECIAL ENUM', n): return 'hors zone'
    if re.search(r'REGION\b|CITY ADMIN\w*$|^DIRE DAWA|^HARARI', n) and not re.search('ZONE|WEREDA|TOWN|KEBELE', n): return 'région'
    if re.search(r'\bZONE(?: \d+)?$|^ZONE \d', n): return 'zone'
    if re.search(r'WER[EW]DA(?:$|\W)|SUB.?CIT', n): return 'wereda'
    return 'autre'
def eth_kebeles():
    for p in sorted(glob.glob(ETH + '*.pdf.txt')):
        bloc = None; blocs = collections.OrderedDict(); coupe = ''
        for l in lit(p).replace('\f', '\n').split('\n'):
            if re.search(r'(urban|rural) kebeles\s*(by sex)?\s*:?\s*2007\s*$', l, re.I): bloc = 'rural' if re.search('rural kebeles', l, re.I) else 'urbain'; blocs.setdefault(bloc, []); continue
            if bloc is None: continue
            m = re.match(r'^\s*(\S.*?)??\s{1,}((?:[\d,]+|-)(?:\s+(?:[\d,]+|-)){4})\s*$', l)
            if m:
                v = [nbe(x) for x in m[2].split()]
                if v[1] + v[2] != v[0] or (m[1] and re.search(r'(\d\s+){4}|Housing Census', m[1])): coupe = ''; continue     # numéro de page, questionnaire
                nom = (coupe + ' ' + (m[1] or '')).strip(); coupe = ''
                if nom and v[0]: blocs[bloc].append((nom, v))
            else: t = l.strip(); coupe = t if re.match(r"^[A-Z0-9 .,'()/&-]+$", t) and re.search('[A-Z]{2}', t) else ''
        for milieu, X in blocs.items():
            if len(X) < 3: continue
            garde = [True] * len(X); pile = []; pere = {}          # une ligne est un total si les suivantes s'additionnent exactement à elle (5 colonnes)
            for i in range(len(X) - 1, -1, -1):
                s = [0] * 5; k = len(pile); ok = None
                while k:
                    k -= 1; s = [a + b for a, b in zip(s, X[pile[k]][1])]
                    if s == X[i][1]: ok = k
                    if s[0] >= X[i][1][0]: break
                if ok is not None:
                    garde[i] = False
                    for j in pile[ok:]: pere[j] = i
                    del pile[ok:]
                pile.append(i)
            F = [i for i, g in enumerate(garde) if g]; ctl('ETH', f'{os.path.basename(p)[:5]} {X[0][0]} kebeles {milieu}', len(F), sum(X[i][1][0] for i in F), X[0][1][0])
            for i in F:
                ch = []; j = i
                while j in pere: j = pere[j]; ch.insert(0, X[j][0].strip())
                v = X[i][1]; loc('ETH', 2007, SE + ', population des kebeles', X[i][0], *v, niv='quartier (kebele urbain)' if milieu == 'urbain' else 'village (kebele rural)', parents=ch, milieu=milieu)
def eth_logement():
    tot = collections.Counter(); bon = collections.Counter()
    for p in sorted(glob.glob(ETH + '*.pdf.txt')):
        t = None; reg = zone = wer = ent = ''; num = ''; vu = set()
        for l in lit(p).replace('\f', '\n').split('\n'):
            m = re.match(r'^ *Table ?(\d+\.\d+)[ a-z]', l)
            if m:
                t = next((n for k, n in TITRES if re.search(k, l, re.I)), None) if m[1][:2] == '8.' and not re.search(r'\.{4}|…|\s\d{1,3}$', l) else None; num = m[1]; continue
            if re.search(r'kebeles\s*(by sex)?\s*:?\s*2007\s*$|A(PPENDIX|ppendix) I', l, re.I): t = None
            if t is None: continue
            m = re.match(r'^\s*(\S.*?)\s+(' + VAL + r'(?:\s+' + VAL + r')+)\s*$', l) if re.search(r'\d', l) else None
            if not m or not re.match(r"[A-Z(]", m[1]) or not re.search(r"[A-Z]{2}|^(Urban|Rural)", m[1]):
                x = l.strip()
                if x and not re.search(r'\d\d|[a-z]{3}|----', x) and re.match(r"[A-Z]", x) and re.search('[A-Z]{3}', x):     # titre d'entité seul sur sa ligne
                    ent = x; g = genre(x)
                    if g == 'région': reg, zone, wer = x, '', ''
                    elif g == 'zone': zone, wer = x, ''
                    elif g == 'wereda': wer = x
                continue
            nom = m[1].strip(); V = m[2].split()
            # le nom peut finir par un chiffre (« KEBELE 01 », « ZONE 3 ») : on compte les colonnes depuis la droite
            sect, th, cats, fin = E8[t]
            if t == '8.12': cats = ['moins de 5 ans', '5 à 9 ans', '10 à 14 ans', '15 à 19 ans', '20 ans et plus']
            if t == '8.20': cats = ['radio', 'sans radio', 'téléphone', 'sans téléphone', 'télévision', 'sans télévision']
            k = 9 if t == '8.20' else 1 + len(cats) + len(fin)
            if len(V) > k and all(re.fullmatch(r'\d{1,2}', x) for x in V[:-k]): nom += ' ' + ' '.join(V[:-k]); V = V[-k:]
            tot[t] += 1
            if len(V) != k: continue
            v = [nbe(x) for x in V]
            if t == '8.20':
                if abs(v[1] + v[2] - v[0]) > 2 or abs(v[4] + v[5] - v[3]) > 2 or abs(v[7] + v[8] - v[6]) > 2: continue
                vals = [v[1], v[2], v[4], v[5], v[7], v[8]]
            else:
                vals = v[1:1 + len(cats)]
                if t not in PLUSIEURS and abs(sum(vals) - v[0]) > len(cats): continue
            bon[t] += 1; mil = {'urban+rural': 'ensemble', 'urban': 'urbain', 'rural': 'rural'}.get(nom.lower().replace(' ', ''))
            if mil: lieu, niv = ent, genre(ent)
            else:
                lieu = nom; niv = genre(nom); mil = 'rural' if '(rural)' in th else 'urbain'
                if niv == 'région': reg, zone, wer = nom, '', ''
                elif niv == 'zone': zone, wer = nom, ''
                elif niv == 'wereda': wer = nom
                elif niv == 'autre': niv = 'ville'
            par = {'région': (), 'zone': (reg,), 'wereda': (reg, zone)}.get(niv, (reg, zone, wer)); cle = (th, par, lieu, mil)
            if cle in vu: continue
            vu.add(cle)
            # compté : les villes ; les weredas en « ensemble » (région) et, pour les tableaux seulement ruraux, les weredas ruraux. Les totaux et le détail urbain/rural restent au fichier.
            c = niv == 'ville' or niv == 'wereda' and (mil == 'ensemble' or '(rural)' in th or 'SUB' in lieu)
            for a, b in zip(['total'] + cats, [v[0]] + vals): mes('ETH', 2007, f'{SE}, tableau {num}', lieu, niv, par, mil, sect, th.replace(' (rural)', ''), a, b, 'ensemble', c and a != 'total')
    CTL.append(('ETH', 'lignes de logement dont la somme tombe juste', sum(tot.values()), sum(bon.values()), sum(tot.values())))
    print('ETH logement : lignes justes / lues par tableau', {t: f'{bon[t]}/{tot[t]}' for t in tot})

# ---------------------------------------------------------------- Zimbabwe, recensement de 2022 : wards
def zimbabwe():
    L = lit(glob.glob(N5 + 'ZWE/lation*.txt')[0]).replace('\f', '\n').split('\n'); SZ = 'ZIMSTAT, recensement 2022, population et ménages par ward'
    i4 = [i for i, l in enumerate(L) if re.match(r'\s*4\.\s+Population Distribution by District', l)][-1]; i5 = [i for i, l in enumerate(L) if re.match(r'\s*5\.\s+Number of Households by District', l)][-1]
    i6 = next(i for i in range(i5, len(L)) if 'Table 1.1: Highlights' in L[i]); V = r'([\d,]+|-)'; P = r'\b((?:Mashonaland|Matabeleland) \w+|Bulawayo|Manicaland|Masvingo|Midlands|Harare)\b'
    A = []; prov = tit = att = None; W = []
    for l in L[i4 + 1:i5]:
        m = re.match(r'\s*' + P + r'( Province)?\s*$', l)
        if m: prov = m[1]; continue
        m = re.match(r'\s*(Ward\s*\S+|Total)?\s*' + V + r'\s+' + V + r'\s+' + V + r'\s*$', l)
        if m and (m[1] or att):
            n = m[1] or att; att = None; v = [nbe(x) for x in m.groups()[1:]]
            if n == 'Total': A.append((prov, tit, v, W)); W = []; tit = None
            else: W.append((n.split()[-1].lstrip('0'), v))
        elif m := re.match(r'\s*(Ward\s*\d+|Total)\s*$', l):
            if m[1] != 'Total' or W: att = m[1]
        elif re.search(r'[A-Za-z]{3}', l) and not re.search(r'Male|Population|^\s*Total', l): tit = ((tit + ' ') if tit and 'District' not in tit else '') + l.strip()
    B = {}; W = []
    for l in L[i5 + 1:i6]:
        m = re.match(r'\s*(\S.*?)??\s+(\d{1,3}|Total)\s+([\d,]+)\s+([\d,]+)(?:\s+(\d+\.\d|\d+))?\s*$', l)
        if m and m[2] == 'Total': B[sum(w[1] for w in W)] = W; W = []
        elif m: W.append((m[2], nbe(m[3]), nbe(m[4])))
    if W: B[sum(w[1] for w in W)] = W
    n = 0
    for prov, tit, T, W in A:
        d = re.sub(r'^(Mashonaland|Matabeleland) \w+ ', '', tit.replace(' District', '')); men = {w: (p, h) for w, p, h in B.get(T[2], [])}; juste = [sum(w[1][k] for w in W) for k in range(3)] == T
        for w, v in W:
            mh = men.get(w); loc('ZWE', 2022, SZ, f'{d}, ward {w}', v[2], v[0], v[1], mh[1] if mh and mh[0] == v[2] else None, None, 'ward', (prov, d), '', 'total juste' if juste else 'total faux'); n += 1
    ctl('ZWE', 'wards 2022', n, sum(x[7] for x in LOC if x[0] == 'ZWE'), 15178979)

# ---------------------------------------------------------------- Guinée, recensement de 2014 : quartiers et districts (Annuaire MATD 2017)
def guinee():
    import pdfplumber; SG = 'Annuaire MATD 2017 (INS, RGPH 2014), population des quartiers et districts'; NB = r'\d{1,3}(?: \d{3})*|\d+'
    CENT = [(60, 184), (184, 298), (298, 411), (411, 540)]; col = lambda x: next((i for i, (a, b) in enumerate(CENT) if a <= x < b), None); flux = []; cour = None
    with pdfplumber.open(N5 + 'GIN/Annuaire_MATD_2017.pdf') as d:
        for ip in range(143, 174):
            lig = {}
            for w in sorted(d.pages[ip].extract_words(x_tolerance=1.5), key=lambda w: w['top']):
                y = (w['top'] + w['bottom']) / 2; k = next((q for q in lig if abs(q - y) < 2.5), y); lig.setdefault(k, []).append((w['x0'], w['x1'], w['text']))
            titres = []; num = []; txt = []
            for y, l in sorted(lig.items()):
                l.sort(); s = ' '.join(t for *_, t in l)
                if s.startswith('Tableau'): m = re.search(r'Tableau II\.(\d+) ?: .*Préfecture (?:de la|de|du|d.) ?(.*?) au RGPH', s); titres.append((y, m[2] if m and 9 <= int(m[1]) <= 42 else None)); continue
                if re.search(r'Source ?:|Annuaire statistique|Bureau de strat', s): continue
                g = []
                for x0, x1, t in l:
                    if g and x0 - g[-1][1] < 5.5 and not (re.fullmatch(NB, g[-1][2]) and not re.fullmatch(r'\d{3}', t)) and not (re.fullmatch(r'[\d ]+', t) and not re.fullmatch(r'[\d ]+', g[-1][2]) and x0 - g[-1][1] > 4): g[-1] = (g[-1][0], x1, g[-1][2] + ' ' + t)
                    else: g.append((x0, x1, t))
                for a in g: (num if re.fullmatch(NB, a[2]) else txt).append((y,) + a)
            for (y0, c), (y1, _) in zip([(0, cour)] + titres, titres + [(9e9, None)]):
                cour = c
                if not c: continue
                for k in range(4):
                    N = sorted((y, v) for y, a, b, v in num if y0 < y < y1 and col((a + b) / 2) == k); X = sorted((y, v) for y, a, b, v in txt if y0 < y < y1 and col(a) == k)
                    noms = collections.defaultdict(list); seul = {y for y, _ in N if not any(abs(y - q) < 2.6 for q, _ in X)}
                    for q, v in X:                              # nom coupé sur 2 ou 3 lignes : rattaché au nombre le plus proche
                        z = sorted((abs(y - q) - (0 if abs(y - q) < 2.6 else 6 if y in seul else 0), y) for y, _ in N)
                        if z and z[0][0] < 14: noms[z[0][1]].append((q, v))
                    for y, v in N: flux.append((c, ' '.join(b for _, b in sorted(noms[y])), int(v.replace(' ', '')), len(v) > 5 and ' ' not in v))
    deja = set(); grp = []; n = bons = faux = 0; pop = off = 0
    for pref, nom, v, brut in flux:
        t = re.match(r'(?:T ?otal|T(?:ot)?\.|TOTAL)\s*(.*)', nom)
        if not t:
            if nom or not brut: grp.append((nom, v))             # le nombre géant sans nom de Kindia (540446) n'est pas un quartier
            continue
        g = []; [g.append(x) for x in grp if x not in g]          # un quartier écrit deux fois de suite (Lomou) : une seule fois
        ok = sum(x[1] for x in g) == v; bons += ok; faux += not ok; pop += sum(x[1] for x in g); off += v
        g = [x for x in g if (pref, t[1], x) not in deja]; deja.update((pref, t[1], x) for x in g)      # une sous-préfecture imprimée deux fois : une seule fois
        for a, b in g:
            if a: loc('GIN', 2014, SG, a, b, niv='quartier ou district', parents=(pref, t[1].strip()), controle='total juste' if ok else 'total faux'); n += 1
        grp = []
    ctl('GIN', f'quartiers et districts, {bons} totaux justes, {faux} faux', n, pop, off)

# ---------------------------------------------------------------- São Tomé et Príncipe, recensement de 2012 : localités
def saotome():
    L = lit(S + '/neuf/nat/f/STP/localites_2012.txt').split('\f'); SP = 'INE São Tomé e Príncipe, recensement 2012 par localité'; HF = ['hommes', 'femmes']
    def x2(c): return [(a, s) for a in c for s in HF]
    T = {'2': (32, 40, HAB, 'âge', x2(['0 à 14 ans', '15 à 64 ans', '65 ans et plus']), 't'),
         '6': (69, 77, ECOLE, 'lecture et écriture, 5 ans et plus', x2(['sait lire et écrire', 'sait seulement lire', 'ne sait ni lire ni écrire']), 'hf'),
         '7': (78, 86, ECOLE, 'fréquentation scolaire, 3 ans et plus', x2(['fréquente', 'a fréquenté', 'jamais fréquenté']), 'hf'),
         '8': (87, 95, ECO, 'activité, 10 ans et plus', x2(['occupé', 'chômeur', 'inactif']), 'hf'),
         '12': (122, 131, ECO, 'secteur d’activité', ['primaire', 'secondaire', 'tertiaire', 'ne sait pas'], 't'),
         '14': (141, 150, LOG, 'occupation des logements', ['particulier occupé', 'particulier fermé', 'usage occasionnel', 'collectif', 'vacant'], 't'),
         '15': (151, 158, LOG, 'taille du ménage', [str(i) for i in range(1, 10)] + ['10 et plus'], 't'),
         '16': (159, 167, LOG, 'murs', ['maçonnerie', 'bois de construction', 'bois de récupération', 'préfabriqué', 'palmes ou bambou', 'tôle', 'autre'], 't'),
         '17': (168, 176, EAU, 'eau de boisson', ['autre', 'réseau public', 'source dans la propriété', 'source hors de la propriété', 'rivière', 'eau de pluie', 'camion-citerne', 'eau minérale', 'forage'], 't'),
         '19': (186, 194, EAU, 'toilettes', ['salle de bains privée', 'salle de bains partagée', 'latrine améliorée', 'latrine simple', 'trou dans la propriété', 'aucune'], 't'),
         '21': (204, 212, EAU, 'combustible de cuisine', ['bois', 'kérosène', 'charbon de bois', 'gaz', 'autre', 'ne cuisine pas'], 't'),
         '22': (213, 221, EAU, 'électricité', ['oui', 'non'], 't'),
         '23': (222, 230, VIE, 'équipement', ['radio', 'télévision', 'antenne', 'téléphone fixe', 'téléphone mobile', 'ventilateur', 'lecteur DVD'], ''),
         '23a': (231, 239, VIE, 'équipement', ['ordinateur', 'ordinateur avec internet', 'lave-linge', 'réfrigérateur', 'climatiseur', 'voiture', 'moto'], ''),
         '25': (249, 257, VIE, 'type de ménage', ['personne seule', 'monoparental', 'nucléaire', 'couple', 'monoparental élargi', 'autre'], 't')}
    N = r'(?:\d{1,3}(?:\.\d{3})+|\d+)'
    def lire(a, b, k):
        R = []
        for p in range(a, b + 1):
            for l in L[p - 1].split('\n'):
                m = re.match(r'^\s*(.*?\S)\s+(' + N + r'(?:\s+' + N + r'){%d})\s*$' % (k - 1), l)
                if m and re.search(r'[A-Za-zÀ-ú]{2}', m[1]): R.append((re.sub(r'\s+', ' ', m[1]), [int(x.replace('.', '')) for x in m[2].split()]))
        return [x for x in R if x[0].startswith('TOTAL')][0][1], [x for x in R if not x[0].startswith('TOTAL')]
    net = lambda s: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())
    pays, base = lire(23, 31, 3); ordre = ['Lobata', 'Lembá', 'Mé-Zóchi', 'Água Grande', 'Cantagalo', 'Caué', 'Príncipe']; di = 0; dis = []; avant = ''
    for i, (n, v) in enumerate(base):                          # chaque district recommence à A : repris au retour de l'ordre alphabétique
        q = net(n)[:1]
        if i and avant >= 'v' and (q == 'a' or n.startswith('3 de')): di += 1
        dis.append(ordre[di]); avant = net(n)[:1]
        loc('STP', 2012, SP, n, *v, niv='localité', parents=(dis[-1],), controle='total juste' if v[1] + v[2] == v[0] else 'total faux')
    print('STP districts', {d: sum(v[0] for (n, v), e in zip(base, dis) if e == d) for d in ordre}); ctl('STP', 'localités 2012', len(base), sum(v[0] for _, v in base), pays[0])
    for t, (a, b, sect, th, cats, mode) in T.items():
        tete = 2 if mode == 'hf' else 1; P_, X = lire(a, b, tete + len(cats)); som = [sum(c) for c in zip(*[x[1] for x in X])]
        ctl('STP', f'tableau {t} {th}', len(X), sum(som), sum(P_))
        # même ordre que le tableau 1 : on aligne les deux listes (noms abrégés d'un tableau à l'autre)
        m, n = len(X), len(base); INF = 1e9; from_ = {}; C = [0.4 * j for j in range(n + 1)]
        for i in range(1, m + 1):
            D = [INF] * (n + 1); D[0] = i * 0.9; from_[i, 0] = 'h'
            for j in range(max(1, i - 30), min(n, i + 30) + 1):
                u, w = net(X[i - 1][0]), net(base[j - 1][0]); c = 0 if u == w else 1 - difflib.SequenceMatcher(None, u, w).ratio()
                D[j], from_[i, j] = min((C[j - 1] + c, 'd'), (D[j - 1] + 0.4, 'g'), (C[j] + 0.9, 'h'))
            C = D
        i, j = m, n; lien = {}
        while i > 0:
            f = from_.get((i, j), 'h')
            if f == 'd': lien[i - 1] = j - 1; i -= 1; j -= 1
            elif f == 'g': j -= 1
            else: i -= 1
        for i, (nom, v) in enumerate(X):
            j = lien.get(i); nom2, d = (base[j][0], dis[j]) if j is not None else (nom, ''); vals = v[tete:]
            if mode == 'hf':
                ok = sum(vals[0::2]) == v[0] and sum(vals[1::2]) == v[1]
            else: ok = mode == '' or sum(vals) == v[0]
            if th == 'âge' and j is not None and v[0] != base[j][1][0]: ok = False
            for q, y in zip(cats, vals): mes('STP', 2012, f'{SP}, tableau {t}', nom2, 'localité', (d,), '', sect, th, q[0] if isinstance(q, tuple) else q, y, q[1] if isinstance(q, tuple) else 'ensemble', ok and not isinstance(q, tuple))
            if isinstance(cats[0], tuple):
                for k in range(0, len(cats), 2): mes('STP', 2012, f'{SP}, tableau {t}', nom2, 'localité', (d,), '', sect, th, cats[k][0], vals[k] + vals[k + 1], 'ensemble', ok)

# ---------------------------------------------------------------- Botswana, recensement de 2011 : indicateurs par village (une brochure par district)
def botswana():
    import subprocess; D = N5 + 'BWA/ind2011/'; SB = 'Statistics Botswana, recensement 2011, Selected Indicators for Villages and Localities'; os.makedirs(D + 'dem', exist_ok=True)
    A3 = lambda t: [f'{t} : chasse d’eau', f'{t} : latrine améliorée', f'{t} : latrine à fosse', f'{t} : toilettes sèches']
    ECL = ['électricité du réseau', 'essence', 'diesel', 'solaire', 'gaz', 'biogaz', 'bois', 'pétrole lampant', 'bougie', 'autre']; CUI = ECL[:8] + ['bouse', 'charbon', 'déchets de récolte', 'charbon de bois', 'autre']
    # titre -> (secteur, thème, catégories, colonnes avant, colonnes après) ; contrôle : la somme des catégories = le total imprimé
    G = [(r'Lighting', EAU, 'éclairage', ECL, 1, 0), (r'Cooking', EAU, 'combustible de cuisine', CUI, 1, 0),
         (r'Sanitation|Toilet', EAU, 'toilettes', A3('privées') + A3('communes') + A3('chez le voisin'), 1, 1),
         (r'Water', EAU, 'eau', ['robinet dans le logement', 'robinet dans la cour', 'robinet du voisin', 'borne commune', 'camion-citerne', 'puits', 'forage', 'rivière', 'barrage ou mare', 'eau de pluie', 'source', 'autre'], 1, 1)]
    NBR = lambda x: 0 if x in ('-', '–') else float(x) if re.fullmatch(r'\d+\.\d+', x) else int(x.replace(' ', '').replace(',', '')) if re.fullmatch(r'[\d ,]+', x) else None
    vus = set(); bil = collections.Counter()
    for pdf in sorted(glob.glob(D + '*.pdf')):
        nomf = os.path.basename(pdf)[:-4]; dist = re.sub(r'_District.*|_2015|^Pop_Indicators_', '', nomf).replace('_', ' ').strip(); taille = subprocess.run(['pdfinfo', '-f', '8', '-l', '8', pdf], capture_output=True, text=True).stdout; m = re.search(r'size:\s+([\d.]+) x ([\d.]+)', taille); W, H = int(float(m[1])), int(float(m[2]))
        for c, x in (('g', 0), ('d', W // 2)) if W > H else (('g', 0),):           # deux pages imprimées côte à côte : on coupe au milieu
            q = f'{D}dem/{nomf}.{c}.txt'
            if not os.path.exists(q): subprocess.run(['pdftotext', '-layout', '-x', str(x), '-y', '0', '-W', str(W // 2 if W > H else W), '-H', str(H), pdf, q])
            for page in lit(q).split('\f'):
                L = [l for l in page.split('\n') if l.strip()]; I = [i for i, l in enumerate(L) if re.search(r'^\W*Table +\d+ ?[A-Za-z]? ?[:.]', l) and not re.search(r'\.{4}|\s\d{1,2}$', l)]
                for a, b in zip(I, I[1:] + [len(L)]):
                    tit = ' '.join(L[a:a + 2]); T = re.search(r'Table +(\d+ ?[A-Za-z]?)', tit)[1]
                    pop = re.search(r'Population (Size|Growth)', tit, re.I); emp = re.search('Employment', tit, re.I); alf = re.search('Litera', tit, re.I); g = next((z for z in G if re.search(z[0], L[a], re.I)), None)
                    if not (pop or emp or alf or g): continue
                    for l in L[a + 1:b]:
                        m = re.match(r"^\s*([A-Z][A-Za-z'’/().& -]*?(?: ?\d)?)\s{2,}([\d., –-]+)$", l.rstrip())
                        if not m or re.match(r'(Total|Male|Village|Source|All)', m[1]): continue
                        for V in ([NBR(x.strip()) for x in re.split(r'\s{2,}', m[2].strip())], [NBR(x) for x in m[2].split()]):       # « 2 728 » : espace des milliers, essayé d'abord
                            if None in V: continue
                            nom = m[1].strip(); mm = lambda *a: mes('BWA', 2011, f'{SB}, tableau {T}', nom, 'localité', (dist,), '', *a)
                            if pop and len(V) >= 6 and V[0] + V[1] == V[2] and V[3] + V[4] == V[5] and V[5] > 0:
                                if (dist, nom, 'pop') not in vus: loc('BWA', 2001, SB, nom, V[2], V[0], V[1], niv='localité', parents=(dist,)); bil['population 2001'] += 1; vus.add((dist, nom, 'pop'))
                                break
                            if emp and len(V) >= 9 and V[0] + V[1] == V[2] and V[3] + V[4] == V[5] and V[6] + V[7] == V[8]:
                                if (dist, nom, 'emp') not in vus:
                                    for q_, v in (('occupé', V[2]), ('cherche un emploi', V[5]), ('population active', V[8])): mm(ECO, 'activité', q_, v, 'ensemble', True)
                                    vus.add((dist, nom, 'emp')); bil['emploi'] += 1
                                break
                            if alf and len(V) >= 6 and V[0] + V[1] == V[2] and V[3] + V[4] == V[5] and V[5] <= V[2]:
                                if (dist, nom, 'alf') not in vus: mm(ECOLE, 'alphabétisation', 'population interrogée', V[2], 'ensemble', True); mm(ECOLE, 'alphabétisation', 'sait lire et écrire', V[5], 'ensemble', True); vus.add((dist, nom, 'alf')); bil['alphabétisation'] += 1
                                break
                            if g and not (pop or emp or alf):
                                _, sect, th, cats, av, ap = g; k = av + len(cats) + ap
                                if len(V) not in (k, k + 1): continue
                                v = V[av:av + len(cats)]; tt = V[av + len(cats)] if ap else V[0]
                                ok = sum(v) == tt if th not in ('eau', 'toilettes') else 0.98 * V[0] <= sum(v) <= V[0] if th == 'eau' else 0 < sum(v) <= V[0]      # eau : les réponses font le total des ménages ; toilettes : aucun total qui tombe juste, gardé mais pas compté
                                if ok and V[0] and all(isinstance(z, int) for z in v):
                                    if (dist, nom, th) not in vus:
                                        mm(sect, th, 'total', V[0], 'ensemble', False); [mm(sect, th, q_, z, 'ensemble', th != 'toilettes') for q_, z in zip(cats, v)]; vus.add((dist, nom, th)); bil[th] += 1
                                    break
                        else: bil['lignes refusées (somme fausse ou colonnes différentes)'] += 1
    print('BWA', len({(d, n) for d, n, _ in vus}), 'villages', dict(bil))

# ---------------------------------------------------------------- Côte d'Ivoire, recensement de 2021 : sous-préfectures et communes (Abidjan : communes)
def cotedivoire():
    P = lit(N5 + 'CIV/RGPH2021-RESULTATS-GLOBAUX-VF.pdf.txt').replace('’', "'").split('\n'); SC = "ANStat (INS), RGPH 2021, résultats globaux"; W = []; dep = ''; tot = nat = 0; faux = []
    X = r'(\d{1,3}(?: \d{3})*)'; R = re.compile(r'^(\s*)(\S.*?)\s{2,}' + X + r'\s{2,}' + X + r'\s{2,}' + X + r'\s{2,}(\d{2,3})\s{2,}' + X + r'\s{2,}(\d+[.,]\d)\s*$'); k = lambda x: int(x.replace(' ', ''))
    for l in P:
        m = R.match(l)
        if not m: continue
        n = m[2].strip(); v = [k(m[3]), k(m[4]), k(m[5]), k(m[7])]
        if re.match(r'(?i)total', n) and W:
            # les valeurs imprimées sont des arrondis (redressement) : l'écart admis est d'une unité par ligne
            juste = all(abs(sum(w[1][j] for w in W) - v[j]) <= len(W) for j in range(4)); d = re.sub(r"(?i)^total (d[ée]partement )?", '', n)
            if not juste: faux.append((d, [sum(w[1][j] for w in W) for j in range(4)], v))
            for w, u in W: loc('CIV', 2021, SC, w, u[2], u[0], u[1], u[3], None, 'sous-préfecture', (d,), '', 'total juste' if juste else 'total faux')
            tot += v[2]; W = []
        elif re.match(r"(?i)(r[ée]gi?on|district|ensemble|c[ôo]te d'ivoire|total)", n):
            if re.match(r"(?i)(ensemble|c[ôo]te d'ivoire)", n): nat = v[2]
        else:
            q = re.split(r'\s{2,}', n); W.append((q[-1], v))
    if W: print('CIV reste', W[:5], len(W))
    for z in faux: print('CIV total faux', z)
    ctl('CIV', 'sous-préfectures 2021', sum(x[0] == 'CIV' for x in LOC), sum(x[7] for x in LOC if x[0] == 'CIV'), nat or 29389150)

# ---------------------------------------------------------------- Lieux placés : Niger (Répertoire national des localités), Rwanda (contour de chaque village)
def lieux():
    import sqlite3, struct, numpy as np, pyproj; q = sqlite3.connect(N5 + 'NER/hdx/loc.gpkg'); G = {'VA': 'village', 'H': 'hameau', 'CPT': 'campement', 'PE': "point d'eau", 'QT': 'quartier', 'Inconnu': 'inconnu'}
    d = pd.DataFrame(q.execute('select LocaliteRefName, Type, admin3RefName, admin3Pcode, Longitude_X, Latitude_Y, Date from REACH_Localites').fetchall(), columns='nom type parents code lon lat date'.split())
    d = d[d.type.isin(G)].assign(iso3='NER', type=lambda x: x.type.map(G), source='REACH / INS Niger, localités 21-10 (RENALOC 2012-2014), licence ODbL', surface_km2=None); d = d[d.lon.between(0, 16.1) & d.lat.between(11.6, 23.6)].drop_duplicates(['nom', 'code', 'lon', 'lat'])
    D = N5 + 'RWA/hf/v/Village_boundary'; b = open(D + '.dbf', 'rb').read(); n, h, r = struct.unpack('<IHH', b[4:12]); F = []; i = 32
    while b[i] != 13: F.append((b[i:i + 11].split(b'\0')[0].decode(), b[i + 16])); i += 32
    R = []
    for k in range(n):
        o = {}; p = h + k * r + 1
        for a, l in F: o[a] = b[p:p + l].decode('utf8', 'replace').strip(); p += l
        R.append(o)
    b = open(D + '.shp', 'rb').read(); p = 100; X = []
    while p < len(b):
        lg = struct.unpack('>i', b[p + 4:p + 8])[0] * 2; q0 = p + 8; typ = struct.unpack('<i', b[q0:q0 + 4])[0]; p += 8 + lg
        if typ not in (5, 15, 25): X.append((None, None, None)); continue
        np_, nt = struct.unpack('<2i', b[q0 + 36:q0 + 44]); de = list(struct.unpack(f'<{np_}i', b[q0 + 44:q0 + 44 + 4 * np_])) + [nt]; xy = np.frombuffer(b, '<f8', 2 * nt, q0 + 44 + 4 * np_).reshape(-1, 2); o0 = xy[0]; A = cx = cy = 0
        for u, v in zip(de, de[1:]):
            x, y = (xy[u:v] - o0).T; w = x[:-1] * y[1:] - x[1:] * y[:-1]; A += w.sum() / 2; cx += ((x[:-1] + x[1:]) * w).sum() / 6; cy += ((y[:-1] + y[1:]) * w).sum() / 6
        X.append((o0[0] + cx / A, o0[1] + cy / A, abs(A) / 1e6))
    assert len(X) == len(R) == n; w = pd.DataFrame(R); w[['x', 'y', 'surface_km2']] = np.array(X, float); w['lon'], w['lat'] = pyproj.Transformer.from_crs(pyproj.CRS.from_wkt(open(D + '.prj').read()), 4326, always_xy=True).transform(w.x.values, w.y.values)
    w = w[(w.village != '') & w.lon.between(28.8, 31) & w.lat.between(-3, -1)]; w = pd.DataFrame(dict(nom=w.village, type='village', parents=w.district + ' > ' + w.sector + ' > ' + w.cell, code=w.village_id, lon=w.lon, lat=w.lat, date='2006', iso3='RWA', source='NISR, limites des villages, édition 2006 (diffusé par le NHIC, ministère de la Santé)', surface_km2=w.surface_km2))
    print('RWA', len(w), 'villages', w.code.nunique(), 'codes, surface', round(w.surface_km2.sum()), 'km² (pays 26 338)')
    d = pd.concat([d, w], ignore_index=True); d['surface_km2'] = d.surface_km2.astype(float); d.to_parquet(S + '/base/lieux_places.parquet'); print(d.groupby(['iso3', 'type']).size().to_string())

def lance(f): globals()[f](); return LOC, MES, CTL
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    L_, M_, C_ = [], [], []
    with ProcessPoolExecutor(6, max_tasks_per_child=1) as e:
        for a, b, c in e.map(lance, ['eth_kebeles', 'eth_logement', 'zimbabwe', 'guinee', 'saotome', 'botswana', 'cotedivoire', 'lieux']): L_ += a; M_ += b; C_ += c
    l = pd.DataFrame(L_, columns='iso3 annee source nom niveau parents milieu population hommes femmes menages logements controle'.split()); m = pd.DataFrame(M_, columns='iso3 annee source lieu niveau parents milieu secteur theme categorie valeur sexe compte'.split())
    for c in 'hommes femmes menages logements'.split(): l[c] = l[c].astype('Int64')
    for c in 'iso3 source niveau milieu secteur theme categorie sexe'.split(): m[c] = m[c].astype('category')
    l.to_parquet(S + '/base/localites_nat5.parquet'); m.to_parquet(S + '/base/mesures_nat5.parquet'); pd.DataFrame(C_, columns='pays quoi lignes lu officiel'.split()).to_csv(S + '/inv/controle_nat5.csv', index=False)
    print(l.groupby(['iso3', 'niveau', 'controle']).population.agg(['size', 'sum']).to_string()); print(m.groupby(['iso3', 'niveau', 'compte'], observed=True).size().to_string())
