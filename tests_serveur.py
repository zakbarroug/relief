"""Essais du serveur public et du compteur, sans les données du moteur : le scan est remplacé par une réponse toute faite.

    python tests_serveur.py

Tourne partout, y compris dans GitHub Actions. Le moteur lui-même se vérifie avec tests_rapides.py, là où sont les données.
"""
import http.client
import json
import os
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import activite as T
import atlas_fr as A
import interface as I

ADRESSE = '12 Rue des Lilas, 78190 Trappes'
SCAN = dict(commune='Trappes', secondes=0.1, lat=48.77, lon=2.0, jumeaux=[])
NAVIGATEUR = {'User-Agent': 'Mozilla/5.0 Firefox/140.0', 'CF-Connecting-IP': '203.0.113.7', 'CF-IPCountry': 'FR'}


class Public(I.Serveur):
    public = True


class Essais(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory(); self.addCleanup(dossier.cleanup); self.d = Path(dossier.name)
        for objet, nom, valeur in [(T, 'JOURNAL', self.d / 'j.jsonl'), (T, 'SEL', self.d / 'sel.txt'), (T, 'CLE', self.d / 'cle.txt'), (T, 'ALERTES', self.d / 'alertes.json'),
                                   (I, 'ESSAIS', self.d / 'essais.json'), (I, 'DEMANDES', self.d / 'demandes.json'), (I, 'PUBLICS', self.d / 'public'),
                                   (A, 'geocoder', lambda _: (48.77, 2.0, ADRESSE, '78621')), (A, 'scanner', lambda *_: dict(SCAN)),
                                   (A, 'fiche', lambda *_: '<p>fiche</p>'), (A, 'alertes', lambda _: [])]:
            p = mock.patch.object(objet, nom, valeur); p.start(); self.addCleanup(p.stop)
        self.s = ThreadingHTTPServer(('127.0.0.1', 0), Public); threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.addCleanup(self.s.server_close); self.addCleanup(self.s.shutdown)

    def demander(self, methode, chemin, corps=None, **entetes):
        c = http.client.HTTPConnection('127.0.0.1', self.s.server_port, timeout=5); self.addCleanup(c.close)
        c.request(methode, chemin, None if corps is None else json.dumps(corps), {**NAVIGATEUR, **entetes}); r = c.getresponse()
        return r.status, r.read().decode('utf8')

    def test_scan_sans_adresse_dans_le_journal(self):
        code, corps = self.demander('POST', '/essai', dict(adresse=ADRESSE, programme=dict(plus=80)))
        self.assertEqual(code, 200); self.assertEqual(json.loads(corps)['libelle'], ADRESSE)
        journal = T.JOURNAL.read_text(encoding='utf8')
        self.assertNotIn('Lilas', journal); self.assertNotIn('203.0.113.7', journal); self.assertEqual(json.loads(journal)['lieu'], 'Trappes')

    def test_programme_negatif_refuse(self):
        _, corps = self.demander('POST', '/essai', dict(adresse=ADRESSE, programme=dict(plus=80, accession=-50)))
        self.assertIn('erreur', json.loads(corps))

    def test_corps_invalide(self):
        self.assertEqual(self.demander('POST', '/essai', [1, 2])[0], 400)

    def test_taille_negative_ne_bloque_pas(self):
        self.assertEqual(self.demander('POST', '/essai', **{'Content-Length': '-1'})[0], 404)

    def test_scans_effaces_apres_deux_jours(self):
        I.PUBLICS.mkdir(); vieux, neuf = I.PUBLICS / 'vieux.json', I.PUBLICS / 'neuf.json'
        for f in (vieux, neuf):
            f.write_text('{}')
        os.utime(vieux, (time.time() - 3 * 86400,) * 2); I.purger_publics()
        self.assertFalse(vieux.exists()); self.assertTrue(neuf.exists())

    def test_secret_des_empreintes_change_chaque_jour(self):
        a = T.sel_du_jour('2026-12-24'); self.assertEqual(a, T.sel_du_jour('2026-12-24'))
        self.assertNotEqual(a, T.sel_du_jour('2026-12-25')); self.assertNotIn(a, T.SEL.read_text())

    def test_tableau_ferme_sans_cle(self):
        self.assertEqual(self.demander('GET', '/tableau')[0], 404)
        self.assertEqual(self.demander('GET', '/tableau', Cookie='relief_tableau=\xe9')[0], 404)

    def test_outil_prive_absent_du_site_public(self):
        for chemin in ('/scan', '/comparer', '/pdf'):
            self.assertEqual(self.demander('POST', chemin, {})[0], 404)

    def test_pages(self):
        for chemin in ('/', '/en', '/scan'):
            self.assertEqual(self.demander('GET', chemin)[0], 200, chemin)

    def test_demande_etude(self):
        code, corps = self.demander('POST', '/etude', dict(organisme='Bailleur social', territoire='Trappes', projet='80 logements', besoin='Comparer', mail='a@exemple.fr'))
        self.assertEqual((code, json.loads(corps)), (200, {'ok': True})); self.assertEqual(len(json.loads(I.DEMANDES.read_text(encoding='utf8'))), 1)


if __name__ == '__main__':
    unittest.main()
