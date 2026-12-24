# Relief

**Before building here, see what happened elsewhere.**

Relief is a decision-support tool for affordable-housing projects in France. You point at a site, describe
the programme (how many PLAI, PLUS, PLS, PLI and market-rate units), and the tool scans the neighbourhood,
raises quantified alerts, and compares the project with hundreds of operations already delivered on similar
ground, with what those neighbourhoods became six and eleven years later. The result is a diagnostic
report ("fiche") written in plain French, with its method and limits stated.

A French description of the files and the pipeline is kept in [LISEZMOI.md](LISEZMOI.md).

## Why this exists

The starting point was not France. It was Tamesna, a new town built near Rabat in the 2000s, where
large blocks of social housing were delivered far from jobs and services and the area became a pocket of
poverty within a decade. The question was simple: could the people deciding where to build affordable
housing have seen that coming, with data available at the time?

That question is not specific to Morocco. Every country that builds social housing places it somewhere,
and some of those places concentrate low-income households for a long time afterwards. The idea behind
Relief is to give planners, social landlords and local authorities a way to look at the trajectory of
comparable neighbourhoods *before* they commit to a site, rather than a map of segregation *after* the
fact.

France was chosen as the test country because it publishes the data this needs: gridded household income
at 200 m resolution for several years, a register of every social-housing unit with its delivery year,
and open data on amenities, jobs and transport.

## What the method does

1. **A grid of the whole country.** 2.47 million 200 m cells, at four dates (2015, 2017, 2019, 2021),
   with the share of low-income households, tenure, and the social-housing stock in each cell.
2. **Pockets of concentration.** For each urban area, sectors where low-income households are strongly
   over-represented, with segregation indices over time.
3. **A catalogue of past operations.** 4,507 operations of 20 or more new social-housing units delivered
   in 2016–2019, each with the profile of its neighbourhood before delivery and its trajectory after,
   plus matched control locations where nothing was built.
4. **Controls that were actually tested.** The headline associations (weight of the programme relative to
   the neighbourhood, distance to an existing pocket, slope of the neighbourhood, share of intermediate
   housing, operation alone or paired with private housing, transit access, large 1949–1974 condominiums)
   were checked against held-out urban areas and against alternative thresholds. The report only states
   what survived those checks, and says how firmly. The precedent engine actually shown in the report
   (weight band + 18 indicators, twins under a resemblance threshold) was tested the same way, with outcomes
   hidden, in `17_test_classement.py`: AUC 0.70 for sharp rises, against 0.72 for the programme's weight
   alone, a difference within noise. Precedents show comparable cases; they do not predict better than weight.
5. **A scan of any site.** From an address or a drawn parcel, the engine reads the neighbourhood, finds
   the most similar past operations, and writes the report in under a second. A free-text sentence such
   as « 120 logements dont 30 % d'intermédiaire, allée de Gagny à Clichy-sous-Bois » is parsed into a
   programme and an address.

Everything is an association with matched controls, not a proof of cause. The report says so.

## Where the project has been

- **Housing Atlas (world scan, late November 2026).** First pass at the question with worldwide data,
  then a Morocco scan. The data available there was too coarse to build the comparison on.
- **France as test country (1 December 2026).** The full pipeline above, built in numbered steps
  (`01_socle.py` to `16_budget.py`), with a command-line scan, a comparison of two sites, and a first
  HTML report.
- **A browser interface.** 3D map, clicking the site or drawing the parcel, programme in four numbers or
  free text, the report displayed next to the map, export to a spreadsheet.
- **Checks on the report itself.** A test suite with expected results (67 checks, no browser) and a
  browser test, so that every change to the engine is caught.
- **Rename to Relief and a public site (early December 2026).** A presentation site with a pilot-city
  pitch, a free trial (one scan from the home page, structured fields or a sentence), and a request form
  for a tailored study. A degraded mode when WebGL is not available.
- **Household budgets.** A section of the report built from measured incomes in the neighbourhood
  (Insee Filosofi), the 2026 rent ceilings and housing-benefit scale, and private-market asking rents,
  to show what a household at the first decile or at the median income would keep after rent, in the
  private market and in the programme.
- **The report redesigned as six parts.** Diagnostic, precedents, neighbourhood, household budgets,
  programme, method; a dark cover, a table of contents that follows the reader, and typography chosen to
  be read rather than skimmed.

## Current state

The public site is live at https://relief.city, served by one Python process on a small VPS behind a
Cloudflare tunnel. Visitors in France get the French page and the live scan; visitors elsewhere are sent
to the English page (`/en`), which presents France as the case study and offers a tailored study instead
of the scan. `traduire_site.py` builds the English page from the French one. The tool and the report are
in French. Nothing has been sold yet.

Once a site is scanned, the map of the tool shows its 40 twin neighbourhoods: the past operations whose
surroundings and programme looked most like it. Each one is coloured by what happened next (low-income
share rising much faster than at control sites, slightly faster, or slower), and a click flies the camera
to it, with its 500 m zone and its figures.

## Running it

Python 3.12 or later. The engine loads about 1.7 GB of prepared data into memory, so the first request
takes a few seconds.

```powershell
python interface.py          # private tool on http://127.0.0.1:8765, public site on :8766
python scan_parcelle.py "Rue Paul Doumer, Les Mureaux" --plus 80 --plai 40 --accession 60
python comparer.py "Rue Paul Doumer, Les Mureaux" "Rue de la Paroisse, Versailles" --plus 80 --plai 40
python tests_rapides.py --lecture   # 67 checks with expected results, no browser
```

Reports are written to `fiches/`. `preparer_hebergement.py` assembles a self-contained Docker folder
(`hebergement/`, port 7860) for hosting the public site.

Reading a free-text description with the Claude API needs an `ANTHROPIC_API_KEY` in a `.env` file that
is not versioned. Without it, the public site parses sentences with rules only.

## Data

The repository holds the code, the hand-written reference files (2026 income ceilings, rent ceilings,
housing-benefit scale, urban-area list) and the small result tables of each study step. The prepared
layers (grid, operations, controls, amenities, transit stops: several GB) and the downloaded sources are
not versioned; the numbered steps rebuild them from the public sources listed in [LISEZMOI.md](LISEZMOI.md).

Sources: Insee (Filosofi gridded income 2010–2021, census, amenities 2025, jobs 2021), SDES (social
housing register 2021), DGFiP (property transactions), ANAH (condominium register),
transport.data.gouv.fr (stops 2021), anil.org and actionlogement.fr (2026 income ceilings), ministry in
charge of housing (2026 rent notice), IGN Géoplateforme (geocoding), OpenStreetMap (base map).

## Layout

| Path | Role |
|---|---|
| `atlas_fr.py` | Engine: data loading, scan, alerts, report, comparison, free-text parsing |
| `budget.py` | Household-budget section (income, rent ceilings, housing benefit, remaining budget) |
| `cartes.py` | Neighbourhood map on an OpenStreetMap background |
| `lecture_ia.py` | Free-text reading through Claude (API or Claude Code) |
| `interface.py`, `interface_page.html` | Local server: private tool and public site |
| `site_relief/` | The public presentation site |
| `fiche.css` | Report layout |
| `export_tableur.py`, `export_pdf.py` | Spreadsheet and PDF exports |
| `scan_parcelle.py`, `comparer.py` | Command-line scan and two-site comparison |
| `tests_rapides.py`, `test_interface.py` | Checks |
| `tests_serveur.py`, `ruff.toml` | Server checks without the data, and lint rules; both run on every push |
| `01_socle.py` … `16_budget.py` | Data pipeline, to run in order when sources change |
