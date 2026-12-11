"""The diagnostic in English: same scan, same figures, same layout as atlas_fr.fiche, with every sentence written in English.

Only the wording lives here. The data (dictionary r) comes from atlas_fr.scanner and is not touched.
Used by interface.py when the visitor's language is English.
"""
import html, math, re, time, unicodedata
import atlas_fr as A
import budget as BU
from cartes import carte


def f(v, d=1, signe=False):
    """English number: decimal point, comma for thousands, true minus sign."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return '—'
    if round(v, d) == 0:
        v = 0.0; signe = False
    s = f'{v:+,.{d}f}' if signe else f'{v:,.{d}f}'
    return s.replace('-', '−')


def pts(v, d=1, signe=True):
    return f"{f(v, d, signe)} point{'' if abs(round(float(v), d)) == 1 else 's'}"


def eur(v):
    return '€' + f(float(v), 0)


def km(m):
    return f"{f(m, 0)} m" if m < 1000 else f"{f(m / 1000, 1 if m < 10000 else 0)} km"


def rayon(r):
    return '500 m' if r.get('rayon', 500) == 500 else f"{r['rayon'] // 1000} km"


def maj(s):
    return s[:1].upper() + s[1:]


def liste(m):
    m = [x for x in m if x]
    return ' and '.join((', '.join(m[:-1]), m[-1])) if len(m) > 1 else ''.join(m)


def ref(r, forme='in'):
    """The comparison area: the urban area, a named commuting zone, or municipalities outside any commuting zone."""
    if r.get('hors_attraction'):
        return {'in': 'in municipalities outside any commuting zone', 'than': 'those municipalities', 'than_long': 'the average of municipalities outside any commuting zone', 'of': 'of municipalities outside any commuting zone',
                'nom': 'municipalities outside commuting zones', 'court': 'Outside zones', 'base100': 'comparison area = 100'}[forme]
    if r.get('aire'):
        a = f"the {r['aire']} commuting zone"
        return {'in': f'in {a}', 'than': 'that zone', 'than_long': a, 'of': f'of {a}', 'nom': a[4:], 'court': maj(a[4:]) if len(a) <= 24 else 'Its zone', 'base100': f'{a[4:]} = 100'}[forme]
    return {'in': 'in the urban area', 'than': 'its urban area', 'than_long': 'its urban area', 'of': 'of the urban area', 'nom': 'urban area', 'court': 'Urban area', 'base100': 'urban area = 100'}[forme]


MODES = {'metro': 'metro station', 'tram': 'tram stop', 'funi': 'funicular station'}
EQUIPEMENTS = {'commerces': 'shops', 'services': 'services', 'santé': 'health', 'enseignement': 'education', 'sport et culture': 'sport and culture'}
INDICATEURS = {'pauvrete_15': 'low-income households', 'ecart_agglo_15': 'income gap with the urban area', 'niveau_vie_relatif_15': 'standard of living', 'social_15': 'social housing',
               'collectif_15': 'share of flats', 'proprietaires_15': 'share of owners', 'seuls_15': 'people living alone', 'familles_nombreuses_15': 'large families',
               'monoparentaux_15': 'single-parent families', 'jeunes_15': 'under-18s', 'ages_15': 'over-65s', 'l_menages': 'number of households around', 'l_agglo': 'size of the urban area',
               'l_poche': 'distance to the poverty cluster', 'copro_anciennes': 'large older condominiums', 'l_arrets': 'transport', 'l_vie': 'shops and services', 'l_emplois': 'jobs within reach'}
NOMS_FR = {v: INDICATEURS[k] for k, v in A.NOMS_INDICATEURS.items()}          # French name of an indicator → English name


ZONES = {'Paris et communes limitrophes': 'Paris and adjacent municipalities', 'Île-de-France hors Paris et communes limitrophes': 'Île-de-France outside Paris and adjacent municipalities', 'Autres régions': 'Other regions'}


def libelle_en(lib):
    """The label of a site as the geocoder wrote it, with its French remarks put into English."""
    return str(lib).replace('rue non trouvée : centre de la commune', 'street not found: centre of the municipality').replace('point choisi sur la carte', 'point chosen on the map')


def equipements(r):
    return {EQUIPEMENTS.get(k, k): v for k, v in r['equipements'].items()}


def arrets_txt(r):
    return str(r['arrets_500m']) if r.get('arrets_fiables', True) else 'n/a'


def desserte_tuiles(r):
    ds = r.get('desserte'); fiable = r.get('arrets_fiables', True)
    if not ds:
        return [(arrets_txt(r), 'transport stop' if r['arrets_500m'] == 1 and fiable else 'transport stops', 'within 500 m, as of 2021' if fiable else 'local network missing from the national file')]
    t = [(str(ds['bus']), 'bus or coach stop' if ds['bus'] == 1 else 'bus or coach stops', 'within 500 m') if fiable or ds['bus'] else ('n/a', 'bus or coach stops', 'local network missing from the files')]
    g = ds.get('gare'); cle = lambda s: re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()).strip()
    meme = [m for m in MODES if ds.get(m) and g and cle(g['nom']) and cle(g['nom']) == cle(ds[m]['nom']) and abs(g['distance'] - ds[m]['distance']) <= 150]
    t += [(km(ds[m]['distance']), MODES[m] + (' and railway station' if m in meme else ''), html.escape(ds[m]['nom']) or 'the nearest') for m in MODES if ds.get(m)]
    if g and not meme:
        t.append((km(g['distance']), 'nearest railway station', html.escape(g['nom'])))
    return t


def alertes(r):
    """The checks: (level, title, text). Same rules as atlas_fr.alertes."""
    out = []; e = html.escape; net, net_moy = A.net, A.net_moy
    if r.get('isole'):
        out.append(('alerte', 'Isolated site', f"Only <strong>{f(r['menages_500m'], 0)} households</strong> live within 500 m of the site. The surroundings were therefore measured over a radius of {rayon(r)}, "
                    "and the programme will weigh far more on its immediate surroundings than the figures below suggest. The reference programmes all had at least 100 households "
                    "within 500 m: none really resembles an isolated plot. This is the pattern of new districts built apart, where transport and services at delivery become decisive."))
    # Neighbourhood trend
    pente, pente_ag = r['pauvrete_21'] - r['pauvrete_15'], r['agglo_pauvrete_21'] - r['agglo_pauvrete_15']
    niveau = f"<strong>{f(r['pauvrete_21'])}% low-income households</strong> in the surroundings, against {f(r['agglo_pauvrete_21'])}% {ref(r)}"
    six = f"{pts(pente)} in six years, against {pts(pente_ag)}"
    if r['pauvrete_21'] >= 20:
        repere = f"neighbourhoods at this level gained {pts(r['reperes']['pente_pauvre'])} of poverty in six years with no programme at all, against {pts(r['reperes']['pente_autre'])} elsewhere: about twice as fast."
        if pente - pente_ag > 0.5:
            txt = f"{niveau}. This neighbourhood is already getting poorer faster than {ref(r, 'than')} ({six}). On average, {repere}"
        else:
            rythme = f"Over six years, this neighbourhood did better than {ref(r, 'than')}" if pente - pente_ag < -0.5 else f"For now, this neighbourhood keeps pace with {ref(r, 'than')}"
            txt = f"{niveau}. {rythme} ({six}). But on average, {repere}"
        out.append(('alerte', 'Neighbourhood trend', txt))
    elif pente - pente_ag > 1.5:
        out.append(('vigilance', 'Neighbourhood trend', f"{niveau}. That share is rising faster here: {six}."))
    else:
        out.append(('favorable', 'Neighbourhood trend', f"{f(r['pauvrete_21'])}% low-income households ({f(r['agglo_pauvrete_21'])}% {ref(r)}); {six}."))
    # Poverty cluster
    p, dp = r['poche'], r['dist_poche']
    qui = f"{e(str(p['commune']))}, {f(p['menages'], 0)} households, {f(p['taux'], 0)}% of them low-income"
    if dp <= 300:
        dpo = r.get('dans_poche') or {}; suite = ''
        if dpo.get('n', 0) >= 30:
            suite = (f" Among the {f(float(dpo['n']), 0)} programmes delivered in this situation, the cluster was still there six years later in <strong>{f(dpo['reste'], 0)}% of cases</strong>; "
                     + ("poverty in the surroundings did not rise faster there than in control places" if dpo['ecart'] <= 0.2 else "and poverty in the surroundings rose faster there than in control places") + f" ({pts(dpo['ecart'])}).")
        out.append(('alerte', 'Poverty cluster', f"The site is inside a poverty cluster, or touching it (<strong>{km(dp)}</strong>; {qui})." + suite))
    elif dp <= 1000:
        out.append(('alerte' if r['poids'] >= 2 else 'vigilance', 'Poverty cluster',
                    f"The nearest poverty cluster is <strong>{km(dp)}</strong> away ({qui}). Among programmes delivered at this distance from such a cluster, <strong>{f(r['taux_poche_1km'], 0)}%</strong> were inside one six years later, "
                    f"against {f(r['reperes']['temoins_rattrapes_1km'], 0)}% for places with no programme at the same distance: most of the risk comes from this proximity."
                    + (" Your programme weighs little in the surroundings: it adds little to that risk." if r['poids'] < 2 else "")))
    else:
        out.append(('favorable', 'Poverty cluster', f"The nearest one is {km(dp)} away ({e(str(p['commune']))})."))
    # Weight of the programme
    b, w = r['bande'], r['poids']
    base = f"{f(float(r['logements']), 0)} social home{'s' if r['logements'] > 1 else ''}, that is <strong>{f(w)}% of households</strong> within {rayon(r)}"
    if w > 5:
        txt = base + (f". Across {f(float(b['n']), 0)} programmes of comparable weight, poverty in the surroundings moved by {pts(b['ecart'])} against control places in six years, "
                      f"and the gap exceeded 3 points in <strong>{f(b['forte_hausse'], 0)}% of cases</strong>.")
        if r.get('long'):
            l = r['long']; txt += f" Over eleven years ({f(float(l['n']), 0)} programmes from 2011-2014), the concentration of modest households rose by {pts(l['d1021'], 0)} of index against controls, {f(l['d1521'], 0, True)} of it after delivery."
        out.append(('alerte' if w > 10 else 'vigilance', 'Weight of the programme', txt))
    else:
        out.append(('favorable', 'Weight of the programme', base + f": at this weight, poverty in the surroundings moved by {pts(b['ecart'])} against control places, and the gap " + (f"exceeded 3 points in {f(b['forte_hausse'], 0)}% of cases." if round(b['forte_hausse']) >= 1 else "never exceeded 3 points.")))
    # Mix of the programme
    if r['sans_inter'] and r['avec_inter']:
        s0, s1 = r['sans_inter']['forte_hausse'], r['avec_inter']['forte_hausse']; pi = r['part_inter']; compte = net(s0, r['sans_inter']['n'], s1, r['avec_inter']['n'])
        part = "No intermediate housing" if pi == 0 else f"{f(pi, 0)}% intermediate housing"; parmi = " among the social homes" if r.get('accession') else ""
        aise = r['pauvrete_21'] <= r['agglo_pauvrete_21'] - 2 and w <= 5
        if pi < 15 and compte and aise:
            out.append(('favorable', 'Mix of the programme', f"{part}{parmi}. At this weight, sharp rises were more frequent without intermediate housing ({f(s0, 0)}% against {f(s1, 0)}%); "
                        f"but in a neighbourhood clearly better off than {ref(r, 'than_long')}, housing low-income households is the intended effect."))
        elif pi < 15 and compte:
            out.append(('vigilance', 'Mix of the programme', f"<strong>{part}</strong>{parmi or ' in the programme'}. At comparable weight, the gap with control places exceeded 3 points in {f(s0, 0)}% of programmes "
                        f"with no intermediate housing, against {f(s1, 0)}% of those with at least 30%."))
        elif compte:
            out.append(('favorable', 'Mix of the programme', f"{part}{parmi}, " + ("above the" if pi >= 30 else "close to the") + f" 30% from which sharp rises become rarer ({f(s1, 0)}% of programmes, against {f(s0, 0)}% with none)."))
        else:
            out.append(('favorable', 'Mix of the programme', f"{part}{parmi}; at this weight, its presence made no clear difference ({f(s0, 0)}% sharp rises without, {f(s1, 0)}% with at least 30%)."))
    # Stand-alone or accompanied
    if r['seule'] and r['accompagnee']:
        a, c = r['seule'], r['accompagnee']; ou = 'In low-income neighbourhoods like this one' if r['contexte_fragile'] else 'At comparable weight'
        pn = r['prive_neuf']; hors = r['menages'] * (1 - (r['profil'].get('social_15') or 0) / 100); part_neuf = 100 * pn['logements'] / hors if hors > 0 else 0.0
        if net_moy(a, c):
            n = pn['logements']
            autour = (f" Around your site, {n} new private home{'s have' if n > 1 else ' has'} been sold off-plan since mid-2021, about {f(part_neuf)}% of households outside social housing: "
                      + ("the area is being built up." if part_neuf >= 5 else "too few to speak of an area being built up.")) if n else " Around your site, no new private home has been sold off-plan since mid-2021: the programme would arrive alone."
            vous = (f" Your programme includes {r['accession']} homes for sale, adding {f(r['apport_prive'])}% of households outside social housing to the surroundings"
                    + (": with what is selling around, the 5% threshold is reached." if r['apport_prive'] + part_neuf >= 5 else ": the 5% threshold is not reached.")
                    + " The measure is based on what was built around past programmes, not on mixed programmes: this is a transposition.") if r.get('accession') else ''
            out.append(('favorable' if r.get('apport_prive', 0) + part_neuf >= 5 else 'vigilance', 'Stand-alone or accompanied',
                        f"{ou}, programmes delivered alone saw poverty move by {pts(a['ecart'])} against controls, compared with <strong>{pts(c['ecart'])}</strong> when households outside social housing "
                        f"grew by at least 5% within 500 m.{autour}{vous}"))
        else:
            out.append(('favorable', 'Stand-alone or accompanied', f"{ou}, private construction around made no difference to what followed ({pts(a['ecart'])} for programmes delivered alone, {pts(c['ecart'])} for the others)."))
    # Large older condominiums
    pga = r['copros'].get('part_grandes_anciennes', 0)
    if pga >= 30:
        out.append(('vigilance', 'Large older condominiums', f"Large condominiums from 1949-1974 (100 homes or more) house about <strong>{f(min(pga, 100), 0)}% of households</strong> in the surroundings. "
                    "With no social programme at all, places in this situation saw poverty rise 0.3 points more than places of the same profile in six years, and were absorbed by a poverty cluster "
                    "in 4.7% of cases against 2.3%. The effect is modest; the register does not say whether these condominiums are in difficulty."))
    return out


def exemples_html(r):
    e = html.escape; p = r['profil']; blocs = []
    for sens, titre in (('défavorable', 'Where it got worse'), ('favorable', 'Where it went well')):
        cartes = []
        for x in [x for x in r['exemples'] if x['sens'] == sens]:
            t = x['trajectoire']
            poche = ('A poverty cluster reached the site.' if x['poche_arrive'] else
                     f"The nearest poverty cluster went from {f(x['dist_poche_15'], 0)} m to {f(x['dist_poche_21'], 0)} m away." if abs(x['dist_poche_21'] - x['dist_poche_15']) > 150 else '')
            autour = (f"Around it, households outside social housing grew by {f(x['d_prive'], 0)}%: the programme was part of an area being built up." if x['d_prive'] >= 5 else
                      f"Around it, households outside social housing changed by {f(x['d_prive'], 0, True)}%: the programme arrived alone.")
            diff = []
            if abs(x['part_inter'] - r['part_inter']) >= 15:
                diff.append(f"{f(x['part_inter'], 0)}% intermediate housing (yours: {f(r['part_inter'], 0)}%)")
            if abs(x['poids'] - r['poids']) / r['poids'] > 0.4:
                diff.append(f"a programme weighing {f(x['poids'])}% of households (yours: {f(r['poids'])}%)")
            if abs(x['social'] - p['social_15']) >= 15:
                diff.append(f"{f(x['social'], 0)}% social housing in the surroundings (yours: {f(p['social_15'], 0)}%)")
            if (x['dist_poche_15'] <= 300) != (r['dist_poche'] <= 300):
                diff.append("a site inside a poverty cluster" if x['dist_poche_15'] <= 300 else "a site outside any poverty cluster")
            cartes.append(f'''<article class="exemple {"mal" if sens == "défavorable" else "bien"}">
  <h4>{e(x['lieu'])}</h4>
  <p class="ex-sous">{e(x['departement'])} · {x['logements']} social homes delivered in {x['annee']}</p>
  <dl class="ex-compare">
    <div><dt>Low-income households before</dt><dd>{f(t[0])}% <span>yours: {f(r['pauvrete_21'])}%</span></dd></div>
    <div><dt>Social housing before</dt><dd>{f(x['social'])}% <span>yours: {f(p['social_15'])}%</span></dd></div>
    <div><dt>Nearest poverty cluster</dt><dd>{f(x['dist_poche_15'], 0)} m <span>yours: {f(r['dist_poche'], 0)} m</span></dd></div>
    <div><dt>Standard of living ({ref(r, 'base100')})</dt><dd>{f(x['niveau_vie'], 0)} <span>yours: {f(p['niveau_vie_relatif_15'], 0)}</span></dd></div>
  </dl>
  <p><strong>From 2015 to 2021, that is {2021 - x['annee']} years after delivery.</strong> Poverty in the surroundings went from {f(t[0])}% to {f(t[3])}% ({f(t[0])} → {f(t[1])} → {f(t[2])} → {f(t[3])}), that is <strong>{pts(x['ecart'])}</strong> against control places with no programme. The outer ring moved by {pts(x['entourage'])} and the number of households by {f(x['menages'], 0, True)}%. {poche}</p>
  <p>{autour}</p>
  {f'<p class="note">What differed from your project: {"; ".join(diff)}.</p>' if diff else ''}
</article>''')
        if cartes:
            blocs.append(f'<div class="ex-groupe"><h3 class="ex-titre">{titre}</h3>{"".join(cartes)}</div>')
    v = r['vivier']
    if not blocs:                   # atypical site: say so rather than tell the story of programmes that do not resemble it
        return (f"<p>No programme already delivered resembles your site on every one of the {v.get('indicateurs', 18)} indicators compared"
                + (f" and had a clearly worse or better trend than the control places (there are {v['n']})" if v['n'] else '')
                + ": the site is atypical, and no example is told here. The trends in this diagnostic rest on programmes further from your situation; read them with caution.</p>")
    return f'''<p>Among the {v['n']} programmes whose surroundings and programme resembled yours on every one of the {v.get('indicateurs', 18)} indicators compared, {v['mal']} were followed by a sharp rise in poverty (more than 3 points above control places) and {v['bien']} by a better trend than the controls. {'Here is the only one telling enough to be described' if len(r['exemples']) == 1 else 'Here are some examples'}.</p>
  <div class="exemples">{"".join(blocs)}</div>'''


def programme_html(r):
    pr = r['programme']; pl = r['plafonds']; lignes = loyers_l = ''; S = A.SURFACE_EXEMPLE
    noms = {'plai': 'PLAI (very social)', 'plus': 'PLUS (social)', 'pls': 'PLS (intermediate)', 'pli': 'PLI (intermediate housing)'}
    cs = A.coefficient_structure(1, S)
    for k, nom in noms.items():
        if pr.get(k, 0) == 0:
            continue
        if k == 'pli':
            bas, haut = pl['pli']; cases = [eur(bas[i]) if bas[i] == haut[i] else f'{eur(bas[i])} to {eur(haut[i])}' for i in (0, 1, 3)]
            loyers_l += f'<tr><td>{nom}</td><td>not set by the rent notice</td><td>—</td><td>—</td></tr>'
        else:
            cases = [eur(pl[k][i]) for i in (0, 1, 3)]; v = r['loyers']['valeurs'][k]
            zones = ' or '.join(f"€{f(x, 2)} ({z})" for z, x in v)
            mensuel = ' to '.join(eur(n) for n in sorted({round(x * cs * S) for _, x in v}))
            marge = 'up to +15% by local scale' if k in ('plai', 'plus') else 'none'
            loyers_l += f'<tr><td>{nom}</td><td>{zones}</td><td>{mensuel}</td><td>{marge}</td></tr>'
        lignes += f'<tr><td>{nom}</td><td>{pr[k]}</td><td>{cases[0]}</td><td>{cases[1]}</td><td>{cases[2]}</td></tr>'
    dens = f" on {f(r['surface_ha'], 2)} ha, that is {f(r['logements_total'] / r['surface_ha'], 0)} homes per hectare" if r.get('surface_ha') else ''
    pn = r['prive_neuf']; marche = f"; new private homes sold for around {eur(pn['prix_m2'])} per m² in the surroundings" if pn.get('prix_m2') else ''
    acces = f" and {r['accession']} for sale, with no income or rent ceiling{marche}" if r.get('accession') else ''
    v = r['ville']; sens = 'towards more concentration' if v['d_dissimilarite'] > 0 else 'towards less concentration'
    certaines = [z for z, ok in (('I bis', r['loyers']['i_bis']), ('A bis', r['loyers']['a_bis'])) if ok]
    zonage = (f"The municipality is in zone {' and '.join(certaines)}." if certaines else '') + (
        '' if len(certaines) == 2 else " Where several values are given, the municipality's classification in the other zones is not included: the applicable value needs confirming.")
    if r['loyers'].get('zone_123') and r['loyers'].get('zone_abc'):
        zonage = f"The municipality is in zone {r['loyers']['zone_123']} for PLAI and PLUS, and zone {r['loyers']['zone_abc']} for PLS (lists of the French housing ministry)."
    note_pli = (" For PLI, ceiling of zone A bis (2025 amounts, awaiting update)." if r['loyers']['a_bis'] else
                " For PLI, the range runs from zones B2 and C to zone A (2025 amounts, awaiting update).") if pr.get('pli', 0) else ''
    seul = not r.get('agglo') or r.get('hors_attraction')
    volet = "Income ceilings and maximum rents" if seul else "Income ceilings, maximum rents and effect at the scale of the urban area"
    echelle = '' if seul else f'''<p><strong>At the scale of the urban area.</strong> Assuming the same share of low-income households among those moving into the social homes (homes for sale are not counted), the programme moves the urban area's dissimilarity index by {f(v['d_dissimilarite'], 4, True)} point (it stands at {f(v['dissimilarite'])}) and the isolation index by {f(v['d_isolement'], 4, True)} point: a tiny effect on its own, {sens}. The host block has {f(v['ilot_pauvrete'])}% low-income households, the urban area {f(v['agglo_pauvrete'])}%.</p>'''
    return f'''<section id="programme">
  <h2>Programme</h2>
  <p>In programmes of comparable weight, the programme's own blocks had <strong>{f(r['bande']['pauvrete_programme'])}% low-income households</strong> two to three years after delivery, against {f(r['pauvrete_21'])}% in your surroundings today.{f" The plot drawn covers {f(r['surface_ha'], 2)} ha, that is {f(r['logements_total'] / r['surface_ha'], 0)} homes per hectare." if r.get('surface_ha') else ''}</p>
  <details><summary>{volet}</summary>
  <p>{f(float(r['logements_total']), 0)} homes{dens}, of which {f(float(r['logements']), 0)} social{acces}. Municipality: {html.escape(str(r.get('commune') or ''))}. Income-ceiling zone: {ZONES.get(r['zone'], r['zone'])}.</p>
  <div class="scroll"><table>
    <thead><tr><th>Funding</th><th>Homes</th><th>Maximum reference taxable income, 1 person</th><th>2 people</th><th>4 people</th></tr></thead><tbody>{lignes}</tbody></table></div>
  <div class="scroll"><table>
    <thead><tr><th>Funding</th><th>Maximum zone rent, per m² of usable area per month</th><th>For a home of {S} m² usable area</th><th>Possible local margin</th></tr></thead><tbody>{loyers_l}</tbody></table></div>
  <p class="note">{zonage} The example applies the structure coefficient of a {S} m² home ({f(cs, 4)}), excluding local margin, service charges and ancillary rents. These values are ceilings, which the notice asks not to apply automatically.</p>
  {echelle}
  <p class="note">Income ceilings applicable on 1 January 2026 (order of 29 July 1987 as amended by the order of 19 December 2025), to be compared with the 2024 reference taxable income; read on anil.org and actionlogement.fr.{note_pli} Maximum rents: 2026 rent notice of the French housing ministry, annexes 1, 6, 10 and 11, for agreements signed in 2026.</p>
  </details>
</section>'''


def copros_txt(r):
    c = r['copros']
    if c['nombre'] == 0:
        return 'no registered condominium within this radius'
    t = f"{f(float(c['nombre']), 0)} registered condominiums"
    if c['grandes']:
        t += f", {c['grandes']} of them with 100 homes or more (" + ', '.join(f"{html.escape(g['nom'])}: {g['logements']}" for g in c['plus_grandes']) + ')'
    t += f"; {f(100 * c['logements_1949_1974'] / c['logements'], 0)}% of homes in buildings from 1949-1974"
    if c['logements_en_qpv']:
        t += f"; {f(100 * c['logements_en_qpv'] / c['logements'], 0)}% in a priority neighbourhood"
    return t


def prive_txt(r):
    p = r['prive_neuf']; periode = f"from {p['debut'][5:]}/{p['debut'][:4]} to {p['fin'][5:]}/{p['fin'][:4]}"
    if p['logements'] == 0:
        return f"no off-plan sale recorded {periode}"
    prix = f"; median price {eur(p['prix_m2'])} per m² over {p['ventes_avec_prix']} sales" if p['prix_m2'] else '; too few sales for a median price'
    return f"{periode}{prix}"


def graphique_trajectoire(r):
    ans = (15, 17, 19, 21); site = [r[f'pauvrete_{a}'] for a in ans]; agg = [r[f'agglo_pauvrete_{a}'] for a in ans]
    if any(v is None or v != v for v in site + agg):
        return ''
    W, H, g, d, h, b = 640, 250, 44, 150, 18, 30; haut = max(5, 5 * math.ceil(max(site + agg) * 1.15 / 5))
    X = lambda i: g + i * (W - g - d) / 3; Y = lambda v: h + (H - h - b) * (1 - v / haut)
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Share of low-income households from 2015 to 2021: surroundings from {f(site[0])} to {f(site[-1])}%, {ref(r, "nom")} from {f(agg[0])} to {f(agg[-1])}%">']
    for t in range(0, haut + 1, 5 if haut <= 30 else 10):
        o.append(f'<line x1="{g}" x2="{W - d}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" class="grille"/><text x="{g - 8}" y="{Y(t) + 4:.1f}" text-anchor="end" class="axe">{t}%</text>')
    for i, a in enumerate(ans):
        o.append(f'<text x="{X(i):.1f}" y="{H - 8}" text-anchor="middle" class="axe">20{a}</text>')
    for vals, cl in ((agg, 'l-agglo'), (site, 'l-site')):
        o.append(f'<polyline points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals))}" class="ligne {cl}"/>')
        o += [f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4.5" class="pt {cl}"><title>20{ans[i]}: {f(v)}%</title></circle>' for i, v in enumerate(vals)]
    ys, ya = Y(site[-1]), Y(agg[-1])
    if abs(ys - ya) < 30:
        ys, ya = (ys - 15, ya + 15) if ys < ya else (ys + 15, ya - 15)
    o.append(f'<text x="{W - d + 12}" y="{ys - 2:.1f}" class="val">Surroundings</text><text x="{W - d + 12}" y="{ys + 13:.1f}" class="val">{f(site[-1])}%</text>'
             f'<text x="{W - d + 12}" y="{ya - 2:.1f}" class="axe-fort">{ref(r, "court")}</text><text x="{W - d + 12}" y="{ya + 13:.1f}" class="axe-fort">{f(agg[-1])}%</text></svg>')
    return ''.join(o)


def graphique_profil(r):
    p = r['profil']; rep = r['agglo_pauvrete_21']
    lignes = [('Low-income households', r['pauvrete_21'], rep), ('Households in social housing', p['social_15'], None), ('Owners', p['proprietaires_15'], None),
              ('Single-parent families', p['monoparentaux_15'], None), ('People living alone', p['seuls_15'], None), ('Under-18s (share of residents)', p['jeunes_15'], None)]
    o = ['<div class="barres-h">']
    for nom, v, repere in lignes:
        if v is None or v != v:
            continue
        marque = f'<i class="repere" style="left:{min(repere, 100):.1f}%" title="{maj(ref(r, "nom"))}: {f(repere)}%"></i>' if repere is not None and repere == repere else ''
        o.append(f'<div class="bh"><span>{nom}</span><div class="piste"><i class="plein" style="width:{min(v, 100):.1f}%"></i>{marque}</div><b>{f(v)}%</b></div>')
    o.append(f'</div><p class="note">The vertical mark on the first bar shows the level {ref(r, "of")}.</p>')
    return ''.join(o)


def tuiles_voisinage(r):
    E = equipements(r); eq = ', '.join(f'{v} {k}' for k, v in E.items())
    t = [(f(r['menages'], 0), 'households', f"{f(r['habitants'], 0)} residents"), (str(sum(E.values())), 'shops and services', eq),
         *desserte_tuiles(r), (f(r['emplois_5km'], 0), 'jobs', f"within 5 km; {f(r['emplois_10km'], 0)} within 10 km"),
         (f(r['copros']['logements'], 0), 'homes in condominiums', copros_txt(r)), (str(r['prive_neuf']['logements']), 'new private homes sold off-plan', prive_txt(r))]
    return '<div class="tuiles">' + ''.join(f'<div class="tuile"><b>{a}</b><span>{b}</span><small>{c}</small></div>' for a, b, c in t) + '</div>'


def graphique_precedents(r):
    ops = sorted(r['precedents'], key=lambda o: -o['ecart_d_pauvrete'])
    if not ops:
        return ''
    W, g, d, pas, haut_t = 640, 200, 24, 24, 34; H = haut_t + pas * len(ops) + 8
    borne = max(10, 10 * math.ceil(max(max(o['pauvrete_15'], o['pauvrete_21']) for o in ops) * 1.05 / 10)); X = lambda v: g + (W - g - d) * v / borne
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="For each of the {len(ops)} most similar programmes, share of low-income households in the surroundings in 2015 and in 2021">']
    for t in range(0, borne + 1, 10):
        o.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{haut_t - 8}" y2="{H - 4}" class="grille"/><text x="{X(t):.1f}" y="{haut_t - 14}" text-anchor="middle" class="axe">{t}%</text>')
    for i, op in enumerate(ops):
        y = haut_t + pas * i + pas / 2; a, b = X(op['pauvrete_15']), X(op['pauvrete_21']); cl = 'monte' if op['ecart_d_pauvrete'] > 3 else 'calme'
        nom = html.escape(str(op['commune'])); nom = nom if len(nom) <= 22 else nom[:21] + '…'
        o.append(f'<text x="{g - 12}" y="{y + 4:.1f}" text-anchor="end" class="axe-fort">{nom} <tspan class="axe">{op["annee"]}</tspan></text>'
                 f'<line x1="{a:.1f}" x2="{b:.1f}" y1="{y:.1f}" y2="{y:.1f}" class="tige {cl}"/><circle cx="{a:.1f}" cy="{y:.1f}" r="4.5" class="avant {cl}"/>'
                 f'<circle cx="{b:.1f}" cy="{y:.1f}" r="5.5" class="apres {cl}"><title>{nom}: {f(op["pauvrete_15"])}% in 2015, {f(op["pauvrete_21"])}% in 2021; {pts(op["ecart_d_pauvrete"])} against controls</title></circle>')
    o.append('</svg>')
    return ''.join(o) + ('<p class="carte-legende"><span><i class="rond vide"></i>2015</span><span><i class="rond"></i>2021</span>'
                         '<span><i class="rond rouge"></i>rise of more than 3 points against control places</span></p>')


MOIS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')


def couverture(doc, titre, chapo):
    t = time.localtime(); quand = f"{t.tm_mday} {MOIS[t.tm_mon - 1]} {t.tm_year}"
    return f'''<header class="couv"><div class="couv-in">
  <p class="entete"><span class="marque">{A.SIGNE}Relief</span><span class="doc">{doc} · {quand}</span></p>
  <div class="couv-txt"><h1>{titre}</h1><p class="chapo">{chapo}</p></div>
</div></header>'''


# ————— household budget —————

MENAGES = {'seul': ('Single person', 'a single person', 'two-room flat of 45 m²'), 'mono2': ('Single parent, two children', 'a single parent with two children', 'three-room flat of 65 m²'),
           'couple2': ('Couple, two children', 'a couple with two children', 'four-room flat of 80 m²')}
CAS = {'d1': 'at the first decile', 'med': 'at the median income', 'moy': 'at the average standard of living'}


def nl(l):
    return 'Private market' if l['k'] == 'marche' else l['nom']


def commune_nue(b):
    """Name of the municipality without the French article glued by the scan (« de Trappes », « d'Auch », « du Havre », « des Mureaux »)."""
    n = str(b['de_commune'])
    for a, s in (('du ', 'Le '), ('des ', 'Les '), ("d'", ''), ('d’', ''), ('de ', '')):
        if n.startswith(a):
            return s + n[len(a):]
    return n


def budget_graphique(b):
    types = b['types']; W, g, d, pas, tete = 640, 104, 118, 24, 34
    vals = [c['rav'] for T in types for l in T['lignes'] for c in l['cas'].values()]
    haut = max(20, 10 * math.ceil(max(vals) * 1.08 / 10)); X = lambda v: g + (W - g - d) * max(0, min(v, haut)) / haut
    H = 30 + sum(tete + pas * len(T['lignes']) for T in types) + 6; y = 30
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Left to live on per day and per consumption unit, by household and rent: the detail is in the table that follows">']
    gradu = range(0, haut + 1, 10 if haut <= 70 else 20)
    o += [f'<text x="{X(t):.1f}" y="14" text-anchor="middle" class="axe">€{t}</text>' for t in gradu]
    for T in types:
        nom, _, logt = MENAGES[T['cle']]
        o += [f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{y + tete - 2}" y2="{y + tete + pas * len(T["lignes"]) + 2}" class="grille"/>' for t in gradu]
        o.append(f'<text x="0" y="{y + 22}" class="val">{nom}</text><text x="{W}" y="{y + 22}" text-anchor="end" class="axe">{logt}, rent and charges</text>'); y += tete
        for l in BU._lignes(T):
            yc = y + pas / 2; c = l['cas']
            o.append(f'<text x="{g - 12}" y="{yc + 4:.1f}" text-anchor="end" class="axe-fort">{nl(l)}</text><text x="{W}" y="{yc + 4:.1f}" text-anchor="end" class="axe">{eur(l["quittance"])} per month</text>')
            if 'd1' in c and 'med' in c:
                o.append(f'<line x1="{X(c["d1"]["rav"]):.1f}" x2="{X(c["med"]["rav"]):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" class="b-tige"/>')
            for n in ('d1', 'med', 'moy'):
                if n not in c:
                    continue
                s = c[n]; x = X(s['rav']); hors = '' if s['eligible'] else ' hors'
                titre = (f"{nl(l)}, household {CAS[n]} ({eur(s['revenu'])} per month): €{f(s['rav'], 0)} left per day and per consumption unit"
                         + (f", rent-to-income ratio {f(s['effort'], 0)}%" if s['effort'] is not None else '') + ('' if s['eligible'] else '; above the income ceiling'))
                o.append(f'<circle cx="{x:.1f}" cy="{yc:.1f}" r="{4.5 if n == "d1" else 6}" class="b-{"d1" if n == "d1" else "med"}{hors}"><title>{html.escape(titre)}</title></circle>')
            y += pas
    o.append('</svg>')
    lieu = {'iris': 'in the neighbourhood', 'commune': 'in the municipality', 'voisinage': 'in the surroundings'}[b['revenus']['source']]
    leg = [f'<span><i class="b-l d1"></i>first-decile income {lieu}</span>' if 'd1' in b['cas'] else '', f'<span><i class="b-l med"></i>median income {lieu}</span>'] if 'med' in b['cas'] else [f'<span><i class="b-l med"></i>average standard of living {lieu}</span>']
    if any(not c['eligible'] for T in types for l in T['lignes'] for c in l['cas'].values()):
        leg.append('<span><i class="b-l hors"></i>above the income ceiling</span>')
    return ''.join(o), '<p class="carte-legende">' + ''.join(leg) + '</p>'


def budget_html(b):
    """The “Household budget” part. Same reasoning as budget.html."""
    if not b:
        return ''
    _ok = BU._ok; P = BU.references()[0]; T = next(t for t in b['types'] if t['cle'] == BU.REF); soc = [l for l in T['lignes'] if l['k'] != 'marche']; mar = next((l for l in T['lignes'] if l['k'] == 'marche'), None)
    _, court, logt = MENAGES[T['cle']]; logt_court = logt.split(' of ')[0]
    rev = b['revenus']; e = html.escape; bas = b['cas'][0]; haut = b['cas'][1] if len(b['cas']) > 1 else None
    taux = lambda c, long=False: '' if c['effort'] is None else f", a rent-to-income ratio of {f(c['effort'], 0)}%" if long else f" ({f(c['effort'], 0)}%)"
    if 'med' in b['cas']:
        autour = rev['source'] == 'iris' and rev.get('quartiers', 1) > 1
        lieu = {'iris': 'Around the site' if autour else "In the site's statistical neighbourhood", 'commune': 'In the municipality'}[rev['source']]
        p1 = f"{lieu}, half of residents live on less than <strong>{eur(rev['med'])}</strong> per month and per consumption unit" + (f", one in ten on less than <strong>{eur(rev['d1'])}</strong>." if rev.get('d1') else '.')
    else:
        autour = False; p1 = f"In the surroundings, the average standard of living is <strong>{eur(rev['moy'])}</strong> per month and per consumption unit (Insee does not publish the income distribution at this scale)."
    occ = b.get('occupation') or {}
    if _ok(occ.get('prive')) and occ['prive'] >= 1:
        p1 += (f" About {f(occ['prive'], 0)}% of households there rent privately" if autour else f" Around the site, about {f(occ['prive'], 0)}% of households rent privately")
        p1 += f" and {f(occ['social'], 0)}% live in social housing." if _ok(occ.get('social')) and occ['social'] >= 1 else '.'
    qui = {'d1': f"On {eur(rev['d1'])} per consumption unit" if rev.get('d1') else '', 'med': 'On the median income', 'moy': 'At this standard of living'}
    p2 = ''
    if mar:
        ou = 'in neighbouring municipalities' if mar['maille'] else 'in ' + e(commune_nue(b))

        def reste(c, premier):
            if c['rav'] <= 0:
                return 'could not pay this rent, which exceeds their income' if premier else "this rent still exceeds the household's income"
            return (f"would keep <strong>€{f(c['rav'], 0)} per day</strong> and per consumption unit{taux(c, True)}" if premier else f"€{f(c['rav'], 0)}{taux(c)}")
        p2 = (f"<strong>In the private market.</strong> {qui[bas]}, {court} housed at the advertised rent {ou} (<strong>{eur(mar['quittance'])}</strong> including charges for a {logt}) "
              + reste(mar['cas'][bas], True) + (f"; on the median income, {reste(mar['cas'][haut], False)}." if haut else '.'))
    p3 = (f"<strong>In the programme.</strong> At the maximum zone rent, the same {logt_court} would cost "
          + liste([f"<strong>{eur(l['quittance'])}</strong> in {l['nom']}" for l in soc]) + f", charges included ({eur(soc[0]['charges'])} of charges, by assumption).")
    ok = [l for l in soc if l['cas'][bas]['eligible']]; non = [l['nom'] for l in soc if not l['cas'][bas]['eligible']]
    sujet = f"The household on {eur(rev['d1'])}" if bas == 'd1' else 'The household on the median income' if bas == 'med' else 'The household at the average standard of living'
    unite = ''
    if not mar:
        sujet = f"{qui[bas]}, {court}"; unite = ' and per consumption unit'
    if ok:
        p3 += (f" {sujet} would keep " + liste([(f"<strong>€{f(l['cas'][bas]['rav'], 0)} per day</strong>{unite} in {l['nom']}" + ('' if l['cas'][bas]['effort'] is None else f" (rent-to-income ratio of {f(l['cas'][bas]['effort'], 0)}%)")) if i == 0 else
                                               f"€{f(l['cas'][bas]['rav'], 0)} in {l['nom']}{taux(l['cas'][bas])}" for i, l in enumerate(ok)])
               + (f", and is above the income ceiling for {liste(non)}" if non else ''))
    else:
        p3 += f" {sujet} is above {'the income ceiling for ' + non[0] if len(non) == 1 else 'every income ceiling of the programme'}"
    non_h = [l['nom'] for l in soc if not l['cas'][haut]['eligible']] if haut else []
    p3 += (f"; on the median income, it is above {'the income ceiling for ' + liste(non_h) if len(non_h) < len(soc) else 'every income ceiling of the programme'}." if non_h and non_h != non else '.')
    if mar:
        nets = [l for l in soc if l['loyer'] >= 0.95 * mar['quittance']]; chers = [l for l in soc if l['quittance'] >= 0.95 * mar['quittance'] and l not in nets]
        if nets:
            p3 += f" <strong>Even before charges, {liste([l['nom'] for l in nets])} at the ceiling reach{'' if len(nets) > 1 else 'es'} the private-market rent.</strong>"
        if chers:
            sous = liste([f"{f(100 * (1 - l['loyer'] / mar['quittance']), 0)}%" for l in chers])
            p3 += (f" <strong>At the ceiling, {liste([l['nom'] for l in chers])} would {'not offer a price advantage either' if nets else 'offer no price advantage'} over the private market.</strong>"
                   f" This finding depends on the assumed charges: without them, {'their rents stay' if len(chers) > 1 else 'its rent stays'} {sous} below this advertised rent.")
    svg, legende = budget_graphique(b)
    noms_cas = {'d1': 'First decile', 'med': 'Median income', 'moy': 'Average standard of living'}

    def case(s):
        return ('—' if s['effort'] is None else 'over 100%' if s['effort'] > 100 else f"{f(s['effort'], 0)}%") + f" · €{f(s['rav'], 0)}<br><small>benefit {eur(s['apl'])}{'' if s['eligible'] else ' · above ceiling'}</small>"
    corps = ''
    for t in b['types']:
        nom, _, lg = MENAGES[t['cle']]
        corps += f'<tr class="actuel"><td colspan="{3 + len(b["cas"])}">{nom}, {lg} ({f(t["uc"], 1)} consumption unit{"s" if t["uc"] != 1 else ""})</td></tr>'
        for l in BU._lignes(t):
            corps += (f"<tr><td>{nl(l)}</td><td>{eur(l['loyer'])}</td><td>{eur(l['quittance'])}</td>" + ''.join(f"<td>{case(l['cas'][n])}</td>" for n in b['cas']) + '</tr>')
    tete = '<th>Rent</th><th>Before charges</th><th>With charges</th>' + ''.join(f'<th>{noms_cas[n]}</th>' for n in b['cas'])
    repere = ''
    for l in soc:
        if l['seuil_repere'] is None or (l['seuil_repere'] != 'jamais' and l['seuil_repere'] <= l['cas'][bas]['revenu']):
            continue
        repere += (f" In {l['nom']}, the rent-to-income ratio of {court} exceeds {b['repere']}% all the way to the income ceiling (an income of about {eur(l['plafond_mensuel'])} per month)." if l['seuil_repere'] == 'jamais' else
                   f" In {l['nom']}, the rent-to-income ratio of {court} exceeds {b['repere']}% until their income reaches {eur(l['seuil_repere'])} per month; the income ceiling corresponds to an income of about {eur(l['plafond_mensuel'])}.")
    zones = f"zone {b['zone_123']}" + (f" and zone {b['zone_abc']} for PLS" if _ok(b.get('zone_abc')) and any(l['k'] == 'pls' for l in soc) else '')
    marche_note = (f"<li>Private-market rent: 2025 rent map of the French housing ministry, drawn from listings, charges included: €{f(mar['m2'], 1)} per m² for this type of home"
                   + (f" (range €{f(mar['m2_bas'], 1)} to €{f(mar['m2_haut'], 1)})" if _ok(mar.get('m2_bas')) else '') + (", estimated over a group of neighbouring municipalities for lack of enough listings" if mar['maille'] else '')
                   + ". These are rents for new lettings, higher than those paid by sitting tenants.</li>") if mar else ''
    quartier = ((f"average of the {rev['quartiers']} statistical neighbourhoods (IRIS) of the surroundings, weighted by their households" if rev['quartiers'] > 1 else "the site's statistical neighbourhood (IRIS)")
                + ('' if rev['part'] > 99 else f", which cover {f(rev['part'], 0)}% of households in the surroundings") if rev['source'] == 'iris' else
                "municipality, as Insee does not publish neighbourhood detail here" if rev['source'] == 'commune' else '200-metre cells of the surroundings, average only')
    occ_note = ("<li>Private renters: what remains of households in the surroundings once owners and social homes are removed (Insee, 200-metre cells, 2021); "
                "households housed free of charge are therefore counted here.</li>") if _ok(occ.get('prive')) and occ['prive'] >= 1 else ''
    return f'''<section id="budget">
  <h2>Household budget</h2>
  <p>{p1}</p>
  {f'<p>{p2}</p>' if p2 else ''}
  <p>{p3}</p>
  <h3>What they would have left per day and per consumption unit, once rent and charges are paid</h3>
  <figure class="graphe">{svg}</figure>
  {legende}
  <details><summary>See all figures and assumptions</summary>
  <p class="note">In each cell: rent-to-income ratio, amount left per day and per consumption unit; below, the monthly housing benefit.{repere}</p>
  <div class="scroll"><table><thead><tr>{tete}</tr></thead><tbody>{corps}</tbody></table></div>
  <ul class="hypotheses">
    <li>These are estimates for typical households, not a measurement: the rents that households in the surroundings pay today are not published. The diagnostic works out what the private-market rent and the programme's rent would weigh for a household with their income.</li>
    <li>Incomes: 2021 disposable income (benefits and housing benefit included, taxes deducted), the latest year published by Insee at this scale ({quartier}), raised by {f(100 * (b['coef_prix'] - 1), 1)}% to follow prices to 2025. The first decile is the income below which one resident in ten lives.</li>
    {occ_note}
    {marche_note}
    <li>Programme rents: maximum zone rent ({zones}), structure coefficient of a programme averaging {P['surface_moyenne_operation']} m² per home, with no local margin or ancillary rents. Actual rents are often set lower.</li>
    <li>Charges: €{f(b['charges_m2'], 0)} per m² per month, an assumption taken from Banque des Territoires (2026) after Ancols. To be replaced by the programme's own provisions once known.</li>
    <li>Housing benefit: scale in force on 1 October 2026 (order of 27 September 2019 as amended), zone {b['zone_apl']}, children under 14. It is computed on the taxable share of income, estimated from the average income composition of households at the same standard of living (Insee): about 60% of income below the national first decile, 75% just above, close to 100% around the median. A family receiving more benefits than average would get a higher housing benefit, hence a lower ratio. The solidarity rent reduction is not counted (€1 to €2 per month for the tenant).</li>
    <li>Rent-to-income ratio: rent and charges, minus housing benefit, divided by resources excluding that benefit (order of 10 March 2011). No text sets a maximum; {b['repere']}% is a common benchmark. Left to live on: what remains of income after rent and charges, per day and per consumption unit (1 for the first adult, 0.5 for another adult, 0.3 per child under 14). There is no national threshold: each landlord sets its own.</li>
    <li>Income ceilings: compared with the taxable share of income, an approximation of the reference taxable income.</li>
  </ul>
  </details>
</section>'''


def fiche(r, libelle):
    e = html.escape; al = alertes(r); pr = r['proches']; p = r['profil']; E = equipements(r); lib = libelle_en(libelle)
    noms = {'alerte': 'Alert', 'vigilance': 'Watch', 'favorable': 'No alert'}
    al_h = ''.join(f'<div class="alerte-l {n}"><span class="niv">{noms[n]}<small>{t}</small></span><p>{x}</p></div>' for n, t, x in al if n != 'favorable')
    calmes = [(t, x) for n, t, x in al if n == 'favorable']
    if calmes:
        al_h += '<div class="alerte-l favorable"><span class="niv">No alert</span><ul class="calmes">' + ''.join(f'<li><strong>{t}.</strong> {x}</li>' for t, x in calmes) + '</ul></div>'
    lignes = ''.join(f'<tr><td>{e(str(o["commune"]))}</td><td>{o["annee"]}</td><td>{o["logements"]}</td><td>{f(o["poids"])}%</td><td>{f(o["pauvrete_15"])} → {f(o["pauvrete_21"])}%</td>'
                     f'<td class="{"haut" if o["ecart_d_pauvrete"] > 3 else ""}">{f(o["ecart_d_pauvrete"], 1, True)}</td><td>{f(o["entourage"], 1, True)}</td><td>{f(o["d_menages"], 0, True)}%</td></tr>' for o in r['precedents'])
    eq = ' · '.join(f'{v} {k}' for k, v in E.items()); ag = r['agglo'] or {}
    n_al = sum(n == 'alerte' for n, _, _ in al); n_vi = sum(n == 'vigilance' for n, _, _ in al)
    mix = ', '.join(f"{f(float(v), 0)} {'for sale' if k == 'accession' else k.upper()}" for k, v in r['programme'].items() if v)
    compte = ' and '.join(x for x in (f"{n_al} alert{'s' if n_al > 1 else ''}" if n_al else '', f"{n_vi} point{'s' if n_vi > 1 else ''} to watch" if n_vi else '') if x)
    bilan = f"{compte} out of {len(al)} checks." if compte else f"None of the {len(al)} checks flags a risk."
    bilan = bilan[0].upper() + bilan[1:]
    note_agglo = f'''<p class="note">Urban area: {f(ag.get('menages_21'), 0)} households; dissimilarity index of low-income households {f(ag.get('dissimilarite_15'))} in 2015 and {f(ag.get('dissimilarite_21'))} in 2021; share of low-income households living in a poverty cluster {f(ag.get('part_pauvres_en_poche_15'))}% then {f(ag.get('part_pauvres_en_poche_21'))}%.</p>''' if ag and not r.get('hors_attraction') else ''
    mc = r.get('menages_commune')
    apport = ("<p><strong>What the programmes brought.</strong> In municipalities of 300 to 20,000 households, those that received programmes gained 11.7% of households in six years against 4.5% elsewhere, "
              "and in ten years 1.7 more types of service than similar municipalities, mostly health and shops.</p>") if mc is None or 300 <= mc <= 20000 else ''
    puce_hors = ("<li>“Municipalities outside any commuting zone”: those that depend on no city for jobs (Insee zoning, 2020). "
                 "With no urban area, the surroundings are compared with them.</li>") if r.get('hors_attraction') else ''
    if r.get('aire'):
        puce_hors = f"<li>“{maj(ref(r, 'nom'))}”: the city and the municipalities from which a large share of workers commute to it (Insee commuting zones, 2020).</li>"
    traj = graphique_trajectoire(r)
    plan = carte(r).replace('Carte de chaleur de la part de ménages à bas revenus en 2021 autour du site', 'Heat map of the share of low-income households in 2021 around the site')
    diagnostic = f'''<section id="diagnostic">
  <h2>Diagnostic</h2>
  <div class="alertes">{al_h}</div>
</section>'''
    precedents = f'''<section id="precedents">
  <h2>Precedents</h2>
  {exemples_html(r)}
  <h3>Wider group: the 20 nearest programmes, twins or not</h3>
  <p class="note">These averages cover a wider group than the twins: {pr['jumelles']} of these 20 programmes meet the resemblance threshold on every indicator{', the others differ on at least one' if pr['jumelles'] < 20 else ''}. Delivered from 2016 to 2019, they are observed two to five years after delivery.</p>
  <p>Their surroundings went from {f(pr['avant'])}% to {f(pr['apres'])}% low-income households between 2015 and 2021, that is {pts(pr['ecart'])} against control places with no programme. The outer ring (500 m to 1 km) moved by {pts(pr['entourage'])} against controls, and clearly improved in {f(pr['ameliore'], 0)}% of cases. The number of households changed by {f(pr['menages'], 0, True)}%.</p>
  <figure class="graphe">{graphique_precedents(r)}</figure>
  <details><summary>See all figures</summary>
  <div class="scroll"><table>
    <thead><tr><th>Municipality</th><th>Delivery</th><th>Homes</th><th>Weight</th><th>Poverty in the surroundings 2015 → 2021</th><th>Gap vs controls</th><th>Outer ring vs controls</th><th>Households</th></tr></thead>
    <tbody>{lignes}</tbody></table></div>
  </details>
  {apport}
</section>'''
    quartier = f'''<section id="quartier">
  <h2>Neighbourhood</h2>
  <h3>Where low-income households live</h3>
  <p>The colour shows where low-income households are most present, within {f(r['demi'] / 1000)} km: the redder, the higher their share. The circle marks the {rayon(r)} around the site; the dark red line outlines a poverty cluster. Base map © OpenStreetMap contributors.</p>
  <figure>{plan}</figure>
  <p class="carte-legende">Share of households below the poverty line: <span>10%</span><i class="rampe"></i><span>40% and over</span><span><i class="trait-poche"></i>poverty cluster</span></p>
  {f'<h3>Their share since 2015</h3><figure class="graphe">{traj}</figure>' if traj else ''}
  <h3>Who lives in the surroundings</h3>
  {graphique_profil(r)}
  <h3>What is there</h3>
  {tuiles_voisinage(r)}
  <details><summary>See all figures</summary>
  <div class="scroll"><table>
    <thead><tr><th>Within {rayon(r)}</th><th>Value</th><th>Benchmark</th></tr></thead><tbody>
    <tr><td>Households</td><td>{f(r['menages'], 0)}</td><td>{f(r['habitants'], 0)} residents</td></tr>
    <tr><td>Low-income households</td><td>{f(r['pauvrete_21'])}%</td><td>{f(r['agglo_pauvrete_21'])}% {ref(r)}; {f(r['pauvrete_couronne_21'])}% in the next ring (up to {r['rayon'] * 2 // 1000} km)</td></tr>
    <tr><td>Poverty trajectory</td><td>{f(r['pauvrete_15'])} → {f(r['pauvrete_17'])} → {f(r['pauvrete_19'])} → {f(r['pauvrete_21'])}%</td><td>2015, 2017, 2019, 2021</td></tr>
    <tr><td>Standard of living</td><td>{f(p['niveau_vie_relatif_15'], 0)}</td><td>100 = average {ref(r, 'of')}</td></tr>
    <tr><td>Households in social housing</td><td>{f(p['social_15'])}%</td><td></td></tr>
    <tr><td>Owners</td><td>{f(p['proprietaires_15'])}%</td><td></td></tr>
    <tr><td>Single-parent families</td><td>{f(p['monoparentaux_15'])}%</td><td>of households</td></tr>
    <tr><td>People living alone</td><td>{f(p['seuls_15'])}%</td><td>of households</td></tr>
    <tr><td>Under-18s</td><td>{f(p['jeunes_15'])}%</td><td>of residents</td></tr>
    <tr><td>Shops and services</td><td>{sum(E.values())}</td><td>{eq}</td></tr>
    <tr><td>Homes in condominiums</td><td>{f(r['copros']['logements'], 0)}</td><td>{copros_txt(r)}</td></tr>
    <tr><td>New private homes sold off-plan</td><td>{r['prive_neuf']['logements']}</td><td>{prive_txt(r)}</td></tr>
    {''.join(f'<tr><td>{maj(b)}</td><td>{a}</td><td>{c}</td></tr>' for a, b, c in desserte_tuiles(r))}
    <tr><td>Jobs</td><td>{f(r['emplois_5km'], 0)}</td><td>within 5 km; {f(r['emplois_10km'], 0)} within 10 km</td></tr>
    </tbody></table></div>
  </details>
  {note_agglo}
</section>'''
    methode = f'''<section id="methode" class="limites">
  <h2>Method and limits</h2>
  <p>A rise in poverty in the surroundings after delivery is partly mechanical: the households housed have modest incomes. The alerts concern what comes on top of that.</p>
  <details><summary>Definitions, sources and limits of the measure</summary>
  <ul>
    <li>Poverty in the surroundings is followed from 2015 to 2021. As the programmes were delivered from 2016 to 2019, the hindsight after delivery is two to five years; it is given for each example. It is eleven years for relative concentration (2010 incomes were measured differently, so they are compared by their position within the urban area).</li>
    <li>The profile of residents and housing of past programmes is that of 2015, before delivery. Stops, amenities and jobs are measured on recent files (2021 to 2025), not at delivery date: they enter the choice of twins as lasting features of the site.</li>
    <li>Tested on held-out urban areas (1,026 programmes with their outcome hidden), the choice of precedents shown here spots sharp rises about as well as the weight of the programme alone (AUC 0.70 against 0.72, within noise). Precedents serve to show comparable cases and to place the site; they do not predict better than the weight.</li>
    <li>Condominiums come from the national register: it describes their size, period and location, but publishes neither unpaid charges nor safety orders. Nothing here tells which ones are fragile.</li>
    <li>Off-plan sales come from deeds recorded by the tax administration since mid-2021. They undercount private construction: a block sale or a programme not yet sold does not appear as a new home.</li>
    <li>Transport and jobs describe the site; they are not among the checks. At equal weight, starting poverty and urban-area size, sharp rises were slightly less frequent near a tram, metro or railway station (about 2 points fewer, at the limit of what the measure can tell apart); the number of bus stops made no difference. Stops come from OpenStreetMap (November 2026), completed by the 2021 national file; both directions of a stop count as one, distances are as the crow flies and nothing is said about frequencies. Jobs are those of municipalities within 10 km, with no travel time.</li>
    {puce_hors}
    <li>“Low-income households” means households below the poverty line, that is with a standard of living under 60% of the median (Insee definition).</li>
    <li>A poverty cluster here means adjacent blocks each with at least 30% low-income households, totalling at least 400 households.</li>
    <li>PLAI, PLUS, PLS and PLI are the French funding categories of social and intermediate housing, from the lowest rents (PLAI) to intermediate housing (PLI).</li>
  </ul>
  <p class="note">Sources: Insee (gridded Filosofi 2010 to 2021, census, 2025 facilities database), SDES (2021 register of social rental homes), DGFiP (property transaction records), ANAH (national condominium register), OpenStreetMap and transport.data.gouv.fr (stops and stations), French housing ministry (rent zones, 2025 rent map), Légifrance (housing-benefit scale), IGN Géoplateforme. Scan computed in {f(r['secondes'])} s.</p>
  </details>
</section>'''
    parties = [('diagnostic', 'Diagnostic', diagnostic), ('precedents', 'Precedents', precedents), ('quartier', 'Neighbourhood', quartier),
               ('budget', 'Household budget', budget_html(r.get('budget'))), ('programme', 'Programme', programme_html(r)), ('methode', 'Method and limits', methode)]
    parties = [x for x in parties if x[2]]
    sommaire = '<nav class="sommaire" aria-label="Parts of the diagnostic"><ul>' + ''.join(f'<li><a href="#{i}"{" class=ici" if n == 0 else ""}>{t}</a></li>' for n, (i, t, _) in enumerate(parties)) + '</ul></nav>'
    chapo = f"Programme studied: {f(float(r['logements_total']), 0)} home{'s' if r['logements_total'] > 1 else ''} ({mix}). <strong>{bilan}</strong>"
    return f'''<title>Relief · {e(lib)}</title>
<meta name="claude:viewport-fit-sides" content="cover">
{A.POLICES}
<style>{(A.ICI / 'fiche.css').read_text(encoding='utf8')}</style>
{couverture('Site scan', e(lib), chapo)}
<div class="page">
{sommaire}
<main>
{chr(10).join(x[2] for x in parties)}
</main>
</div>
{A.SCRIPT_SOMMAIRE}'''


def jumeaux(J):
    """The twin neighbourhoods sent to the map, with indicator names in English."""
    return [{**o, 'differe': [NOMS_FR.get(n, n) for n in o.get('differe', [])]} for o in J]
