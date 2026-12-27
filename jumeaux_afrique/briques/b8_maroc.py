"""Brique 8 : Maroc. 1) douars 2014 (HCP) : démographie, école, emploi, logement, réseaux, douar par douar. 2) communes 2004, 2014, 2024 (machinemirror/morocco-census, CC BY 4.0, d'après le HCP).
Usage : python3 b8_maroc.py <dossier de travail> <clone de morocco-census>
Sorties : base/maroc_douars_2014.parquet et base/maroc_communes_2004_2024.parquet (une ligne par valeur : lieu, secteur, indicateur, sexe, valeur).
« X » (petits douars masqués par le HCP) et « ... » (sans objet) ne sont pas des valeurs : ils sont retirés, jamais remplacés."""
import sys, re, collections, pandas as pd
from python_calamine import CalamineWorkbook
S, G = sys.argv[1], sys.argv[2]; F = S + '/neuf/nat/f/MAR/douars_2014.xlsx'
HAB, VIE, ECO, EMP, LOG, RES = 'Habitants', 'Conditions de vie', 'École', 'Économie et emploi', 'Logement et habitat précaire', 'Réseaux : eau, électricité, routes'
fr = lambda t: re.sub(r'\s+', ' ', re.sub(r'[\u0600-\u06FF]+[^A-Za-zÀ-ÿ]*', '', re.split(r'[—_]{2,}', str(t))[-1])).strip(' -—\n')
def lire(num, nh, deb):
    L = CalamineWorkbook.from_path(F).get_sheet_by_index(num).to_python(skip_empty_area=False); ent = []; cur = ''
    for j in range(max(map(len, L[:nh]))):
        col = [fr(L[i][j]) if j < len(L[i]) and str(L[i][j]).strip() else '' for i in range(deb, nh)]
        if col[0]: cur = col[0]
        ent.append(' | '.join(x for x in [cur] + col[1:] if x))
    return ent, L[nh:]
def secteur1(j): j = (j - 8) % 50; return HAB if j < 18 else VIE if j < 25 else ECO if j < 38 else EMP
def secteur2(j): return HAB if j < 11 else LOG if j < 26 else RES if j < 34 or j == 42 else VIE
E1, R1 = lire(1, 4, 1); E2, R2 = lire(2, 3, 0); print('entêtes', len(E1), len(E2), '| exemples', E1[8:12], E1[33:42], E2[9:16], E2[23:34])
V = []; num = lambda v: v if isinstance(v, (int, float)) else (float(v) if re.fullmatch(r'-?\d+(\.\d+)?', str(v).strip()) else None)
lieu = {}
for L, E, s, sx, nom in ((R1, E1, secteur1, lambda j: ('ensemble', 'hommes', 'femmes')[(j - 8) // 50], 'population'), (R2, E2, secteur2, lambda j: 'ensemble', 'menages')):
    n = 0
    for r in L:
        c = str(r[0]).split('.')[0].strip()
        if not re.fullmatch(r'\d{10,14}', c): continue
        lieu[c] = tuple(str(x).strip() for x in r[1:8]); n += 1
        for j in range(8, len(E)):
            if nom == 'menages' and j == 8: continue                  # population déjà donnée par la première feuille
            v = num(r[j]) if j < len(r) else None
            if v is not None: V.append((c, s(j), E[j], sx(j), v))
    print(nom, 'douars', n)
D = pd.DataFrame(V, columns='code secteur indicateur sexe valeur'.split()); D[['region', 'province', 'cercle', 'commune', 'fraction', 'douar', 'type']] = pd.DataFrame([lieu[c] for c in D.code], index=D.index)
for c in D.columns.drop('valeur'): D[c] = D[c].astype('category')
D.to_parquet(S + '/base/maroc_douars_2014.parquet'); e = D[D.sexe == 'ensemble']
p = e[e.indicateur.astype(str).str.fullmatch('Population')]; print('douars', D.code.nunique(), '| avec valeurs', p.code.nunique(), '| population', int(p.valeur.sum()), '(rurale officielle 2014 : 13 415 803)'); print('valeurs', len(D), 'dont ensemble', len(e)); print(e.secteur.value_counts().to_dict())
pc = e[~e.indicateur.astype(str).str.contains('Population|Nombre|moyen|Âge moyen|Descendance|synth|Distance|distance', regex=True)]; print('hors de 0-100 parmi les %', ((pc.valeur < 0) | (pc.valeur > 100.5)).sum())
# communes
R = []; ID = re.compile(r'code|name|province|source|sampled|is_urban|milieu')
def sec(c):
    if re.match(r'age_|population|pop_legal|pop_share|pct_female|hh_size|n_households|mig_|pct_migrant|n_lived', c) and c not in ('age_first_marriage',): return HAB
    if re.match(r'edu_|lit_|read_|pct_illit|pct_no_|pct_higher|dipl_|voc_|school', c): return ECO
    if re.match(r'activity|unempl|pop_active|occ_|sec_|pct_agri|pct_employer|pct_self|pct_public|pct_private|pct_family|pct_appren|pct_partner|pct_status', c): return EMP
    if re.match(r'dwell|pct_owner|pct_renter|tenure|persons_per|pct_slum|pct_kitchen|pct_toilet|pct_bath|uh_|n_urban', c): return LOG
    if re.match(r'pct_elec|pct_water|sewer|waste|road|commute', c): return RES
    return VIE
for y in (2004, 2014, 2024):
    d = pd.read_csv(f'{G}/data/processed/communes_{y}.csv', dtype={0: str}); k, nm = d.columns[0], 'name24' if y == 2024 else 'name14' if y == 2014 else None
    for c in d.columns:
        if ID.search(c) and not c.startswith('population'): continue
        v = pd.to_numeric(d[c], errors='coerce')
        R.append(pd.DataFrame(dict(annee=y, code=d[k], commune=d[nm] if nm else '', secteur=sec(c), indicateur=c, valeur=v)).dropna(subset=['valeur']))
R = pd.concat(R); R.to_parquet(S + '/base/maroc_communes_2004_2024.parquet'); print('communes', R.groupby('annee').code.nunique().to_dict(), 'valeurs', len(R), R.groupby('annee').size().to_dict()); print(R.secteur.value_counts().to_dict())
q = R[R.indicateur.isin(['population04', 'population14', 'population24'])]; print('population', q.groupby('annee').valeur.sum().astype(int).to_dict(), '(officielles : 29 680 069 ; 33 610 084 ; 36 828 330)')
