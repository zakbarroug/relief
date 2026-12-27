"""Brique 10 : Égypte, village par village et quartier par quartier, avec deux fichiers ouverts (CC BY 4.0). Usage : python3 b10_egypte.py <dossier de travail>
1996 : CEDEJ et UMR Géographie-cités, doi 10.5281/zenodo.13789329 (contours, population, instruction, situation familiale).
2017 : université du Caire, doi 10.5281/zenodo.23269874 (villages seulement : logement, eau, égouts, gaz, école, établissements)."""
import sys, struct, re, collections, pandas as pd
from pyproj import Transformer
S = sys.argv[1]; Z = S + '/neuf/egy/'
HAB, LOG, RES, VIE, ECO, TRA = 'Habitants', 'Logement et habitat précaire', 'Réseaux : eau, électricité, routes', 'Conditions de vie', 'École', 'Économie et emploi'
def dbf(p):
    b = open(p, 'rb').read(); n, h, r = struct.unpack('<IHH', b[4:12]); F = []; i = 32; R = []
    while b[i] != 13: F.append(b[i + 16]); i += 32
    for k in range(n):
        x = b[h + k * r:h + (k + 1) * r]; j = 1; v = []
        for l in F: v.append(x[j:j + l].decode('cp1256', 'replace').replace('\xa0', ' ').strip()); j += l
        R.append(v)
    return R
def centres(p):  # centre de surface du plus grand morceau
    b = open(p, 'rb').read(); i = 100; O = []
    while i < len(b):
        L = struct.unpack('>i', b[i + 4:i + 8])[0] * 2; c = b[i + 8:i + 8 + L]; i += 8 + L
        if struct.unpack('<i', c[:4])[0] == 0: O.append(None); continue
        a, n = struct.unpack('<ii', c[36:44]); P = list(struct.unpack('<%di' % a, c[44:44 + 4 * a])) + [n]; X = struct.unpack('<%dd' % (2 * n), c[44 + 4 * a:44 + 4 * a + 16 * n]); best = (0, X[0], X[1])
        for s, e in zip(P, P[1:]):
            q = [(X[2 * k] - X[0], X[2 * k + 1] - X[1]) for k in range(s, e)]; w = [u[0] * v[1] - v[0] * u[1] for u, v in zip(q, q[1:])]; A = sum(w) / 2
            if abs(A) > best[0]: best = (abs(A), X[0] + sum((u[0] + v[0]) * z for u, v, z in zip(q, q[1:], w)) / 6 / A, X[1] + sum((u[1] + v[1]) * z for u, v, z in zip(q, q[1:], w)) / 6 / A)
        O.append(best)
    return O
def nb(x):
    try: x = int(float(x or 0)); return x if x >= 0 else None
    except ValueError: return None
def cle(x): return re.sub(r'[\s()\-_./]+', '', re.sub('[أإآ]', 'ا', re.sub('[ىي]', 'ي', x.replace('ة', 'ه')))).replace('ـ', '')
tr = Transformer.from_crs(32636, 4326, always_xy=True); vus = set(); U = []; M = []
NIV = {'shiyâkha': 'quartier', 'qism': 'quartier', 'madîna': 'ville', 'madîna.': 'ville'}
GOV = {}
for v, c in zip(dbf(Z + 'zenodo1996/egypt.dbf'), centres(Z + 'zenodo1996/egypt.shp')):
    k = (v[3], v[37]) if v[37].isdigit() and v[37] != '0' else (v[3], v[7], v[13]); pop, h, f = nb(v[42]), nb(v[43]), nb(v[52])
    if k in vus or not v[13] or c is None: continue
    vus.add(k)
    if v[41] == 'markaz': continue  # total d'un district, pas un lieu
    lon, lat = tr.transform(c[1], c[2]); U.append(dict(id='EGY96-%s-%s' % (v[3], v[37] or v[7]), gov=v[3], gouvernorat=v[5], district=v[4], nom=v[13], nom_ar=v[14] or v[40], niveau=NIV.get(v[41], 'village'), lon=round(lon, 5), lat=round(lat, 5), km2=round(c[0] / 1e6, 3), pop=pop, hommes=h, femmes=f, juste=pop is not None and h is not None and f is not None and h + f == pop, v=v))
D = pd.DataFrame(U); print('1996 : lieux', len(D), D.niveau.value_counts().to_dict(), 'population', int(D['pop'].sum()), '| hommes + femmes = total :', int(D.juste.sum()))
def aj(an, src, lieu, sec, ind, cat, sexe, val, uni, st, compte):
    if val is not None and val == val: M.append(('EGY', an, src, lieu, sec, ind, cat, sexe, val, uni, st, compte))
S96, S17 = 'CAPMAS, recensement 1996 (CEDEJ et Géographie-cités, CC BY 4.0)', 'CAPMAS, recensement 2017 (université du Caire, CC BY 4.0)'
NI = ['plus haut que la licence', 'diplôme après la licence', 'université', 'supérieur court', 'secondaire', 'collège', 'primaire', 'sait lire et écrire', 'illettré']; MA = ['marié', 'veuf', 'divorcé', 'marié (total)', 'contrat signé', 'jamais marié']
for r in U:
    if not r['juste'] or not r['pop']: continue
    v = r['v']; I = r['id']; aj(1996, S96, I, HAB, 'population', '', 'ensemble', r['pop'], 'habitants', 'mesuré', True); aj(1996, S96, I, HAB, 'population', '', 'hommes', r['hommes'], 'habitants', 'mesuré', False); aj(1996, S96, I, HAB, 'population', '', 'femmes', r['femmes'], 'habitants', 'mesuré', False)
    H, F = [nb(x) for x in v[17:27]], [nb(x) for x in v[27:37]]
    if None in H + F or sum(H[1:]) != H[0] or sum(F[1:]) != F[0]: r['ecole'] = False; continue
    r['ecole'] = True
    for n, a, b in zip(NI, H[1:], F[1:]): aj(1996, S96, I, ECO, "niveau d'instruction, 10 ans et plus", n, 'ensemble', a + b, 'personnes', 'mesuré', True); aj(1996, S96, I, ECO, "niveau d'instruction, 10 ans et plus", n, 'hommes', a, 'personnes', 'mesuré', False); aj(1996, S96, I, ECO, "niveau d'instruction, 10 ans et plus", n, 'femmes', b, 'personnes', 'mesuré', False)
print('1996 : instruction, lignes dont la somme est juste', sum(bool(r.get('ecole')) for r in U), 'sur', sum(1 for r in U if r['juste'] and r['pop']))
V = pd.read_excel(Z + 'zenodo/Data.xlsx'); V = V[V.Village_ID.notna() & pd.to_numeric(V.Pop_Total, errors='coerce').notna()]
C = [(HAB, 'population', '', 'Pop_Total', 'habitants'), (HAB, 'nombre de ménages', '', 'Households', 'ménages'), (LOG, 'nombre de pièces', '', 'Rooms', 'pièces'), (RES, 'égouts', 'réseau public', 'HH_Sewage_PublicNet', 'ménages'), (RES, 'eau courante', 'robinet dans le logement', 'HH_Tap_InHome', 'ménages'), (LOG, 'salle de bain', 'aucune', 'HH_Bath_None', 'ménages'), (LOG, 'salle de bain', 'partagée', 'HH_Bath_Shared', 'ménages'), (RES, 'énergie de cuisson', 'gaz de ville', 'HH_Fuel_NaturalGas', 'ménages'), (RES, 'énergie de cuisson', 'autre', 'HH_Fuel_NonGas', 'ménages'), (ECO, 'scolarité', 'abandon', 'P_Dropped', 'personnes'), (ECO, 'scolarité', 'en cours', 'P_Current', 'personnes'), (ECO, 'scolarité', 'terminée', 'P_Completed', 'personnes'), (TRA, 'établissements', 'total', 'Est_Total', 'établissements'), (TRA, 'établissements', 'en activité', 'Est_Active', 'établissements'), (TRA, 'établissements', 'fermés définitivement', 'Est_ClosedPerm', 'établissements'), (TRA, 'établissements', 'fermés temporairement', 'Est_ClosedTemp', 'établissements'), (TRA, 'établissements', 'vides', 'Est_Vacant', 'établissements')]
X = [(HAB, 'population', '', 'Pop_Male', 'hommes'), (HAB, 'population', '', 'Pop_Female', 'femmes'), (ECO, 'illettrisme, 10 ans et plus', 'illettrées', 'F10_Illiterate', 'femmes'), (ECO, 'illettrisme, 10 ans et plus', 'total', 'F10_Total', 'femmes')]
for r in V.to_dict('records'):
    if not r['Pop_Total'] or r['Pop_Male'] + r['Pop_Female'] != r['Pop_Total']: continue
    I = 'EGY17-' + r['Village_ID']
    for sec, i, c, k, u in C: aj(2017, S17, I, sec, i, c, 'ensemble', r[k], u, 'mesuré', True)
    for sec, i, c, k, sx in X: aj(2017, S17, I, sec, i, c, sx, r[k], 'personnes', 'mesuré', False)
print('2017 : villages', len(V), 'population', int(V.Pop_Total.sum()))
G = {'Alexandria': '02', 'Damietta': '11', 'Dakahlia': '12', 'Sharkia': '13', 'Qalyubia': '14', 'Kafr El Sheikh': '15', 'Gharbia': '16', 'Menoufia': '17', 'Beheira': '18', 'Ismailia': '19', 'Giza': '21', 'Bani Souwaif': '22', 'Fayoum': '23', 'Minya': '24', 'Assiut': '25', 'Sohag': '26', 'Qena': '27', 'Aswan': '28', 'Luxor': '29', 'Red Sea': '31', 'New Valley': '32', 'Matrouh': '33', 'North Sinai': '34', 'South Sinai': '35'}
D['cle'] = D.nom_ar.map(cle); V['gov'] = V.Governorate.map(G); V['cle'] = V.Village_AR.astype(str).map(cle)
a = D[(D.niveau == 'village') & D.juste & ~D.duplicated(['gov', 'cle'], keep=False)]; b = V[~V.duplicated(['gov', 'cle'], keep=False)]
J = b.merge(a[['gov', 'cle', 'id', 'district', 'lon', 'lat', 'km2', 'pop']], on=['gov', 'cle']); J = J[(J['pop'] > 0) & (J.Pop_Total > 0)]; J['rapport'] = J.Pop_Total / J['pop']; J['sur'] = J.rapport.between(.5, 4)
print('villages reliés 1996-2017', len(J), 'sur', len(V), '| évolution plausible', int(J.sur.sum()), '| croissance médiane', round(J[J.sur].rapport.median(), 3))
T = J[J.sur]; pd.DataFrame(dict(id_2017='EGY17-' + T.Village_ID, id_1996=T.id, gouvernorat=T.Governorate, district=T.Markaz_Kism, village=T.Village_EN, village_ar=T.Village_AR, lon=T.lon, lat=T.lat, km2=T.km2, population_1996=T['pop'].astype(int), population_2017=T.Pop_Total.astype(int), evolution=(T.rapport - 1).round(4), statut='relié par le nom, unique dans le gouvernorat')).to_parquet(S + '/base/egypte_trajectoires_1996_2017.parquet')
D.drop(columns=['v', 'cle']).to_parquet(S + '/base/egypte_lieux_1996.parquet')
W = V.merge(J[J.sur][['Village_ID', 'lon', 'lat', 'km2']], on='Village_ID', how='left'); pd.DataFrame(dict(id='EGY17-' + W.Village_ID, gouvernorat=W.Governorate, district=W.Markaz_Kism, nom=W.Village_EN, nom_ar=W.Village_AR, niveau='village', lon=W.lon, lat=W.lat, pop=W.Pop_Total)).to_parquet(S + '/base/egypte_villages_2017.parquet')
O = pd.DataFrame(M, columns='iso3 annee source lieu secteur indicateur categorie sexe valeur unite statut compte'.split()); O['valeur'] = O.valeur.astype(float); O.to_parquet(S + '/base/mesures_egypte.parquet')
print(O.groupby(['annee', 'compte']).size().to_dict(), O[O.compte].groupby(['annee', 'secteur']).size().to_dict()); print('doubles', int(O.duplicated(['annee', 'lieu', 'indicateur', 'categorie', 'sexe']).sum()))
q = D[D.niveau == 'quartier']; print('quartiers', len(q), q.gouvernorat.value_counts().head(5).to_dict(), 'habitants', int(q['pop'].sum())); print(D.groupby('gouvernorat')['pop'].sum().astype(int).to_dict())
