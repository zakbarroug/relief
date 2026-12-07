"""Compare deux sites pour un même programme (pays test France).

    python comparer.py "Rue Paul Doumer, Les Mureaux" "Rue de la Paroisse, Versailles" --plus 80 --plai 40

Sortie : fiches/comparaison-<a>-<b>.html
"""
import argparse
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import atlas_fr as A

ap = argparse.ArgumentParser(); ap.add_argument('site_a'); ap.add_argument('site_b')
for k in A.FINANCEMENTS:
    ap.add_argument('--' + k, type=int, default=0)
ap.add_argument('--pdf', action='store_true', help='exporte aussi le rapport en PDF')
a = ap.parse_args(); prog = {k: getattr(a, k) for k in A.FINANCEMENTS}
if sum(prog[k] for k in A.SOCIAL) == 0:
    raise SystemExit('Indiquez le programme : --plai, --plus, --pls, --pli (logements sociaux), et --accession pour la part privée.')
res = []
for site in (a.site_a, a.site_b):
    try:
        lat, lon, lib, cc = A.geocoder(site); res.append((A.scanner(lat, lon, prog, cc), lib))
    except ValueError as e:
        raise SystemExit(f'Comparaison impossible pour « {site} » : {e}')
(ra, la), (rb, lb) = res
(A.ICI / 'fiches').mkdir(exist_ok=True)
sortie = A.ICI / 'fiches' / f'comparaison-{A.nom_fichier(la)[:25]}-{A.nom_fichier(lb)[:25]}.html'
sortie.write_text(A.comparaison(ra, la, rb, lb), encoding='utf8')
for r, l in res:
    print(l, ':', [n for n, _, _ in A.alertes(r)])
print('Comparaison :', sortie)
if a.pdf:
    import export_pdf
    print('PDF :', export_pdf.exporter(sortie))
