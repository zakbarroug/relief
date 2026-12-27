"""Brique 6 : tableaux régionaux trouvés dans les sources citées par CAHF. Pour l'instant, le recensement marocain 2024 (HCP).
Usage : python b6_regions.py <dossier_travail>   Écrit base/regions_logement.parquet. Statut : « hérité de la région » pour un quartier."""
import sys, os, re, pandas as pd
os.chdir(sys.argv[1]); T = open("cahf/src_txt/MAR_layout.txt").read().split("\n"); S = "HCP, Parc logement urbain au Maroc, RGPH 2024 (décembre 2025), page "
R = ["Tanger-Tétouan-Al Hoceima", "Oriental", "Fès-Meknès", "Rabat-Salé-Kénitra", "Béni Mellal-Khénifra", "Casablanca-Settat", "Marrakech-Safi", "Drâa-Tafilalet", "Souss-Massa", "Guelmim-Oued Noun", "Laâyoune-Sakia El Hamra", "Dakhla-Oued Ed-Dahab"]
z = lambda x: re.sub(r"[\W_]", "", x.lower()).replace("ï", "i").replace("é", "e"); K = {z(r): (f"MA-{i + 1:02d}", r) for i, r in enumerate(R)}
TAB = {3: (8, [("part_logements_occupes_pays_pct", 2024, "%"), ("part_logements_vacants_pays_pct", 2024, "%"), ("part_logements_secondaires_pays_pct", 2024, "%"), None, ("part_logements_pays_pct", 2024, "%")]), 8: (16, [("electricite_logements_urbains_pct", 2024, "%"), ("eau_logements_urbains_pct", 2024, "%"), ("assainissement_logements_urbains_pct", 2024, "%"), ("logements_urbains", 2024, "logements")]),
       13: (21, [("menages_par_logement", 2024, "ménages"), ("menages_en_cohabitation_pct", 2024, "%"), ("logements_en_cohabitation_pct", 2024, "%")]), 18: (25, [None, ("logements_urbains_salubres", 2024, "logements"), ("logements_urbains_salubres_pct", 2024, "%")]), 20: (27, [("deficit_logements_pct", a, "%") for a in (2004, 2014, 2024)])}
L = []
for n, (pg, col) in TAB.items():
    i = next(i for i, l in enumerate(T) if re.match(rf"\s*Tableau {n}\s*:", l)); vu = set()
    for l in T[i:i + 45]:
        c = re.split(r"\s{2,}", l.strip()); k = K.get(z(c[0]))
        if not k or k in vu or len(c) != len(col) + 1: continue
        vu.add(k)
        for d, v in zip(col, c[1:]):
            if d: L.append(("MAR", *k, d[0], d[1], float(v.replace(".", "").replace(",", ".")), d[2], S + str(pg)))
    assert len(vu) == 12, (n, len(vu))
X = pd.DataFrame(L, columns=["iso3", "code_region", "region", "indicateur", "annee", "valeur", "unite", "source"]); X.to_parquet("base/regions_logement.parquet")
t = X[X.indicateur == "logements_urbains"].valeur.sum(); s = X[X.indicateur == "logements_urbains_salubres"].valeur.sum(); print(len(X), "valeurs | total logements", int(t), "(tableau : 8 336 782) | salubres", int(s), "(8 052 942)")
