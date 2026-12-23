# Préparer un run propre — ce qui manque, et dans quel ordre

> **Archive de cadrage, remplacée par la tête de REPRISE.md.** Stan : Premières −15 → an 0 (fin commémorée), Secondes et trilogie en 120 ; aucun frein forestier. Ne pas réextraire vers le récit. Ne pas déduire les dates de l’ancien atlas.

État au 18/12, après les arbitrages de la soirée. Ce document répond à une seule
question : **de quoi a-t-on besoin pour refaire une simulation propre, événements
compris, avec des propositions d'événements dynamiques ?** Ce qui est en main ne
se redemande pas ; ce qui manque est listé, et séparé entre ce qui dépend de Stan
et ce que je fais seul.

## 1. Ce qui est en main

| Pièce | État |
|---|---|
| Grille des ères | arrêtée et **appliquée** : an 0 = fin des Premières, chute de Symphonie −5000 ouvrant les longues Guerres, Secondes en l'an 100 |
| Événements | **146**, extraits du JavaScript vers `data/recit/evenements.json`, réancrés, −6000 → an 100, années croissantes, ères recalculées (Tribus 15 · Éloquence 26 · Âge antique et infiltration 91 · Premières 3 · Entre-Deux-Guerres 10 · Secondes 1) |
| Registre de continuité | 75 décisions canon, `memoire.py audit` à 0 écart |
| Modèle du monde | `docs/MODELE-TERRES.md` : variables, lois réelles, place des huit arts, contrôles de réalisme |
| Architecture | `docs/ATLAS-SIMULATION.md` : moteur → récit → front, un seul front |
| Porte de contrôle | `tools/checkup.py` vert (build idempotent, miroir, atlas, édition, roman) |

## 2. Ce qu'il me faut de Stan (six points, rien d'autre)

1. **L'année de fondation d'Aethelar** par le prophète lumineux — c'est l'origine du
   calendrier lumineux. L'atlas place des bâtisseurs à −4900 ; il faut la date.
2. **Le début des Premières Guerres Tisserrandes.** J'ai posé le dernier siècle
   avant l'an 0 (−100 → an 0). Si la conquête a duré deux siècles ou dix ans, ça
   change la densité d'événements de cette ère.
3. **L'origine du calendrier ancien** : la chute de Symphonie, donc notre −5000
   (c'est ma lecture), ou un autre événement ?
4. **Le frein forestier de Terres** : je le traite en scénario `temoin` (sans) et
   `forets` (avec 0,5) et je publie `temoin` tant que rien n'est arbitré.
5. **La naissance des huit arts.** Sont-ils tous nés à la Divergence, ou
   successivement ? Un seul paramètre, mais c'est lui qui décide si les arts se
   diffusent en courbes décalées (intéressant) ou tous au même instant (plat).
6. **Le protocole de validation des propositions** (ci-dessous) : tu confirmes la
   forme « garder / retoucher / écarter » et le rythme des lots.

## 3. Ce que je fais seul, dans l'ordre

1. **Contrat de données** — schéma de `evenements.json` et de l'état daté, une
   seule vérité par champ, avec un contrôle qui refuse un événement sans cause.
2. **Front explorable v1** — carte politique interpolée, curseur de temps, liste
   filtrable, fiche d'événement, zoom/pan, deux calques (politique, routes).
   Publié seulement après le contrôle de parité à l'écran avec l'atlas actuel.
3. **Terres** — séparer capacité agricole et population (aujourd'hui confondues,
   ce qui interdit la vraie famine), ajouter la diffusion technique en S, la
   structure urbaine, puis brancher les arts comme modificateurs locaux.
4. **Moteur narratif** — la taxonomie et les seuils, puis les propositions.

## 4. Les propositions d'événements dynamiques

Le moteur n'écrit pas directement dans le canon. Il **propose**, et voici la forme
que je propose pour ce travail à deux.

**Taxonomie** (chaque type a un déclencheur chiffré, pas une règle de style) :

| Type | Déclencheur sur l'état |
|---|---|
| Essor agricole | rendement franchit +15 % sur une génération (technique ou sols) |
| Essor commercial | flux sur une route +50 %, ou nouvelle route praticable |
| Essor technique | part d'adoption d'une technique franchit 20 %, 50 %, 85 % |
| Fondation | un bourg dépasse le seuil de population ou de marché |
| Famine | population > capacité agricole × 1,1, une mauvaise année |
| Épidémie | densité urbaine + échange élevé, tirage armé par la mortalité observée |
| Guerre / front | deux détenteurs, contention sur une ressource ou un passage |
| Migration | capacité agricole − population > 10 % pendant une décennie |
| Épuisement | réserve d'un gisement < 10 ans d'exploitation |
| Balafre / réparation | événement imposé par le scénario ou par la géologie |
| Adoption d'un art | un art entre dans une région (voisinage, route, échange) |
| Infiltration révélée | découverte locale des signes tisserrands |
| Succession politique | mort d'un détenteur, règle de succession de sa culture |

**Garde-fous de forme** (déjà éprouvés sur le moteur déclaratif) : cooldown ≥ 40 ans
entre deux événements du même type dans la même région ; aucun type au-dessus de
25 % du total ; les crises longues se consolident en `cycle` avec `phases[]` ;
aucun événement technique dans le récit ; les migrations **déplacent** les gens au
lieu de les dupliquer ; un événement sans cause mesurable dans l'état est refusé
par le contrôle.

**Ce que contient une proposition** : `annee`, `ere`, `lieu`, `acteur`, `type`,
`cause` (la variable et le seuil franchi, avec le chiffre), `conséquence`
attendue, `poids` (pour l'affichage), et `provenance` (moteur, version du code,
graine) — de quoi rejouer exactement la proposition.

**Le protocole à deux** : le moteur écrit `data/recit/propositions.json`. Je t'en
présente un lot de dix à vingt, avec pour chacune la cause chiffrée et le lieu.
Tu réponds **garder / retoucher / écarter**. Ce qui est gardé passe dans
`evenements.json` avec sa provenance ; ce qui est écarté est consigné pour que le
moteur ne le repropose pas ; ce qui est retouché revient au lot suivant. Un lot
n'est présentable que si **chaque** proposition porte sa cause chiffrée — sinon je
le retravaille avant de te le montrer.

## 5. Le run propre, et ses contrôles

```bash
PY=/home/debian/arpent-codex/.venv/bin/python
$PY -B tools/cycles.py && sha256sum edition/terres/run.json   # déterminisme : deux fois le même hash
$PY   tools/moteur_recit.py --scenario canon                  # état → événements
$PY   tools/checkup.py                                        # porte unique, tout doit passer
```

Critères d'acceptation d'un run, à mesurer et non à croire :

- **déterminisme** : deux exécutions, même empreinte ;
- **réalisme** : croissance annuelle ≤ 0,2 % hors chocs, richesse par tête dans
  400-4 000, part urbaine 2-3 % au début et 5-10 % à l'an 100, aucune ville
  au-dessus du million ;
- **causalité** : 100 % des événements du récit ont une cause mesurable, et
  **aucun** événement technique n'apparaît ;
- **conservation** : `avant + verse = reste + livre + perte` à chaque pas ;
- **divergence** : changer un paramètre du monde change la carte, sans changer la
  tendance mondiale (test de retrait d'art).
