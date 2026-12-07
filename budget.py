"""Budget des ménages : ce qu'il reste pour vivre aux ménages du quartier, loyer et charges payés.

Le quartier d'abord : revenus mesurés par l'Insee (premier décile et médiane des quartiers du voisinage, à défaut
de la commune) et part de locataires du parc privé. Puis, pour un ménage qui a ces revenus, l'aide au logement du
barème officiel, le taux d'effort net de l'arrêté du 10 mars 2011 et le reste à vivre par jour et par unité de
consommation, au loyer d'annonce du parc privé puis aux loyers du programme. Les loyers payés aujourd'hui par les
voisins ne sont pas publiés : on ne mesure donc pas leur taux d'effort actuel, on l'estime.

calculer(...) est appelé par le scan ; html(b) et lignes(b) par la fiche et l'export.
Barèmes et sources : donnees/budget_2026.json. Données : 16_budget.py.
"""
import json, math
from functools import lru_cache
from pathlib import Path
import html as _html
import numpy as np, pandas as pd
from cartes import nombre as f

D = Path(__file__).resolve().parent / 'donnees'
FIN = (('plai', 'PLAI'), ('plus', 'PLUS'), ('pls', 'PLS'))
REF = 'mono2'                 # ménage cité dans le texte : celui du trois-pièces de 65 m²
CAS = {'d1': 'au premier décile', 'med': 'au revenu médian', 'moy': 'au niveau de vie moyen'}
PRIORITE = {'plus': 0, 'plai': 1, 'pls': 2}       # à nombre de logements égal, le financement cité en premier


def _ok(v):
    return v is not None and v == v


@lru_cache(maxsize=1)
def references():
    """Barèmes, table des communes, table des quartiers ; None si les fichiers ne sont pas là (le volet est alors absent)."""
    try:
        P = json.loads((D / 'budget_2026.json').read_text(encoding='utf8'))
        return P, pd.read_parquet(D / 'budget_communes.parquet').set_index('insee_com'), pd.read_parquet(D / 'budget_iris.parquet').set_index('iris')
    except FileNotFoundError:
        return None


def commune(code):
    """Zones, loyer de marché et revenus de la commune. Les arrondissements de Paris, Lyon et Marseille héritent des zones de leur commune."""
    ref = references()
    if not ref:
        return {}
    com = ref[1]; code = str(code)
    mere = '75056' if code[:3] == '751' else '69123' if code[:4] == '6938' else '13055' if code[:3] == '132' else None
    a = com.loc[code].to_dict() if code in com.index else {}
    b = com.loc[mere].to_dict() if mere and mere in com.index else {}
    v = {k: (a.get(k) if _ok(a.get(k)) else b.get(k)) for k in set(a) | set(b)}
    return {k: (None if not _ok(x) else x if isinstance(x, str) else bool(x) if k.endswith('_maille') else float(x)) for k, x in v.items()}


def _taille(table, couple, pac):
    """Valeur d'un barème selon la composition : personne seule, couple, puis par nombre de personnes à charge."""
    if pac == 0:
        return table['couple'] if couple else table['seul']
    t = table['pac']
    return t[pac - 1] if pac <= len(t) else t[-1] + (pac - len(t)) * table['par_pac_sup']


def apl(loyer, zone, couple, pac, ressources_annuelles, B):
    """Aide au logement mensuelle versée, secteur locatif ordinaire (art. D. 823-16 et D. 823-17 du CCH).

    loyer : loyer mensuel hors charges ; zone : 'I', 'II' ou 'III' ; ressources_annuelles : celles que retient
    l'organisme payeur (revenus nets catégoriels) ; B : le barème (budget_2026.json, clé 'apl').
    """
    plafond = lambda z: z['seul'] if pac == 0 and not couple else z['couple'] if pac == 0 else z['pac1'] + (pac - 1) * z['par_pac']
    Lp = plafond(B['plafonds_loyer'][zone]); L = min(loyer, Lp); C = B['forfait_charges']['base'] + pac * B['forfait_charges']['par_pac']
    P0 = max(B['p0_taux'] * (L + C), B['p0_min'])
    RL = round(100 * L / plafond(B['plafonds_loyer']['II']), 2); t = B['tl']
    TL = 0 if RL <= t['seuil_1'] else t['taux_1'] * (RL - t['seuil_1']) / 100 if RL <= t['seuil_2'] else (t['taux_1'] * (t['seuil_2'] - t['seuil_1']) + t['taux_2'] * (RL - t['seuil_2'])) / 100
    Tp = (_taille(B['tf'], couple, pac) + round(TL, 3)) / 100
    R = 100 * math.ceil(max(ressources_annuelles, 0) / 100 - 1e-9)
    aide = L + C - (P0 + Tp * max(0, R - _taille(B['r0'], couple, pac)))
    cd, cs = B['degressivite'][zone]; ratio = loyer / Lp                  # loyer très supérieur au plafond : l'aide décroît puis s'annule
    if ratio >= cs:
        return 0
    if ratio > cd:
        aide *= (cs - ratio) / (cs - cd)
    aide -= B['minoration']
    if aide <= 0 or aide < B['seuil_versement']:
        return 0
    return math.floor(aide - math.floor(aide * B['crds'] * 100) / 100)


def _assiette(revenu_uc, P):
    """Ressources annuelles retenues pour l'aide au logement, par unité de consommation, pour un ménage de ce niveau de vie mensuel.

    Part imposable du revenu disponible selon le niveau de vie (Insee, Filosofi 2021), interpolée entre les tranches.
    """
    c = P['revenus']['composition']; d = c['deciles_2021']; nv = 12 * revenu_uc / P['revenus']['prix']['coefficient']
    xs = [0.85 * d[0]] + [(d[i] + d[i + 1]) / 2 for i in range(8)] + [1.3 * d[8]]
    return 12 * revenu_uc * float(np.interp(nv, xs, c['assiette_pct'])) / 100


def _situation(revenu_uc, loyer, charges, T, zone, B, plafond_annuel, P):
    """Ménage dont le revenu disponible (aides comprises) vaut revenu_uc par unité de consommation et par mois."""
    Dm = revenu_uc * T['uc']; q = loyer + charges; R = _assiette(revenu_uc, P) * T['uc']
    a = apl(loyer, zone, T['couple'], T['pac'], R, B); m = Dm - a
    return dict(revenu=Dm, ressources=m, apl=a, residuel=q - a, effort=100 * (q - a) / m if m > 50 else None, rav=(Dm - q) / T['uc'] / 30,
                eligible=plafond_annuel is None or R <= plafond_annuel)


def _seuil_repere(loyer, charges, T, zone, B, plafond_annuel, repere, P):
    """Revenu mensuel à partir duquel le taux d'effort reste sous le repère, et revenu mensuel qui correspond au plafond de ressources.

    Premier terme : None si le taux d'effort est toujours sous le repère, 'jamais' s'il le dépasse jusqu'au plafond.
    """
    pas = 10; dernier = None; v = 600.0; haut = v
    while v < 9000:
        s = _situation(v, loyer, charges, T, zone, B, plafond_annuel, P)
        if not s['eligible']:
            break
        haut = s['revenu']
        if s['effort'] is not None and s['effort'] > repere:
            dernier = s['revenu']
        v += pas / T['uc']
    return (None if dernier is None else 'jamais' if dernier >= haut - 1 else dernier + pas), haut


def _revenus(c, cellules, iris, coef):
    """Repères de revenu autour du site, en euros par mois et par unité de consommation, aux prix récents."""
    mois = lambda v: float(v) * coef / 12 if _ok(v) else None; out = {}
    if cellules is not None and len(cellules):
        g = cellules.groupby(cellules.code_iris.astype(str)).men_21.sum(); g = g[g > 0]
        ok = g[[i in iris.index and _ok(iris.at[i, 'd5']) and _ok(iris.at[i, 'd1']) for i in g.index]]
        if len(ok) and ok.sum() >= 0.5 * g.sum():                  # moyenne des quartiers Insee du voisinage, pondérée par leurs ménages dans le rayon
            w = ok / ok.sum(); q = iris.loc[ok.index]
            out = dict(source='iris', quartiers=int(len(ok)), part=float(100 * ok.sum() / g.sum()), d1=mois((q.d1 * w).sum()), med=mois((q.d5 * w).sum()), d9=mois((q.d9 * w).sum()))
        ind = cellules.ind_21.sum()
        out['moyenne_voisinage'] = mois(cellules.ind_snv_21.sum() / ind) if ind > 0 else None
    if 'source' not in out and _ok(c.get('rev_med')):
        out.update(source='commune', d1=mois(c.get('rev_d1')), med=mois(c.get('rev_med')), d9=mois(c.get('rev_d9')))
    if 'source' not in out and out.get('moyenne_voisinage'):
        out.update(source='voisinage', moy=out['moyenne_voisinage'])
    return out


def calculer(programme, loyers, plafonds, code_commune, de_commune, cellules, occupation=None):
    """Le volet complet pour un site, ou None s'il ne peut pas être établi (zone inconnue, aucun PLAI, PLUS ni PLS)."""
    ref = references()
    if not ref:
        return None
    P, _, iris = ref; c = commune(code_commune); z = c.get('zone_123')
    fins = [(k, n) for k, n in FIN if programme.get(k, 0) > 0 and len(loyers['valeurs'].get(k, [])) == 1]
    if not _ok(z) or not fins:
        return None
    B = P['apl']; zone = 'I' if z == 'I bis' else z; ch = P['charges']['euros_m2_mois']; coef = P['revenus']['prix']['coefficient']; repere = P['taux_effort']['repere_pct']
    cs = 0.77 * (1 + 20 / P['surface_moyenne_operation']); seuil = P['revenus']['seuil_bas_revenus_annuel'] * coef / 12
    rev = _revenus(c, cellules, iris, coef)
    if 'source' not in rev:
        return None
    cas = [(k, rev[k]) for k in ('d1', 'med', 'moy') if rev.get(k)]
    types = []
    for T in P['menages']:
        s = T['surface']; lignes = []
        for k, nom in fins:
            zone_k, m2 = loyers['valeurs'][k][0]; loyer = m2 * cs * s; pl = plafonds[k][T['categorie']]
            seuil_r, plafond_m = _seuil_repere(loyer, ch * s, T, zone, B, pl, repere, P)
            lignes.append(dict(k=k, nom=nom, zone=zone_k, logements=int(programme.get(k, 0)), loyer=loyer, charges=ch * s, quittance=loyer + ch * s, plafond_mensuel=plafond_m,
                               apl_max=apl(loyer, zone, T['couple'], T['pac'], 0, B), seuil_repere=seuil_r, cas={n: _situation(v, loyer, ch * s, T, zone, B, pl, P) for n, v in cas}))
        m2 = c.get('loyer_' + T['marche'])
        if _ok(m2):
            hc = max(0.0, m2 - ch) * s; cc = m2 * s; Bm = dict(B, seuil_versement=10)        # allocation de logement du parc privé : même barème, seuil de versement de 10 €
            lignes.append(dict(k='marche', nom='Parc privé', loyer=hc, charges=cc - hc, quittance=cc, m2=m2, m2_bas=c.get('loyer_' + T['marche'] + '_bas'), m2_haut=c.get('loyer_' + T['marche'] + '_haut'),
                               maille=bool(c.get('loyer_' + T['marche'] + '_maille')), cas={n: _situation(v, hc, cc - hc, T, zone, Bm, None, P) for n, v in cas}))
        types.append(dict(T, lignes=lignes))
    return dict(zone_apl=zone, zone_123=z, zone_abc=c.get('zone_abc'), de_commune=de_commune, charges_m2=ch, coef_prix=coef, repere=repere, seuil=seuil, revenus=rev,
                occupation=occupation, cas=[n for n, _ in cas], types=types)


# ————— affichage —————

def _eur(v):
    return f(float(v), 0) + ' €'


def _liste(morceaux):
    morceaux = [m for m in morceaux if m]
    return ' et '.join((', '.join(morceaux[:-1]), morceaux[-1])) if len(morceaux) > 1 else ''.join(morceaux)


def _principal(lignes):
    return min(lignes, key=lambda l: (-l['logements'], PRIORITE[l['k']]))


def _lignes(T):
    """Les loyers d'un ménage type dans l'ordre de lecture : le parc privé (la situation d'aujourd'hui), puis le programme."""
    return sorted(T['lignes'], key=lambda l: l['k'] != 'marche')


def _graphique(b):
    """Une ligne par loyer, un groupe par ménage type : reste à vivre par jour et par unité de consommation."""
    types = b['types']; W, g, d, pas, tete = 640, 104, 118, 24, 34
    vals = [c['rav'] for T in types for l in T['lignes'] for c in l['cas'].values()]
    haut = max(20, 10 * math.ceil(max(vals) * 1.08 / 10)); X = lambda v: g + (W - g - d) * max(0, min(v, haut)) / haut
    H = 30 + sum(tete + pas * len(T['lignes']) for T in types) + 6; y = 30
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Reste à vivre par jour et par unité de consommation, selon le ménage et le loyer : le détail est dans le tableau qui suit">']
    gradu = range(0, haut + 1, 10 if haut <= 70 else 20)
    o += [f'<text x="{X(t):.1f}" y="14" text-anchor="middle" class="axe">{t} €</text>' for t in gradu]
    for T in types:
        o += [f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{y + tete - 2}" y2="{y + tete + pas * len(T["lignes"]) + 2}" class="grille"/>' for t in gradu]
        o.append(f'<text x="0" y="{y + 22}" class="val">{T["nom"]}</text><text x="{W}" y="{y + 22}" text-anchor="end" class="axe">{T["logement"]}, loyer et charges</text>'); y += tete
        for l in _lignes(T):
            yc = y + pas / 2; c = l['cas']
            o.append(f'<text x="{g - 12}" y="{yc + 4:.1f}" text-anchor="end" class="axe-fort">{l["nom"]}</text><text x="{W}" y="{yc + 4:.1f}" text-anchor="end" class="axe">{_eur(l["quittance"])} par mois</text>')
            if 'd1' in c and 'med' in c:
                o.append(f'<line x1="{X(c["d1"]["rav"]):.1f}" x2="{X(c["med"]["rav"]):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" class="b-tige"/>')
            for n in ('d1', 'med', 'moy'):
                if n not in c:
                    continue
                s = c[n]; x = X(s['rav']); hors = '' if s['eligible'] else ' hors'
                titre = (f"{l['nom']}, ménage {CAS[n]} ({_eur(s['revenu'])} par mois) : reste à vivre {f(s['rav'], 0)} € par jour et par unité de consommation"
                         + (f", taux d'effort {f(s['effort'], 0)} %" if s['effort'] is not None else '') + ('' if s['eligible'] else ' ; au-dessus du plafond de ressources'))
                o.append(f'<circle cx="{x:.1f}" cy="{yc:.1f}" r="{4.5 if n == "d1" else 6}" class="b-{"d1" if n == "d1" else "med"}{hors}"><title>{_html.escape(titre)}</title></circle>')
            y += pas
    o.append('</svg>')
    lieu = {'iris': 'du quartier', 'commune': 'de la commune', 'voisinage': 'du voisinage'}[b['revenus']['source']]
    leg = [f'<span><i class="b-l d1"></i>revenu du premier décile {lieu}</span>' if 'd1' in b['cas'] else '', f'<span><i class="b-l med"></i>revenu médian {lieu}</span>'] if 'med' in b['cas'] else [f'<span><i class="b-l med"></i>niveau de vie moyen {lieu}</span>']
    if any(not c['eligible'] for T in types for l in T['lignes'] for c in l['cas'].values()):
        leg.append('<span><i class="b-l hors"></i>au-dessus du plafond de ressources</span>')
    return ''.join(o), '<p class="carte-legende">' + ''.join(leg) + '</p>'


def html(b):
    """La partie « Budget des ménages » de la fiche : le quartier d'abord, le programme ensuite. Chaîne vide si elle n'a pas pu être établie."""
    if not b:
        return ''
    P = references()[0]; T = next(t for t in b['types'] if t['cle'] == REF); soc = [l for l in T['lignes'] if l['k'] != 'marche']; mar = next((l for l in T['lignes'] if l['k'] == 'marche'), None)
    rev = b['revenus']; e = _html.escape; bas = b['cas'][0]; haut = b['cas'][1] if len(b['cas']) > 1 else None        # bas : le ménage le plus modeste que l'on sait situer
    taux = lambda c, long=False: '' if c['effort'] is None else f", pour un taux d'effort de {f(c['effort'], 0)} %" if long else f" ({f(c['effort'], 0)} %)"
    # 1. le quartier : ce qui est mesuré
    if 'med' in b['cas']:
        lieu = {'iris': 'Autour du site' if rev.get('quartiers', 1) > 1 else 'Dans le quartier Insee du site', 'commune': 'Dans la commune'}[rev['source']]
        p1 = f"{lieu}, la moitié des habitants vivent avec moins de <strong>{_eur(rev['med'])}</strong> par mois et par unité de consommation" + (f", un sur dix avec moins de <strong>{_eur(rev['d1'])}</strong>." if rev.get('d1') else '.')
    else:
        lieu = ''; p1 = f"Dans le voisinage, le niveau de vie moyen est de <strong>{_eur(rev['moy'])}</strong> par mois et par unité de consommation (l'Insee ne publie pas la répartition des revenus à cette échelle)."
    occ = b.get('occupation') or {}
    if _ok(occ.get('prive')) and occ['prive'] >= 1:
        p1 += (f" Environ {f(occ['prive'], 0)} % des ménages y sont locataires du parc privé" if lieu == 'Autour du site' else f" Autour du site, environ {f(occ['prive'], 0)} % des ménages sont locataires du parc privé")
        p1 += f" et {f(occ['social'], 0)} % logent dans le parc social." if _ok(occ.get('social')) and occ['social'] >= 1 else '.'
    qui = {'d1': f"À {_eur(rev['d1'])} par unité de consommation" if rev.get('d1') else '', 'med': 'Au revenu médian', 'moy': 'À ce niveau de vie'}
    # 2. ce que le parc privé leur laisse (estimation : le loyer d'annonce, pas le loyer payé)
    p2 = ''
    if mar:
        ou = 'des communes voisines' if mar['maille'] else e(str(b['de_commune']))
        def reste(c, premier):
            if c['rav'] <= 0:
                return 'ne pourrait pas payer ce loyer, qui dépasse son revenu' if premier else 'ce loyer dépasse encore le revenu du ménage'
            return (f"garderait <strong>{f(c['rav'], 0)} € par jour</strong> et par unité de consommation{taux(c, True)}" if premier else f"{f(c['rav'], 0)} €{taux(c)}")
        p2 = (f"<strong>Dans le parc privé.</strong> {qui[bas]}, {T['court']} logé au loyer d'annonce {ou} (<strong>{_eur(mar['quittance'])}</strong> charges comprises pour un {T['logement']}) "
              + reste(mar['cas'][bas], True) + (f" ; au revenu médian, {reste(mar['cas'][haut], False)}." if haut else '.'))
    # 3. ce que le programme changerait
    p3 = (f"<strong>Dans le programme.</strong> Au loyer maximal de zone, le même {T['logement'].split(' de ')[0]} reviendrait à "
          + _liste([f"<strong>{_eur(l['quittance'])}</strong> en {l['nom']}" for l in soc]) + f", charges comprises (dont {_eur(soc[0]['charges'])} de charges, par hypothèse).")
    ok = [l for l in soc if l['cas'][bas]['eligible']]; non = [l['nom'] for l in soc if not l['cas'][bas]['eligible']]
    sujet = f"Le ménage à {_eur(rev['d1'])}" if bas == 'd1' else 'Le ménage au revenu médian' if bas == 'med' else 'Le ménage au niveau de vie moyen'
    unite = ''
    if not mar:                                        # sans paragraphe sur le parc privé, le ménage type n'a pas encore été présenté
        sujet = f"{qui[bas]}, {T['court']}"; unite = ' et par unité de consommation'
    if ok:
        p3 += (f" {sujet} y garderait " + _liste([(f"<strong>{f(l['cas'][bas]['rav'], 0)} € par jour</strong>{unite} en {l['nom']}" + ('' if l['cas'][bas]['effort'] is None else f" (taux d'effort de {f(l['cas'][bas]['effort'], 0)} %)")) if i == 0 else
                                               f"{f(l['cas'][bas]['rav'], 0)} € en {l['nom']}{taux(l['cas'][bas])}" for i, l in enumerate(ok)])
               + (f", et dépasse le plafond de ressources {_liste(['du ' + x for x in non])}" if non else ''))
    else:
        p3 += f" {sujet} dépasse {'le plafond de ressources du ' + non[0] if len(non) == 1 else 'tous les plafonds de ressources du programme'}"
    non_h = [l['nom'] for l in soc if not l['cas'][haut]['eligible']] if haut else []
    p3 += (f" ; au revenu médian, il dépasse {'le plafond de ressources ' + _liste(['du ' + x for x in non_h]) if len(non_h) < len(soc) else 'tous les plafonds de ressources du programme'}." if non_h and non_h != non else '.')
    if mar:
        # sans avantage de prix : d'abord ceux qui atteignent le loyer d'annonce même sans leurs charges (constat solide),
        # puis ceux qui ne l'atteignent qu'avec les charges supposées (constat qui dépend de l'hypothèse, et la fiche le dit)
        nets = [l for l in soc if l['loyer'] >= 0.95 * mar['quittance']]; chers = [l for l in soc if l['quittance'] >= 0.95 * mar['quittance'] and l not in nets]
        if nets:
            p3 += f" <strong>Même sans compter ses charges, {_liste(['le ' + l['nom'] for l in nets])} au plafond {'atteignent' if len(nets) > 1 else 'atteint'} le loyer du parc privé.</strong>"
        if chers:
            verbe = "n'auraient" if len(chers) > 1 else "n'aurait"; sous = _liste([f"{f(100 * (1 - l['loyer'] / mar['quittance']), 0)} %" for l in chers])
            p3 += (f" <strong>Au plafond, {_liste(['le ' + l['nom'] for l in chers])} {verbe} {'pas non plus' if nets else 'pas'} d'avantage de prix sur le parc privé.</strong>"
                   f" Ce constat tient aux charges supposées : sans elles, {'leurs loyers restent' if len(chers) > 1 else 'son loyer reste'} {sous} sous ce loyer d'annonce.")
    svg, legende = _graphique(b)
    # détail replié : le tableau, le repère de taux d'effort, les hypothèses
    noms_cas = {'d1': 'Premier décile', 'med': 'Revenu médian', 'moy': 'Niveau de vie moyen'}
    def case(s):
        return ('—' if s['effort'] is None else 'plus de 100 %' if s['effort'] > 100 else f"{f(s['effort'], 0)} %") + f" · {f(s['rav'], 0)} €<br><small>aide {_eur(s['apl'])}{'' if s['eligible'] else ' · hors plafond'}</small>"
    corps = ''
    for t in b['types']:
        corps += f'<tr class="actuel"><td colspan="{3 + len(b["cas"])}">{t["nom"]}, {t["logement"]} ({f(t["uc"], 1)} unité{"s" if t["uc"] >= 2 else ""} de consommation)</td></tr>'
        for l in _lignes(t):
            corps += (f"<tr><td>{l['nom']}</td><td>{_eur(l['loyer'])}</td><td>{_eur(l['quittance'])}</td>" + ''.join(f"<td>{case(l['cas'][n])}</td>" for n in b['cas']) + '</tr>')
    tete = '<th>Loyer</th><th>Hors charges</th><th>Avec charges</th>' + ''.join(f'<th>{noms_cas[n]}</th>' for n in b['cas'])
    repere = ''
    for l in soc:                                      # cité seulement si le repère concerne des ménages plus aisés que le plus modeste du quartier
        if l['seuil_repere'] is None or (l['seuil_repere'] != 'jamais' and l['seuil_repere'] <= l['cas'][bas]['revenu']):
            continue
        repere += (f" En {l['nom']}, le taux d'effort d'{T['court']} dépasse {b['repere']} % jusqu'au plafond de ressources (un revenu d'environ {_eur(l['plafond_mensuel'])} par mois)." if l['seuil_repere'] == 'jamais' else
                   f" En {l['nom']}, le taux d'effort d'{T['court']} dépasse {b['repere']} % tant que son revenu n'atteint pas {_eur(l['seuil_repere'])} par mois ; le plafond de ressources correspond à un revenu d'environ {_eur(l['plafond_mensuel'])}.")
    zones = f"zone {b['zone_123']}" + (f" et zone {b['zone_abc']} pour le PLS" if _ok(b.get('zone_abc')) and any(l['k'] == 'pls' for l in soc) else '')
    marche_note = (f"<li>Loyer du parc privé : carte des loyers 2025 du ministère chargé du logement, tirée des annonces, charges comprises : {f(mar['m2'], 1)} € par m² pour ce type de logement"
                   + (f" (fourchette de {f(mar['m2_bas'], 1)} à {f(mar['m2_haut'], 1)} €)" if _ok(mar.get('m2_bas')) else '') + (", estimé sur un groupe de communes voisines faute d'annonces en nombre" if mar['maille'] else '')
                   + ". Ce sont des loyers de mise en location, plus élevés que ceux des locataires en place.</li>") if mar else ''
    quartier = ((f"moyenne des {rev['quartiers']} quartiers Insee (IRIS) du voisinage, pondérée par leurs ménages" if rev['quartiers'] > 1 else 'quartier Insee (IRIS) du site')
                + ('' if rev['part'] > 99 else f", qui couvrent {f(rev['part'], 0)} % des ménages du voisinage") if rev['source'] == 'iris' else
                "commune, l'Insee ne publiant pas le détail par quartier ici" if rev['source'] == 'commune' else 'carreaux de 200 m du voisinage, moyenne seulement')
    occ_note = ("<li>Locataires du parc privé : ce qui reste des ménages du voisinage une fois retirés les propriétaires et les logements sociaux (Insee, carreaux de 200 m, 2021) ; "
                "les ménages logés gratuitement y sont donc comptés.</li>") if _ok(occ.get('prive')) and occ['prive'] >= 1 else ''
    return f'''<section id="budget">
  <h2>Budget des ménages</h2>
  <p>{p1}</p>
  {f'<p>{p2}</p>' if p2 else ''}
  <p>{p3}</p>
  <h3>Ce qu'il leur resterait par jour et par unité de consommation, loyer et charges payés</h3>
  <figure class="graphe">{svg}</figure>
  {legende}
  <details><summary>Voir tous les chiffres et les hypothèses</summary>
  <p class="note">Dans chaque case : taux d'effort, reste à vivre par jour et par unité de consommation ; dessous, l'aide au logement par mois.{repere}</p>
  <div class="scroll"><table><thead><tr>{tete}</tr></thead><tbody>{corps}</tbody></table></div>
  <ul class="hypotheses">
    <li>Ce sont des estimations pour des ménages types, pas une mesure : les loyers que paient aujourd'hui les ménages du voisinage ne sont pas publiés. La fiche calcule ce que pèseraient le loyer du parc privé et celui du programme pour un ménage qui a leurs revenus.</li>
    <li>Revenus : revenu disponible de 2021 (prestations et aides au logement comprises, impôts déduits), dernier millésime publié par l'Insee à cette échelle ({quartier}), relevé de {f(100 * (b['coef_prix'] - 1), 1)} % pour suivre les prix jusqu'en 2025. Le premier décile est le revenu sous lequel vit un habitant sur dix.</li>
    {occ_note}
    {marche_note}
    <li>Loyers du programme : loyer maximal de zone ({zones}), coefficient de structure d'une opération de {P['surface_moyenne_operation']} m² par logement en moyenne, sans marge locale ni loyers accessoires. Les loyers réels sont souvent fixés en dessous.</li>
    <li>Charges : {f(b['charges_m2'], 0)} € par m² et par mois, hypothèse reprise de la Banque des Territoires (2026) d'après l'Ancols. À remplacer par les provisions du programme dès qu'elles sont connues.</li>
    <li>Aide au logement : barème en vigueur au 1er octobre 2026 (arrêté du 27 septembre 2019 modifié), zone {b['zone_apl']}, enfants de moins de 14 ans. Elle est calculée sur la part imposable du revenu, estimée d'après la composition moyenne des revenus des ménages de même niveau de vie (Insee) : environ 60 % du revenu sous le premier décile national, 75 % juste au-dessus, près de 100 % autour de la médiane. Une famille qui touche plus de prestations que la moyenne aurait une aide plus élevée, donc un taux d'effort plus bas. La réduction de loyer de solidarité n'est pas comptée (1 à 2 € par mois pour le locataire).</li>
    <li>Taux d'effort : loyer et charges, moins l'aide au logement, rapportés aux ressources hors aide (arrêté du 10 mars 2011). Aucun texte ne fixe de maximum ; {b['repere']} % est un repère courant. Reste à vivre : ce qui reste du revenu après le loyer et les charges, par jour et par unité de consommation (1 pour le premier adulte, 0,5 pour un autre adulte, 0,3 par enfant de moins de 14 ans). Aucun seuil national : chaque bailleur fixe le sien.</li>
    <li>Plafonds de ressources : comparés à la part imposable du revenu, approximation du revenu fiscal de référence.</li>
  </ul>
  </details>
</section>'''


ENTETES = ('Ménage', 'Logement', 'Loyer', 'Loyer hors charges (€ par mois)', 'Loyer et charges (€ par mois)', 'Situation du ménage', 'Revenu disponible (€ par mois)', 'Aide au logement (€ par mois)',
           "Taux d'effort net (%)", 'Reste à vivre (€ par jour et par unité de consommation)', 'Sous le plafond de ressources')


def lignes(b):
    """Pour l'export : une ligne par ménage, loyer et situation, dans l'ordre de ENTETES."""
    if not b:
        return []
    return [(t['nom'], t['logement'], l['nom'], round(l['loyer']), round(l['quittance']), CAS[n], round(l['cas'][n]['revenu']), l['cas'][n]['apl'],
             None if l['cas'][n]['effort'] is None else round(l['cas'][n]['effort'], 1), round(l['cas'][n]['rav'], 1), 'oui' if l['cas'][n]['eligible'] else 'non')
            for t in b['types'] for l in t['lignes'] for n in b['cas']]
