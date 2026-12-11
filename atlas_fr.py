"""Pays test France — le moteur : scan d'un site, alertes, fiche, comparaison de deux sites.

Les données sont chargées une seule fois (fonction donnees) : le premier scan prend quelques secondes,
les suivants environ une seconde. Utilisé par scan_parcelle.py, comparer.py et interface.py.
"""
from pathlib import Path
from functools import lru_cache
import html, json, os, re, time, unicodedata
import numpy as np, pandas as pd, requests
import pyarrow.parquet as pq
from pyproj import Transformer
from scipy.spatial import cKDTree
from concurrent.futures import ThreadPoolExecutor
import math
from cartes import nombre as f, carte, SESSION
import budget


def pts(v, d=1, signe=True, mot='point'):
    """Nombre suivi de « point », accordé (pluriel à partir de 2)."""
    return f"{f(v, d, signe)} {mot}{'s' if abs(round(float(v), d)) >= 2 else ''}"

SITE = ['pauvrete_15', 'ecart_agglo_15', 'niveau_vie_relatif_15', 'social_15', 'collectif_15', 'proprietaires_15', 'seuls_15',
        'familles_nombreuses_15', 'monoparentaux_15', 'jeunes_15', 'ages_15', 'l_menages', 'l_agglo', 'l_poche']

# Ressemblance entre un site et une opération passée : le profil des habitants et du logement (SITE), plus ce que le site annonce mesurer autour, à savoir
# les grandes copropriétés anciennes, les transports, les équipements et les emplois.
AUTOUR = ['copro_anciennes', 'l_arrets', 'l_vie', 'l_emplois']; JUMEAU = SITE + AUTOUR
SEUIL_JUMEAU = 1.5          # un jumeau montré sur la carte ne s'écarte du site de plus de 1,5 écart type sur AUCUN indicateur : mieux vaut peu de jumeaux que des jumeaux qui n'en sont pas
NOMS_INDICATEURS = {'pauvrete_15': 'ménages à bas revenus', 'ecart_agglo_15': "écart de revenus avec l'agglomération", 'niveau_vie_relatif_15': 'niveau de vie', 'social_15': 'logement social',
                    'collectif_15': 'part de logements collectifs', 'proprietaires_15': 'part de propriétaires', 'seuls_15': 'personnes seules', 'familles_nombreuses_15': 'familles nombreuses',
                    'monoparentaux_15': 'familles monoparentales', 'jeunes_15': 'moins de 18 ans', 'ages_15': '65 ans et plus', 'l_menages': 'nombre de ménages autour', 'l_agglo': "taille de l'agglomération",
                    'l_poche': 'distance au secteur de concentration', 'copro_anciennes': 'grandes copropriétés anciennes', 'l_arrets': 'transports', 'l_vie': 'commerces et équipements', 'l_emplois': 'emplois accessibles'}

ICI = Path(__file__).resolve().parent; D = ICI / 'donnees'
EMP = Path(os.environ['RELIEF_BPE']) if os.environ.get('RELIEF_BPE') else ICI.parents[2] / '2026-12-01/housing-atlas-empreinte/donnees'      # en ligne : dossier donné par l'hébergeur
VERS_3035 = Transformer.from_crs(4326, 3035, always_xy=True); VERS_WGS = Transformer.from_crs(3035, 4326, always_xy=True)
IDF = {'77', '78', '91', '92', '93', '94', '95'}


@lru_cache(maxsize=1)
def donnees():
    s = pd.read_parquet(D / 'socle.parquet').join(pd.read_parquet(D / 'ilots_poches.parquet')[['poche_15', 'poche_21']])
    s = s[s.aav.notna()].reset_index(drop=True)
    b = pq.read_table(EMP / 'BPE25.parquet', columns=['TYPEQU', 'LONGITUDE', 'LATITUDE']).to_pandas()
    b['lon'], b['lat'] = pd.to_numeric(b.LONGITUDE, errors='coerce'), pd.to_numeric(b.LATITUDE, errors='coerce'); b = b.dropna(subset=['lon'])
    b = b[b.TYPEQU.str[0].isin(list('ABCDF')) & b.lat.between(41, 52) & b.lon.between(-6, 10)]
    bx, by = VERS_3035.transform(b.lon.values, b.lat.values)
    p21, p15 = s[s.poche_21 >= 0], s[s.poche_15 >= 0]
    em = pd.read_parquet(D / 'emplois_communes.parquet'); ar = pd.read_parquet(D / 'arrets.parquet')
    vp = pd.read_parquet(D / 'ventes_sur_plan.parquet'); co = pd.read_parquet(D / 'coproprietes.parquet', columns=['x', 'y', 'logements', 'periode', 'qpv', 'nom'])
    T = pd.read_parquet(D / 'temoins.parquet', columns=['dist_poche_15', 'dist_poche_21', 'pauvrete_15', 'd_pauvrete'])
    pres = (T.dist_poche_15 > 300) & (T.dist_poche_15 <= 1000)
    reperes = dict(temoins_rattrapes_1km=float(100 * (T.dist_poche_21[pres] <= 300).mean()), pente_pauvre=float(T[T.pauvrete_15 > 20].d_pauvrete.mean()),
                   pente_autre=float(T[T.pauvrete_15 <= 20].d_pauvrete.mean()))
    arbre = cKDTree(s[['x', 'y']].to_numpy()); O = pd.read_parquet(D / 'operations_acces.parquet')
    # Communes hors attraction des villes (code CSZ) : pas d'agglomération. Leur taille de référence est celle de la commune, pas celle de toute la France rurale.
    men_com = s.groupby('insee_com').men_21.sum(); hz = (O.aav == 'CSZ').to_numpy()
    if hz.any():
        O.loc[hz, 'l_agglo'] = np.log(men_com.reindex(s.insee_com.to_numpy()[arbre.query(O.loc[hz, ['x', 'y']].to_numpy())[1]]).to_numpy().clip(min=50))
    # Indicateurs d'alentour des opérations, mesurés comme pour un site scanné
    ga = co[(co.logements >= 100) & co.periode.isin(['DE_1949_A_1960', 'DE_1961_A_1974'])]; lg = ga.logements.to_numpy()
    O['copro_anciennes'] = (np.array([lg[v].sum() for v in cKDTree(ga[['x', 'y']].to_numpy()).query_ball_point(O[['x', 'y']].to_numpy(), 500)]) / O.menages.to_numpy() * 100).clip(max=100)
    O['l_arrets'] = np.log1p(O.arrets_500m); O['l_vie'] = np.log1p(1000 * (O.eq_commerces + O.eq_services + O.eq_sport_culture) / O.menages); O['l_emplois'] = np.log(O.emplois_par_menage_10km.clip(lower=0.05))
    # Arrêts d'OpenStreetMap complétés par le fichier national (étape 14), rangés par mode. Sans ce fichier, seul le décompte du fichier national de 2021 est disponible.
    ao = pd.read_parquet(D / 'arrets_osm.parquet') if (D / 'arrets_osm.parquet').exists() else None
    transports = {m: (g.nom.to_numpy(), cKDTree(g[['x', 'y']].to_numpy())) for m, g in ao.groupby('mode')} if ao is not None else None
    return dict(s=s, arbre=arbre, men_com=men_com, transports=transports, p21=p21, arbre_p21=cKDTree(p21[['x', 'y']].to_numpy()), arbre_p15=cKDTree(p15[['x', 'y']].to_numpy()),
                poches=pd.read_parquet(D / 'poches.parquet'), O=O,
                A=pd.read_csv(D / 'agglomerations.csv', dtype={'aav': str}).set_index('aav'), bpe_arbre=cKDTree(np.c_[bx, by]), bpe_dom=b.TYPEQU.str[0].to_numpy(),
                emplois=em, arbre_emplois=cKDTree(em[['x', 'y']].to_numpy()), arbre_arrets=cKDTree(ar[['x', 'y']].to_numpy()),
                ventes=vp, arbre_ventes=cKDTree(vp[['x', 'y']].to_numpy()), copros=co, arbre_copros=cKDTree(co[['x', 'y']].to_numpy()),
                reperes=reperes, long=pd.read_csv(D / 'recul_long.csv'), plafonds=json.loads((D / 'plafonds_2026.json').read_text(encoding='utf8')),
                loyers=json.loads((D / 'loyers_2026.json').read_text(encoding='utf8')))


def _service_adresses(chemin, params, delai=20):
    """Appel au service d'adresses de la Géoplateforme, avec trois essais en cas de panne passagère."""
    derniere = None
    for essai in range(3):
        try:
            r = SESSION.get('https://data.geopf.fr/geocodage/' + chemin, params=params, timeout=delai)
            if r.status_code < 500:
                r.raise_for_status(); return r.json().get('features', [])
            derniere = f'erreur {r.status_code}'
        except requests.RequestException as e:
            derniere = type(e).__name__
        time.sleep(1.5 * (essai + 1))
    raise ValueError(f"Le service d'adresses ne répond pas ({derniere}). Réessayez dans un instant, ou placez le site sur la carte.")


def _recherche(q, **filtres):
    """Recherche d'adresse, sans l'outre-mer : l'outil ne couvre que la France métropolitaine (Corse comprise)."""
    return [f for f in _service_adresses('search', {'q': q, 'limit': 10, **filtres}) if not str(f['properties'].get('citycode', '')).startswith(('97', '98'))][:5]


def _centre_habite(com):
    """Le point de la commune tombe parfois hors du bourg. Dans une petite commune, on prend alors l'endroit qui a le plus de ménages dans 500 m."""
    lon, lat = com['geometry']['coordinates'][:2]
    try:
        d = donnees(); s = d['s']; c = s[s.insee_com == com['properties'].get('citycode')]
        if len(c) and c.men_21.sum() < 20000:
            men = s.men_21.to_numpy(); autour = lambda x, y: float(np.nansum(men[d['arbre'].query_ball_point([x, y], 500)]))
            v = [autour(x, y) for x, y in c[['x', 'y']].to_numpy()]; k = int(np.argmax(v))
            if autour(*VERS_3035.transform(lon, lat)) < 0.5 * v[k]:
                lon, lat = VERS_WGS.transform(float(c.x.iat[k]), float(c.y.iat[k]))
    except Exception:
        pass
    return lat, lon


def geocoder(adresse):
    """Adresse → (lat, lon, libellé, code commune). Refuse plutôt que de choisir une ville au hasard.

    Si l'adresse se termine par « , commune », la commune est trouvée d'abord et la rue cherchée dedans ;
    si la rue n'y existe pas, on prend le centre de la commune et le libellé le dit.
    """
    adresse = ' '.join(adresse.split()); morceaux = [m.strip() for m in adresse.split(',') if m.strip()]
    sortie = lambda ft, lib=None: (ft['geometry']['coordinates'][1], ft['geometry']['coordinates'][0], lib or ft['properties'].get('label', adresse), ft['properties'].get('citycode', ''))
    if len(morceaux) >= 2:
        communes = _recherche(morceaux[-1], type='municipality')
        if communes and communes[0]['properties'].get('score', 0) >= 0.6:
            # Plusieurs communes peuvent porter le même nom (Saint-Denis, Valence…) : on cherche la rue dans chacune
            haut = communes[0]['properties']['score']; candidates = [c for c in communes if c['properties'].get('score', 0) >= max(0.6, haut - 0.05)]
            rue = ', '.join(morceaux[:-1]); trouvees = []
            for com in candidates:
                rues = _recherche(rue, citycode=com['properties']['citycode'])
                if rues and rues[0]['properties'].get('score', 0) >= 0.5:
                    trouvees.append(rues[0])
            nom = lambda c: f"{c['properties'].get('label')} ({c['properties'].get('postcode', '')[:2]})"
            if len(trouvees) == 1:
                return sortie(trouvees[0])
            if len(trouvees) > 1:
                raise ValueError('Cette rue existe dans plusieurs communes : ' + ' ; '.join(t['properties'].get('label', '') for t in trouvees[:4]) + '. Ajoutez le code postal.')
            if len(candidates) > 1:
                raise ValueError('Rue introuvable, et plusieurs communes portent ce nom : ' + ' ; '.join(nom(c) for c in candidates[:4]) + '. Vérifiez la rue et ajoutez le code postal.')
            com = candidates[0]
            lat, lon = _centre_habite(com)
            return lat, lon, f"{com['properties'].get('label')} (rue non trouvée : centre de la commune)", com['properties'].get('citycode', '')
    ft = _recherche(adresse)
    if not ft:
        raise ValueError(f'Adresse introuvable : {adresse}')
    meilleur = ft[0]; score = meilleur['properties'].get('score', 0); propositions = ' ; '.join(x['properties'].get('label', '') for x in ft[:3])
    if score < 0.6:
        raise ValueError(f'Adresse incertaine : {adresse}. Propositions : {propositions}. Précisez la commune après une virgule.')
    rivales = [x for x in ft[1:] if x['properties'].get('score', 0) >= score - 0.02 and x['properties'].get('citycode') != meilleur['properties'].get('citycode')]
    if rivales and meilleur['properties'].get('type') != 'municipality':
        raise ValueError(f'Plusieurs communes ont cette adresse : {propositions}. Précisez la commune après une virgule.')
    return sortie(meilleur)


def geocoder_inverse(lat, lon):
    try:
        j = _service_adresses('reverse', {'lon': lon, 'lat': lat, 'limit': 1}, 8)[0]['properties']
        return re.sub(r'^9999\s+', '', j.get('label', f'{lat:.4f}, {lon:.4f}')), j.get('citycode', '')
    except Exception:
        return f'{lat:.4f}, {lon:.4f}', ''


_LIEUX = {}


def _lieu_operation(x, y, commune):
    """Rue et département d'une opération, par géocodage inverse, gardés en cache sur disque."""
    cache = D / 'lieux_operations.json'
    if not _LIEUX and cache.exists():
        _LIEUX.update(json.loads(cache.read_text(encoding='utf8')))
    cle = f'{x:.0f}_{y:.0f}'
    if cle not in _LIEUX:
        lo, la = VERS_WGS.transform(x, y)
        try:
            j = SESSION.get('https://data.geopf.fr/geocodage/reverse', params={'lon': lo, 'lat': la, 'limit': 1}, timeout=8).json()['features'][0]['properties']
            ctx = (j.get('context') or '').split(',')
            _LIEUX[cle] = [f"{j.get('street') or j.get('name')}, {j.get('city')}", ctx[1].strip() if len(ctx) > 1 else '']
            cache.write_text(json.dumps(_LIEUX, ensure_ascii=False), encoding='utf8')
        except Exception:
            return commune, ''
    return tuple(_LIEUX[cle])


def lire_description(texte):
    """Lecture d'une description libre par règles simples. Renvoie le programme, le lieu et si c'est compris."""
    texte = texte.replace('’', "'")                 # apostrophe typographique
    t = texte.lower().replace(' ', ' ').replace('\xa0', ' ')
    n = lambda motif: (lambda m: int(m.group(1).replace(' ', '')) if m else None)(re.search(motif, t))
    prog = {k: n(rf'(\d[\d ]*)\s*(?:logements?\s*)?{k}\b') or 0 for k in SOCIAL}
    prog['accession'] = n(r"(\d[\d ]*)\s*(?:logements?\s*)?(?:en\s+|d')?(?:accession|priv[ée]s?|libres?)") or 0
    total = n(r'(\d[\d ]*)\s*logements')
    pct = re.search(r"(\d+)\s*%\s*(?:de\s*|d')?(?:logements?\s*)?(?:interm[ée]diaires?|pls|pli)", t)
    if sum(prog.values()) == 0 and total:
        inter = round(total * int(pct.group(1)) / 100) if pct else 0
        prog = {'plai': 0, 'plus': total - inter - prog['accession'], 'pls': inter, 'pli': 0, 'accession': prog['accession']}
    voie = r"(?:rue|avenue|av\.|allée|boulevard|bd|chemin|place|impasse|route|quai|cours|square|sentier|passage|voie|zac|lotissement)"
    adresse = re.search(rf"((?:\d+\s*(?:bis|ter)?[, ]+)?{voie}\s[^.;\n,]{{2,60}}?)(?:\s+(?:à|aux?)\s+|,\s*)([^.;\n,]{{2,40}})", texte, re.I)
    lieu = re.search(r"\b(?:à|au|aux|sur|situ[ée]e?s?)\s+((?:\d+[, ]+)?[^.;\n]{4,80})", texte)
    ou = f"{adresse.group(1).strip()}, {adresse.group(2).strip(' ,')}" if adresse else lieu.group(1).strip(' ,') if lieu else None
    return completer(dict(programme=prog, lieu=ou, total=total))


SURFACE_EXEMPLE = 65          # m² de surface utile du logement pris en exemple dans la fiche
SOCIAL = ('plai', 'plus', 'pls', 'pli')
SEUIL_ARRETS = 0.5      # en ville, moins d'un arrêt pour 2 000 ménages dans 2 km : le réseau manque aux fichiers, on ne conclut pas (le minimum observé à Paris est 1,2 pour 1 000)
FINANCEMENTS = SOCIAL + ('accession',)


def coefficient_structure(nombre_logements, surface_utile_totale):
    """Coefficient de structure de l'avis des loyers (annexe 6) : 0,77 × (1 + nombre de logements × 20 m² / surface utile totale)."""
    return 0.77 * (1 + nombre_logements * 20 / surface_utile_totale)


def _cle_commune(t):
    return re.sub(r'[^a-z]', '', unicodedata.normalize('NFKD', str(t)).encode('ascii', 'ignore').decode().lower())


def loyers_du_site(loyers, commune, dep, zone_123=None, zone_abc=None):
    """Loyers maximaux de zone applicables au site, par financement. Renvoie pour chacun une liste de (zone, €/m²).

    Une seule valeur quand la zone de la commune est connue (listes du ministère, étape 16) ; sinon les valeurs possibles.
    """
    c = _cle_commune(commune); paris = dep == '75'
    i_bis = paris or (dep in ('92', '93', '94') and c in {_cle_commune(x) for x in loyers['zone_I_bis']})
    a_bis = paris or c in {_cle_commune(x) for x in loyers['zone_A_bis'].get(dep, [])}
    out = {}
    for k in ('plai', 'plus'):
        t = loyers[k]
        if dep in ('2A', '2B'):
            out[k] = [('Corse', t['Corse'])]
        elif zone_123 in t:
            out[k] = [('zone ' + zone_123, t[zone_123])]
        elif i_bis:
            out[k] = [('zone I bis', t['I bis'])]
        elif dep in IDF or dep in ('92', '93', '94'):
            out[k] = [('zone I', t['I']), ('zone II', t['II'])]
        else:
            out[k] = [('zone II', t['II']), ('zone III', t['III'])]
    if dep in ('2A', '2B'):
        out['pls'] = [('zone ' + zone_abc, loyers['pls_corse'][zone_abc])] if zone_abc in loyers['pls_corse'] else [('zone ' + z, v) for z, v in loyers['pls_corse'].items()]
    elif zone_abc in loyers['pls']:
        out['pls'] = [('zone ' + zone_abc, loyers['pls'][zone_abc])]
    elif a_bis:
        out['pls'] = [('zone A bis', loyers['pls']['A bis'])]
    else:
        out['pls'] = [('zone ' + z, loyers['pls'][z]) for z in ('A', 'B1', 'B2', 'C')]
    return dict(valeurs=out, i_bis=bool(i_bis or zone_123 == 'I bis'), a_bis=bool(a_bis or zone_abc == 'A bis'), zone_123=zone_123, zone_abc=zone_abc)


def completer(j):
    """Si un total est annoncé et dépasse la somme des financements, le reste est placé en PLUS et signalé."""
    prog = j['programme']; total = j.get('total') or 0; reste = total - sum(prog.values())
    j['a_preciser'] = list(j.get('a_preciser') or [])
    if reste > 0:
        prog['plus'] += reste
        j['a_preciser'].insert(0, f"{reste} logements sans financement précisé ont été placés en PLUS : corrigez si besoin")
    j['compris'] = sum(prog.values()) > 0
    return j


def scanner(lat, lon, programme, citycode='', contour=None, avec_carte=True):
    """programme : {'plai': n, 'plus': n, 'pls': n, 'pli': n}. contour : liste de (lat, lon) ou None."""
    t0 = time.time(); d = donnees(); s = d['s']
    # logements = logements sociaux (les alertes portent sur eux) ; l'accession est la part privée du même programme
    logements = int(sum(programme.get(k, 0) for k in SOCIAL)); accession = int(programme.get('accession', 0) or 0)
    if logements == 0:
        raise ValueError('Indiquez au moins un logement social (PLAI, PLUS, PLS ou PLI) : l\'outil compare le programme à des opérations de logement social.')
    part_inter = 100 * (programme.get('pls', 0) + programme.get('pli', 0)) / max(logements, 1)
    surface_ha = None
    if contour and len(contour) >= 3:
        P = np.array([VERS_3035.transform(lo, la) for la, lo in contour])
        surface_ha = abs(np.dot(P[:, 0], np.roll(P[:, 1], 1)) - np.dot(P[:, 1], np.roll(P[:, 0], 1))) / 2 / 1e4
        x, y = P.mean(axis=0); lon, lat = VERS_WGS.transform(x, y)
    else:
        x, y = VERS_3035.transform(lon, lat)
    # voisinage : 500 m ; si moins de 50 ménages, on élargit à 1 km puis 2 km et le site est signalé comme isolé
    for rayon in (500, 1000, 2000):
        d500 = s.iloc[d['arbre'].query_ball_point([x, y], rayon)]
        if d500.men_21.sum() >= 50:
            break
    d1000 = s.iloc[d['arbre'].query_ball_point([x, y], 2 * rayon)]; menages_500m = float(np.nansum(s.men_21.to_numpy()[d['arbre'].query_ball_point([x, y], 500)]))
    if d500.men_21.sum() < 50:
        raise ValueError('Moins de 50 ménages dans un rayon de 2 km : terrain trop isolé pour être rapproché des opérations françaises.')
    aav = d500.aav.mode().iat[0]; ag = s[s.aav == aav]; men_com = float(d['men_com'].get(d500.insee_com.mode().iat[0], 0)); hors_attraction = bool(aav == 'CSZ')
    tp = lambda g, a: 100 * g[f'pauv_{a}'].sum() / g[f'men_{a}'].sum()
    men, ind = d500.men_21.sum(), d500.ind_21.sum()
    r = dict(lat=float(lat), lon=float(lon), x=float(x), y=float(y), logements=logements, programme=programme, part_inter=part_inter, surface_ha=surface_ha,
             densite=logements / surface_ha if surface_ha else None, menages=float(men), habitants=float(ind), poids=100 * logements / men,
             hors_attraction=hors_attraction, menages_commune=men_com)
    for a in (15, 17, 19, 21):
        r[f'pauvrete_{a}'] = tp(d500, a); r[f'agglo_pauvrete_{a}'] = tp(ag, a)
    cour = d1000[~d1000.index.isin(d500.index)]; r['pauvrete_couronne_21'] = tp(cour, 21) if cour.men_21.sum() > 0 else None
    r.update(rayon=rayon, isole=rayon > 500, menages_500m=menages_500m, demi=1300 if rayon == 500 else rayon + 500, accession=accession,
             logements_total=logements + accession, part_accession=100 * accession / (logements + accession), apport_prive=100 * accession / men)
    prof = {'pauvrete_15': r['pauvrete_21'], 'ecart_agglo_15': r['pauvrete_21'] - r['agglo_pauvrete_21'],
            'niveau_vie_relatif_15': 100 * (d500.ind_snv_21.sum() / ind) / (ag.ind_snv_21.sum() / ag.ind_21.sum()),
            'social_15': 100 * d500.logsoc_21.sum() / men, 'collectif_15': 100 * d500.coll_21.sum() / men, 'proprietaires_15': 100 * d500.prop_21.sum() / men,
            'seuls_15': 100 * d500.men_1ind_21.sum() / men, 'familles_nombreuses_15': 100 * d500.men_5ind_21.sum() / men, 'monoparentaux_15': 100 * d500.men_fmp_21.sum() / men,
            'jeunes_15': 100 * d500[['ind_0_3_21', 'ind_4_5_21', 'ind_6_10_21', 'ind_11_17_21']].sum().sum() / ind, 'ages_15': 100 * d500[['ind_65_79_21', 'ind_80p_21']].sum().sum() / ind,
            'l_menages': float(np.log(men)), 'l_agglo': float(np.log(max(men_com, 50) if hors_attraction else ag.men_21.sum()))}
    dist, i = d['arbre_p21'].query([x, y]); po = d['poches'][(d['poches'].annee == 2021) & (d['poches'].poche == d['p21'].poche_21.iat[i])].iloc[0]
    prof['l_poche'] = float(np.log1p(dist))
    r.update(profil=prof, dist_poche=float(dist), dist_poche_2015=float(d['arbre_p15'].query([x, y])[0]), poche=dict(commune=po.commune, menages=float(po.menages), taux=float(po.taux)))
    r['agglo'] = d['A'].loc[aav].to_dict() if aav in d['A'].index else None
    r['aire'] = None if r['agglo'] or hors_attraction else str(ag.groupby('nom_com').men_21.sum().idxmax())    # petite aire d'attraction : nommée par sa commune la plus peuplée
    # équipements, emplois, transports
    dom = d['bpe_dom'][d['bpe_arbre'].query_ball_point([x, y], 500)]
    r['equipements'] = {k: int((dom == v).sum()) for k, v in {'commerces': 'B', 'services': 'A', 'santé': 'D', 'enseignement': 'C', 'sport et culture': 'F'}.items()}
    em = d['emplois']; v10 = d['arbre_emplois'].query_ball_point([x, y], 10000); v5 = d['arbre_emplois'].query_ball_point([x, y], 5000)
    r['emplois_10km'] = float(em.emplois.to_numpy()[v10].sum()); r['emplois_5km'] = float(em.emplois.to_numpy()[v5].sum())
    r['emplois_par_menage_10km'] = r['emplois_10km'] / max(float(em.menages.to_numpy()[v10].sum()), 1)
    r['arrets_500m'] = len(d['arbre_arrets'].query_ball_point([x, y], 500))
    # Le fichier national des arrêts ignore des réseaux entiers (Lyon, Toulon, Annecy, Le Mans…). En ville, moins de 2 arrêts pour 1 000 ménages dans 2 km signale un réseau absent, pas un quartier sans desserte.
    m2 = float(np.nansum(s.men_21.to_numpy()[d['arbre'].query_ball_point([x, y], 2000)])); a2 = len(d['arbre_arrets'].query_ball_point([x, y], 2000))
    r['arrets_fiables'] = not (m2 >= 5000 and 1000 * a2 / m2 < 2)
    tr = d.get('transports')
    if tr:
        dans = lambda m, R=500: len(tr[m][1].query_ball_point([x, y], R)) if m in tr else 0

        def proche(m, rmax):
            """La station la plus proche pour ce mode, si elle est à moins de rmax mètres."""
            if m not in tr:
                return None
            dist, i = tr[m][1].query([x, y])
            return dict(nom=str(tr[m][0][i]), distance=float(dist)) if dist <= rmax else None
        r['desserte'] = dict(bus=dans('bus'), tram=proche('tram', 1000), metro=proche('metro', 1000), funi=proche('funi', 1000), gare=proche('train', 100000))
        r['arrets_500m'] = sum(dans(m) for m in tr)
        r['arrets_fiables'] = not (m2 >= 5000 and 1000 * sum(dans(m, 2000) for m in tr) / m2 < SEUIL_ARRETS)
    # logements privés neufs vendus sur plan (mi-2021 à mi-2026) et copropriétés, dans le rayon du voisinage
    v = d['ventes'].iloc[d['arbre_ventes'].query_ball_point([x, y], rayon)]; px = v.prix_m2.dropna()
    r['prive_neuf'] = dict(ventes=int(len(v)), logements=int(v.logements.sum()), prix_m2=float(px.median()) if len(px) >= 5 else None, ventes_avec_prix=int(len(px)),
                           debut=str(d['ventes'].date.min())[:7], fin=str(d['ventes'].date.max())[:7])
    c = d['copros'].iloc[d['arbre_copros'].query_ball_point([x, y], rayon)]; lg = float(c.logements.sum())
    grandes = c[c.logements >= 100].nlargest(3, 'logements')
    r['copros'] = dict(nombre=int(len(c)), logements=lg, part_des_menages=100 * lg / men if men else None, grandes=int((c.logements >= 100).sum()),
                       logements_1949_1974=float(c.logements[c.periode.isin(['DE_1949_A_1960', 'DE_1961_A_1974'])].sum()),
                       part_grandes_anciennes=100 * float(c.logements[(c.logements >= 100) & c.periode.isin(['DE_1949_A_1960', 'DE_1961_A_1974'])].sum()) / men,
                       logements_en_qpv=float(c.logements[c.qpv.fillna('').str.len() > 0].sum()),
                       plus_grandes=[dict(nom=str(n).strip().title() if str(n).strip().lower() not in ('', 'nan', 'none', 'non connu') else 'sans nom', logements=int(k)) for n, k in zip(grandes.nom, grandes.logements)])
    # opérations ressemblantes
    O = d['O']; bande = O[(O.poids >= r['poids'] / 2) & (O.poids <= r['poids'] * 2)]
    if len(bande) < 60:
        bande = O.assign(e=(np.log(O.poids) - np.log(r['poids'])).abs()).nsmallest(60, 'e')
    eq = r['equipements']; complet = {**prof, 'copro_anciennes': min(100.0, r['copros']['part_grandes_anciennes']), 'l_arrets': float(np.log1p(r['arrets_500m'])),
                                      'l_vie': float(np.log1p(1000 * (eq['commerces'] + eq['services'] + eq['sport et culture']) / men)), 'l_emplois': float(np.log(max(r['emplois_par_menage_10km'], 0.05)))}
    cles = [k for k in JUMEAU if k != 'l_arrets' or r['arrets_fiables']]          # là où le fichier des arrêts ignore le réseau local, les transports ne départagent pas
    mu, sd = O[cles].mean(), O[cles].std(); v = (pd.Series(complet)[cles] - mu) / sd; ecarts = ((bande[cles] - mu) / sd - v).abs()
    bande = bande.assign(distance=np.sqrt((ecarts ** 2).sum(axis=1)), ecart_max=ecarts.max(axis=1))
    proches, vivier = bande.nsmallest(20, 'distance'), bande.nsmallest(40, 'distance')
    vivier = vivier[vivier.ecart_max <= SEUIL_JUMEAU]          # jumeaux : parmi les 40 plus proches, ceux qui ressemblent au site sur chaque indicateur (carte et exemples de la fiche)
    st = lambda g: dict(n=int(len(g)), ecart=float(g.ecart_d_pauvrete.mean()), sd=float(g.ecart_d_pauvrete.std()), forte_hausse=float(100 * g.forte_hausse.mean()), poche_arrive=float(100 * g.poche_arrive.mean()),
                        entourage=float(g.entourage.mean()), ameliore=float(100 * g.entourage_s_ameliore.mean()), avant=float(g.pauvrete_15.mean()), apres=float(g.pauvrete_21.mean()),
                        menages=float(g.d_menages.mean()), pauvrete_programme=float(g.prog_pauvrete_19.mean()))
    r['bande'], r['proches'] = st(bande), st(proches); r['proches']['jumelles'] = int((proches.ecart_max <= SEUIL_JUMEAU).sum())       # combien des 20 satisfont le seuil des jumeaux
    r['precedents'] = json.loads(proches[['commune', 'annee', 'logements', 'poids', 'pauvrete_15', 'pauvrete_21', 'ecart_d_pauvrete', 'entourage', 'poche_arrive', 'part_inter', 'd_menages']].to_json(orient='records'))
    r['taux_poche_1km'] = float(100 * O[(O.dist_poche_15 > 300) & (O.dist_poche_15 <= 1000)].poche_arrive.mean()); r['reperes'] = d['reperes']
    r['sans_inter'] = st(bande[bande.part_inter == 0]) if (bande.part_inter == 0).sum() >= 20 else None
    r['avec_inter'] = st(bande[bande.part_inter >= 30]) if (bande.part_inter >= 30).sum() >= 20 else None
    dedans = O[O.dist_poche_15 <= 300]                                                        # opérations livrées dans un secteur de concentration ou à son contact
    r['dans_poche'] = dict(n=int(len(dedans)), reste=float(100 * (1 - dedans.poche_recule.mean())), ecart=float(dedans.ecart_d_pauvrete.mean()))
    fragile = bande[bande.pauvrete_15 > 20] if r['pauvrete_21'] > 20 else bande
    r['seule'] = st(fragile[fragile.d_prive < 5]) if (fragile.d_prive < 5).sum() >= 20 else None
    r['accompagnee'] = st(fragile[fragile.d_prive >= 5]) if (fragile.d_prive >= 5).sum() >= 20 else None
    r['contexte_fragile'] = bool(r['pauvrete_21'] > 20)

    def choisir(g, n=2):
        pris, vus = [], set()
        for _, o in g.iterrows():
            if o.commune not in vus:
                pris.append(o); vus.add(o.commune)
            if len(pris) == n:
                break
        return pris

    def raconter(o, sens):
        lieu, dep = _lieu_operation(o.x, o.y, str(o.commune))
        return dict(sens=sens, lieu=lieu, departement=dep, annee=int(o.annee), logements=int(o.logements), poids=float(o.poids), social=float(o.social_15),
                    dist_poche_15=float(o.dist_poche_15), dist_poche_21=float(o.dist_poche_21), poche_arrive=bool(o.poche_arrive), niveau_vie=float(o.niveau_vie_relatif_15),
                    trajectoire=[float(o[f'pauvrete_{a}']) for a in (15, 17, 19, 21)], ecart=float(o.ecart_d_pauvrete), entourage=float(o.entourage), menages=float(o.d_menages),
                    part_inter=float(o.part_inter), quartier=str(o.quartier), d_prive=float(o.d_prive), arrets=int(o.arrets_500m))

    mauvais = choisir(vivier[vivier.ecart_d_pauvrete > 3].sort_values(['poche_arrive', 'ecart_d_pauvrete'], ascending=False))
    bons = choisir(vivier[(vivier.ecart_d_pauvrete < 0) & (vivier.entourage <= 0.5)].sort_values('ecart_d_pauvrete'))
    with ThreadPoolExecutor(4) as ex:
        r['exemples'] = list(ex.map(lambda t: raconter(*t), [(o, 'défavorable') for o in mauvais] + [(o, 'favorable') for o in bons]))
    r['vivier'] = dict(indicateurs=len(cles), n=int(len(vivier)), mal=int((vivier.ecart_d_pauvrete > 3).sum()), bien=int((vivier.ecart_d_pauvrete < 0).sum()))
    # les mêmes opérations, placées sur la carte de l'outil : où elles sont, et ce que leur voisinage est devenu
    cites = {o.name: e for o, e in zip(mauvais + bons, r['exemples'])}

    def jumeau(o):
        lo, la = VERS_WGS.transform(o.x, o.y); e = float(o.ecart_d_pauvrete); c = cites.get(o.name)
        z = ecarts.loc[o.name]; loin = z[z > 1].sort_values(ascending=False)
        return dict(lat=round(float(la), 5), lon=round(float(lo), 5), commune=str(o.commune), indicateurs=len(cles), differe=[NOMS_INDICATEURS[k] for k in loin.index], ecart_max=float(z.max()), lieu=c['lieu'] if c else None, departement=c['departement'] if c else None,
                    annee=int(o.annee), logements=int(o.logements), poids=float(o.poids), avant=float(o.pauvrete_15), apres=float(o.pauvrete_21), ecart=e,
                    poche=bool(o.poche_arrive), niveau='alerte' if e > 3 else 'favorable' if e < 0 else 'vigilance')
    r['jumeaux'] = [jumeau(o) for _, o in vivier.iterrows()]
    # recul long : opérations 2011-2014 de poids comparable
    L = d['long']; w = r['poids']; lab = 'poids ' + ('< 2 %' if w < 2 else '2–5 %' if w < 5 else '5–10 %' if w < 10 else '10–20 %' if w < 20 else '> 20 %')
    l = L[L.groupe == lab]
    r['long'] = dict(groupe=lab, n=int(l.n.iat[0]), d1015=float(l['2010→2015'].iat[0]), d1521=float(l['2015→2021'].iat[0]), d1021=float(l['2010→2021'].iat[0])) if len(l) else None
    # ménages attendus (plafonds de ressources officiels) et effet à l'échelle de la ville
    commune = d500.nom_com.mode().iat[0] if d500.nom_com.notna().any() else ''; dep = str(d500.insee_com.mode().iat[0])[:2] if d500.insee_com.notna().any() else citycode[:2]
    cle = lambda t: re.sub(r'[^a-z]', '', unicodedata.normalize('NFKD', str(t)).encode('ascii', 'ignore').decode().lower())
    limitrophes = {cle(c) for c in d['plafonds']['communes_limitrophes']}; c_ = cle(commune)
    zone = ('Paris et communes limitrophes' if dep == '75' or (dep in ('92', '93', '94') and (c_ in limitrophes or c_.replace('surseine', '') in limitrophes))
            else 'Île-de-France hors Paris et communes limitrophes' if dep in IDF else 'Autres régions')
    r['zone'] = zone; r['commune'] = commune; r['plafonds'] = {k: d['plafonds'][k][zone] for k in ('plai', 'plus', 'pls')}
    code_com = str(d500.insee_com.mode().iat[0]) if d500.insee_com.notna().any() else citycode; zc = budget.commune(code_com)
    r['loyers'] = loyers_du_site(d['loyers'], commune, dep, zc.get('zone_123'), zc.get('zone_abc'))
    lli = d['plafonds']['lli']       # zone A bis certaine : un seul plafond ; sinon la fourchette des autres zones
    r['plafonds']['pli'] = [lli['Zone A bis'], lli['Zone A bis']] if r['loyers']['a_bis'] else [lli['Zones B2 et C'], lli['Zone A']]
    q = r['bande']['pauvrete_programme'] / 100
    a_ = ag[['men_21', 'pauv_21']].fillna(0); m0 = a_.men_21.to_numpy().astype(float); p0 = np.minimum(a_.pauv_21.to_numpy().astype(float), m0)

    def indices(m, p):
        ok = m > 0; m, p = m[ok], p[ok]; n = m - p
        return 50 * np.abs(p / p.sum() - n / n.sum()).sum(), 100 * ((p / p.sum()) * (p / m)).sum()

    j = int(np.argmin((ag.x.to_numpy() - x) ** 2 + (ag.y.to_numpy() - y) ** 2)); m1, p1 = m0.copy(), p0.copy(); m1[j] += logements; p1[j] += logements * q
    (d0, i0), (d1, i1) = indices(m0, p0), indices(m1, p1)
    r['ville'] = dict(part_pauvres_supposee=100 * q, dissimilarite=float(d0), d_dissimilarite=float(d1 - d0), isolement=float(i0), d_isolement=float(i1 - i0),
                      ilot_pauvrete=float(100 * p0[j] / m0[j]) if m0[j] > 0 else None, agglo_pauvrete=float(100 * p0.sum() / m0.sum()))
    # budget des ménages du quartier, au loyer du parc privé puis aux loyers du programme ; les locataires du privé sont ce qui reste hors propriétaires et parc social
    soc_p, prop_p = float(prof['social_15']), float(prof['proprietaires_15'])
    r['budget'] = budget.calculer(programme, r['loyers'], r['plafonds'], code_com, _de(commune) if commune else 'de la commune', d500[['code_iris', 'men_21', 'ind_snv_21', 'ind_21']],
                                  dict(social=soc_p, proprietaires=prop_p, prive=max(0.0, 100 - soc_p - prop_p)) if soc_p == soc_p and prop_p == prop_p else None)
    if avec_carte:
        c = s.iloc[d['arbre'].query_ball_point([x, y], r['demi'])]
        r['carte'] = [dict(dx=float(a - x), dy=float(b - y), t=float(100 * p / m) if m >= 5 else None, poche=bool(k >= 0)) for a, b, p, m, k in zip(c.x, c.y, c.pauv_21.fillna(0), c.men_21.fillna(0), c.poche_21)]
    r['secondes'] = round(time.time() - t0, 1)
    return r


def rayon_txt(r):
    return '500 m' if r.get('rayon', 500) == 500 else f"{r['rayon'] // 1000} km"


def maj(s):
    """Majuscule à la première lettre seulement (capitalize() écraserait « Gramat »)."""
    return s[:1].upper() + s[1:]


def _de(nom):
    """« de Gramat », « d'Auch », « du Puy-en-Velay », « des Herbiers »."""
    if nom.startswith('Le '):
        return 'du ' + nom[3:]
    if nom.startswith('Les '):
        return 'des ' + nom[4:]
    return ("d'" if unicodedata.normalize('NFD', nom[:1]).lower()[:1] in 'aeiouyh' else 'de ') + nom


def ref(r, forme='dans'):
    """Le territoire de comparaison. Grande aire d'attraction : « l'agglomération ». Petite aire : nommée (« l'aire de Gramat »).
    Commune qui n'appartient à aucune aire : « les communes hors attraction des villes »."""
    if r.get('hors_attraction'):
        return {'dans': "dans les communes hors attraction des villes", 'que': "ces communes", 'que_long': "la moyenne des communes hors attraction des villes", 'de_son': "de ces communes",
                'de': "des communes hors attraction des villes", 'nom': "communes hors attraction des villes", 'court': "Hors attraction", 'base100': "territoire de comparaison = 100"}[forme]
    if r.get('aire'):
        a = f"l'aire {_de(r['aire'])}"
        return {'dans': f"dans {a}", 'que': "cette aire", 'que_long': a, 'de_son': "de cette aire", 'de': f"de {a}", 'nom': a[2:],
                'court': maj(a[2:]) if len(a) <= 20 else "Son aire", 'base100': f"{a[2:]} = 100"}[forme]
    return {'dans': "dans l'agglomération", 'que': "son agglomération", 'que_long': "son agglomération", 'de_son': "de son agglomération", 'de': "de l'agglomération",
            'nom': "agglomération", 'court': "Agglomération", 'base100': "agglomération = 100"}[forme]


MODES = {'metro': 'station de métro', 'tram': 'station de tramway', 'funi': 'station de funiculaire'}


def desserte_tuiles(r):
    """Les transports autour du site : (valeur, intitulé, précision). Arrêts de bus dans 500 m, métro ou tramway à moins de 1 km, gare la plus proche."""
    ds = r.get('desserte'); fiable = r.get('arrets_fiables', True)
    if not ds:                                    # fiche calculée sans le fichier de l'étape 14
        return [(arrets_txt(r), 'arrêt de transport' if r['arrets_500m'] <= 1 and fiable else 'arrêts de transport', 'dans 500 m, état 2021' if fiable else 'réseau local absent du fichier national')]
    t = [(str(ds['bus']), 'arrêt de bus ou de car' if ds['bus'] <= 1 else 'arrêts de bus ou de car', 'dans 500 m') if fiable or ds['bus'] else ('n. d.', 'arrêts de bus ou de car', 'réseau local absent des fichiers')]
    g = ds.get('gare'); cle = lambda s: re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()).strip()
    # une station qui est à la fois arrêt de tramway (ou de métro) et gare, comme sur un tram-train, tient en une seule tuile
    meme = [m for m in MODES if ds.get(m) and g and cle(g['nom']) and cle(g['nom']) == cle(ds[m]['nom']) and abs(g['distance'] - ds[m]['distance']) <= 150]
    t += [(km(ds[m]['distance']), MODES[m] + (' et gare' if m in meme else ''), html.escape(ds[m]['nom']) or 'la plus proche') for m in MODES if ds.get(m)]
    if g and not meme:
        t.append((km(g['distance']), 'gare la plus proche', html.escape(g['nom'])))
    return t


def desserte_lignes(r):
    """Les mêmes, pour un tableur ou un tableau : (indicateur, valeur, unité)."""
    ds = r.get('desserte'); fiable = r.get('arrets_fiables', True)
    if not ds:
        return [('Arrêts de transport dans 500 m', r['arrets_500m'] if fiable else 'réseau local absent du fichier national', '')]
    L = [('Arrêts de bus ou de car dans 500 m', ds['bus'] if fiable or ds['bus'] else 'réseau local absent des fichiers', '')]
    for m, nom in list(MODES.items()) + [('gare', 'gare')]:
        if ds.get(m):
            L += [(f'{maj(nom)} la plus proche', ds[m]['nom'] or 'sans nom', ''), (f'{maj(nom)} la plus proche : distance', round(ds[m]['distance']), 'm')]
    return L


def arrets_txt(r):
    return str(r['arrets_500m']) if r.get('arrets_fiables', True) else 'n. d.'


def net(p0, n0, p1, n1, mini=5):
    """Deux pourcentages diffèrent-ils vraiment ? Écart d'au moins `mini` points et plus grand que sa marge d'erreur."""
    if not n0 or not n1:
        return False
    return p0 - p1 >= mini and p0 - p1 > 196 * math.sqrt(p0 / 100 * (1 - p0 / 100) / n0 + p1 / 100 * (1 - p1 / 100) / n1)


def net_moy(a, c, mini=0.5):
    """Deux écarts moyens diffèrent-ils vraiment ? (a, c : résumés avec n, ecart et, quand il existe, l'écart-type sd.)"""
    d = a['ecart'] - c['ecart']
    if not a.get('sd') or not c.get('sd'):
        return d > mini
    return d > mini and d > 1.96 * math.sqrt(a['sd'] ** 2 / a['n'] + c['sd'] ** 2 / c['n'])


def km(m):
    """Distance lisible : en mètres jusqu'à 1 km, en kilomètres au-delà."""
    return f"{f(m, 0)} m" if m < 1000 else f"{f(m / 1000, 1 if m < 10000 else 0)} km"


def alertes(r):
    """Les contrôles : (niveau, titre, texte).

    Un contrôle qui signale quelque chose est expliqué avec ses chiffres. Un contrôle sans signal ('favorable')
    tient en une phrase propre au site : pas de rappel général, pas de conclusion qui répète le chiffre.
    """
    out = []; e = html.escape
    if r.get('isole'):
        out.append(('alerte', 'Site isolé', f"Seulement <strong>{f(r['menages_500m'], 0)} ménages</strong> vivent à moins de 500 m du site. Le voisinage a donc été mesuré sur un rayon de {rayon_txt(r)}, "
                    "et le programme pèsera bien plus lourd sur ses abords immédiats que les chiffres ci-dessous ne le disent. Les opérations de référence avaient toutes au moins 100 ménages "
                    "dans les 500 m : aucune ne ressemble vraiment à un terrain isolé. C'est la configuration des quartiers neufs posés à l'écart, où la desserte et les équipements à la livraison deviennent décisifs."))
    # Pente du quartier
    pente, pente_ag = r['pauvrete_21'] - r['pauvrete_15'], r['agglo_pauvrete_21'] - r['agglo_pauvrete_15']
    niveau = f"<strong>{f(r['pauvrete_21'])} % de ménages à bas revenus</strong> dans le voisinage, contre {f(r['agglo_pauvrete_21'])} % {ref(r)}"
    six_ans = f"{pts(pente)} en six ans, contre {pts(pente_ag)}"
    if r['pauvrete_21'] >= 20:
        repere = f"les quartiers de ce niveau ont gagné {pts(r['reperes']['pente_pauvre'])} de pauvreté en six ans sans aucun programme, contre {pts(r['reperes']['pente_autre'])} ailleurs : environ deux fois plus vite."
        if pente - pente_ag > 0.5:
            txt = f"{niveau}. Ce quartier s'appauvrit déjà plus vite que {ref(r, 'que')} ({six_ans}). En moyenne, {repere}"
        else:
            rythme = f"Sur six ans, ce quartier a fait mieux que {ref(r, 'que')}" if pente - pente_ag < -0.5 else f"Pour l'instant, ce quartier suit le rythme {ref(r, 'de_son')}"
            txt = f"{niveau}. {rythme} ({six_ans}). Mais en moyenne, {repere}"
        out.append(('alerte', 'Pente du quartier', txt))
    elif pente - pente_ag > 1.5:
        out.append(('vigilance', 'Pente du quartier', f"{niveau}. Cette part y monte plus vite : {six_ans}."))
    else:
        out.append(('favorable', 'Pente du quartier', f"{f(r['pauvrete_21'])} % de ménages à bas revenus ({f(r['agglo_pauvrete_21'])} % {ref(r)}) ; {six_ans}."))
    # Secteur de concentration
    p, dp = r['poche'], r['dist_poche']
    qui = f"{e(str(p['commune']))}, {f(p['menages'], 0)} ménages dont {f(p['taux'], 0)} % à bas revenus"
    if dp <= 300:
        dpo = r.get('dans_poche') or {}; suite = ''
        if dpo.get('n', 0) >= 30:
            suite = (f" Parmi les {f(float(dpo['n']), 0)} opérations livrées dans cette situation, le secteur était encore là six ans plus tard dans <strong>{f(dpo['reste'], 0)} % des cas</strong> ; "
                     + ("la pauvreté du voisinage, elle, n'y a pas monté plus vite que chez les lieux témoins" if dpo['ecart'] <= 0.2 else "et la pauvreté du voisinage y a monté plus vite que chez les lieux témoins") + f" ({pts(dpo['ecart'])}).")
        out.append(('alerte', 'Secteur de concentration', f"Le site est dans un secteur de concentration, ou à son contact (<strong>{km(dp)}</strong> ; {qui})." + suite))
    elif dp <= 1000:
        out.append(('alerte' if r['poids'] >= 2 else 'vigilance', 'Secteur de concentration',
                    f"Le secteur de concentration le plus proche est à <strong>{km(dp)}</strong> ({qui}). Parmi les opérations livrées à cette distance d'un tel secteur, <strong>{f(r['taux_poche_1km'], 0)} %</strong> s'y sont retrouvées six ans plus tard, "
                    f"contre {f(r['reperes']['temoins_rattrapes_1km'], 0)} % pour des lieux sans programme à la même distance : l'essentiel du risque vient de cette proximité."
                    + (" Votre programme pèse peu dans le voisinage : il ajoute peu à ce risque." if r['poids'] < 2 else "")))
    else:
        out.append(('favorable', 'Secteur de concentration', f"Le plus proche est à {km(dp)} ({e(str(p['commune']))})."))
    # Poids du programme
    b, w = r['bande'], r['poids']
    base = f"{f(float(r['logements']), 0)} logement{'s' if r['logements'] > 1 else ''} soci{'aux' if r['logements'] > 1 else 'al'}, soit <strong>{f(w)} % des ménages</strong> dans un rayon de {rayon_txt(r)}"
    if w > 5:
        txt = base + (f". Sur {f(float(b['n']), 0)} opérations de poids comparable, la pauvreté du voisinage a évolué de {pts(b['ecart'])} par rapport à des lieux témoins en six ans, "
                      f"et l'écart a dépassé 3 points dans <strong>{f(b['forte_hausse'], 0)} % des cas</strong>.")
        if r.get('long'):
            l = r['long']; txt += f" Sur onze ans ({f(float(l['n']), 0)} opérations de 2011-2014), la concentration de ménages modestes a progressé de {pts(l['d1021'], 0)} d'indice par rapport aux témoins, dont {f(l['d1521'], 0, True)} après la livraison."
        out.append(('alerte' if w > 10 else 'vigilance', 'Poids du programme', txt))
    else:
        out.append(('favorable', 'Poids du programme', base + f" : à ce poids, la pauvreté du voisinage a évolué de {pts(b['ecart'])} par rapport aux lieux témoins, et l'écart " + (f"a dépassé 3 points dans {f(b['forte_hausse'], 0)} % des cas." if round(b['forte_hausse']) >= 1 else "n'a dépassé 3 points dans aucun cas.")))
    # Mixité du programme : signalée seulement quand l'absence de logement intermédiaire a vraiment compté à ce poids (écart net, au-delà de la marge d'erreur)
    if r['sans_inter'] and r['avec_inter']:
        s0, s1 = r['sans_inter']['forte_hausse'], r['avec_inter']['forte_hausse']; pi = r['part_inter']; compte = net(s0, r['sans_inter']['n'], s1, r['avec_inter']['n'])
        part = "Aucun logement intermédiaire" if pi == 0 else f"{f(pi, 0)} % de logement intermédiaire"; parmi = " parmi les logements sociaux" if r.get('accession') else ""
        aise = r['pauvrete_21'] <= r['agglo_pauvrete_21'] - 2 and w <= 5
        if pi < 15 and compte and aise:
            out.append(('favorable', 'Mixité du programme', f"{part}{parmi}. À ce poids, les fortes hausses ont été plus fréquentes sans logement intermédiaire ({f(s0, 0)} % contre {f(s1, 0)} %) ; "
                        f"mais dans un quartier nettement plus aisé que {ref(r, 'que_long')}, loger des ménages à bas revenus est l'effet recherché."))
        elif pi < 15 and compte:
            out.append(('vigilance', 'Mixité du programme', f"<strong>{part}</strong>{parmi or ' dans le programme'}. À poids comparable, l'écart avec les lieux témoins a dépassé 3 points dans {f(s0, 0)} % des opérations "
                        f"sans logement intermédiaire, contre {f(s1, 0)} % de celles qui en comptaient au moins 30 %."))
        elif compte:
            out.append(('favorable', 'Mixité du programme', f"{part}{parmi}, " + ("au-dessus des" if pi >= 30 else "proche des") + f" 30 % à partir desquels les fortes hausses sont plus rares ({f(s1, 0)} % des opérations, contre {f(s0, 0)} % sans intermédiaire)."))
        else:
            out.append(('favorable', 'Mixité du programme', f"{part}{parmi} ; à ce poids, sa présence n'a pas fait de différence nette ({f(s0, 0)} % de fortes hausses sans, {f(s1, 0)} % avec au moins 30 %)."))
    # Desserte et emploi : ce n'est plus un contrôle. À poids égal, les opérations sans arrêt dans 500 m n'ont pas évolué différemment des autres ;
    # les arrêts et les emplois restent décrits dans « Ce qu'on y trouve ».
    # Opération isolée ou accompagnée : ce qui se construit autour, et ce que le programme apporte lui-même en accession
    if r['seule'] and r['accompagnee']:
        a, c = r['seule'], r['accompagnee']; ou = 'Dans les quartiers à bas revenus comme celui-ci' if r['contexte_fragile'] else 'À poids comparable'
        pn = r['prive_neuf']; hors = r['menages'] * (1 - (r['profil'].get('social_15') or 0) / 100); part_neuf = 100 * pn['logements'] / hors if hors > 0 else 0.0
        if net_moy(a, c):
            autour = (f" Autour de votre terrain, {pn['logements']} logement{'s' if pn['logements'] > 1 else ''} privé{'s' if pn['logements'] > 1 else ''} neuf{'s' if pn['logements'] > 1 else ''} "
                      f"{'ont' if pn['logements'] > 1 else 'a'} été vendu{'s' if pn['logements'] > 1 else ''} sur plan depuis mi-2021, soit environ {f(part_neuf)} % des ménages hors logement social : "
                      + ("le secteur se construit." if part_neuf >= 5 else "trop peu pour parler d'un secteur qui se construit.")) if pn['logements'] else " Autour de votre terrain, aucun logement privé neuf n'a été vendu sur plan depuis mi-2021 : l'opération arriverait seule."
            vous = (f" Votre programme prévoit {r['accession']} logements en accession, soit {f(r['apport_prive'])} % de ménages hors logement social en plus dans le voisinage"
                    + (" : avec ce qui se vend autour, le seuil de 5 % est atteint." if r['apport_prive'] + part_neuf >= 5 else " : le seuil de 5 % n'est pas atteint.")
                    + " La mesure porte sur ce qui s'est construit autour des opérations, pas sur des programmes mixtes : c'est une transposition.") if r.get('accession') else ''
            out.append(('favorable' if r.get('apport_prive', 0) + part_neuf >= 5 else 'vigilance', 'Opération isolée ou accompagnée',
                        f"{ou}, les opérations livrées seules ont vu la pauvreté évoluer de {pts(a['ecart'])} par rapport aux témoins, contre <strong>{pts(c['ecart'])}</strong> quand les ménages hors logement social "
                        f"ont augmenté d'au moins 5 % dans les 500 m.{autour}{vous}"))
        else:
            out.append(('favorable', 'Opération isolée ou accompagnée', f"{ou}, la construction privée autour n'a pas changé la suite ({pts(a['ecart'])} pour les opérations livrées seules, {pts(c['ecart'])} pour les autres)."))
    # Grandes copropriétés anciennes
    pga = r['copros'].get('part_grandes_anciennes', 0)
    if pga >= 30:
        out.append(('vigilance', 'Grandes copropriétés anciennes', f"Les grandes copropriétés de 1949-1974 (100 logements ou plus) logent environ <strong>{f(min(pga, 100), 0)} % des ménages</strong> du voisinage. "
                    "Sans aucun programme social, les lieux dans cette situation ont vu la pauvreté monter de 0,3 point de plus que des lieux de même profil en six ans, et ont été rattrapés par un secteur de concentration "
                    "dans 4,7 % des cas contre 2,3 %. L'effet est modeste ; le registre ne dit pas si ces copropriétés sont en difficulté."))
    return out


def exemples_html(r):
    e = html.escape; p = r['profil']; blocs = []
    for sens, titre in (('défavorable', "Là où ça s'est dégradé"), ('favorable', "Là où ça s'est bien passé")):
        cartes = []
        for x in [x for x in r['exemples'] if x['sens'] == sens]:
            t = x['trajectoire']
            poche = ('Un secteur de concentration a gagné le site.' if x['poche_arrive'] else
                     f"Le secteur de concentration le plus proche est passé de {f(x['dist_poche_15'], 0)} m à {f(x['dist_poche_21'], 0)} m." if abs(x['dist_poche_21'] - x['dist_poche_15']) > 150 else '')
            autour = (f"Autour, les ménages hors logement social ont augmenté de {f(x['d_prive'], 0)} % : l'opération s'inscrivait dans un secteur qui se construisait." if x['d_prive'] >= 5 else
                      f"Autour, les ménages hors logement social ont évolué de {f(x['d_prive'], 0, True)} % : l'opération est arrivée seule.")
            diff = []
            if abs(x['part_inter'] - r['part_inter']) >= 15:
                diff.append(f"{f(x['part_inter'], 0)} % de logement intermédiaire (vous : {f(r['part_inter'], 0)} %)")
            if abs(x['poids'] - r['poids']) / r['poids'] > 0.4:
                diff.append(f"un programme pesant {f(x['poids'])} % des ménages (vous : {f(r['poids'])} %)")
            if abs(x['social'] - p['social_15']) >= 15:
                diff.append(f"{f(x['social'], 0)} % de logement social dans le voisinage (vous : {f(p['social_15'], 0)} %)")
            if (x['dist_poche_15'] <= 300) != (r['dist_poche'] <= 300):
                diff.append("un site dans un secteur de concentration" if x['dist_poche_15'] <= 300 else "un site hors de tout secteur de concentration")
            cartes.append(f'''<article class="exemple {"mal" if sens == "défavorable" else "bien"}">
  <h4>{e(x['lieu'])}</h4>
  <p class="ex-sous">{e(x['departement'])} · {x['logements']} logements sociaux livrés en {x['annee']} · quartier {e(x['quartier'].split(' (')[0])}</p>
  <dl class="ex-compare">
    <div><dt>Ménages à bas revenus avant</dt><dd>{f(t[0])} % <span>vous : {f(r['pauvrete_21'])} %</span></dd></div>
    <div><dt>Logement social avant</dt><dd>{f(x['social'])} % <span>vous : {f(p['social_15'])} %</span></dd></div>
    <div><dt>Secteur de concentration le plus proche</dt><dd>{f(x['dist_poche_15'], 0)} m <span>vous : {f(r['dist_poche'], 0)} m</span></dd></div>
    <div><dt>Niveau de vie ({ref(r, 'base100')})</dt><dd>{f(x['niveau_vie'], 0)} <span>vous : {f(p['niveau_vie_relatif_15'], 0)}</span></dd></div>
  </dl>
  <p><strong>De 2015 à 2021, soit {2021 - x['annee']} ans après la livraison.</strong> La pauvreté du voisinage est passée de {f(t[0])} % à {f(t[3])} % ({f(t[0])} → {f(t[1])} → {f(t[2])} → {f(t[3])}), soit <strong>{pts(x['ecart'])}</strong> par rapport à des lieux témoins sans programme. L'entourage a évolué de {pts(x['entourage'])} et le nombre de ménages de {f(x['menages'], 0, True)} %. {poche}</p>
  <p>{autour}</p>
  {f'<p class="note">Ce qui différait de votre projet : {" ; ".join(diff)}.</p>' if diff else ''}
</article>''')
        if cartes:
            blocs.append(f'<div class="ex-groupe"><h3 class="ex-titre">{titre}</h3>{"".join(cartes)}</div>')
    v = r['vivier']
    if not blocs:                   # site atypique : on le dit plutôt que de raconter des opérations qui ne lui ressemblent pas
        return (f"<p>Aucune opération déjà livrée ne ressemble à votre site sur chacun des {v.get('indicateurs', 18)} indicateurs comparés"
                + (f" et n'a connu une évolution nettement plus mauvaise ou meilleure que les lieux témoins (elles sont {v['n']})" if v['n'] else '')
                + " : le site est atypique, et aucun exemple n'est raconté ici. Les tendances de cette fiche s'appuient sur des opérations plus éloignées de votre situation ; à lire avec prudence.</p>")
    return f'''<p>Parmi les {v['n']} opérations dont le voisinage et le programme ressemblaient aux vôtres sur chacun des {v.get('indicateurs', 18)} indicateurs comparés, {v['mal']} ont été suivies d'une forte hausse de la pauvreté (plus de 3 points de plus que des lieux témoins) et {v['bien']} d'une évolution meilleure que celle des témoins. {'Voici le seul assez parlant pour être raconté' if len(r['exemples']) == 1 else 'En voici des exemples'}.</p>
  <div class="exemples">{"".join(blocs)}</div>'''


def programme_html(r):
    pr = r['programme']; pl = r['plafonds']; lignes = loyers_l = ''
    noms = {'plai': 'PLAI (très social)', 'plus': 'PLUS (social)', 'pls': 'PLS (intermédiaire)', 'pli': 'PLI (logement intermédiaire)'}
    euros = lambda v: f(float(v), 0) + ' €'
    cs = coefficient_structure(1, SURFACE_EXEMPLE)
    for k, nom in noms.items():
        if pr.get(k, 0) == 0:
            continue
        if k == 'pli':
            bas, haut = pl['pli']; cases = [euros(bas[i]) if bas[i] == haut[i] else f'{euros(bas[i])} à {euros(haut[i])}' for i in (0, 1, 3)]
            loyers_l += f'<tr><td>{nom}</td><td>non fixé par l\'avis des loyers</td><td>—</td><td>—</td></tr>'
        else:
            cases = [euros(pl[k][i]) for i in (0, 1, 3)]; v = r['loyers']['valeurs'][k]
            zones = ' ou '.join(f"{f(x, 2)} € ({z})" for z, x in v)
            mensuel = ' à '.join(sorted({euros(round(x * cs * SURFACE_EXEMPLE)) for _, x in v}, key=lambda t: int(re.sub(r'\D', '', t))))
            marge = 'jusqu\'à +15 % par barème local' if k in ('plai', 'plus') else 'aucune'
            loyers_l += f'<tr><td>{nom}</td><td>{zones}</td><td>{mensuel}</td><td>{marge}</td></tr>'
        lignes += f'<tr><td>{nom}</td><td>{pr[k]}</td><td>{cases[0]}</td><td>{cases[1]}</td><td>{cases[2]}</td></tr>'
    dens = f" sur {f(r['surface_ha'], 2)} ha, soit {f(r['logements_total'] / r['surface_ha'], 0)} logements à l'hectare" if r.get('surface_ha') else ''
    pn = r['prive_neuf']; marche = f" ; le neuf privé s'est vendu autour de {f(pn['prix_m2'], 0)} € par m² dans le voisinage" if pn.get('prix_m2') else ''
    acces = f" et {r['accession']} en accession, sans plafond de ressources ni de loyer{marche}" if r.get('accession') else ''
    v = r['ville']; sens = 'vers plus de concentration' if v['d_dissimilarite'] > 0 else 'vers moins de concentration'
    certaines = [z for z, ok in (('I bis', r['loyers']['i_bis']), ('A bis', r['loyers']['a_bis'])) if ok]
    zonage = (f"La commune est classée en zone {' et '.join(certaines)}." if certaines else '') + (
        '' if len(certaines) == 2 else " Quand plusieurs valeurs sont données, le classement de la commune dans les autres zones n'est pas intégré : la valeur applicable est à confirmer.")
    if r['loyers'].get('zone_123') and r['loyers'].get('zone_abc'):
        zonage = f"La commune est classée en zone {r['loyers']['zone_123']} pour le PLAI et le PLUS, en zone {r['loyers']['zone_abc']} pour le PLS (listes du ministère chargé du logement)."
    note_pli = (" Pour le PLI, plafond de la zone A bis (montants de 2025, en attente d'actualisation)." if r['loyers']['a_bis'] else
                " Pour le PLI, la fourchette va des zones B2 et C à la zone A (montants de 2025, en attente d'actualisation).") if pr.get('pli', 0) else ''
    volet = "Plafonds de ressources et loyers maximaux" if not r.get('agglo') or r.get('hors_attraction') else "Plafonds de ressources, loyers maximaux et effet à l'échelle de l'agglomération"
    echelle = '' if not r.get('agglo') or r.get('hors_attraction') else f'''<p><strong>À l'échelle de l'agglomération.</strong> En supposant cette même part de ménages à bas revenus parmi les entrants des logements sociaux (les logements en accession ne sont pas comptés), le programme déplace l'indice de dissimilarité de l'agglomération de {f(v['d_dissimilarite'], 4, True)} point (il vaut {f(v['dissimilarite'])}) et l'indice d'isolement de {f(v['d_isolement'], 4, True)} point : un effet infime pris seul, {sens}. L'îlot d'accueil compte {f(v['ilot_pauvrete'])} % de ménages à bas revenus, l'agglomération {f(v['agglo_pauvrete'])} %.</p>'''
    return f'''<section id="programme">
  <h2>Programme</h2>
  <p>Dans les opérations de poids comparable, les îlots du programme comptaient <strong>{f(r['bande']['pauvrete_programme'])} % de ménages à bas revenus</strong> deux à trois ans après la livraison, contre {f(r['pauvrete_21'])} % dans votre voisinage aujourd'hui.{f" Le terrain dessiné fait {f(r['surface_ha'], 2)} ha, soit {f(r['logements_total'] / r['surface_ha'], 0)} logements à l'hectare." if r.get('surface_ha') else ''}</p>
  <details><summary>{volet}</summary>
  <p>{f(float(r['logements_total']), 0)} logements{dens}, dont {f(float(r['logements']), 0)} sociaux{acces}. Commune : {html.escape(str(r.get('commune') or ''))}. Zone de plafonds de ressources : {r['zone']}.</p>
  <div class="scroll"><table>
    <thead><tr><th>Financement</th><th>Logements</th><th>Revenu fiscal de référence maximal, 1 personne</th><th>2 personnes</th><th>4 personnes</th></tr></thead><tbody>{lignes}</tbody></table></div>
  <div class="scroll"><table>
    <thead><tr><th>Financement</th><th>Loyer maximal de zone, par m² de surface utile et par mois</th><th>Soit pour un logement de {SURFACE_EXEMPLE} m² utiles</th><th>Marge locale possible</th></tr></thead><tbody>{loyers_l}</tbody></table></div>
  <p class="note">{zonage} L'exemple applique le coefficient de structure d'un logement de {SURFACE_EXEMPLE} m² ({f(cs, 4)}), hors marge locale, hors charges et hors loyers accessoires. Ces valeurs sont des plafonds, que l'avis demande de ne pas appliquer automatiquement.</p>
  {echelle}
  <p class="note">Plafonds de ressources applicables au 1er janvier 2026 (arrêté du 29 juillet 1987 modifié par l'arrêté du 19 décembre 2025), à comparer au revenu fiscal de référence de 2024 ; lus sur anil.org et actionlogement.fr.{note_pli} Loyers maximaux : avis des loyers 2026 du ministère chargé du logement, annexes 1, 6, 10 et 11, pour les conventions signées en 2026.</p>
  </details>
</section>'''


def copros_txt(r):
    c = r['copros']
    if c['nombre'] == 0:
        return 'aucune copropriété immatriculée dans ce rayon'
    t = f"{f(float(c['nombre']), 0)} copropriétés immatriculées"
    if c['grandes']:
        t += f", dont {c['grandes']} de 100 logements ou plus (" + ', '.join(f"{html.escape(g['nom'])} : {g['logements']}" for g in c['plus_grandes']) + ')'
    t += f" ; {f(100 * c['logements_1949_1974'] / c['logements'], 0)} % des logements dans des immeubles de 1949-1974"
    if c['logements_en_qpv']:
        t += f" ; {f(100 * c['logements_en_qpv'] / c['logements'], 0)} % en quartier prioritaire"
    return t


def prive_txt(r):
    p = r['prive_neuf']; periode = f"de {p['debut'][5:]}/{p['debut'][:4]} à {p['fin'][5:]}/{p['fin'][:4]}"
    if p['logements'] == 0:
        return f"aucune vente sur plan enregistrée {periode}"
    prix = f" ; prix médian {f(p['prix_m2'], 0)} € par m² sur {p['ventes_avec_prix']} ventes" if p['prix_m2'] else ' ; trop peu de ventes pour un prix médian'
    return f"{periode}{prix}"


def graphique_trajectoire(r):
    """Part de ménages à bas revenus, 2015 à 2021 : le voisinage et son agglomération."""
    ans = (15, 17, 19, 21); site = [r[f'pauvrete_{a}'] for a in ans]; agg = [r[f'agglo_pauvrete_{a}'] for a in ans]
    if any(v is None or v != v for v in site + agg):
        return ''
    W, H, g, d, h, b = 640, 250, 44, 150, 18, 30; haut = max(5, 5 * math.ceil(max(site + agg) * 1.15 / 5))
    X = lambda i: g + i * (W - g - d) / 3; Y = lambda v: h + (H - h - b) * (1 - v / haut)
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Part de ménages à bas revenus de 2015 à 2021 : voisinage de {f(site[0])} à {f(site[-1])} %, {ref(r, 'nom')} de {f(agg[0])} à {f(agg[-1])} %">']
    for t in range(0, haut + 1, 5 if haut <= 30 else 10):
        o.append(f'<line x1="{g}" x2="{W - d}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" class="grille"/><text x="{g - 8}" y="{Y(t) + 4:.1f}" text-anchor="end" class="axe">{t} %</text>')
    for i, a in enumerate(ans):
        o.append(f'<text x="{X(i):.1f}" y="{H - 8}" text-anchor="middle" class="axe">20{a}</text>')
    for vals, cl in ((agg, 'l-agglo'), (site, 'l-site')):
        o.append(f'<polyline points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals))}" class="ligne {cl}"/>')
        o += [f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4.5" class="pt {cl}"><title>20{ans[i]} : {f(v)} %</title></circle>' for i, v in enumerate(vals)]
    ys, ya = Y(site[-1]), Y(agg[-1])
    if abs(ys - ya) < 30:                                    # étiquettes de fin : jamais l'une sur l'autre
        ys, ya = (ys - 15, ya + 15) if ys < ya else (ys + 15, ya - 15)
    o.append(f'<text x="{W - d + 12}" y="{ys - 2:.1f}" class="val">Voisinage</text><text x="{W - d + 12}" y="{ys + 13:.1f}" class="val">{f(site[-1])} %</text>'
             f'<text x="{W - d + 12}" y="{ya - 2:.1f}" class="axe-fort">{ref(r, 'court')}</text><text x="{W - d + 12}" y="{ya + 13:.1f}" class="axe-fort">{f(agg[-1])} %</text></svg>')
    return ''.join(o)


def graphique_profil(r):
    """Barres : qui habite le voisinage."""
    p = r['profil']; rep = r['agglo_pauvrete_21']
    lignes = [('Ménages à bas revenus', r['pauvrete_21'], rep), ('Ménages en logement social', p['social_15'], None), ('Propriétaires', p['proprietaires_15'], None),
              ('Familles monoparentales', p['monoparentaux_15'], None), ('Personnes seules', p['seuls_15'], None), ('Moins de 18 ans (part des habitants)', p['jeunes_15'], None)]
    o = ['<div class="barres-h">']
    for nom, v, repere in lignes:
        if v is None or v != v:
            continue
        marque = f'<i class="repere" style="left:{min(repere, 100):.1f}%" title="{maj(ref(r, 'nom'))} : {f(repere)} %"></i>' if repere is not None and repere == repere else ''
        o.append(f'<div class="bh"><span>{nom}</span><div class="piste"><i class="plein" style="width:{min(v, 100):.1f}%"></i>{marque}</div><b>{f(v)} %</b></div>')
    o.append(f'</div><p class="note">Le trait vertical sur la première barre marque le niveau {ref(r, "de")}.</p>')
    return ''.join(o)


def tuiles_voisinage(r):
    eq = ', '.join(f'{v} {k}' for k, v in r['equipements'].items())
    t = [(f(r['menages'], 0), 'ménages', f"{f(r['habitants'], 0)} habitants"), (str(sum(r['equipements'].values())), 'équipements', eq),
         *desserte_tuiles(r), (f(r['emplois_5km'], 0), 'emplois', f"dans 5 km ; {f(r['emplois_10km'], 0)} dans 10 km"),
         (f(r['copros']['logements'], 0), 'logements en copropriété', copros_txt(r)), (str(r['prive_neuf']['logements']), 'logements privés neufs vendus sur plan', prive_txt(r))]
    return '<div class="tuiles">' + ''.join(f'<div class="tuile"><b>{a}</b><span>{b}</span><small>{c}</small></div>' for a, b, c in t) + '</div>'


def graphique_precedents(r):
    """Une ligne par opération ressemblante : part de ménages à bas revenus du voisinage, de 2015 à 2021."""
    ops = sorted(r['precedents'], key=lambda o: -o['ecart_d_pauvrete'])
    if not ops:
        return ''
    W, g, d, pas, haut_t = 640, 200, 24, 24, 34; H = haut_t + pas * len(ops) + 8
    borne = max(10, 10 * math.ceil(max(max(o['pauvrete_15'], o['pauvrete_21']) for o in ops) * 1.05 / 10)); X = lambda v: g + (W - g - d) * v / borne
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Pour chacune des {len(ops)} opérations les plus ressemblantes, part de ménages à bas revenus du voisinage en 2015 et en 2021">']
    for t in range(0, borne + 1, 10):
        o.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{haut_t - 8}" y2="{H - 4}" class="grille"/><text x="{X(t):.1f}" y="{haut_t - 14}" text-anchor="middle" class="axe">{t} %</text>')
    for i, op in enumerate(ops):
        y = haut_t + pas * i + pas / 2; a, b = X(op['pauvrete_15']), X(op['pauvrete_21']); cl = 'monte' if op['ecart_d_pauvrete'] > 3 else 'calme'
        nom = html.escape(str(op['commune'])); nom = nom if len(nom) <= 22 else nom[:21] + '…'
        o.append(f'<text x="{g - 12}" y="{y + 4:.1f}" text-anchor="end" class="axe-fort">{nom} <tspan class="axe">{op["annee"]}</tspan></text>'
                 f'<line x1="{a:.1f}" x2="{b:.1f}" y1="{y:.1f}" y2="{y:.1f}" class="tige {cl}"/><circle cx="{a:.1f}" cy="{y:.1f}" r="4.5" class="avant {cl}"/>'
                 f'<circle cx="{b:.1f}" cy="{y:.1f}" r="5.5" class="apres {cl}"><title>{nom} : {f(op["pauvrete_15"])} % en 2015, {f(op["pauvrete_21"])} % en 2021 ; {pts(op["ecart_d_pauvrete"])} par rapport aux témoins</title></circle>')
    o.append('</svg>')
    return ''.join(o) + ('<p class="carte-legende"><span><i class="rond vide"></i>2015</span><span><i class="rond"></i>2021</span>'
                         '<span><i class="rond rouge"></i>hausse de plus de 3 points par rapport aux lieux témoins</span></p>')


SIGNE = '<svg class="signe" viewBox="-10 -10 20 20" aria-hidden="true"><polygon points="0.0,-9.2 5.5,-4.4 5.4,1.2 3.6,7.4 -2.1,4.3 -6.4,1.5 -6.1,-4.9" fill="currentColor"/></svg>'
MOIS = ('janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre')
POLICES = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@400;500;600;700&display=swap">')
# Sommaire : le défilement est fait à la main, parce que la fiche est aussi affichée dans un cadre intégré où un lien « #partie » rechargerait la page hôte.
SCRIPT_SOMMAIRE = '''<script>(function () {
  var nav = document.querySelector('.sommaire'); if (!nav) return;
  var liens = [].slice.call(nav.querySelectorAll('a')), cible = function (a) { return document.getElementById(a.getAttribute('href').slice(1)) };
  var doux = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  nav.addEventListener('click', function (e) {
    var a = e.target.closest('a'), c = a && cible(a); if (!c) return;
    e.preventDefault(); c.scrollIntoView({ behavior: doux ? 'smooth' : 'auto', block: 'start' });
  });
  if (!('IntersectionObserver' in window)) return;
  var vus = {}, obs = new IntersectionObserver(function (es) {
    es.forEach(function (x) { vus[x.target.id] = x.isIntersecting });
    var ici = liens.filter(function (a) { return vus[a.getAttribute('href').slice(1)] })[0];
    if (!ici || ici.classList.contains('ici')) return;
    liens.forEach(function (a) { a.classList.toggle('ici', a === ici) });
    var liste = nav.querySelector('ul'); if (liste.scrollWidth > liste.clientWidth) liste.scrollLeft = ici.offsetLeft - liste.offsetLeft - 24;
  }, { rootMargin: '-15% 0px -70% 0px' });
  liens.forEach(function (a) { var c = cible(a); if (c) obs.observe(c) });
  var couv = document.querySelector('.couv');          // l'ombre sous la ligne du sommaire n'apparaît qu'une fois la couverture passée
  if (couv) new IntersectionObserver(function (es) { nav.classList.toggle('colle', !es[0].isIntersecting) }).observe(couv);
})();</script>'''


def typo(h):
    """Espaces insécables du français : pas de retour à la ligne avant % € : ; ? ! », après «, ni entre un nombre et son unité.

    Seul le texte est touché : ni les balises et leurs attributs, ni les dessins (un tracé ne tolère pas ce caractère).
    """
    ins = '\u00a0'

    def texte(t):
        t = re.sub(r' (?=[%€:;?!»])', ins, t).replace('« ', '«' + ins)
        return re.sub(r'(?<=\d) (?=(?:km|m²|m|ha|ans?|s)(?!\w))', ins, t)
    return ''.join(m if i % 2 else texte(m) for i, m in enumerate(re.split(r'(<svg.*?</svg>|<[^>]+>)', h, flags=re.S)))


def couverture(doc, titre, chapo, rail=True, suite=''):
    """Le haut de page commun à la fiche et à la comparaison : la marque, la nature du document et sa date, le titre."""
    t = time.localtime(); quand = f"{t.tm_mday}{'er' if t.tm_mday == 1 else ''} {MOIS[t.tm_mon - 1]} {t.tm_year}"
    return f'''<header class="couv"><div class="couv-in{'' if rail else ' sans-rail'}">
  <p class="entete"><span class="marque">{SIGNE}Relief</span><span class="doc">{doc} · {quand}</span></p>
  <div class="couv-txt"><h1>{titre}</h1><p class="chapo">{chapo}</p>{suite}</div>
</div></header>'''


def fiche(r, libelle):
    e = html.escape; al = alertes(r); pr = r['proches']; p = r['profil']
    noms = {'alerte': 'Alerte', 'vigilance': 'Vigilance', 'favorable': "Pas d'alerte"}
    al_h = ''.join(f'<div class="alerte-l {n}"><span class="niv">{noms[n]}<small>{t}</small></span><p>{x}</p></div>' for n, t, x in al if n != 'favorable')
    calmes = [(t, x) for n, t, x in al if n == 'favorable']
    if calmes:
        al_h += '<div class="alerte-l favorable"><span class="niv">Pas d\'alerte</span><ul class="calmes">' + ''.join(f'<li><strong>{t}.</strong> {x}</li>' for t, x in calmes) + '</ul></div>'
    lignes = ''.join(f'<tr><td>{e(str(o["commune"]))}</td><td>{o["annee"]}</td><td>{o["logements"]}</td><td>{f(o["poids"])} %</td><td>{f(o["pauvrete_15"])} → {f(o["pauvrete_21"])} %</td>'
                     f'<td class="{"haut" if o["ecart_d_pauvrete"] > 3 else ""}">{f(o["ecart_d_pauvrete"], 1, True)}</td><td>{f(o["entourage"], 1, True)}</td><td>{f(o["d_menages"], 0, True)} %</td></tr>' for o in r['precedents'])
    eq = ' · '.join(f'{v} {k}' for k, v in r['equipements'].items()); ag = r['agglo'] or {}
    n_al = sum(n == 'alerte' for n, _, _ in al); n_vi = sum(n == 'vigilance' for n, _, _ in al)
    mix = ', '.join(f"{f(float(v), 0)} {'en accession' if k == 'accession' else k.upper()}" for k, v in r['programme'].items() if v)
    compte = ' et '.join(x for x in (f"{n_al} alerte{'s' if n_al > 1 else ''}" if n_al else '', f"{n_vi} point{'s' if n_vi > 1 else ''} de vigilance" if n_vi else '') if x)
    bilan = f"{compte} sur {len(al)} contrôles." if compte else f"Aucun des {len(al)} contrôles ne signale de risque."
    bilan = bilan[0].upper() + bilan[1:]
    note_agglo = f'''<p class="note">Agglomération : {f(ag.get('menages_21'), 0)} ménages ; indice de dissimilarité des ménages à bas revenus {f(ag.get('dissimilarite_15'))} en 2015 et {f(ag.get('dissimilarite_21'))} en 2021 ; part des ménages à bas revenus vivant dans un secteur de concentration {f(ag.get('part_pauvres_en_poche_15'))} % puis {f(ag.get('part_pauvres_en_poche_21'))} %.</p>''' if ag and not r.get('hors_attraction') else ''
    mc = r.get('menages_commune')
    apport = ("<p><strong>Ce que les opérations ont apporté.</strong> Dans les communes de 300 à 20 000 ménages, celles qui ont reçu des opérations ont gagné 11,7 % de ménages en six ans contre 4,5 % ailleurs, "
              "et en dix ans 1,7 type d'équipement de plus que des communes semblables, surtout en santé et en commerces.</p>") if mc is None or 300 <= mc <= 20000 else ''
    puce_hors = ("<li>« Communes hors attraction des villes » : celles qui ne dépendent d'aucune ville pour l'emploi (zonage de l'Insee, 2020). "
                 "Faute d'agglomération, le voisinage leur est comparé.</li>") if r.get('hors_attraction') else ''
    if r.get('aire'):
        puce_hors = f"<li>« {maj(ref(r, 'nom'))} » : la ville et les communes dont une part importante des actifs vient y travailler (aires d'attraction des villes, Insee, 2020).</li>"
    traj = graphique_trajectoire(r)
    diagnostic = f'''<section id="diagnostic">
  <h2>Diagnostic</h2>
  <div class="alertes">{al_h}</div>
</section>'''
    precedents = f'''<section id="precedents">
  <h2>Précédents</h2>
  {exemples_html(r)}
  <h3>Groupe élargi : les 20 opérations les plus proches, jumelles ou non</h3>
  <p class="note">Ces moyennes portent sur un groupe plus large que les jumeaux : {pr['jumelles']} de ces 20 opérations satisfont le seuil de ressemblance sur chaque indicateur{', les autres s\'en écartent sur au moins un' if pr['jumelles'] < 20 else ''}. Livrées de 2016 à 2019, elles sont observées deux à cinq ans après livraison.</p>
  <p>Leur voisinage est passé de {f(pr['avant'])} % à {f(pr['apres'])} % de ménages à bas revenus entre 2015 et 2021, soit {pts(pr['ecart'])} par rapport à des lieux témoins sans programme. L'entourage (500 m à 1 km) a évolué de {pts(pr['entourage'])} par rapport aux témoins, et s'est nettement amélioré dans {f(pr['ameliore'], 0)} % des cas. Le nombre de ménages a évolué de {f(pr['menages'], 0, True)} %.</p>
  <figure class="graphe">{graphique_precedents(r)}</figure>
  <details><summary>Voir tous les chiffres</summary>
  <div class="scroll"><table>
    <thead><tr><th>Commune</th><th>Livraison</th><th>Logements</th><th>Poids</th><th>Pauvreté du voisinage 2015 → 2021</th><th>Écart vs témoins</th><th>Entourage vs témoins</th><th>Ménages</th></tr></thead>
    <tbody>{lignes}</tbody></table></div>
  </details>
  {apport}
</section>'''
    quartier = f'''<section id="quartier">
  <h2>Quartier</h2>
  <h3>Où vivent les ménages à bas revenus</h3>
  <p>La couleur montre où les ménages à bas revenus sont les plus présents, dans un rayon de {f(r['demi'] / 1000)} km : plus c'est rouge, plus leur part est forte. Le cercle marque les {rayon_txt(r)} autour du site ; le trait rouge foncé cerne un secteur de concentration. Fond de carte © les contributeurs d'OpenStreetMap.</p>
  <figure>{carte(r)}</figure>
  <p class="carte-legende">Part de ménages sous le seuil de pauvreté : <span>10 %</span><i class="rampe"></i><span>40 % et plus</span><span><i class="trait-poche"></i>secteur de concentration</span></p>
  {f'<h3>Leur part depuis 2015</h3><figure class="graphe">{traj}</figure>' if traj else ''}
  <h3>Qui habite le voisinage</h3>
  {graphique_profil(r)}
  <h3>Ce qu'on y trouve</h3>
  {tuiles_voisinage(r)}
  <details><summary>Voir tous les chiffres</summary>
  <div class="scroll"><table>
    <thead><tr><th>Dans un rayon de {rayon_txt(r)}</th><th>Valeur</th><th>Repère</th></tr></thead><tbody>
    <tr><td>Ménages</td><td>{f(r['menages'], 0)}</td><td>{f(r['habitants'], 0)} habitants</td></tr>
    <tr><td>Ménages à bas revenus</td><td>{f(r['pauvrete_21'])} %</td><td>{f(r['agglo_pauvrete_21'])} % {ref(r)} ; {f(r['pauvrete_couronne_21'])} % dans la couronne suivante (jusqu'à {r['rayon'] * 2 // 1000} km)</td></tr>
    <tr><td>Trajectoire de la pauvreté</td><td>{f(r['pauvrete_15'])} → {f(r['pauvrete_17'])} → {f(r['pauvrete_19'])} → {f(r['pauvrete_21'])} %</td><td>2015, 2017, 2019, 2021</td></tr>
    <tr><td>Niveau de vie</td><td>{f(p['niveau_vie_relatif_15'], 0)}</td><td>100 = moyenne {ref(r, 'de')}</td></tr>
    <tr><td>Ménages en logement social</td><td>{f(p['social_15'])} %</td><td></td></tr>
    <tr><td>Propriétaires</td><td>{f(p['proprietaires_15'])} %</td><td></td></tr>
    <tr><td>Familles monoparentales</td><td>{f(p['monoparentaux_15'])} %</td><td>des ménages</td></tr>
    <tr><td>Personnes seules</td><td>{f(p['seuls_15'])} %</td><td>des ménages</td></tr>
    <tr><td>Moins de 18 ans</td><td>{f(p['jeunes_15'])} %</td><td>des habitants</td></tr>
    <tr><td>Équipements</td><td>{sum(r['equipements'].values())}</td><td>{eq}</td></tr>
    <tr><td>Logements en copropriété</td><td>{f(r['copros']['logements'], 0)}</td><td>{copros_txt(r)}</td></tr>
    <tr><td>Logements privés neufs vendus sur plan</td><td>{r['prive_neuf']['logements']}</td><td>{prive_txt(r)}</td></tr>
    {''.join(f'<tr><td>{maj(b)}</td><td>{a}</td><td>{c}</td></tr>' for a, b, c in desserte_tuiles(r))}
    <tr><td>Emplois</td><td>{f(r['emplois_5km'], 0)}</td><td>dans 5 km ; {f(r['emplois_10km'], 0)} dans 10 km</td></tr>
    </tbody></table></div>
  </details>
  {note_agglo}
</section>'''
    methode = f'''<section id="methode" class="limites">
  <h2>Méthode et limites</h2>
  <p>Une hausse de la pauvreté du voisinage après livraison est en partie mécanique : les ménages logés sont modestes. Les alertes portent sur ce qui s'ajoute à cela.</p>
  <details><summary>Définitions, sources et limites de la mesure</summary>
  <ul>
    <li>La pauvreté du voisinage est suivie de 2015 à 2021. Les opérations ayant été livrées de 2016 à 2019, le recul après livraison va de deux à cinq ans ; il est indiqué pour chaque exemple. Il est de onze ans pour la concentration relative (revenus de 2010 mesurés autrement, donc comparés par leur position dans l'agglomération).</li>
    <li>Le profil des habitants et du logement des opérations passées est celui de 2015, avant livraison. Les arrêts, équipements et emplois sont mesurés sur des fichiers récents (2021 à 2025), pas à la date de livraison : ils entrent dans le choix des jumeaux comme des traits durables du site.</li>
    <li>Testé sur des agglomérations mises de côté (1 026 opérations dont le devenir était masqué), le choix des précédents affiché ici repère les fortes hausses à peu près aussi bien que le seul poids du programme (AUC 0,70 contre 0,72, écart dans le bruit). Les précédents servent à montrer des cas comparables et à situer le site ; ils ne prédisent pas mieux que le poids.</li>
    <li>Les copropriétés viennent du registre national : il décrit leur taille, leur époque et leur localisation, mais ne publie ni impayés de charges ni arrêtés de péril. Rien ne permet donc ici de dire lesquelles sont fragiles.</li>
    <li>Les ventes sur plan viennent des actes enregistrés par l'administration fiscale depuis mi-2021. Elles sous-comptent la construction privée : une vente en bloc ou un programme non encore vendu n'y figure pas comme logement neuf.</li>
    <li>Les transports et les emplois décrivent le site ; ils ne font pas partie des contrôles. À poids, pauvreté de départ et taille d'agglomération égaux, les fortes hausses ont été un peu moins fréquentes près d'un tramway, d'un métro ou d'une gare (environ 2 points de moins, à la limite de ce que la mesure distingue) ; le nombre d'arrêts de bus n'a rien changé. Les arrêts viennent d'OpenStreetMap (novembre 2026), complétés par le fichier national de 2021 ; les deux sens d'un même arrêt comptent pour un, les distances sont à vol d'oiseau et rien n'est dit des fréquences. Les emplois sont ceux des communes dans 10 km, sans temps de trajet.</li>
    {puce_hors}
    <li>« Ménages à bas revenus » désigne les ménages sous le seuil de pauvreté, c'est-à-dire dont le niveau de vie est inférieur à 60 % du niveau de vie médian (définition de l'Insee).</li>
    <li>Un secteur de concentration désigne ici des îlots contigus comptant chacun au moins 30 % de ménages à bas revenus, pour au moins 400 ménages au total.</li>
  </ul>
  <p class="note">Sources : Insee (Filosofi carroyé 2010 à 2021, recensement, base des équipements 2025), SDES (répertoire des logements locatifs sociaux 2021), DGFiP (demandes de valeurs foncières), ANAH (registre national des copropriétés), OpenStreetMap et transport.data.gouv.fr (arrêts et gares), ministère chargé du logement (zones de loyer, carte des loyers 2025), Légifrance (barème de l'aide au logement), Géoplateforme IGN. Scan calculé en {f(r['secondes'])} s.</p>
  </details>
</section>'''
    # les parties dans l'ordre de lecture ; le volet budget manque quand le programme n'a ni PLAI, ni PLUS, ni PLS
    parties = [('diagnostic', 'Diagnostic', diagnostic), ('precedents', 'Précédents', precedents), ('quartier', 'Quartier', quartier),
               ('budget', 'Budget des ménages', budget.html(r.get('budget'))), ('programme', 'Programme', programme_html(r)), ('methode', 'Méthode et limites', methode)]
    parties = [x for x in parties if x[2]]
    sommaire = '<nav class="sommaire" aria-label="Parties de la fiche"><ul>' + ''.join(f'<li><a href="#{i}"{" class=ici" if n == 0 else ""}>{t}</a></li>' for n, (i, t, _) in enumerate(parties)) + '</ul></nav>'
    chapo = f"Programme étudié : {f(float(r['logements_total']), 0)} logement{'s' if r['logements_total'] > 1 else ''} ({mix}). <strong>{bilan}</strong>"
    return f'''<title>Relief · {e(libelle)}</title>
<meta name="claude:viewport-fit-sides" content="cover">
{POLICES}
<style>{(ICI / 'fiche.css').read_text(encoding='utf8')}</style>
{typo(couverture('Scan de terrain', e(libelle), chapo))}
<div class="page">
{sommaire}
<main>
{typo(chr(10).join(x[2] for x in parties))}
</main>
</div>
{SCRIPT_SOMMAIRE}'''


def comparaison(ra, la, rb, lb):
    e = html.escape; A, B = alertes(ra), alertes(rb)
    score = lambda al: sum(2 if n == 'alerte' else 1 if n == 'vigilance' else 0 for n, _, _ in al)
    sa, sb = score(A), score(B)
    verdict = "Les deux sites présentent le même niveau d'alerte." if sa == sb else f"<strong>{e(la if sa < sb else lb)}</strong> présente moins d'alertes."
    noms = {'alerte': 'Alerte', 'vigilance': 'Vigilance', 'favorable': "Pas d'alerte"}
    ca, cb = {t: (n, x) for n, t, x in A}, {t: (n, x) for n, t, x in B}
    titres = [t for _, t, _ in A] + [t for _, t, _ in B if t not in ca]; blocs = ''
    for t in titres:
        cell = lambda c: (f'<div class="alerte-l {c[t][0]}" style="grid-template-columns:1fr"><span class="niv">{noms[c[t][0]]}</span><p>{c[t][1]}</p></div>' if t in c
                          else '<div class="alerte-l favorable" style="grid-template-columns:1fr"><p>Non évalué pour ce site.</p></div>')
        blocs += f'<h3 class="cmp-t">{t}</h3><div class="cmp">{cell(ca)}{cell(cb)}</div>'
    L = [('Ménages dans le voisinage', lambda r: f(r['menages'], 0) + ' (rayon de ' + rayon_txt(r) + ')'), ('Ménages à bas revenus', lambda r: f(r['pauvrete_21']) + ' %'),
         ('Évolution de la pauvreté 2015-2021', lambda r: f(r['pauvrete_21'] - r['pauvrete_15'], 1, True) + ' pt'),
         ('Niveau de vie (agglomération = 100)', lambda r: f(r['profil']['niveau_vie_relatif_15'], 0)), ('Logement social', lambda r: f(r['profil']['social_15']) + ' %'),
         ('Secteur de concentration le plus proche', lambda r: f(r['dist_poche'], 0) + ' m'), ('Poids du programme', lambda r: f(r['poids']) + ' % des ménages'),
         ('Forte hausse dans les opérations comparables', lambda r: f(r['bande']['forte_hausse'], 0) + ' % des cas'), ('Arrêts de bus ou de car dans 500 m', lambda r: desserte_tuiles(r)[0][0]), ('Gare la plus proche', lambda r: (lambda g: (f"{html.escape(g['nom'])} ({km(g['distance'])})" if g['nom'] else km(g['distance'])) if g else '—')((r.get('desserte') or {}).get('gare'))),
         ('Emplois dans 10 km', lambda r: f(r['emplois_10km'], 0)), ('Logements en copropriété', lambda r: f(r['copros']['logements'], 0) + (f" dont {r['copros']['grandes']} grandes copropriétés" if r['copros']['grandes'] else '')),
         ('Logements privés neufs vendus sur plan', lambda r: str(r['prive_neuf']['logements']) + (f" ({f(r['prive_neuf']['prix_m2'], 0)} € par m²)" if r['prive_neuf']['prix_m2'] else '')), ('Équipements dans 500 m', lambda r: str(sum(r['equipements'].values())))]
    tab = ''.join(f'<tr><td>{n}</td><td>{g(ra)}</td><td>{g(rb)}</td></tr>' for n, g in L)
    chapo = (f"Même programme sur les deux sites : {ra['logements_total']} logements, dont {ra['logements']} sociaux ({f(ra['part_inter'], 0)} % d'intermédiaire)"
             f"{' et ' + str(ra['accession']) + ' en accession' if ra['accession'] else ''}. {verdict}")
    return f'''<title>Relief · comparaison de deux sites</title>
<meta name="claude:viewport-fit-sides" content="cover">
{POLICES}
<style>{(ICI / 'fiche.css').read_text(encoding='utf8')}</style>
{typo(couverture('Comparaison de deux sites', f"{e(la)} ou {e(lb)} ?", chapo, rail=False))}
<div class="page sans-rail">
<main>
<section><h2>Les contrôles, côte à côte</h2><div class="cmp"><p class="ex-titre">A · {e(la)}</p><p class="ex-titre">B · {e(lb)}</p></div>{typo(blocs)}</section>
<section><h2>Les chiffres</h2><div class="scroll"><table><thead><tr><th>Indicateur</th><th>A · {e(la)}</th><th>B · {e(lb)}</th></tr></thead><tbody>{tab}</tbody></table></div></section>
<section><h2>Les voisinages</h2><div class="cmp"><figure>{carte(ra)}</figure><figure>{carte(rb)}</figure></div>
<p class="note">Plus c'est rouge, plus la part de ménages à bas revenus est forte ; le trait rouge foncé cerne les secteurs de concentration. Fond de carte © les contributeurs d'OpenStreetMap. Le compte d'alertes résume les contrôles ; il ne remplace pas leur lecture.</p></section>
</main>
</div>'''


def nom_fichier(libelle):
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', libelle).encode('ascii', 'ignore').decode().lower()).strip('-')[:60]
