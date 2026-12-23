/* codex.js — chapitres repliables, sans cacher le texte quand le script ne
   tourne pas. Chaque <h2> du corps devient la poignée d'un <details> ouvert :
   la page se lit exactement comme avant, et le bouton du sommaire les referme
   tous d'un coup pour relire une section. */
(function () {
  var btn = document.getElementById('plier');
  var prose = document.querySelector('.prose');
  if (!btn || !prose) return;
  var heads = Array.prototype.filter.call(prose.children, function (n) {
    return n.tagName === 'H2';
  });
  if (!heads.length) { btn.remove(); return; }

  var groups = heads.map(function (h) {
    var box = document.createElement('details');
    box.className = 'chapitre';
    box.open = true;
    var sum = document.createElement('summary');
    h.parentNode.insertBefore(box, h);
    sum.appendChild(h);
    box.appendChild(sum);
    var node = h.nextElementSibling;
    while (node && node.tagName !== 'H2') {
      var following = node.nextElementSibling;
      box.appendChild(node);
      node = following;
    }
    return box;
  });

  btn.addEventListener('click', function () {
    var anyOpen = groups.some(function (d) { return d.open; });
    groups.forEach(function (d) { d.open = !anyOpen; });
    btn.textContent = anyOpen ? 'Déplier les chapitres' : 'Replier les chapitres';
  });
})();
