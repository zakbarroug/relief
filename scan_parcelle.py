"""Scan d'une parcelle (pays test France).

    python scan_parcelle.py "Rue Paul Doumer, Les Mureaux" --plus 80 --plai 40
    python scan_parcelle.py "Rue de la Paroisse, Versailles" --plus 30 --plai 12 --pls 18 --accession 40
    python scan_parcelle.py "terrain" --plus 120 --contour "48.9920,1.9100;48.9920,1.9125;48.9905,1.9125;48.9905,1.9100"

Sorties : fiches/<nom>.html et fiches/<nom>.json
"""
import argparse, json, re
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import atlas_fr as A

ap = argparse.ArgumentParser(); ap.add_argument('adresse')
for k in A.FINANCEMENTS:
    ap.add_argument('--' + k, type=int, default=0)
ap.add_argument('--pdf', action='store_true', help='exporte aussi le rapport en PDF')
ap.add_argument('--excel', action='store_true', help='exporte aussi les données en classeur Excel')
ap.add_argument('--csv', action='store_true', help='exporte aussi les données en CSV')
ap.add_argument('--contour', help='sommets "lat,lon;lat,lon;…" du terrain')
a = ap.parse_args()
prog = {k: getattr(a, k) for k in A.FINANCEMENTS}
if sum(prog[k] for k in A.SOCIAL) == 0:
    raise SystemExit('Indiquez le programme : --plai, --plus, --pls, --pli (logements sociaux), et --accession pour la part privée.')
contour = [tuple(map(float, p.split(','))) for p in a.contour.split(';')] if a.contour else None
try:
    if contour:                                   # le terrain dessiné suffit à situer le site ; l'adresse ne sert que de titre
        lat = sum(p[0] for p in contour) / len(contour); lon = sum(p[1] for p in contour) / len(contour)
        libelle, citycode = A.geocoder_inverse(lat, lon)
    else:
        lat, lon, libelle, citycode = A.geocoder(a.adresse)
    r = A.scanner(lat, lon, prog, citycode, contour)
except ValueError as e:
    raise SystemExit(f'Scan impossible : {e}')
nom = A.nom_fichier(libelle)
(A.ICI / 'fiches').mkdir(exist_ok=True)
(A.ICI / 'fiches' / f'{nom}.html').write_text(A.fiche(r, libelle), encoding='utf8')
(A.ICI / 'fiches' / f'{nom}.json').write_text(json.dumps({**{k: v for k, v in r.items() if k != 'carte'}, 'libelle': libelle}, ensure_ascii=False, indent=1, default=float), encoding='utf8')
for n, t, x in A.alertes(r):
    print(f'[{n.upper()}] {t} : ' + re.sub('<[^>]+>', '', x))
print(f'\nScan en {r["secondes"]} s. Fiche :', A.ICI / 'fiches' / f'{nom}.html')
if a.pdf:
    import export_pdf
    print('PDF :', export_pdf.exporter(A.ICI / 'fiches' / f'{nom}.html'))
if a.excel or a.csv:
    import export_tableur
    for forme, voulu in (('xlsx', a.excel), ('csv', a.csv)):
        if voulu:
            print('Export :', export_tableur.exporter(A.ICI / 'fiches' / f'{nom}.json', forme))
