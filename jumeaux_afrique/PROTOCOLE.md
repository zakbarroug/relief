# Relief Afrique : empreintes et trajectoires de quartiers

Version 1, 27 décembre 2026. Tout changement passe par un avenant daté en bas de page.

## 1. Ce qu'on construit

L'aménageur dessine un périmètre. Relief lui montre trois quartiers africains qui avaient **la même empreinte avant un programme de logements**, puis **ce qui s'y est passé après**.

> Before you build here, see what happened elsewhere.

**On ne prédit rien.** Ni score, ni probabilité, ni « voici ce qui va arriver chez vous ». On montre des cas réels, datés et sourcés.

## 2. Trois objets

| Objet | Définition |
|---|---|
| **Opération** | Un programme de logements identifié : nom, lieu, nombre de logements, promoteur, date de livraison |
| **Empreinte** | L'état du quartier **avant** la livraison |
| **Trajectoire** | L'évolution des mêmes indicateurs **après**, à environ 5, 10 et 20 ans |

Un quartier sans programme peut servir de comparaison, jamais de jumeau affiché.

## 3. L'empreinte

| Famille | Indicateurs visés | Où les chercher | Difficulté |
|---|---|---|---|
| Sol et territoire | pente, point bas, eau, bâti, densité, distance au centre | satellite, relief, cartes ouvertes | Faible |
| Social | pauvreté, taille des ménages, eau, électricité, assainissement, école | recensements, enquêtes, études d'impact, thèses | **Forte** |
| Informalité | statut d'occupation, foncier, habitat précaire | études urbaines, bailleurs, recensements ; forme du bâti en indice seulement | **Forte** |
| Économie et accès | emploi, marchés, transport, temps de trajet | recensements, plans de transport, cartes | Moyenne |

Chaque valeur porte : année, échelle géographique, source, phrase ou tableau d'origine, licence, et un statut :
- **mesuré** dans le quartier ;
- **hérité** d'une zone plus grande (commune, département), et affiché comme tel ;
- **décrit** par une source, sans chiffre ;
- **inconnu**. On ne remplit jamais un trou en silence.

La richesse estimée par satellite est exclue de l'empreinte : nos essais donnent 0,22 sur 1 en Afrique.

## 4. La trajectoire

Elle suit ce qui a changé : pauvreté, informalité autour du site, occupation, équipements, transport, population, bâti.

Trois règles, pour que « voilà ce que ça a donné » reste vrai :
1. **La ville à côté.** Chaque courbe est montrée avec celle de la ville, et si possible d'un quartier semblable sans programme. Sans cela, on attribuerait aux logements ce qui arrivait partout.
2. **« Après », pas « à cause de ».** Une cause n'est citée que si une étude l'établit, et on nomme l'étude.
3. **Pas de tri sur la fin.** La liste des opérations est arrêtée avant de regarder leur devenir. Réussites et échecs y entrent de la même façon.

## 5. Trouver les jumeaux

- La ressemblance se calcule **uniquement sur l'empreinte d'avant**. La trajectoire n'intervient jamais dans le choix.
- On compare famille par famille. La fiche dit ce qui se ressemble, ce qui diffère et ce qu'on ignore.
- La taille du programme rapportée au quartier compte aussi : 5 000 logements dans un village ou dans une banlieue dense, ce n'est pas le même choc.
- Trop peu d'indicateurs communs, ou une ressemblance trop faible : Relief affiche moins de trois jumeaux, ou aucun.
- Afrique du Nord et Afrique du Sud sont incluses, avec leur contexte signalé.

## 6. Comment on saura que c'est bon

On juge la ressemblance et les faits, pas une prévision.

| Contrôle | Seuil fixé d'avance |
|---|---|
| Faits relus à la source par un second lecteur | au moins 95 % justes |
| Stabilité : on retire un indicateur | au moins 2 jumeaux sur 3 inchangés, 8 fois sur 10 |
| Indicateur caché : les jumeaux le partagent-ils plus que des quartiers tirés au hasard, ou choisis sur la densité seule ? | oui, écart net |
| Un urbaniste compare, à l'aveugle, nos jumeaux et des quartiers au hasard | nos jumeaux préférés au moins 7 fois sur 10 |

## 7. Ce qu'on réutilise

| Travail existant | Usage |
|---|---|
| 310 opérations (Maroc, Afrique du Sud, Éthiopie) | premier vivier d'opérations |
| Villes nouvelles déjà recherchées et contrôlées | opérations et trajectoires |
| 3 138 projets de la Banque mondiale et leurs rapports | descriptions avant et après |
| Recensements : 1 370 communes marocaines, 2 965 lieux de 23 pays | trajectoires de population |
| Dakar : 3 249 carrés de 500 m, bâti 2016-2023 | premier terrain d'essai |
| Bâti 1985-2015 (DLR), testé sur Dakar | état avant les programmes anciens |
| Agent qui cherche, second agent qui contrôle | collecte documentaire |

Déjà essayé, à ne pas refaire : lumières de nuit pour compter les habitants, richesse par satellite, modèle d'inondation exporté d'une ville à l'autre, prévision d'occupation.

## 8. Étapes

1. **Sauver.** Réunir les travaux, noter l'origine et l'empreinte numérique de chaque fichier.
2. **Pilote de 10 opérations** : Diamniadio (Sénégal), Tamesna, Tamansourt et Jnane (Maroc), Kilamba (Angola), Ali Mendjeli (Algérie), 10 de Ramadan (Égypte), Cosmo City (Afrique du Sud), Saglemi (Ghana), un ensemble de copropriétés d'Addis-Abeba (Éthiopie). Elles sont choisies parce qu'on a déjà de la matière, donc pas représentatives : elles testent la collecte.
3. **Décision.** Le pilote passe si au moins 6 opérations sur 10 ont, avant **et** après, au moins un indicateur social ou d'informalité mesuré à l'échelle du quartier. Sinon, on revoit les indicateurs ou l'échelle avant d'élargir.
4. **Élargir** à 60, puis 100 opérations et plus, à partir d'une liste arrêtée d'avance.
5. **Moteur de ressemblance** et contrôles du § 6.
6. **Cas complet** : 5 000 logements près de Dakar, trois jumeaux, trois trajectoires sourcées.

## 9. Conservation

- Un fichier brut n'est jamais modifié. Chaque étape écrit un nouveau fichier.
- Tables : `operations`, `quartiers`, `observations` (une ligne par valeur, lieu et date), `sources`, `essais`.
- Les échecs et les pistes fermées vont dans `essais`.
- Licence notée source par source, usage commercial compris.

## 10. Hypothèses à confirmer

- Carrés de 500 m regroupés selon le périmètre dessiné.
- Programmes livrés entre 1990 et 2015 en priorité. Les plus récents entrent avec une trajectoire courte, signalée.
- Site de démonstration : Diamniadio et la périphérie de Dakar.
- Aucun accès privilégié aux administrations : données publiques seulement.

## Avenants
