"""Brique 15 : réunit les tableaux de recensement et d'enquête ouverts par quartier en décembre 2026 (c1/doc/RE/*.parquet) en une seule table, et dit ce qui se compte.
Usage : python3 -W ignore b15_recensements.py <dossier_travail> c1      → base/r14_recensements.parquet
Pas compté (mais gardé) : détails par sexe ou par âge, chiffres déjà en base. Pas gardé : origine, nationalité, « européens »."""
import sys, os, re, glob, unicodedata, pandas as pd
os.chdir(sys.argv[1]); c = sys.argv[2]; nk = lambda s: re.sub(r"[\W_]+", "", "".join(z for z in unicodedata.normalize("NFD", str(s)) if unicodedata.category(z) != "Mn").lower())
D = pd.concat([pd.read_parquet(f).assign(tableau=os.path.basename(f)[:-8]) for f in sorted(glob.glob(f"{c}/doc/RE/*.parquet"))], ignore_index=True); n0 = len(D)
i, g = D.indicateur.fillna(""), D.groupe.fillna("")
D = D[~(i.str.contains(r"par origine|étrangère|européenne", case=False) | g.str.contains(r"^(?:étrangers?|Gabonais)$", case=False) | (i.str.contains("lieu de naissance") & g.str.contains("étranger")))].copy(); print("retirées (origine, nationalité)", n0 - len(D))
S = [(r"^(?:part des routes|superficie|surface)", "Bâti et quartiers"), (r"^logements occupés", "Logement et habitat précaire"), (r"élèves", "École"), (r"loyer|prix|dépense mensuelle en eau|dépense mensuelle en électr", "Prix"), (r"travail|emploi|actif|activité|dépense|revenu|salaire|commerce|artisan|établissement|chômage|profession", "Économie et emploi"), (r"déplacement|transport|trajet|véhicule|eau|électri|éclairage|toilette|\bwc\b|aisance|douche|assainiss|latrine|ordure|égout", "Réseaux : eau, électricité, routes"), (r"école|classe|scola|instruction", "École"),
     (r"logement|habitation|carré|concession|pièce|toit|mur|bâtiment|propriét|locat|statut d|occupation|habitat|lot\b|lots|construction|parcelle|sol\b|m²", "Logement et habitat précaire"), (r"popul|habitant|ménage|résident|densité|personne|famille|chef|enfant|adulte|groupes domestiques|sexe|âge", "Habitants")]
# un libellé de population classé selon le logement reste « Habitants » ; un ménage classé selon l'eau va aux réseaux
def secteur(x):
    x = x.lower()
    if re.match(r"(population|habitants|densité|résidents(?! de 10)|taille moyenne|ménages par taille|ménages$|personnes)", x) and not re.search(r"loyer|eau|électri|activ", x): return "Habitants"
    return next((s for r, s in S if re.search(r, x)), "Conditions de vie")
D["secteur"] = D.indicateur.map({x: secteur(x) for x in D.indicateur.unique()})
large = D.tableau.str.contains(r"regions|district|municipes|communes|zones|strates|arrondissements|types_de") & (D.quartier.isna() | D.tableau.str.contains("angola|luanda|abidjan_communes|regions|district|municipes"))
D["niveau"] = large.map({True: "région", False: "lieu"})
sexe = D.groupe.fillna("").str.contains(r"\bhommes?\b|\bfemmes?\b|masculin|féminin", case=False) | D.indicateur.str.contains(r"\bhommes\b|\bfemmes\b", case=False)
st = D.tableau.eq("saotome_logements_district_2012")                                                      # déjà en base, village par village
cle = lambda p, a, v, q: (p, str(a)[:4], round(float(v), 1) if v == v else None, nk(q)[:14])
M = pd.read_parquet("base/r14_mesures.parquet"); M = M[M.agent.eq("RE")]; lu = {cle(r.iso3, r.annee, r.valeur, r.quartier) for r in M.itertuples()}
v = pd.to_numeric(D.valeur, errors="coerce"); deja = pd.Series([cle(p, a, x, q) in lu for p, a, x, q in zip(D.iso3, D.annee, v, D.quartier)], index=D.index)
D["compte"] = ~(sexe | st | deja); D.reset_index(drop=True).to_parquet("base/r14_recensements.parquet")
print(len(D), "lignes | comptées", int(D.compte.sum()), "| sexe", int(sexe.sum()), "| déjà en base", int(st.sum()), "| déjà lues une à une", int(deja.sum())); print(D[D.compte].groupby(["secteur", "niveau"]).size().to_string()); print(D[D.compte].iso3.value_counts().to_dict())
for s, z in D.groupby("secteur"): print(s, "|", "; ".join(z.indicateur.value_counts().index[:9])[:420])
