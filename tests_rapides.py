import os
"""Essais du moteur, sans navigateur. Chaque ligne annonce ce qui est attendu et dit si c'est obtenu.

    python tests_rapides.py            # tout, sauf la lecture par Claude
    python tests_rapides.py --lecture  # ajoute trois lectures de description par Claude (quelques secondes chacune)
"""
import sys, time, traceback
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import atlas_fr as A

resultats = []


def verifier(nom, condition, detail=''):
    resultats.append(bool(condition)); print(f"{'OK    ' if condition else 'ÉCHEC '} {nom}{(' — ' + detail) if detail else ''}")


def lisible(h):
    """La fiche met des espaces insécables devant % € : ; ? ! ; les vérifications se lisent avec des espaces ordinaires."""
    return h.replace('\u00a0', ' ')


def scan(adresse, **prog):
    prog = {k: prog.get(k, 0) for k in A.FINANCEMENTS}
    lat, lon, lib, cc = A.geocoder(adresse); r = A.scanner(lat, lon, prog, cc)
    return r, lib, lisible(A.fiche(r, lib))


print('— Sites ordinaires : le scan aboutit, avec fond de carte et exemples')
for adresse, prog in [('Rue Paul Doumer, Les Mureaux', dict(plai=40, plus=80)), ('Boulevard Danielle Casanova, Marseille 14e', dict(plai=60, plus=60)),
                      ('Rue de Lannoy, Roubaix', dict(plus=200)), ('Place de la Mairie, Guéret', dict(plus=25)), ('Avenue Jean Jaurès, Vaulx-en-Velin', dict(plai=5))]:
    t = time.time()
    try:
        r, lib, h = scan(adresse, **prog)
        verifier(adresse, 'data:image/jpeg' in h and (len(r['exemples']) >= 1 or 'le site est atypique' in h) and not r['isole'],
                 f"{time.time() - t:.1f} s, poids {r['poids']:.1f} %, {len(A.alertes(r))} contrôles, {len(r['exemples'])} exemples")
    except Exception as e:
        verifier(adresse, False, f'{type(e).__name__} : {e}'); traceback.print_exc(limit=2)

print('\n— Zone de plafonds de ressources : la bonne zone et les bons montants')
for adresse, zone, plus1, plai1 in [('Rue de Belleville, Paris 20e', 'Paris et communes limitrophes', 26920, 14811), ('Rue de Paris, Montreuil', 'Paris et communes limitrophes', 26920, 14811),
                                    ('Rue de la Paroisse, Versailles', 'Île-de-France hors Paris et communes limitrophes', 26920, 14811),
                                    ('Avenue du Général de Gaulle, Clichy-sous-Bois', 'Île-de-France hors Paris et communes limitrophes', 26920, 14811),
                                    ('Boulevard Danielle Casanova, Marseille 14e', 'Autres régions', 23403, 12870)]:
    try:
        r, lib, h = scan(adresse, plai=10, plus=20, pls=10, pli=5)
        ok = r['zone'] == zone and r['plafonds']['plus'][0] == plus1 and r['plafonds']['plai'][0] == plai1 and A.f(float(plus1), 0) + ' €' in h and A.f(float(plai1), 0) + ' €' in h
        verifier(f'{adresse} → {zone}', ok, f"obtenu : {r['zone']} ({r['commune']}), PLUS 1 personne {r['plafonds']['plus'][0]}, PLAI {r['plafonds']['plai'][0]}")
    except Exception as e:
        verifier(adresse, False, f'{type(e).__name__} : {e}')
r, lib, h = scan('Rue de la Paroisse, Versailles', plus=30, pls=18, pli=10)
verifier('Plafond PLS à Versailles, 4 personnes = 75 309 €', A.f(75309.0, 0) + ' €' in h)
r, lib, h = scan('Rue Paul Doumer, Les Mureaux', plus=30, pli=10)
verifier('Ligne PLI hors zone A bis : fourchette des zones B2 et C à A', A.f(32243.0, 0) + ' € à ' + A.f(43953.0, 0) + ' €' in h)

print('\n— Loyers maximaux 2026 : formule vérifiée sur les exemples de l\'avis des loyers, puis zones et valeurs par commune')
L = A.donnees()['loyers']
cs = A.coefficient_structure(20, 1320); verifier("Exemple 1 de l'avis : 20 logements, 1 320 m² → coefficient 1,0033 et 6,51 €/m² en PLUS zone II", round(cs, 4) == 1.0033 and round(L['plus']['II'] * round(cs, 4), 2) == 6.51, f'{cs:.4f}, {L["plus"]["II"] * cs:.2f} €/m²')
verifier("Exemple 1 sans annexes : 1 200 m² → coefficient 1,0267 et 6,66 €/m²", round(A.coefficient_structure(20, 1200), 4) == 1.0267 and round(L['plus']['II'] * 1.0267, 2) == 6.66)
verifier("Exemple 2 de l'avis : 1 350 m² → coefficient 0,9981 et 6,48 €/m²", round(A.coefficient_structure(20, 1350), 4) == 0.9981 and round(L['plus']['II'] * 0.9981, 2) == 6.48)
verifier('Listes de communes : 30 en zone I bis, 124 en zone A bis', len(L['zone_I_bis']) == 30 and sum(len(v) for v in L['zone_A_bis'].values()) == 124, f"{len(L['zone_I_bis'])} et {sum(len(v) for v in L['zone_A_bis'].values())}")
for adresse, plus, plai, pls in [('Rue de Belleville, Paris 20e', [7.85], [7.00], [15.32]), ('Rue de Paris, Montreuil', [7.85], [7.00], [15.32]),
                                 ('Rue de la Paroisse, Versailles', [7.40], [6.57], [15.32]), ('Rue Paul Doumer, Les Mureaux', [7.40], [6.57], [11.80]),       # zones lues dans les listes du ministère (étape 16)
                                 ('Boulevard Danielle Casanova, Marseille 14e', [6.49], [5.77], [11.80]), ('Ajaccio', [6.40], [5.69], [11.63])]:
    try:
        r, lib, h = scan(adresse, plai=10, plus=20, pls=10)
        v = {k: [x for _, x in r['loyers']['valeurs'][k]] for k in ('plus', 'plai', 'pls')}
        verifier(f'Loyers à {adresse}', v == dict(plus=plus, plai=plai, pls=pls) and A.f(plus[0], 2) + ' €' in h, f"{r['commune']} : PLUS {v['plus']}, PLAI {v['plai']}, PLS {v['pls']}")
    except Exception as e:
        verifier(f'Loyers à {adresse}', False, f'{type(e).__name__} : {e}')
r, lib, h = scan('Rue de Belleville, Paris 20e', plus=20)
verifier('Paris, PLUS, logement de 65 m² utiles : 7,85 × 1,0069 × 65 = 514 € par mois', A.f(514.0, 0) + ' €' in h and round(7.85 * A.coefficient_structure(1, 65) * 65) == 514)
r, lib, h = scan('Rue de la Paroisse, Versailles', plus=10, pli=10)
verifier('Versailles (zone A bis) : plafond PLI unique de 43 953 € pour une personne', r['loyers']['a_bis'] and A.f(43953.0, 0) + ' €' in h and ' à ' + A.f(43953.0, 0) not in h)

print('\n— Copropriétés et logements privés neufs autour du site')
d = A.donnees()
verifier('Registre des copropriétés chargé : plus de 600 000 copropriétés et 12 millions de logements', len(d['copros']) > 600000 and d['copros'].logements.sum() > 12e6, f"{len(d['copros']):,} copropriétés, {d['copros'].logements.sum():,.0f} logements")
verifier('Ventes sur plan chargées : plus de 90 000 ventes de mi-2021 à mi-2026', len(d['ventes']) > 90000 and str(d['ventes'].date.min())[:7] == '2021-07', f"{len(d['ventes']):,} ventes, {d['ventes'].logements.sum():,} logements")
for adresse in ('Rue de Belleville, Paris 20e', 'Rue Paul Doumer, Les Mureaux', 'Place de la Mairie, Guéret'):
    r, lib, h = scan(adresse, plus=30)
    c, p = r['copros'], r['prive_neuf']
    verifier(f'Voisinage de {adresse}', c['nombre'] > 0 and 0 < c['logements'] < 3 * r['menages'] and 'Logements en copropriété' in h and 'Logements privés neufs vendus sur plan' in h and p['logements'] >= p['ventes'] >= 0,
             f"{c['nombre']} copropriétés, {c['logements']:.0f} logements ({c['part_des_menages']:.0f} % des ménages), {c['grandes']} grandes ; {p['logements']} logements neufs vendus sur plan, prix {p['prix_m2'] and round(p['prix_m2'])}")
r = A.scanner(49.53187, 1.75531, dict(plai=0, plus=30, pls=0, pli=0)); h = lisible(A.fiche(r, 'site isolé'))
verifier('Site isolé sans copropriété ni vente : mention explicite, pas de division par zéro', ('aucune copropriété' in h or r['copros']['nombre'] > 0) and ('aucune vente sur plan' in h or r['prive_neuf']['logements'] > 0))

print('\n— Programme mixte : logements sociaux et accession')
r0, lib, h0 = scan('Rue Paul Doumer, Les Mureaux', plai=40, plus=80)
r1, lib, h1 = scan('Rue Paul Doumer, Les Mureaux', plai=40, plus=80, accession=120)
verifier("L'accession ne change pas le poids social ni les alertes sur le poids", r1['logements'] == 120 and abs(r1['poids'] - r0['poids']) < 1e-9 and r1['logements_total'] == 240 and round(r1['part_accession']) == 50)
verifier("L'accession est décrite dans la fiche et dans le contrôle « isolée ou accompagnée »", '120 en accession' in h1 and 'Votre programme prévoit 120 logements en accession' in h1 and 'Autour de votre terrain' in h0,
         f"apport de ménages hors social : {r1['apport_prive']:.1f} %")
a0 = dict((t_, n) for n, t_, _ in A.alertes(r0)); a1 = dict((t_, n) for n, t_, _ in A.alertes(r1))
verifier("Au-dessus de 5 % d'apport privé, le contrôle passe de vigilance à favorable quand l'accompagnement a compté", not (a0.get('Opération isolée ou accompagnée') == 'vigilance' and r1['apport_prive'] >= 5) or a1.get('Opération isolée ou accompagnée') == 'favorable',
         f"sans accession : {a0.get('Opération isolée ou accompagnée')} ; avec : {a1.get('Opération isolée ou accompagnée')}")
try:
    A.scanner(r0['lat'], r0['lon'], dict(plai=0, plus=0, pls=0, pli=0, accession=50)); verifier('Programme sans aucun logement social', False, 'aurait dû être refusé')
except ValueError as e:
    verifier('Programme sans aucun logement social → refus expliqué', 'logement social' in str(e))
j = A.lire_description('150 logements dont 60 en accession et 30 PLS à Trappes')
verifier('Lecture par règles : 150 logements dont 60 en accession et 30 PLS', j['programme'] == dict(plai=0, plus=60, pls=30, pli=0, accession=60), str(j['programme']))
import pandas as pd
ct = pd.read_csv(A.D / 'copro_test.csv'); l = ct[(ct.iloc[:, 0] == '1949-1974') & (ct.exposition == '30 % ou plus')].iloc[0]
verifier('Chiffres du point de vigilance « grandes copropriétés anciennes » conformes au test (étape 13)', round(l['écart de pauvreté 2015→2021'], 1) == 0.3 and round(l['rattrapés par une poche (%)'], 1) == 4.7 and round(l['témoins rattrapés (%)'], 1) == 2.3,
         f"{l['écart de pauvreté 2015→2021']:.2f} pt ; {l['rattrapés par une poche (%)']:.1f} % contre {l['témoins rattrapés (%)']:.1f} %")

print('\n— Terrain isolé : scanné sur un rayon élargi et signalé, ou refusé proprement au-delà de 2 km')
for (lat, lon, commune), rayon in (((44.50375, 4.26469, 'Rosières'), 1000), ((49.53187, 1.75531, 'Saint-Quentin-des-Prés'), 2000)):
    try:
        r = A.scanner(lat, lon, dict(plai=0, plus=30, pls=0, pli=0)); h = lisible(A.fiche(r, commune)); titres = [t for _, t, _ in A.alertes(r)]
        verifier(f'Terrain isolé à {commune} (habité à {rayon // 1000} km)', r['isole'] and r['rayon'] == rayon and titres[0] == 'Site isolé' and 'data:image/jpeg' in h and 'Dans un rayon de ' + A.rayon_txt(r) in h,
                 f"{r['menages_500m']:.0f} ménages dans 500 m, voisinage mesuré sur {A.rayon_txt(r)} ({r['menages']:.0f} ménages), poids {r['poids']:.0f} %")
    except Exception as e:
        verifier(f'Terrain isolé à {commune}', False, f'{type(e).__name__} : {e}'); traceback.print_exc(limit=2)
try:
    A.scanner(44.30, 3.55, dict(plai=0, plus=30, pls=0, pli=0)); verifier('Causse Méjean (aucun habitant à 2 km)', False, 'aurait dû être refusé')
except ValueError as e:
    verifier('Causse Méjean (aucun habitant à 2 km) → refus expliqué', 'trop isolé' in str(e), str(e))

print('\n— Transports autour du site : bus, tramway, métro et gare la plus proche (OpenStreetMap, étape 14)')
if A.donnees().get('transports'):
    for adresse, attendu in [('Boulevard de la Croix-Rousse, Lyon', dict(bus=5, metro=700, gare=1200)), ('Rue de la Paroisse, Versailles', dict(bus=5, gare=700)),
                             ('Boulevard de Strasbourg, Toulon', dict(bus=5, gare=700)), ("Cours de l'Intendance, Bordeaux", dict(bus=3, tram=400)),
                             ('Allée de Gagny, Clichy-sous-Bois', dict(bus=3, tram=300)), ('Avenue Louis Mazet, Gramat', dict(gare=600))]:
        r, lib, h = scan(adresse, plus=40); ds = r['desserte']
        ok = r['arrets_fiables'] and ds['bus'] >= attendu.get('bus', 0) and all(ds.get(m) and ds[m]['distance'] <= dmax and ds[m]['nom'] for m, dmax in attendu.items() if m != 'bus')
        verifier(adresse, ok and ('gare la plus proche' in h or ' et gare' in h), ' ; '.join(f'{a} {b} {c}'.strip() for a, b, c in A.desserte_tuiles(r)))
    verifier('« Desserte » n\'est plus un contrôle : les transports sont décrits, pas notés', all(t != 'Desserte et emploi' for _, t, _ in A.alertes(r)))
else:
    print('       (donnees/arrets_osm.parquet absent : étape 14 non lancée, la fiche garde le décompte du fichier national de 2021)')

print('\n— Cas limites')
try:
    A.geocoder('adresse qui nexiste pas zzzqqq'); verifier('Adresse inconnue', False, 'aurait dû être refusée')
except ValueError as e:
    verifier('Adresse inconnue → refus expliqué', 'introuvable' in str(e))
for adresse, attendu in [('12 rue de la Paix', 'Plusieurs communes'), ('Rue du Bourg zzz, Saint-Flour', 'rue non trouvée'), ('Avenue du Général de Gaulle Clichy', 'ncertaine')]:
    try:
        lat, lon, lib, cc = A.geocoder(adresse); verifier(f'Adresse ambiguë « {adresse} »', attendu in lib, f'obtenu : {lib}')
    except ValueError as e:
        verifier(f'Adresse ambiguë « {adresse} » → refus expliqué', attendu in str(e) or 'Plusieurs' in str(e) or 'ncertaine' in str(e), str(e)[:150])
lat, lon, lib, cc = A.geocoder('Rue Paul Doumer, Les Mureaux'); prog = dict(plai=40, plus=80, pls=0, pli=0)
r = A.scanner(lat, lon, prog, cc, [(48.992, 1.910), (48.992, 1.9125), (48.9905, 1.9125), (48.9905, 1.910)])
verifier('Terrain dessiné : surface et densité', abs(r['surface_ha'] - 3.05) < 0.1 and 35 < r['densite'] < 45, f"{r['surface_ha']:.2f} ha, {r['densite']:.0f} logements/ha")
r2 = A.scanner(48.8049, 2.1301, prog, '78646'); h = lisible(A.comparaison(r, lib, r2, 'Versailles'))
verifier('Comparaison de deux sites', h.count('data:image/jpeg') == 2 and 'présente moins d' in h)
j = A.lire_description("120 logements dont 30 % d'intermédiaire à Trappes")
verifier('Lecture par règles : 120 logements dont 30 % d\'intermédiaire', j['programme'] == dict(plai=0, plus=84, pls=36, pli=0, accession=0) and j['lieu'] == 'Trappes', str(j['programme']))
j = A.lire_description('90 logements dont 23 PLS à Sartrouville')
verifier('Programme incomplet : le reste va en PLUS et c\'est signalé', j['programme']['plus'] == 67 and j['programme']['pls'] == 23 and '67 logements' in j['a_preciser'][0], str(j['programme']))
j = A.lire_description('120 logements dont 30 % d’intermédiaire, allée de Gagny à Clichy-sous-Bois')
verifier("Phrase avec adresse et apostrophe typographique : adresse entière et 30 % d'intermédiaire", j['lieu'] == 'allée de Gagny, Clichy-sous-Bois' and j['programme']['pls'] == 36, str(j['lieu']))
verifier('Texte sans nombre : non compris', A.lire_description('rien du tout')['compris'] is False)

print('\n— Budget des ménages')
import json, budget, export_tableur
P = budget.references()[0]; B = P['apl']
verifier('Aide au logement : l\'exemple chiffré de la brochure du ministère (406 €)', budget.apl(500, 'II', True, 2, 11500, P['apl_2024_controle']) == 406)
aides = [budget.apl(484, 'I', False, 2, x, B) for x in range(0, 60001, 1000)]
verifier('Aide au logement : maximale sous l\'abattement, puis décroissante jusqu\'à zéro', aides[0] == aides[9] == 516 and all(a >= b for a, b in zip(aides, aides[1:])) and aides[-1] == 0, f'{aides[0]} € puis {aides[20]} € à 20 000 € de ressources')
zones = {c: (budget.commune(c).get('zone_123'), budget.commune(c).get('zone_abc')) for c in ('78646', '59512', '09194', '75116', '93066', '69384')}
verifier('Zones de loyer lues dans les listes du ministère', zones == {'78646': ('I', 'A bis'), '59512': ('II', 'B1'), '09194': ('III', 'C'), '75116': ('I bis', 'A bis'), '93066': ('I bis', 'A bis'), '69384': ('II', 'A')}, str(zones))
r, lib, h = scan('Rue de Lannoy, Roubaix', plai=20, plus=40, pls=20); b = r['budget']
verifier('Roubaix : le volet figure dans la fiche, avec son graphique', '<h2>Budget des ménages</h2>' in h and 'locataires du parc privé' in h and h.count('class="b-med') >= 9 and b['revenus']['source'] == 'iris', f"médiane {b['revenus']['med']:.0f} €, premier décile {b['revenus']['d1']:.0f} €")
verifier('Roubaix : un seul loyer par financement (plus de « ou »)', all(len(v) == 1 for v in r['loyers']['valeurs'].values()) and 'zone II pour le PLAI et le PLUS, en zone B1 pour le PLS' in h)
ordre = all(l['cas'][n]['rav'] >= m['cas'][n]['rav'] - 1e-9 for t in b['types'] for l, m in zip(t['lignes'][:2], t['lignes'][1:3]) for n in b['cas'])
compte = all(abs(l['cas'][n]['rav'] - (l['cas'][n]['revenu'] - l['quittance']) / t['uc'] / 30) < 1e-6 and (l['cas'][n]['effort'] is None or abs(l['cas'][n]['effort'] - 100 * (l['quittance'] - l['cas'][n]['apl']) / (l['cas'][n]['revenu'] - l['cas'][n]['apl'])) < 1e-6)
             for t in b['types'] for l in t['lignes'] for n in b['cas'])
verifier('Roubaix : reste à vivre PLAI ≥ PLUS ≥ PLS, et les comptes tombent juste', ordre and compte)
t3 = next(t for t in b['types'] if t['cle'] == 'mono2'); pls = next(l for l in t3['lignes'] if l['k'] == 'pls'); prive = next(l for l in t3['lignes'] if l['k'] == 'marche')
verifier('Roubaix : le PLS au plafond n\'est pas moins cher que le parc privé, et la fiche le dit', pls['quittance'] > prive['quittance'] and 'pas d\'avantage de prix sur le parc privé' in h, f"PLS {pls['quittance']:.0f} €, parc privé {prive['quittance']:.0f} €")
try:
    json.dumps(r, allow_nan=False); propre = True
except ValueError:
    propre = False
feuilles = export_tableur.tableaux(json.loads(json.dumps(r)), lib)
verifier('Roubaix : résultat enregistrable et exporté dans le tableur', propre and len(feuilles['Loyers et reste à vivre'][1]) == 3 * 4 * 2, f"{len(feuilles['Loyers et reste à vivre'][1])} lignes")
r, lib, h = scan('Avenue Victor Hugo, Mirepoix', plai=5, plus=15); b = r['budget']
verifier('Mirepoix : sans détail par quartier, les revenus sont ceux de la commune', b['revenus']['source'] == 'commune' and 'Dans la commune, la moitié des habitants' in h, f"médiane {b['revenus']['med']:.0f} €")
r, lib, h = scan('Rue de la Paroisse, Versailles', plai=10, plus=20, pls=10); t3 = next(t for t in r['budget']['types'] if t['cle'] == 'mono2')
verifier('Versailles : le ménage médian du quartier dépasse les plafonds du PLAI et du PLUS', [l['cas']['med']['eligible'] for l in t3['lignes'][:3]] == [False, False, True] and 'il dépasse le plafond de ressources du PLAI et du PLUS' in h)
r, lib, h = scan('Rue Paul Doumer, Les Mureaux', pli=30)
verifier('Programme sans PLAI, PLUS ni PLS : pas de volet, la fiche reste complète', r['budget'] is None and 'Budget des ménages' not in h and '<section id="programme">' in h and '<section id="methode"' in h)

print('\n— Page d\u2019accueil anglaise')
import re, pandas as pd, traduire_site
n = traduire_site.construire(); en = (traduire_site.SITE / 'relief_en.html').read_text(encoding='utf8')
verifier("La page anglaise se construit à partir de la page française, sans texte français restant", n > 50000 and 'Scan this site' in en and 'Scanner ce terrain' not in en)
verifier("Elle garde tous les blocs de la page française : ouverture, scan, animation, méthode, contact", all(x in en for x in ('id="ov-video"', 'id="e-adresse"', 'id="cine"', 'id="demo-video"', 'id="etude"', 'contact@relief.city')))
verifier("Ses deux films montrent l'outil en anglais, et les fichiers existent", all(('photos/' + x) in en and os.path.exists('site_relief/photos/' + x) for x in ('ouverture-nuit-en.mp4', 'ouverture-nuit-en.jpg', 'demo-outil-en.mp4', 'demo-outil-en.jpg')) and 'photos/demo-outil.mp4' not in en)

print('\n— Outil et fiche en anglais')
import atlas_en as E, traduire_outil
page_en = traduire_outil.page_en((A.ICI / 'interface_page.html').read_text(encoding='utf8'))
verifier("La page de l'outil se traduit entièrement : chaque texte de la table est trouvé, il ne reste que l'exemple de phrase en français", 'Scan the site' in page_en and "langue:'en'" in page_en and set(traduire_outil.restes(page_en)) <= {'intermédiaire', 'à'}, str(traduire_outil.restes(page_en)))
francais = re.compile(r"\b(?:ménages?|logements?|voisinage|quartiers?|témoins|pauvreté|hausse|loyers?|opérations?|agglomération|secteur de concentration|bas revenus)\b", re.I)
for adresse, prog in [('Rue Paul Doumer, Les Mureaux', dict(plai=30, plus=60, pli=30)), ('Avenue Jean Jaurès, Argenteuil', dict(plai=30, plus=60, pls=30, accession=20)), ('Place de la République, Gramat', dict(plus=12))]:
    prog = {k: prog.get(k, 0) for k in A.FINANCEMENTS}; lat, lon, lib, cc = A.geocoder(adresse); r = A.scanner(lat, lon, prog, cc); h = E.fiche(r, lib)
    texte = re.sub(r'<(style|script)\b.*?</\1>', ' ', h, flags=re.S); texte = re.sub(r'<[^>]+>', ' ', texte); restes = sorted(set(m.lower() for m in francais.findall(texte)))
    fr_al, en_al = A.alertes(r), E.alertes(r)
    verifier(f"{adresse} : la fiche anglaise ne garde aucun mot français courant", not restes and 'Site scan' in h, str(restes))
    verifier(f"{adresse} : mêmes contrôles et mêmes niveaux que la fiche française", [n for n, _, _ in fr_al] == [n for n, _, _ in en_al] and len(en_al) >= 5, ', '.join(f'{n} {t}' for n, t, _ in en_al))
verifier("Les erreurs courantes sont rendues en anglais", traduire_outil.erreur_en('Adresse introuvable : xyz').startswith('Address not found: xyz') and traduire_outil.erreur_en('Placez le site sur la carte ou saisissez une adresse.').startswith('Place the site'))
verifier("Les noms d'indicateurs des jumeaux ont tous leur traduction", set(E.NOMS_FR) == set(A.NOMS_INDICATEURS.values()) and E.jumeaux([{'differe': ['transports']}])[0]['differe'] == ['transport'])

print('\n— Quartiers jumeaux sur la carte de l\u2019outil')
import json
r, lib, h = scan('Rue Paul Doumer, Les Mureaux', plai=30, plus=60, pli=30); J = r['jumeaux']; niv = lambda k: sum(o['niveau'] == k for o in J)
verifier("La fiche donne le recul réel après livraison et présente les 20 plus proches comme un groupe élargi", re.search(r'soit [2-5] ans après la livraison', h) is not None and 'Groupe élargi' in h and f"{r['proches']['jumelles']} de ces 20" in h)
verifier("Aucun jumeau ne s'écarte du site de plus de 1,5 écart type sur un indicateur", J and all(o['ecart_max'] <= A.SEUIL_JUMEAU for o in J) and len(J) <= 40, f"{len(J)} jumeaux sur 40 candidats")
verifier("Le scan renvoie les opérations les plus ressemblantes, avec les mêmes décomptes que la fiche", len(J) == r['vivier']['n'] and niv('alerte') == r['vivier']['mal'] and niv('favorable') == r['vivier']['bien'],
         f"{len(J)} jumeaux : {niv('alerte')} en forte hausse, {niv('vigilance')} en hausse modérée, {niv('favorable')} en évolution meilleure")
verifier("Chaque jumeau est placé en France métropolitaine, et la liste passe telle quelle au navigateur", all(41 < o['lat'] < 51.5 and -5.5 < o['lon'] < 9.8 for o in J) and bool(json.dumps(J, allow_nan=False)))
verifier("Les exemples racontés dans la fiche sont repérés par leur rue", sorted(o['lieu'] for o in J if o['lieu']) == sorted(x['lieu'] for x in r['exemples']), ' ; '.join(o['lieu'] for o in J if o['lieu']))
page = (A.ICI / 'interface_page.html').read_text(encoding='utf8'); serveur = (A.ICI / 'interface.py').read_text(encoding='utf8')
verifier("La page de l'outil porte les couches et la carte de sélection des jumeaux, et le serveur les envoie pour le scan comme pour l'essai",
         all(x in page for x in ("id:'jx-points'", "id:'jx-zone-fond'", 'id="jumeaux"', 'id="voir-jumeaux"')) and serveur.count('jumeaux=') == 2)

if '--lecture' in sys.argv:
    import lecture_ia
    print('\n— Lecture par Claude (abonnement)')
    for texte, attendu in [("Environ 90 logements à Sartrouville, avenue Maurice Berteaux, dont un quart en PLS, livraison fin 2028.", dict(plai=0, plus=67, pls=23, pli=0, accession=0)),
                           ("40 PLAI, 60 PLUS et 20 PLS situés avenue de la Division Leclerc, Trappes", dict(plai=40, plus=60, pls=20, pli=0, accession=0)),
                           ("Un programme de 150 logements près de la gare de Trappes : un tiers en très social, 20 logements intermédiaires PLI, le reste en PLUS.", dict(plai=50, plus=80, pls=0, pli=20, accession=0))]:
        t = time.time(); j, pourquoi, voie = lecture_ia.lire(texte)
        verifier(texte[:60] + '…', j is not None and j['programme'] == attendu and bool(j['lieu']), f"{time.time() - t:.1f} s, {voie or pourquoi}, {j['programme'] if j else ''}, lieu : {j['lieu'] if j else ''}")

print(f'\n{sum(resultats)} / {len(resultats)} vérifications réussies')
sys.exit(0 if all(resultats) else 1)
