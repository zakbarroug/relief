"""Construit la page d'accueil anglaise (site_relief/relief_en.html) à partir de la page française.

    python traduire_site.py

La page anglaise est la page française entière, traduite : même mise en page, mêmes blocs, mêmes formulaires.
Seuls changent les textes (table PAIRES). L'outil de scan et la fiche restent en français, la page le dit.
Si un texte français de la table n'est plus dans la page, le script s'arrête et le nomme : il faut alors mettre
la table à jour. Le serveur relance ce script tout seul quand la page française change.
"""
from pathlib import Path
import re, sys

SITE = Path(__file__).resolve().parent / 'site_relief'
B = chr(92)          # la barre oblique inversée des chaînes JavaScript de la page

# ---------------------------------------------------------------- textes : (français, anglais). Espaces et apostrophes sont comparés sans tenir compte de leur typographie.
# Les textes longs passent avant les courts qu'ils contiennent.
PAIRES = [
    # films tournés dans l'outil en anglais
    ('aria-label="Relief sur LinkedIn"', 'aria-label="Relief on LinkedIn"'),
    ('photos/ouverture-nuit.mp4', 'photos/ouverture-nuit-en.mp4'), ('photos/ouverture-nuit.jpg', 'photos/ouverture-nuit-en.jpg'),
    ('photos/demo-outil.mp4', 'photos/demo-outil-en.mp4'), ('photos/demo-outil.jpg', 'photos/demo-outil-en.jpg'),
    # ouverture
    ('<a class="saut" href="#e-form">Aller au scan</a>', '<a class="saut" href="#e-form">Skip to the scan</a>'),
    ('<a href="#phenomene">Qu’est-ce que la ségrégation résidentielle ?</a><a href="#outil">Comment on s’y prend</a>',
     '<a href="#phenomene">What is residential segregation?</a><a href="#outil">How it works</a>'),
    ('<a class="ov-b fin" href="/en?langue=en" hreflang="en" lang="en" aria-label="English version">EN</a><a class="ov-b fin" href="#contact">Contact</a><a class="ov-b plein" href="#e-form">Scanner ce terrain</a>',
     '<a class="ov-b fin" href="/?langue=fr" hreflang="fr" lang="fr" aria-label="Version française">FR</a><a class="ov-b fin" href="#contact">Contact</a><a class="ov-b plein" href="#e-form">Scan this site</a>'),
    ('<a class="ov-b plein grand" href="#e-form">Scanner ce terrain</a><a class="ov-b fin grand" href="#outil">Comment on s’y prend</a>',
     '<a class="ov-b plein grand" href="#e-form">Scan this site</a><a class="ov-b fin grand" href="#outil">How it works</a>'),
    ('Avant de construire ici,<br> découvrez ce qui s’est passé ailleurs.', 'Before you build here,<br> see what happened elsewhere.'),
    ('Identifiez les territoires jumeaux de votre projet. Découvrez les programmes qui y ont été réalisés et comment la mixité sociale et les conditions de vie des habitants ont évolué.',
     'Find the twin neighbourhoods of your project. See which housing programmes were built there, and how social mix and living conditions changed afterwards.'),
    ('L’outil Relief : les quartiers jumeaux d’un terrain d’Argenteuil apparaissent sur la carte, puis la vue plonge sur deux d’entre eux avec leurs chiffres.',
     'The Relief tool: the twin neighbourhoods of a site in Argenteuil, near Paris, appear on the map, then the view dives onto two of them with their figures.'),
    ("'Lire':'Pause'", "'Play':'Pause'"),
    # le scan
    ('Adresse du terrain<input', 'Site address<input'),
    ('Logements sociaux prévus<input', 'Social homes planned<input'),
    ('placeholder="ex. 80"', 'placeholder="e.g. 80"'),
    ('Dont intermédiaires<input', 'Of which intermediate<input'),
    ('En accession<input', 'Homes for sale<input'),
    ('>Scanner ce terrain</button>', '>Scan this site</button>'),
    ('ou décrivez votre projet en une phrase', 'or describe your project in one sentence'),
    ('Votre projet, avec son adresse<input', 'Your project, with its address (in French for now)<input'),
    ('placeholder="ex. 120 logements dont 30 % d’intermédiaire, allée de Gagny à Clichy-sous-Bois"', 'placeholder="120 logements dont 30 % d’intermédiaire, allée de Gagny à Clichy-sous-Bois"'),
    ('>Scanner</button>', '>Scan</button>'),
    ('Ou choisissez le terrain sur la carte, ou dessinez-le', 'Or pick the site on the map, or draw it'),
    ('Scans gratuits pendant le lancement, sans inscription, en France métropolitaine. L’adresse sert au calcul ; les données du scan sont effacées après deux jours.',
     'Free scans during launch, no sign-up, for sites in mainland France. The address is only used for the calculation; scan data is deleted after two days.'),
    ("location.href='/scan?'+new URLSearchParams({", "location.href='/scan?langue=en&'+new URLSearchParams({"),
    ('<a href="/scan" class="vers-carte">', '<a href="/scan?langue=en" class="vers-carte">'),
    ('<h2>Votre fiche</h2>', '<h2>Your diagnostic</h2>'),
    ('title="Fiche du terrain"', 'title="Site diagnostic"'),
    ('L’adresse du terrain sert uniquement au calcul ; les données du scan sont effacées après deux jours.', 'The site address is only used for the calculation; scan data is deleted after two days.'),
    # le phénomène
    ('<h2>Qu’est-ce que la ségrégation résidentielle ?</h2>', '<h2>What is residential segregation?</h2>'),
    ('Selon l’Insee, la ségrégation résidentielle se traduit par « une répartition inégale des habitants entre les différents quartiers notamment selon le niveau de vie ».',
     'According to Insee, the French statistics office, residential segregation shows as “an uneven distribution of residents between neighbourhoods, notably by standard of living”.'),
    ('Le parc social loge surtout des ménages à bas revenus', 'Social housing mostly houses low-income households'),
    ('34 ménages sur 100 sous le seuil de pauvreté dans le parc social', '34 households in 100 below the poverty line in social housing'),
    ('14 ménages sur 100 sous le seuil de pauvreté dans l’ensemble de la population', '14 households in 100 below the poverty line in the whole population'),
    ('<span>dans le parc social</span>', '<span>in social housing</span>'),
    ('<span>dans l’ensemble de la population</span>', '<span>in the whole population</span>'),
    ('Ménages sous le seuil de pauvreté, sur cent.', 'Households below the poverty line, per hundred.'),
    ('Mais il est concentré dans certains quartiers', 'But it is concentrated in certain neighbourhoods'),
    ('45 logements sociaux sur 100 à déplacer aujourd’hui, 54 en 2006', '45 social homes in 100 would have to move today, 54 in 2006'),
    ('<span>des logements sociaux à déplacer pour une répartition égale</span>', '<span>of social homes would have to move for an even spread</span>'),
    ('En plus clair, le niveau de 2006 : 54 %.', 'In lighter shade, the 2006 level: 54%.'),
    ('Mieux répartir ses locataires ferait reculer la ségrégation', 'Spreading its tenants more evenly would reduce segregation'),
    ('La ségrégation baisserait de 14 %', 'Segregation would fall by 14%'),
    ('<span>de ségrégation, si les locataires étaient répartis sans distinction de revenus</span>', '<span>segregation, if tenants were spread regardless of income</span>'),
    ('En clair, la part qui disparaîtrait.', 'In lighter shade, the share that would disappear.'),
    ('Source : Insee Analyses n° 121, juin 2026, sur les 34 agglomérations de plus de 200 000 habitants.', 'Source: Insee Analyses No. 121, June 2026, on the 34 French urban areas of more than 200,000 inhabitants.'),
    ('Lire l’étude de l’Insee', 'Read the Insee study (in French)'),
    ('class="nb">34 %</b>', 'class="nb">34%</b>'), ('class="nb">14 %</b>', 'class="nb">14%</b>'), ('class="nb">45 %</b>', 'class="nb">45%</b>'), ('class="nb">−14 %</b>', 'class="nb">−14%</b>'),
    # comment on s'y prend
    ('<h2>Comment on s’y prend.</h2>', '<h2>How it works.</h2>'),
    ('Un scan filmé dans l’outil : l’adresse et le programme sont saisis, la fiche de diagnostic s’ouvre, puis les quartiers jumeaux s’affichent sur la carte, colorés selon leur évolution.',
     'A scan filmed in the tool: the address and the programme are entered, the diagnostic opens, then the twin neighbourhoods appear on the map, coloured by how they changed.'),
    ('Un vrai scan, filmé dans l’outil : 120 logements avenue Jean Jaurès, à Argenteuil. La fiche de diagnostic s’ouvre, puis les quartiers jumeaux s’affichent sur la carte. C’est ce que vous recevez.',
     'A real scan, filmed in the tool: 120 homes on avenue Jean Jaurès in Argenteuil, near Paris. The diagnostic opens, then the twin neighbourhoods appear on the map. This is what you receive.'),
    ('aria-label="Ce que le scan mesure"', 'aria-label="What the scan measures"'),
    ('<li>Revenus des ménages</li><li>Cluster de pauvreté</li><li>Logement social</li><li>Copropriétés anciennes</li><li>Transports</li><li>Écoles, santé, culture</li><li>Emplois</li>',
     '<li>Household incomes</li><li>Poverty cluster</li><li>Social housing</li><li>Older condominiums</li><li>Transport</li><li>Schools, health, culture</li><li>Jobs</li>'),
    ('On part de votre terrain', 'We start from your site'),
    ('Une adresse ou un contour dessiné sur la carte, et le programme envisagé : combien de logements, de quel type.',
     'An address or an outline drawn on the map, and the programme you have in mind: how many homes, of which type.'),
    ('On mesure tout ce qui l’entoure', 'We measure everything around it'),
    ('Dans un rayon de 500 mètres : qui habite là, combien de logements sociaux, quelles copropriétés, quels équipements, quels transports, quels emplois, et l’évolution du quartier depuis dix ans. On regarde aussi s’il touche un cluster de pauvreté, c’est-à-dire un ensemble d’îlots voisins où les ménages à bas revenus sont déjà concentrés.',
     'Within 500 metres: who lives there, how much social housing, which condominiums, which services, transport and jobs, and how the neighbourhood has changed over ten years. We also check whether it touches a poverty cluster, a group of adjacent blocks where low-income households are already concentrated.'),
    ('On cherche les quartiers jumeaux', 'We look for its twin neighbourhoods'),
    ('Parmi 4 507 opérations de logement social déjà livrées en France, on retient celles posées dans des quartiers qui avaient le même profil que le vôtre.',
     'Among 4,507 social-housing programmes already delivered in France, we keep those built in neighbourhoods that had the same profile as yours.'),
    ('On regarde ce qu’ils sont devenus', 'We look at what became of them'),
    ('Avant, après, et par rapport à des quartiers de même profil où rien n’a été construit. C’est ce qui sépare l’effet du programme de la tendance générale.',
     'Before, after, and against neighbourhoods of the same profile where nothing was built. That is what separates the effect of the programme from the general trend.'),
    ('On vous rend un diagnostic détaillé', 'You get a detailed diagnostic'),
    ('Des points d’attention classés en alerte, vigilance ou favorable, chacun avec ses chiffres et des exemples réels, cités par commune et par rue.',
     'Points of attention ranked as alert, watch or favourable, each with its figures and real examples, named by town and street.'),
    # le contact
    ('Chaque territoire mérite une analyse à sa mesure.', 'Every territory deserves an analysis built for it.'),
    ('Collectivités, bailleurs sociaux et aménageurs, nous vous accompagnons dans l’évaluation des enjeux sociaux et territoriaux de vos projets de logement abordable.',
     'Local authorities, social landlords and developers: we help you weigh the social and territorial stakes of your affordable-housing projects.'),
    ('Demander une étude personnalisée', 'Request a tailored study'),
    ('Ou écrivez-nous directement :', 'Or write to us directly:'),
    ('Type d’organisme<select', 'Type of organisation<select'),
    ('<option value="" disabled selected>Choisir</option><option>Collectivité</option><option>Bailleur social</option><option>Aménageur</option><option>Promoteur</option><option>Service de l’État</option><option>Autre</option>',
     '<option value="" disabled selected>Choose</option><option>Local authority</option><option>Social landlord</option><option>Urban developer</option><option>Property developer</option><option>Government department</option><option>Other</option>'),
    ('Territoire concerné<input', 'Area concerned<input'),
    ('placeholder="commune, quartier, intercommunalité"', 'placeholder="town, neighbourhood, metropolitan area"'),
    ('Nature du projet<input', 'The project<input'),
    ('placeholder="ex. 120 logements sociaux sur une friche"', 'placeholder="e.g. 120 social homes on a brownfield site"'),
    ('Besoin ou problématique<textarea', 'What you need<textarea'),
    ('placeholder="Ce que vous cherchez à savoir ou à sécuriser"', 'placeholder="What you want to know or to secure"'),
    ('Adresse e-mail professionnelle<input', 'Work e-mail<input'),
    ('placeholder="prenom.nom@organisme.fr"', 'placeholder="name@organisation.org"'),
    ('>Envoyer la demande</button>', '>Send request</button>'),
    ('Votre demande nous parvient directement. Elle n’est utilisée que pour vous répondre.', 'Your request reaches us directly. It is only used to reply to you.'),
    ("e.textContent='Envoi…'", "e.textContent='Sending…'"),
    ('if(j.erreur){e.textContent=j.erreur;', "if(j.erreur){e.textContent='Please fill in every field, with a valid e-mail address.';"),
    ("'Merci. Nous revenons vers vous sous quelques jours à l’adresse indiquée.'", "'Thank you. We will reply within a few days at the address you gave.'"),
    ("'L’envoi a échoué. Réessayez dans un instant.'", "'Sending failed. Please try again in a moment.'"),
    # l'animation
    ('Préserver les équilibres sociaux du territoire', 'Protect the social balance of a neighbourhood'),
    ('En étudiant les opérations réalisées dans des contextes comparables, Relief vous aide à identifier les facteurs de fragilisation d’un territoire et les conditions favorables à son développement.',
     'By studying programmes built in comparable settings, Relief helps you identify what weakens a neighbourhood and what helps it thrive.'),
    ('>Empreinte</text>', '>Footprint</text>'),
    ('id="c-et">Résultat</div>', 'id="c-et">Result</div>'),
    ('id="c-ad">L’empreinte du quartier</div>', 'id="c-ad">The neighbourhood’s footprint</div>'),
    ('Tout ce qui le caractérise, réuni en une seule forme.', 'Everything that defines it, gathered in a single shape.'),
    ('Animation de principe : les quartiers montrés sont inventés.', 'Illustrative animation: the neighbourhoods shown are invented.'),
    ("['Revenus des ménages','Cluster de pauvreté','Logement social','Copropriétés anciennes','Transports','Écoles, santé, culture','Emplois']",
     "['Household incomes','Poverty cluster','Social housing','Older condominiums','Transport','Schools, health, culture','Jobs']"),
    ("'Votre terrain','Un quartier, un projet de logements'", "'Your site','A neighbourhood, a housing project'"),
    ("'On mesure le voisinage'", "'Measuring the surroundings'"),
    ("'Résultat',\"L'empreinte du quartier\"", "'Result','The neighbourhood’s footprint'"),
    ("'Le rapprochement'", "'The match'"),
    ("'Des milliers d" + B + "'opérations déjà livrées'", "'Thousands of programmes already delivered'"),
    ("'On cherche les quartiers qui avaient la même empreinte avant qu" + B + "'on y construise.'", "'We look for neighbourhoods that had the same footprint before anything was built there.'"),
    ("'Deux quartiers avaient la même empreinte'", "'Two neighbourhoods had the same footprint'"),
    ("\"Ce qu'on y a construit\"", "'What was built there'"),
    ("'Deux programmes différents'", "'Two different programmes'"),
    ("'À gauche, un grand programme social, seul. À droite, un programme mixte, accompagné de logements privés (en sombre).'",
     "'On the left, a large social-housing programme on its own. On the right, a mixed programme built alongside private homes (in dark).'"),
    ("'Quelques années plus tard'", "'A few years later'"),
    ("'Deux histoires différentes'", "'Two different stories'"),
    ("\"À gauche, en rouge, les ménages à bas revenus se sont concentrés. À droite, le quartier a gardé sa mixité.\"",
     "'On the left, in red, low-income households have concentrated. On the right, the neighbourhood has kept its social mix.'"),
    ("'Lecture':'Pause'", "'Play':'Pause'"),
]


def motif(fr):
    """Le texte français en expression régulière : toute espace (ordinaire, insécable, fine) et toute apostrophe (droite, courbe) conviennent."""
    m = re.escape(fr).replace(B + ' ', ' ')
    m = re.sub("['\u2019]", lambda _: "['\u2019]", m)
    return re.sub('[ \u00a0\u202f]', lambda _: '[ \u00a0\u202f]', m)


def texte_visible(page):
    """Ce que lit le visiteur : la page sans styles, scripts, dessins ni balises."""
    page = re.sub(r'<(style|script|svg)\b.*?</\1>', ' ', page, flags=re.S)
    return re.sub(r'<[^>]+>', ' ', page)


def construire():
    s = (SITE / 'relief.html').read_text(encoding='utf8')
    for fr, en in PAIRES:
        s, n = re.subn(motif(fr), lambda _: en, s)
        if not n:
            raise SystemExit(f'Texte français introuvable dans relief.html : {fr[:90]}')
    reste = sorted(set(re.findall(r'[^\s<>]*[àâçéèêëîïôùûœÀÉÈÊÔ][^\s<>]*', texte_visible(s))))
    reste = [m for m in reste if m.strip('.,;:') not in ('Jaurès',)]          # noms propres
    if reste:
        raise SystemExit('Du texte français reste dans la page anglaise : ' + ', '.join(reste[:12]))
    s = '<!-- Page construite par traduire_site.py à partir de relief.html : ne pas la modifier à la main -->\n' + s
    (SITE / 'relief_en.html').write_text(s, encoding='utf8', newline='\n')
    return len(s)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    n = construire(); print('Page anglaise écrite : site_relief/relief_en.html, ' + f'{n:,}'.replace(',', ' ') + ' caractères')
