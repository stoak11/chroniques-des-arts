# ARCHITECTURE — Codex des Chroniques : base partagée, miroir, édition, simulation

> Document de référence pour tout agent (Cursor, Hermes) qui touche ce projet.
> Principe : **une seule base de données, deux sorties générées (wiki + édition), et un miroir qui remonte les corrections.**

---

## 1. Le problème actuel

Le contenu vit à deux endroits qui divergent :
- `gen_pages.py` contient le texte **codé en dur** dans des chaînes HTML → génère `wiki/` (92 pages).
- `edition/lore.json` (60 pages markdown) + `edition/game.json` (règles/bestiaire/scénarios/classes en markdown) → `bind.py` génère `edition/` (77 pages reliées).

Résultat : corriger un fait du monde oblige à le corriger deux fois, et rien ne détecte la divergence.

## 2. La cible

```
arpent-codex/
├── data/                      ← SOURCE DE VÉRITÉ UNIQUE. On n'édite que ça.
│   ├── lore.json              pages du monde : {id,title,group,art,quote,body(markdown),order}
│   ├── game.json              règles / bestiaire narratif / scénarios (markdown) + classes
│   ├── bestiaire.json         créatures structurées (stats, attaques, dangerosité)
│   ├── classes.json           10 classes structurées (stats, voies, équipement)
│   ├── sim/                   sorties du moteur de simulation (scenarios.json, séries)
│   └── .backup/<timestamp>/   sauvegardes automatiques avant toute écriture
├── tools/
│   ├── build.py               data/ → wiki/ + edition/   (build idempotent)
│   ├── mirror.py              check | pull  (remontée des éditions HTML vers data/)
│   ├── sim.py                 simulation v3 : éco + démographie + pouvoir
│   └── render_book.py         livrets imprimables (livret joueur, livret MJ, écran)
├── wiki/                      généré — chaque bloc porte son origine
├── edition/                   généré — livrets + folios
├── AGENTS.md                  doctrine courte pour Cursor
└── docs/ARCHITECTURE.md       ce fichier
```

## 3. Contrat de build

`python3 tools/build.py` doit :
1. Lire **uniquement** `data/` (jamais de contenu codé en dur dans le code).
2. Écrire `wiki/` et `edition/` de façon **idempotente** (deux builds de suite = zéro diff).
3. Refuser d'écraser un fichier HTML qui a été modifié à la main depuis le dernier build (voir §4), sauf `--force`.
4. Afficher un compte-rendu : pages écrites, pages inchangées, pages bloquées.

Chaque bloc généré depuis la base est balisé :

```html
<div class="lore-body" data-src="lore.json#cosmogonie#body" data-hash="sha1:…">
  …contenu rendu depuis le markdown…
</div>
```

`data-src` = `fichier#id#champ`, `data-hash` = sha1 du texte source (markdown) au moment du build.

## 4. Contrat du miroir

Le miroir, c'est le droit de corriger dans le HTML **sans perdre la correction**.

- `python3 tools/mirror.py check`
  → pour chaque bloc balisé, recalcule le hash du **HTML** et le compare à un hash du HTML enregistré au build (`.build-manifest.json`). Différent = quelqu'un a édité la page. Sort la liste des blocs divergents, avec le texte modifié.
- `python3 tools/mirror.py pull [--page wiki/cosmogonie.html]`
  → convertit le bloc HTML modifié en markdown, écrit dans `data/` (avec sauvegarde dans `data/.backup/<ts>/`), affiche un diff unifié, puis met à jour `.build-manifest.json`.
- `python3 tools/mirror.py push`
  → rebuild complet après pull.

Règle d'or : **on ne perd jamais une correction**. Si `build.py` voit une page dont le HTML ne correspond plus au manifeste, il la bloque et demande `pull` (ou `--force`).

## 5. Édition 1 (livrets)

`tools/render_book.py` produit `edition/premiere-edition/` :

| Fichier | Contenu |
|---|---|
| `index.html` | sommaire de l'édition, liens vers les livrets |
| `livret-joueur.html` | création de personnage, 6 attributs, réserve énergétique, les 10 classes, équipement, combat de base, magie, progression, fiche |
| `livret-mj.html` | règles avancées, tables de résolution, panique, corruption Tisserrand, énergie divine, bestiaire complet, PNJ, tables aléatoires, 3 scénarios |
| `ecran-mj.html` | écran 4 volets, tables de référence condensées |
| `fiches/` | fiche de personnage imprimable, fiche de créature, feuille de combat |
| `print.css` | pagination A4, en-têtes, pieds de page, marges de reliure |

Contraintes typographiques : palette existante (or `#c59d57`, rouge `#821d18`, parchemin `#f3e9d2`), polices Cinzel / EB Garamond (déjà dans `edition/`), pas de dépendance réseau au build, impression noir et blanc lisible.

## 6. Simulation

`tools/sim.py` : modèle éco + démographie + pouvoir, sur la carte et la chronologie existantes.
- entrées : `data/sim/params.json` (ressources, routes, populations initiales, arts par région)
- moteur : pas de temps annuel sur 6 ères, événements causaux (famine → migration → guerre → diaspora)
- sorties : `data/sim/scenarios.json` (3 scénarios), séries temporelles, et `wiki/simulation.html` avec graphiques SVG générés à la main (aucune lib JS).

## 7. Règles d'écriture du contenu

- Français, accents corrects, ton du codex (entre Tolkien et Warhammer, soft fantasy épique, fataliste sans être grimdark).
- Ne jamais inventer un fait de monde sans le marquer : `<!-- À DÉCIDER: … -->` dans le markdown, ou `"confiance": "inféré"` dans le JSON.
- Le codex `00-foundations.md` reste la **source narrative amont** ; `data/` est la **source d'édition**. En cas de conflit, `00-foundations.md` gagne et `data/` doit être corrigé.
- Aucun contenu codé en dur dans les scripts : le code lit `data/`, point.
