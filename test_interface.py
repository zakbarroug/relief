"""Essai de l'interface dans un vrai navigateur (Edge piloté par Playwright). L'interface doit tourner.

    python interface.py          (dans une autre fenêtre)
    python test_interface.py
"""
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from playwright.sync_api import sync_playwright

URL = 'http://127.0.0.1:8765'
erreurs = []


def etat(page, contient, delai=120000):
    page.wait_for_function("t => document.getElementById('etat').textContent.includes(t)", arg=contient, timeout=delai)
    return page.inner_text('#etat')


with sync_playwright() as p:
    nav = p.chromium.launch(channel='msedge', headless=True)
    page = nav.new_page(viewport={'width': 1400, 'height': 950})
    page.on('console', lambda m: erreurs.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: erreurs.append(str(e)))
    page.goto(URL); page.wait_for_selector('.maplibregl-canvas'); print('1. page chargée, carte affichée')

    page.click('#scanner'); print('2. scan sans programme →', etat(page, 'Indiquez'))

    page.fill('#adresse', 'Rue Paul Doumer, Les Mureaux'); page.fill('#plus', '80'); page.fill('#plai', '40'); page.click('#scanner')
    print('3. scan par adresse →', etat(page, 'Fait en'))
    cadre = page.frame_locator('#fiche'); cadre.locator('.alerte-l').first.wait_for(); n = cadre.locator('.alerte-l').count(); print('   fiche affichée :', cadre.locator('h1').inner_text(), '|', n, 'contrôles |', cadre.locator('.exemple').count(), 'exemples | carte', cadre.locator('svg image').count())

    page.click('#fermer'); page.wait_for_timeout(600); page.click('#effacer'); boite = page.locator('#carte').bounding_box()
    page.mouse.click(boite['x'] + boite['width'] / 2 + 40, boite['y'] + boite['height'] / 2 + 30); page.click('#scanner')
    print('4. scan par clic sur la carte →', etat(page, 'Fait en'), '|', cadre.locator('h1').inner_text())

    page.click('#fermer'); page.wait_for_timeout(600); page.click('#effacer'); page.click('#contour')
    for dx, dy in ((-60, -40), (60, -40), (60, 40), (-60, 40)):
        page.mouse.click(boite['x'] + boite['width'] / 2 + dx, boite['y'] + boite['height'] / 2 + dy)
    page.click('#contour'); print('5. terrain dessiné →', page.inner_text('#mode'))
    page.click('#scanner'); print('   scan du terrain →', etat(page, 'Fait en'), '|', 'hectare' in cadre.locator('body').inner_text() or ' ha' in cadre.locator('body').inner_text())

    page.fill('#adresse2', 'Rue de la Paroisse, Versailles'); page.click('#comparer')
    print('6. comparaison →', etat(page, 'Fait en'), '|', cadre.locator('h1').inner_text()[:70])

    page.fill('#adresse2', ''); page.click('#comparer'); print('7. comparaison sans second site →', etat(page, 'second site'))

    page.fill('#texte', "Environ 90 logements à Sartrouville, avenue Maurice Berteaux, dont un quart en PLS, livraison fin 2028."); page.click('#lire')
    print('8. lecture de la description →', etat(page, 'Description lue', 180000)[:260])
    print('   champs remplis : PLAI', page.input_value('#plai'), 'PLUS', page.input_value('#plus'), 'PLS', page.input_value('#pls'), 'PLI', page.input_value('#pli'), '| adresse', page.input_value('#adresse'))
    page.screenshot(path=sys.argv[1] if len(sys.argv) > 1 else 'test_interface.png', full_page=False)
    nav.close()
print('\nerreurs du navigateur :', erreurs or 'aucune')
