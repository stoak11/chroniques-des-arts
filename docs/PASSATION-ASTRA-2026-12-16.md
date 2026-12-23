# Passation — Codex des Chroniques
### Document de reprise pour une session IA qui n'a pas vécu ce qui suit

**Destinataire** : la session Astra (ChatGPT) qui reprend la main sur le projet.
**Auteur** : session Hermes du 16 décembre 2026, qui a produit ce document après avoir
elle-même cassé puis réparé deux choses — c'est écrit plus bas, noir sur blanc.
**Propriétaire** : Stan Bana. **Règle absolue** : c'est lui qui tranche le monde ; aucune
décision de lore ne s'invente, on la lui demande ou on la marque `<!-- À DÉCIDER -->`.

---

## 1. Où tout vit

| Quoi | Chemin |
|---|---|
| Projet | `/home/debian/arpent-codex` (VPS Debian, 2 cœurs, 6 Go, aucun GPU) |
| Interpréteur | `/home/debian/arpent-codex/.venv/bin/python` (jamais `python3` système) |
| Site servi | `https://wie-be80.stanislasbanaszuk.com/codex/` ← Caddy monte `wiki/` en lecture seule |
| Codex narratif (vérité) | `00-foundations.md` |
| Données (ce qui est publié) | `data/*.json` : `lore.json`, `game.json`, `bestiaire.json`, `pages.json`, `iconographie.json`, `simulation/`, `sim/`, `rpg/`, `atlas/` |
| Build de contrôle | `wiki-v2/` — sortie du générateur, **pas** le site |
| Atlas dynamique | `edition/atlas/` (source) → doit être copié dans `wiki/atlas/` |
| Livre RPG | `edition/rpg/` (source, 13 pages) → servi à `/codex/rpg/` |

Architecture à deux couches, **et c'est là que tout se joue** :

- `00-foundations.md` est la **vérité narrative** — il gagne en cas de conflit.
- `data/` est ce qui est **publié et généré**.
- On édite `data/`, on **génère** `wiki/` et `edition/`. Une correction faite dans le HTML
  revient dans les données par `tools/mirror.py pull` (le miroir inverse).

Commandes utiles :

```bash
PY=/home/debian/arpent-codex/.venv/bin/python
$PY tools/build.py                 # data/ → wiki/  (bloque les pages éditées à la main, rc=3)
$PY tools/publier.py --dry-run     # ce qui serait publié, avec garde-fous
$PY tools/checkup.py               # porte de contrôle unique : base, monde, atlas, simulation, édition, roman
$PY tools/divergence.py --strict   # agilité des histoires alternatives
$PY tools/shot.py page.html out.png  # rendre une page en PNG pour la REGARDER
```

---

## 2. L'état vérifié, ce soir

- **Codex** : `00-foundations.md`, 1 146 lignes, 83 Ko. Section « Symboles et Iconographie »
  ajoutée à l'Art Lumineux.
- **RPG** : **8 classes jouables** (Prêtre Lumineux, Sorcier, Druidon/Naturel, Maître Runique,
  Shaman, Astrologue, Chevaucheur de Condors, Commerçant maritime/Chevaucheur de Tritons),
  **3 voies cachées** (Éloquence rang III+, Tisserrand, Tisserrand repenti). 16 créatures.
  Livre servi à `/codex/rpg/` : le monde 13 649 mots, le bestiaire 10 106, les classes 3 221,
  les voies cachées 2 716, 58 emplacements d'illustration déclarés.
- **Simulation** : 20 régions, **toutes** avec leur géologie (sols, relief, eau, fertilité,
  minéraux **avec leur accessibilité** et leurs réserves finies). Trois îles volcaniques,
  quatre puissances nouvelles, la Citadelle à 8 % des terres, somme des territoires 1,000.
  **Ce qui a été corrigé** : la richesse dérivait d'un plafond (huit régions à 27,36 par tête)
  et contredisait la fertilité (le royaume-rivière, le plus fertile, était le plus pauvre).
  Désormais : corrélation de rang **0,771** entre fertilité + minéraux accessibles et richesse
  par tête, aucune région à la même valeur, et tout écart de plus de 40 % porte son événement
  causal dans la chronologie.
- **8 histoires alternatives** en deltas du même monde (canon, sans-parricide, corruption,
  cols-fermés, citadelle-détruite, sans-condors, éruption majeure, îles volcaniques tardives).
  Chaque alternative fait diverger ≥ 3 des 5 critères structurels.
- **Atlas** : la version **dynamique historique** (frise AN −5000 → AN 0, migrations, table des
  habitants, légende) — `atlas.js`, `chronique.js`, `bourgs.js`, `origines.js`, `marches.js`,
  plus `terre.webp`, `masque.png`, `relief.webp`.
- **Plans** : 21 lieux, 21 plans vectoriels (libellés convertis en **tracés**, donc aucune
  substitution de police possible à l'impression) + 21 aperçus PNG.
- **Wiki** : 12 pages de contenu enrichies et publiées avec leurs gravures — par exemple
  `art-lumineux.html` 1 214 mots et 3 gravures, `art-sorcellerie.html` 1 515 mots.
- **Roman** : plan en 30 chapitres, scène d'ouverture (2 487 mots), chronique de la Première
  Guerre de l'Éloquence (4 685 mots).
- **Budget images** : 7,23 $ engagés sur un plafond porté à **25 $** (≈ 6 centimes la gravure).

---

## 3. Les deux incidents de ce soir — à lire avant de toucher au site

### Incident 1 — la carte a disparu (16:29)

J'ai copié `wiki-v2/` (le **build de contrôle du générateur**) par-dessus `wiki/` (**le site
servi**). Trois choses ont été écrasées d'un coup :

1. **la page d'accueil** — remplacée par celle du build de contrôle, qui est un autre design ;
2. **la page de la carte** — `wiki-v2/carte.html` ne contient pas `world_map.png`, image que
   **le générateur ne possède pas**. La carte du monde a donc disparu de la page ;
3. **la feuille de style** `assets/style-v2.css`.

Tout a été restauré depuis une sauvegarde prise avant la copie (accueil identique à l'octet,
carte de retour, 3 365 191 octets servis en 200).

### Incident 2 — l'atlas dynamique écrasé (15:34)

En fusionnant le lot des plans de ville, `cp -a plans3/wiki/atlas/. wiki/atlas/` a remplacé
`wiki/atlas/index.html` — la page d'entrée de **l'atlas dynamique** — par une **page statique
générée** (25 Ko, qui ne charge aucun script). Les cinq moteurs JS et les images étaient
intacts ; seule l'entrée avait été écrasée. Restaurée depuis `edition/atlas/index.html`.

### La cause unique des deux

**Un générateur qui ne possède pas un fichier le réécrit quand même.** `wiki/` est alimenté par
**deux chaînes qui s'ignorent** : le pipeline du codex (pages statiques) et celui de l'atlas
(page dynamique + monde fixe). Aucune ne sait que l'autre possède certains fichiers.

### Les règles qui en découlent — non négociables

1. **Ne jamais publier un arbre entier.** On publie une **liste blanche** de pages de contenu.
2. **Fichiers protégés**, jamais remplacés par un générateur : `index.html`, `carte.html`,
   `simulation.html`, `atlas/index.html`, `world_map*.png`, `assets/style-v2.css`.
   Ils portent soit une décision de design, soit une image que le générateur ne gère pas.
3. **Sauvegarde horodatée avant toute copie** vers `wiki/`.
4. **Après publication, suivre chaque lien et chaque image.** Un compte de mots ne prouve rien :
   une page peut être plus riche en texte et avoir perdu sa carte. Un seul 404 ⇒ restauration.
5. **Regarder, pas lire un rapport.** `tools/shot.py` rend une page en PNG ; on l'ouvre et on la
   juge. C'est ce qui a révélé le biais de composition des images, les accords cassés, la mitre
   interdite — aucun rapport ne les signalait.
6. **Le rapport d'un agent n'est pas une preuve.** Re-exécuter soi-même, dans l'arbre réel.

`tools/publier.py` applique désormais 1 à 4 : liste blanche, liste protégée, sauvegarde, et
contrôle des liens avec **restauration automatique** si un seul échoue.

---

## 4. Ce qui est au placard

- **La génération d'images est arrêtée.** Stan a jugé le résultat minable : on ne relance
  aucune passe de gravures sans qu'il le demande. Les images déjà produites restent en place
  **là où elles sont pertinentes** (12 pages de wiki, 24 planches du livre, 21 plans vectoriels).
- Les variantes d'essai ne sont pas des livrables : `wiki-lumineux-2b`, `wiki-lumineux-3b`,
  `wiki-lumineux-3c`.

---

## 5. Décisions en attente (ne rien inventer à sa place)

1. **Les deux têtes de l'aigle bicéphale** : que signifient-elles, laquelle regarde le trône
   impérial, laquelle le trône du Porte-Flamme, et l'Église le porte-t-elle aussi ?
2. **Le lexique** : `pape → le Porte-Flamme`, `messe → la Veillée`, `cathédrale → le Grand Phare`
   sont appliqués. Restent « clergé catholique, évêques, archevêques, cardinaux » dans
   `data/lore.json` — non tranché.
3. **Iconographie** : aucune croix, aucune mitre, aucune crosse, aucun nimbe. Symboles autorisés :
   soleil rayonnant, flammes, **phares**, torches, aigle bicéphale. Source machine :
   `data/iconographie.json`.
4. **La prose du livre** est en retard sur celle du wiki : la passe éditoriale n'a touché que
   six chapitres du livre.
5. **Le chapitre des classes** est passé de ~5 500 à 3 221 mots en passant de dix classes à huit.
   En partie normal, mais il y a probablement de la matière perdue.

---

## 6. Ce que je ferais à ta place, dans cet ordre

1. **Lire `PROJECT.md`** (cap et état des chantiers) puis `docs/ARCHITECTURE.md` (contrat de la
   base). Ensuite seulement, ouvrir le site.
2. **Ne pas toucher à `wiki/`** sans passer par `tools/publier.py --dry-run` d'abord.
3. **Relier l'atlas dynamique aux paramètres de simulation.** C'est ce que Stan attend et ça
   n'est pas fait : l'atlas a ses propres `marches.js` / `origines.js` écrits à la main, tandis
   que la simulation vit dans `data/simulation/world.json` et `data/sim/`. Il faut un
   générateur qui produise les étapes de l'atlas **depuis les données de simulation**, et le
   vérifier par un double rendu (0 diff).
4. **Rendre le RPG visible** — fait ce soir : `wiki/rpg.html` porte désormais une bannière vers
   `rpg/index.html`. Reste à faire proprement dans le générateur, pas seulement dans le HTML.
5. **Finir la passe éditoriale du livre**, chapitre par chapitre, en gardant chaque fait et
   chaque seuil intacts.

---

## 7. La barre de qualité, telle que Stan l'a formulée

- **Pas de « trop IA »** : dégradés lisses, compositions génériques, annonces triomphales sur
  du contenu moyen. Il rejette explicitement.
- **La prose s'écrit, elle ne se synthétise pas.** Une page qui énumère ses propres faits est
  jugée « abrupte ». Chaque page s'ouvre sur une scène qui plante un décor, varie la longueur
  des phrases, et ajoute du concret — odeurs, prix, gestes, dictons — dont au moins deux détails
  de vie quotidienne que le codex ne contenait pas.
- **Tout fait non tranché se marque** `<!-- À DÉCIDER : … -->`, jamais inventé en douce.
- **Une contrainte non mesurable n'est pas une contrainte.** Écrire le seuil et coller la
  mesure : « corrélation de rang ≥ 0,5 », « 0 `<text>` dans les SVG », « deux builds ⇒ 0 diff ».
- **Livrer du beau ou prévenir que ce n'est pas encore beau.** Jamais annoncer sans avoir regardé.

---

## 8. Les erreurs que j'ai commises aujourd'hui, pour que tu ne les refasses pas

| Erreur | Ce qu'il fallait faire |
|---|---|
| Publier `wiki-v2/` par-dessus `wiki/` | Publier une liste blanche de pages, jamais un arbre |
| Croire qu'un compte de mots prouve une page | Suivre chaque lien **et chaque image** après publication |
| Fusionner `wiki/atlas/` sans savoir qui la possède | Connaître le propriétaire de chaque fichier avant de copier |
| Annoncer « les liens sont à jour » après une vérification partielle | Vérifier d'abord, annoncer ensuite — dans cet ordre |
| Chercher la bonne version de la carte en devinant | Mettre les versions côte à côte et demander laquelle |

---

*Fin de la passation. Le projet est sain, vérifié lien par lien, et rien de ce qui a été cassé
aujourd'hui n'est irrécupérable — mais deux fois de suite la même famille de bug a coûté la
soirée à Stan. Le garde-fou existe maintenant : `tools/publier.py`.*
