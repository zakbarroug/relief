# Vérification (rôle 8) : un regard neuf
Tu n'as pas écrit ces lignes. Pour chacune, ouvre le texte source (`fichier`, cherche la `preuve`, lis 30 lignes autour ; si `fichier` est null, ouvre `source_url` avec WebFetch si c'est possible) et réponds, sans indulgence :
- `chiffre` : la valeur est-elle bien celle du texte, pour CET indicateur, CE groupe et CETTE colonne ? (oui / non / illisible)
- `lieu` : pays, ville, quartier exacts ? L'échelle est-elle juste (un chiffre de ville noté « quartier » = non) ?
- `annee` : est-ce bien l'année d'observation ?
- `nature` : prévu / livré / occupé, recensement / estimation / projection, bien distingués ?
- `constats` (programmes) : chaque constat est-il vraiment APRÈS livraison et de ce programme ? Le `sens` est-il juste ?
Le contrôle automatique a déjà vérifié que la citation existe : ne refais pas ça, vérifie le SENS.
Écris une ligne JSON par ligne vérifiée dans ton fichier de sortie : {"agent","ligne","verdict": "juste" | "à corriger" | "à retirer" | "invérifiable","champs_faux":[..],"explication","correction":{champ: bonne valeur}}. Ne modifie jamais les fichiers des autres agents.
