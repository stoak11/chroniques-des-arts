# Codex des Chroniques — Roadmap Générale

> Cap à long terme : [des courts animés aux mondes des joueurs](VISION-CHRONIQUES.md). Cette feuille de route détaille les premiers chantiers : jeu de rôle papier, trilogie et jeu vidéo, nourris par le Codex, l’atlas et la simulation.

---

## ÉTAT ACTUEL — Ce qui existe (Déc 2026)

### Monde & Codex
- ✅ **Cosmogonie complète** — dieux/étoiles, parricide fondateur, planète=corps, énergie divine, courants téluriques
- ✅ **8 prophètes & 8 arts magiques** — chacun détaillé : nature, pratique, culture, institutions, sous-écoles
- ✅ **Guerres de l'Éloquence** — première guerre, extermination des prophètes, ruse de Tserand
- ✅ **Guerres Tisserrandes** — premier essai (échec), infiltration, diaspora
- ✅ **Trilogie** — outline complet Livre I-III + épilogue, à deux voix, intrigues détaillées
- ✅ **Créatures non-humaines** — dragons, wyvernes, tritons, géants, griffons (esquisses)
- ✅ **Chronologie** — 6 ères de -5000 à AN 0+, événements clés
- ✅ **Questions en suspens** — 7 threads narratifs ouverts

### Atlas & Simulation
- ✅ **Carte du monde** — v4, continent "Terre du Dieu Mort", 12+ lieux, routes, océans, reliefs, bestiaire
- ✅ **Atlas historique interactif** — 54 événements × 3 scénarios, timeline animée, flux migratoires/économiques/conquêtes
- ✅ **Moteur de simulation** — `story_engine_v2.py` génère événements liés causalement, populations, richesses
- ✅ **Vidéo de recap** — screen capture de l'atlas (6min54, 3 scénarios)

### Édition & Wiki
- ✅ **Wiki web statique** — 76 pages HTML, navigation, recherche, 8 pages d'arts, cosmogonie, chronologie, bestiaire, carte
- ✅ **Édition reliée** — 60 folios + 10 fiches de classe, CSS parchemin, fonts Cinzel/EB Garamond, grain
- ✅ **Illustrations** — 18 gravures noir et blanc (style eau-forte), 7 planches originales, couverture hero
- ✅ **Système RPG** — `rpg_system.json` v0.1 (attributs, énergie, classes), `story_engine_v2.py`
- ✅ **Handout** — briefing complet pour transfert de contexte IA

---

## PILIER 1 — RPG TABLETOP

### Objectif
Un livre de règles + un bestiaire + un écran + des scénarios prêts à jouer. Système propriétaire, inspiration Warhammer RPG 1ère édition (dark fantasy, fataliste).

### Phase 1 — Fondations (en partie faites)
- [x] Système de base v0.1 — attributs (6 caracs), énergie, mécanique core
- [x] 10 classes définies (fiches HTML)
- [ ] **Finaliser le système de résolution** — tables de combat, magie, panique, corruption Tisserrand
- [ ] **Équilibrer les 10 classes** — progression, sous-classes, arbres de compétences
- [ ] **Système d'énergie divine** — mécanique de puisage, coût, risque de surcharge
- [ ] **Système Tisserrand** — corruption, drain, détection, contre-mesures (le ciseau runique)

### Phase 2 — Contenu playable
- [ ] **Bestiaire complet** — toutes les créatures du codex avec stats (dragons, wyvernes, tritons, géants, golems, zombies Tisserrand)
- [ ] **Bestiaire des adversaires humains** — chevaliers lumineux, sorciers, shamans, lieutenants Tisserrand
- [ ] **Scénarios prêts à jouer** — 3-5 one-shots + 1 campagne courte se déroulant pendant la trilogie
- [ ] **Générateur de PNJ** —工具 pour le MJ
- [ ] **Tables aléatoires** — rencontres, trésors, événements de voyage, effets de corruption

### Phase 3 — Production
- [ ] **Livre de règles** — mise en page finale, illustrations intégrées, PDF + impression
- [ ] **Écran du MJ** — tables de référence, prix, énergie, combat
- [ ] **Fiches de personnage** — versions imprimables (le `fiche.html` existe en web)
- [ ] **Sets de dés** — specs visuelles (symboles des 8 arts)
- [ ] **Playtest** — 3-5 sessions, collecte de feedback, ajustements

---

## PILIER 2 — ROMAN TRILOGIE

### Objectif
Trois volumes + épilogue. Récit à deux voix (le garçon / la fille). Mythe épique, ton entre Seigneur des Anneaux et Warhammer.

### Ce qui existe
- ✅ **Outline complet** — Livre I-III + épilogue, scène par scène, dans `00-foundations.md` sections V
- ✅ **Personnages** — les deux héros, Tserand, prophètes, lieutenants, calif astrologue
- ✅ **Intrigues secondaires** — guerre civile, remède des 6 arts, bataille de la forêt, course aux artefacts

### Phase 1 — Rédaction Livre I
- [ ] **Plan détaillé chapitre par chapitre** — découper l'outline en ~25-30 chapitres
- [ ] **Voix narrative** — établir le ton des deux narrateurs, leur style, leur vocabulaire
- [ ] **Premier jet Livre I** — "Investigation, Découverte, et Chute"
  - [ ] Acte 1 — la découverte de l'infiltration Tisserrand
  - [ ] Acte 2 — le voyage chez les Runiques, expansion du monde
  - [ ] Acte 3 — la chute de l'Empire, la fuite vers la Citadelle
  - [ ] La fille commence la sorcellerie, le garçon cherche sa voie
- [ ] **Relecture & révision** — cohérence, rythme, voix

### Phase 2 — Rédaction Livre II
- [ ] **Plan détaillé** — 9 beats majeurs (communion Naturel → séparation → conversion → trahison → guerre civile → remède → test → bataille de la forêt → fuite sud)
- [ ] **Premier draft** — le pivot dramatique : la fille rejoint Tserand
- [ ] **La romance Tserand** — il tombe amoureux d'elle, elle de sa vision
- [ ] **Le ciseau runique** — scène clé du remède, test sur le chevalier contaminé
- [ ] **Bataille de la forêt** — séquence climactique, la forêt brûle

### Phase 3 — Rédaction Livre III
- [ ] **Plan détaillé** — guerre totale, fédération des cultures, révélation de Tserand, défaites, troupes d'élite, prophète sorcier, bataille finale
- [ ] **Le garçon apprend l'Éloquence** — course aux artefacts, art perdu
- [ ] **Bataille finale** — le garçon tue la fille, tue Tserand
- [ ] **Épilogue** — victoire creuse, le garçon aigri refonde l'école de l'Éloquence

### Phase 4 — Production
- [ ] **Relecture globale** — cohérence sur les 3 volumes, threads résolus
- [ ] **Cartographie narrative** — vérifier que chaque événement de l'atlas a sa place
- [ ] **Illustrations** — couvertures des 3 volumes + cartes internes
- [ ] **Édition** — mise en page, format, impression ou publication numérique

---

## PILIER 3 — PORTAGE JEU VIDÉO

### Objectif
Transformer le monde en jeu vidéo. Plusieurs formats possibles — à définir ensemble.

### Phase 0 — Définition du format
- [ ] **Décider le genre** — RPG isométrique (Baldur's Gate), action-RPG (Witcher), tactique (Total War), ou autre ?
- [ ] **Scope** — indie (1-3 personnes) ou studio ? Budget ? Timeline ?
- [ ] **Plateforme** — PC, console, mobile ? Unity, Unreal, Godot ?
- [ ] **Périmètre narratif** — suivre la trilogie ? Histoire parallèle ? Sandbox dans le monde ?

### Phase 1 — Prototype
- [ ] **Document de design** — Game Design Document (GDD) complet
- [ ] **Prototype jouable** — un système de combat, un dialogue, une carte
- [ ] **Système d'énergie divine** — transposer la mécanique RPG en jeu vidéo
- [ ] **Système Tisserrand** — corruption visible, gameplay asymétrique
- [ ] **Carte 3D** — à partir de l'atlas existant, modèle de hauteur, biomes

### Phase 2 — Production
- [ ] **Pipeline d'assets** — terrain, architecture, créatures, personnages
- [ ] **Système de dialogue** — conversation, choix, branchements
- [ ] **Système de quête** — journal, objectifs, récompenses
- [ ] **IA des créatures** — comportements de combat, déplacement, flocking
- [ ] **Audio** — musique d'ambiance, effets sonores, doublage (FR)

### Phase 3 — Contenu
- [ ] **Campagne principale** — adaptation de la trilogie ou histoire originale
- [ ] **Contenu secondaire** — quêtes, donjons, exploration
- [ ] **Bestiaire 3D** — modélisation et animation des créatures
- [ ] **Localisation** — FR + EN minimum

---

## PILIER TRANSVERSE — Simulation & Atlas

### Objectif
La simulation économique et démographique qui nourrit tout : le rapport de force, les migrations, les inventions, l'histoire. C'est le moteur qui donne crédit au monde.

### Ce qui existe
- ✅ **Story engine v2** — génère des événements liés causalement
- ✅ **Atlas interactif** — 54 events × 3 scénarios, populations, richesses, conquêtes
- ✅ **Vidéo de recap** — brut, 3 scénarios joués

### Améliorations à apporter
- [ ] **Modèle économique** — production, commerce, rareté des ressources (fer, sel, cristaux, potions, bois)
- [ ] **Modèle démographique** — naissances, migrations, diasporas, épidémies
- [ ] **Modèle de pouvoir** — influence des arts, puissance militaire, réseaux Tisserrand
- [ ] **Inventions & découvertes** — timeline technologique (forge runique, cristal, navigation, parchemins)
- [ ] **Visualisation des données** — graphiques de population, courbes de pouvoir, cartes de chaleur
- [ ] **Vidéo de recap v2** — narration, graphiques animés, musique, transitions fluides
- [ ] **Atlas v5** — zoom, filtres temporels, vue politique, vue économique, vue religieuse

---

## PRIORISATION SUGGÉRÉE

### Court terme (prochaines semaines)
1. **Finaliser le système RPG** — tables, équilibrage, bestiaire avec stats
2. **Scénario RPG one-shot** — un aventure prête à jouer pour playtest
3. **Simulation v3** — modèle éco + démo + pouvoir, visualisation
4. **Plan détaillé Livre I** — chapitrage, première scène

### Moyen terme (1-3 mois)
5. **Premier draft Livre I** — rédaction
6. **Vidéo de recap v2** — avec narration et graphiques
7. **Prototype jeu vidéo** — GDD + prototype jouable basique
8. **Playtest RPG** — sessions de test

### Long terme (3-12 mois)
9. **Rédaction Livre II et III**
10. **Production RPG** — livre de règles, écran, PDF
11. **Développement jeu vidéo** — production d'assets, contenu
12. **Publication** — roman + RPG + jeu

---

## NOTES

- Le codex (`00-foundations.md`, 1114 lignes) est la source de vérité unique
- Le `HANDOUT.md` permet de transférer le contexte à un autre modèle IA
- L'atlas est en ligne : https://wie-be80.stanislasbanaszuk.com/codex/atlas/
- La vidéo de recap : https://wie-be80.stanislasbanaszuk.com/codex/atlas_recap.mp4
- Le wiki complet : https://wie-be80.stanislasbanaszuk.com/codex/
