# Modèle de Terres — ce que le moteur doit calculer, et d'après quoi

> **Archive de cadrage, remplacée par la tête de REPRISE.md.** Stan : Premières −15 → an 0 (fin commémorée), Secondes et trilogie en 120 ; aucun frein forestier. Ne pas réextraire vers le récit. Ne pas déduire les dates de l’ancien atlas.

Arbitrage de Stan, 18/12 : Terres ne sert pas qu'aux balafres. Il porte **tous les
mouvements et les centres de population, les richesses, les essors techniques,
commerciaux et agricoles**. Le modèle doit être **réaliste et lié** : calé sur les
courbes et les phénomènes de l'histoire démographique et technique réelle, puis
modifié par les arts. Un seul front : l'atlas explorable lit ce que ce moteur
produit.

## 1. Ce que le moteur produit

Par bassin (119) et par centre (22), à chaque pas de temps :

| Variable | Signification |
|---|---|
| `population` | habitants du bassin, des centres et des bourgs |
| `richesse_par_tete` | produit par personne, en unités internes comparables |
| `capital_technique` | jeu de techniques acquises, chacune avec sa **part d'adoption** 0-1 |
| `rendement_agricole` | fertilité × eau × surface × technique, la capacité nourricière |
| `structure_urbaine` | part urbaine, taille des centres, primatie |
| `reseaux` | routes ouvertes, marchés atteints, coût de transport |
| `stock` | réserves alimentaires, semences, métal, sel, grain |

Les **balafres** sont un cas particulier de ce que le moteur sait faire (un choc
localisé, sa réparation, ses suites), pas sa raison d'être.

## 2. Les lois, tirées de l'histoire réelle

Ce sont les repères qui rendent le résultat crédible. Ils servent de **bornes de
contrôle**, pas de décoration.

**Croissance.** Avant 1820, le monde croît lentement : environ **0,12 à 0,15 % par
an** de population et de produit par tête, sur des siècles. Entre l'an 1 et 1820,
le niveau de vie de l'Occident **double à peine**, de ~600 à ~1 200 dollars
internationaux 1990 (Maddison). Un moteur qui produit 2 % par an sur 5 000 ans
produit un monde absurde.

**Le plancher et le plafond.** Le seuil de subsistance est d'environ **400 $** par
personne et par an ; les sociétés organiques avancées atteignent **deux à trois
fois** le niveau des plus pauvres, pas davantage avant la machine. Il y a donc un
**plafond organique** : la richesse par tête stagne tant que la technique ne
change pas.

**Urbanisation.** Avant le XIVe siècle, l'Europe vit à **2-3 % en ville**. De 1500
à 1700, la part urbaine européenne passe de **5,6 % à 9,2 %** (villes de plus de
10 000 habitants, De Vries). La Chine reste à **3-4 %** jusqu'au XIXe siècle. Les
régions pré-industrielles les plus avancées plafonnent à **20-30 %** (Pays-Bas,
Italie du Nord). Et la plus grande ville du monde pré-industriel **ne dépasse
guère le million** : c'est un plafond à ne pas franchir.

**Diffusion technique.** Elle suit une **courbe en S** (Griliches, 1957, sur le
maïs hybride ; Mansfield ensuite) : adoption lente, accélération, saturation. Le
**délai d'adoption moyen** vaut 41 à 50 ans dans les séries historiques, et il se
compte en **siècles** pour les techniques anciennes. Pour le fer, la transition
se lit à 100 ans avant et après le point d'accélération (Turner). Une technique se
répand **depuis ses foyers**, vite près d'eux, lentement en périphérie, et jamais
partout à la fois.

**Les chocs sont la règle.** Disettes, épidémies, guerres et mauvaises années ne
sont pas des exceptions : ils font la variance. Le modèle doit produire des
**effondrements locaux récurrents** (mortalité de famine ≤ 8 % d'une population
régionale par événement) sur une tendance lente — c'est la signature d'un monde
pré-industriel.

## 3. Comment les arts entrent dans le modèle

Règle de conception : **un art ne change jamais le régime de croissance
mondiale.** Il agit comme un **modificateur local**, sur un ou deux coefficients
identifiables, avec un effet borné. Ce qui reste vrai : le plafond organique tient,
la ville ne dépasse pas le million, la technique diffuse en S.

| Art | Ce qu'il modifie | Effet réaliste visé |
|---|---|---|
| Lumineux | rendement agricole indirect + variance des disettes | monte la capacité nourricière d'une région de 10-20 %, écrase les pointes de famine autour des temples |
| Runique | durée de vie des outils, durabilité, transport lourd | allonge l'usage des biens (moins de réinvestissement), ouvre les axes souterrains |
| Sorcellerie | transformation de la matière, métallurgie, verrerie | pousse la production artisanale au-dessus de la capacité organique, mais **coûte de la vie** : la population qui l'entretient plafonne |
| Astrologie | calendriers, prévision des alignements, navigation | réduit le coût du transport et des stocks (moins de pertes), accélère l'adoption technique près des temples |
| Naturel | renouvellement des sols (agroforesterie) | relève la fertilité **dans la durée** au lieu de l'épuiser — le seul art qui touche la soutenabilité |
| Sang | productivité de l'élevage, domestication | augmente le rendement animal et la mobilité, avec des hybrides coûteux |
| Tisserrand | **prélèvement** : serments extorqués, dettes converties | ne produit rien : il **déplace** la richesse vers le réseau — creuse les inégalités et freine l'accumulation locale |
| Éloquence | rare, de haut rang | change une règle du monde sur un point précis : à manier comme un événement, jamais comme un coefficient |

Le meilleur test de crédibilité : **retirer un art** doit changer la carte
visiblement (où sont les villes, qui est riche) **sans** changer la tendance
mondiale.

## 4. Le lien entre le moteur et le récit — ce que ça veut dire

C'est le point qui bloque, donc sans jargon.

Le moteur ne raconte rien. Il calcule des **chiffres datés** : qui vit où, avec
combien, avec quelles techniques, relié par quelles routes.

Le récit ne calcule rien. Il **nomme ce qui a franchi un seuil**. Rien d'autre :
un événement n'existe que parce qu'une variable a bougé au-delà d'un seuil, et son
texte dit **par quoi**. C'est ça, « le moteur est lié au récit » : les deux
parlent des mêmes variables, et l'événement est la phrase qu'on met sur un
changement de chiffre.

Un exemple, avec les vraies étapes :

1. Un clan runique ouvre un axe souterrain entre Karak-Dûn et la mine voisine →
   `routes[a][b] = ouverte`, coût de transport divisé par trois.
2. Le minerai arrive au bourg → `capital_technique["forge à soufflet"]` passe de
   0,2 à 0,6 par adoption (courbe en S) sur 80 ans.
3. Le rendement de l'atelier monte, `richesse_par_tete` du bassin passe de 460 à
   610 en deux siècles — soit environ 0,14 % par an : réaliste.
4. La nourriture à importer augmente → la demande de grain crée une route
   commerciale vers la plaine → un bourg naît sur ce trajet.
5. La région passe au-dessus de sa capacité agricole une mauvaise année →
   `famine`, 6 % de mortalité, **l'événement s'écrit**.

L'événement final ne dit pas « Karak-Dûn a grandi ». Il dit : *« Les forges de
Karak-Dûn tirent maintenant leur minerai de la galerie neuve ; le bourg du
carrefour double, et la mauvaise année de −3170 y laisse trois cents tombes. »*
Cause, lieu, chiffre, conséquence. Le moteur a fourni les quatre.

Et l'inverse compte autant : si un paramètre change et **qu'aucun seuil n'est
franchi**, il ne se passe rien et le récit reste muet. Un événement sans cause
mesurable dans l'état est un mensonge, et c'est ce qu'il faut interdire.

## 5. Contrôles de réalisme (à exécuter, pas à croire)

- population mondiale à l'an 0 ≈ **100 millions** ;
- croissance annuelle moyenne **≤ 0,2 %** hors chocs sur toute la période ;
- richesse par tête bornée **400 → 4 000** (plafond organique), jamais 27,36 pour
  huit régions différentes ;
- part urbaine : **2-3 %** au début, **5-10 %** à l'an 0, aucune ville au-dessus
  du million, courbe rang-taille des villes proche d'une loi de Zipf ;
- corrélation de rang ≥ **0,5** entre fertilité + minéraux accessibles et richesse
  par tête (règle déjà en vigueur) ;
- tout écart > **40 %** entre deux régions voisines justifié par un événement
  daté de la chronologie ;
- conservation : `avant + verse = reste + livre + perte` à chaque pas ;
- **test de retrait d'art** : la carte change, la tendance mondiale ne change pas.

## 6. Ce que ça demande dans le code

- ajouter `capital_technique` (jeu de techniques, part d'adoption, année de
  première adoption par bassin) et la fonction d'adoption en S, avec distance au
  foyer ;
- séparer `rendement_agricole` de `population` (aujourd'hui la capacité et la
  population se confondent, ce qui interdit la vraie famine) ;
- ajouter la structure urbaine (part urbaine, taille des centres, primatie) ;
- écrire les événements dans `data/recit/evenements.json` — même fichier que
  l'atlas, mêmes champs — au lieu de les garder dans le calcul ;
- garder `tools/cycles.py` déterministe et `tools/checkup.py` vert.

## 7. Ce qui reste à trancher

Le **frein forestier à 0,5** de Terres III : expérimental, non canon. Tant qu'il
n'est pas arbitré, le front ne publie pas ce monde comme s'il était vrai. Ma
recommandation : le traiter comme un *scénario* (`temoin` sans frein, `forets`
avec), et publier `temoin` tant que Stan n'a pas dit lequel est le monde.
