# PROJECT.md — Cap du projet « Codex des Chroniques »

> Cinéma : [atelier privé](studio/ad-astra/ETAT.md) · V2 gelée, préproduction hors ligne uniquement.

> Reprise intersessions : lire REPRISE.md et data/ontologie/SCHEMA.md, lancer `.venv/bin/python tools/memoire.py reprise`.
>
> Étoile du Nord. Tout chantier, toute session, tout agent part de ce fichier.
> Si tu ouvres une nouvelle conversation avec Hermes, fais-lui lire ce fichier d'abord :
> il contient le cap, l'état des chantiers et les règles de travail.

## Le cap de Stan · 16 décembre 2026

Prendre le temps d’écrire ensemble une histoire qui mérite qu’on y retourne. Les récits courts font découvrir ce monde, la trilogie et les films en racontent des époques différentes, chaque table peut en changer le cours et partager le film de sa propre aventure. Voir [la vision à long terme](VISION-CHRONIQUES.md). Priorité immédiate : narration. Cette vision ne lance aucune production vidéo.

## Socle éditorial et premiers objectifs

Un monde de fantasy (15 ans de gestation, ton entre Tolkien et Warhammer) qui se publie sous
trois formes : un **wiki web**, une **édition imprimable** (livrets + livre de jeu de rôle),
et un **atlas** (carte, plans de villes, zones remarquables). Le tout alimenté par une
**chronologie simulée** qui donne de la causalité à l'histoire. Objectif long terme :
une trilogie romanesque, un jeu de rôle de table jouable, et un RPG 3D.

## Le principe qui gouverne tout : une base, des sorties générées

```
data/          SOURCE DE VÉRITÉ — le seul endroit où l'on écrit le contenu
  lore.json       60 pages du monde (markdown)
  pages.json      les 92 URL du wiki (navigation, emblèmes, filiation)
  game.json       règles et scénarios (8 fiches historiques ; cible : 9 départs dont Sans-Art, 2 voies cachées)
  bestiaire.json  16 créatures structurées
  atlas/lieux.json 21 lieux (villes, forteresses, zones) + coordonnées carte
  simulation/world.json    registre du monde (ères, régions, factions, routes, créatures, lieux)
  simulation/scenarios/*.json  chaque histoire = un delta, pas une copie
  illustration/   corpus de style (58 gravures) + chaîne LoRA
  rpg/            textes longs du livre de règles
tools/         les générateurs (build, mirror, render_rpg, sim, make_plans, engrave, qc_lot, lora, validate_*)
wiki/ edition/ GÉNÉRÉ — on n'écrit jamais à la main dedans
```

Règles non négociables :
1. **On édite `data/`.** Si on corrige dans le HTML, on remonte par `mirror.py pull` — jamais d'écrasement silencieux.
2. **Aucun nom propre dans le code.** Le monde vit en données ; le code lit des ids.
3. **Zéro référence orpheline.** Un validateur doit échouer quand une entité citée n'existe pas, et signaler les entités déclarées mais jamais utilisées (c'est ainsi qu'on évite les trous narratifs).
4. **La preuve avant l'annonce.** Chaque livrable arrive avec ses sorties réelles : comptes, tailles, hashes, captures de validation.

## État des chantiers (mis à jour le 16/12/2026)

| Chantier | État | Où |
|---|---|---|
| Base unique + miroir | ✅ prouvé (build idempotent, blocage, pull, diff propre) | `tools/build.py`, `tools/mirror.py` |
| Wiki à parité | ✅ 92 pages, 0 en échec, contenu ≥ original | `wiki-v2/` (bascule à valider) |
| Atlas des lieux | ✅ 21 lieux, 11 plans SVG, validation 0 erreur | `data/atlas/`, `wiki/atlas/` |
| Moteur de simulation déclaratif | ✅ 6 histoires, 0 nom propre dans le code, `validate_world` | `tools/sim.py`, `data/simulation/` |
| Édition RPG v1 (livrets) | ✅ livrés | `edition/premiere-edition/` |
| Livre RPG complet | ⚠️ chapitres inégaux (règles 1 000 mots, adversaires 193) — reprise en cours | `edition/rpg/` |
| Illustrations | ⚠️ style non verrouillé ; chaîne prête (corpus 58, LoRA, gravure déterministe, QC) | `data/illustration/`, `tools/engrave.py`, `tools/lora.py` |
| Chronologie narrative | ⚠️ rédigée par gabarit — à réécrire en vraie prose | `data/sim/chronologie-narrative.md` |
| Roman (Livre I) | Plan de travail en 3 actes et 30 chapitres, à confronter au canon avant rédaction | `data/roman/livre-1/plan-chapitres.md` |

## Point de reprise · 17 décembre 2026

Coécriture par zones. Après les Naturels, les clans runiques, les Nomades et leurs frontières, nous sommes dans l’Empire Lumineux. Reprise proposée : suivre une affaire de succession entre une ancienne maison, un créancier, une maison de soins et le gouverneur. Distinguer la corruption ordinaire de l’infiltration tisserrande. Pas de mentor tisserrand dans la famille du garçon. Le cas précis reste à inventer ensemble.

Fragments retenus : `data/roman/cavaliers-automne.md` et `data/roman/livre-3/les-veillees.md`. Les derniers arbitrages sont consignés dans les sources ; régénération et contrôle des éditions à faire. Illustrations en pause. JDR : huit classes de départ, deux voies cachées.

## Comment on travaille

- **Une seule conversation pilote ce projet** (celle-ci) : tout converge sur la même `data/`, deux conversations en parallèle sur la même base produisent des incohérences.
- **Le parallélisme se fait à l'intérieur** : chaque chantier lourd part dans un job isolé (copie de travail + brief + critères chiffrés), puis je vérifie et je merge. Aujourd'hui : 4 chantiers en parallèle, tous vérifiés avant merge.
- **Ouvrir une nouvelle conversation** : seulement pour un autre sujet (Arpent, administratif, veille), ou pour reprendre le projet si la session courante est devenue trop longue — et dans ce cas, lire `PROJECT.md` + `docs/ARCHITECTURE.md` d'abord.
- **La narration est une activité à deux**, pas un job de fond : on l'écrit en session vivante (Stan narre, Hermes structure et rédige). Les jobs de fond préparent le terrain (plan de chapitres, scènes d'essai, cohérence).
- **Le budget est plafonné** : toute dépense passe par un outil qui refuse de dépasser `--max-usd` et journalise dans `data/illustration/lora/ledger.json`.

## Dépendances ouvertes

- `FAL_KEY` (ou clé BFL) pour l'entraînement du LoRA de style et la génération des planches — plafond 10 $.
- Accord pour basculer `wiki/` sur le générateur unique (le `wiki-v2/` est prêt et à parité).
