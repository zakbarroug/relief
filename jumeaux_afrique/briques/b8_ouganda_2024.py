"""Brique 8 : Ouganda 2024, conditions de vie par paroisse (quartier). Lit les rapports régionaux UBOS (tableaux 1 à 15).
Usage : python3 b8_ouganda_2024.py <dossier de travail>   -> base/ouganda_2024_paroisses.parquet (une ligne par paroisse, une colonne par mesure)
Une même paroisse est retrouvée d'un tableau à l'autre par son district, son nom et son rang d'apparition. Contrôles : totaux internes."""
import sys, re, glob, os, collections, pandas as pd
S = sys.argv[1]
COL = {1: 'hommes femmes population', 2: 'pop_menages menages taille_menage', 3: 'a0_4 a0_17 a6_12 a13_18 a14_64 a15_plus a18_30 a15_24 a18_plus a60_plus a65_plus a80_plus',
 5: 'telephone_h telephone_f telephone', 6: 'internet_h internet_f internet', 7: 'men_radio men_television men_ordinateur', 9: 'men_moustiquaire assurance_sante',
 12: 'eau_non_amelioree eau_amelioree toilettes_ameliorees toilettes_non_ameliorees defecation_air_libre menages_t12', 13: 'lumiere_reseau lumiere_solaire lumiere_reseau_ou_solaire menages_t13',
 14: 'men_subsistance men_pdm menages_t14', 15: 'jamais_inscrits_6ans pop_6ans hors_ecce_3_5 pop_3_5 hors_ecole_6_12 pop_6_12 hors_ecole_13_17 pop_13_17',
 11: 'chom_14_64_n chom_14_64_pct chom_15p_n chom_15p_pct neet_18_30_n neet_18_30_pct neet_15_24_n neet_15_24_pct'}
COL = {k: v.split() for k, v in COL.items()}
f_ = lambda x: 0.0 if x in ('-', '–') else float(x.replace(',', ''))
D = collections.defaultdict(dict); ORD = {}; RET = {}; rate = collections.Counter(); lu = collections.Counter()
for p in sorted(glob.glob(S + '/neuf/nat/f/UGA/*2024.txt') + glob.glob(S + '/neuf/nat/f/UGA/r24_*.txt')):
    reg = os.path.basename(p)[:-4]; tab = None; dis = ''; vus = collections.Counter(); att = None; titre = ''; page = 0
    L = open(p, errors='replace').read().replace('\f', '\n').split('\n')
    for i, l in enumerate(L):
        m = re.match(r'\s*Table[ .]*(\d+)\s*:', l)
        if m:
            if re.search(r'\.{5}', ' '.join(L[i:i + 3])): tab = None; continue
            n = int(m[1]); t = ' '.join(x.strip() for x in L[i:i + 3]); q = re.search(r'([A-Z][A-Za-z\'\- ]+?(?:District|City))\s*,?\s*(?:Census )?(?:2024)?', t[t.find(';') if ';' in t else 0:]) or re.search(r'\)[;,]?\s*([A-Z][A-Za-z\'\- ]+?(?:District|City))', t)
            d2 = q[1].strip() if q else dis
            if (n, d2) != (tab, dis): vus = collections.Counter() if n != tab or d2 != dis else vus
            tab, dis, att = n, d2, None; continue
        if tab not in COL or not l.strip(): continue
        k = len(COL[tab]); m = re.match(r"\s*([A-Za-z][A-Za-z0-9 .'’/\-()&,]*?)\s{2,}((?:[\d.,]+|-)(?:\s+(?:[\d.,]+|-))*)\s*$", l)
        if tab == 11:
            v = l.split()
            if not m and len(v) == 7 and all(re.fullmatch(r'[\d.,]+|-', x) for x in v): att = v; continue
            if m and att and len(m[2].split()) == 1: v = [m[2]] + att; att = None
            elif m and len(m[2].split()) == 8: v = m[2].split()
            else: continue
        elif not m: continue
        else: v = m[2].split()
        nom = re.sub(r'\s+', ' ', m[1]).strip().upper()
        if len(v) != k: rate[tab] += 1; continue
        try: v = [f_(x) for x in v]
        except ValueError: rate[tab] += 1; continue
        vus[nom] += 1; c = (reg, dis, nom, vus[nom]); D[c].update(zip(COL[tab], v)); lu[tab] += 1
        if tab == 1: ORD[c] = len(ORD); RET[c] = len(l) - len(l.lstrip())
T = pd.DataFrame([dict(region=a, district=b, nom=n, rang=r, ordre=ORD.get((a, b, n, r)), retrait=RET.get((a, b, n, r)), **v) for (a, b, n, r), v in D.items()]); T = T[T.ordre.notna() & T.population.notna()].sort_values('ordre').reset_index(drop=True)
ok = (T.hommes + T.femmes - T.population).abs() < 1; print('lignes', len(T), 'somme H+F juste', ok.mean().round(4), '| lues par tableau', dict(sorted(lu.items())), '| lignes de forme inattendue', dict(rate)); T = T[ok].reset_index(drop=True)
pile = []; feu = [True] * len(T); P, H = T.population.tolist(), T.hommes.tolist(); par = [''] * len(T)      # totaux retirés par l'arithmétique (cf. b8_annuaires.elague)
for i in range(len(T) - 1, -1, -1):
    t = h = 0; k = len(pile)
    while k and t < P[i]: k -= 1; t += P[pile[k]]; h += H[pile[k]]
    if P[i] > 0 and t == P[i] and h == H[i]:
        feu[i] = False
        for j in pile[k:]: par[j] = par[j] or T.nom[i]
        del pile[k:]
    pile.append(i)
T['parent'] = par; T['feu'] = feu
q = T.groupby(['region', 'district'], sort=False).agg(tete=('population', 'max'), nom=('nom', 'first')); q['feuilles'] = T[T.feu].groupby(['region', 'district']).population.sum(); q['ecart'] = q.feuilles - q.tete
print('districts', len(q), '| somme des têtes', int(q.tete.sum()), '| districts où paroisses ≠ total', (q.ecart != 0).sum()); print(q[q.ecart != 0].to_string())
# districts où l'arithmétique échoue (une ligne mal lue) : est un total toute ligne suivie d'une ligne plus en retrait ; gardé seulement si l'écart devient petit
for (r, d) in q[q.ecart != 0].index:
    x = T[(T.region == r) & (T.district == d)]; R = x.retrait.tolist(); z = [not (i + 1 < len(R) and R[i + 1] > R[i]) for i in range(len(R))]; e2 = int(x.population[z].sum() - q.tete[(r, d)]); print('  ', d, 'par retrait : écart', e2)
    T.loc[x.index, 'feu'] = z if abs(e2) < .03 * q.tete[(r, d)] else False
F = T[T.feu].drop(columns=['rang', 'ordre', 'feu', 'retrait']).copy()
print('paroisses', len(F), 'population', int(F.population.sum()), 'officielle 45 905 417 (pays entier)'); print(F.groupby('region').agg(n=('nom', 'size'), pop=('population', 'sum')).to_string())
e = F.dropna(subset=['menages_t12', 'menages']); print('contrôle eau : somme = ménages', ((e.eau_amelioree + e.eau_non_amelioree - e.menages_t12).abs() < 1).mean().round(4), '| ménages t12 = ménages t2', ((e.menages_t12 - e.menages).abs() < 1).mean().round(4))
F.to_parquet(S + '/base/ouganda_2024_paroisses.parquet'); v = F.drop(columns=['region', 'district', 'nom', 'parent']); print('mesures', int(v.notna().sum().sum()), '| part remplie', v.notna().mean().round(2).to_dict())
