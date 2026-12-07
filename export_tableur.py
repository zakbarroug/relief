"""Export d'un scan en classeur Excel (plusieurs feuilles) ou en CSV (un seul tableau long).

    python export_tableur.py fiches/rue-paul-doumer-78130-les-mureaux.json            → .xlsx
    python export_tableur.py fiches/rue-paul-doumer-78130-les-mureaux.json --csv      → .csv

Les données viennent du fichier .json écrit à côté de chaque fiche. Les libellés sont ceux de la fiche.
"""
from pathlib import Path
import csv, html, json, re, sys


def _sans_balises(t):
    return html.unescape(re.sub(r'<[^>]+>', '', t)).strip()


def tableaux(r, libelle):
    """Renvoie {nom de feuille: (en-têtes, lignes)} à partir du résultat d'un scan."""
    import atlas_fr as A, budget
    p, ag, pn, co = r['profil'], r.get('agglo') or {}, r['prive_neuf'], r['copros']
    noms = {'alerte': 'Alerte', 'vigilance': 'Vigilance', 'favorable': "Pas d'alerte"}
    synthese = [(noms[n], t, _sans_balises(x)) for n, t, x in A.alertes(r)]
    prog = [(('En accession' if k == 'accession' else k.upper()), v) for k, v in r['programme'].items()]
    voisinage = [
        ('Adresse', libelle, ''), ('Latitude', r['lat'], ''), ('Longitude', r['lon'], ''), ('Rayon étudié', r['rayon'], 'm'),
        ('Ménages', round(r['menages']), ''), ('Habitants', round(r['habitants']), ''),
        ('Part de ménages à bas revenus, 2015', r['pauvrete_15'], '%'), ('Part de ménages à bas revenus, 2017', r['pauvrete_17'], '%'),
        ('Part de ménages à bas revenus, 2019', r['pauvrete_19'], '%'), ('Part de ménages à bas revenus, 2021', r['pauvrete_21'], '%'),
        (f"Part de ménages à bas revenus {A.ref(r)}, 2015", r['agglo_pauvrete_15'], '%'), (f"Part de ménages à bas revenus {A.ref(r)}, 2021", r['agglo_pauvrete_21'], '%'),
        (f"Niveau de vie (100 = moyenne {A.ref(r, 'de')})", p['niveau_vie_relatif_15'], ''), ('Ménages en logement social', p['social_15'], '%'), ('Propriétaires', p['proprietaires_15'], '%'),
        ('Familles monoparentales', p['monoparentaux_15'], '%'), ('Personnes seules', p['seuls_15'], '%'), ('Moins de 18 ans', p['jeunes_15'], '%'),
        ('Secteur de concentration le plus proche', r['dist_poche'], 'm'), *A.desserte_lignes(r),
        ('Emplois dans 5 km', round(r['emplois_5km']), ''), ('Emplois dans 10 km', round(r['emplois_10km']), ''),
        ('Logements en copropriété', co.get('logements'), ''), ('Logements privés neufs vendus sur plan', pn.get('logements'), ''), ('Prix médian du neuf privé', pn.get('prix_m2'), '€ par m²'),
        ('Poids du programme', r['poids'], '% des ménages'), ("Ménages de l'agglomération", None if r.get('hors_attraction') else ag.get('menages_21'), ''),
        ("Indice de dissimilarité de l'agglomération, 2021", None if r.get('hors_attraction') else ag.get('dissimilarite_21'), '')]
    voisinage += [(f'Équipements : {k}', v, '') for k, v in r['equipements'].items()]
    b = r.get('budget') or {}; rev = b.get('revenus') or {}; ou = {'iris': 'quartiers Insee du voisinage', 'commune': 'commune', 'voisinage': 'voisinage'}.get(rev.get('source'), '')
    voisinage += [('Zone de loyer du PLAI et du PLUS', r['loyers'].get('zone_123'), ''), ('Zone de loyer du PLS', r['loyers'].get('zone_abc'), ''),
                  (f'Revenu médian ({ou}), prix de 2025', rev.get('med'), '€ par mois et par unité de consommation'), (f'Premier décile de revenu ({ou}), prix de 2025', rev.get('d1'), '€ par mois et par unité de consommation'),
                  ('Niveau de vie moyen du voisinage, prix de 2025', rev.get('moyenne_voisinage'), '€ par mois et par unité de consommation'), ('Seuil de bas revenus, prix de 2025', b.get('seuil'), '€ par mois et par unité de consommation'),
                  ('Locataires du parc privé (ménages hors propriétaires et parc social)', (b.get('occupation') or {}).get('prive'), '%')]
    voisinage = [(a, (round(b, 2) if isinstance(b, float) else b), c) for a, b, c in voisinage if b is not None and b == b]
    operations = [(o['commune'], o['annee'], o['logements'], round(o['poids'], 1), round(o['pauvrete_15'], 1), round(o['pauvrete_21'], 1), round(o['ecart_d_pauvrete'], 1),
                   round(o['entourage'], 1), round(o['d_menages'], 0), 'oui' if o['poche_arrive'] else 'non') for o in r['precedents']]
    exemples = [(x['sens'], x['lieu'], x['departement'], x['annee'], x['logements'], round(x['poids'], 1), *(round(v, 1) for v in x['trajectoire']), round(x['ecart'], 1)) for x in r.get('exemples', [])]
    loyers = {'Loyers et reste à vivre': (budget.ENTETES, budget.lignes(b))} if b else {}
    return {
        'Synthèse': (('Niveau', "Point d'attention", 'Ce qui a été mesuré'), synthese),
        'Programme': (('Financement', 'Logements'), prog),
        'Voisinage': (('Indicateur', 'Valeur', 'Unité'), voisinage),
        'Opérations ressemblantes': (('Commune', 'Livraison', 'Logements', 'Poids (% des ménages)', 'Bas revenus 2015 (%)', 'Bas revenus 2021 (%)', 'Écart face aux lieux témoins (points)',
                                      'Entourage face aux témoins (points)', 'Évolution des ménages (%)', 'Rejointe par un secteur de concentration'), operations),
        'Exemples cités': (('Sens', 'Lieu', 'Département', 'Livraison', 'Logements', 'Poids (%)', 'Bas revenus 2015 (%)', '2017 (%)', '2019 (%)', '2021 (%)', 'Écart face aux témoins (points)'), exemples), **loyers}


def classeur(r, libelle, sortie):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook(); wb.remove(wb.active)
    for nom, (entetes, lignes) in tableaux(r, libelle).items():
        f = wb.create_sheet(nom[:31]); f.append(['Relief · ' + libelle]); f['A1'].font = Font(bold=True, size=13); f.append([]); f.append(list(entetes))
        for c in f[3]:
            c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='10161F'); c.alignment = Alignment(wrap_text=True, vertical='top')
        for l in lignes:
            f.append(list(l))
        f.freeze_panes = 'A4'
        for i, col in enumerate(f.columns):
            larg = max((len(str(c.value)) for c in col[2:] if c.value is not None), default=10)
            f.column_dimensions[col[0].column_letter].width = min(max(12, larg + 2), 70 if nom == 'Synthèse' and i == 2 else 46)
        if nom == 'Synthèse':
            for row in f.iter_rows(min_row=4):
                row[2].alignment = Alignment(wrap_text=True, vertical='top')
    wb.save(sortie); return Path(sortie)


def tableau_csv(r, libelle, sortie):
    """Un seul tableau long, lisible par tout tableur : feuille ; ligne ; colonne ; valeur."""
    with open(sortie, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f, delimiter=';'); w.writerow(['Tableau', 'Ligne', 'Colonne', 'Valeur'])
        for nom, (entetes, lignes) in tableaux(r, libelle).items():
            for n, l in enumerate(lignes, 1):
                cle = str(l[0]) if nom in ('Voisinage', 'Programme') else f'{n}'
                for e, v in zip(entetes, l):
                    w.writerow([nom, cle, e, str(v).replace('.', ',') if isinstance(v, float) else v])
    return Path(sortie)


def exporter(fichier_json, forme='xlsx'):
    src = Path(fichier_json); r = json.loads(src.read_text(encoding='utf8')); libelle = r.get('libelle') or src.stem.replace('-', ' ')
    return (tableau_csv if forme == 'csv' else classeur)(r, libelle, src.with_suffix('.' + forme))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('Indiquez le fichier de données : python export_tableur.py fiches/<nom>.json [--csv]')
    print('Export :', exporter(sys.argv[1], 'csv' if '--csv' in sys.argv else 'xlsx'))
