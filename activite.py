"""Activité du site public : compteur de visites, alerte à chaque demande d'étude, tableau de bord privé.

Ce qui est gardé (donnees/activite.jsonl, une ligne par événement) : l'heure, la page, le pays vu par Cloudflare,
la provenance (LinkedIn, Google…) et un identifiant de visite qui change chaque jour. Ni adresse IP, ni témoin
(cookie) chez les visiteurs : l'identifiant est une empreinte de l'IP et du navigateur, salée par un secret
tiré au hasard chaque jour ; celui de la veille est effacé. Un scan est noté avec sa commune, jamais son adresse. Une « visite » = une personne, un jour donné.

Fichiers privés du serveur, jamais servis et jamais écrasés par un déploiement :
    donnees/activite.jsonl    les événements
    donnees/activite_sel.txt  le secret des empreintes : la date et le secret du jour
    donnees/cle_tableau.txt   la clé du tableau de bord : https://relief.city/tableau?cle=…
    donnees/alertes.json      où envoyer l'alerte d'une demande d'étude (facultatif) :
        {"ntfy": "nom-du-sujet"}                                   notification sur le téléphone (appli ntfy)
        {"smtp": {"hote": "smtp.gmail.com", "port": 465, "utilisateur": "…@gmail.com", "mot_de_passe": "…", "a": "…"}}
"""
import collections
import datetime as dt
import hashlib
import hmac
import html
import json
import re
import secrets
import smtplib
import threading
import urllib.parse
import urllib.request
from email.message import EmailMessage

import atlas_fr as A

JOURNAL = A.D / 'activite.jsonl'; SEL = A.D / 'activite_sel.txt'; CLE = A.D / 'cle_tableau.txt'; ALERTES = A.D / 'alertes.json'
VERROU = threading.Lock()
TEMOIN_TABLEAU = 'relief_tableau'          # posé sur le navigateur de l'équipe : ouvre le tableau sans la clé et retire ses visites des chiffres
# les robots d'aperçu (LinkedInBot, WhatsApp…) ne comptent pas ; l'appli LinkedIn (« LinkedInApp ») est un vrai lecteur et compte
ROBOTS = re.compile(r'bot\b|bot/|crawl|spider|slurp|preview|facebookexternalhit|^whatsapp|slack|telegram|discord|embed|monitor|curl|wget|python|headless|lighthouse', re.I)


def _secret(f):
    with VERROU:
        if not f.exists():
            f.write_text(secrets.token_urlsafe(24), encoding='utf8')
        return f.read_text(encoding='utf8').strip()


def sel_du_jour(jour):
    """Le secret des empreintes pour ce jour. Celui de la veille est écrasé : les identifiants passés ne peuvent plus être recalculés."""
    with VERROU:
        garde = SEL.read_text(encoding='utf8').split() if SEL.exists() else []
        if len(garde) != 2 or garde[0] != jour:
            garde = [jour, secrets.token_urlsafe(24)]; SEL.write_text(' '.join(garde), encoding='utf8')
        return garde[1]


def cle_tableau():
    return _secret(CLE)


def temoin(entetes, nom):
    m = re.search(r'(?:^|;\s*)' + re.escape(nom) + r'=([^;]+)', entetes.get('Cookie', '')); return m.group(1).strip() if m else ''


def est_equipe(entetes):
    """Vrai pour un navigateur qui a déjà ouvert le tableau de bord : ses passages ne comptent pas."""
    return hmac.compare_digest(temoin(entetes, TEMOIN_TABLEAU).encode('utf8'), cle_tableau().encode('utf8'))


def provenance(referent, requete, ua=''):
    """D'où vient le visiteur : le marqueur du lien (?src=linkedin, utm_source) s'il y en a un, sinon la page d'où il arrive."""
    q = urllib.parse.parse_qs(requete); marque = (q.get('src') or q.get('utm_source') or [''])[0].strip().lower()[:40]
    hote = (urllib.parse.urlsplit(referent).hostname or '').lower() if referent else ''
    cle = marque or hote
    if not cle:                                    # sans lien d'origine, les applis se reconnaissent à leur navigateur intégré
        appli = re.search(r'LinkedInApp|FBAN|FBAV|Instagram', ua or '')
        return ({'LinkedInApp': 'LinkedIn'}.get(appli.group(0), 'Facebook, Instagram') if appli else 'Direct ou application'), ''
    for motif, nom in (('linkedin|lnkd|^li$', 'LinkedIn'), ('mail\\.|outlook|^e-?mail$|^mail$', 'E-mail'), ('google', 'Google'), ('bing|duckduckgo|qwant|ecosia|yahoo|brave|startpage', 'Autres moteurs'),
                       ('relief\\.city|^127\\.|localhost', 'Site Relief'), ('facebook|instagram|^fb$', 'Facebook, Instagram'), ('^t\\.co$|twitter|^x\\.com$', 'X (Twitter)'), ('whatsapp|^wa$', 'WhatsApp')):
        if re.search(motif, cle):
            return nom, hote
    return (marque if marque else hote.removeprefix('www.')), hote


def noter(evenement, entetes, chemin='', **detail):
    """Ajoute un événement au journal. Appelé seulement par le site public. Ne lève jamais : le compteur ne doit pas casser le site."""
    try:
        ua = entetes.get('User-Agent', '')
        if not ua or ROBOTS.search(ua):
            return
        maintenant = dt.datetime.now(); ip = entetes.get('CF-Connecting-IP') or entetes.get('X-Forwarded-For', '').split(',')[0].strip()
        v = hashlib.sha256(f"{sel_du_jour(f'{maintenant:%Y-%m-%d}')}|{ip}|{ua}".encode()).hexdigest()[:16]
        page, _, requete = chemin.partition('?'); src, hote = provenance(entetes.get('Referer', ''), requete, ua)
        ligne = dict(t=f'{maintenant:%Y-%m-%d %H:%M:%S}', e=evenement, p=page, v=v, pays=(entetes.get('CF-IPCountry') or '').upper()[:2], src=src, ref=hote,
                     mobile=bool(re.search(r'Mobi|Android|iPhone', ua)), **({'equipe': True} if est_equipe(entetes) else {}), **detail)
        with VERROU, JOURNAL.open('a', encoding='utf8') as f:
            f.write(json.dumps(ligne, ensure_ascii=False) + '\n')
    except Exception as e:
        print(f"Compteur : événement non noté ({type(e).__name__}: {e})", flush=True)


# ------------------------------------------------------------------ alerte à chaque demande d'étude

def alerter(demande):
    """Prévient l'équipe d'une demande d'étude, sans faire attendre le visiteur. Les canaux sont dans donnees/alertes.json."""
    def envoyer():
        try:
            conf = json.loads(ALERTES.read_text(encoding='utf8')) if ALERTES.exists() else {}
        except Exception as e:
            return print(f'Alerte : alertes.json illisible ({e})', flush=True)
        if not conf:
            return print("Alerte : aucun canal dans donnees/alertes.json, la demande n'est que dans le tableau de bord.", flush=True)
        qui = demande.get('organisme', '?'); ou = demande.get('territoire') or demande.get('pays') or ''
        titre = f"Nouvelle demande d'étude : {qui}" + (f" ({ou})" if ou else '')
        if conf.get('ntfy'):                    # le texte envoyé à ntfy ne contient ni l'adresse e-mail ni le message du demandeur
            try:
                r = urllib.request.Request(f"https://ntfy.sh/{conf['ntfy']}", data="Réponds vite : le détail est dans le tableau de bord.".encode('utf8'),
                                           headers={'Title': titre.encode('utf8'), 'Tags': 'envelope', 'Priority': 'high', 'Click': 'https://relief.city/tableau'})
                urllib.request.urlopen(r, timeout=15).read()
            except Exception as e:
                print(f'Alerte ntfy non envoyée : {e}', flush=True)
        s = conf.get('smtp')
        if s:
            try:
                m = EmailMessage(); m['Subject'] = titre; m['From'] = s['utilisateur']; m['To'] = s.get('a') or s['utilisateur']
                if demande.get('mail'):
                    m['Reply-To'] = demande['mail']
                noms = dict(recue_le='Reçue le', langue='Langue', pays='Pays', organisme='Organisme', territoire='Territoire', projet='Projet', besoin='Besoin', mail='E-mail')
                m.set_content('\n'.join(f"{noms.get(k, k)} : {v}" for k, v in demande.items()) + "\n\nRépondre à ce mail répond directement au demandeur.\nTableau de bord : https://relief.city/tableau\n")
                with smtplib.SMTP_SSL(s.get('hote', 'smtp.gmail.com'), int(s.get('port', 465)), timeout=20) as c:
                    c.login(s['utilisateur'], s['mot_de_passe']); c.send_message(m)
            except Exception as e:
                print(f'Alerte e-mail non envoyée : {type(e).__name__}: {e}', flush=True)
    threading.Thread(target=envoyer, daemon=True).start()


# ------------------------------------------------------------------ tableau de bord

def lire(depuis=None):
    if not JOURNAL.exists():
        return []
    out = []
    with VERROU:
        lignes = JOURNAL.read_text(encoding='utf8').splitlines()
    for l in lignes:
        try:
            e = json.loads(l)
        except ValueError:
            continue
        if not e.get('equipe') and (depuis is None or e['t'] >= depuis):
            out.append(e)
    return out


PERIODES = {'7': ('7 jours', 7), '30': ('30 jours', 30), 'tout': ('Depuis le début', None)}
PAYS = dict(FR='France', BE='Belgique', CH='Suisse', LU='Luxembourg', CA='Canada', MA='Maroc', DZ='Algérie', TN='Tunisie', SN='Sénégal', CI="Côte d'Ivoire",
            CM='Cameroun', US='États-Unis', GB='Royaume-Uni', DE='Allemagne', ES='Espagne', IT='Italie', NL='Pays-Bas', PT='Portugal', ZA='Afrique du Sud',
            IE='Irlande', SE='Suède', IN='Inde', BR='Brésil', RE='La Réunion', GP='Guadeloupe', MQ='Martinique')
e_ = lambda x: html.escape(str(x), quote=True)
nb = lambda n: f'{n:,}'.replace(',', ' ')


def _barres(lignes, total=None, pourcent=False):
    """Barres horizontales d'une seule couleur, valeur au bout. lignes = [(libellé, valeur, info au survol)]."""
    if not lignes:
        return '<p class="vide">Rien pour l’instant.</p>'
    haut = max(v for _, v, _ in lignes) or 1; out = []
    for nom, v, info in lignes:
        val = nb(v) + (f' <span class="pc">{round(100 * v / total)} %</span>' if pourcent and total else '')
        out.append(f'<div class="barre" data-info="{e_(info)}"><span class="nom">{e_(nom)}</span><span class="piste"><i style="width:{max(0.6, 100 * v / haut):.1f}%"></i></span><span class="val">{val}</span></div>')
    return ''.join(out)


def _segment(x, larg, y0, y1, cls, arrondi):
    """Un morceau de colonne de y0 (bas) à y1 (haut) ; le haut porte l'arrondi de 4 px si c'est le haut de la colonne, la base reste carrée."""
    if y0 - y1 <= 0:
        return ''
    if not arrondi:
        return f'<rect class="{cls}" x="{x:.1f}" y="{y1:.1f}" width="{larg:.1f}" height="{y0 - y1:.1f}"/>'
    r = min(4, (y0 - y1) / 2, larg / 2)
    return (f'<path class="{cls}" d="M{x:.1f},{y0:.1f}V{y1 + r:.1f}Q{x:.1f},{y1:.1f} {x + r:.1f},{y1:.1f}H{x + larg - r:.1f}'
            f'Q{x + larg:.1f},{y1:.1f} {x + larg:.1f},{y1 + r:.1f}V{y0:.1f}Z"/>')


def _colonnes(jours, par_jour, linkedin):
    """Visites par jour : colonnes empilées, LinkedIn en encre, le reste en gris, 2 px de blanc entre les deux."""
    n = len(jours); W, H, g, b, h = 720, 210, 34, 24, 8
    pas = (W - g) / max(n, 1); larg = min(24, pas * 0.62); haut = max([par_jour.get(j, 0) for j in jours] + [1])
    etape = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000) if haut / s <= 4); plafond = etape * -(-haut // etape)
    y = lambda v: h + (H - b - h) * (1 - v / plafond); svg = []
    for k in range(0, plafond + 1, etape):
        svg.append(f'<line x1="0" x2="{W - g}" y1="{y(k):.1f}" y2="{y(k):.1f}" class="grille"/><text x="{W - g + 8}" y="{y(k) + 4:.1f}" class="axe">{nb(k)}</text>')   # échelle à droite, à côté des jours récents
    tous = 7 if n > 14 else 1
    for i, j in enumerate(jours):
        x = pas * i + (pas - larg) / 2; t, l = par_jour.get(j, 0), linkedin.get(j, 0); d = dt.date.fromisoformat(j)
        info = f"{d.day}/{d.month} : {t} visite{'s' if t > 1 else ''}, dont {l} depuis LinkedIn"
        svg.append(f'<g class="col" data-info="{e_(info)}"><rect x="{x - (pas - larg) / 2:.1f}" y="{h}" width="{pas:.1f}" height="{H - b - h}" fill="transparent"/>')
        if t:
            if l:                                      # LinkedIn en bas ; arrondi seulement s'il forme le haut de la colonne
                svg.append(_segment(x, larg, y(0), y(l), 'li', arrondi=(t == l)))
            if t > l:                                  # le reste au-dessus, séparé par 2 px de blanc
                svg.append(_segment(x, larg, y(l) - (2 if l else 0), y(t), 'autres', arrondi=True))
        svg.append('</g>')
        if (n - 1 - i) % tous == 0:                    # dates comptées depuis aujourd'hui : jamais deux étiquettes collées
            svg.append(f'<text x="{x + larg / 2:.1f}" y="{H - 6}" class="axe" text-anchor="middle">{d.day}/{d.month}</text>')
    svg.append(f'<line x1="0" x2="{W - g}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="base"/>')
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Visites par jour">{"".join(svg)}</svg>'


def page(periode='30'):
    nom_periode, n_jours = PERIODES.get(periode, PERIODES['30']); aujourdhui = dt.date.today()
    tout = lire()
    if n_jours is None:
        premier = min((dt.date.fromisoformat(e['t'][:10]) for e in tout), default=aujourdhui); n_jours = max(7, (aujourdhui - premier).days + 1)
    debut = aujourdhui - dt.timedelta(days=n_jours - 1); jours = [(debut + dt.timedelta(days=i)).isoformat() for i in range(n_jours)]
    ev = [e for e in tout if e['t'][:10] >= jours[0]]
    # une visite = un identifiant d'un jour ; sa provenance = celle de sa première page venue de l'extérieur
    visites = collections.OrderedDict()
    for e in ev:
        cle = (e['t'][:10], e['v']); s = visites.setdefault(cle, dict(jour=e['t'][:10], src=None, pays=e.get('pays', ''), mobile=e.get('mobile'), evts=set(), pages=0))
        s['evts'].add(e['e']); s['pages'] += e['e'] in ('vue', 'outil')
        if s['src'] is None and e['src'] != 'Site Relief':
            s['src'] = e['src']
    for s in visites.values():
        s['src'] = s['src'] or 'Direct ou application'
    V = list(visites.values()); nv = len(V)
    vues = sum(e['e'] in ('vue', 'outil') for e in ev); scans = [e for e in ev if e['e'] == 'essai']; demandes_ev = [e for e in ev if e['e'] == 'etude']
    auj = [s for s in V if s['jour'] == aujourdhui.isoformat()]
    par_jour = collections.Counter(s['jour'] for s in V); li = collections.Counter(s['jour'] for s in V if s['src'] == 'LinkedIn')
    sources = collections.Counter(s['src'] for s in V).most_common()
    scans_src = collections.Counter(s['src'] for s in V if 'essai' in s['evts'])
    pays = collections.Counter(s['pays'] or '?' for s in V).most_common(8)
    entonnoir = [('Visites', nv), ('Ont ouvert l’outil', sum('outil' in s['evts'] for s in V)), ('Ont fait un scan', sum('essai' in s['evts'] for s in V)),
                 ('Ont demandé une étude', sum('etude' in s['evts'] for s in V))]
    pages_vues = collections.Counter({'/': 'Accueil en français', '/en': 'Accueil en anglais', '/scan': 'Outil (carte)'}.get(e['p'], e['p']) for e in ev if e['e'] in ('vue', 'outil')).most_common()
    mobiles = sum(bool(s['mobile']) for s in V)
    try:
        demandes = json.loads((A.D / 'demandes_etude.json').read_text(encoding='utf8'))
    except (OSError, ValueError):
        demandes = []

    tuile = lambda nom, v, sous='': f'<div class="tuile"><span class="lib">{nom}</span><b>{nb(v)}</b><span class="sous">{sous}</span></div>'
    taux = lambda a, b: f'{round(100 * a / b)} % des visites' if b else '—'
    tuiles = (tuile('Visites', nv, f"dont {len(auj)} aujourd’hui") + tuile('Pages vues', vues, f"{vues / nv:.1f} par visite".replace('.', ',') if nv else '—')
              + tuile('Depuis LinkedIn', sum(li.values()), taux(sum(li.values()), nv)) + tuile('Scans réalisés', len(scans), taux(entonnoir[2][1], nv))
              + tuile('Demandes d’étude', len(demandes_ev), f"{len(demandes)} reçue{'s' if len(demandes) > 1 else ''} en tout"))
    lignes_scans = ''.join(f"<tr><td>{e_(x['t'][8:10] + '/' + x['t'][5:7] + ' ' + x['t'][11:16])}</td><td>{e_(x.get('lieu', '—'))}</td><td class='n'>{e_(x.get('logements', ''))}</td>"
                           f"<td>{e_(visites.get((x['t'][:10], x['v']), {}).get('src', ''))}</td><td>{e_(PAYS.get(x.get('pays'), x.get('pays') or '?'))}</td></tr>" for x in reversed(scans[-25:]))
    lignes_dem = ''.join(f"<tr><td>{e_(d.get('recue_le', ''))}</td><td>{e_(d.get('organisme', ''))}</td><td>{e_(d.get('territoire') or d.get('pays') or '')}</td>"
                         f"<td>{e_(d.get('projet', ''))}</td><td class='long'>{e_(d.get('besoin', ''))}</td>"
                         f"<td><a href='mailto:{e_(d.get('mail', ''))}?subject={e_(urllib.parse.quote('Votre demande d’étude Relief'))}'>{e_(d.get('mail', ''))}</a></td></tr>" for d in reversed(demandes))
    onglets = ''.join(f'<a href="/tableau?p={k}"{" aria-current=page" if k == periode else ""}>{v[0]}</a>' for k, v in PERIODES.items())
    chiffres_jours = ''.join(f'<tr><td>{j[8:]}/{j[5:7]}</td><td class="n">{par_jour.get(j, 0)}</td><td class="n">{li.get(j, 0)}</td></tr>' for j in reversed(jours))
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Relief · activité du site</title><meta http-equiv="refresh" content="120">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{{--encre:#17181a;--doux:#5b5e63;--trait:#e6e6e3;--fond:#fff;--gris:#c4c6c9;--papier:#f6f6f4}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--papier);color:var(--encre);font:400 15px/1.5 "Inter Tight","Segoe UI",system-ui,sans-serif}}
header{{background:var(--encre);color:#fff;padding:1.4rem clamp(1rem,4vw,2.5rem) 1.2rem;display:flex;flex-wrap:wrap;gap:1rem;align-items:end;justify-content:space-between}}
header h1{{margin:0;font-weight:600;font-size:1.35rem;letter-spacing:-.01em}}header p{{margin:.2rem 0 0;color:#b9bcc0;font-size:.85rem}}
nav{{display:flex;gap:.3rem}}nav a{{color:#fff;text-decoration:none;padding:.35rem .8rem;border-radius:999px;border:1px solid #44474c;font-size:.85rem}}nav a[aria-current]{{background:#fff;color:var(--encre);border-color:#fff}}
main{{padding:1.2rem clamp(1rem,4vw,2.5rem) 3rem;display:grid;gap:1rem;grid-template-columns:repeat(2,minmax(0,1fr));max-width:1200px}}
main>*{{min-width:0}}.graphe{{overflow-x:auto}}.graphe svg{{min-width:560px}}
.tuiles{{grid-column:1/-1;display:grid;grid-template-columns:repeat(auto-fit,minmax(10.5rem,1fr));gap:1rem}}
.tuile,section{{background:var(--fond);border:1px solid var(--trait);border-radius:14px;padding:1rem 1.15rem}}
.tuile{{display:flex;flex-direction:column;gap:.1rem}}.tuile .lib{{font-size:.85rem;color:var(--doux)}}.tuile b{{font-size:2rem;font-weight:600;letter-spacing:-.02em;line-height:1.15}}.tuile .sous{{font-size:.8rem;color:var(--doux)}}
section h2{{margin:0 0 .15rem;font-size:1rem;font-weight:600}}section .note{{margin:0 0 .8rem;color:var(--doux);font-size:.82rem}}.large{{grid-column:1/-1}}
svg{{width:100%;height:auto;display:block}}.grille{{stroke:var(--trait);stroke-width:1}}.base{{stroke:#9b9ea2;stroke-width:1}}.axe{{fill:var(--doux);font-size:12.5px;font-family:inherit}}
.li{{fill:var(--encre)}}.autres{{fill:var(--gris)}}.col:hover .li{{fill:#000}}.col:hover .autres{{fill:#a9acb0}}
.legende{{display:flex;gap:1.2rem;font-size:.82rem;color:var(--doux);margin:0 0 .6rem}}.legende i{{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:.4rem;vertical-align:-1px}}
.barre{{display:grid;grid-template-columns:minmax(7rem,38%) 1fr auto;gap:.7rem;align-items:center;padding:.28rem 0;font-size:.88rem}}.barre .nom{{overflow-wrap:anywhere}}
.piste{{height:12px}}.piste i{{display:block;height:100%;background:var(--encre);border-radius:0 4px 4px 0}}.barre:hover .piste i{{background:#000}}.val{{font-variant-numeric:tabular-nums;font-weight:500;min-width:2.5rem;text-align:right}}.pc{{color:var(--doux);font-weight:400}}
table{{width:100%;border-collapse:collapse;font-size:.85rem}}th{{text-align:left;font-weight:500;color:var(--doux);border-bottom:1px solid var(--trait);padding:.35rem .5rem .35rem 0}}td{{border-bottom:1px solid var(--trait);padding:.45rem .5rem .45rem 0;vertical-align:top}}
td.n{{text-align:right;font-variant-numeric:tabular-nums}}td.long{{max-width:26rem;white-space:pre-wrap}}td a{{color:var(--encre)}}.defile{{overflow-x:auto}}
.vide{{color:var(--doux);font-size:.88rem;margin:.3rem 0}}details{{margin-top:.6rem;font-size:.85rem}}summary{{cursor:pointer;color:var(--doux)}}
#info{{position:fixed;pointer-events:none;background:var(--encre);color:#fff;padding:.35rem .6rem;border-radius:8px;font-size:.8rem;opacity:0;transition:opacity .1s;z-index:9;max-width:16rem}}
.aide{{grid-column:1/-1;color:var(--doux);font-size:.82rem;margin:0}}.aide code{{background:#ececea;padding:.05rem .35rem;border-radius:5px}}
@media(max-width:52rem){{main{{grid-template-columns:1fr}}.tuiles{{grid-template-columns:repeat(2,minmax(0,1fr))}}.tuile b{{font-size:1.7rem}}.barre{{grid-template-columns:minmax(6rem,40%) 1fr auto}}}}
</style></head><body>
<header><div><h1>Activité du site relief.city</h1><p>{nom_periode} · mis à jour à {dt.datetime.now():%H:%M} · vos propres passages ne sont pas comptés</p></div><nav>{onglets}</nav></header>
<main>
<div class="tuiles">{tuiles}</div>
<section class="large"><h2>Visites par jour</h2><p class="note">Une visite = une personne, un jour donné.</p>
<div class="legende"><span><i style="background:var(--encre)"></i>Depuis LinkedIn</span><span><i style="background:var(--gris)"></i>Autres provenances</span></div>
<div class="graphe">{_colonnes(jours, par_jour, li)}</div>
<details><summary>Voir les chiffres jour par jour</summary><table><tr><th>Jour</th><th class="n">Visites</th><th class="n">Dont LinkedIn</th></tr>{chiffres_jours}</table></details></section>
<section><h2>D’où viennent les visiteurs</h2><p class="note">« Direct ou application » : adresse tapée, favori, ou lien ouvert depuis une messagerie ou une appli qui ne dit pas d’où elle vient. L’appli LinkedIn est reconnue.</p>
{_barres([(n, v, f"{v} visite{'s' if v > 1 else ''}, {scans_src.get(n, 0)} avec un scan") for n, v in sources], nv, True)}</section>
<section><h2>Du visiteur à la demande d’étude</h2><p class="note">Part des visites qui vont jusqu’à chaque étape.</p>
{_barres([(n, v, f"{v} visite{'s' if v > 1 else ''}") for n, v in entonnoir], nv, True)}</section>
<section><h2>Pays</h2><p class="note">Pays de connexion, d’après Cloudflare. {mobiles} visite{'s' if mobiles > 1 else ''} sur {nv} depuis un téléphone.</p>
{_barres([(PAYS.get(p, p), v, f"{v} visite{'s' if v > 1 else ''}") for p, v in pays], nv, True)}</section>
<section><h2>Pages vues</h2><p class="note">Chaque ouverture compte, même plusieurs fois par visite.</p>
{_barres([(n, v, f"{v} affichage{'s' if v > 1 else ''}") for n, v in pages_vues])}</section>
<section class="large"><h2>Derniers scans faits par les visiteurs</h2><p class="note">Les 25 plus récents de la période : ce qui intéresse les gens.</p>
{f'<div class="defile"><table><tr><th>Quand</th><th>Lieu</th><th class="n">Logements</th><th>Provenance</th><th>Pays</th></tr>{lignes_scans}</table></div>' if lignes_scans else '<p class="vide">Aucun scan sur la période.</p>'}</section>
<section class="large"><h2>Demandes d’étude</h2><p class="note">Toutes les demandes reçues, la plus récente en haut. Cliquer l’adresse pour répondre.</p>
{f'<div class="defile"><table><tr><th>Reçue le</th><th>Organisme</th><th>Territoire ou pays</th><th>Projet</th><th>Besoin</th><th>E-mail</th></tr>{lignes_dem}</table></div>' if lignes_dem else '<p class="vide">Aucune demande pour l’instant.</p>'}</section>
<p class="aide">Pour savoir ce qu’apporte chaque publication, ajoutez un marqueur au lien partagé : <code>relief.city/?src=linkedin</code>, <code>relief.city/?src=mail</code>, <code>relief.city/?src=salon-hlm</code>… Le nom apparaît tel quel dans « D’où viennent les visiteurs ».</p>
</main><div id="info" role="tooltip"></div>
<script>
for(const g of document.querySelectorAll('.graphe'))g.scrollLeft=g.scrollWidth;          // sur téléphone, les jours les plus récents d'abord
const info=document.getElementById('info');
document.addEventListener('pointermove',ev=>{{const c=ev.target.closest('[data-info]');if(!c){{info.style.opacity=0;return}}info.textContent=c.dataset.info;info.style.opacity=1;
 const x=Math.min(ev.clientX+14,innerWidth-info.offsetWidth-8),y=ev.clientY-info.offsetHeight-12;info.style.left=x+'px';info.style.top=(y<4?ev.clientY+18:y)+'px'}});
</script></body></html>'''
