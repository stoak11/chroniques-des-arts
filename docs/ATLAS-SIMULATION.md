# Atlas, Terres et moteur narratif — proposition d'architecture (18/12/2026)

> **Archive de cadrage, remplacée par la tête de REPRISE.md.** Stan : Premières −15 → an 0 (fin commémorée), Secondes et trilogie en 120 ; aucun frein forestier. Ne pas réextraire vers le récit. Ne pas déduire les dates de l’ancien atlas.

Document de travail. Arbitrages à valider par Stan : les questions sont en fin de
page, numérotées, avec ma recommandation et ce qu'elle coûte.

## Ce qu'on a aujourd'hui, mesuré

| Pièce | Où | État réel |
|---|---|---|
| Atlas historique | `edition/atlas/` → `wiki/atlas/` | 146 événements répartis en 5 ères (Tribus −6000/−5200, Âge mythique, Âge antique, Infiltration, Moyen Âge). Cinq moteurs JS (`chronique`, `bourgs`, `origines`, `marches`, `atlas`). **Les événements sont écrits dans le JS** (`raw` de `chronique.js`, 38 lignes × 3 sous-événements) et les frontières animées dépendent d'un tableau `phases[]` qui cite des **index** d'événement. Ajouter un événement décale tout ce qui suit. |
| Terres (simulation) | `edition/terres/` (`run.json`, 1,3 Mo) | 4 687 cellules, 119 bassins, 367 gisements, 273 routes, **12 balafres**, 22 centres, 22 risques, 4 filons. Rendu par `atlas.js` + `index.html` (13 Ko). Experimental : `freinForestier = 0,5`, **pas canon**. |
| Moteur déclaratif | `tools/sim.py` → `wiki/simulation.html` (305 Ko) | 6 histoires en delta sur un même code, garde-fous bornés (richesse par tête 3-30, populations 2-25 M), divergence mesurée. Page autonome, **sans design**, possédée par une autre chaîne. |
| Moteur de cycles | `tools/cycles.py` | Calcule Terres hors ligne → `run.json`. Déterministe (deux empreintes identiques). |

Le défaut de fond : **trois fronts pour une seule histoire**, et le monde écrit
dans du JavaScript au lieu d'être lu depuis des données. C'est ce qui rend chaque
ajout risqué.

## La séparation que je propose

Trois couches, une seule vérité par couche, et un contrat entre elles.

```
1. MOTEUR          quel monde, à quelle date, avec quelles causes
   data/simulation/world.json + scenarios/*.json     (déclaratif, sim.py)
   tools/cycles.py → edition/terres/run.json          (physique, Terres)
   → sortie : un ÉTAT daté (populations, richesse, détenteurs, routes, balafres)

2. RÉCIT           ce que l'état produit comme événements datés
   data/recit/evenements.json   ← généré, jamais écrit à la main dans le JS
   chaque événement : { id, annee, ere, lieux[], acteurs[], type, titre,
                        cause, consequence, poids, calques[], source }
   → sortie : la chronologie causale, seule chose que le front lit

3. FRONT           atlas interactif « Kings and Generals », explorable
   edition/atlas/ (réécrit) : carte, curseur de temps, liste d'événements,
   calques (politique, routes, richesses, créatures, balafres), zoom/pan.
```

**Ce qui change concrètement** : le front ne contient plus aucun fait du monde.
Il lit `evenements.json` et `world.json` au chargement. Ajouter une bataille,
déplacer une route ou changer une frontière devient une édition de données, sans
toucher au JS ni recalibrer un tableau d'index — c'est la cause de la fragilité
actuelle.

**Le mode « séquencé » reste, mais cesse d'être le mode principal.** Aujourd'hui
l'atlas est une vidéo qu'on laisse défiler. Le mode principal devient
l'exploration : on zoome sur une région, on clique un lieu, on lit ses
événements dans l'ordre, on saute d'une ère à l'autre. Le bouton « lecture »
existe toujours, mais il joue un **chapitre** (une ère, une campagne), pas les
5 000 ans d'affilée.

## Ce que le front montre (mode Kings and Generals)

- **La carte est politique d'abord.** Teintes par détenteur à l'instant `t`, avec
  interpolation douce entre deux États connus — jamais une couleur par événement.
  Frontières épaisses pour un royaume, pointillés pour une influence, gradient
  pour une sphère culturelle sans souverain (les Tribus, l'Infiltration).
- **Le curseur de temps est l'axe principal** : de −6000 à l'an 0, gradué par
  ère, avec les 12 balafres et les 3 guerres du codex marquées dessus.
- **Un panneau d'événement** : à gauche la liste filtrée (ère, région, type,
  acteur), à droite la fiche de l'événement — cause, conséquence, lieux, acteurs,
  la planche si elle existe, et les événements liés (avant/après).
- **Des calques qu'on allume un par un** : politique, routes et flux, richesse et
  gisements, créatures, balafres et réparations, population. Chaque calque a sa
  propre légende ; deux calques lisibles valent mieux que cinq superposés.
- **Zoom/pan réel** avec trois niveaux de détail : continent, région (119 bassins),
  site (22 centres + les ~60 bourgs). À chaque niveau, le texte change — un
  cartographe ne lit pas la même chose sur un continent et sur un port.
- **Rien d'anonyme** : chaque forme cliquable dit ce qu'elle est, sa date de
  naissance et son détenteur. Si la donnée n'existe pas, on ne dessine pas.

## Comment Terres alimente le front, sans frontend à lui

Terres reste un moteur privé. Il publie trois choses, et rien d'autre :

1. **un état par date** (`etat/annee.json` ou un seul fichier indexé par pas) :
   population, richesse par tête, eau potable, sel, grain, détenteurs ;
2. **des balafres** avec leur date d'apparition, leur effet, leur éventuelle
   réparation — c'est le cœur narratif de Terres, et ce sont des événements
   comme les autres dans le récit ;
3. **des routes et des flux** à chaque pas, pour le calque « routes ».

Pas de page dédiée, pas de sélecteur de scénario en ligne : `wiki/simulation.html`
reste ce qu'il est (le poste de contrôle du moteur déclaratif) et n'est pas
présenté comme un livrable au lecteur.

## Le moteur narratif adaptatif

C'est la pièce neuve. Il transforme un état et un delta en récit :

- **Entrée** : `world.json` + un scénario (delta JSON) + l'état calculé.
- **Sortie** : `evenements.json`, causalement lié — chaque événement cite ce qui
  l'a produit (`cause`) et ce qu'il change (`consequence`, `effets[]` sur des
  variables d'état).
- **Règle d'écriture** : un événement n'existe que si une variable franchit un
  seuil mesurable (famine, rupture de route, épuisement d'un gisement, réparation
  d'une balafre). Les événements techniques (`initialisation`, comparaisons de
  scénarios) n'entrent pas dans le récit.
- **Adaptatif** : changer un paramètre du monde refait l'état, donc les
  événements, donc la carte. C'est le test d'agilité : plusieurs histoires
  crédibles sortent du **même code**, en ne touchant qu'à du JSON.
- **Jamais de phrase réutilisée** d'un événement à l'autre : la prose est écrite
  événement par événement, pas produite par un gabarit.

## Ordre de travail proposé

1. ✅ **Fait le 18/12 : extraction des événements.** `tools/extraire_evenements.js`
   charge les trois moteurs nécessaires (`chronique`, `bourgs`, `origines`) hors du
   navigateur, appelle `historyOf(generate())` — le chemin réel du front — et écrit
   `data/recit/evenements.json`. Résultat mesuré : **146 événements**, de −6000 à
   l'an 0, 12 lieux cités, 5 types (`o` 60, `m` 33, `local` 32, `r` 12, `c` 9),
   aucun sans titre ni sans texte ni sans lieu. 35 Ko de données au lieu de 45 Ko de
   JavaScript. Reste à faire : le contrôle de parité **à l'écran** (mêmes dates,
   mêmes titres que l'atlas actuel) avant de réécrire le front.
2. **Contrat de données** (`data/recit/` + schéma) et branchement du front sur
   `evenements.json`. Contrôle : le front affiche les mêmes 146 événements, mêmes
   dates, mêmes lieux, qu'avant.
3. **Front explorable** : carte politique, curseur de temps, fiche d'événement,
   zoom/pan, deux calques (politique, routes). C'est le livrable que Stan regarde.
4. **Branchement Terres** : balafres, richesse, population, flux comme calques et
   comme événements.
5. **Moteur narratif** : génération des événements depuis l'état + seuils, sur
   `canon` d'abord, avec les garde-fous déjà bornés.
6. **Chapitres joués** : le bouton « lecture » rejoue une ère, une campagne, une
   balafre — plus jamais les 5 000 ans d'un trait.

Chaque étape a son critère mesurable, et aucune ne réécrit `/atlas/` en
production avant d'être passée par `tools/publier_site.py`.

## Arbitrages tranchés (18/12)

1. ✅ **Un seul front.** L'atlas explorable absorbe le récit **et** les sorties de
   Terres. Une seule DA, un seul endroit à montrer.
2. **Fond de carte : les détenteurs par défaut**, phénomènes en calques — en
   attente de confirmation explicite, mais c'est ce que suppose le point 1.
3. **Grain des événements** : à trancher au moment du front (groupement par
   décennie avec compteur, détail à la demande — recommandation).
4. **Terres** : n'est pas un simulateur de balafres. Il porte **tous les
   mouvements et centres de population, les richesses, les essors techniques,
   commerciaux et agricoles**. Modèle et bornes de réalisme : `docs/MODELE-TERRES.md`.
   Reste ouvert : le frein forestier à 0,5 (scénario `temoin` vs `forets`).
