# Mission recensements et peuplement (rôle 2)
But : des chiffres de population, ménages, logements occupés ou vides, propriétaires et locataires, origine et arrivée des habitants, SOUS l'échelle de la commune, à plusieurs dates si possible.

## A. Documents déjà chez nous, pas encore dépouillés (d'abord ceux-là)
Textes : `neuf/nat5/f/<ISO3>/*.pdf.txt` (pages séparées par le caractère \f). `python3 c1/pages.py <fichier .pdf.txt>` fabrique la version avec repères `[page N]` dans `c1/textes/RE/` et liste les pages riches. Utilise cette version comme `fichier`. Le PDF est à côté.
- NER 11674397 (JICA Niamey) : p.53 types de quartiers 1998 (population, surface, densité), p.160 et 223 (2001 = observé ou estimé, 2005-2015 = projection), p.442 quartiers nommés.
- NER 19-notes-techniques (AFD, Niamey et Ouagadougou) : p.193 et suivantes, quartiers nommés (eau, temps de collecte, dépenses).
- MRT 12324745 (JICA Nouakchott) : p.25 population et tache urbaine 1958-2017, p.102 lotissements et taux d'occupation des parcelles, p.112-113 ; MRT 12324752_01 p.86.
- GIN profils_des_quartiers_20j21_1 : enquête 2019 dans les quartiers précaires de Conakry (p.23 échantillon, p.34-35, p.70-94 tableaux par commune, p.101-102 types) ; GIN diagnostic_final ; RGPH3 ; caractéristiques des habitations.
- CIV 12386728 (JICA Abidjan) p.41-61, quartiers précaires p.45.
- CAF : agora 3e arrondissement et Bimbo (p.8 et suivantes, habitants par quartier), bangui_fr, REACH.
- COD : 12340345_01 (JICA Kinshasa), rapport ville de Kinshasa, Kingabwa et Kinsuka 2024, accès au logement à Kinshasa.
- RWA 1_Kigali_Master_Plan_Analysis (p.192, 245-254), SEN 12250015_01 et 12250031_01 (JICA Dakar), MDG 12340774 (Antananarivo), MOZ 12152617_01 (Maputo), KEN 12184065, MLI grand_bamako et habitations rgph5, STP (résultats par district et conditions de logement 2012), SLE, DJI SDAU, LBY Tripoli 2018, SOM Garowe et Kahda, UGA agora_kampala et HOIMA, ZWE preliminary report, BWA district indicators (vérifie avec `inv/comptes.csv` et `c1/deja.py` que ce n'est pas déjà en base).
Tableau long et régulier : fais une table parquet dans `c1/doc/<code>/` (colonnes iso3, ville, quartier, code, indicateur, groupe, valeur, unite, annee, nature, source, source_url, page) au lieu de lignes JSON, vérifie les sommes quand un total est donné, et dis combien de lignes tombent juste.

## B. Ensuite, chercher ce qui manque
Recensements anciens par quartier (années 1950-1990 : comptages urbains, enquêtes à passages répétés de Dakar, Bamako, Ouagadougou, Lomé, Cotonou, Abidjan, Yaoundé, Douala, Brazzaville, Pointe-Noire, Niamey, Nouakchott ; IRD-Orstom horizon.documentation.ird.fr, thèses, atlas urbains), schémas directeurs JICA (openjicareport.jica.go.jp) avec tableaux par quartier, annuaires municipaux, résultats de recensement par village ou quartier non encore pris, taux de vacance des logements, migrations dans la ville, observatoires de population urbains (Nairobi NUHDSS Korogocho-Viwandani, Ouagadougou OPO, Mlomp, etc.).
Pays les plus vides au niveau du lieu : GNB, COM, CAF, SSD, TGO, BDI, GNQ, SWZ, COG, DJI, ERI, GAB, TCD, LBY, SOM, SDN, AGO.
