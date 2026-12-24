---
name: conformite-site
description: Vérifie que le site public de Relief respecte ses obligations (mentions légales, données personnelles, cookies, licences des sources) et que ses promesses sont vraies dans le code. À utiliser chaque semaine, et avant d'ajouter une collecte, un cookie, un formulaire ou un service tiers.
---

# Conformité du site

Comparer trois choses : ce que le site dit, ce que le code fait, ce que la règle demande.

1. **Promesses.** Relever chaque phrase du site sur les données (« n'est utilisée que pour », « effacées après ») et trouver la ligne de code qui la rend vraie.
2. **Mentions légales.** Éditeur, directeur de la publication, contact, hébergeur : présents et accessibles depuis chaque page, en français et en anglais.
3. **Formulaire.** Responsable, finalité, base légale, destinataires, durée de conservation, droits et recours à la CNIL, au moment de la collecte.
4. **Cookies.** Lister les `Set-Cookie` et le stockage du navigateur. Un traceur non nécessaire au service demande un consentement.
5. **Services tiers.** Lister les domaines appelés par `relief.html`, `interface_page.html`, `fiche.css` et le serveur. Chacun reçoit l'adresse IP du visiteur : héberger soi-même quand c'est possible, sinon le déclarer.
6. **Sources.** Crédit d'OpenStreetMap, de l'Insee, de l'IGN et des photos sur les pages et les fiches qui les utilisent.
7. **Accessibilité.** Contraste, clavier, textes de remplacement.

Rendre un tableau : point, état, preuve (`fichier:ligne`), action. Vérifier une règle sur cnil.fr, service-public.gouv.fr ou legifrance.gouv.fr avant de la citer.
Ce contrôle ne remplace pas l'avis d'un juriste : le dire quand un point relève de l'interprétation.
