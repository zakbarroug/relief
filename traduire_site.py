"""Construit la page d'accueil anglaise (site_relief/relief_en.html) à partir de la page française.

    python traduire_site.py

La page anglaise reprend telle quelle la mise en page, l'ouverture en vidéo et l'animation de la page française.
Seuls changent les textes (table PAIRES) et quatre blocs : le scan devient une demande d'étude, les chiffres de
l'Insee deviennent une explication sans pays, la méthode devient l'étude de cas France, le bloc final renvoie au
formulaire. Si un texte français de la table n'est plus dans la page, le script s'arrête et le nomme : il faut
alors mettre la table à jour. Le serveur relance ce script tout seul quand la page française change.
"""
from pathlib import Path
import re, sys

SITE = Path(__file__).resolve().parent / 'site_relief'
B = chr(92)          # la barre oblique inversée des chaînes JavaScript de la page

# ---------------------------------------------------------------- blocs propres à la version anglaise
DEMANDE = '''<section class="photo hx-scan" id="demande"><div class="w hero">
<h2>Request a study for your city.</h2>
<p>The live scan runs on France, where the method was built and tested. For any other country, we apply it as a tailored study, starting with a review of the data your country publishes.</p>
<form class="scan etude" id="etude">
<label>Country<input id="et-pays" required maxlength="60" autocomplete="country-name" placeholder="e.g. Morocco"></label>
<label>Organisation<input id="et-organisme" required maxlength="120" autocomplete="organization" placeholder="e.g. city housing department"></label>
<label class="large">What you would like to know<textarea id="et-besoin" required maxlength="1500" rows="3" placeholder="The city or site, the housing planned, the question you want answered"></textarea></label>
<label class="large">Work e-mail<input id="et-mail" type="email" required maxlength="120" autocomplete="email" placeholder="name@organisation.org"></label>
<button id="et-go" type="submit">Send request</button>
<p class="petit" id="et-etat" aria-live="polite">Your request reaches us directly. It is only used to reply to you.</p></form>
</div></section>'''

PHENOMENE = '''<section id="phenomene"><div class="w">
<h2>What is residential segregation?</h2>
<p class="amorce">The uneven distribution of households between the neighbourhoods of a city, most often by income.</p>
<div class="deux hautes">
<div><h3 class="grand">Where housing gets built shapes it for decades</h3>
<p>Affordable housing tends to go where land is cheapest. That is often where low-income households already live, or far from jobs, transport and services.</p>
<p>Each programme makes sense on its own. Added up, they can turn a neighbourhood into one that households leave as soon as they can afford to.</p></div>
<div><h3 class="grand">Where Relief comes from: Tamesna</h3>
<p>Tamesna is a new town outside Rabat, Morocco, planned to house 250,000 people in affordable homes. The homes arrived ahead of the roads, transport and public services meant to surround them. In 2013 the government launched a recovery plan to catch up.</p>
<p>Relief asks the question earlier. Before the first building goes up: what became of the neighbourhoods that looked like this one?</p></div>
</div>
</div></section>'''

# Les cinq barres viennent de donnees/effets.csv (colonne forte_hausse_pct, par poids du programme) ; n = nombre d'opérations du groupe
FRANCE = '''<section id="france" class="gris"><div class="w">
<h2>France, our test country.</h2>
<p class="def">France publishes what the method needs: household incomes on a 200-metre grid, and a register of every social home with its delivery date. We used both to test the idea on a whole country.</p>
<div class="cas">
<ul class="faits">
<li><b>2.47M</b><span>200-metre cells covering mainland France, measured at four dates between 2015 and 2021.</span></li>
<li><b>4,507</b><span>social-housing programmes delivered between 2016 and 2019, each followed for six years and compared with similar places where nothing was built.</span></li>
<li><b>&lt; 1 s</b><span>for the live tool to turn a French address into a full diagnostic.</span></li>
</ul>
<div class="mesure"><h3 class="grand">The heavier the programme, the more often poverty rose sharply around it</h3>
<ul class="barres">
<li tabindex="0" data-n="994 programmes"><span>Under 2% of nearby households</span><div><i style="--v:5.2"></i><b>5%</b></div></li>
<li tabindex="0" data-n="1,505 programmes"><span>2 to 5%</span><div><i style="--v:11"></i><b>11%</b></div></li>
<li tabindex="0" data-n="1,092 programmes"><span>5 to 10%</span><div><i style="--v:18.1"></i><b>18%</b></div></li>
<li tabindex="0" data-n="655 programmes"><span>10 to 20%</span><div><i style="--v:27.3"></i><b>27%</b></div></li>
<li tabindex="0" data-n="261 programmes"><span>Over 20%</span><div><i style="--v:44.4"></i><b>44%</b></div></li>
</ul>
<p class="leg">Share of programmes followed, six years on, by a rise in the neighbourhood’s poverty rate at least 3 points above that of comparable places with no programme. A programme’s weight is its number of social homes, as a share of the households living within 500 metres.</p></div>
<p class="autres">Two other results held up. Among programmes weighing more than 10% of nearby households, a sharp rise followed 38% of those with no intermediate housing, against 18% of those with at least 30%. And programmes built between 300 metres and 1 kilometre from an existing poverty cluster were absorbed into it within six years in 19% of cases, against 12% of similar places at the same distance where nothing was built.</p>
</div>
<p class="note">These are associations measured against matched control places, not proof of cause. Part of the rise is mechanical: the households who move into social housing have modest incomes.</p>
<p class="suite"><a href="/scan" hreflang="fr">Try the live tool on a French address</a> (interface in French).</p>
</div></section>'''

CONTACT = '''<section class="photo fin" id="contact"><div class="w"><h2>Every territory deserves an analysis built for it.</h2>
<p>City governments, housing agencies, developers and funders: we help you weigh the social and territorial stakes of your affordable-housing projects.</p>
<p>What we can measure depends on the data your country publishes. Every study starts with a review of that data, at no cost, so you know what is possible before you commit.</p>
<p><a class="btn" href="#demande">Request a tailored study</a></p>
</div></section>'''

SCRIPT = '''<script>
(function(){const $=id=>document.getElementById(id),f=$('etude'),e=$('et-etat'),go=$('et-go');if(!f)return;
// Les boutons « Request a study » mènent au formulaire et placent le curseur dans son premier champ
document.querySelectorAll('a[href="#demande"]').forEach(a=>a.addEventListener('click',()=>setTimeout(()=>$('et-pays').focus({preventScroll:true}),700)));
f.addEventListener('submit',async ev=>{ev.preventDefault();go.disabled=true;e.textContent='Sending…';
const v=id=>$(id).value.trim(),d={langue:'en',pays:v('et-pays'),organisme:v('et-organisme'),besoin:v('et-besoin'),mail:v('et-mail')};
try{const r=await fetch('/etude',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}),j=await r.json();
if(j.erreur){e.textContent=j.erreur;go.disabled=false}else{f.querySelectorAll('label,button').forEach(x=>x.hidden=true);e.textContent='Thank you. We will reply within a few days at the address you gave.'}}
catch(err){e.textContent='Sending failed. Please try again in a moment.';go.disabled=false}})})();
</script>'''

STYLE = '''
/* ===== Version anglaise : demande d'étude et étude de cas France ===== */
.hx-scan h2{max-width:20ch;margin-bottom:0}
.faits{list-style:none;margin:0;padding:0;display:grid;gap:1.7rem}
.faits li{display:grid;grid-template-columns:7.5rem 1fr;gap:1.2rem;align-items:baseline}
.faits b{font-size:2rem;font-weight:600;letter-spacing:-.02em;line-height:1;font-variant-numeric:tabular-nums;white-space:nowrap}
.faits span{color:var(--doux);font-size:.97rem}
@media(max-width:480px){.faits li{grid-template-columns:1fr;gap:.3rem}}
.barres{list-style:none;margin:1.3rem 0 0;padding:0;display:grid;gap:.9rem}
.barres li{display:grid;gap:.3rem;position:relative;border-radius:6px}
.barres li:focus-visible{outline:2px solid var(--encre);outline-offset:5px}
.barres span{font-size:.9rem;color:var(--doux);line-height:1.35}
.barres div{display:flex;align-items:center;gap:.6rem}
.barres i{display:block;flex:none;height:1.5rem;width:calc((100% - 3.6rem)*var(--v)/46);min-width:4px;border-radius:0 4px 4px 0;background:var(--pauvre)}
.barres b{font-weight:600;font-size:1.05rem;font-variant-numeric:tabular-nums;white-space:nowrap}
.barres li::after{content:attr(data-n);position:absolute;right:0;top:0;font-size:.82rem;line-height:1.5;color:var(--doux);opacity:0;transition:opacity .2s cubic-bezier(.16,1,.3,1)}
.barres li:hover::after,.barres li:focus-visible::after{opacity:1}
.cas{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-areas:"faits mesure" "autres mesure";gap:2.6rem clamp(1.5rem,5vw,4.5rem);align-items:start;margin-bottom:2.4rem}
.cas .faits{grid-area:faits}.cas .mesure{grid-area:mesure;min-width:0}.cas .autres{grid-area:autres;margin:0;color:var(--doux)}
@media(max-width:760px){.cas{grid-template-columns:minmax(0,1fr);grid-template-areas:"faits" "mesure" "autres"}}
.suite{margin:1.6rem 0 0}.suite a{font-weight:600}
@media(prefers-reduced-motion:reduce){.barres li::after{transition:none}}
'''

# ---------------------------------------------------------------- blocs français remplacés : (nom, début, fin, remplaçant)
BLOCS = [
    ('le scan', '<section class="photo hx-scan" id="scanner">', '</section>', DEMANDE),
    ('la fiche de l\u2019essai', '<section id="essai" hidden>', '</section>', ''),
    ('le phénomène', '<section id="phenomene">', '</section>', PHENOMENE),
    ('la méthode', '<section id="outil" class="gris">', '</section>', FRANCE),
    ('le contact', '<section class="photo fin" id="contact">', '</section>', CONTACT),
]
DEBUT_SCRIPT = "(function(){const $=id=>document.getElementById(id),F=$('e-form')"          # le script du scan et du formulaire français

# ---------------------------------------------------------------- textes : (français, anglais). Espaces et apostrophes sont comparés sans tenir compte de leur typographie.
PAIRES = [
    ('<a class="saut" href="#e-form">Aller au scan</a>', '<a class="saut" href="#demande">Skip to the study request</a>'),
    ('<a href="#phenomene">Qu’est-ce que la ségrégation résidentielle ?</a><a href="#outil">Comment on s’y prend</a>',
     '<a href="#phenomene">What is residential segregation?</a><a href="#france">France, our test country</a>'),
    ('<a class="hx-pill lang" href="/en?langue=en" hreflang="en" lang="en" aria-label="English version">EN</a><a class="hx-pill" href="#contact">Contact</a><a class="hx-pill lime" href="#e-form">Scanner ce terrain</a>',
     '<a class="hx-pill lang" href="/?langue=fr" hreflang="fr" lang="fr" aria-label="Version française">FR</a><a class="hx-pill lime" href="#demande">Request a study</a>'),
    ('Avant de construire ici,<br> découvrez ce qui s’est passé ailleurs.', 'Before you build here,<br> see what happened elsewhere.'),
    ('Identifiez les territoires jumeaux de votre projet. Découvrez les programmes qui y ont été réalisés et comment la mixité sociale et les conditions de vie des habitants ont évolué.',
     'Find the twin neighbourhoods of your project. See which housing programmes were built there, and how social mix and living conditions changed afterwards.'),
    ('<span>Comment on s’y prend<svg', '<span>How it works<svg'),
    # les cinq étapes de l'ouverture
    ('On part de votre terrain', 'We start from your site'),
    ('Une adresse ou un contour dessiné sur la carte, et le programme envisagé : combien de logements, de quel type.',
     'An address or an outline drawn on the map, and the programme you have in mind: how many homes, of which type.'),
    ('On mesure tout ce qui l’entoure', 'We measure everything around it'),
    ('Dans un rayon de 500 mètres : qui habite là, combien de logements sociaux, quelles copropriétés, quels équipements, quels transports, quels emplois, et l’évolution du quartier depuis dix ans. On regarde aussi s’il touche un cluster de pauvreté, c’est-à-dire un ensemble d’îlots voisins où les ménages à bas revenus sont déjà concentrés.',
     'Within 500 metres: who lives there, how much social housing, which condominiums, which services, transport and jobs, and how the neighbourhood has changed over ten years. We also check whether it touches a poverty cluster, a group of adjacent blocks where low-income households are already concentrated.'),
    ('On cherche les quartiers jumeaux', 'We look for its twin neighbourhoods'),
    ('Parmi 4 507 opérations de logement social déjà livrées en France, on retient celles posées dans des quartiers qui avaient le même profil que le vôtre.',
     'Among the housing programmes already delivered, we keep those built in neighbourhoods that had the same profile as yours. In France, our test country, the catalogue holds 4,507 of them.'),
    ('On regarde ce qu’ils sont devenus', 'We look at what became of them'),
    ('Avant, après, et par rapport à des quartiers de même profil où rien n’a été construit. C’est ce qui sépare l’effet du programme de la tendance générale.',
     'Before, after, and against neighbourhoods of the same profile where nothing was built. That is what separates the effect of the programme from the general trend.'),
    ('On vous rend un diagnostic détaillé', 'You get a detailed diagnostic'),
    ('Des points d’attention classés en alerte, vigilance ou favorable, chacun avec ses chiffres et des exemples réels, cités par commune et par rue.',
     'Points of attention ranked as alert, watch or favourable, each with its figures and real examples, named by town and street.'),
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
    for nom, debut, fin, neuf in BLOCS:
        i = s.find(debut); j = s.find(fin, i)
        if i < 0 or j < 0:
            raise SystemExit(f'Bloc introuvable dans relief.html ({nom}) : {debut}')
        s = s[:i] + neuf + s[j + len(fin):]
    i = s.find(DEBUT_SCRIPT); a = s.rfind('<script>', 0, i); b = s.find('</script>', i)
    if min(i, a, b) < 0:
        raise SystemExit('Script du scan introuvable dans relief.html')
    s = s[:a] + SCRIPT + s[b + len('</script>'):]
    for fr, en in PAIRES:
        s, n = re.subn(motif(fr), lambda _: en, s)
        if not n:
            raise SystemExit(f'Texte français introuvable dans relief.html : {fr[:90]}')
    if '</style>' not in s:
        raise SystemExit('Feuille de style introuvable dans relief.html')
    s = s.replace('</style>', STYLE + '</style>', 1)
    reste = sorted(set(re.findall(r'[^\s<>]*[àâçéèêëîïôùûœÀÉÈÊÔ][^\s<>]*', texte_visible(s))))
    if reste:
        raise SystemExit('Du texte français reste dans la page anglaise : ' + ', '.join(reste[:12]))
    s = '<!-- Page construite par traduire_site.py à partir de relief.html : ne pas la modifier à la main -->\n' + s
    (SITE / 'relief_en.html').write_text(s, encoding='utf8', newline='\n')
    return len(s)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    n = construire(); print('Page anglaise écrite : site_relief/relief_en.html, ' + f'{n:,}'.replace(',', ' ') + ' caractères')
