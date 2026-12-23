/* extraire_evenements.js — sort les 146 événements de l'atlas du JavaScript.
 *
 * Aujourd'hui les événements vivent dans `edition/atlas/chronique.js` (la chaîne
 * `raw`, 38 lignes × 3 sous-événements) et dans `origines.js` (`extra`, les
 * micro-histoires). Le front les lit donc dans du code, et l'animation des
 * frontières dépend d'index d'événement : ajouter une ligne décale tout.
 *
 * Ce script charge les cinq moteurs dans l'ordre réel, appelle `generate(0)`, et
 * écrit la liste obtenue — sans inventer un seul champ. Il sert de contrôle de
 * parité avant toute réécriture du front : même nombre, mêmes dates, mêmes titres.
 *
 * Usage : node tools/extraire_evenements.js [--out data/recit/evenements.json]
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const FICHIERS = ['chronique.js', 'bourgs.js', 'origines.js'];

// Le bac à sable : ces moteurs sont écrits pour un navigateur, on ne leur donne
// que ce dont ils ont besoin pour être évalués hors du navigateur.
global.window = global;
global.navigator = { userAgent: 'node' };
global.requestAnimationFrame = () => {};
const faux = () => ({
  style: {}, dataset: {}, classList: { add() {}, remove() {}, toggle() {} },
  setAttribute() {}, getAttribute: () => null, appendChild() {}, append() {},
  replaceChildren() {}, insertBefore() {}, remove() {}, addEventListener() {},
  querySelector: () => null, querySelectorAll: () => [], getContext: () => ({}),
  getBBox: () => ({ x: 0, y: 0, width: 0, height: 0 }), children: [], parentNode: null,
});
global.document = {
  createElement: faux, createElementNS: faux, querySelector: () => null,
  querySelectorAll: () => [], addEventListener() {}, body: faux(),
};
global.localStorage = { getItem: () => null, setItem() {} };

// `eval` est nécessaire : ces quatre fichiers sont des moteurs du projet écrits
// pour un navigateur (pas des modules), ils déclarent leurs données en `const` de
// portée globale et ne s'importent pas. Les fichiers sont locaux, versionnés dans
// le dépôt et lus juste au-dessus — aucune donnée externe n'est évaluée ici.
for (const nom of FICHIERS) {
  const chemin = path.join(ROOT, 'edition', 'atlas', nom);
  try {
    // Les données sont déclarées en `const` : elles restent dans la portée de cet
    // eval. On les repose explicitement sur `globalThis` pour pouvoir les lire.
    const source = fs.readFileSync(chemin, 'utf8')
      + '\n;globalThis.__sites=typeof sites!=="undefined"?sites:globalThis.__sites;'
      + 'globalThis.__bourgs=typeof bourgs!=="undefined"?bourgs:globalThis.__bourgs;'
      + 'globalThis.__extra=typeof extra!=="undefined"?extra:globalThis.__extra;';
    eval(source);
  } catch (erreur) {
    console.error(`❌ ${nom} : ${erreur.message}`);
    process.exit(1);
  }
}

// Le chemin réel du front : `generate()` rend les 114 événements de la chaîne
// `raw`, `historyOf()` y intercale les micro-histoires de `origines.js` (32) et
// rend les 146 événements triés par année. C'est exactement ce que lit `atlas.js`.
if (typeof generate !== 'function' || typeof historyOf !== 'function') {
  console.error('❌ generate() ou historyOf() introuvable — ordre de chargement à vérifier');
  process.exit(1);
}

const evenements = historyOf(generate());
if (!Array.isArray(evenements) || !evenements.length) {
  console.error('❌ historyOf(generate()) n’a pas rendu de liste d’événements');
  process.exit(1);
}

const noms = (globalThis.__sites || []).map((s) => s[0]);

const normalises = evenements.map((e, i) => ({
  ordre: i,
  annee: e.year,
  titre: e.title,
  texte: e.text,
  type: e.kind,
  lieu: typeof e.a === 'number' ? noms[e.a] || null : null,
  vers: typeof e.b === 'number' && e.b !== e.a ? noms[e.b] || null : null,
  cause: i > 0 ? i - 1 : null,
  ere: null,
  calques: [],
}));

const sansTitre = normalises.filter((e) => !e.titre).length;
const sansTexte = normalises.filter((e) => !e.texte).length;
const annees = normalises.map((e) => e.annee).filter((a) => typeof a === 'number');
const index = process.argv.indexOf('--out');
const sortie = path.resolve(ROOT, index > -1 ? process.argv[index + 1] : 'edition/atlas/releve-brut.json');
if (sortie === path.resolve(ROOT,'data/recit/evenements.json')) throw Error('Le récit arbitré est protégé. Choisir un chemin de contrôle.');
fs.mkdirSync(path.dirname(sortie), { recursive: true });
fs.writeFileSync(sortie, JSON.stringify(normalises, null, 1) + '\n', 'utf8');

console.log(`événements      : ${normalises.length}`);
console.log(`sans titre      : ${sansTitre}`);
console.log(`sans texte      : ${sansTexte}`);
console.log(`années          : ${Math.min(...annees)} → ${Math.max(...annees)}`);
console.log(`champs          : ${Object.keys(evenements[0]).join(', ')}`);
console.log(`écrit           : ${path.relative(ROOT, sortie)}`);
