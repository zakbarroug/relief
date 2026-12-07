"""Lecture d'une description libre par Claude. Renvoie (fiche, raison de l'échec, voie utilisée).

Deux voies, dans l'ordre :
  1. l'API, avec la clé du fichier .env (rapide, facturée sur les crédits de la console Anthropic) ;
  2. à défaut, Claude Code installé sur la machine (commande « claude »), qui utilise l'abonnement de
     l'utilisateur ; compter 4 à 10 secondes (modèle Sonnet, effort faible, mode restreint).
Si les deux échouent, l'appelant retombe sur les règles simples de atlas_fr.lire_description.
La voie API n'a pas pu être testée au 1er décembre 2026 (compte sans crédit).
"""
from pathlib import Path
from typing import Optional
import json, os, re, shutil, subprocess, sys, tempfile

MODELE = 'claude-sonnet-5-5'
DELAI_CLAUDE_CODE = 45          # secondes ; une lecture prend 4 à 10 s avec les options ci-dessous
_api_hors_service = {'jusqua': 0.0, 'raison': ''}
ICI = Path(__file__).resolve().parent
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CONSIGNE = ("Extrais la fiche de ce projet de logement social en France. Réponds uniquement par un objet JSON, sans texte autour, "
            "avec les clés lieu (adresse ou commune géocodable, ou null), total (entier : nombre total de logements annoncé, ou null), plai, plus, pls, pli, accession (entiers : logements par financement, accession = logements privés vendus, "
            "PLAI très social, PLUS social, PLS et PLI intermédiaire), menages_vises (texte ou null), calendrier (texte ou null), "
            "a_preciser (liste de textes). Quand une part ou une fraction est donnée (un quart, 30 %, un tiers), calcule le nombre et arrondis-le à l'entier, même si le total est approximatif. Ne répartis pas toi-même les logements dont le financement n'est pas dit : laisse-les hors des quatre nombres. "
            "N'invente rien. Projet : ")


def _fiche(d):
    prog = {k: int(d.get(k) or 0) for k in ('plai', 'plus', 'pls', 'pli', 'accession')}
    import atlas_fr
    return atlas_fr.completer(dict(programme=prog, lieu=d.get('lieu'), total=d.get('total'), menages_vises=d.get('menages_vises'),
                                   calendrier=d.get('calendrier'), a_preciser=d.get('a_preciser') or []))


def lire_par_api(texte):
    try:
        import anthropic
        from pydantic import BaseModel
    except ImportError:
        return None, 'bibliothèque anthropic absente'
    env = ICI / '.env'
    if not os.environ.get('ANTHROPIC_API_KEY') and env.exists():
        for ligne in env.read_text(encoding='utf8').splitlines():
            if ligne.startswith('ANTHROPIC_API_KEY='):
                os.environ['ANTHROPIC_API_KEY'] = ligne.split('=', 1)[1].strip()
    if not os.environ.get('ANTHROPIC_API_KEY'):
        return None, 'pas de clé API'

    class Projet(BaseModel):
        lieu: Optional[str]
        total: Optional[int]
        plai: int
        plus: int
        pls: int
        pli: int
        accession: int
        menages_vises: Optional[str]
        calendrier: Optional[str]
        a_preciser: list[str]

    try:
        r = anthropic.Anthropic().messages.parse(model=MODELE, max_tokens=2000, messages=[{'role': 'user', 'content': CONSIGNE + texte}], output_format=Projet)
        if r.stop_reason == 'refusal' or r.parsed_output is None:
            return None, 'réponse non exploitable'
        return _fiche(r.parsed_output.model_dump()), None
    except anthropic.APIStatusError as e:
        return None, ('crédit insuffisant sur le compte API' if 'credit balance' in str(e) else f'erreur API {e.status_code}')
    except anthropic.APIConnectionError:
        return None, 'connexion impossible'


def lire_par_claude_code(texte):
    exe = shutil.which('claude')
    if not exe:
        return None, 'Claude Code introuvable'
    env = {k: v for k, v in os.environ.items() if k != 'ANTHROPIC_API_KEY'}      # utiliser l'abonnement, pas la clé sans crédit
    p = subprocess.Popen([exe, '-p', CONSIGNE + ' '.join(texte.split()), '--model', 'sonnet', '--effort', 'low', '--restricted', '--no-session-persistence', '--output-format', 'json'], stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='utf8', cwd=tempfile.gettempdir(), env=env)
    try:
        sortie, _ = p.communicate(timeout=DELAI_CLAUDE_CODE)
    except subprocess.TimeoutExpired:
        # la commande lance des processus enfants : on arrête tout l'arbre, sinon la lecture de la sortie reste bloquée
        subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True) if os.name == 'nt' else p.kill()
        return None, f'Claude Code sans réponse après {DELAI_CLAUDE_CODE} s'
    try:
        m = re.search(r'\{.*\}', json.loads(sortie).get('result', ''), re.S)
        return _fiche(json.loads(m.group(0))), None
    except Exception as e:
        return None, f'Claude Code : réponse illisible ({type(e).__name__})'


def lire(texte):
    import time
    if time.time() < _api_hors_service['jusqua']:                 # ne pas réessayer l'API à chaque fois quand le compte est vide
        j, pourquoi = None, _api_hors_service['raison']
    else:
        j, pourquoi = lire_par_api(texte)
        if j is None and pourquoi and 'crédit' in pourquoi:
            _api_hors_service.update(jusqua=time.time() + 900, raison=pourquoi)
    if j is not None:
        return j, None, 'Claude (API)'
    j, pourquoi2 = lire_par_claude_code(texte)
    if j is not None:
        return j, None, 'Claude (abonnement)'
    return None, f'{pourquoi} ; {pourquoi2}', None


if __name__ == '__main__':
    print(lire(' '.join(sys.argv[1:])))
