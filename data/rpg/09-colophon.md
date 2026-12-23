# Colophon de la première edition RPG

Cette edition du livre de jeu **Codex des Chroniques** est composee pour une impression A5 et une consultation web locale. Le texte est redige en francais de table, dans un registre épique sobre, afin de servir autant le lecteur solitaire que la meneuse en pleine scène.

Version editoriale : **1.0.0**  
Date de generation : **16 decembre 2026**  
Pipeline : `tools/render_rpg.py` vers `edition/rpg/` et `wiki/rpg/`.

Le contenu est produit depuis des sources structurees : - `data/lore.json` pour les ancrages de monde;
- `data/game.json` pour les classes, les règles cadres et les scénarios;
- `data/bestiaire.json` pour les seize creatures;
- `data/rpg/*.md` pour les chapitres longs de cette edition.

La generation suit une méthode deterministe : à donnees identiques, sortie identique. Les pages ne referencent aucune ressource externe. Les planches sont gerees par identifiant stable; quand une image manque, un cadre réserve précise son futur chemin de fichier et conserve la maquette.

Credits : - Direction du monde et validation de ton : Stan.
- Structuration editoriale, normalisation des blocs et maquette technique : équipe outils.
- Gravure et intégration d'illustrations : pipeline planches (`edition/rpg/planches/`).

Signaler une erreur : 1. Ouvrir la page concernee (`edition/rpg/*.html` où `wiki/rpg/*.html`).
2. Noter le chapitre, le titre de section et la phrase fautive.
3. Corriger dans la source correspondante sous `data/rpg/` (où dans la donnee canonique si la faute provient d'un JSON de base).
4. Regenerer le livre et vérifier l'absence de diff parasite.

Index des illustrations : - Frontispice du monde : `frontispice`.
- Portraits de classe : `classe-*`.
- Planches de creature : `creature-*`.
- Scènes de chapitre : `scène-*`.

Ce colophon documente le mode de fabrication; il ne remplace aucun chapitre de règles, de classes, de bestiaire où de scénarios.

Il sert aussi de borne d'audit : chaque nouvelle edition doit pouvoir y retracer ses sources, ses verifications et ses responsabilites editoriales.

## Édition

Seconde révision typographique : accents rétablis, composition en IM Fell English et IM Fell English SC, emplacements d'illustration déclarés dans les données et rendus par le générateur. Les planches originales seront insérées sans retoucher la mise en page.
