"""Brique 11, Rwanda : les 416 secteurs en 2012 et en 2022, avant et après (profils de district du NISR, recensements RPHC4 et RPHC5).
Usage : python3 b11_rwanda.py <dossier de travail>
Lit neuf/nat5/f/RWA/profils/{2012,2022}/*.pdf et base/lieux_places.parquet (villages). Écrit base/rwanda_secteurs.parquet (une ligne par mesure),
base/rwanda_trajectoires.parquet (2012 et 2022 côte à côte, secteur placé sur la carte) et inv/controle_rwanda.csv.
Chaque tableau est reconnu par sa ligne « Rwanda », la même dans les 30 profils : une colonne ne peut pas être prise pour une autre."""
import sys, os, re, json, glob, collections, difflib, unicodedata
S = sys.argv[1]; D = S + '/neuf/nat5/f/RWA/profils/'
LOG, EAU, ECO, ECOLE, HAB = 'Logement et habitat précaire', 'Réseaux : eau, électricité, routes', 'Économie et emploi', 'École', 'Habitants'
ND = 'non déclaré'
# (année, thème, secteur, unité, ligne « Rwanda » attendue après les totaux, catégories). Unité % : la somme doit faire 100.
MOD = [
 (2022, 'type d’habitat', LOG, '%', [65.4, .8, 2.3, 14.9, 6.9, 8.9, .8, 0], ['village planifié (imidugudu)', 'village modèle intégré', 'ancien habitat groupé', 'dispersé', 'urbain moderne planifié', 'spontané', 'autre', ND]),
 (2022, 'occupation', LOG, '%', [71.6, 22.2, .1, 4.4, .8, .5, .2], ['propriétaire', 'locataire', 'location-vente', 'logé gratuitement', 'logement de fonction', 'camp ou installation provisoire', 'autre']),
 (2022, 'toit', LOG, '%', [74.1, 25.6, .2, 0, 0, 0, 0, 0, 0], ['tôle', 'tuiles locales', 'tuiles industrielles', 'amiante', 'béton', 'matériaux non durables', 'herbe', 'autre', ND]),
 (2022, 'murs', LOG, '%', [7.5, 18.1, 36.3, 30.7, .1, .6, .1, .4, .2, .7, 3, 1, .3, 1], ['bois et boue avec ciment', 'bois et boue sans ciment', 'briques séchées avec ciment', 'briques séchées sans ciment', 'matériaux non durables', 'parpaings', 'béton', 'pierres avec ciment', 'pierres sans ciment', 'planches', 'briques cuites avec ciment', 'briques cuites sans ciment', 'autre', ND]),
 (2022, 'sol', LOG, '%', [60.4, 3.6, .2, .5, .6, 0, 3.3, 31.2, .1, .1], ['terre', 'bouse', 'béton', 'pierres', 'briques cuites', 'bois', 'carreaux', 'ciment', 'autre', ND]),
 (2022, 'éclairage', EAU, '%', [61, .4, 0, 2.9, 4.2, 1.1, 28.4, .1, 1.2, .5, 0], ['électricité', 'pétrole lampant', 'biogaz', 'bougie', 'bois', 'piles', 'lampe torche ou téléphone', 'batteries', 'lanterne', 'autre', ND]),
 (2022, 'combustible de cuisine', EAU, '%', [76.1, 17.3, 4.6, 0, 0, 0, 0, .5, 0, 0, 0, 0, 0, 1.4, 0], ['bois', 'charbon de bois', 'gaz', 'électricité', 'pétrole lampant', 'biogaz', 'solaire', 'déchets de récolte', 'bouse', 'briquettes', 'tourbe', 'sciure', 'autre', 'pas de cuisine', ND]),
 (2022, 'eau', EAU, '%', [1, 13.1, 3.1, 29.1, 2.3, 23.1, 1.4, .1, 15.2, 11.4, .2, 0], ['robinet dans le logement', 'robinet dans la cour', 'robinet du voisin', 'borne commune', 'forage', 'source ou puits protégé', 'eau de pluie', 'camion-citerne', 'source ou puits non protégé', 'rivière, lac ou mare', 'autre', ND]),
 (2022, 'toilettes', EAU, '%', [3, .4, 68.8, 19.9, 5.7, 1.1, .4, .3, .4], ['chasse d’eau privée', 'chasse d’eau partagée', 'latrine avec dalle privée', 'latrine avec dalle partagée', 'latrine sans dalle privée', 'latrine sans dalle partagée', 'nature', 'autre', ND]),
 (2022, 'déchets', EAU, '%', [4.7, 51.2, 10, 32.4, .4, 0, 1.3, 0], ['compost public', 'compost du ménage', 'collecte par une entreprise', 'champs ou buissons', 'brûlés', 'rivière ou caniveau', 'autre', ND]),
 (2022, 'équipement', LOG, 'part', [81.5, 12.3, 78.1, 20.8, 4.2], ['radio', 'télévision', 'téléphone portable', 'smartphone', 'ordinateur']),
 (2022, 'situation matrimoniale (12 ans et plus)', HAB, '%', [31.2, 16.9, 1.1, .2, 1.7, 44.4, 4.6], ['marié officiellement', 'marié non officiellement', 'union polygame', 'divorcé', 'séparé', 'jamais marié', 'veuf']),
 (2022, 'niveau d’école (3 ans et plus)', ECOLE, '%', [16.7, 2.7, 59.5, .8, 9.6, 7.1, 3.6, 0], ['jamais allé à l’école', 'maternelle', 'primaire', 'professionnel', 'collège', 'lycée', 'université', ND]),
 (2012, 'type d’habitat', LOG, '%', [49.4, 33.7, 2.2, 14.1, .6, .1], ['village planifié (imidugudu)', 'dispersé', 'urbain moderne planifié', 'spontané', 'autre', ND]),
 (2012, 'occupation', LOG, '%', [80, 14.8, .1, 4.2, .6, .2, .1], ['propriétaire', 'locataire', 'location-vente', 'logé gratuitement', 'logement de fonction', 'autre', ND]),
 (2012, 'toit', LOG, '%', [59.5, 39.3, 1, .1], ['tôle', 'tuiles locales', 'autre', ND]),
 (2012, 'murs', LOG, '%', [35.6, 55.3, .8, 2.6, 5.4, .3], ['bois et boue', 'briques séchées', 'planches', 'briques cuites', 'autre', ND]),
 (2012, 'éclairage', EAU, '%', [17.4, 39.6, 9.7, 7.9, 24.9, .5], ['électricité', 'pétrole lampant', 'bougie', 'bois', 'autre', ND]),
 (2012, 'combustible de cuisine', EAU, '%', [82.2, 13.2, 2.7, 1.2, .7], ['bois', 'charbon de bois', 'herbe ou feuilles', 'autre', ND]),
 (2012, 'eau', EAU, '%', [.5, 7.1, 27.7, 37, 13, .7, 6.4, 6.4, .2, 1.1], ['robinet dans le logement', 'robinet dans la cour', 'borne commune', 'source ou puits protégé', 'source ou puits non protégé', 'eau de pluie', 'rivière', 'lac ou mare', 'autre', ND]),
 (2012, 'toilettes', EAU, '%', [.8, 82.4, 12.4, .9, 1.7, 1.7], ['chasse d’eau', 'latrine privée', 'latrine partagée', 'nature', 'autre', ND]),
 (2012, 'déchets', EAU, '%', [57.2, 8.7, 1.2, 6.9, 23.7, .1, 1.3, .9], ['compost du ménage', 'poubelle privée', 'dépôt public', 'buissons', 'champs', 'rivière ou caniveau', 'autre', ND]),
 (2012, 'équipement', LOG, 'part', [64.2, 7.8, .5, 54.3, 2.4], ['radio', 'télévision', 'téléphone fixe', 'téléphone portable', 'ordinateur']),
 (2012, 'situation matrimoniale (12 ans et plus)', HAB, '%', [45.4, 46.1, .5, 6.3, 1.5, 0], ['jamais marié', 'marié', 'séparé', 'veuf', 'divorcé', ND]),
 (2012, 'niveau d’école (3 ans et plus)', ECOLE, '%', [25.5, 3.5, 56.7, .8, 10.8, 1.9, 1], ['jamais allé à l’école', 'maternelle', 'primaire', 'post-primaire', 'secondaire', 'université', ND]),
 (2012, 'emploi des jeunes (14-35 ans)', ECO, 'emploi', [59.6, 29.7, 29.9, 2.5, 1, 1.5, 36.6, 17.2, 19.4, 1.3, .9, .4], ['occupé', None, None, 'chômeur', None, None, 'inactif', None, None, ND, None, None]),
 (2012, 'eau, source améliorée', EAU, '%', [72.3, 26.7, 1.1], ['améliorée', 'non améliorée', ND]),
 (2022, 'eau, source améliorée', EAU, '%', [82.3, 17.7, 0], ['améliorée', 'non améliorée', ND]), (2022, 'eau, source améliorée', EAU, '%', [82.3, 17.7], ['améliorée', 'non améliorée']),
 (2022, 'réseau électrique national', EAU, '%', [52.5, 47.5, 0], ['raccordé', 'non raccordé', ND]), (2022, 'réseau électrique national', EAU, '%', [52.5, 47.5], ['raccordé', 'non raccordé']),
 (2022, 'internet', EAU, '%', [22.2, 77.8], ['avec accès', 'sans accès']),
 (2022, 'occupation', LOG, '%', [71.6, 22.2, .1, 4.4, .8, .5, .2, 0], ['propriétaire', 'locataire', 'location-vente', 'logé gratuitement', 'logement de fonction', 'camp ou installation provisoire', 'autre', ND]),
 (2022, 'toilettes', EAU, '%', [3, .4, 68.8, 19.9, 5.7, 1.1, 1.1], ['chasse d’eau privée', 'chasse d’eau partagée', 'latrine avec dalle privée', 'latrine avec dalle partagée', 'latrine sans dalle privée', 'latrine sans dalle partagée', 'nature, autre ou non déclaré']),
 (2022, 'toilettes', EAU, '%', [3, .4, 68.8, 19.9, 5.7, 1.1, .4, .7], ['chasse d’eau privée', 'chasse d’eau partagée', 'latrine avec dalle privée', 'latrine avec dalle partagée', 'latrine sans dalle privée', 'latrine sans dalle partagée', 'nature', 'autre ou non déclaré']),
 (2022, 'éclairage', EAU, '%', [61, .4, 0, 2.9, 4.2, 1.1, 28.4, .1, 1.2, .5], ['électricité', 'pétrole lampant', 'biogaz', 'bougie', 'bois', 'piles', 'lampe torche ou téléphone', 'batteries', 'lanterne', 'autre']),
 (2022, 'éclairage', EAU, '%', [61, .4, 0, 2.9, 4.2, 1.1, 28.4, .1, 1.7], ['électricité', 'pétrole lampant', 'biogaz', 'bougie', 'bois', 'piles', 'lampe torche ou téléphone', 'batteries', 'lanterne ou autre']),
 (2022, 'éclairage', EAU, '%', [61, 1.6, 0, 2.9, 4.2, 1.1, 28.4, .1, .5, 0], ['électricité', 'pétrole lampant ou lanterne', 'biogaz', 'bougie', 'bois', 'piles', 'lampe torche ou téléphone', 'batteries', 'autre', ND]),
 (2022, 'murs', LOG, '%', [7.5, 18.1, 36.3, 30.7, 3, 1, 2.4, 1], ['bois et boue avec ciment', 'bois et boue sans ciment', 'briques séchées avec ciment', 'briques séchées sans ciment', 'briques cuites avec ciment', 'briques cuites sans ciment', 'autre', ND]),
 (2022, 'situation matrimoniale (12 ans et plus)', HAB, '%', [31.2, 16.9, 1.1, 1.7, 4.6, 44.4, .2], ['marié officiellement', 'marié non officiellement', 'union polygame', 'séparé', 'veuf', 'jamais marié', 'divorcé']),
 (2022, 'agriculture', ECO, 'agri', [68.9, 62.6, 50.4], ['ménages agricoles', 'ménages qui cultivent', 'ménages qui élèvent'])]
# début de tableau sûr, reste regroupé : le détail des petites catégories change d’un profil à l’autre
TETE = [(2022, 'toit', LOG, [74.1, 25.6, .2], ['tôle', 'tuiles locales', 'tuiles industrielles'], 'autre ou non déclaré'), (2022, 'combustible de cuisine', EAU, [76.1, 17.3, 4.6], ['bois', 'charbon de bois', 'gaz'], 'autre, pas de cuisine ou non déclaré')]
# tableaux en nombres : la ligne « Rwanda » commence par ces valeurs ; colonnes gardées
CPT = [(2022, 'population', [13246394, 6429326, 6817068], ['population', 'hommes', 'femmes']), (2012, 'population', [10515973, 5064868, 5451105], ['population', 'hommes', 'femmes']),
       (2022, 'chef de ménage', [3312743, 2355298, 957445], [None, 'homme', 'femme']), (2012, 'chef de ménage', [2424898, 1728945, 695953], [None, 'homme', 'femme'])]
net = lambda c: re.sub(r'\s+', '', c or '').replace('–', '-')
def pct(c):
    c = net(c)
    if c in ('-', ''): return 0.0 if c == '-' else None
    c = c.replace(',', '.'); return float(c) if re.fullmatch(r'\d+(\.\d+)?', c) else None
def ent(c):
    c = net(c); return 0 if c == '-' else int(re.sub(r'[,.]', '', c)) if re.fullmatch(r'\d{1,3}(?:[,.]?\d{3})*', c) else None
cle = lambda s: re.sub(r'[^a-z]', '', unicodedata.normalize('NFD', s or '').lower())
def tableaux(a):
    f, q = a
    if os.path.exists(q): return
    import pdfplumber; os.makedirs(os.path.dirname(q), exist_ok=True)
    with pdfplumber.open(f) as p, open(q + '.tmp', 'w') as w:
        for i, pg in enumerate(p.pages):
            for t in sorted(pg.find_tables(), key=lambda t: t.bbox[1]):
                r = t.extract()
                if r and len(r[0]) >= 3: w.write(json.dumps([i + 1, r], ensure_ascii=False) + '\n')
            pg.flush_cache()
    os.rename(q + '.tmp', q)
def serre(R):
    """Enlève les colonnes vides sur toute la hauteur (cellules fusionnées)."""
    n = max(len(r) for r in R); R = [list(r) + [None] * (n - len(r)) for r in R]; return [[r[k] for k in range(n) if any(net(x[k]) for x in R)] for r in R]
def valeurs(r, unite, n=None):
    """(total en nombre, valeurs) : le nombre total et le « 100 » sont mis à part. Les cases vides ne comptent pas si le reste a le bon nombre de valeurs."""
    c = [x for x in r[1:]]; plein = [x for x in c if net(x)]; cent = lambda x: re.fullmatch(r'(100([.,]0+)?|1[.,]0+)', net(x)) is not None
    def lire(c):
        if unite == 'agri': return (ent(c[0]) if c else None), [pct(x) for x in c[2:7:2]] if len(c) == 7 else []
        if unite != 'part' and len(c) > 1 and cent(c[1]): return ent(c[0]), [pct(x) for x in c[2:]]
        return (ent(c[0]) if c else None), [pct(x) for x in c[1 + (len(c) > 1 and unite == 'part' and cent(c[1])):]]
    a = lire(plein)
    if n is None or len(a[1]) == n: return a
    b = lire(c); return b if len(b[1]) == n else a
def proche(x, ref): return len(x) == len(ref) and sum(a is not None and abs(a - b) <= .21 for a, b in zip(x, ref)) >= len(ref) - (len(ref) > 5)
def reconnu(rw, an):
    for m in MOD:
        if m[0] == an and proche(valeurs(rw, m[3], len(m[4]))[1], m[4]): return m
    x = [ent(c) for c in rw[1:] if net(c)]
    for m in CPT:
        if m[0] == an and x[:3] == m[2]: return m
    for m in TETE:
        y = valeurs(rw, '%')[1]
        if m[0] == an and len(y) > len(m[3]) and proche(y[:len(m[3])], m[3]) and None not in y and abs(sum(y) - 100) < 1.2: return m
if __name__ == '__main__':
    import pandas as pd; from concurrent.futures import ProcessPoolExecutor
    F = [(f, a, D + f'tab/{a}/' + os.path.basename(f) + '.jsonl') for a in (2012, 2022) for f in sorted(glob.glob(D + f'{a}/*.pdf')) if os.path.exists(f + '.txt') and os.path.getsize(f + '.txt') > 1000]
    with ProcessPoolExecutor(4, max_tasks_per_child=1) as e: list(e.map(tableaux, [(f, q) for f, a, q in F]))
    v = pd.read_parquet(S + '/base/lieux_places.parquet'); v = v[v.iso3 == 'RWA']; v[['district', 'secteur', 'cellule']] = v.parents.str.split(' > ', expand=True); g = v.groupby(['district', 'secteur'])
    sec = pd.DataFrame(dict(lon=g.lon.mean(), lat=g.lat.mean(), surface_km2=g.surface_km2.sum(), villages=g.size())).reset_index(); SEC = collections.defaultdict(dict)
    for r in sec.itertuples(): SEC[cle(r.district)][cle(r.secteur)] = (r.district, r.secteur)
    M, vus, manque = [], set(), collections.Counter()
    for f, an, q in F:
        txt = cle(os.path.basename(f)); d = max((k for k in SEC if k in txt), key=len, default=None)
        if not d: manque['district inconnu : ' + os.path.basename(f)] += 1; continue
        prec = None
        for l in open(q):
            page, R = json.loads(l); R = serre(R)
            if not R or not R[0]: continue
            rw = next((r for r in R if r[0] and cle(r[0]) == 'rwanda'), None); mod = None
            if rw:
                mod = reconnu(rw, an); prec = (mod, page) if mod else None
            elif prec and page - prec[1] <= 1 and any(r[0] and cle(r[0]) in SEC[d] for r in R): mod = prec[0]; prec = (mod, page)     # suite du tableau à la page suivante
            else: prec = None
            if not mod: continue
            K = [cle(r[0]) for r in R]
            if len({k for k in K if k in SEC and k not in SEC[d]}) >= 3: continue            # tableau par district, pas par secteur
            pos = [i for i, k in enumerate(K) if k == d]; autre = next((i for i, k in enumerate(K) if k in SEC[d] and k != d), 999)
            jete = {i for i in pos[:-1]} | ({pos[-1]} if len(pos) == 1 and pos[0] < autre and rw else set())            # secteur qui porte le nom du district : la première ligne est le district
            for ir, r in enumerate(R):
                if ir in jete: continue
                k = cle(r[0])
                if not k or k == 'rwanda' or re.search(r'(?i)district|urban|rural|province|city', r[0]): continue
                if k not in SEC[d]: k = next(iter(difflib.get_close_matches(k, SEC[d], 1, .82)), None)
                if not k: continue
                D_, s = SEC[d][k]
                def met(theme, sect, cat, val, unite, compte):
                    if (an, D_, s, theme, cat) in vus: return
                    vus.add((an, D_, s, theme, cat)); M.append((an, D_, s, sect, theme, cat, val, unite, compte, os.path.basename(f), page))
                if len(mod) == 4:            # tableau en nombres
                    x = [ent(c) for c in r[1:] if net(c)][:3]
                    if len(x) == 3 and None not in x and x[1] + x[2] == x[0]: [met(mod[1], HAB, c, z, 'habitants' if mod[1] == 'population' else 'ménages', c != 'hommes' and c != 'femmes') for c, z in zip(mod[3], x) if c]
                    else: manque[f'{an} {mod[1]} illisible'] += 1
                    continue
                if isinstance(mod[5], str):
                    _, th, sect, ref, cats, reste = mod; un = '%'; tot, x = valeurs(r, un); x = x if None not in x and len(x) > len(ref) else []
                    if x: x, cats = x[:len(ref)] + [round(sum(x[len(ref):]), 1)], cats + [reste]
                else: _, th, sect, un, ref, cats = mod; tot, x = valeurs(r, un, len(ref))
                if len(x) != len(cats): manque[f'{an} {th} : nombre de colonnes'] += 1; continue
                vide = sum(z is None for z in x); u = [z or 0 for z in x]; som = sum(u if un == '%' else [z for z, c in zip(u, cats) if c]); ok = vide <= (4 if un == '%' else 0) and (un in ('part', 'agri') or abs(som - 100) <= 1.05)
                if not ok: manque[f'{an} {th} : ne fait pas 100'] += 1
                for c, z in zip(cats, x):
                    if c and z is not None: met(th, sect, c, z, '% des ménages' if 'ans' not in th else '% des personnes', ok)
                if tot and 'ans' not in th: met('ménages', HAB, 'ménages', tot, 'ménages', True)
    import b11_rwanda08; g8, m8 = b11_rwanda08.lit(sorted(glob.glob(D + '2008/*.pdf')), SEC, cle); M += g8; print('2007-2008 :', len(g8), dict(m8))
    m = pd.DataFrame(M, columns='annee district secteur_adm secteur theme categorie valeur unite compte fichier page'.split()); m.insert(0, 'iso3', 'RWA'); m.insert(1, 'source', m.annee.map({2012: 'NISR, RPHC4 2012, profils de district', 2022: 'NISR, RPHC5 2022, profils de district'}).fillna('INSR, enquête de base des districts 2007-2008'))
    a = m[m.categorie == 'population'].assign(t=lambda x: x.annee.replace(2008, 2007)).pivot_table(index=['district', 'secteur_adm'], columns='t', values='valeur'); r = a[2012] / a[2007]; doute = set(r[(r < .75) | (r > 2.1)].index)
    k = m.annee.lt(2012) & m.theme.isin(['population']) & pd.Series([(x, y) in doute for x, y in zip(m.district, m.secteur_adm)], index=m.index); m.loc[k, 'compte'] = False; print('populations 2007-2008 douteuses, non comptées :', sorted(doute))
    m.to_parquet(S + '/base/rwanda_secteurs.parquet')
    print(len(m), 'mesures,', int(m.compte.sum()), 'comptées'); print(m.drop_duplicates(['annee', 'theme', 'district', 'secteur_adm']).groupby(['theme', 'annee']).size().unstack().to_string()); print(dict(manque))
    p = m[m.categorie == 'population'].groupby('annee').valeur.agg(['size', 'sum']); h = m[m.categorie == 'ménages'].groupby('annee').valeur.agg(['size', 'sum']); print(p.to_string()); print(h.to_string()); print('officiel : population 10 515 973 (2012), 13 246 394 (2022) ; ménages 2 424 898, 3 312 743')
    pd.DataFrame([(a, 'population', int(p['size'][a]), int(p['sum'][a]), o) for a, o in ((2012, 10515973), (2022, 13246394)) if a in p.index] + [(a, 'ménages', int(h['size'][a]), int(h['sum'][a]), o) for a, o in ((2012, 2424898), (2022, 3312743)) if a in h.index], columns='annee quoi secteurs lu officiel'.split()).to_csv(S + '/inv/controle_rwanda.csv', index=False)
    t = m[(m.compte | m.theme.eq('population') & m.annee.gt(2011))].copy(); t['an'] = t.annee.map({2007: '2007-2008', 2008: '2007-2008', 2012: '2012', 2022: '2022'})
    MEME = {'umudugudu (village groupé)': 'village planifié (imidugudu)', 'isolé': 'dispersé', 'tuiles': 'tuiles locales', 'WC avec chasse d’eau': 'chasse d’eau'}          # mêmes choses, mots différents selon l’année
    t['categorie'] = t.categorie.replace(MEME); u = t[(t.annee == 2022) & t.categorie.isin(['chasse d’eau privée', 'chasse d’eau partagée'])]
    u = u.groupby([c for c in t.columns if c not in ('valeur', 'categorie', 'page')], as_index=False).valeur.sum().assign(categorie='chasse d’eau'); t = pd.concat([t, u])
    t = t.pivot_table(index=['district', 'secteur_adm', 'secteur', 'theme', 'categorie', 'unite'], columns='an', values='valeur', aggfunc='first').reset_index(); t.columns.name = None
    t['ecart_2012_2022'] = t['2022'] - t['2012']; t['ecart_2007_2022'] = t['2022'] - t['2007-2008']
    t = t.merge(sec.rename(columns={'secteur': 'secteur_adm'}), on=['district', 'secteur_adm']); t.to_parquet(S + '/base/rwanda_trajectoires.parquet'); print(len(t), 'lignes de trajectoire ;', int(t.ecart_2012_2022.notna().sum()), 'de 2012 à 2022,', int((t[['2007-2008', '2012', '2022']].notna().sum(axis=1) == 3).sum()), 'avec les trois dates,', t[t[['2007-2008', '2012', '2022']].notna().sum(axis=1) == 3].groupby(['district', 'secteur_adm']).ngroups, 'secteurs')
