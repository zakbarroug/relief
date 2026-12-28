"""Brique 11, Rwanda 2007-2008 : enquête de base des districts, 22 districts sur 30, par secteur (appelé par b11_rwanda.py).
Habitants et taille des ménages : comptage complet. Logement, eau, déchets : sondage d’environ 200 à 460 ménages par secteur.
Sud et Ouest : 2007. Nord et Kigali : 2008. Les colonnes sont celles lues dans les titres des tableaux (rw08e.py), district par district."""
import re, os, glob, difflib, collections
LOG, EAU, HAB = 'Logement et habitat précaire', 'Réseaux : eau, électricité, routes', 'Habitants'
AN = {k: 2008 for k in 'burera gakenke gicumbi musanze rulindo kicukiro nyarugenge gasabo'.split()}          # les autres : 2007
ND, X = 'non déclaré', 'autre'
def L(s, d): return [d.get(c, c) for c in s.split()]
E_ = dict(R='robinet (maison, enclos ou public)', A='source aménagée', N='source non aménagée', V='rivière', L='lac, marais, pluie ou autre', X='lac, marais, pluie ou autre', D=ND)
T_ = dict(W='WC avec chasse d’eau', C='latrine couverte', N='latrine non couverte', K='latrine collective', P='dans la nature', X=X, D=ND)
D_ = dict(F='fosse aménagée', B='poubelle', C='dans les champs', R='nature ou rivière', E='enlèvement par une association', I='incinération', X=X, D=ND)
O_ = dict(P='propriétaire', L='locataire', F='logement de fonction', G='logé gratuitement', C='refuge ou installation provisoire', M='logement d’un membre de la famille', A='logement d’une autre personne', S='logement de l’État ou d’un établissement', X=X, D=ND)
H_ = dict(U='umudugudu (village groupé)', A='ancien regroupement', I='isolé', L='lotissement cadastral', S='spontané', X=X, D=ND)
M_ = dict(P='pisé, bois ou bambou', A='briques adobes', C='briques cuites', E='pierres', L='planches', B='béton', K='plastique, carton ou paille', X=X, D=ND)
R_ = dict(T='tôle', U='tuiles', P='paille ou bâche', B='béton', X=X, D=ND)
S_ = dict(T='terre battue', C='ciment', X='carreaux, briques, pierres ou autre', D=ND)
G_ = {k: k for k in ()}
def C(d, std, **sauf): return lambda k, n: L(sauf[k] if k in sauf else std.get(n, ''), d)
TH = [  # thème, titre, secteur, colonnes selon le district et leur nombre
 ('eau', r'approvisionnement ?en ?eau', EAU, C(E_, {5: 'R A N V L', 6: 'R A N V L X', 7: 'D R A N V L X'}, burera='D R A N V L', kicukiro='D R A N V L', nyarugenge='D R A N V L')),
 ('toilettes', r'type ?de ?toilettes', EAU, C(T_, {6: 'W C N K P X', 7: 'W W C N K P X', 8: 'D W W C N K P X'}, burera='D W C N K P X', karongi='D W C N K P X', ngororero='D W C N K P X', nyabihu='D W C N K P X', rutsiro='D W C N K P X', nyarugenge='')),
 ('déchets', r'ordures', EAU, C(D_, {5: 'F B C R X', 7: 'F B B C E R X'}, burera='D F B B C R E X', gakenke='F B C R E X', huye='F C R B X', kicukiro='D F B B C E R I R X', musanze='D F B C R X', nyabihu='F B C R E X', nyamasheke='F B B C R E R X', nyarugenge='D F B B C R I E R X', rulindo='D F B C R X', rusizi='F B C R I E X')),
 ('occupation', r"mode ?d.occupation", LOG, C(O_, {4: 'P M A S', 5: 'P M A S S', 6: 'P L F G C X', 7: 'D P L F G C X'})),
 ('type d’habitat', r"type ?d.habitat", LOG, C(H_, {6: 'U A I L S X', 7: 'D U A I L S X'})),
 ('murs', r'nature ?du ?mur', LOG, C(M_, {4: 'P A C X', 5: 'P A C E X', 10: 'D P A L C B E K X D'}, gakenke='P A L C B E K X D', nyabihu='P A C E L X', nyamasheke='P A C K X', rusizi='P A C E X D')),
 ('toit', r'nature ?du ?toit', LOG, C(R_, {3: 'T U P', 4: 'T U P X', 5: 'D T U P X', 6: 'T U B P P X'})),
 ('sol', r'nature ?du ?pav', LOG, C(S_, {3: 'T C X', 4: 'T C X X', 5: 'D T C X X', 6: 'T C X X X X', 7: 'D T C X X X X'}, rusizi='D T C X'))]
def lit(chemins, SEC, cle):
    M, vus, lig, manque = [], collections.defaultdict(list), {}, collections.Counter(); num = lambda x: float(x.replace(',', '.'))
    def ent(t):                                             # colonnes séparées par au moins deux espaces ; milliers séparés par un espace, une virgule ou un point
        o = []
        for x in re.split(r'\s{2,}', re.sub(r'(?<=[.,]\d)100([.,]0)', r' 100\1', t.strip())):
            if re.fullmatch(r'\d{1,3}(?: \d{3})+', x): o.append(float(x.replace(' ', ''))); continue
            for y in x.split(): o.append(float(re.sub('[.,]', '', y)) if re.fullmatch(r'\d{1,3}(?:[.,]\d{3})+', y) else float(y.replace(',', '.')) if re.fullmatch(r'\d+(?:[.,]\d+)?', y) else None)
        return o
    for f in chemins:
        d = cle(os.path.basename(f).split('_')[0]); an = AN.get(d, 2007)
        if d not in SEC: continue
        P = [(ip + 1, l) for ip, p in enumerate(open(f + '.txt', errors='replace').read().split('\f')) for l in p.split('\n') if l.strip()]; compte_ab = collections.defaultdict(lambda: [None, 0, 0])
        for i, (pg, l) in enumerate(P):
            if not re.match(r'\s*(Tableau|Table)\s*\d+\s*\.\s*\d+', l) or any(re.search(r'\.{4}|…', x[1]) for x in P[i:i + 4]): continue
            tit = re.sub(r'\s+', ' ', ' '.join(x[1] for x in P[i:i + 4])); tit = tit[:260]
            if 'secteur' not in tit.lower() and 'Secteur' not in ' '.join(x[1] for x in P[i:i + 25]): continue
            th = next((t for t in TH if re.search(t[1], tit, re.I)), None)
            pop = not th and re.search(r'population par secteur selon le ?sexe', tit, re.I) and not re.search(r'cause|malad|handic|niveau|activit', tit, re.I); tai = not th and re.search(r'selon leur taille', tit, re.I) and 'pièces' not in tit
            if not (th or pop or tai): continue
            deja = set()
            for pg2, x in P[i + 1:i + 75]:
                if re.match(r'\s*(Tableau|Table)\s*\d+\s*\.\s*\d+', x): break
                x = re.sub(r'(?<=[.,]\d)100([.,]0)', r' 100\1', x); c = x.split(); j = next((k for k, y in enumerate(c) if y[0].isdigit()), None)
                if not j or j > 3 or not all(re.fullmatch(r'[\d.,]+', y) for y in c[j:]): continue
                k = cle(' '.join(c[:j])); k = k if k in SEC[d] else next(iter(difflib.get_close_matches(k, SEC[d], 1, .82)), None)
                if not k or k in deja: continue              # le district porte parfois le nom d’un de ses secteurs : il vient après, on garde la première ligne
                deja.add(k); dn, s = SEC[d][k]; v = c[j:]; src = (os.path.basename(f), pg2); brut = re.match(r'\D*(.*)', x)[1]
                if pop:
                    u = ent(brut)[-3:]
                    if len(v) >= 6 and len(u) == 3 and None not in u and u[0] + u[1] == u[2] and u[2] > 1000:
                        for cat, z, ok in (('population', u[2], True), ('hommes', u[0], False), ('femmes', u[1], False)): M.append((an, dn, s, HAB, 'population', cat, z, 'habitants', ok, *src))
                    else: manque['population illisible'] += 1
                    continue
                if tai:
                    if d in ('kicukiro', 'nyarugenge'):       # effectifs, hommes puis femmes chefs de ménage
                        u = ent(brut); q = compte_ab[('taille', s)]
                        if len(u) == 7 and sum(u[:5]) == u[5]: q[0] = src; q[1] += 1; q[2] += u[5]
                        continue
                    t = ent(brut); q = next((n for n in range(3, len(t)) if t[n] and abs(t[n] - 100) < .11), None); r = t[q + 1:] if q else []
                    moy = [z for z in r if z and 2.5 < z < 8 and z != int(z)]; men = [z for z in r if z and z > 300]
                    if len(moy) == 1: M.append((an, dn, s, HAB, 'ménages', 'personnes par ménage', moy[0], 'personnes', True, *src))
                    if len(men) == 1: M.append((an, dn, s, HAB, 'ménages', 'ménages', men[0], 'ménages', True, *src))
                    continue
                nom, _, sect, cols = th
                if d in ('kicukiro', 'nyarugenge'):           # effectifs du sondage : on refait les parts
                    u = ent(brut); n = len(u) - 1
                    if None in u or sum(u[:n]) != u[n] or u[n] < 20: manque[nom + ' : somme'] += 1; continue
                    q = compte_ab[(nom, s)]; ca = cols(d, n)
                    if len(ca) != n: manque[f'{nom} : {d} {n} colonnes'] += 1; continue
                    q[0] = src; q[1] = q[1] or collections.Counter(); q[2] += u[n]
                    for a, b in zip(ca, u): q[1][a] += b
                    continue
                w = [num(y) for y in v if y.count(',') + y.count('.') <= 1]; n = next((n for n in range(3, len(w)) if 99 <= w[n] <= 100.5 and abs(sum(w[:n]) - 100) <= 1.3), None)
                if n is None: manque[nom + ' : ne fait pas 100'] += 1; continue
                ca = cols(d, n)
                if len(ca) != n: manque[f'{nom} : {d} {n} colonnes'] += 1; continue
                z = collections.Counter()
                for a, b in zip(ca, w): z[a] += b
                vus[(nom, tuple(w[:n]))].append((d, s))
                for a, b in z.items(): M.append((an, dn, s, sect, nom, a, round(b, 1), '% des ménages', (nom, tuple(w[:n])), *src))
        for (nom, s), (src, q, tot) in compte_ab.items():
            if not src: continue
            dn = next(b[0] for b in SEC[d].values())
            if nom == 'taille':
                if q == 2: M.append((an, dn, s, HAB, 'ménages', 'ménages', tot, 'ménages', True, *src))
                continue
            for a, b in q.items(): M.append((an, dn, s, next(t[2] for t in TH if t[0] == nom), nom, a, round(100 * b / tot, 1), '% des ménages', True, *src))
    lignes = collections.defaultdict(set)                     # la même ligne de chiffres dans deux districts ou deux thèmes : copie, pas comptée
    for (nom, w), q in vus.items():
        if len(set(w)) >= 4 or len(w) <= 4: lignes[w[:3]].update((nom,) + a for a in q)
    G, deja = [], set()
    for m in M:
        k = m[:3] + m[4:6]
        if k in deja: continue
        deja.add(k); ok = m[8]
        if isinstance(ok, tuple):
            q = lignes.get(ok[1][:3], ()); ok = len({(a[0], a[1]) for a in q}) <= 1
            if not ok: manque['ligne copiée d’un autre tableau : ' + m[4] + ' ' + m[1]] += 1
        G.append(m[:8] + (bool(ok),) + m[9:])
    return G, manque
