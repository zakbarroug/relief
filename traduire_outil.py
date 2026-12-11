"""La page de l'outil (interface_page.html) en anglais : mêmes écrans, mêmes scripts, textes traduits.

La page anglaise n'est pas un fichier : le serveur la construit à la demande avec page_en(), à partir de la page française.
Si un texte français de la table n'est plus dans la page, la construction s'arrête et le nomme : il faut alors mettre la table à jour.
Les messages d'erreur que le serveur renvoie en français sont traduits par erreur_en().
"""
import re

# (français, anglais) ; les textes longs passent avant les courts qu'ils contiennent
PAIRES = [
    ('<html lang="fr">', '<html lang="en">'),
    ('<title>Relief · scan de terrain</title>', '<title>Relief · site scan</title>'),
    ('<span>Scan de terrain</span><small>France métropolitaine</small></div><h1>Relief, scan de terrain</h1>', '<span>Site scan</span><small>Mainland France</small></div><h1>Relief, site scan</h1>'),
    ('id="contour" type="button">Dessiner le terrain</button>', 'id="contour" type="button">Draw the site</button>'),
    ('id="effacer" type="button">Effacer</button>', 'id="effacer" type="button">Clear</button>'),
    ('id="fond-carte" type="button">Photo aérienne</button>', 'id="fond-carte" type="button">Aerial photo</button>'),
    ('id="ouvrir" type="button">Ouvrir la fiche</button>', 'id="ouvrir" type="button">Open the diagnostic</button>'),
    ('hidden>Voir les quartiers jumeaux</button>', 'hidden>See the twin neighbourhoods</button>'),
    ('tabindex="-1">Quartiers jumeaux</h2>', 'tabindex="-1">Twin neighbourhoods</h2>'),
    ('Des opérations déjà livrées dans des quartiers qui ressemblaient au vôtre. La couleur compare l’évolution de la part de ménages à bas revenus, de 2015 à 2021, à celle de lieux témoins sans programme. Forte hausse : plus de 3 points au-dessus. Seuls les quartiers proches du vôtre sur chacun des indicateurs comparés sont montrés.',
     'Programmes already delivered in neighbourhoods that resembled yours. The colour compares the change in the share of low-income households, from 2015 to 2021, with that of control places with no programme. Sharp rise: more than 3 points above. Only neighbourhoods close to yours on every indicator compared are shown.'),
    ('aria-label="Niveaux affichés sur la carte"', 'aria-label="Levels shown on the map"'),
    ('Cet exemple est raconté en détail dans la fiche.', 'This example is told in detail in the diagnostic.'),
    ('aria-label="Quartier précédent"', 'aria-label="Previous neighbourhood"'), ('aria-label="Quartier suivant"', 'aria-label="Next neighbourhood"'),
    ('hidden>Vue d’ensemble</button>', 'hidden>Overview</button>'),
    ('id="jx-site" type="button">Revenir au site</button>', 'id="jx-site" type="button">Back to the site</button>'),
    ('id="jx-ouvrir" type="button">Ouvrir la fiche</button>', 'id="jx-ouvrir" type="button">Open the diagnostic</button>'),
    ('<p id="mode">Un clic place le site. « Dessiner le terrain » : cliquez chaque angle, puis « Terminer ».</p>', '<p id="mode">One click places the site. “Draw the site”: click each corner, then “Finish”.</p>'),
    ('aria-label="Tourner la vue"', 'aria-label="Rotate the view"'), ('aria-label="Zoomer"', 'aria-label="Zoom in"'), ('aria-label="Dézoomer"', 'aria-label="Zoom out"'),
    ('aria-label="Revenir au site"', 'aria-label="Back to the site"'),
    ('<span id="titre-fiche">Fiche du site</span>', '<span id="titre-fiche">Site diagnostic</span>'),
    ('hidden>Quartiers jumeaux<span class="large"> sur la carte</span></button>', 'hidden>Twin neighbourhoods<span class="large"> on the map</span></button>'),
    ('<span class="exp">Exporter</span>', '<span class="exp">Export</span>'),
    ('id="fermer" type="button">Fermer</button>', 'id="fermer" type="button">Close</button>'),
    ('<iframe id="fiche" title="Fiche du site">', '<iframe id="fiche" title="Site diagnostic">'),
    ('placeholder="Adresse du site, ou cliquez sur la carte" aria-label="Adresse du site"', 'placeholder="Site address in France, or click on the map" aria-label="Site address"'),
    ('<h2>Votre projet</h2>', '<h2>Your project</h2>'),
    ('<label>Accession<input', '<label>For sale<input'),
    ('<label>Ou décrivez-le en une phrase', '<label>Or describe it in one sentence'),
    ('placeholder="Exemple : 120 logements dont 30 % d\'intermédiaire à Rue Paul Doumer, Les Mureaux"', 'placeholder="In French for now: 120 logements dont 30 % d\'intermédiaire à Rue Paul Doumer, Les Mureaux"'),
    ('id="lire" type="button">Lire la description</button>', 'id="lire" type="button">Read the description</button>'),
    ('<label>Second site à comparer (facultatif)<input id="adresse2" autocomplete="off" placeholder="Adresse">', '<label>Second site to compare (optional)<input id="adresse2" autocomplete="off" placeholder="Address">'),
    ('id="scanner" type="button">Scanner le site</button>', 'id="scanner" type="button">Scan the site</button>'),
    ('id="comparer" type="button">Comparer</button>', 'id="comparer" type="button">Compare</button>'),
    ('hidden>Derniers scans</h2>', 'hidden>Latest scans</h2>'),
    # scripts
    ("attribution:'Photographies aériennes © IGN'", "attribution:'Aerial photographs © IGN'"),
    ("'<p><b>La carte 3D ne peut pas s’afficher dans ce navigateur</b> (WebGL désactivé ou non pris en charge). Le scan fonctionne quand même : indiquez l’adresse du terrain et le programme, puis « Scanner le site ». La fiche contient sa propre carte.</p>'",
     "'<p><b>The 3D map cannot be displayed in this browser</b> (WebGL disabled or not supported). The scan still works: enter the site address and the programme, then “Scan the site”. The diagnostic contains its own map.</p>'"),
    ("'Sans carte, le site se désigne par son adresse.'", "'Without the map, the site is given by its address.'"),
    ("plan?'Photo aérienne':'Plan 3D'", "plan?'Aerial photo':'3D map'"),
    ("dessin?'Terminer':'Dessiner le terrain'", "dessin?'Finish':'Draw the site'"),
    ("dessin?'Cliquez chaque angle du terrain, puis « Terminer ».':(sommets.length>=3?'Terrain dessiné : '+sommets.length+' angles.':'Un clic place le site.')",
     "dessin?'Click each corner of the site, then “Finish”.':(sommets.length>=3?'Site drawn: '+sommets.length+' corners.':'One click places the site.')"),
    ("etat('Lecture…')", "etat('Reading…')"),
    ("'Site repris de la description : '+j.lieu+'.'", "'Site taken from the description: '+j.lieu+'.'"),
    ("'Description lue par '+j.lecture+' : vérifiez les nombres et l\\'adresse.'+(j.a_preciser&&j.a_preciser.length?' À préciser : '+j.a_preciser.join(' ; '):''):'Je n\\'ai pas trouvé de nombre de logements dans la description.'",
     "'Description read: check the numbers and the address.':'I found no number of homes in the description.'"),
    ("[['alerte','alerte'],['vigilance','vigilance'],['favorable','favorable']]", "[['alerte','alert'],['vigilance','to watch'],['favorable','no alert']]"),
    ("s.textContent=n(k)+' '+nom+(n(k)>1?'s':'')", "s.textContent=n(k)+' '+nom+(k==='alerte'&&n(k)>1?'s':'')"),
    ("toLocaleTimeString('fr-FR'", "toLocaleTimeString('en-GB'"),
    ("||'Export impossible')", "||'Export failed')"),
    ("window.RELIEF_PUBLIC?'Fichier enregistré dans vos téléchargements.':'Fichier enregistré dans vos téléchargements, et dans le dossier fiches.'", "window.RELIEF_PUBLIC?'File saved to your downloads.':'File saved to your downloads, and in the fiches folder.'"),
    ("etat('Calcul en cours…')", "etat('Computing…')"),
    ("chemin==='/comparer'?'Comparaison de deux sites':'Fiche du site'", "chemin==='/comparer'?'Comparison of two sites':'Site diagnostic'"),
    ("etat('Fait en '+j.secondes+' s. Fiche enregistrée : '+j.fichier)", "etat('Done in '+j.secondes+' s. Diagnostic saved: '+j.fichier)"),
    ("alerte:['Forte hausse','Plus de 3 points au-dessus des lieux témoins'],vigilance:['Hausse modérée','Jusqu’à 3 points au-dessus des lieux témoins'],favorable:['Évolution meilleure','En dessous des lieux témoins']",
     "alerte:['Sharp rise','More than 3 points above control places'],vigilance:['Moderate rise','Up to 3 points above control places'],favorable:['Better trend','Below control places']"),
    ("x.toLocaleString('fr-FR'", "x.toLocaleString('en-GB'"),
    ("k<0?v.length+' affichés':(k+1)+' sur '+v.length", "k<0?v.length+' shown':(k+1)+' of '+v.length"),
    ("content:'Votre site'", "content:'Your site'"),
    ("textContent='Aucun quartier jumeau assez ressemblant'", "textContent='No twin neighbourhood close enough'"),
    ("jx.length+' quartiers jumeaux'", "jx.length+' twin neighbourhoods'"),
    ("'<span class=\"large\">Voir les </span>'+jx.length+' <span class=\"large\">quartiers </span>jumeaux'", "'<span class=\"large\">See the </span>'+jx.length+' twin<span class=\"large\"> neighbourhood</span>s'"),
    ("o.logements+' logements sociaux livrés en '+o.annee+', soit '+nb(o.poids)+' % des ménages du voisinage. Voisinage observé '+(2021-o.annee)+' an'+(o.annee<2020?'s':'')+' après livraison.'", "o.logements+' social homes delivered in '+o.annee+', that is '+nb(o.poids)+'% of households in the surroundings. Surroundings observed '+(2021-o.annee)+' year'+(o.annee<2020?'s':'')+' after delivery.'"),
    ("'Ménages à bas revenus du voisinage : '+nb(o.avant)+' % en 2015, '+nb(o.apres)+' % en 2021. '+(a?'C’est '+nb(a)+(a>=2?' points':' point')+(o.ecart>0?' de plus':' de moins')+' que dans':'La même évolution que dans')+' des lieux témoins sans programme.'+(o.poche?' Un secteur de concentration a gagné le site.':'')",
     "'Low-income households in the surroundings: '+nb(o.avant)+'% in 2015, '+nb(o.apres)+'% in 2021. '+(a?'That is '+nb(a)+(a===1?' point':' points')+(o.ecart>0?' more':' fewer')+' than in':'The same change as in')+' control places with no programme.'+(o.poche?' A poverty cluster reached the site.':'')"),
    ("'Un peu différent de votre site sur : '+o.differe.slice(0,4).join(', ')+(o.differe.length>4?' et '+(o.differe.length-4)+' autre'+(o.differe.length>5?'s':''):'')+'.':'Proche de votre site sur les '+(o.indicateurs||'')+' indicateurs comparés.'",
     "'Slightly different from your site on: '+o.differe.slice(0,4).join(', ')+(o.differe.length>4?' and '+(o.differe.length-4)+' other'+(o.differe.length>5?'s':''):'')+'.':'Close to your site on the '+(o.indicateurs||'')+' indicators compared.'"),
    ("NOMS[o.niveau][0]+' · '+o.logements+' logements, '+o.annee", "NOMS[o.niveau][0]+' · '+o.logements+' homes, '+o.annee"),
    ("r.href='/';r.className='retour';r.textContent='← Retour au site'", "r.href='/en';r.className='retour';r.textContent='← Back to the website'"),
    ("etat('Scan en cours… la première lecture peut prendre une dizaine de secondes.')", "etat('Scanning… the first run can take about ten seconds.')"),
    ("montrer(j,'Fiche du site',true);etat('Voici votre fiche. Changez de terrain ou de programme pour un autre scan.')", "montrer(j,'Site diagnostic',true);etat('Here is your diagnostic. Change the site or the programme for another scan.')"),
    ("etat('Lecture de votre phrase…')", "etat('Reading your sentence…')"),
    ("ok?'Site repris de la phrase : '+j.lieu+'.':'Un clic place le site.'", "ok?'Site taken from the sentence: '+j.lieu+'.':'One click places the site.'"),
    ("etat('Phrase lue en partie'+(j.lieu?'':' : adresse non trouvée')+'. Complétez l’adresse et le programme, puis « Scanner le site ».',true)", "etat('Sentence only partly read'+(j.lieu?'':': address not found')+'. Complete the address and the programme, then “Scan the site”.',true)"),
    # la langue part avec chaque demande, pour que le serveur réponde en anglais
    ("body:JSON.stringify(corps)});const j=await r.json();if(!r.ok||j.erreur)throw new Error(j.erreur||'Erreur');return j}", "body:JSON.stringify({...corps,langue:'en'})});const j=await r.json();if(!r.ok||j.erreur)throw new Error(j.erreur||'Error');return j}"),
]


def page_en(page):
    for fr, en in PAIRES:
        if page.count(fr) != 1:
            raise ValueError(f"Texte de l'outil introuvable ou répété ({page.count(fr)} fois) : {fr[:80]}")
        page = page.replace(fr, en)
    return page


def restes(page):
    """Les mots accentués encore lisibles dans la page anglaise (hors styles et commentaires de code) : à zéro quand la table est complète."""
    t = re.sub(r'<style.*?</style>', ' ', page, flags=re.S); t = re.sub(r'//[^\n]*', ' ', t); t = re.sub(r'/\*.*?\*/', ' ', t, flags=re.S)
    return sorted(set(re.findall(r"[^\s<>'\"`(){}=,;:+]*[àâçéèêëîïôùûœÀÉÈÊÔ][^\s<>'\"`(){}=,;:+]*", t)))


ERREURS = [
    (r"Ce point est hors de France métropolitaine, ou en mer : l'outil ne couvre que la France métropolitaine\.", "This point is outside mainland France, or at sea: the tool only covers mainland France."),
    (r"Placez le site sur la carte ou saisissez une adresse\.", "Place the site on the map or enter an address."),
    (r"Trop de demandes aujourd'hui\. Revenez demain, ou écrivez-nous\.", "Too many requests today. Come back tomorrow, or write to us."),
    (r"Indiquez au moins un logement social \(2 000 logements au plus\)\.", "Enter at least one social home (2,000 homes at most)."),
    (r"Indiquez au moins un nombre de logements sociaux \(PLAI, PLUS, PLS ou PLI\)\.", "Enter at least one number of social homes (PLAI, PLUS, PLS or PLI)."),
    (r"Indiquez au moins un logement social \(PLAI, PLUS, PLS ou PLI\) : l'outil compare le programme à des opérations de logement social\.", "Enter at least one social home (PLAI, PLUS, PLS or PLI): the tool compares the programme with social-housing programmes."),
    (r"Moins de 50 ménages dans un rayon de 2 km : terrain trop isolé pour être rapproché des opérations françaises\.", "Fewer than 50 households within 2 km: the site is too isolated to be matched with French programmes."),
    (r"Le service d'adresses ne répond pas \((.*)\)\. Réessayez dans un instant, ou placez le site sur la carte\.", r"The address service is not responding (\1). Try again in a moment, or place the site on the map."),
    (r"Cette rue existe dans plusieurs communes : (.*)\. Ajoutez le code postal\.", r"This street exists in several municipalities: \1. Add the postcode."),
    (r"Rue introuvable, et plusieurs communes portent ce nom : (.*)\. Vérifiez la rue et ajoutez le code postal\.", r"Street not found, and several municipalities have this name: \1. Check the street and add the postcode."),
    (r"Adresse introuvable : (.*)", r"Address not found: \1. The tool covers addresses in mainland France."),
    (r"Adresse incertaine : (.*)\. Propositions : (.*)\. Précisez la commune après une virgule\.", r"Uncertain address: \1. Suggestions: \2. Add the municipality after a comma."),
    (r"Plusieurs communes ont cette adresse : (.*)\. Précisez la commune après une virgule\.", r"Several municipalities have this address: \1. Add the municipality after a comma."),
    (r"Saisissez l'adresse du second site\.", "Enter the address of the second site."),
    (r"Export impossible : relancez le scan\.", "Export failed: run the scan again."),
    (r"L'export en tableur n'existe que pour la fiche d'un site : relancez le scan\.", "The spreadsheet export only exists for a site diagnostic: run the scan again."),
    (r"Fiche introuvable : relancez le scan\.", "Diagnostic not found: run the scan again."),
    (r"Erreur interne : (.*)", r"Internal error: \1"),
]


def erreur_en(message):
    for motif, en in ERREURS:
        m = re.fullmatch(motif, str(message), flags=re.S)
        if m:
            return m.expand(en)
    return str(message)
