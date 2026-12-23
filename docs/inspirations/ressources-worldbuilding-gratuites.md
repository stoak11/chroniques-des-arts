# Ressources worldbuilding gratuites — inspiration pour les Chroniques

> Source : Reel Facebook « 5 FREE FANTASY WORLDBUILDING WEBSITE RESOURCES » par Truleewritesthings (2264352481630254). Partagé par Stan le 2026-12-23.
> Le contenu complet du reel est derrière un mur de connexion Facebook ; les 5 ressources ci-dessous sont reconstituées par recoupement de plusieurs sources citant la même sélection (StoryFlint, Julia Malone, FreeVTT, Kanka).
> Document élargi avec des ressources complémentaires pertinentes pour le codex.

## Les 5 ressources citées dans le reel

### 1. Fantasy Name Generators — fantasynamegenerators.com
**Gratuit, sans limite.** 1400+ générateurs de noms par culture, créature, genre, lieu, objet.

**Pour nous :** Génération de noms pour personnages secondaires, lieux mineurs, artefacts. Utile pour peupler rapidement les tables de bifurcation et les PNJ périphériques du bac. Les générateurs par « cultural background » peuvent inspirer des familles linguistiques cohérentes pour nos 8 arts / cultures.

**Alerte :** Noms génériques fantasy. À distordre/surcharger pour éviter le pastiche. Garder pour le squelette, pas pour les personnages-clefs.

---

### 2. World Anvil — worldanvil.com
**Gratuit avec paliers payants.** Wiki structuré : articles, timelines, cartes interactives, arbres généalogiques, gestion de campagne RPG.

**Pour nous :** Modèle d'organisation à étudier — leurs templates d'articles (personnages, lieux, organisations, événements) sont un bon benchmark pour la structure du codex. La fonctionnalité « timeline interactive » est exactement ce qu'on veut pour la chronologie des Chroniques. Leurs cartes interactives avec marqueurs = référence pour l'ATLAS.

**Alerte :** Free tier = mondes publics par défaut. Pas de monde privé sans abonnement. On ne migre pas là-dedans — le codex reste local en Markdown — mais on peut piquer des modèles de structure.

**Action :** Créer un compte gratuit pour étudier leurs templates d'articles et leur modèle de timeline. Récupérer les champs qui nous manquent dans le schéma du codex.

---

### 3. Inkarnate — inkarnate.com
**Gratuit avec paliers payants.** Outil de cartographie fantasy en navigateur : cartes de monde, régions, villes, donjons. Style peinture à la main.

**Pour nous :** Cartographie visuelle pour le codex. On a déjà des cartes procédurales (atlas_terrain.py, carte2.png) mais Inkarnate permet des cartes « faites main » avec esthétique fantasy pour les illustrations du wiki/codex. Le free tier permet de tester ; le Pro ($5/mo) pour usage commercial.

**Alerte :** Cartes fermées, pas d'export de données géographiques exploitables pour la simulation. À utiliser pour le visuel, pas pour le moteur.

**Action :** Tester le free tier pour produire une carte stylisée du monde connu (continent principal, points clefs) à inclure dans le codex comme illustration de référence.

---

### 4. Campfire Writing — campfirewriting.com
**Gratuit avec paliers payants.** Modules : personnages, magie, timelines, manuscrits. Interface modulaire pour romans.

**Pour nous :** Le module « magic systems » est pertinent — structurer un système magique avec règles, composantes, limites. Peut servir de contre-référence pour notre système des 8 arts / énergie divine / Tisserrand. Le module manuscrit pourrait servir pour la trilogie romanesque (Pilier 4 du ROADMAP).

**Alerte :** Free tier très limité (quelques entrées par module). Pas de stockage local — tout dans le cloud. On garde l'approche locale Markdown du codex.

**Action :** Étudier leur structure de module « magic system » pour voir si des champs nous manquent dans notre description des 8 arts.

---

### 5. Donjon — donjon.bin.sh
**Grratuit, open-source.** Générateurs RPG : donjons, villes, tavernes, PNJ, trésors, rencontres aléatoires, calendriers fantasy, générateurs de monde.

**Pour nous :** Générateurs procéduraux pour peupler les tables de bac à sable. Le générateur de calendrier fantasy peut inspirer le système calendaire des Chroniques. Générateurs de PNJ et de tavernes = matière première pour les bifurcations de tables.

**Action :** Récupérer la logique des générateurs de calendrier et de monde procédural comme inspiration pour la génération déclarative de notre simulation.

---

## Ressources complémentaires identifiées (hors reel, pertinentes pour nous)

### Kanka — kanka.io
**Gratuit sans limite réelle.** Wiki de campagne RPG : campagnes illimitées, entrées illimitées, joueurs illimités. Mondes privés par défaut. Calendriers custom, timelines, cartes interactives, quêtes, permissions par joueur. Export complet gratuit.

**Pour nous :** Le concurrent open-source-friendly de World Anvil. Modèle d'organisation et de permissions pertinent pour la gestion multi-tables des Chroniques. Leurs calendriers custom = référence pour notre calendrier fantasy.

---

### Azgaar's Fantasy Map Generator — azgaar.github.io
**Gratuit, open-source.** Générateur de cartes de monde procédural : tectonique, climat, biomes, rivières, cultures, États, routes, villes. Export SVG, JSON, PNG.

**Pour nous :** **Directement utilisable.** Génération procédurale de mondes avec cohérence géographique. L'export JSON peut alimenter notre simulation. Les couches (biomes, cultures, États) correspondent aux couches de l'ATLAS. À intégrer comme brique dans le pipeline de génération de monde.

**Action prioritaire :** Tester la génération d'un monde avec nos paramètres (8 cultures / 8 arts) et exporter le résultat. Évaluer l'intégration avec atlas_terrain.py.

---

### Obsidian — obsidian.md
**Gratuit (local).** App de notes Markdown locale avec backlinks, graph view, plugins communautaires.

**Pour nous :** Notre codex est déjà en Markdown local. Obsidian est le client naturel pour naviguer le codex hors Hermes. À recommander à Stan pour consultation/lécture. Les plugins community (fantasy calendar, dice roller, statblocks) peuvent servir pour la visualisation des règles RPG.

**Action :** Rédiger un guide d'installation Obsidian + ouverture du dossier arpent-codex comme vault. Plugins recommandés : Fantasy Calendar, Wikilinks, Graph View.

---

### FightWrite — fightwrite.net
**Gratuit.** Ressources sur l'écriture de scènes de combat : anatomie des blessures, armes, techniques, erreurs courantes.

**Pour nous :** Référence pour les scènes de combat dans la trilogie romanesque et les mécaniques de blessures du RPG (on a déjà rpg-blessures-et-legendes.md). Précision anatomique et tactique sans tomber dans le manuel.

---

### Worldbuilding Stack Exchange — worldbuilding.stackexchange.com
**Gratuit.** Communauté Q&A sur le worldbuilding. Ressources communautaires, listes de ressources.

**Pour nous :** Source d'inspiration pour résoudre des questions de cohérence (économie, écologie, linguistique, politique). La liste de ressources communautaire est un bon point d'entrée pour aller plus loin sur un sujet précis.

---

## Synthèse : ce qui est actionnable maintenant

| Priorité | Ressource | Action concrète | Effort |
|----------|-----------|-----------------|--------|
| 1 | Azgaar's Map Generator | Générer un monde test avec nos paramètres, exporter JSON/SVG | 1h |
| 2 | World Anvil (compte gratuit) | Étudier leurs templates d'articles + timeline, récupérer les champs manquants | 30min |
| 3 | Obsidian | Installer + ouvrir le codex comme vault pour Stan | 15min |
| 4 | Kanka | Étudier leur modèle de calendrier fantasy et permissions multi-joueurs | 30min |
| 5 | Donjon | Récupérer la logique des générateurs de calendrier/monde | 20min |
| 6 | Inkarnate (free tier) | Produire une carte stylisée du monde connu | 1h |
| 7 | FightWrite | Référence pour les scènes de combat (trilogie + RPG) | lecture |

## Ce qu'on ne fait pas

- **Migrer le codex vers World Anvil / Kanka / Campfire** — le codex reste en Markdown local, versionné, sous Hermes. Ces outils sont des références, pas des destinations.
- **Payer un abonnement** pour l'instant — on exploite les free tiers et open-source d'abord.
- **Utiliser des noms générés bruts** — les générateurs de noms servent de squelette, tout est surchargé/tranformé pour l'univers des Chroniques.
