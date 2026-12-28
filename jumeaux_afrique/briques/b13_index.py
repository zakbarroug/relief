"""Brique 13, fin : l'index Excel et le mode d'emploi du dossier unique. Usage : python3 b13_index.py <dossier de travail> <dossier relief-afrique>"""
import sys, os, glob, shutil, pandas as pd
from openpyxl import Workbook; from openpyxl.styles import Font, PatternFill, Alignment; from openpyxl.utils import get_column_letter as col
S, OUT = sys.argv[1:3]; ICI = os.path.dirname(os.path.abspath(__file__)); I = pd.read_csv(S + "/essai13/index.csv", keep_default_na=False); C = pd.read_csv(S + "/inv/comptes.csv", keep_default_na=False)
os.makedirs(OUT + "/inventaire", exist_ok=True); shutil.copytree(ICI, OUT + "/scripts", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__")); shutil.copy(S + "/inv/comptes.csv", OUT + "/inventaire/"); shutil.copy(S + "/inv/fichiers_comptes.csv", OUT + "/inventaire/fichiers_d_origine.csv")
for f in ("registre_sources.csv", "registre_acces_restreints.csv", "BRIQUES.md"): shutil.copy(f"{ICI}/../{f}", OUT + "/inventaire/")
if os.path.exists(S + "/livrables/relief_donnees_et_rapports_par_pays.png"): shutil.copy(S + "/livrables/relief_donnees_et_rapports_par_pays.png", OUT + "/schema.png")
w = Workbook()
def feuille(t, T, L, larg, num=()):
    f = w.create_sheet(t); f.append(T); f.freeze_panes = "B2"
    for x in L: f.append(x)
    for c in f[1]: c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0E3D7E"), Alignment(wrap_text=True, vertical="center")
    for i, l in enumerate(larg, 1): f.column_dimensions[col(i)].width = l
    for r in f.iter_rows(min_row=2):
        for c in r:
            if c.column in num: c.number_format = "# ##0"
    f.auto_filter.ref = f.dimensions; return f
w.remove(w.active); n = lambda v: int(v) if str(v).strip() not in ("", "nan") else None
PRE = {"senegal": "SEN", "maroc": "MAR", "egypte": "EGY", "burkina": "BFA", "ouganda": "UGA", "rwanda": "RWA"}
for i, r in I.iterrows():
    if (p := PRE.get(r.table.split("_")[0])) and not str(r.codes_pays): I.loc[i, "codes_pays"] = p; I["pays"] = I.pays.astype(str); I.loc[i, "pays"] = "1"
I["principale"] = I.lignes_comptees.astype(int); I = I.sort_values(["dossier", "principale"], ascending=[True, False])
I["chemin"] = "donnees/" + I.dossier + "/" + I.table + I.fichiers.astype(int).map(lambda k: ".parquet" if k == 1 else f"_partie1 à {k}.parquet")
feuille("Tables", ["Dossier", "Table", "Ce qu'il y a dedans", "Source", "Lignes", "Données comptées", "Échelle", "Nombre de pays", "Pays (si moins de 12)", "De", "À", "Taille (Mo)", "Conditions d'usage", "Colonnes", "Remarque", "Chemin"],
        [[r.dossier.split("/")[0], r.table, r.contenu, r.sources.replace("|", " ; ") or (r.source if r.source != r.contenu else ""), n(r.lignes), n(r.lignes_comptees), r.echelle, n(r.pays), r.codes_pays, n(r.de), n(r.a), float(r.taille_mo), r.conditions, r.colonnes, r.note, r.chemin] for r in I.itertuples()], [26, 38, 58, 34, 13, 13, 10, 10, 22, 8, 8, 10, 40, 60, 30, 60], (5, 6))
P = C.pivot_table(index="pays", columns="secteur", values="n", aggfunc="sum", fill_value=0); P["Total"] = P.sum(axis=1); P = P.sort_values("Total", ascending=False)
feuille("Par pays", ["Pays (code ISO)"] + list(P.columns), [[k] + [int(v) for v in r] for k, r in zip(P.index, P.values)] + [["Total"] + [int(v) for v in P.sum()]], [16] + [16] * len(P.columns), range(2, len(P.columns) + 2))
Z = C.groupby(["secteur", "source"]).agg(n=("n", "sum"), pays=("pays", "nunique")).reset_index().sort_values(["secteur", "n"], ascending=[True, False]); feuille("Par source", ["Secteur", "Source", "Données", "Pays"], Z.values.tolist(), [36, 70, 14, 8], (3,))
w.save(OUT + "/index.xlsx")
m = lambda x: f"{int(x):,}".replace(",", " "); D = I.groupby(I.dossier.str.split("/").str[0]).agg(t=("table", "size"), l=("lignes", "sum"), mo=("taille_mo", "sum")); T = C.n.sum()
open(OUT + "/LISEZ-MOI.md", "w").write(f"""# Relief Afrique : toutes les données

{m(T)} données sur {C.pays.nunique()} pays d'Afrique, rangées dans {len(I)} tables.

**Commence par `index.xlsx`.** Une ligne par table : ce qu'il y a dedans, les pays, les années, le nombre de lignes, les conditions d'usage.

| Dossier (dans `donnees/`) | Tables | Lignes | Taille |
|---|---:|---:|---:|
""" + "\n".join(f"| `{k}` | {int(r.t)} | {m(r.l)} | {m(max(1, r.mo))} Mo |" for k, r in D.iterrows()) + f"""

## Ouvrir une table

Les tables sont au format Parquet, plus petit et plus rapide que le CSV. Excel ne l'ouvre pas directement.

```python
import pandas as pd
d = pd.read_parquet("donnees/05_habitants_et_recensements/localites_placees.parquet")
d[d.iso3 == "SEN"].to_csv("senegal.csv")
```

Une table trop lourde est coupée en `_partie1`, `_partie2`… Il suffit de les mettre bout à bout.

## À savoir

- Une donnée = une ligne ou une valeur utile. Le nombre de lignes et le nombre de données comptées sont différents : une ligne peut porter plusieurs valeurs, et les tables dérivées ne sont pas comptées deux fois.
- Seulement des données regroupées, jamais de fiche sur une personne ou un ménage. Les colonnes de téléphone, de courriel et de contact sont retirées.
- Les contours (`contour_wkb`) sont simplifiés : utiles pour une carte, pas pour un cadastre.
- Une case vide veut dire « inconnu ». Rien n'est rempli à la place.
- `15_versions_intermediaires` contient d'anciennes versions, gardées pour mémoire.
- Les fichiers d'origine et les PDF ne sont pas ici. Leur liste est dans `inventaire/fichiers_d_origine.csv` et `inventaire/registre_sources.csv`.

## Droits

**Ce dépôt doit rester privé.** Certaines sources interdisent de republier : l'annuaire CAHF est « tous droits réservés », l'indice de richesse Meta est interdit d'usage commercial, les résumés de recherche appartiennent à leurs auteurs. La colonne « Conditions d'usage » de l'index le dit table par table.
""")
print("index", len(I), "tables,", m(T), "données")
