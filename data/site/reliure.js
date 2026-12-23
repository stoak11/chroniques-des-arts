// Enrichissement du folio existant, après ses scripts de navigation et de lecture.
(() => {
  const main = document.querySelector('main');
  const aside = document.querySelector('aside');
  const menu = document.querySelector('#menu');
  if (!main || !aside || !menu) return;
  const template = aside.querySelector('#frontispice');
  const cover = main.querySelector('.couvert');
  if (template && cover) {
    const atlas = aside.querySelector('.acces .atlas').getAttribute('href');
    const sections = ['monde','arts','peuples','bestiaire','recits'];
    // L’accueil est une page protégée : sa navigation est fournie par l’aside.
    for (const link of main.querySelectorAll('a')) {
      const ref = link.getAttribute('href');
      if ([template.dataset.ancien,'atlas/','simulation.html','terres/','carte.html'].includes(ref)) link.href = atlas;
      if (ref === 'timeline.html') {
        link.href = atlas+'?an=-6000';
        link.querySelector('span').textContent = 'De −6000 à l’an 120. Parcourir les époques, les frontières et les migrations.';
      }
      if (ref === 'guerres-tisserrandes.html') {
        link.querySelector('span').textContent = 'Les Premières Guerres prennent fin en l’an 0. Les Secondes éclatent en 120.';
        link.querySelector('i').textContent = '−15 à 0 · An 120';
      }
      if (ref === 'guerres.html') link.querySelector('i').textContent = '−5000 à −4200';
    }
    const grid=main.querySelector('.grille');
    [...grid.querySelectorAll('.entree')].forEach((link,i)=>{
      if (i < sections.length) link.href='sommaire.html#'+sections[i];
      if (sections[i]==='recits') {
        link.querySelector('b').textContent='Récits et roman';
        link.querySelector('span').textContent='Corben, Isandre, les deux héros et la trilogie.';
        link.querySelector('i').textContent='6 entrées';
      }
    });
    const subtitle=main.querySelectorAll('.rule a');
    if (subtitle[1]) subtitle[1].textContent='Toutes les rubriques →';
    if (subtitle[2]) subtitle[2].textContent='Atlas vivant →';
    const actions = cover.querySelector('.actions');
    const motto = cover.querySelector('.devise');
    actions.before(template.content.cloneNode(true));
    cover.before(cover.querySelector('.portails'));
    cover.after(cover.querySelector('.selection-lire'));
    cover.append(motto);
  }
  main.tabIndex = -1;
  main.id ||= 'lecture';
  aside.id ||= 'repertoire';
  const skip = document.createElement('a');
  skip.textContent = 'Aller au texte';
  skip.href = '#' + main.id;
  skip.className = 'saut';
  document.body.prepend(skip);
  aside.querySelectorAll('.on').forEach(a => a.setAttribute('aria-current', 'page'));
  menu.setAttribute('aria-controls', aside.id);
  const narrow = matchMedia('(max-width:870px)');
  if(!narrow.matches){
    const here=aside.querySelector('nav [aria-current]');
    if(here && here.getBoundingClientRect().bottom>aside.clientHeight) aside.scrollTop=here.offsetTop-aside.clientHeight*.55;
  }
  const field = aside.querySelector('input');
  const results = aside.querySelector('.result');
  const count = aside.querySelector('.decompte');
  function sync() {
    const open = narrow.matches && document.body.classList.contains('menu');
    menu.setAttribute('aria-expanded', String(open));
    main.inert = open;
    if (open) { aside.scrollTop=0; menu.textContent='× Fermer'; }
    else menu.textContent='☰ Index';
    if (!open && narrow.matches && aside.contains(document.activeElement)) menu.focus();
  }
  document.addEventListener('click', e => {
    if (main.inert && !aside.contains(e.target) && !e.target.closest('header'))
      document.body.classList.remove('menu');
  });
  new MutationObserver(sync).observe(document.body, {attributes:true, attributeFilter:['class']});
  narrow.addEventListener('change', sync);
  sync();
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && narrow.matches && aside.contains(e.target)) menu.focus();
    if (e.key === '/' && !e.ctrlKey && !e.altKey && !e.metaKey && !e.target.isContentEditable &&
        !e.target.matches('input,textarea,select')) {
      e.preventDefault();
      if (narrow.matches) document.body.classList.add('menu');
      field.focus();
    }
  });
  // Les mêmes entrées alimentent le menu et la recherche. Les termes peuvent
  // arriver dans n’importe quel ordre ; le titre et les alias passent avant le corps.
  const simple = text => text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
  const aliases = {'atlas-vivant.html':'carte frise simulation atlas vivant carte du monde', 'rpg.html':'jdr jeu de role classes', 'sommaire.html':'index sommaire bestiaire peuples arts recits'};
  const index = entries.map(([title,href,group,body])=>({title,href,group,key:simple(title),alt:simple(aliases[href]||''),text:simple(body)}));
  for(const a of aside.querySelectorAll('.fiction-nav a')) if(!index.some(row=>row.href===a.getAttribute('href'))) index.push({title:a.textContent,href:a.getAttribute('href'),group:'Nouvelles',key:simple(a.textContent),alt:'nouvelles recits fiction',text:''});
  const sections=[['depart','Manuels et fiches'],['compagnon','Compagnon de jeu'],['halte','Halte entre deux séances'],['createur','Créer un personnage'],['profils','Classes et profils'],['cartes','Cartes de gestes'],['armes','Armes et armures'],['inventaire','Inventaire'],['savoirs','Compétences'],['talents','Arbres de talents'],['chroniques','Mes chroniques'],['dynasties','Chroniques et domaines'],['arbitrage06','Règles de table'],['meneur','Écran MJ']];
  for(const [id,title] of sections)index.push({title,href:'rpg.html#'+id,group:'Jeu de rôle',key:simple(title),alt:'jdr rpg',text:''});
  aside.addEventListener('click',e=>{if(e.target.closest('a[href]'))document.body.classList.remove('menu')});
  const table=main.querySelector('#traversee');
  if(table){
    const bar=document.createElement('div'),select=document.createElement('select');bar.className='barre-livre';select.id='repere';select.setAttribute('aria-label','Section du jeu de rôle');select.add(new Option('Jeu de rôle · Sommaire','traversee'));
    for(const [id,title] of sections)select.add(new Option(title,id));
    bar.append(select);bar.style.display='flex';const arrow=document.createElement('span');arrow.textContent='▾';arrow.style.cssText='position:absolute;right:22px;top:15px;color:#ffe5ae;pointer-events:none';bar.append(arrow);table.prepend(bar);select.onchange=()=>{location.hash=select.value;document.getElementById(select.value).scrollIntoView()};
    const targets=[...table.querySelectorAll('[id]')].filter(e=>sections.some(([id])=>id===e.id));
    function mark(){if(document.activeElement!==select)select.value=targets.filter(e=>e.getBoundingClientRect().top<=155).at(-1)?.id||'traversee'}
    window.addEventListener('scroll',mark,{passive:true});window.addEventListener('hashchange',()=>{select.blur();mark()});mark();
  }
  field.oninput = () => {
    const query=simple(field.value),terms=query.split(' ');
    results.replaceChildren();aside.querySelector('#contents').hidden=!!query;
    if (!query) return;
    const rank=row=>query==='carte'&&row.href==='atlas-vivant.html'?-1:row.key===query?0:row.key.startsWith(query)?1:row.alt.includes(query)?2:terms.every(t=>row.key.includes(t))?3:4;
    const list=index.filter(row=>terms.every(t=>[row.key,row.alt,row.text].some(s=>s.includes(t)))).sort((a,b)=>rank(a)-rank(b));
    for(const {title,href,group} of list){
      const a=document.createElement('a'),tag=document.createElement('small');
      tag.textContent=group;a.href=href;a.append(tag,title);results.append(a);
    }
    if(!list.length) results.textContent='Aucune entrée.';
  };
  field.addEventListener('input', () => {
    const n = results.childElementCount;
    count.textContent = !field.value.trim() ? '' : n ? n + (n === 1 ? ' résultat' : ' résultats') : results.textContent;
  });
  field.addEventListener('keydown', e => {
    if (e.key === 'Enter') results.firstElementChild?.click();
    if (e.key === 'ArrowDown') results.firstElementChild?.focus();
  });
  results.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      (e.key === 'ArrowDown' ? e.target.nextElementSibling : e.target.previousElementSibling || field)?.focus();
    }
  });

  // La fiche utilise les planches déclarées par la classe et non son numéro.
  const sheet = main.querySelector('#sheet');
  if (sheet) {
    const profile=profiles[Number(sheet.querySelector('#voie').value)];
    const image=sheet.querySelector('img.portrait');
    image.alt=profile.name;image.src=profile.portrait;
    const titre=document.createElement('span');
    titre.className='classe-active';titre.textContent=profile.name;
    sheet.querySelector('h1').append(titre);
    sheet.querySelector('h2:last-of-type').textContent=profile.capacites;
    sheet.querySelector('.actions a').textContent='Retour à la classe →';
  }
  // Marqueurs de fabrication vides : ne pas altérer le HTML du miroir.
  main.querySelectorAll('.prose p').forEach(p => {
    if (/^__FLUFF_BLOCK_\d+__$/.test(p.textContent.trim())) p.hidden = true;
  });

  // Le script historique cherche le frère du titre après l’avoir déjà déplacé.
  main.querySelectorAll('.table-notes a').forEach(a=>a.addEventListener('click',()=>a.closest('details').open=false));
  const groups = [...main.querySelectorAll('.prose > details.chapitre')];
  const fold = main.querySelector('#plier');
  const updateFold = () => {
    if (fold) fold.textContent = groups.some(d => d.open) ? 'Tout replier' : 'Tout déplier';
  };
  for (const group of groups) {
    while (group.nextElementSibling && !group.nextElementSibling.matches('details.chapitre,h2'))
      group.append(group.nextElementSibling);
    group.addEventListener('toggle', updateFold);
  }
  updateFold();
  for (const link of main.querySelectorAll('.toc a[href^="#"]')) {
    link.addEventListener('click', () => {
      const box = document.getElementById(link.hash.slice(1))?.closest('details');
      if (box) box.open = true;
    });
  }

  // Lecture de la planche entière, sans zoom imposé à la page.
  const plates = main.querySelectorAll('figure.illustration img');
  if (!plates.length || !window.HTMLDialogElement) return;
  const dialog = document.createElement('dialog');
  dialog.className = 'loupe';
  dialog.setAttribute('aria-label', 'Planche agrandie');
  const close = document.createElement('button');
  close.textContent = 'Fermer ×';
  const full = document.createElement('img');
  dialog.append(close, full);
  document.body.append(dialog);
  dialog.addEventListener('click', () => dialog.close());
  plates.forEach(img => {
    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'agrandir';
    trigger.setAttribute('aria-label', 'Agrandir la planche : ' + img.alt);
    img.before(trigger);
    trigger.append(img);
    trigger.onclick = () => {
      full.src = img.src;
      full.alt = img.alt;
      dialog.showModal();
    };
  });
})();
