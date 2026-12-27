"""Brique 9 : tableaux officiels récupérés par lien direct (Ghana, Togo, Dakar, Antananarivo).
Usage : python3 b9_direct.py <dossier de travail>   (lit neuf/nat/f/<ISO3>/*.txt, écrit base/mesures_instituts.parquet : une ligne par valeur)
Règle : une ligne de tableau dont la somme ne retombe pas sur son total est écartée et comptée à l'écran, jamais corrigée.
Les pourcentages calculés sur des effectifs déjà gardés ne sont pas repris."""
import sys, re, collections, pandas as pd
S = sys.argv[1]; F = S + '/neuf/nat/f/'; V = []; BILAN = collections.Counter()
HAB, LOG, RES, VIE, QUA = 'Habitants', 'Logement et habitat précaire', 'Réseaux : eau, électricité, routes', 'Conditions de vie', 'Bâti et quartiers'
nb = lambda x: 0 if x.strip() in '-–' else int(re.sub(r'[ ,]', '', x))
def aj(*a): V.append(a)                                   # iso3 annee source lieu niveau parent milieu secteur indicateur categorie sexe valeur unite statut
def lignes(p): return [l.rstrip('\n').replace('\f', '') for l in open(F + p, errors='replace')]
MIL = {'all locality': 'ensemble', 'urban': 'urbain', 'rural': 'rural'}
REG = ['Western', 'Central', 'Greater Accra', 'Volta', 'Eastern', 'Ashanti', 'Western North', 'Ahafo', 'Bono', 'Bono East', 'Oti', 'Northern', 'Savannah', 'North East', 'Upper East', 'Upper West']
NOMS = {'Single building': 'Single building (Detached)', 'Multiple-storey': 'Multiple-storey (Detached)', 'Single building (Semi-': 'Single building (Semi-detached)', 'One-storey (Semi-': 'One-storey (Semi-detached)', 'Two-storey (Semi-': 'Two-storey (Semi-detached)', 'Multiple-storey (Semi-': 'Multiple-storey (Semi-detached)'}
def ghana_stock():
    src = 'GSS, recensement 2021, volume 3K'; on = False; s_ = [0] * 6; tot = None
    for l in lignes('GHA/vol3K_2021.txt'):
        if re.match(r'\s*TABLE 5\.\d+:', l): on = 'TABLE 5.1:' in l
        m = re.match(r'\s*(Total|%s)\s{2,}([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+[\d.]+\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s' % '|'.join(sorted(REG, key=len, reverse=True)), l)
        if not (on and m): continue
        v = [nb(m[k]) for k in range(2, 8)]
        if m[1] == 'Total': tot = v; continue
        s_ = [a + b for a, b in zip(s_, v)]
        for k, (sec, i, mil, u) in enumerate(((HAB, 'population', 'ensemble', 'personnes'), (HAB, 'population des ménages', 'ensemble', 'personnes'), (HAB, 'nombre de ménages', 'ensemble', 'ménages'), (LOG, 'nombre de maisons', 'ensemble', 'maisons'), (LOG, 'nombre de maisons', 'urbain', 'maisons'), (LOG, 'nombre de maisons', 'rural', 'maisons'))):
            aj('GHA', 2021, src, m[1], 'région', '', mil, sec, i, 'Total', 'ensemble', v[k], u, 'mesuré')
    BILAN[src, 'tableau 5.1 : les régions font le total'] = s_ == tot
def ghana(p, src, T):
    t = None; mil = 'ensemble'; tete = grp = ''; attente = ''
    for l in lignes(p):
        m = re.match(r'\s*TABLE (5\.\d+):', l)
        if m: t = m[1]; mil = 'ensemble'; grp = attente = ''; continue
        if t not in T or not l.strip(): continue
        s = l.strip(); m = re.match(r'(all locality|urban|rural)\b[ \w]*$', s, re.I)
        if m: mil = MIL[m[1].lower()]; attente = ''; continue
        c = re.findall(r'(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+\.\d|\d+|-)(?![\w,])', re.sub(r'^\s*\S.*?(?=\s{2,}[\d-])', '', l) if not re.match(r'\s+[\d-]', l) else l)
        nom = re.split(r'\s{2,}(?=[\d-])', s)[0] if not re.match(r'[\d-]', s) else ''
        if len(c) != 18:
            attente = '' if re.search(r'Region|Percent|North\b|East\b|Accra|Table|\d', s) else s; continue
        nom = nom or attente; 
        if not nom: BILAN[src, 'sans nom'] += 1; continue
        v = [nb(c[0])] + [nb(x) for x in c[2:]]; attente = ''
        if sum(v[1:]) != v[0]: BILAN[src, 'somme fausse'] += 1; continue
        if nom == 'Total' or nom.startswith('Total '): grp = nom
        BILAN[src, 'lignes justes'] += 1
        for r, x in zip(REG, v[1:]): aj('GHA', 2021, src, r, 'région', '', mil, T[t][0], T[t][1], NOMS.get(re.sub(r'\s+', ' ', nom), re.sub(r'\s+', ' ', nom)) if '3N' in src else re.sub(r'\s+', ' ', nom), 'ensemble', x, T[t][2], 'mesuré')
G = dict(zip('5.2 5.3 5.4 5.5 5.6 5.7 5.8 5.9 5.10 5.11 5.12 5.13'.split(), [(LOG, 'type de logement', 'logements'), (LOG, 'murs', 'logements'), (LOG, 'toit', 'logements'), (LOG, 'sol', 'logements'), (LOG, "statut d'occupation", 'logements'), (LOG, 'propriétaire du logement', 'logements'),
    (LOG, 'nombre de pièces', 'logements'), (LOG, 'nombre de chambres', 'logements'), (RES, 'éclairage', 'logements'), (VIE, 'énergie de cuisson', 'ménages'), (LOG, 'lieu de cuisine', 'ménages'), (LOG, 'salle de bain', 'ménages')]))
def togo():
    com = None; t = 0; blocs = {}
    for l in lignes('TGO/inseed_6622.txt'):              # livret 3 : 117 communes x groupes d'âges x milieu
        if '....' in l: continue
        m = re.match(r"\s*COMMUNE (?:DE LA |DES |DE |DU |D['’])?(\S.*?)\s*$", l)   # le nom est pris dans l'intertitre : le titre du tableau 100 dit « Binah 2 » pour Binah 1
        if m: com = m[1].title(); blocs[com] = []; continue
        m = re.match(r'\s*(\d+|\d+\s*-\s*\d+|85 et \+|ND|Total)\s{2,}(.*)$', l)
        if com and m:
            c = [x for x in re.split(r'\s{2,}', m[2].strip()) if x]
            if len(c) == 9: blocs[com].append((re.sub(r'\s', '', m[1]) if m[1] != '85 et +' else m[1], [nb(x) for x in c]))
    for com, L in blocs.items():
        tot = [v for a, v in L if a == 'Total'][-1:]; X = [(a, v) for a, v in L if a != 'Total']
        ec = max(abs(sum(v[k] for _, v in X) - tot[0][k]) for k in range(9)) if tot else 99; ok = ec <= 2      # Doufelgou 3 : 1 à 2 personnes d'écart dans la source; BILAN['Togo communes', 'juste' if ok else 'fausse'] += 1
        if not ok: continue
        for a, v in X + [('Total', tot[0])]:
            for k, (mil, sx) in enumerate((m_, s_) for m_ in ('urbain', 'rural', 'ensemble') for s_ in ('hommes', 'femmes', 'ensemble')):
                aj('TGO', 2022, 'INSEED, RGPH-5 2022, livret 3', com, 'commune', '', mil, HAB, "population par groupe d'âges", a, sx, v[k], 'personnes', 'mesuré' if not ec else "mesuré (écart de 1 ou 2 personnes dans la source)")
    BILAN['Togo communes', 'population'] = sum(x[11] for x in V if x[0] == 'TGO' and x[9] == 'Total' and x[6] == x[10] == 'ensemble')
    actif = ''
    for l in lignes('TGO/inseed_6616.txt'):              # livret 1 : villes, types de logement
        if '....' in l: continue
        m = re.match(r'\s*Tableau (\d+)\s*:', l)
        if m: actif = m[1]; continue
        m = re.match(r"\s*(\S.*?)\s{2,}(\d[\d ]*?)\s{2,}(\d[\d ]*?)\s{2,}(\d[\d ]*)$", l)
        if actif == '49' and m and m[1] != 'Total':
            v = [nb(m[k]) for k in (2, 3, 4)]; BILAN['Togo villes', v[0] + v[1] == v[2]] += 1
            if v[0] + v[1] == v[2]:
                for sx, x in zip(('hommes', 'femmes', 'ensemble'), v): aj('TGO', 2022, 'INSEED, RGPH-5 2022, livret 1', m[1], 'ville', '', 'urbain', HAB, 'population', 'Total', sx, x, 'personnes', 'mesuré')
    for r, v in {'Grand Lomé (DAGL)': (61037, 204693, 283320, 549050), 'Maritime sans Grand Lomé': (135684, 102773, 78401, 316858), 'Plateaux': (218622, 109879, 40310, 368811), 'Centrale': (93873, 35919, 26490, 156282), 'Kara': (117309, 43481, 34391, 195181), 'Savanes': (118696, 44445, 19064, 182205)}.items():
        assert sum(v[:3]) == v[3]
        for n, x in zip(('habitat traditionnel', 'habitat semi-moderne', 'habitat moderne'), v): aj('TGO', 2022, 'INSEED, RGPH-5 2022, livret 1', r, 'région', '', 'ensemble', LOG, 'type de logement', n, 'ensemble', x, 'ménages', 'mesuré')
def dakar():
    """Enquête ménages de référence du BRT (CUREM pour le CETUD, 2019) : les 4 départements de Dakar. Entêtes relus à l'œil dans le rapport."""
    T = {4: (LOG, 'type de logement', ['appartement dans immeuble', 'maison basse', 'maison à étages', 'autre']), 5: (LOG, 'toit', ['béton ou ciment', 'tuiles', 'zinc', 'autre']),
         6: (LOG, "statut d'occupation", ['propriétaire', 'hébergé gratuitement', 'locataire', 'autre', "logé par l'employeur"]), 7: (LOG, "mode d'acquisition", ['achat', 'héritage', 'don', 'autre']),
         8: (LOG, "durée d'occupation", ['moins de 10 ans', '10 à 19 ans', '20 à 29 ans', '30 ans et plus', 'ne sait pas car ancien']), 9: (LOG, "durée depuis l'acquisition", ['moins de 10 ans', '10 à 19 ans', '20 à 29 ans', '30 ans et plus', 'ne sait pas car ancien']),
         10: (LOG, 'nombre de pièces', ['1 à 2', '3 à 4', '5 à 6', 'plus de 6']), 13: (RES, 'eau courante', ['non', 'oui']), 14: (RES, 'réseau électrique', ['non', 'oui'])}
    t = 0
    for l in lignes('SEN/esrbrt_t1.txt'):
        if '....' in l: continue
        m = re.match(r'\s*Tableau (\d+)\s*:', l)
        if m: t = int(m[1]); continue
        m = re.match(r'\s*(Dakar|Guédiawaye|Pikine|Rufisque)\s+(.*%.*)$', l)
        if t in T and m:
            v = [float(x.replace(',', '.')) for x in re.findall(r'(\d+,\d+)%', m[2])]
            if len(v) != len(T[t][2]) or abs(sum(v) - 100) > .06: BILAN['Dakar', 'écartée'] += 1; print('Dakar écartée', t, l.strip()[:90]); continue
            BILAN['Dakar', 'juste'] += 1
            for n, x in zip(T[t][2], v): aj('SEN', 2019, 'CUREM pour le CETUD, enquête ménages ESRBRT', m[1], 'département', 'Dakar', 'urbain', T[t][0], T[t][1], n, 'ensemble', x, '% des ménages', 'estimé (enquête)')
def dakar_2015():
    """EMTASUD 2015 (SITRASS-CUREM pour le CETUD) : mêmes questions que 2019, d'où un avant et un après. Pourcentages lus sur la ligne « % » sous chaque département."""
    T = {'3.10': (LOG, 'nombre de pièces', ['1 à 2', '3 à 5', '6 à 8', 'plus de 8', 'non réponse']), '3.11': (LOG, "statut d'occupation", ['propriétaire', 'locataire', "logé par l'employeur", 'hébergé gratuitement', 'autre', 'non réponse']),
         '3.12': (LOG, 'murs', ['ciment', 'ciment et autres matériaux', 'autre', 'non réponse']), '3.13': (LOG, 'toit', ['béton ou ciment', 'tuiles', 'zinc', 'autre', 'non réponse']), '3.14': (RES, 'eau courante', ['oui', 'non', 'non réponse']),
         '3.20': (RES, 'réseau électrique', ['oui', 'non', 'non réponse']), '3.30': (LOG, "durée d'occupation", ['moins de 5 ans', '5 ans et plus', 'non réponse']), '3.34': (VIE, 'inondations du quartier', ['jamais', 'rarement', 'souvent', 'tous les jours ou presque', 'non réponse'])}
    t = dep = ''
    for l in lignes('SEN/cetud_9-CETUD-EMTASUD_RAPPORT-VF.txt'):
        m = re.match(r'\s*Tableau (\d\.\d+)\s*:', l)
        if m: t = m[1] if '....' not in l else ''; dep = ''; continue
        if re.match(r'\s*(Source|\*)', l): t = ''
        if t not in T: continue
        m = re.match(r'\s*(Dakar|Guédiawaye|Pikine|Rufisque|Total|Région)\s', l); dep = m[1] if m else dep
        if not dep or dep in ('Total', 'Région') or not (m if t in ('3.20', '3.30', '3.34') else re.match(r'\s*%', l)): continue
        v = [float(x.replace(',', '.')) for x in re.findall(r'(?<![\d,])(\d{1,2},\d)(?!\d)', l)][:len(T[t][2])]
        if len(v) != len(T[t][2]) or abs(sum(v) - 100) > .35: BILAN['Dakar 2015', 'écartée'] += 1; print('Dakar 2015 écartée', t, dep, l.strip()[:80]); continue
        BILAN['Dakar 2015', 'juste'] += 1
        for n, x in zip(T[t][2], v): aj('SEN', 2015, 'SITRASS-CUREM pour le CETUD, enquête ménages EMTASUD', dep, 'département', 'Dakar', 'urbain', T[t][0], T[t][1], n, 'ensemble', x, '% des ménages', 'estimé (enquête)')
def dakar_zones():
    """Zones de l'EMTASUD 2015 (41 strates, à peu près les communes) citées dans le texte. Relu phrase par phrase ; les phrases dont le code et le nom se contredisent ne sont pas prises."""
    Z = """toutes : statut d'occupation | propriétaire | Bargny 86, Rufisque Ouest 81, Rufisque Est 79
statut d'occupation | locataire | Grand Dakar 76, Grand Yoff 70, Biscuiterie 66, Médina 63
type de logement | maison basse | Yeumbeul Nord 72, Djidah Thiaroye Kao 71, Keur Massar 57
type de logement | maison à étages | Parcelles Assainies 71, Grand Yoff 44
murs | ciment | Bargny 99, Yène 99, Rufisque Est 98
murs | ciment et autres matériaux | Ngor 85, Médina 58, Tivaouane Diaksao 44
toit | béton ou ciment | Parcelles Assainies 98, Ngor 96, Golf Sud 93, Biscuiterie 93
toit | tuiles | Médina Gounass 69, Yeumbeul Sud 57, Tivaouane Diaksao 47
durée d'occupation | moins de 5 ans | Patte d'Oie 47, Tivaouane Peulh-Niagha 41
durée d'occupation | 5 ans et plus | Cambérène 88, Dieuppeul Derklé 91
R eau courante | oui | Hann Bel Air 100, Sicap Liberté 100, Golf Sud 100, Tivaouane Peulh-Niagha 48, Yène 56
R réseau électrique | oui | Cambérène 100, Hann Bel Air 100, Golf Sud 100
R coupures d'eau | rares | Mbao 89, Ngor 83, Mermoz Sacré-Cœur 76
R coupures d'eau | une fois par jour | Bargny 56, Rufisque Ouest 53
R coupures d'eau | une fois par semaine | Yène 48, Hann Bel Air 35, Biscuiterie 30
R manque d'éclairage cité | oui | Thiaroye-sur-Mer 98.8, Tivaouane Peulh-Niagha 95, Sangalkam 95
R manque de routes carrossables cité | oui | Fann-Point E-Amitié 8, Bambylor Sangalkam 97
R manque de transports en commun cité | oui | Parcelles Assainies 2, Thiaroye-sur-Mer 94
R enclavement cité | oui | Médina Gounass 92, Thiaroye-sur-Mer 83
V inondations du quartier | tous les jours ou presque | Diamaguène Sicap Mbao 50, Guinaw Rail 86, Thiaroye-sur-Mer 50
V inondations du quartier | jamais | Fann-Point E-Amitié 99
V manque de ressources pour se soigner | oui | Biscuiterie 22, Wakhinane Nimzatt 56
V accès à internet dans le logement | oui | Mermoz Sacré-Cœur 61, Sicap Liberté 57, Ngor 51
V trois repas par jour assurés | oui | Sicap Liberté 100, Ngor 99.7, Mermoz Sacré-Cœur 99.1"""
    for l in Z.replace('toutes : ', '').split('\n'):
        i, c, q = l.split(' | '); sec = {'R ': RES, 'V ': VIE}.get(i[:2], LOG); i = i[2:] if i[:2] in ('R ', 'V ') else i
        for x in q.split(', '):
            n, v = x.rsplit(' ', 1); aj('SEN', 2015, 'SITRASS-CUREM pour le CETUD, enquête ménages EMTASUD', n, 'commune', 'Dakar', 'urbain', sec, i, c, 'ensemble', float(v), '% des ménages', 'estimé (enquête, chiffre cité dans le texte)')
    on = False
    for l in lignes('SEN/cetud_10-CETUD-ESRBRT-TOME-2_VF.txt'):
        if re.match(r'\s*Tableau \d+\s*:', l): on = 'Tableau 63 ' in l and '....' not in l
        m = re.match(r'\s{2,}(\S.*?)\s{2,}(\d+,?\d*)\s{2,}(\d+,?\d*)\s{2,}(\d+,?\d*)\s{2,}(\d+,\d+)%\s*$', l)
        if on and m and m[1] != 'Total':
            f = lambda x: float(x.replace(',', '.'))
            for i, x, u, st in (('superficie', f(m[2]), 'km²', 'mesuré'), ('superficie du bâti', f(m[3]), 'km²', 'mesuré'), ('part du territoire à 300 m des transports', f(m[5]), '%', 'mesuré (emprise de 300 m)')): aj('SEN', 2019, 'CUREM pour le CETUD, étude ESRBRT, tome 2', m[1], 'commune', 'Dakar', 'urbain', RES if 'part' in i else QUA, i, '', 'ensemble', x, u, st)
            BILAN['Dakar', 'communes du BRT'] += 1
def ghana_districts():
    """Deux dossiers du recensement 2021 : ménages avec eau et toilettes de base, enfants pauvres. 261 districts ; le nom peut couler sur 2 ou 3 lignes."""
    R2 = sorted(REG, key=len, reverse=True); D = {}
    for f, tab, src, cols in (('GHA/eau_toilettes_districts.txt', 'TABLE 6.1', 'GSS, recensement 2021, dossier eau et toilettes', 5), ('GHA/enfants_vulnerables.txt', 'TABLE 2:', 'GSS, recensement 2021, dossier enfance', 4)):
        on = False; X = []
        for l in lignes(f):
            if tab in l: on = True; continue
            if not on or not l.strip(): continue
            if re.search(r'LIST OF|^\s*\d\.\s', l): break
            m = re.match(r'\s*(%s)\s{2,}(\S.*?)\s{2,}(\d[\d,]*(?:\s+\d[\d,]*){%d})\s*$' % ('|'.join(R2), cols - 1), l)
            if m: X.append([m[1], m[2], [nb(x) for x in m[3].split()]]); continue
            if X and not re.search(r'\d|Region|District|Households|Basic|All Local|GHANA STAT', l): X[-1][1] += ' ' + l.strip()
        ok = [x for x in X if (x[2][1] + x[2][2] == x[2][0] == x[2][3] + x[2][4] if cols == 5 else sum(x[2][:3]) == x[2][3])]
        BILAN[src, 'districts lus'] = len(X); BILAN[src, 'districts justes'] = len(ok); BILAN[src, 'somme'] = sum(x[2][0 if cols == 5 else 3] for x in ok)
        for x in X:
            if x not in ok: print('écarté', x)
        for r, d, v in ok:
            L = [(HAB, 'nombre de ménages', '', v[0], 'ménages'), (LOG, 'toilettes de base', 'avec', v[1], 'ménages'), (LOG, 'toilettes de base', 'sans', v[2], 'ménages'), (RES, 'eau de base', 'avec', v[3], 'ménages'), (RES, 'eau de base', 'sans', v[4], 'ménages')] if cols == 5 else [(VIE, 'enfants en pauvreté multidimensionnelle', a, x, 'enfants') for a, x in zip(('0-4 ans', '5-11 ans', '12-17 ans', '0-17 ans'), v)]
            for sec, i, c, x, u in L: aj('GHA', 2021, src, d, 'district', r, 'ensemble', sec, i, c, 'ensemble', x, u, 'mesuré')
def antananarivo():
    src = 'PIAA Antananarivo, fascicule 4 (2018)'; t = 0; vu = set(); D = [l for l in lignes('MDG/piaa_f4.txt')]
    for l in D:
        m = re.match(r'\s*(\d{1,3})\s{2,}(\S.*?)\s{2,}Arrondissement (I|II|III|IV|V|VI)\s{2,}(\d[\d ]*?)\s{2,}(\d[\d ]*)\s*$', l)
        if m and m[2] not in vu:
            vu.add(m[2])
            aj('MDG', 2017, src, m[2], 'quartier (fokontany)', 'Antananarivo > arrondissement ' + m[3], 'urbain', HAB, 'population', 'Total', 'ensemble', nb(m[4]), 'personnes', 'estimé (projection AGETIPA)')
            aj('MDG', 2017, src, m[2], 'quartier (fokontany)', 'Antananarivo > arrondissement ' + m[3], 'urbain', QUA, 'densité réelle (surface constructible)', '', 'ensemble', nb(m[5]), 'habitants par hectare', 'estimé (projection AGETIPA)')
        m = re.match(r'\s*Arrondissement (I|II|III|IV|V|VI)\s{2,}(\d{3} \d{3})\s{2,}(\d{3} \d{3})\s{2,}(\d{3} \d{3})\s{2,}(\d{3} \d{3})\s*$', l)
        if m:
            for a, x in zip((2005, 2011, 2015), (m[2], m[3], m[4])): aj('MDG', a, src, 'Arrondissement ' + m[1], 'arrondissement', 'Antananarivo', 'urbain', HAB, 'population', 'Total', 'ensemble', nb(x), 'personnes', 'mesuré (registres des fokontany, jugés peu fiables par le rapport)')
        m = re.match(r'\s*(Andranomanalina-Isotry|Andohatapenaka III|Anatihazo-Isotry|Andranomanalina I|Antetezana Afovoany II|Ankadifotsy Antanifotsy|Cité Ambodin.Isotry|Ambatokaranana|Manarintsoa Isotry)\s+(\d+,?\d*)\s+(\d+,\d+)\s', l)
        if m: aj('MDG', 2017, src, m[1], 'quartier (fokontany)', 'Antananarivo', 'urbain', QUA, 'surface du quartier', '', 'ensemble', float(m[2].replace(',', '.')), 'hectares', 'mesuré'); aj('MDG', 2017, src, m[1], 'quartier (fokontany)', 'Antananarivo', 'urbain', QUA, 'surface constructible', '', 'ensemble', float(m[3].replace(',', '.')), 'hectares', 'mesuré')
    BILAN['Antananarivo', 'quartiers'] = len(vu)
ghana('GHA/vol3K_2021.txt', 'GSS, recensement 2021, volume 3K', G)
ghana('GHA/vol3N_2021.txt', 'GSS, recensement 2021, volume 3N', {'5.1': (QUA, "état d'achèvement des bâtiments", 'bâtiments'), '5.2': (QUA, 'type de bâtiment', 'bâtiments'), '5.5': (LOG, "état d'achèvement des maisons", 'bâtiments')})
ghana('GHA/vol3M_2021.txt', 'GSS, recensement 2021, volume 3M', {'5.1': (RES, "source d'eau à boire", 'ménages'), '5.2': (RES, "temps pour aller chercher l'eau", 'ménages'), '5.4': (RES, "source d'eau pour les autres usages", 'ménages'), '5.6': (VIE, 'stockage des déchets', 'ménages'), '5.7': (VIE, 'évacuation des déchets', 'ménages'), '5.8': (LOG, 'toilettes', 'ménages'), '5.9': (LOG, 'type de siège des toilettes', 'ménages')})
ghana_districts(); ghana_stock(); togo(); dakar(); dakar_2015(); dakar_zones(); antananarivo()
T = pd.DataFrame(V, columns='iso3 annee source lieu niveau parent milieu secteur indicateur categorie sexe valeur unite statut'.split()).drop_duplicates()
T.to_parquet(S + '/base/mesures_instituts.parquet'); print(dict(BILAN)); print(T.groupby(['iso3', 'source', 'niveau', 'secteur', 'sexe']).size().to_string())
