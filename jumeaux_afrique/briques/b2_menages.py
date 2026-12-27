"""Brique 2 : les gens. Réunit les enquêtes ménages par région (DHS, MPI) en une seule table longue.

Usage : python b2_menages.py <dossier_gens> <dossier_sortie>
Une ligne = un indicateur, dans une région, à une date, avec sa source. Aucune donnée individuelle.
"""
import sys, glob, os, pandas as pd
SRC, OUT = sys.argv[1:3]

L = []
for f in sorted(glob.glob(f"{SRC}/dhs/*.csv")):
    try: x = pd.read_csv(f, skiprows=lambda i: False, low_memory=False)
    except (pd.errors.EmptyDataError, pd.errors.ParserError): print("illisible", f); continue
    x = x[x.ISO3.astype(str).str.fullmatch("[A-Z]{3}")]           # retire la ligne de balises HXL
    L.append(x[["ISO3", "Location", "Indicator", "IndicatorId", "Value", "SurveyYear", "SurveyId", "SurveyType", "ByVariableLabel", "IsPreferred", "RegionId", "LevelRank"]].assign(source="DHS"))
d = pd.concat(L, ignore_index=True)
d["Value"], d["SurveyYear"] = pd.to_numeric(d.Value, errors="coerce"), pd.to_numeric(d.SurveyYear, errors="coerce")
d = d.dropna(subset=["Value", "SurveyYear"]).drop_duplicates(["SurveyId", "RegionId", "IndicatorId", "ByVariableLabel"])
d.columns = ["iso3", "region", "indicateur", "code", "valeur", "annee", "enquete", "type", "detail", "prefere", "region_id", "niveau", "source"]

M = []
for f in sorted(glob.glob(f"{SRC}/mpi/*mpi*.csv")):
    x = pd.read_csv(f, low_memory=False); x = x[x.iloc[:, 0].astype(str).str.fullmatch("[A-Z]{3}")]
    x["fichier"] = os.path.basename(f); M.append(x)
m = pd.concat(M, ignore_index=True)
d.to_parquet(f"{OUT}/menages_dhs.parquet"); m.to_parquet(f"{OUT}/pauvrete_mpi.parquet")

print("DHS :", len(d), "valeurs |", d.iso3.nunique(), "pays |", d.enquete.nunique(), "enquetes |", int(d.annee.min()), "-", int(d.annee.max()), "|", d.code.nunique(), "indicateurs")
n = d.groupby("iso3").annee.nunique(); print("pays avec 3 dates ou plus :", int((n >= 3).sum()))
print("MPI :", len(m), "lignes |", m.iloc[:, 0].nunique(), "pays | colonnes", list(m.columns))
