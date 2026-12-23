# Roadmap digitale — App « Les Chroniques des Arts »

> Document de travail, 20 décembre 2026. Inspiré par l'analyse de Nemesis Codex (nemesiscodexapp.com) et Bardy (bardy.ai), adapté à notre univers et notre vision.
> Sources : [Nemesis Codex](https://nemesiscodexapp.com/) · [Bardy](https://www.bardy.ai/) · [Vision long terme](../VISION-CHRONIQUES.md)

---

## 1. Ce que nous avons déjà

Le codex dispose déjà de briques qui correspondent à plusieurs fonctionnalités de Nemesis Codex :

| Nemesis Codex | Notre équivalent | État |
|---|---|---|
| Battle map (VTT, fog of war) | Atlas interactif « Les Terres qui se souviennent » | ✅ Carte cliquable, timeline, stats par région |
| Villain Tracker (cartes de menace) | PNJ et factions dans `data/` | ⚠️ Données structurées, pas d'UI de suivi |
| Fiches de personnage | `classes.json` (10 classes), `fiche.html` | ⚠️ Existe en web statique, pas interactif |
| Initiative tracker | Règles dans `game.json` | ❌ Pas d'outil live |
| Campaign calendar | Chronologie (6 ères, timeline) | ✅ Simulé, pas de tracker de session |
| Encounter builder | `rpg_system.json` v0.1 | ❌ Pas de builder |
| NPCs & factions réseau | Factions dans `simulation/world.json` | ✅ Données, pas de graphe interactif |
| Paste & Go Import | — | ❌ |
| Spell Listener | — | ❌ |
| Bardy (ambiance musicale) | — | ❌ |

**Conclusion :** la base de données est solide. Ce qui manque, c'est la couche applicative — l'interface qui transforme le codex en outil vivant pour le joueur et le MJ.

---

## 2. Ce que Nemesis Codex fait et qui nous concerne

### À emprunter

**Villain Tracker — fiches de personnages récurrents**
Chaque villain : portrait, HP, CA, rang de menace (Minion → Overlord). Quand le groupe en bat un, on le marque vaincu mais il reste sur le roster. → Notre équivalent : tracker de PNJ avec un système de menace adapté à nos 8 arts (un sorcier Tisserrand ne menace pas comme un chevalier lumineux).

**Spell Listener — reconnaissance vocale de termes du monde**
Micro permanent pendant la session. Quand un joueur dit le nom d'un sort, l'outil affiche portée, temps d'incantation, durée, description. → Notre équivalent : reconnaissance des 8 arts et de leurs sous-écoles. « Je puise dans la Récolte » → affiche le coût en énergie divine, le risque de surcharge, les effets.

**Improv Rack — génération procédurale de PNJ**
Nom, traits, réaction au groupe, générés à la volée. → Utile pour les sessions orales de Stan (voice-to-text). Un bouton « génère un marchand du Glacier des moissons » → nom, métier, rumeur, attitude.

**Réseau de factions interactif**
Tap-to-connect : toucher deux entrées crée un lien visible. → Notre équivalent : graphe des factions existant déjà dans `simulation/world.json`, à rendre interactif.

**Calendrier de campagne avec repos**
Avancer le temps in-game par tap (court repos, long repos, demi-journée). → Notre équivalent : la timeline simulée existe déjà. Ajouter un mode « session » qui avance le temps du groupe.

**Paste & Go Import**
Coller un stat block → entrée modifiable. → Utile si on ouvre le système à du contenu communautaire.

### À ne pas copier tel quel

**Battle map grid-based (VTT)**
Nemesis Codex est centré sur le combat tactique 5e (grid, tokens, murs, portes). Notre univers n'est pas D&D 5e. Notre carte est narrative, pas une grille de combat. → On garde la carte interactive existante. Un VTT tactique n'est pas notre priorité.

**5e lock-in**
Nemesis Codex est verrouillé sur D&D 5e. Notre système est propriétaire (6 caracs, énergie divine, corruption Tisserrand). → On ne dépend d'aucun système externe.

**Hébergement fermé**
Nemesis Codex est hébergé chez eux — pas de serveur perso. → On garde notre architecture : `data/` en source de vérité, générations en local ou sur notre VPS.

---

## 3. Ce que Bardy fait et qui nous concerne

### À emprunter (long terme)

**Ambiance musicale contextuelle**
Bardy écoute la conversation, détecte le mood, ajuste musique et ambiance. Musique 100% humaine, IA pour la sélection. → Notre équivalent : la carte pourrait déclencher des ambiances selon la région sélectionnée (Le Verger des lendemains = thème de récolte, Le Glacier des moissons = thème de marché). Long terme seulement — pas prio sur le VPS actuel (pas de GPU, pas de streaming audio).

### À ne pas copier

**Dépendance microphone + cloud**
Bardy stream l'audio vers Soniox (transcription) + TypeSafe AI (détection de scène). → Notre VPS n'a pas les ressources pour du streaming audio temps réel. Si on fait de l'ambiance contextuelle, ce sera par sélection manuelle ou par détection de région sur la carte, pas par écoute micro.

---

## 4. Notre différenciation

| Nemesis Codex / Bardy | Les Chroniques des Arts |
|---|---|
| D&D 5e uniquement | Univers original, système propriétaire |
| Outil de table tactique (grid, tokens) | Codex vivant + atlas narratif |
| Pas de littérature | Nouvelles, roman, lore intégré |
| Hébergement fermé | `data/` en source ouverte, générations vérifiables |
| Pas de simulation | Moteur de simulation causal (éco, démo, pouvoir) |
| Musique séparée (Bardy) | Ambiance intégrée à la carte (long terme) |
| Outil pour MJ existant | Outil pour MJ + lecteur de nouvelles + monde vivant |

**Notre proposition unique :** une app qui est à la fois un outil de jeu, une bibliothèque de nouvelles, et une fenêtre sur un monde simulé vivant. Pas seulement un gestionnaire de campagne — une porte d'entrée dans l'univers.

---

## 5. Roadmap proposée — App « Les Chroniques des Arts »

### Phase 0 — Lecteur (ce qu'on peut faire maintenant)

> Objectif : donner une fenêtre de lecture sur le monde. Pas d'outil de jeu, juste l'accès.

- [ ] **App web de lecture** — les nouvelles, le lore, le bestiaire, la carte. Consommation `data/` en lecture seule.
- [ ] **Carte interactive publique** — version de l'atlas sans les outils MJ, juste l'exploration.
- [ ] **Chronologie navigable** — la timeline existante, rendue cliquable et filtrable.
- [ ] **Bestiaire illustré** — les 16 créatures avec gravures, fiches, dangerosité.
- [ ] **Bibliothèque de nouvelles** — les récits courts du codex, format lecture mobile.

### Phase 1 — Helper de joueur (court terme)

> Objectif : ce qu'un joueur apporte à la table, sur son téléphone.

- [ ] **Fiche de personnage interactive** — 10 classes, attributs, énergie divine, HP. Sync MJ ↔ joueurs.
- [ ] **Tracker d'énergie divine** — puisage, coût, risque de surcharge. Le cœur de notre système de magie.
- [ ] **Tracker de corruption Tisserrand** — l'autre mécanique centrale. Visible, progressive, angoissante.
- [ ] **Dés numériques** — avec les symboles des 8 arts. Optionnel, mais Nemesis Codex note que certains joueurs préfèrent les dés de l'app aux dés réels.
- [ ] **Notes de personnage** — journal de campagne, objectifs, secrets.

### Phase 2 — Helper de MJ (moyen terme)

> Objectif : ce que le MJ a sur son écran, à côté de la table.

- [ ] **Tracker de PNJ et villains** — inspiré de Nemesis Codex. Cartes avec portrait, menace, statut (vivant / vaincu / en fuite).
- [ ] **Générateur de PNJ procédural** — l'Improv Rack adapté. Nom, métier, rumeur, attitude, lié à un lieu de l'atlas.
- [ ] **Tracker d'initiative** — tri des tours, gestion des conditions.
- [ ] **Calendrier de session** — avancer le temps in-game (repos court, long, voyage). Branché sur la chronologie existante.
- [ ] **Constructeur de rencontres** — par CR contre le groupe. Envoie vers l'initiative.
- [ ] **Graphe de factions interactif** — qui travaille pour qui, qui cache quoi. Tap-to-connect sur les données existantes.
- [ ] **Spell/Art Listener** — reconnaissance des 8 arts et sous-écoles pendant la session. Affiche coût, portée, effet. Long terme : reconnaissance vocale. Court terme : recherche rapide par nom.

### Phase 3 — Monde vivant (moyen-long terme)

> Objectif : le monde continue sans le joueur. La simulation tourne, le lecteur revient.

- [ ] **Atlas dynamique** — la simulation tourne en fond. Les populations, richesses, migrations changent. Le joueur revient et le monde a bougé.
- [ ] **Nouvelles générées** — la simulation produit des événements ; des nouvelles courtes les racontent. Format social media (cf. vision de Stan : mini-séries dark fantasy animée).
- [ ] **Carte persistante de groupe** — chaque groupe a son monde, sa timeline, ses conséquences. La divergence survit aux mises à jour.
- [ ] **MJ IA local** — guide les séances, tient les comptes, propage les conséquences au-delà de la scène. (Pas de GPU — l'IA passe par API distante, budget plafonné.)

### Phase 4 — Ambiance immersive (long terme)

> Objectif : l'expérience sensorielle. Pas prio, pas sur le VPS actuel.

- [ ] **Ambiance musicale par région** — sélection automatique selon la zone de la carte sélectionnée.
- [ ] **Illustrations dynamiques** — les gravures existantes animent selon le contexte.
- [ ] **Audio des arts** — chaque art a une signature sonore. Le joueur entend lequel est utilisé.
- [ ] **Réalité virtuelle** — accès immersif au même monde. Vision long terme de Stan.

---

## 6. Architecture technique — principes

- **`data/` reste la source unique.** L'app consomme le codex, n'écrit jamais dedans directement. Les modifications passent par le miroir existant.
- **Génération vérifiable.** Chaque sortie affichée porte son `data-src` et son hash. Le joueur peut vérifier que ce qu'il voit vient bien du canon.
- **Offline-first.** L'app fonctionne sans connexion. La sync se fait quand le réseau revient. Pas de dépendance à un serveur cloud fermé.
- **Pas de GPU local.** Le VPS (2 cœurs, 6 Go) ne fait pas d'inférence. Les appels IA passent par API distante, budget plafonné.
- **Mobile d'abord.** Les joueurs ont leur téléphone à la table. Le MJ peut avoir un écran plus large. La lecture se fait sur n'importe quel appareil.

---

## 7. Ce qui nous sépare de Nemesis Codex — gaps à combler

| Élément | Nemesis Codex | Nous | Gap |
|---|---|---|---|
| Fiches de perso sync | ✅ temps réel | ⚠️ statique | Construire l'UI interactive |
| Battle map VTT | ✅ complet | ✅ carte narrative | Pas un gap — approche différente |
| Villain tracker | ✅ | ❌ | À construire |
| Spell listener | ✅ | ❌ | À construire (adapté aux 8 arts) |
| Initiative tracker | ✅ | ❌ | À construire |
| Encounter builder | ✅ | ❌ | À construire (CR vs notre système) |
| Générateur de PNJ | ✅ (Improv Rack) | ❌ | À construire |
| Graphe de factions | ✅ | ✅ données | À rendre interactif |
| Calendrier de session | ✅ | ✅ simulation | À brancher en mode session |
| Ambiance musicale | ✅ (Bardy) | ❌ | Long terme |
| Nouvelles / littérature | ❌ | ✅ codex | Notre avantage |
| Simulation causale | ❌ | ✅ | Notre avantage |
| Monde persistant | ❌ | ✅ (cible) | Notre avantage |

---

## 8. Priorisation suggérée

### Maint (ce mois-ci)
1. **App web de lecture** — consommer `data/` en lecture seule. Nouvelles, lore, carte, bestiaire.
2. **Fiche de personnage interactive** — 10 classes, attributs, énergie. Base du helper joueur.

### Prochain (1-3 mois)
3. **Tracker d'énergie divine + corruption** — le cœur de notre système, ce qui nous différencie.
4. **Tracker de PNJ/villains** — inspiré de Nemesis Codex, adapté à nos arts.
5. **Générateur de PNJ procédural** — branché sur les lieux de l'atlas.

### Plus tard (3-6 mois)
6. **Initiative tracker + constructeur de rencontres**
7. **Graphe de factions interactif**
8. **Calendrier de session** (branché sur la simulation)

### Long terme (6+ mois)
9. **Atlas dynamique** — simulation en fond, monde qui bouge.
10. **Nouvelles générées** — la simulation produit, l'app raconte.
11. **Ambiance immersive** — musique, audio des arts, VR.

---

## 9. Ce que ce document n'est pas

- Pas un calendrier de livraison. Les dates restent à arbitrer avec Stan.
- Pas une décision d'architecture finale. Les choix techniques (framework, hébergement, sync) sont ouverts.
- Pas un engagement de budget. Tout appel IA passe par API distante, plafond `--max-usd`, journalisation dans le ledger.
- Pas un transfert du VTT tactique. Notre carte reste narrative. Le combat se joue à l'oral, pas sur une grille.

---

*Document rédigé le 20 décembre 2026 à partir de l'analyse de Nemesis Codex et Bardy, et de la vision de Stan dans VISION-CHRONIQUES.md.*
