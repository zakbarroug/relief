"""Brique 11, études de ville : les tableaux par quartier ou par commune trouvés dans les plans d'urbanisme et de transport (JICA et autres).
Usage : python3 -I b11_villes.py <dossier de travail>   ->  base/mesures_villes.parquet, inv/controle_villes.csv
Une ligne n'est prise que si elle a exactement le nombre de colonnes attendu ; quand le tableau donne un total, il est refait."""
import re, sys, pandas as pd
S = sys.argv[1]; N = S + '/neuf/nat5/f/'; M = []; C = []
LOG, EAU, ECO, ECOLE, HAB, SANTE, PRIX, BATI = 'Logement et habitat précaire', 'Réseaux : eau, électricité, routes', 'Économie et emploi', 'École', 'Habitants', 'Santé', 'Prix', 'Bâti et quartiers'
def nb(x, mil, dec):
    x = x.strip().strip('%').strip()
    if x in ('-', '‐', '–'): return 0
    x = x.replace(' ', '').replace(mil, '') if mil else x.replace(' ', ''); x = x.replace(dec, '.')
    return float(x) if re.fullmatch(r'-?\d+(\.\d+)?', x) else None
def page(f, p): return [l for l in open(N + f, errors='replace').read().split('\f')[p - 1].split('\n') if l.strip()]
def bloc(L, debut, fin=None):
    i = next(k for k, l in enumerate(L) if re.search(debut, l)); j = next((k for k in range(i + 1, len(L)) if fin and re.search(fin, L[k])), len(L)); return L[i + 1:j]
def tab(iso, ville, an, src, f, p, titre, cols, mil=',', dec='.', fin=r'(?i)^\s*source', niv='commune', nomcol=0, saute=r'(?i)^(total|average|bujumbura|cua)\b', som=None, etat='mesuré', un=False, forme=None):
    """cols : une entrée par colonne de chiffres, (secteur, thème, catégorie) ou None pour ne pas la prendre."""
    n = 0; tot = {}
    for q in ([p] if isinstance(p, int) else p):
        for l in bloc(page(f, q), titre, fin):
            c = [x for x in re.split(r'\s{2,}', l.strip()) if x]
            while c and re.fullmatch(r'(\d{1,3}|dix)', c[0]) and any(re.search(r'[A-Za-z]{3}', x) for x in c[1:3]): c = c[1:]
            t = [x for x in c if re.search(r'[A-Za-z]{3}', x)]; v = [x for x in c if not re.search(r'[A-Za-z]{3}', x)]
            if un:                                        # un seul espace entre les colonnes : on découpe sur les nombres
                m = re.match(r'^\s*(.*?[A-Za-z].*?)\s+((?:[\d,.]+\s+){%d}[\d,.]+)\s*$' % (len(cols) - 1), l)
                if not m: continue
                t, v = [m[1].strip()], m[2].split()
            if t and not re.search(r'[A-Za-z]{3}', t[0]): continue
            if not t: continue
            nom = t[min(nomcol, len(t) - 1)]; m = re.match(r'(.*?[A-Za-zé]{2}\D*?)\s+([\d][\d .,]*)$', nom)
            if m and len(v) == len(cols) - 1 and not un: nom, v = m[1], [m[2]] + v
            if len(v) != len(cols): continue
            w = [nb(x, mil, dec) for x in v]
            if re.search(saute, nom): tot = w; continue
            for c_, x in zip(cols, w):
                if c_ and x is not None: M.append((iso, ville, an, src, f'{f}, p. {q}', nom.strip(' *'), niv, *c_, x, etat, True))
            n += 1
            if som is not None: tot.setdefault('s', 0) if isinstance(tot, dict) else None
    C.append((iso, ville, titre[:50], n)); return n
# ---- Kinshasa : surface de plancher par quartier et par usage (2017), somme des usages = total, somme des quartiers = commune
U = ['usage mixte', 'habitation', 'commerce', 'bureaux', 'administration', 'école', 'santé', 'transport', 'industrie', 'autre']; com = None; Q = {}
for l in page('COD/12340345_01.pdf.txt', 116):
    m = re.match(r'^(\s*)(\S.*?)\s+((?:[\d,]+\s+){10}[\d,]+)\s*$', l)
    if not m: continue
    v = [int(x.replace(',', '')) for x in m[3].split()]
    if m[1] == '': com = m[2]; Q[com] = [v, []]; continue
    if com: Q[com][1].append((m[2], v))
nq = ok = 0
for com, (T, q) in Q.items():
    if com == 'Total': continue
    j = all(abs(sum(x[1][k] for x in q) - T[k]) <= 12 for k in range(11)); ok += j; nq += len(q)
    for nom, v in q:
        for u, x in zip(U, v): M.append(('COD', 'Kinshasa', 2017, 'JICA, Plan directeur des transports urbains de Kinshasa (2019)', 'COD/12340345_01, p. 116', f'{nom} ({com})', 'quartier', BATI, 'surface de plancher (m²)', u, x, 'mesuré', bool(j and abs(sum(v[:10]) - v[10]) <= 6)))
    if not j: print('Kinshasa, commune qui ne tombe pas juste :', com, len(q), [(U + ['total'])[k] for k in range(11) if abs(sum(x[1][k] for x in q) - T[k]) > 12])
C.append(('COD', 'Kinshasa', f'surface de plancher, {ok} communes justes sur {len(Q) - 1}', nq))
K = 'JICA, Plan directeur des transports urbains de Kinshasa (2019), d’après l’INS et le ministère du Plan'
for an, k in ((1984, 0), (2004, 1), (2013, 2)): tab('COD', 'Kinshasa', an, K, 'COD/12340345_01.pdf.txt', 159, r'Tableau 3\.2\.6', [(HAB, 'population', 'population') if i == k else None for i in range(3)], mil='.', dec=',')
tab('COD', 'Kinshasa', 2017, K, 'COD/12340345_01.pdf.txt', 163, r'Tableau 3\.2\.8', [(BATI, 'surface', 'km²'), None, None, (HAB, 'population', 'population'), None], mil='.', dec=',', etat='estimé')
# ---- Antananarivo
A = 'JICA, Plan d’urbanisme directeur de l’agglomération d’Antananarivo (2019)'; a = 'MDG/12340774_03.pdf.txt'
tab('MDG', 'Antananarivo', 2017, A, a, 69, r'Tableau 11\.1\.3', [(HAB, 'population', 'population'), (EAU, 'électricité', 'abonnés'), None, (EAU, 'électricité', 'part de la population desservie (%)')], mil='.', dec=',')
tab('MDG', 'Antananarivo', 2018, A, a, 123, r'Tableau ?13\.1\.4', [None, (BATI, 'découpage', 'nombre de fokontany'), None, None, (SANTE, 'centres de santé', 'privés'), (SANTE, 'centres de santé', 'total'), None, None], mil='.', dec=',', nomcol=1)
tab('MDG', 'Antananarivo', 2015, A, a, 154, r'Tableau 14\.1\.10', [None, (ECOLE, 'écoles primaires publiques', 'écoles'), (ECOLE, 'écoles primaires publiques', 'élèves'), (ECOLE, 'écoles primaires publiques', 'part des élèves (%)'), (ECOLE, 'écoles primaires publiques', 'élèves par salle'), None, (ECOLE, 'écoles primaires publiques', 'élèves par enseignant')], mil='.', dec=',')
tab('MDG', 'Antananarivo', 2015, A, a, 157, r'Tableau 14\.1\.11', [None, (ECOLE, 'collèges publics', 'écoles'), (ECOLE, 'collèges publics', 'élèves'), (ECOLE, 'collèges publics', 'part des élèves (%)'), (ECOLE, 'collèges publics', 'élèves par salle'), None, (ECOLE, 'collèges publics', 'élèves par enseignant')], mil='.', dec=',')
# ---- Bujumbura 2007 : enquête auprès de 1 587 ménages dans 57 quartiers, résultats par commune
J = 'JICA, étude urgente sur le transport urbain à Bujumbura (2008), enquête ménages 2007'; b = 'BDI/11882669_03.pdf.txt'
tab('BDI', 'Bujumbura', 2007, J, b, 10, r'Tableau 3\.1\.3', [(HAB, 'population', 'population'), (HAB, 'ménages', 'personnes par ménage'), (HAB, 'ménages', 'ménages'), (EAU, 'électricité', 'ménages raccordés (%)'), None])
tab('BDI', 'Bujumbura', 2007, J, b, 11, r'Tableau 3\.1\.4', [None, None, None, (EAU, 'eau', 'ménages raccordés (%)'), None]); tab('BDI', 'Bujumbura', 2007, J, b, 11, r'Tableau 3\.1\.5', [None, None, None, (EAU, 'assainissement', 'ménages raccordés (%)'), None])
tab('BDI', 'Bujumbura', 2007, J, b, 12, r'Tableau 3\.1\.6', [None, None, None, (EAU, 'téléphone fixe', 'ménages raccordés (%)'), None]); tab('BDI', 'Bujumbura', 2007, J, b, 14, r'Tableau 3\.1\.8', [(ECO, 'revenu mensuel', 'par personne (FBu)'), None, (ECO, 'revenu mensuel', 'par ménage (FBu)')])
tab('BDI', 'Bujumbura', 2007, J, b, 16, r'Tableau 3\.1\.9', [(ECO, 'dépenses mensuelles du ménage (FBu)', x) for x in ('nourriture', 'soins', 'combustible', 'habits', 'logement', 'électricité', 'eau', 'transport', 'école', 'total')])
tab('BDI', 'Bujumbura', 2007, J, b, 18, r'Tableau 3\.1\.12', [(ECOLE, 'école primaire', 'dans la commune (%)'), (ECOLE, 'école primaire', 'à moins de 15 min à pied (%)'), (ECOLE, 'école secondaire', 'dans la commune (%)'), (ECOLE, 'école secondaire', 'à moins de 15 min à pied (%)')])
# ---- Alger : âge des bâtiments, routes (population 1998 : tableau sur deux colonnes)
G = 'JICA, étude de microzonage sismique d’Alger (2006)'; g = 'DZA/11842036_02.pdf.txt'
for l in bloc(page(g, 6), r'Tableau 2-5'):
    for m in re.finditer(r"16\d\d\s+(\S(?:[^\d]*\S)?)\s{2,}(\d{1,3}(?: \d{3})?)\s+(\d{1,2} \d{3}|\d{3})\b", l):
        for t, v in (('population', m[2]), ('ménages', m[3])): M.append(('DZA', 'Alger', 1998, G + ', d’après le recensement', 'DZA/11842036_02, p. 6', m[1], 'commune', HAB, t, t, int(v.replace(' ', '')), 'mesuré', True))
tab('DZA', 'Alger', 2005, G, g, 16, r'Tableau 2-8', [(LOG, 'époque de construction (%)', x) for x in ('avant 1981', '1981-1999', 'après 1999', 'inconnue')], mil='', dec=',')
tab('DZA', 'Alger', 2005, G, g, 18, r'Tableau 2-9', [(EAU, 'routes (km par km²)', x) for x in ('nationales', 'de wilaya', 'communales')], mil='', dec=',')
# ---- Nouakchott 2017 : logements, habitants, emplois par petite zone
NK = 'JICA, Schéma directeur d’aménagement et d’urbanisme de Nouakchott (2018)'; P = {1: 'Tevragh Zeina', 2: 'Ksar', 3: 'Teyarett', 4: 'Dar Naim', 5: 'Sebkha', 6: 'Arafat', 7: 'Toujounine', 8: 'El Mina', 9: 'Riyadh'}; k = 0
for q in (184, 185):
    for l in page('MRT/12324752_01.pdf.txt', q):
        m = re.search(r'\b([1-9]0\d\d)\s{4,}(\d[\d ]*?)\s{3,}(\d[\d ]*?)\s{2,}(\d[\d ]*?)\s{3,}(\d,\d)\s+(\d,\d)\s+(\d,\d)\s{3,}(\d[\d ]*?)\s{3,}(\d[\d ]*?)\s{3,}(\d[\d ]*?)\s{3,}(\d[\d ]*?|‐)(?:\s{2,}|$)', l)
        if m:
            k += 1; nom = f'{P.get(int(m[1][0]), "?")} (zone {m[1]})'
            for s, t, c, v in ((LOG, 'logements', 'logements', m[2]), (HAB, 'ménages', 'personnes par ménage', m[5].replace(',', '.')), (HAB, 'population', 'population', m[8]), (ECO, 'emplois', 'emplois', m[11])):
                M.append(('MRT', 'Nouakchott', 2017, NK, f'MRT/12324752_01, p. {q}', nom, 'quartier', s, t, c, float(v.replace(' ', '').replace('‐', '0')), 'estimé', True))
C.append(('MRT', 'Nouakchott', 'zones 2017', k))
# ---- Lagos : quartiers dégradés
k = 0
for q in (12, 13):
    for l in page('NGA/urban_pde_agbola_agunbiade.pdf.txt', q):
        m = re.match(r'\s*(\d{1,2})\s{2,}(\S.*?)\s{2,}([\d.]+)\s+([\d,]+)\s+(\d+)\s', l)
        if m and int(m[1]) <= 42:
            ha, po, de = float(m[3]), int(m[4].replace(',', '')), int(m[5]); juste = abs(po / ha - de) <= .03 * de + 2; k += 1
            for s, t, c, v in ((BATI, 'surface', 'hectares', ha), (HAB, 'population', 'population', po), (HAB, 'densité', 'habitants par hectare', de)): M.append(('NGA', 'Lagos', 1995, 'Agbola et Agunbiade (2009), d’après PNUD et SNC-Lavalin 1995', f'NGA/urban_pde_agbola_agunbiade, p. {q}', m[2], 'quartier', s, t, c, v, 'estimé', juste))
C.append(('NGA', 'Lagos', 'quartiers dégradés', k))
d = pd.DataFrame(M, columns='iso3 ville annee source page lieu niveau secteur theme categorie valeur etat compte'.split()).drop_duplicates(['iso3', 'annee', 'lieu', 'theme', 'categorie']); d.to_parquet(S + '/base/mesures_villes.parquet')
c = pd.DataFrame(C, columns='iso3 ville tableau lieux'.split()); c.to_csv(S + '/inv/controle_villes.csv', index=False); print(c.to_string()); print(d.groupby(['iso3', 'compte']).size().to_string())
