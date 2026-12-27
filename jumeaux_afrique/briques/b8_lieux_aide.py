"""Brique 8 : les lieux des projets d'aide, toutes sources réunies (IATI, AidData Banque mondiale 1.4.2, registres nationaux AidData).
Usage : python3 b8_lieux_aide.py <dossier de travail>   (lit neuf/iati/out et neuf/aid, écrit base/projets_aide.parquet et base/projets_aide_lieux.parquet)
Un lieu = un projet x un point (arrondi à 1 km). Le même projet et le même point vus dans deux sources ne comptent qu'une fois.
precision : exact (localité ou site), commune, region, pays. Une position au niveau région ou pays n'est jamais présentée comme un quartier."""
import sys, glob, re, os, numpy as np, pandas as pd
from scipy.spatial import cKDTree
S = sys.argv[1]; O = S + '/neuf/iati/out/'
V = pd.read_parquet(O + 'projets_villes.parquet'); L = pd.read_parquet(O + 'lieux_villes.parquet')
L = L[L.lat.notna() & L.lon.notna() & ~((L.lat.abs() < .01) & (L.lon.abs() < .01))].copy()
prec = lambda c, e: np.where(c.isin(['2', '3', '4']) & (e == '1'), 'exact', np.where(c.isin(['2', '3', '4']), 'commune', np.where(c == '1', 'region', 'inconnue')))
L['precision'] = prec(L.classe, L.exactitude); L['source'] = 'IATI'
L = L.merge(V[['id', 'editeur', 'pays', 'theme', 'code_bm', 'titre']], on='id')
SEC = lambda s: 'reseaux' if re.search(r'\b(14\d|21\d|23\d)', s) else ''
TIT = lambda t: 'logement' if re.search(r'housing|logement|habitat\b|shelter|mortgage', t, re.I) and not re.search('census|recensement', t, re.I) else 'quartier' if re.search(r'slum|informal settle|bidonville|quartier|upgrading of low|peri.?urban', t, re.I) else 'ville' if re.search(r'urban|urbain|\bcit(y|ies)\b|\bvilles?\b|municipal|metropol|land (admin|tenure|regis)|foncier', t, re.I) else ''
R = []; P = []
for d in glob.glob(S + '/neuf/aid/wb142/*/data') + glob.glob(S + '/neuf/aid/x_*/*/data'):
    if not os.path.exists(d + '/locations.csv'): continue
    nom = 'AidData ' + re.sub(r'_Geocoded.*', '', d.split('/')[-2]); p = pd.read_csv(d + '/projects.csv', dtype=str).fillna(''); l = pd.read_csv(d + '/locations.csv', dtype=str).fillna('')
    t = next(c for c in ('project_title', 'title') if c in p); s = p['ad_sector_codes'] if 'ad_sector_codes' in p else pd.Series('', index=p.index)
    p['theme'] = [TIT(a) or SEC(b) for a, b in zip(p[t], s)]
    x = l.merge(p[['project_id', 'theme', t, 'recipients_iso3']].rename(columns={t: 'titre'}), on='project_id')
    x['iso_gaz'] = x.gazetteer_adm_code.str.extract(r'\|6255146\|([A-Z]{2})')[0]; x = x[x.iso_gaz.notna()]
    x['precision'] = x.precision_code.map({'1': 'exact', '2': 'commune', '3': 'commune', '4': 'region', '5': 'region', '6': 'pays', '8': 'pays'}).fillna('inconnue')
    x['code_bm'] = x.project_id.where(x.project_id.str.fullmatch(r'P\d{6}'))
    x = x.rename(columns={'project_id': 'id', 'place_name': 'lieu'}).assign(lat=lambda z: pd.to_numeric(z.latitude, errors='coerce'), lon=lambda z: pd.to_numeric(z.longitude, errors='coerce'), source=nom, editeur='worldbank' if 'WorldBank' in nom else 'aims')
    R.append(x[['id', 'lieu', 'lat', 'lon', 'precision', 'source', 'editeur', 'theme', 'code_bm', 'titre']]); print(nom, 'projets', len(p), 'lieux Afrique', len(x), 'ville/logement/réseaux', (x.theme != '').sum())
T = pd.concat([L[['id', 'lieu', 'lat', 'lon', 'precision', 'source', 'editeur', 'theme', 'code_bm', 'titre', 'pays']]] + R, ignore_index=True); T = T[T.lat.notna()]
c = pd.read_parquet(S + '/base/cellules.parquet', columns=['lat', 'lon', 'pays'])
def xyz(a, o): a, o = np.radians(np.asarray(a, float)), np.radians(np.asarray(o, float)); return 6371 * np.c_[np.cos(a) * np.cos(o), np.cos(a) * np.sin(o), np.sin(a)]
c = c[c.pays.notna()]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import b0_inventaire as inv
d, i = cKDTree(xyz(c.lat, c.lon)).query(xyz(T.lat, T.lon)); T['iso3'] = pd.Series(c.pays.values[i], index=T.index).map(lambda x: x if len(str(x)) == 3 else inv.ISO2.get(x, '')); T['km_du_bati'] = d.round(1)
T['iso3'] = T.iso3.fillna('').astype(str); T.loc[d > 150, 'iso3'] = ''                                        # hors d'Afrique (projet mondial) : écarté
hors = pd.Series([bool(b) and not (a and a in b) for a, b in zip(T.iso3, T.pays.fillna(''))], index=T.index)
print('points hors du pays déclaré', int((hors & (T.iso3 != '')).sum()), '| hors Afrique', (T.iso3 == '').sum()); T['pays_different'] = hors
T = T[T.iso3 != '']; T['cle'] = T.code_bm.fillna(T.id); T['g'] = T.lat.round(2).astype(str) + ',' + T.lon.round(2).astype(str)
T['ordre'] = T.precision.map({'exact': 0, 'commune': 1, 'region': 2, 'pays': 3, 'inconnue': 4}); n = len(T); tl = T.sort_values('ordre')
src = tl.groupby(['cle', 'g']).source.agg(lambda s: ' + '.join(sorted(set(s)))); T = tl.drop_duplicates(['cle', 'g']).set_index(['cle', 'g']).assign(sources=src).reset_index()
# le registre 'aiddata' publié dans l'IATI reprend les registres nationaux : même titre et même point = même lieu
T['t'] = T.titre.str.lower().str.replace(r'\W+', ' ', regex=True).str.strip(); T = T.sort_values('ordre'); du = T.duplicated(['t', 'g']) & (T.t.str.len() > 12); print('même titre et même point dans deux registres', du.sum()); T = T[~du]
T.drop(columns=['ordre', 't', 'g', 'source']).to_parquet(S + '/base/projets_aide_lieux.parquet'); V.drop(columns=['parent']).to_parquet(S + '/base/projets_aide.parquet')
print('lieux', n, '->', len(T), 'sans doublon ; projets', T.cle.nunique(), 'pays', T.iso3.nunique()); print(T.groupby(['theme', 'precision']).size().unstack(fill_value=0).to_string()); print(T.sources.str.split(' + ', regex=False).explode().value_counts().to_dict())
u = T[T.theme.isin(['logement', 'quartier', 'ville'])]; print('ville et logement', len(u), 'lieux,', u.cle.nunique(), 'projets,', u.iso3.nunique(), 'pays'); print(u.iso3.value_counts().head(12).to_dict(), 'aucun :', sorted(set(c.pays) - set(u.iso3)))
