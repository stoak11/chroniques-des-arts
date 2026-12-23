# Prompt de transmission — nouveau chat, chantier atlas + simulation

> **Archive de cadrage, remplacée par la tête de REPRISE.md.** Stan : Premières −15 → an 0 (fin commémorée), Secondes et trilogie en 120 ; aucun frein forestier. Ne pas réextraire vers le récit. Ne pas déduire les dates de l’ancien atlas.

À copier tel quel au premier message d'une nouvelle conversation. Les crochets
`[...]` se remplacent si besoin ; le reste est à coller sans le modifier.

---

**Reprise Chroniques — chantier atlas, simulation et moteur narratif.**

Tu reprends un travail délégué sur « Les Chroniques des Arts » (le monde de fantasy
de Stan Bana). Le dépôt vit dans `/home/debian/arpent-codex`. Une conversation
pilote a préparé ton terrain et reprendra la main quand tu auras fini : tu rends un
état mesuré, tu ne débordes pas du périmètre, tu ne lances aucune campagne au-delà.

**À charger avant de dire quoi que ce soit**

1. La compétence **`codex-chronicles`** (obligatoire), et ses références :
   `references/simulation-engine.md`, `references/atlas-js-architecture.md`,
   `references/pipeline-data-mirror.md`.
2. **`HANDOUT-2026-12-18.md`** à la racine — **lis-le en entier avant d'agir**.
   C'est ta passation : environnement et commandes, état arbitré du monde, chantier
   en cinq étapes, pièges déjà payés, critères de recette. L'ancien `HANDOUT.md`
   n'existe plus (archivé, périmé) : ne pas s'y fier ni le chercher.
3. `PROJECT.md` puis `REPRISE.md`, puis `docs/ATLAS-SIMULATION.md`,
   `docs/MODELE-TERRES.md`, `docs/PREPARER-LE-RUN.md`.
4. `cd /home/debian/arpent-codex && .venv/bin/python tools/memoire.py reprise`
   (relais + pistes non validées). Pour un doute sur un fait du monde :
   `.venv/bin/python tools/memoire.py revue <termes>` (les 4 lots privés) et
   `tools/memoire.py audit`. Le manuscrit `00-foundations.md` gagne en cas de
   conflit ; une piste extraite n'est jamais canonique.

**Ta mission, dans l'ordre** (le détail et les critères sont dans le handout)

1. **Front explorable v1** — un seul atlas interactif, mode « Kings and Generals »,
   qui lit `data/recit/evenements.json` : carte politique interpolée, curseur de
   temps −6000 → an 100, liste filtrable, fiche d'événement, zoom/pan à trois
   niveaux, calques qu'on allume un par un. Contrôle de parité obligatoire avec
   l'atlas actuel **avant** de publier : mêmes dates, mêmes titres, mêmes lieux.
2. **Terres** — séparer capacité agricole et population, capital technique en
   courbe d'adoption, structure urbaine, puis les huit arts en modificateurs
   locaux. Bornes de réalisme et tableau des arts dans `docs/MODELE-TERRES.md`.
3. **Moteur narratif et propositions d'événements** — taxonomie à seuils, garde-fous
   de forme, et le protocole validé : lots de propositions avec cause chiffrée,
   réponse **garder / retoucher / écarter**.

**Non négociable**

- `data/` est la seule source de vérité ; aucun fait du monde dans le code ; aucune
  référence orpheline ; un validateur doit échouer quand une entité citée n'existe pas.
- Publier uniquement par `tools/publier_site.py` (liste blanche, sauvegarde,
  contrôle des liens). Ne jamais toucher `wiki/atlas/index.html` ni
  `wiki/simulation.html` : ils appartiennent à d'autres chaînes.
- Ne jamais inventer du canon : ce qui n'est pas arbitré se marque
  `<!-- À DÉCIDER : … -->` dans le manuscrit, jamais glissé dans une page.
- Les images sont au placard (verdict de Stan) : ne relancer ni entraînement, ni
  planche, ni campagne d'illustration.
- Ne pas publier ni recalculer Terres implicitement. Les fichiers privés
  (`data/ontologie/`, `docs/`, `REPRISE.md`) ne sont jamais publiés.
- La preuve avant l'annonce : comptes, empreintes, captures, sortie réelle d'une
  commande. Un rapport d'agent n'est pas une preuve — re-exécuter soi-même.

**Avant de rendre la main**

- `.venv/bin/python tools/checkup.py` → tout passe ; `tools/memoire.py audit` →
  0 écart ; `tools/planches_wiki.py verifier` → une planche par page.
- Mettre **`REPRISE.md`** à jour : ce qui a changé (mesuré), ce qui reste ouvert, ce
  qui attend une décision de Stan.
- Rendre un compte rendu court : **fait / mesuré / pas fait / à trancher**.

**Un point ouvert à reposer à Stan, jamais à trancher seul** : l'an 0 déclaré par
les vainqueurs et la fin des Premières Guerres Tisserrandes en −105 ne peuvent pas
être la même date sur un seul axe (deux lectures consignées dans `00-foundations.md`).
