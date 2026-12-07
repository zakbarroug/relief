"""Interface locale du pays test France.

    python interface.py            puis ouvrir http://127.0.0.1:8765

On clique sur la carte pour placer le site, ou on dessine le contour du terrain ; on décrit le programme
en texte libre ou avec les quatre nombres de logements ; on obtient la fiche. Un second site peut être
ajouté pour une comparaison. Aucune dépendance au-delà de celles du scan.
"""
import re
import threading
import time
import uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, sys, traceback
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import atlas_fr as A

PAGE_FICHIER = A.ICI / 'interface_page.html'      # la page de l'outil (carte 3D sombre, panneaux flottants)


def hors_france(cc):
    if not cc or str(cc).startswith(('97', '98')):
        raise ValueError("Ce point est hors de France métropolitaine, ou en mer : l'outil ne couvre que la France métropolitaine.")


def localiser(q):
    """Renvoie (lat, lon, libellé, code commune, contour) à partir de la demande."""
    if q.get('contour'):
        la = sum(p[0] for p in q['contour']) / len(q['contour']); lo = sum(p[1] for p in q['contour']) / len(q['contour'])
        lib, cc = A.geocoder_inverse(la, lo); hors_france(cc); return la, lo, lib, cc, [tuple(p) for p in q['contour']]
    if q.get('adresse'):
        return (*A.geocoder(q['adresse']), None)
    if q.get('point'):
        la, lo = q['point']; lib, cc = A.geocoder_inverse(la, lo); hors_france(cc); return la, lo, lib, cc, None
    raise ValueError('Placez le site sur la carte ou saisissez une adresse.')


SITE = A.ICI / 'site_relief'; ESSAIS = A.D / 'essais_gratuits.json'; DEMANDES = A.D / 'demandes_etude.json'; VERROU = threading.Lock()
ENTETE = '<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style></head><body>'
TYPES = {'.jpg': 'image/jpeg', '.png': 'image/png', '.json': 'application/json'}


def essai_deja_fait(cle, marquer=False):
    """Journal des scans gratuits, qui sert au plafond journalier."""
    with VERROU:
        faits = json.loads(ESSAIS.read_text(encoding='utf8')) if ESSAIS.exists() else {}
        if marquer:
            faits[cle] = time.strftime('%Y-%m-%d %H:%M'); ESSAIS.write_text(json.dumps(faits, indent=1), encoding='utf8')
        return cle in faits


PUBLICS = A.ICI / 'fiches' / 'public'        # données des scans du site public, pour l'export ; effacées après deux jours


def purger_publics():
    limite = time.time() - 2 * 86400
    for f in PUBLICS.glob('*'):
        if f.stat().st_mtime < limite:
            f.unlink(missing_ok=True)


PLAFOND_JOUR = 150            # garde-fou : nombre de scans gratuits servis par jour sur le port public (aucune limite par visiteur)


def essais_du_jour():
    with VERROU:
        faits = json.loads(ESSAIS.read_text(encoding='utf8')) if ESSAIS.exists() else {}
    jour = time.strftime('%Y-%m-%d'); return sum(1 for k, v in faits.items() if k.startswith('v:') and v.startswith(jour))


class Serveur(BaseHTTPRequestHandler):
    public = False            # vrai sur le port ouvert à l'extérieur : seuls le site et l'essai gratuit répondent

    def envoyer(self, code, corps, type_='application/json; charset=utf-8'):
        b = corps if isinstance(corps, bytes) else corps.encode('utf8')
        self.send_response(code); self.send_header('Content-Type', type_); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path == '/favicon.ico':
            self.send_response(204); self.end_headers(); return
        chemin = self.path.split('?')[0]
        if chemin == '/relief' or (self.public and chemin in ('/', '/index.html')):
            return self.envoyer(200, ENTETE + (SITE / 'relief.html').read_text(encoding='utf8') + '</body></html>', 'text/html; charset=utf-8')
        if chemin.startswith('/photos/'):
            f = SITE / 'photos' / Path(chemin).name                       # nom de fichier seul : pas de remontée dans les dossiers
            return self.envoyer(200, f.read_bytes(), TYPES.get(f.suffix, 'application/octet-stream')) if f.is_file() and f.suffix in TYPES else self.envoyer(404, '{}')
        if chemin == '/scan':                     # la carte de l'outil ; sur le port public, en version visiteur (essai gratuit)
            page = PAGE_FICHIER.read_text(encoding='utf8')
            return self.envoyer(200, page.replace('</head>', '<script>window.RELIEF_PUBLIC=true</script></head>', 1) if self.public else page, 'text/html; charset=utf-8')
        self.envoyer(200, PAGE_FICHIER.read_text(encoding='utf8'), 'text/html; charset=utf-8') if chemin in ('/', '/index.html') and not self.public else self.envoyer(404, '{}')

    def do_POST(self):
        try:
            taille = int(self.headers.get('Content-Length', 0))
            if (self.public and self.path not in ('/essai', '/tableur', '/etude', '/lire')) or taille > 20000:
                return self.envoyer(404, '{}')
            q = json.loads(self.rfile.read(taille) or b'{}')
            if self.path == '/etude':
                # Demande d'étude personnalisée : gardée dans un fichier privé (jamais servi), avec l'heure de réception
                champs = {k: str(q.get(k) or '').strip()[:n] for k, n in (('organisme', 60), ('territoire', 120), ('projet', 200), ('besoin', 1500), ('mail', 120))}
                if not all(champs.values()) or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', champs['mail']):
                    return self.envoyer(200, json.dumps({'erreur': 'Merci de remplir chaque champ, avec une adresse e-mail valide.'}, ensure_ascii=False))
                with VERROU:
                    liste = json.loads(DEMANDES.read_text(encoding='utf8')) if DEMANDES.exists() else []
                    if len(liste) >= 5000:
                        return self.envoyer(200, json.dumps({'erreur': 'Trop de demandes en attente. Réessayez plus tard.'}, ensure_ascii=False))
                    liste.append({'recue_le': time.strftime('%Y-%m-%d %H:%M'), **champs}); DEMANDES.write_text(json.dumps(liste, ensure_ascii=False, indent=1), encoding='utf8')
                print(f"Demande d'étude reçue de {champs['organisme']} ({champs['territoire']}) → {DEMANDES.name}")
                return self.envoyer(200, '{"ok": true}')
            if self.path == '/lire':
                if self.public:                                   # visiteurs : lecture par règles, sans IA
                    return self.envoyer(200, json.dumps({**A.lire_description(str(q.get('texte', ''))[:600]), 'lecture': 'des règles simples'}, ensure_ascii=False))
                import lecture_ia
                j, pourquoi, voie = lecture_ia.lire(q.get('texte', ''))
                if j is None:
                    j = A.lire_description(q.get('texte', '')); j['lecture'] = 'des règles simples (' + pourquoi + ')'
                else:
                    j['lecture'] = voie
                return self.envoyer(200, json.dumps(j, ensure_ascii=False))
            if self.path == '/tableur':
                import export_tableur
                dossier = PUBLICS if self.public else A.ICI / 'fiches'                      # le site public ne lit que les données de ses propres scans
                src = (dossier / Path(str(q.get('fichier', ''))).name).with_suffix('.json'); forme = 'csv' if q.get('forme') == 'csv' else 'xlsx'
                if self.public and not re.fullmatch(r'[a-z0-9-]*-[0-9a-f]{12}', src.stem):
                    raise ValueError("Export impossible : relancez le scan.")
                if not src.is_file():
                    raise ValueError("L'export en tableur n'existe que pour la fiche d'un site : relancez le scan.")
                return self.envoyer(200, export_tableur.exporter(src, forme).read_bytes(), 'text/csv; charset=utf-8' if forme == 'csv' else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            if self.path == '/pdf':
                import export_pdf
                src = A.ICI / 'fiches' / Path(str(q.get('fichier', ''))).name          # nom de fichier seul, dans le dossier des fiches
                if src.suffix != '.html' or not src.is_file():
                    raise ValueError('Fiche introuvable : relancez le scan.')
                return self.envoyer(200, export_pdf.exporter(src).read_bytes(), 'application/pdf')
            prog = {k: int(q.get('programme', {}).get(k, 0) or 0) for k in A.FINANCEMENTS}
            if self.path == '/essai':
                # Scans gratuits, sans limite par visiteur pendant le lancement ; seul un plafond journalier protège la machine
                if self.public and essais_du_jour() >= PLAFOND_JOUR:
                    return self.envoyer(200, json.dumps({'erreur': 'Trop de demandes aujourd\'hui. Revenez demain, ou écrivez-nous.'}, ensure_ascii=False))
                if sum(prog[k] for k in A.SOCIAL) == 0 or max(prog.values()) > 2000:
                    raise ValueError('Indiquez au moins un logement social (2 000 logements au plus).')
                contour = q.get('contour') if isinstance(q.get('contour'), list) and 3 <= len(q['contour']) <= 60 else None
                q = {'adresse': str(q.get('adresse') or '')[:200].strip(), 'point': q.get('point') if isinstance(q.get('point'), list) and len(q['point']) == 2 else None, 'contour': contour}
                la, lo, lib, cc, contour = localiser(q); r = A.scanner(la, lo, prog, cc, contour); h = A.fiche(r, lib)
                nom = f'{A.nom_fichier(lib)[:50]}-{uuid.uuid4().hex[:12]}'; PUBLICS.mkdir(parents=True, exist_ok=True)     # données gardées pour l'export Excel ou CSV
                (PUBLICS / (nom + '.json')).write_text(json.dumps({**{k: v for k, v in r.items() if k != 'carte'}, 'libelle': lib}, ensure_ascii=False, default=float), encoding='utf8')
                purger_publics()
                essai_deja_fait('v:' + uuid.uuid4().hex, marquer=True)      # compté pour le plafond du jour, seulement si la fiche a été produite
                b = json.dumps(dict(html=h, secondes=r['secondes'], lat=r['lat'], lon=r['lon'], libelle=lib, controles=[[n, t] for n, t, _ in A.alertes(r)], fichier='public/' + nom + '.html'), ensure_ascii=False).encode('utf8')
                return self.envoyer(200, b)
            if sum(prog[k] for k in A.SOCIAL) == 0:
                raise ValueError('Indiquez au moins un nombre de logements sociaux (PLAI, PLUS, PLS ou PLI).')
            la, lo, lib, cc, contour = localiser(q); r = A.scanner(la, lo, prog, cc, contour); (A.ICI / 'fiches').mkdir(exist_ok=True)
            if self.path == '/comparer':
                if not q.get('adresse2'):
                    raise ValueError('Saisissez l\'adresse du second site.')
                la2, lo2, lib2, cc2 = A.geocoder(q['adresse2']); r2 = A.scanner(la2, lo2, prog, cc2)
                h = A.comparaison(r, lib, r2, lib2); nom = f'comparaison-{A.nom_fichier(lib)[:25]}-{A.nom_fichier(lib2)[:25]}.html'; sec = round(r['secondes'] + r2['secondes'], 1)
            else:
                h = A.fiche(r, lib); nom = A.nom_fichier(lib) + '.html'; sec = r['secondes']
            (A.ICI / 'fiches' / nom).write_text(h, encoding='utf8')
            if self.path != '/comparer':        # les données du scan, pour les exports en tableur
                (A.ICI / 'fiches' / nom).with_suffix('.json').write_text(json.dumps({**{k: v for k, v in r.items() if k != 'carte'}, 'libelle': lib}, ensure_ascii=False, default=float), encoding='utf8')
            self.envoyer(200, json.dumps(dict(html=h, lat=r['lat'], lon=r['lon'], secondes=sec, fichier='fiches/' + nom, libelle=lib, controles=[[n, t] for n, t, _ in A.alertes(r)]), ensure_ascii=False))
        except ValueError as e:
            self.envoyer(200, json.dumps({'erreur': str(e)}, ensure_ascii=False))
        except Exception as e:
            traceback.print_exc(); self.envoyer(500, json.dumps({'erreur': f'Erreur interne : {type(e).__name__}'}, ensure_ascii=False))

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    import os
    class Public(Serveur):
        public = True
    if os.environ.get('RELIEF_PUBLIC'):          # en ligne : le site et l'essai gratuit seulement, sur le port donné par l'hébergeur
        port = int(os.environ.get('PORT', 7860)); print('Chargement des données…', flush=True); A.donnees(); print(f'Site public prêt sur le port {port}', flush=True)
        ThreadingHTTPServer(('0.0.0.0', port), Public).serve_forever()
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print('Chargement des données…', flush=True); A.donnees()
    print(f'Prêt : http://127.0.0.1:{port}', flush=True)
    threading.Thread(target=ThreadingHTTPServer(('127.0.0.1', port + 1), Public).serve_forever, daemon=True).start()
    print(f'Site public (site et essai gratuit seulement) : http://127.0.0.1:{port + 1}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), Serveur).serve_forever()
