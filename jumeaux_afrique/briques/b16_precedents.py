"""Table des précédents : un programme = une ligne (financement, nombre, lieu, dates), et une table longue de ce qui a été observé ensuite.
Aucune prévision, aucun score. Une case vide veut dire : pas de texte qui le prouve. Usage : python b16_precedents.py <dossier de travail> [dossier politiques_peuplement]"""
import sys, os, re, json, glob, unicodedata, pandas as pd, numpy as np
S = sys.argv[1]; P = sys.argv[2] if len(sys.argv) > 2 else None
lire = lambda f: pd.read_parquet(f"{S}/base/{f}.parquet")
o, c, q = lire("programmes_tous"), lire("constats_tous"), lire("occupation_observee")
sans = lambda s: "".join(x for x in unicodedata.normalize("NFD", str(s).lower()) if not unicodedata.combining(x))
nombre = lambda s: pd.to_numeric(s, errors="coerce")
CATEGORIES = ["État", "bailleur", "caisse ou société publique", "promoteur privé", "public-privé", "coopérative ou épargne des ménages", "employeur", "ONG ou don privé"]
# lecture automatique, seulement dans le champ « financement » (jamais dans le porteur : bâtir n'est pas payer)
MOTS = [("public-privé", r"partenariat public|public[- ]prive|\bppp\b"), ("bailleur", r"banque mondiale|\bida\b|\bbird\b|\bafd\b|\bkfw\b|\bbad\b|\bboad\b|\bfades\b|usaid|union europeenne|\bfed\b|\bgiz\b|\bgtz\b|jica|\bdon|cooperation|chine|exim|shelter afrique|nations unies|onu-habitat|luxembourg|portugal|suede|asdi|pret concessionnel"),
        ("coopérative ou épargne des ménages", r"cooperative|epargne des (membres|menages)|tontine|microcredit"), ("employeur", r"employeur|entreprise pour ses|miniere|\bsnim\b"), ("ONG ou don privé", r"\bong\b|habitat for humanity|association|fondation"),
        ("caisse ou société publique", r"caisse|securite sociale|societe publique|fonds de l'habitat|sshfc|cnss|obligat"), ("État", r"\betat\b|budget|public|gouvernement|ministere|subvention"), ("promoteur privé", r"promoteur|prive|fonds propres")]
auto = lambda t: next((a for a, r in MOTS if re.search(r, sans(t))), None) if isinstance(t, str) else None
SYN, POP = {}, []
if P:
    for f in glob.glob(f"{P}/cinq_pays/synthese_*.jsonl"):
        for l in open(f):
            if l.strip(): d = json.loads(l); SYN[d["id_programme"]] = d
    for f in sorted(glob.glob(f"{P}/lignes/*.jsonl")):
        for l in open(f):
            d = json.loads(l) if l.strip() else {}
            if d.get("sorte") == "population" and d.get("id_programme") and d.get("etape") in ("installée", "occupante observée", "partie", "relogée") and d.get("nature") != "objectif": POP.append(d)
j = lambda v: " ; ".join(v) if isinstance(v, list) and v else (v or None) if not isinstance(v, list) else None
T = o[["id", "iso3", "nom", "ville", "quartiers", "niveau", "lat", "lon", "type", "porteur", "financement", "prevu", "commence", "livre", "unite", "annee_debut", "annee_fin", "date_livre", "prix", "loyer", "statut", "fait_partie_de", "source", "source_url"]].rename(columns={"id": "id_programme", "nom": "programme"}).copy()
for x in ("prevu", "commence", "livre", "annee_debut", "annee_fin", "date_livre"): T[x] = nombre(T[x])
T["annee_livraison"] = T.date_livre.fillna(T.annee_fin); T = T.drop(columns=["date_livre", "annee_fin"])
g = lambda k: T.id_programme.map(lambda i: j(SYN.get(i, {}).get(k)))
T["financement_categorie"] = g("categorie"); lu = T.financement_categorie.notna(); T["financement_categorie"] = T.financement_categorie.fillna(T.financement.map(auto))
T["financement_lecture"] = np.where(lu, "relu, avec preuve", np.where(T.financement_categorie.notna(), "lecture automatique, à vérifier", None))
for a, b in (("qui_paie", "qui_paie"), ("paiement_du_menage", "paiement_menage"), ("forme_offre", "forme_offre"), ("apport", "apport"), ("taux", "taux"), ("duree_credit", "duree"), ("subvention", "subvention"), ("qui_a_droit", "qui_a_droit"), ("choix_des_menages", "choix_des_menages")): T[a] = g(b)
T["prix"] = T.prix.fillna(g("prix")); T["hors_sujet"] = T.id_programme.map(lambda i: bool(SYN.get(i, {}).get("hors_sujet")))
unites = {"logements", "maisons", "appartements", "parcelles", "ménages", "familles"}; T["nombre"] = np.where(T.unite.isin(unites), T.livre.fillna(T.prevu).fillna(T.commence), np.nan)
T["nombre_est"] = np.where(T.nombre.isna(), None, np.where(T.livre.notna(), "livré", np.where(T.prevu.notna(), "prévu", "commencé")))
T["taille"] = pd.cut(T.nombre, [0, 100, 500, 2000, 10000, 1e9], right=False, labels=["moins de 100", "100 à 499", "500 à 1 999", "2 000 à 9 999", "10 000 et plus"]).astype(object)
# ce qui a été observé ensuite : une observation = une ligne
R = [pd.DataFrame({"id_programme": c.id_programme, "annee": nombre(c.annee), "annee_document": nombre(c.annee_document), "theme": c.theme, "sens": c.sens, "observation": c.constat, "source": c.source, "source_url": c.source_url, "page": c.page, "preuve": c.preuve, "confiance": c.confiance, "remarque": None, "origine": "constat"})]
v = q[q.id_programme.notna()]      # « compte » évite seulement de compter une mesure deux fois dans les totaux : ici toutes les mesures d'un programme servent, sinon les séries disparaissent
FEM = {"maisons", "parcelles", "familles", "unités", "habitations", "concessions"}
ACC = {"occupés": "occupées", "attribués": "attribuées", "non attribués": "non attribuées", "revendus": "revendues", "occupés par l'attributaire": "occupées par l'attributaire", "loués par l'attributaire": "louées par l'attributaire", "achevés ou occupés": "achevées ou occupées", "occupés par leur propriétaire": "occupées par leur propriétaire", "occupés par des locataires": "occupées par des locataires"}
MEN = {"occupés": "installés", "attribués": "ayant reçu une parcelle ou un logement"}  # des ménages ne sont pas « occupés »
def phrase(r):
    u_ = r.unite_numerateur if isinstance(r.unite_numerateur, str) else r.unite_denominateur
    etat = MEN[r.etat] if u_ in ("ménages", "attributaires", "familles", "personnes", "habitants") and r.etat in MEN else ACC.get(r.etat, r.etat) if u_ in FEM else r.etat
    if u_ in ("familles", "personnes"): etat = etat.replace("installés", "installées")
    n = lambda x: f"{x:,.0f}".replace(",", " ")
    t = f"{n(r.numerateur)} {r.unite_numerateur or ''} {etat}" if pd.notna(r.numerateur) else f"{r.part_pct:g} % {etat}"
    if pd.notna(r.numerateur) and pd.notna(r.denominateur): t += f" sur {n(r.denominateur)} {r.unite_denominateur or ''}" + (f" ({ACC.get(r.denominateur_est, r.denominateur_est) if r.unite_denominateur in FEM and r.denominateur_est != "livrés" else "livrées" if r.unite_denominateur in FEM else r.denominateur_est})" if r.denominateur_est not in (None, "inconnu") else "")
    d = re.split(r'[.] (?=Le (tableau|texte|rapport) )', str(r.perimetre))[0]
    return re.sub(r"\s+", " ", t) + f". {d[:1].upper()}{d[1:]}"
R.append(pd.DataFrame({"id_programme": v.id_programme, "annee": nombre(v.annee_observation), "annee_document": nombre(v.publication), "theme": "occupation", "sens": None, "observation": [phrase(r) for r in v.itertuples()], "source": v.source, "source_url": v.source_url, "page": v.page, "preuve": v.preuve, "confiance": v.confiance, "remarque": v.remarque, "origine": "occupation"}))
if POP: R.append(pd.DataFrame([dict(id_programme=d["id_programme"], annee=d.get("annee"), annee_document=d.get("publication"), theme="départs et relogement" if d["etape"] in ("partie", "relogée") else "qui habite", sens=None, observation=f"{d['indicateur']}" + (f" ({d['groupe']})" if d.get("groupe") else "") + (f" : {(format(round(d['valeur']), ',').replace(',', ' ') if abs(d['valeur']) >= 1000 else format(d['valeur'], 'g'))} {d.get('unite') or ''}" if isinstance(d.get("valeur"), (int, float)) else ""), source=d.get("source"), source_url=d.get("source_url"), page=d.get("page"), preuve=d.get("preuve"), origine="politiques de peuplement") for d in POP]))
R = pd.concat(R, ignore_index=True); R = R[R.id_programme.isin(T.id_programme)]; R["annee"] = nombre(R.annee); R["page"] = nombre(R.page)
R["cle_"] = R.id_programme + R.preuve.map(lambda s: re.sub(r"\W+", "", sans(s))[:90]) + R.observation.map(lambda s: re.sub(r"\D+", "", str(s))[:30]); R = R.drop_duplicates("cle_").drop(columns="cle_")
R = R.merge(T[["id_programme", "iso3", "programme", "annee_debut", "annee_livraison"]], on="id_programme"); R["ans_apres_livraison"] = R.annee - R.annee_livraison; R["ans_apres_debut"] = R.annee - R.annee_debut
# relecture à la main : une observation contredite par un compte plus précis est écartée ou mise en doute, un recensement peut être ajouté ; la raison reste dans le fichier
if os.path.exists(f"{S}/c2/sorties_verif/observations_ecartees.jsonl"):
    for x in (json.loads(l) for l in open(f"{S}/c2/sorties_verif/observations_ecartees.jsonl") if l.strip()):
        if x["action"] == "ajouter": R = pd.concat([R, pd.DataFrame([{**{k: x.get(k) for k in ("id_programme", "annee", "theme", "observation", "source", "source_url")}, "annee_document": None, "confiance": x.get("confiance", "forte"), "remarque": x.get("remarque"), "origine": "relecture"}])], ignore_index=True); continue
        m = R.id_programme.eq(x["id_programme"]) & R.observation.str.contains(x["texte"], regex=False); print(x["action"], ":", x["id_programme"], int(m.sum()), "ligne(s)", x["raison"][:70])
        if x["action"] == "écarter": R = R[~m]
        else: R.loc[m, "confiance"] = "faible"; R.loc[m, "remarque"] = x["raison"]
# la même mesure dite deux fois (même programme, même année, mêmes nombres) : on garde la phrase la plus complète
def nombres(t): return frozenset(re.sub(r"\s", "", x) for x in re.findall(r"\d{1,3}(?:[\s\u202f\u00a0]\d{3})+|\d+(?:,\d+)?", str(t)))
R = R.reset_index(drop=True); R["nb_"] = R.observation.map(nombres); R["tx_"] = R.observation.str.len(); compte = R[R.theme.isin(["occupation", "qui habite", "population", "départs et relogement"])]; sup = set()
for _, g in compte.groupby("id_programme"):
    L = list(g.itertuples())
    for a in L:
        for b in L:
            if a.Index == b.Index or a.Index in sup or b.Index in sup: continue
            na, nb_ = a.nb_, b.nb_; an = lambda r: r.annee if pd.notna(r.annee) else None; pareil = an(a) == an(b) or an(a) is None and an(b) is not None and str(int(an(b))) in str(a.observation)
            na = na - {str(int(an(b)))} if an(b) else na
            if pareil and na and any(len(x) >= (2 if a.origine == "occupation" and an(a) is not None else 3) for x in na) and na <= nb_ and (len(nb_) > len(na) or a.tx_ <= b.tx_): sup.add(a.Index)
print("observations dites deux fois, retirées :", len(sup)); R = R.drop(index=list(sup)).drop(columns=["nb_", "tx_"])
R = R.sort_values(["iso3", "id_programme", "annee"], na_position="last").reset_index(drop=True)
n = R.groupby("id_programme"); T["observations"] = T.id_programme.map(n.size()).fillna(0).astype(int); T["observations_datees"] = T.id_programme.map(n.annee.count()).fillna(0).astype(int)
T["annees_observees"] = T.id_programme.map(n.annee.agg(lambda s: ", ".join(str(int(a)) for a in sorted(s.dropna().unique())))).replace("", None); T["dates_distinctes"] = T.id_programme.map(n.annee.nunique()).fillna(0).astype(int)
T["prevu_et_livre_connus"] = T.prevu.notna() & T.livre.notna()
T["fiche_complete"] = T.financement_categorie.notna() & T.nombre.notna() & (T.observations > 0) & ~T.hors_sujet
assert T.id_programme.is_unique and not R.duplicated(["id_programme", "origine", "observation", "preuve"]).any()
T["quartiers"] = T.quartiers.map(lambda x: x if isinstance(x, str) or x is None else " ; ".join(map(str, x)) if hasattr(x, "__len__") else None)
T.to_parquet(f"{S}/base/precedents.parquet", index=False); R.to_parquet(f"{S}/base/precedents_observations.parquet", index=False)
if __name__ == "__main__":
    f = lambda d: pd.Series({"programmes": len(d), "financement": int(d.financement_categorie.notna().sum()), "dont relu": int((d.financement_lecture == "relu, avec preuve").sum()), "nombre": int(d.nombre.notna().sum()), "observés après": int((d.observations > 0).sum()), "avec date": int((d.observations_datees > 0).sum()), "2 dates ou plus": int((d.dates_distinctes > 1).sum()), "complets": int(d.fiche_complete.sum())})
    print(len(T), "programmes,", len(R), "observations"); print(pd.concat([T.groupby("iso3").apply(f, include_groups=False).loc[["SEN", "MRT", "CPV", "GMB", "GNB"]], f(T).rename("Afrique").to_frame().T]).to_string()); print(T.financement_categorie.value_counts().to_dict())
