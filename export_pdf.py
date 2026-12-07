"""Export d'une fiche ou d'une comparaison en PDF (rapport A4), par le navigateur Edge piloté sans fenêtre.

    python export_pdf.py fiches/rue-paul-doumer-78130-les-mureaux.html
"""
from pathlib import Path
import html, re, sys, time

SQUELETTE = ('<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
             '<style>body{margin:0}img{max-width:100%}</style></head><body>')


def exporter(fichier_html, sortie=None):
    """Écrit le PDF à côté du fichier HTML (ou à l'emplacement donné) et renvoie son chemin."""
    from playwright.sync_api import sync_playwright
    src = Path(fichier_html); sortie = Path(sortie) if sortie else src.with_suffix('.pdf'); corps = src.read_text(encoding='utf8')
    t = re.search(r'<title>(.*?)</title>', corps); titre = html.escape(html.unescape(t.group(1))) if t else 'Relief'
    pied = (f'<div style="font-family:Segoe UI,sans-serif;font-size:8px;color:#777;width:100%;padding:0 14mm;display:flex;justify-content:space-between">'
            f'<span>{titre} · édité le {time.strftime("%d/%m/%Y")}</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')
    with sync_playwright() as p:
        nav = p.chromium.launch(channel='msedge'); page = nav.new_page()
        page.emulate_media(media='print', color_scheme='light')
        page.set_content(SQUELETTE + corps + '</body></html>', wait_until='networkidle')
        page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")      # le rapport contient aussi les tableaux de chiffres
        page.pdf(path=str(sortie), format='A4', print_background=True, display_header_footer=True, header_template='<span></span>', footer_template=pied,
                 margin=dict(top='14mm', bottom='16mm', left='14mm', right='14mm'))
        nav.close()
    return sortie


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('Indiquez la fiche à exporter : python export_pdf.py fiches/<nom>.html')
    print('PDF :', exporter(sys.argv[1]))
