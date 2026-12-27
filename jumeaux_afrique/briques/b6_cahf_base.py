"""Brique 6, suite : range les données CAHF (deux éditions) et les textes lus dans la base.
Usage : python b6_cahf_base.py <dossier_travail>
Écrit base/cahf_chiffres.parquet, base/cahf_programmes.parquet, base/cahf_faits.parquet, base/programmes_logement.parquet, base/trajectoires.parquet
Usage interne : l'annuaire CAHF est « tous droits réservés ». Citer : CAHF (2026), 2025-2026 Yearbook: Housing Finance in Africa."""
import sys, os, re, json, glob, collections, unicodedata, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(sys.argv[1]); import b0_inventaire as b
from b5_pays import PAYS
AUTRE = {"dem rep congo": "COD", "drc": "COD", "central african rep": "CAF", "republic of congo": "COG", "congo republic of": "COG", "gambia the": "GMB", "cabo verde": "CPV", "eswatini": "SWZ", "democratic rep congo": "COD", "sao tome principe": "STP", "sao tome and principe": "STP", "sao tome & principe": "STP", "cote d'ivoire": "CIV", "côte d’ivoire": "CIV"}
def iso(n):
    z = b.net(n); return b.NOM.get(z) or AUTRE.get(z) or AUTRE.get(n.strip().lower())
A = pd.read_csv("cahf/chiffres_2026.csv"); A["source"] = "annuaire CAHF 2025-2026, page " + A.page.astype(str)
T = open("cahf/annuaire/annuaire.txt").read().split("\f"); R = []; rate = []
def tableau(page, motif, cols):
    n = 0
    for l in T[page + 5].split("\n"):
        m = re.search(motif, l)
        if not m: continue
        p = iso(re.sub(r"\s+", " ", m[1]).strip())
        if not p: rate.append((page, m[1])); continue
        n += 1
        for i, (k, u) in enumerate(cols):
            v = m[i + 2]
            if v != "-": R.append((p, k, "2025-2026", None, v, float(v), u, "extrait", page, "tableau de l'introduction", f"annuaire CAHF 2025-2026, page {page}"))
    print("page", page, n, "pays")
N = r"([A-ZÉ][A-Za-zéôãçÉ&'’,\.\- ]+?)"
tableau(4, "^\\s*" + N + r"\s{2,}(\d+\.\d\d)\s+(\d+\.\d)\s+[1-6]\s*$", [("taux_hypothecaire_tableau_pct", "%"), ("duree_pret_ans", "années")])
tableau(11, "^\\s*" + N + r"\s{2,}(\d+\.\d)\s+(\d+\.\d)\s+(\d+\.\d)\s+(\d+\.\d)\s*$", [("part_maison_infirmiere_pct", "%"), ("part_maison_policier_pct", "%"), ("part_maison_enseignant_pct", "%"), ("part_maison_guichetier_pct", "%")])
tableau(12, "^\\s*" + N + r"\s{2,}(\d+\.\d)%\s+\d+\.\d%", [("part_depenses_logement_pct", "%")])
tableau(14, r"(?:^|\s{2,}|\d )" + N + r"\s{2,}(\d+\.\d\d|-)\s+(\d+\.\d\d)\s*$", [("bidonvilles_tableau_pct", "%"), ("acces_services_pct", "%")])
B = pd.DataFrame(R, columns=["iso3", "indicateur", "edition", "annee", "valeur_source", "valeur_simple", "unite", "statut", "page", "libelle", "source"])
Z = pd.read_csv("cahf/zip/indicateurs.csv", encoding="utf-8-sig", keep_default_na=False, na_values=[""]).rename(columns={"annee_explicite": "annee", "url": "source"}); Z["edition"] = Z.edition.astype(str); Z["page"] = None; Z["libelle"] = None; Z["unite"] = None
X = pd.concat([A, B, Z], ignore_index=True); X["valeur_simple"] = pd.to_numeric(X.valeur_simple, errors="coerce")
# valeurs à vérifier : écart de plus de 4 fois entre les deux éditions pour une grandeur qui bouge lentement
LENT = {"population", "menages", "nd_gain", "gini", "idh", "population_urbaine_bidonvilles_pct", "menages_urbains"}
for (p, k), g in X[X.indicateur.isin(LENT) & X.valeur_simple.notna()].groupby(["iso3", "indicateur"]):
    if len(g) > 1 and g.valeur_simple.min() > 0 and g.valeur_simple.max() / g.valeur_simple.min() > (1.8 if k in ("population", "menages") else 4): X.loc[g.index, "statut"] = "a_verifier"
DEJA = {"population", "croissance_population_pct", "urbanisation_taux_pct", "population_urbaine", "population_urbaine_pct", "population_urbaine_bidonvilles_pct", "bidonvilles_tableau_pct", "pib_usd", "pib_habitant_usd", "croissance_pib_pct", "inflation_pct", "gini", "idh", "pauvrete_3usd_pct", "chomage_pct", "emploi_informel_pct", "emprunt_formel_adultes_pct",
        "electricite_pct", "assainissement_base_pct", "eau_base_pct", "nd_gain", "population_basse_altitude_pct", "energie_renouvelable_pct", "menages_energie_renouvelable_pct", "taux_de_change_usd", "taux_pret_pct", "prime_risque_pct", "trois_villes", "taux_hypothecaire_tableau_pct", "femmes_proprietaires_pct"}
X["deja_en_base"] = X.indicateur.isin(DEJA); X.astype({"annee": str, "page": str, "valeur_source": str}).to_parquet("base/cahf_chiffres.parquet"); u = X[X.statut != "absent"]
print("chiffres CAHF", len(u), "renseignés,", (~u.deja_en_base).sum(), "vraiment nouveaux,", u.iso3.nunique(), "territoires ; à vérifier :", sorted({(a, c) for a, c in zip(X.iso3[X.statut == "a_verifier"], X.indicateur[X.statut == "a_verifier"])}), "| non reconnus", rate[:8])
# programmes et faits lus dans l'annuaire
net = lambda s: re.sub(r"[\W_]+", "", unicodedata.normalize("NFKD", s)).lower(); P, F, S, mal = [], [], [], collections.Counter(); vus = set()
for f in sorted(glob.glob("cahf/lus/*.jsonl")):
    c = os.path.basename(f)[:-6]; t = net(re.sub(r"\n\[page \d+\]\nAfrica Housing Finance Yearbook 2025 • 2026", "", re.sub(r"[-­]\n", "", open(f"cahf/textes/{c}.txt").read()))); t2 = net(open(f"cahf/textes/{c}.txt").read())
    for l in open(f):
        r = json.loads(l); ok = lambda q: bool(q) and (net(q) in t or net(q) in t2 or net(q.replace("-", "")) in t)
        if not ok(r.get("preuve")): mal[c] += 1; continue
        r["fiche"] = c; r["source"] = f"annuaire CAHF 2025-2026, page {r.get('page')}"
        if r["sorte"] == "fait": F.append(r)
        else:
            ap = [a for a in r.pop("apres", None) or [] if ok(a.get("preuve")) or mal.update([c])]
            for a in ap: S.append({"origine": "annuaire CAHF", "iso3": r.get("iso3"), "programme": r.get("nom"), "ville": r.get("ville"), "quartiers": r.get("quartiers") or [], **a, "source": f"annuaire CAHF 2025-2026, page {a.get('page')}"})
            r["n_apres"] = len(ap); P.append(r)
print("programmes CAHF", len(P), "faits", len(F), "constats", len(S), "| preuves non retrouvées", dict(mal))
txt = lambda v: None if v is None else json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else str(v)
if P: pd.DataFrame(P).map(txt).to_parquet("base/cahf_programmes.parquet"); pd.DataFrame(F).map(txt).to_parquet("base/cahf_faits.parquet")
# trajectoires : bilans Banque mondiale, recherches, annuaire
G = []
for f in sorted(glob.glob("rech/lus/lot*.jsonl")):
    for l in open(f):
        r = json.loads(l); s = r.pop("suites"); G.append({**{k: v for k, v in r.items() if k != "lecons"}, "lecons": [z.get("lecon") or z for z in r.get("lecons") or []], "n_suites": len(s)})
        for a in s: S.append({"origine": "bilan Banque mondiale", "iso3": r["iso3"], "programme": r["nom"], "ville": ", ".join(r.get("villes") or []), "quartiers": r.get("quartiers") or [], **a})
D = pd.read_parquet("rech/documents.parquet", columns=["cle", "titre", "annee", "lien", "doi"]).set_index("cle"); O = {json.loads(l)["id"]: json.loads(l) for f in glob.glob("rech/abs[1-4].jsonl") for l in open(f)}
DOUBLE = {34283, 45236, 7954, 37779, 39213}   # mêmes études sous deux notices, signalées à la lecture
for f in sorted(glob.glob("rech/lus/abs*.jsonl")):
    for l in open(f):
        r = json.loads(l)
        if not r.get("utile") or r["id"] in DOUBLE or r.get("iso3") not in PAYS: continue
        o = O[r["id"]]
        for a in r["suites"]: S.append({"origine": "recherche", "iso3": r["iso3"], "programme": r.get("programme"), "ville": r.get("ville"), "quartiers": r.get("quartiers") or [], **a, "source": o["titre"], "annee_document": o["annee"]})
pd.DataFrame(G).map(txt).to_parquet("base/programmes_logement.parquet"); S = pd.DataFrame(S); S.map(txt).to_parquet("base/trajectoires.parquet")
print("programmes Banque mondiale", len(G), "| trajectoires", len(S), S.origine.value_counts().to_dict(), "mesurées", int(S.mesure.fillna(False).astype(bool).sum()), "pays", S.iso3.nunique())
