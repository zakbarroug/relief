"""Brique 6 : les sources citées en notes par l'annuaire CAHF, pays par pays. Une carte des endroits où chercher la suite.
Usage : python b6_cahf_sources.py <dossier_travail>
Écrit base/cahf_sources_citees.parquet : pays, page, référence, adresse, site, année, famille de source. Une adresse coupée par une fin de ligne peut être incomplète."""
import sys, os, re, glob, collections, pandas as pd
os.chdir(sys.argv[1]); L = []
FAM = [("Banque mondiale, FMI, ONU, BAD", r"worldbank|banquemondiale|imf\.org|\bun\.org|unhabitat|undp|unhcr|unicef|afdb|ilo\.org|who\.int|fao\.org|reliefweb|uneca|unstats|unfccc|ifad|unops|adb\.org|ifc\.org"),
       ("banque centrale, finance publique", r"bceao|beac|bank-of|bankof|centralbank|central-bank|banquecentrale|banque-centrale|\bbc[a-z]{1,2}\.|cbn\.gov|crefc|crrh|kmrc|tmrc|cosumaf|cosob"),
       ("statistique nationale", r"stat|ins[-.]|census|nbs\.|ansd|hcp\.ma|ine\.|capmas|knbs|ubos|zimstat|ons\.dz|insd|insae|instad"),
       ("gouvernement, loi, journal officiel", r"\.gov|\.gouv|gov\.|government|governo|ministry|minist|parliament|assemblee|legis|boe\.|journal-?officiel|law|lex|primature|presiden"),
       ("recherche", r"doi\.org|researchgate|academia\.edu|jstor|sciencedirect|springer|tandf|wiley|mdpi|hal\.|openedition|\.edu|\.ac\.|ssrn|elsevier|frontiersin|scielo|cairn"),
       ("CAHF", r"housingfinanceafrica"), ("réseaux sociaux, vidéos", r"facebook|youtube|linkedin|twitter|x\.com|instagram|tiktok|whatsapp"),
       ("annonces immobilières", r"property|immo|propert|lamudi|jumia|expat|realestate|estateintel|numbeo|airbnb|booking|house|logement|afribaba|coinafrique|buyrent|theafricanvestor"),
       ("presse", r"news|times|herald|press|daily|allafrica|guardian|standard|gazette|journal|media|tribune|post|observer|jeuneafrique|reuters|monitor|nation|presse|actu|info|libre|express|bbc|rfi|aps\.|agence")]
for f in sorted(glob.glob("cahf/textes/*.txt")):
    c = os.path.basename(f)[:-4]; page = None; bloc = ""
    P = re.split(r"\n?\[page (\d+)\]\n", open(f).read())
    for i in range(1, len(P), 2):
        page, t = int(P[i]), P[i + 1]; t = re.sub(r"\s*\n\s*", " ", t)
        for m in re.finditer(r"https?://\S+", t):
            u = m.group(0); fin = re.split(r"\((?:[Aa]ccess|[Cc]onsult)", u)[0].rstrip(").,;]»”\"'"); av = t[max(0, m.start() - 330):m.start()]
            # la référence commence après la note précédente
            av = re.split(r"(?:[Aa]ccessed|[Cc]onsult[ée]e?)[^)]{0,40}\)?\.?\s+|See footnote \d+\.?\s*|Ibid\.?\s*|https?://\S+\s*", av)[-1].strip(" .,;(")
            h = re.sub(r"^https?://(www\.)?", "", fin).split("/")[0].lower(); a = re.findall(r"\b((?:19|20)\d\d)\b", av)
            L.append((c, page, av[-300:], fin, h, int(a[0]) if a else None, next((n for n, x in FAM if re.search(x, h)), "autre")))
X = pd.DataFrame(L, columns=["fiche", "page", "reference", "adresse", "site", "annee", "famille"]).drop_duplicates(["fiche", "adresse"]).reset_index(drop=True); X.to_parquet("base/cahf_sources_citees.parquet")
print(len(X), "sources citées,", X.adresse.nunique(), "adresses,", X.site.nunique(), "sites,", X.fiche.nunique(), "fiches"); print(X.famille.value_counts().to_string()); print(X.sample(12, random_state=3)[["fiche", "reference", "adresse", "annee", "famille"]].to_string()[:3800])
