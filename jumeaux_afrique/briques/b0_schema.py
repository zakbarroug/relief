"""Brique 0, fin : le schéma. Une image fixe du nombre de données par secteur et par pays.

Usage : python b0_schema.py <dossier_travail> <sortie.html>   puis capture avec un navigateur.
"""
import sys, os, json, pandas as pd, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b0_inventaire as b
import b5_schema, b8_schema, b15_schema
os.chdir(sys.argv[1])
t = pd.read_csv("inv/comptes.csv", keep_default_na=False); x = pd.read_csv("inv/textes.csv", keep_default_na=False)
FR = dict(DZA="Algérie", AGO="Angola", BEN="Bénin", BWA="Botswana", BFA="Burkina Faso", BDI="Burundi", CMR="Cameroun", CPV="Cap-Vert", CAF="Centrafrique", TCD="Tchad", COM="Comores", COG="Congo", COD="RD Congo",
 CIV="Côte d’Ivoire", DJI="Djibouti", EGY="Égypte", GNQ="Guinée équat.", ERI="Érythrée", SWZ="Eswatini", ETH="Éthiopie", GAB="Gabon", GMB="Gambie", GHA="Ghana", GIN="Guinée", GNB="Guinée-Bissau", KEN="Kenya",
 LSO="Lesotho", LBR="Liberia", LBY="Libye", MDG="Madagascar", MWI="Malawi", MLI="Mali", MRT="Mauritanie", MUS="Maurice", MAR="Maroc", MOZ="Mozambique", NAM="Namibie", NER="Niger", NGA="Nigeria", RWA="Rwanda",
 STP="São Tomé", SEN="Sénégal", SYC="Seychelles", SLE="Sierra Leone", SOM="Somalie", ZAF="Afrique du Sud", SSD="Soudan du Sud", SDN="Soudan", TZA="Tanzanie", TGO="Togo", TUN="Tunisie", UGA="Ouganda", ZMB="Zambie", ZWE="Zimbabwe")
S = [  # secteur, nom court, ce qu'il y a dedans, dessin
 ("Bâti et quartiers", "Bâti", "carrés de 1 km depuis 1985, îlots, noms de quartiers", '<path d="M4 21V8l6-4v17M10 21V11h10v10M2 21h20M7 10v0M7 14v0M13 15h1M17 15h1M13 18h1M17 18h1"/>'),
 ("Habitants", "Habitants", "population depuis 1950, recensements par village", '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.6 2.6-6 6-6s6 2.4 6 6"/><circle cx="17" cy="9.5" r="2.4"/><path d="M16.5 14.6c2.8 0 4.8 2 4.8 5"/>'),
 ("Conditions de vie", "Vie", "enquêtes ménages 1986-2025, douars, paroisses", '<path d="M3 11.5 12 4l9 7.5M5.5 10v10h13V10"/><path d="M12 17.2c-2-1.3-2.9-2.2-2.9-3.3a1.5 1.5 0 0 1 2.9-.6 1.5 1.5 0 0 1 2.9.6c0 1.100-.9 2-2.900 3.300Z"/>'),
 ("Pauvreté et richesse", "Pauvreté", "indice de richesse Meta, pauvreté par région", '<ellipse cx="12" cy="6.500" rx="7" ry="2.800"/><path d="M5 6.500v5.500c0 1.500 3.100 2.800 7 2.800s7-1.300 7-2.800V6.500M5 12v5.500c0 1.500 3.100 2.800 7 2.800s7-1.300 7-2.800V12"/>'),
 ("Logement et habitat précaire", "Habitat", "cartes de bidonvilles, programmes, type de logement", '<path d="M3 20V10l8-3 10 3.500V20ZM3 10l8 .8 10-.3M8 20v-5.500h4V20M15 14h3v2.500h-3zM6 7.900V5"/>'),
 ("Commerces et services", "Services", "magasins, banques, marchés, lieux de culte", '<path d="M4 9.500 5.500 4h13L20 9.500M4 9.500a2.700 2.700 0 0 0 5.300 0 2.700 2.700 0 0 0 5.400 0 2.700 2.700 0 0 0 5.300 0M5.500 12.500V20h13v-7.500M10 20v-4.500h4V20"/>'),
 ("École", "École", "établissements, dates d’ouverture, scolarité", '<path d="M12 5 2 9.500l10 4.500 10-4.500ZM6 11.500V16c0 1.500 2.700 3 6 3s6-1.500 6-3v-4.500M22 9.500V15"/>'),
 ("Santé", "Santé", "centres de santé, soins selon la richesse", '<path d="M9.500 4h5v5.500H20v5h-5.500V20h-5v-5.500H4v-5h5.500Z"/>'),
 ("Réseaux : eau, électricité, routes", "Réseaux", "points d’eau, électricité, routes, arrêts, projets", '<path d="M8 3.500C5.500 7 4 9.300 4 11.500a4 4 0 0 0 8 0C12 9.300 10.500 7 8 3.500ZM17.500 8 13.500 14.500h3.500L16 20.500l5-7.500h-3.500Z"/>'),
 ("Économie et emploi", "Économie", "emploi par zone, revenus, comptes en banque", '<path d="M3 8h18v11.500H3ZM9 8V5h6v3M3 13h18M12 12v2.200"/>'),
 ("Prix", "Prix", "marchés mois par mois, loyers, terrain", '<path d="M3.500 12.500V4h8.500l9 9-8.500 8.500ZM8 8.300v.1"/><circle cx="8" cy="8.400" r="1.200"/>'),
 ("Risques", "Risques", "inondations, conflits, déplacements", '<path d="M12 4 2.500 20h19ZM12 10v5M12 17.500v.1"/>')]
def n_(v):
    for d, u in ((1e6, " M"), (1e3, " k")):
        if v >= d * .9995:
            q = v / d; return (f"{q:.1f}" if q < 9.95 else f"{q:.0f}").replace(".", ",").replace(",0", "") + u.replace(" ", "\u00a0")
    return str(int(v))
def ico(i, c, w=1.6): return f'<svg viewBox="0 0 24 24" width="{c}" height="{c}" fill="none" stroke="#1b1b1a" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round">{S[i][3]}</svg>'
NIV = [("lieu", "#0e3d7e", "à l’échelle d’un lieu"), ("région", "#338ced", "d’une région"), ("pays", "#84b9f3", "du pays entier")]
SEQ = [(1e6, "#0e3d7e", "#fff"), (1e5, "#1b64be", "#fff"), (1e4, "#338ced", "#111"), (1e3, "#84b9f3", "#111"), (1, "#cce3fd", "#111")]
tot = t.n.sum(); P = t.pivot_table(index="secteur", columns="niveau", values="n", aggfunc="sum", fill_value=0); M = P.sum(axis=1).max()

# 1. secteurs
L = ""
for i in sorted(range(len(S)), key=lambda i: -P.loc[S[i][0]].sum()):
    s, _, quoi, _ = S[i]; v = P.loc[s].sum(); np_ = t[t.secteur == s].pays.nunique()
    seg = "".join(f'<i style="width:{max(2, 300 * P.loc[s].get(k, 0) / M):.1f}px;background:{c}"></i>' for k, c, _ in NIV if P.loc[s].get(k, 0) > 0)
    L += f'<div class="s">{ico(i, 34)}<div class="nom"><b>{s}</b><span>{quoi}</span></div><div class="barre">{seg}<em>{n_(v)}</em></div><div class="np">{np_} pays</div></div>'

# 2. carte
def arcs(o):
    (sx, sy), (tx, ty) = o["transform"]["scale"], o["transform"]["translate"]; R = []
    for a in o["arcs"]:
        X = Y = 0; r = []
        for dx, dy in a: X += dx; Y += dy; r.append((X * sx + tx, Y * sy + ty))
        R.append(r)
    return R
o = json.load(open("atlas/package/countries-50m.json")); A = arcs(o); V = t.groupby("pays").n.sum(); k = 6.35
XY = lambda p: (f"{(p[0] + 26) * k:.1f}", f"{(38.500 - p[1]) * k * 1.03:.1f}")
AUTRE = {"dem rep congo": "COD", "central african rep": "CAF", "eq guinea": "GNQ", "s sudan": "SSD", "somaliland": "SOM", "w sahara": "EH", "cabo verde": "CPV"}
CL = [(1.5e6, "#0e3d7e", "plus de 1,5 M"), (7e5, "#1b64be", "700 k à 1,5 M"), (3e5, "#338ced", "300 k à 700 k"), (1.5e5, "#84b9f3", "150 k à 300 k"), (0, "#cce3fd", "moins de 150 k")]
carte = ""; contours = ""
for g in o["objects"]["countries"]["geometries"]:
    nom = b.net(g["properties"]["name"]); p = b.NOM.get(nom) or AUTRE.get(nom)
    if not p: continue
    d = ""
    for poly in ([g["arcs"]] if g["type"] == "Polygon" else g["arcs"]):
        for an in poly:
            pts = []
            for i in an: r = A[i] if i >= 0 else A[~i][::-1]; pts += r[1:] if pts else r
            d += "M" + "L".join(",".join(XY(q)) for q in pts) + "Z"
    c = "#e9e8e4" if p == "EH" else next(c for s_, c, _ in CL if V.get(p, 0) >= s_)
    carte += f'<path d="{d}" fill="{c}" stroke="#fff" stroke-width="1"/>'; contours += f'<path d="{d}" fill="#e9e8e4" stroke="#fff" stroke-width="1"/>'
top = V.sort_values(ascending=False).head(6)
POS = dict(NGA=(8, 9.5), KEN=(37.8, .6), COD=(23.5, -3), ZAF=(24.500, -36.600), TZA=(34.300, -6), GHA=(-1.2, 7.9), MAR=(-13.500, 33.500), EGY=(29.5, 26.500), SEN=(-14.5, 14.600), ETH=(39.500, 8.500), DZA=(2.500, 28.500))
for p in [q for q in dict.fromkeys(list(top.index[:5]) + ["EGY", "ETH", "DZA", "MAR"]) if q in POS]:
    a, o_ = XY(POS[p]); fonce = V[p] >= 7e5 and p not in ("ZAF", "MAR")
    carte += f'<text x="{a}" y="{o_}" text-anchor="middle" fill="{"#fff" if fonce else "#111"}"><tspan class="tp">{FR[p]}</tspan><tspan class="tn" x="{a}" dy="13">{n_(V[p])}</tspan></text>'
leg = "".join(f'<span><i style="background:{c}"></i>{n}</span>' for _, c, n in CL)

# 3. tableau
Q = t.pivot_table(index="pays", columns="secteur", values="n", aggfunc="sum", fill_value=0)
def cle(p): return b.net(FR[p])
ordre = sorted(FR, key=cle)
def tab(PP):
    h = "<table><tr><th></th>" + "".join(f"<th>{ico(i, 20, 1.7)}<br>{S[i][1]}</th>" for i in range(len(S))) + "<th class=t>Total</th></tr>"
    for p in PP:
        h += f"<tr><td class=p>{FR[p]}</td>"
        for s, *_ in S:
            v = Q.loc[p].get(s, 0); st = next((f"background:{c};color:{f}" for m, c, f in SEQ if v >= m), "color:#8a8984")
            h += f'<td style="{st}">{n_(v) if v else "–"}</td>'
        h += f"<td class=t>{n_(Q.loc[p].sum())}</td></tr>"
    return h + "</table>"
lieu = P["lieu"].sum(); lg = t[t.secteur.str.startswith("Logement") & t.source.str.contains("Zenodo")]; gros = lg.groupby("pays").n.sum().sort_values(ascending=False)
T = x.groupby("type").n.sum()
f_ = lambda v: f"{int(v):,}".replace(",", " ")
H = f"""<!doctype html><meta charset=utf-8><style>
*{{box-sizing:border-box;margin:0}}body{{width:1500px;background:#fff;color:#1b1b1a;font:15px/1.35 Inter;padding:44px 48px 36px}}h1{{font:700 38px/1.15 'Inter Display';letter-spacing:-.4px}}.sub{{font-size:17px;color:#55544f;margin:8px 0 0;max-width:1180px}}
h2{{font:650 21px 'Inter Display';margin:0 0 4px}}.haut{{display:grid;grid-template-columns:862px 1fr;gap:34px;margin-top:32px}}.cle{{display:flex;gap:18px;color:#55544f;font-size:13.5px;margin-bottom:12px;flex-wrap:wrap}}.cle i{{display:inline-block;width:13px;height:13px;border-radius:3px;margin-right:6px;vertical-align:-2px}}
.s{{display:grid;grid-template-columns:46px 378px 372px 1fr;align-items:center;height:51px;border-top:1px solid #ecebe7}}.nom b{{display:block;font-weight:600;font-size:15.500px}}.nom span{{color:#6b6a65;font-size:12.700px;white-space:nowrap}}.barre{{display:flex;align-items:center;gap:2px}}.barre i{{height:18px;border-radius:2px}}.barre i:last-of-type{{border-radius:2px 5px 5px 2px}}.barre em{{font-style:normal;font-weight:650;margin-left:8px;white-space:nowrap}}.np{{color:#6b6a65;font-size:13px;text-align:right;white-space:nowrap}}
svg text{{font-family:Inter}}.tp{{font-size:11.500px;font-weight:600}}.tn{{font-size:11.500px}}.bas{{margin-top:34px}}.ext{{display:grid;grid-template-columns:1fr 1fr;gap:20px;font-size:13px;color:#55544f;margin-top:4px}}.ext b{{display:block;color:#1b1b1a}}.deux{{display:grid;grid-template-columns:1fr 1fr;gap:26px;margin-top:6px}}
table{{border-collapse:separate;border-spacing:2px;width:100%;table-layout:fixed}}th{{font-weight:500;font-size:9.800px;color:#55544f;padding-bottom:3px;letter-spacing:-.2px}}th:first-child{{width:98px}}td{{height:21px;text-align:center;font-size:11px;border-radius:3px;font-variant-numeric:tabular-nums;white-space:nowrap;padding:0}}td.p{{text-align:left;font-size:12.500px}}td.t,th.t{{font-weight:650;color:#1b1b1a}}
.notes{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:30px;margin-top:28px;border-top:2px solid #1b1b1a;padding-top:16px;font-size:14.500px}}.notes b{{display:block;margin-bottom:3px}}.pied{{color:#6b6a65;font-size:12px;margin-top:20px}}{b5_schema.CSS}{b15_schema.CSS}</style>
<h1>{f_(round(tot / 1e6))} millions de données récoltées sur 54 pays d’Afrique</h1>
<p class=sub>Une donnée = une ligne : un chiffre, un lieu ou un résultat d’enquête à une date. {round(100 * lieu / tot)} % sont à l’échelle d’un lieu (carré de 1 km, îlot, école, marché…). État au 30 décembre 2026.</p>
<div class=haut><div><h2>Par secteur</h2><div class=cle>{"".join(f'<span><i style="background:{c}"></i>{n}</span>' for _, c, n in NIV)}</div>{L}</div>
<div><h2>Par pays</h2><div class=cle style="gap:6px 14px">{leg}</div><svg viewBox="0 0 520 506" width="508" style="overflow:hidden">{carte}</svg><div class=ext><div><b>Les mieux fournis</b>{", ".join(f"{FR[p]}\u00a0{n_(v)}".replace(" ", "\u00a0") for p, v in V.sort_values(ascending=False).head(5).items())}</div><div><b>Les moins fournis</b>{", ".join(f"{FR[p]}\u00a0{n_(v)}".replace(" ", "\u00a0") for p, v in V.sort_values().head(5).items())}</div></div></div></div>
<div class=bas><h2>Secteur par secteur, pays par pays</h2><div class=cle><span><i style="background:#0e3d7e"></i>1 million et plus</span><span><i style="background:#1b64be"></i>100 k à 1 M</span><span><i style="background:#338ced"></i>10 k à 100 k</span><span><i style="background:#84b9f3"></i>1 000 à 10 k</span><span><i style="background:#cce3fd"></i>moins de 1 000</span><span>– : rien</span></div>
<div class=deux>{tab(ordre[:27])}{tab(ordre[27:])}</div></div>
{b5_schema.partie('.', FR, contours, XY)}{b15_schema.programmes('.', FR, contours, XY)}{b15_schema.rares('.', FR)}{b8_schema.partie('.', FR, contours, XY)}
<div class=notes><div><b>Le point faible : le logement</b>{round(100 * gros.head(3).sum() / P.loc["Logement et habitat précaire"].sum())} % de ses lignes sont des cartes des quartiers précaires de trois pays : {", ".join(FR[p] for p in gros.index[:3])}. Le Maroc a maintenant le type de logement village par village et commune par commune. OpenStreetMap ajoute 5 546 cités, résidences et estates nommés, avec leur contour. Il manque encore les listes de programmes tenues par les offices publics du logement.</div>
<div><b>Mieux étudié ne veut pas dire plus précaire</b>Le Kenya et l’Afrique du Sud dominent parce qu’on y publie beaucoup, souvent sur la santé. L’Afrique francophone et centrale est moins visible dans les catalogues. Les constats viennent surtout d’études qui cherchent les problèmes.</div>
<div><b>À lire avec prudence</b>Un grand nombre ne veut pas dire une bonne couverture. Les recherches sont repérées par leur titre et leur résumé, pas par le texte entier. La richesse Meta et la population par carré sont des estimations. Dans les textes lus en décembre, une ligne sur six avait une erreur, le plus souvent l’année. Depuis, 1 337 lignes sur l’occupation et les dates ont été relues une par une. Il reste des erreurs ailleurs.</div></div>
<p class=pied>Compté sans les doublons, sans les images satellite et sans les bâtiments un par un. Sources principales : Million Neighborhoods Africa, DLR, WorldPop, Meta, Overture, DHS, Banque mondiale, UNESCO, PAM, WPDx, ONU-Habitat, HDX, energydata.info, Zenodo, IATI, AidData, HCP (Maroc), UBOS (Ouganda), ANSD (Sénégal), NISR (Rwanda) et 13 autres instituts de statistique, Africapolis, Atlas of Urban Expansion, Mobility Database, CAHF (annuaires 2024 et 2025-2026), OpenStreetMap, GRID3, IMPACT Initiatives (REACH, AGORA), US Census Bureau, INSD (Burkina Faso), OCHA, OpenAlex, HAL, OpenAIRE, DICAMES et bibliothèques universitaires. Fond de carte : Natural Earth ; en gris, territoire sans données rattachées.</p>"""
open(sys.argv[2], "w").write(H); print(gros.head(4).to_dict(), round(100 * lieu / tot), "% lieu")
