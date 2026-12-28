"""Brique 11, Sénégal : le même quartier ou village suivi de 1988 à 2023 (ANSD, population par localité ; pages lues par pages.py).
Usage : python3 -I b11_senegal.py <dossier de travail>
->  base/senegal_trajectoires.parquet (une ligne par localité de 2023 ou de 2013 suivie), base/senegal_communes.parquet (1988, 2002, 2013, 2023), inv/controle_senegal.csv
Une localité n'est reliée que si son nom est seul de son espèce : « sûr » = même commune et même nom, « probable » = même nom, seul dans l'ancienne région, ou nom presque identique dans la même commune."""
import csv, glob, os, re, sys, unicodedata, difflib, collections, pandas as pd
S = sys.argv[1]; R = []
for p in sorted(glob.glob(S + '/neuf/ansd/pages/*.csv')):
    for r in csv.reader(open(p, encoding='utf-8')):
        if len(r) == 11 and r[9].isdigit(): R.append(r)
d = pd.DataFrame(R, columns='region departement arrondissement commune localite concessions menages hommes femmes population annee'.split()).drop_duplicates()
for c in 'concessions menages hommes femmes population annee'.split(): d[c] = pd.to_numeric(d[c], errors='coerce')
cle = lambda t: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', re.sub(r"(?i)^(c\.?r\.?|c\.?a\.?|commune|ville|com\.?|communaute rurale)( de | d['’]| du | )", '', str(t).strip())).encode('ascii', 'ignore').decode().lower())
VIEUX = {'kaffrine': 'kaolack', 'kedougou': 'tambacounda', 'matam': 'saintlouis', 'sedhiou': 'kolda'}           # régions créées en 2002 et 2008
d['reg'] = d.region.map(cle).replace(VIEUX); d['com'] = d.commune.where(d.commune.str.strip() != '', d.arrondissement).map(cle); d['nom'] = d.localite.map(cle); d['dep'] = d.departement.map(cle)
OFF = {1988: 6896808, 2002: 9858482, 2013: 13508715, 2023: 18126390}
ctl = d.groupby('annee').agg(lignes=('population', 'size'), lu=('population', 'sum'), menages=('menages', 'sum'), concessions=('concessions', 'sum'), somme_juste=('population', lambda x: int((d.loc[x.index, 'hommes'] + d.loc[x.index, 'femmes'] == x).sum()))); ctl['officiel'] = ctl.index.map(OFF); ctl['part'] = (100 * ctl.lu / ctl.officiel).round(1); ctl.to_csv(S + '/inv/controle_senegal.csv'); print(ctl.to_string())
# communes : somme des localités, quatre dates (2002 n'a pas de nom de localité)
g = d.groupby(['reg', 'com', 'annee'])[['population', 'menages', 'concessions']].sum().unstack('annee'); g.columns = [f'{a}_{b}' for a, b in g.columns]; n = d[d.annee == 2023].drop_duplicates(['reg', 'com']).set_index(['reg', 'com'])[['region', 'departement', 'commune']]
g = n.join(g, how='right').reset_index(); g.to_parquet(S + '/base/senegal_communes.parquet'); q = g[[f'population_{a}' for a in (1988, 2002, 2013, 2023)]].notna()
print('communes', len(g), '| en 2023', int(q.population_2023.sum()), '| 2013 et 2023', int((q.population_2013 & q.population_2023).sum()), '| 2002 à 2023', int((q.population_2002 & q.population_2013 & q.population_2023).sum()), '| quatre dates', int(q.all(axis=1).sum()))
# localités
L = {a: d[(d.annee == a) & (d.nom.str.len() > 1) & (d.population > 0)].reset_index(drop=True) for a in (1988, 2013, 2023)}
def relie(a, b):
    """indice dans b pour chaque ligne de a, avec le degré de sûreté"""
    M, pris = {}, set()
    def tour(cols, sur):
        ka, kb = [[tuple(x) for x in t[cols].values] for t in (a, b)]; na = collections.Counter(k for i, k in enumerate(ka) if i not in M); nb = collections.Counter(k for j, k in enumerate(kb) if j not in pris); ou = {k: j for j, k in enumerate(kb) if j not in pris and nb[k] == 1}
        for i, k in enumerate(ka):
            if i not in M and na[k] == 1 and k in ou and ou[k] not in pris: M[i] = (ou[k], sur); pris.add(ou[k])
    tour(['reg', 'dep', 'com', 'nom'], 'sûr'); tour(['reg', 'com', 'nom'], 'sûr'); tour(['reg', 'dep', 'nom'], 'probable'); tour(['reg', 'nom'], 'probable')
    P = collections.defaultdict(list)
    for j, r in enumerate(zip(b.reg, b.com, b.nom)):
        if j not in pris: P[r[:2]].append((r[2], j))
    for i, r in enumerate(zip(a.reg, a.com, a.nom)):
        if i in M or len(r[2]) < 6: continue
        c = [(x, j) for x, j in P[r[:2]] if j not in pris and re.sub(r'\D', '', x) == re.sub(r'\D', '', r[2]) and difflib.SequenceMatcher(None, x, r[2]).ratio() >= .9]
        if len(c) == 1: M[i] = (c[0][1], 'probable'); pris.add(c[0][1])
    return M
A = relie(L[2023], L[2013]); Z = relie(L[2013], L[1988]); O = []; V = ['population', 'menages', 'concessions']
def ligne(base, j13, s13, i23):
    o = {k: base[k] for k in ('region', 'departement', 'arrondissement', 'commune', 'localite')}; o['sur_2013_2023'] = s13
    if i23 is not None: o.update({f'{v}_2023': L[2023].at[i23, v] for v in V})
    if j13 is not None:
        o.update({f'{v}_2013': L[2013].at[j13, v] for v in V}); z = Z.get(j13)
        if z: o['sur_1988_2013'] = z[1]; o.update({f'{v}_1988': L[1988].at[z[0], v] for v in V})
    O.append(o)
for i, r in L[2023].iterrows(): m = A.get(i); ligne(r, m and m[0], m and m[1], i)
vu = {m[0] for m in A.values()}
for j, r in L[2013].iterrows():
    if j not in vu: ligne(r, j, None, None)
t = pd.DataFrame(O); r = t.population_2023 / t.population_2013; r0 = t.population_2013 / t.population_1988
t['a_verifier'] = (r > 8) | (r < .4) | (r0 > 10) | (r0 < .4)                    # saut trop grand : autre découpage, ou deux lieux de même nom (Médina de Cambérène n'est pas la Médina de Dakar)
t['croissance_par_an_2013_2023'] = (100 * (r ** (1 / 10) - 1)).round(1); t['personnes_par_menage_2023'] = (t.population_2023 / t.menages_2023).round(1)
f = S + '/base/localites_placees.parquet'                                        # positions trouvées par b11_placer.py (à relancer avant)
if os.path.exists(f):
    q = pd.read_parquet(f); q = q[(q.iso3 == 'SEN') & q.lon.notna()].drop_duplicates(['nom', 'parents'])[['nom', 'parents', 'lon', 'lat', 'precision', 'surete', 'rayon_km']]
    t['parents'] = t[['region', 'departement', 'arrondissement', 'commune']].agg(' > '.join, axis=1); t = t.merge(q.rename(columns={'nom': 'localite', 'surete': 'surete_position'}), on=['localite', 'parents'], how='left'); print('positions :', t.precision.fillna('sans position').value_counts().to_dict())
d.drop(columns=['reg', 'com', 'nom', 'dep']).to_parquet(S + '/base/senegal_localites.parquet'); t.to_parquet(S + '/base/senegal_trajectoires.parquet')
a, b = t.population_2013.notna() & t.population_2023.notna(), t.population_1988.notna()
print('localités', len(t), '| 2013 et 2023', int(a.sum()), t[a].sur_2013_2023.value_counts().to_dict(), '| trois dates', int((a & b).sum()), '| à vérifier', int(t.a_verifier.sum())); print('part de la population 2023 suivie depuis 2013 : %.0f %% ; depuis 1988 : %.0f %%' % (100 * t[a].population_2023.sum() / t.population_2023.sum(), 100 * t[a & b].population_2023.sum() / t.population_2023.sum()))

# part d'erreurs estimée : les liens faux donnent des sauts comme des couples tirés au hasard dans la même région
import numpy as np; rg = np.random.default_rng(3)
for u, v, k, bas, haut in (('2013', '2023', 'sur_2013_2023', .4, 8), ('1988', '2013', 'sur_1988_2013', .4, 10)):
    d = t[t[f'population_{u}'].notna() & t[f'population_{v}'].notna()]; h = d.groupby('region')[f'population_{u}'].transform(lambda c: rg.permutation(c.values)); f = lambda n, m: float(((m / n > haut) | (m / n < bas)).mean()); z = f(h, d[f'population_{v}'])
    for q, e in d.groupby(k): print(u, v, q, len(e), '| sauts trop grands %.1f %% ; au hasard %.0f %% ; liens faux estimés : au plus %.0f %%' % (100 * f(e[f'population_{u}'], e[f'population_{v}']), 100 * z, 100 * f(e[f'population_{u}'], e[f'population_{v}']) / z))
g = t[~t.a_verifier]; print('sans les cas à vérifier : suivis 2013-2023', int((g.population_2013.notna() & g.population_2023.notna()).sum()), '| depuis 1988', int((g.population_1988.notna() & g.population_2013.notna() & g.population_2023.notna()).sum()), '| part de la population 2023 : %.0f %%' % (100 * g[g.population_2013.notna()].population_2023.sum() / t.population_2023.sum()))
