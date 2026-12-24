---
name: chasse-aux-bugs
description: Chasse quotidienne aux bugs et entretien du code de Relief. À utiliser pour la routine du matin, ou quand on demande de chercher des bugs, de vérifier le code ou de faire le ménage.
---

# Chasse aux bugs

1. Lancer `ruff check .` et `python tests_serveur.py`. Lancer aussi `python tests_rapides.py` si `donnees/socle.parquet` existe.
2. Lire les commits depuis la dernière passe. Sans nouveau commit, examiner une seule zone, choisie par le jour :
   lundi `interface.py`, mardi `activite.py`, mercredi `atlas_fr.py` (scan et alertes), jeudi `budget.py` et les exports,
   vendredi `interface_page.html`, samedi la cohérence français-anglais, dimanche les scripts de déploiement.
3. Pour chaque soupçon, reproduire le défaut. Ce qui n'est pas reproduit est présenté comme un soupçon, pas comme un bug.
4. Ménage : code mort, doublons, documentation devenue fausse. Pas de reformatage, pas de réécriture de goût.
5. Rendre au plus trois points, du plus grave au moins grave : ce que voit l'utilisateur, `fichier:ligne`, la correction proposée.
   Rien trouvé : une phrase suffit, avec la zone examinée.

Ne rien pousser ni déployer sans demande du propriétaire.
