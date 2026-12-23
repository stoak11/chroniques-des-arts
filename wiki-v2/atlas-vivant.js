'use strict';
const $=id=>document.getElementById(id), svg=$('carte'),main=document.querySelector('main');
// HTML assemblé exclusivement depuis l’export contrôlé. Les champs de texte sont échappés ; les noms de fichiers sont validés au build.
const html=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const nb=n=>Math.round(n).toLocaleString('fr-FR'),an=y=>y<0?'−'+(-y):'An '+y;
const norm=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replaceAll('’',"'");
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const source=document.currentScript.dataset.fichier;
$('fond').addEventListener('error',()=>{$('fond').setAttribute('href','atlas/terre.webp')},{once:true});
fetch(source).then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).then(init).catch(e=>{$('chargement').hidden=false;$('chargement').textContent='Échec du chargement de l’atlas. Rechargez la page.';console.error(e)});
function init(d){
 const {centres:C,basins:B,frames:F,events:E,c,scars:S}=d,find=id=>E.find(e=>e.id===id), params=new URLSearchParams(location.search);
 const first=F[0].year,last=F.at(-1).year,ruin=C.findIndex(z=>z[0]===c.ruine),port=C.findIndex(z=>z[0]===c.port),mobile=()=>innerWidth<=850;
 let y=0,step=0,frame=F[0],sel=null,site=0,scar=-1,layer='politique',seq=[],timer=null,speed=1,zoom=1,cx=500,cy=325,filtered=E;
 const title=i=>{const r=B[i].r;if(i!==d.main[r])return B[i].name;if(y<C[r][5])return C[r][4];return r===ruin&&y<c.chute?c.vivante:B[i].name};
 const era=t=>c.eres.findLastIndex(a=>t>=a[0]);
 function pos(t){const k=era(t),a=c.eres[k][0],b=c.eres[k+1]?.[0]??last;return (k+(b===a?1:(t-a)/(b-a)))*10000}
 function fromPos(k){const j=Math.min(5,Math.floor(k/10000)),a=c.eres[j][0],b=c.eres[j+1]?.[0]??last;return Math.round(a+(k/10000-j)*(b-a))}
 function options(id,empty,opts){$(id).innerHTML=(empty?'<option value="">'+html(empty)+'</option>':'')+opts.map(([k,v])=>`<option value="${html(k)}">${html(v)}</option>`).join('')}
 const group=t=>c.types[t]||t;
 options('ere','Ère',c.eres.map(([a,n],i)=>[n,c.courts[i]]));options('type','Type',[...new Set(E.map(e=>e.type))].map(t=>[t,group(t)]));options('region','Région',C.map((z,i)=>[i,z[4]]).filter(([i])=>E.some(e=>[B[e.a].r,B[e.b]?.r].includes(i))));options('acteur','Acteur',[...new Set(E.map(e=>e.acteur))].sort().map(a=>[a,a]));
 const chapters=Object.fromEntries(Object.entries(c.cycles).map(([id,[label,list]])=>[id,[label,list.map(find)]]));
 c.eres.forEach(([t,name],i)=>chapters['ep'+i]=[name,E.filter(e=>e.ere===name)]);
 S.forEach((s,k)=>{const times=[...new Set([s.year,...F.filter(f=>f.year>s.year).slice(0,2).map(f=>f.year),last])];chapters['bal'+k]=[s.name,times.map(annee=>({annee,scar:k}))]});
 options('cycle',null,Object.entries(chapters).map(([k,v])=>[k,v[0]]));
 $('eres').innerHTML=c.eres.map(([t,n],i)=>`<button title="${html(n)}" data-ere="${i}">${html(c.courts[i])} <small>${an(t)}</small></button>`).join('');
 $('traits').innerHTML=E.map(e=>`<i style="left:${pos(e.annee)/600}%" class="${e.ancre?'guerre':''}"></i>`).join('')+S.map((s,k)=>`<button title="${html(s.name)} · ${an(s.year)}" data-s="${k}" style="left:${pos(s.year)/600}%;bottom:${S.slice(0,k).filter(q=>q.year===s.year).length%3*4}px"></button>`).join('');
 $('temoin').innerHTML=d.archive.map((v,i)=>`<tr><td>${v.annee}</td><td><button data-id="${html(E.find(e=>e.archive===i).id)}">${html(v.titre)}</button></td><td>${html(v.lieu)}</td><td>${html(v.vers)}</td></tr>`).join('');
 $('repertoire').onclick=()=>{stop();$('archives').showModal()};
 $('zones').innerHTML=d.shapes.map((p,i)=>`<path data-b="${i}" d="${p}"><title/></path>`).join('');
 const zones=Array.from($('zones').children);
 function results(){const q=norm($('mot').value),reg=$('region').value;
  filtered=E.filter(e=>(!$('ere').value||$('ere').value===e.ere)&&(!$('acteur').value||$('acteur').value===e.acteur)&&(!$('type').value||$('type').value===e.type)&&(!reg||[B[e.a].r,B[e.b]?.r].includes(+reg))&&norm([e.titre,e.texte,e.lieu,e.vers,e.acteur].join(' ')).includes(q));
  $('compte').textContent=filtered.length+' / '+E.length;
  $('fiches').innerHTML=filtered.map(e=>`<button data-id="${html(e.id)}" data-an="${e.annee}" data-lieu="${html(e.lieu)}" data-vers="${html(e.vers)}" class="${sel===e?'on':''}"><small>${an(e.annee)} &nbsp;·&nbsp; ${html(group(e.type))}</small><span>${html(e.titre)}</span></button>`).join('')||'<p>Aucun résultat. <button id="effacer">Tout afficher</button></p>';
  if($('effacer'))$('effacer').onclick=clear;
 }
 function clear(){for(const k of ['mot','acteur','region','type','ere'])$(k).value='';results()}
 for(const k of ['mot','acteur','region','type','ere'])$(k).oninput=results;
 function selected(scroll){let node;for(const el of $('fiches').querySelectorAll('button[data-id]')){const on=el.dataset.id===sel?.id;el.classList.toggle('on',on);if(on)node=el}if(scroll&&node){let parent=$('fiches');parent.scrollTop+=node.getBoundingClientRect().top-parent.getBoundingClientRect().top-parent.clientHeight*.35}}
 function owner(i){const r=frame.owners[i];return r<0?'Sans détenteur':c.acteurs[r]}
 const color=r=>r<0?'b7a886':c.couleurs[r];
 function paint(i){if(layer==='peuple')return `hsl(${42-Math.min(40,Math.sqrt(frame.p[i])/35)} 64% ${90-Math.min(55,Math.sqrt(frame.p[i])/23)}%)`;
 if(layer==='fortunes')return `hsl(${clamp((frame.wealth[i]-400)/5,10,155)} 52% 50%)`;
 const next=F[step+1],a=color(frame.owners[i]),b=next?color(next.owners[i]):a;
 if(a===b)return '#'+a;const t=(y-frame.year)/(next.year-frame.year);
 return 'rgb('+[0,2,4].map(k=>Math.round(parseInt(a.slice(k,k+2),16)*(1-t)+parseInt(b.slice(k,k+2),16)*t)).join(' ')+')'}
 const line=(i,j,bend=0)=>{const a=B[i],b=B[j];return `M${a.x} ${a.y}Q${(a.x+b.x)/2+(b.y-a.y)*bend} ${(a.y+b.y)/2-(b.x-a.x)*bend} ${b.x} ${b.y}`};
 function draw(){const tribal=era(y)===0,political=layer==='politique';let decoration='',caption='';
  zones.forEach((p,i)=>{const col=paint(i);p.setAttribute('fill',col);p.setAttribute('stroke',col);p.setAttribute('opacity',political?(tribal||frame.owners[i]<0?0:.5):['peuple','fortunes'].includes(layer)?.64:.055);p.firstChild.textContent=title(i)+' · '+an(frame.year)+' · '+owner(i)});
  $('limites').innerHTML=tribal||!political?'':d.edges.map(([i,j,p])=>frame.owners[i]===frame.owners[j]?'':`<path d="${p}" ${Math.min(frame.owners[i],frame.owners[j])<0?'stroke-dasharray="3 4"':''}/>`).join('');
  if(political){caption=tribal?'Les campements précèdent les frontières.':'Teintes par détenteur · pointillé : lisière sans souverain';if(tribal)decoration=B.map((b,i)=>frame.p[i]?`<circle cx="${b.x}" cy="${b.y}" r="7" fill="#873628" fill-opacity=".5"/>`:'').join('')}
  if(layer==='routes'){
   const flows=[...frame.flows].sort((a,b)=>Number(b[0]===site||b[1]===site)-Number(a[0]===site||a[1]===site)).slice(0,zoom>1.5?80:20);
   decoration=d.routes.filter(([i,j,k,sea],h)=>frame.p[i]&&frame.p[j]&&(!sea||frame.sea.includes(h))).map(([i,j,k,sea])=>`<path d="${line(i,j,sea?.16:0)}" stroke="#422813" stroke-dasharray="2 3" stroke-width=".85" opacity=".55"/>`).join('');
   for(const [i,j,n] of frame.trade.slice(0,60))decoration+=`<path stroke="#185556" stroke-width="${clamp(Math.log10(1+n)*.63,1,4)}" d="${line(i,j,.1)}"><title>${html(title(i))} → ${html(title(j))} : ${nb(n)} rations</title></path>`;
   for(const [i,j,n]of flows){
    const route=frame.refugees.find(([a,b,v])=>i===a&&j===b&&v===n)?.[3];
  const polyline=route=>route.map((k,h)=>{const b=B[k];if(!h)return `M${b.x},${b.y}`;const start=route[h-1],a=B[start];const water=frame.sea.some(v=>{const [i,j]=d.routes[v];return (i===start&&j===k)||(i===k&&j===start)});if(!water)return `L${b.x},${b.y}`;return `Q${Math.min(941,(a.x+b.x)/2+150)} ${Math.min(632,Math.max(a.y,b.y)+175)} ${b.x} ${b.y}`}).join(' ');
  const path=route?polyline(route):line(i,j,-.13);
    if(route)decoration+=`<path d="${path}" stroke="#fff0ca" stroke-width="5"/>`;
    decoration+=`<path class="flux" d="${path}" stroke="#842719" marker-end="url(#pointe)" stroke-width="${clamp(Math.log10(1+n)*.85,1.25,4)}"><title>${html(title(i))} → ${html(title(j))} : ${nb(n)} personnes</title></path>`;
   }
   caption='Ocre : passages possibles · vert : vivres · rouge : migrations principales';
  }
  if(layer==='fortunes'){caption='Ocre à vert : produit par tête croissant · filons repérés, y compris épuisés';decoration=d.deposits.filter(a=>a[4]<=y).map(([i,x,z,k,date,acc])=>`<circle data-b="${i}" cx="${x}" cy="${z}" r="${1.7+acc*2.2}" fill="#4b3422" stroke="#f6e4ad"><title>${html(k)} · ${an(date)} · accès ${nb(acc*100)} %</title></circle>`).join('')}
  if(layer==='peuple'){caption='Du clair au carmin : population par bassin · cercles : habitants en ville';decoration=B.map((b,i)=>frame.urban[i]?`<circle data-b="${i}" cx="${b.x}" cy="${b.y}" r="${Math.sqrt(frame.urban[i])*.035}" fill="#702b20" fill-opacity=".5" stroke="#fff2cc"><title>${nb(frame.urban[i])} citadins</title></circle>`:'').join('')}
  if(layer==='betes'){caption='Aires de présence proposées · choisir une espèce pour ouvrir le bestiaire';decoration=d.creatures.map(([i,n,url],k)=>{const b=B[i],dy=26+d.creatures.slice(0,k).filter(q=>q[0]===i).length*21;return `<a href="${url}.html"><text text-anchor="middle" x="${b.x}" y="${b.y+dy}" style="fill:#682718">${html(n)}</text></a>`}).join('')}
  if(layer==='cicatrices'){caption='Losanges : balafres apparues · choisir une blessure pour suivre ses effets';decoration=S.map((s,k)=>s.year>y?'':`<g data-s="${k}" transform="translate(${s.x} ${s.y})"><title>${html(s.name)} · ${an(s.year)}</title><path d="M0-11 8 0 0 11-8 0Z" stroke="#ffebbd" stroke-width="2" style="fill:${scar===k?'#e79d38':'#87262b'}"/></g>`).join('')}
  $('reseau').innerHTML=decoration;
  if(sel&&sel.b!=null&&sel.b!==sel.a&&layer==='politique')$('repères').innerHTML=`<path d="${line(sel.a,sel.b,.23)}" fill="none" stroke="#f4deb2" stroke-width="4"/><path class="flux" d="${line(sel.a,sel.b,.23)}" fill="none" stroke="#782a21" marker-end="url(#pointe)" stroke-width="2"/>`;else $('repères').replaceChildren();
  if(layer==='politique'&&sel&&sel.b!=null&&sel.b!==sel.a)caption+=' · Pointillé rouge : trajet du récit, hors calcul';
  $('legende').innerHTML=`<b>${an(y)} · ${html(scar>=0?S[scar].name:sel?.titre||title(site))}</b>${caption}`;labels();
 }
 function bounds(){let w=svg.clientWidth,h=svg.clientHeight,factor=Math.min(w/1000,h/650)*zoom;return [w/factor,h/factor,factor]}
 function labels(){const [w,h,scale]=bounds(),a=cx-w/2,b=cy-h/2;svg.setAttribute('viewBox',`${a} ${b} ${w} ${h}`);
  const occupied=[],tags=[],order=[...new Set([site,...(sel?.b!=null?[sel.a,sel.b]:[]),...d.main,...B.map((v,i)=>i).sort((x,z)=>frame.p[z]-frame.p[x])])];
  for(const i of order){const q=B[i],capital=d.main[q.r]===i;let name=title(i);const x=(q.x-a)*scale,z=(q.y-b)*scale;
   if(x<0||z<0||x>w*scale||z>h*scale)continue;
   if(!capital&&(zoom<1.9||!frame.p[i])&&i!==site)continue;
   if(!name)continue;
   if(capital&&y<C[q.r][5]){if(!frame.p[i]&&i!==site)continue;name=C[q.r][4]}
   const size=capital?17:15,width=name.length*size*.46+8,top=z<60?25:-17;
   let dx=clamp(0,width/2+5-x,w*scale-width/2-5-x),dy=top,ok=false;
   for(const y0 of [top,-top+7]){const box=[x+dx-width/2,z+y0-size,x+dx+width/2,z+y0+5];if(!occupied.some(r=>r[2]>box[0]&&r[0]<box[2]&&r[3]>box[1]&&r[1]<box[3])){dy=y0;occupied.push(box);ok=true;break}}
   if(layer==='betes'&&i!==site||layer==='cicatrices'&&i!==site&&zoom<2)continue;
   if(!ok&&!capital&&zoom<3)continue;
   tags.push(`<g data-b="${i}" class="${site===i?'focus':''}" transform="translate(${q.x} ${q.y}) scale(${1/scale})" tabindex="0" role="button" aria-label="${html(name)}"><title>${html(name)} · ${html(owner(i))} · ${an(frame.year)}</title><circle r="${site===i?14:10}" stroke="${site===i?'#762720':'none'}" stroke-width="2" fill="${site===i?'#f6d496':'transparent'}"/>${capital&&y>=C[q.r][5]&&frame.city[i]?'<use href="#ville"/>':'<circle r="4" fill="#552f22" stroke="#fce5ac"/>'}${ok?`<text class="${capital?'':'local'}" text-anchor="middle" x="${dx}" y="${dy}">${html(name)}</text>`:''}</g>`);
  }
  $('noms').innerHTML=tags.reverse().join('');
 }
 function focus(i,k){const b=B[i];cx=b.x;cy=b.y;zoom=k;labels()}
 function reset(){zoom=1;cx=500;cy=325;labels()}
 function setZoom(v,px=svg.clientWidth/2,pz=svg.clientHeight/2){const old=bounds()[2];zoom=clamp(v,1,8);if(zoom===1){reset();return}const f=1/old-1/bounds()[2];cx=clamp(cx+(px-svg.clientWidth/2)*f,0,1000);cy=clamp(cy+(pz-svg.clientHeight/2)*f,0,650);labels()}
 $('plus').onclick=()=>setZoom(zoom*1.65);$('moins').onclick=()=>setZoom(zoom/1.65);$('reset').onclick=reset;
 svg.addEventListener('wheel',e=>{e.preventDefault();let r=svg.getBoundingClientRect();setZoom(zoom*Math.exp(-e.deltaY*.0017),e.clientX-r.left,e.clientY-r.top)},{passive:false});
 let drag=null,dragged=false;const fingers=new Map();let prevDist=0;
 svg.onpointerdown=e=>{dragged=false;drag=[e.clientX,e.clientY,cx,cy];fingers.set(e.pointerId,drag);prevDist=0};
 svg.onpointermove=e=>{if(!drag||!fingers.has(e.pointerId))return;fingers.set(e.pointerId,[e.clientX,e.clientY]);if(fingers.size===2){let [a,b]=fingers.values(),dist=Math.hypot(a[0]-b[0],a[1]-b[1]);if(prevDist)setZoom(zoom*dist/prevDist);prevDist=dist;dragged=true;return}let [x,z,X,Z]=drag,scale=bounds()[2];if(Math.hypot(x-e.clientX,z-e.clientY)<5)return;dragged=true;svg.setPointerCapture(e.pointerId);cx=clamp(X+(x-e.clientX)/scale,0,1000);cy=clamp(Z+(z-e.clientY)/scale,0,650);labels()};
 const up=e=>{fingers.delete(e.pointerId);drag=null};window.addEventListener('pointerup',up);window.addEventListener('pointercancel',up);
 svg.onkeydown=e=>{if(e.key==='Enter'&&e.target.closest('[data-b]'))visit(+e.target.closest('[data-b]').dataset.b);if(e.key==='+')$('plus').click();if(e.key==='-')$('moins').click()};
 function detail(){const i=site,b=B[i],z=C[b.r],slug=c.pages[z[0]],name=title(i),scarItem=S[scar],q=sel,year=frame.year;
  const pop=frame.p[i],before=F[Math.max(0,step-1)],rels=E.filter(e=>e!==sel&&[B[e.a].r,B[e.b]?.r].includes(b.r)).sort((a,b)=>Math.abs(a.annee-y)-Math.abs(b.annee-y)).slice(0,3);
  const trend=F.filter(f=>f.year>=year-150&&f.year<=year);let max=Math.max(1,...trend.map(f=>f.p[i]));const low=Math.min(...trend.map(f=>f.p[i]));
  const inFlow=frame.flows.filter(x=>x[1]===i).reduce((a,x)=>a+x[2],0),outFlow=frame.flows.filter(x=>x[0]===i).reduce((a,x)=>a+x[2],0);
  const badge=q?.source==='nouvelle'?'Nouvelle':q?.source==='chronique'?'Chronique · datation proposée':scarItem?'Balafre · modèle':q?.ancre?'Date fixée · esquisse':q?.source==='atlas'?'Récit proposé':q?'Fait retenu':'Bassin · modèle';
  const measure=(k,v)=>`<div><span>${html(k)}</span><strong>${html(v)}</strong></div>`;
  const icon=scarItem?'continent-et-routes':slug;
  const lastLegs=new Map();
  const [births,deaths]=frame.gains[i]||[0,0], [hazard,lack,hunger,plague]=frame.chocs[i]||['',0,0,0];
  const bilan=step?`<details><summary>Pourquoi ce changement ?</summary><small>Du relevé ${an(before.year)} au relevé ${an(year)} · modèle</small>${measure('Population initiale',nb(before.p[i]))}${measure('Naissances','+ '+nb(births))}${measure('Décès','− '+nb(deaths))}${hunger?measure('dont famine',nb(hunger)):''}${plague?measure('dont épidémie',nb(plague)):''}${measure('Solde migratoire',(inFlow<outFlow?'− ':'+ ')+nb(Math.abs(inFlow-outFlow)))}${measure('Population finale',nb(pop))}${hazard?measure('Aléa local',hazard):''}${lack?measure('Rations manquantes',nb(lack)):''}<small>Les vivres sont répartis avant les départs. Une pénurie peut provoquer un départ sans entraîner de décès.</small></details>`:'';
  for(const [a,dest,amount,route] of frame.refugees)if(dest===i){const k=route.at(-2);lastLegs.set(k,(lastLegs.get(k)||0)+amount)}
  const ports=lastLegs.size?`<details ${layer==='routes'?'open':''}><summary>Les chemins de l’exil</summary>${[...lastLegs].map(([k,v])=>measure('Par '+title(k),nb(v))).join('')}<small>Dernière étape des familles déplacées. Ces arrivants sont déjà comptés dans le bassin.</small></details>`:'';
  $('detail').innerHTML=`<img class="estampe" src="assets/illus/${icon}.webp" alt=""><div class="feuillet"><div class="kicker">${an(y)} &nbsp; ◆ &nbsp; ${badge}</div><h2>${html(scarItem?.name||q?.titre||name)}</h2>${q?`<small>${html(q.acteur)} · ${html(q.ere)}</small><p>${html(q.texte)}</p>`:''}
  ${q&&c.livres?.[q.id]?`<p><a href="${html(c.livres[q.id])}">Lire le récit →</a></p>`:''}${q?.repere?`<small>${html(q.repere)}</small>`:''}${q&&c.lecture[q.id]?`<p class="voix">${html(c.lecture[q.id])}</p>`:''}
  ${scarItem?`<p>${html(scarItem.story)}</p><small>Datation proposée : ${an(scarItem.year)} · récolte × ${(scarItem.repair?frame.water.factor:scarItem.power).toLocaleString('fr-FR')}</small>`:''}
  ${scarItem?.repair?`<p class="voix">${frame.water.salty?'Eau salée · courant ascendant':''}</p>${y>=scarItem.repair?`<details><summary>Livre III · révélation</summary><p>${html(scarItem.restored)}</p></details>`:''}`:''}
  ${q?.cause?`<p>Cause : ${html(typeof q.cause==='string'?q.cause:JSON.stringify(q.cause))}</p><p>${html(q.consequence)}</p>`:''}
  <div class="renvois">${[...new Set(q?[q.a,q.b].filter(j=>j!=null):[i])].map(j=>`<button data-b="${j}">${html(title(j))} ↗</button>`).join('')}</div>
  ${b.r===port?`<a class="lire" href="chapitre-i.html">Lire le chapitre I &nbsp; →</a>`:''}
  <section class="registre"><h3>${html(name)} · ${an(year)}</h3><small>Simulation · ${html(z[4])} · ${html(owner(i))}</small>
  ${trend.length>1?`<figure><figcaption><span>Population du bassin</span><span>${an(trend[0].year)} → ${an(year)}</span></figcaption><svg viewBox="0 0 260 44" preserveAspectRatio="none" role="img" aria-label="Population de ${an(trend[0].year)} à ${an(year)} : de ${nb(trend[0].p[i])} à ${nb(pop)} habitants"><title>${nb(trend[0].p[i])} → ${nb(pop)} habitants</title><polyline points="${trend.map(f=>`${2+256*(f.year-trend[0].year)/(year-trend[0].year)},${39-34*(f.p[i]-low)/Math.max(1,max-low)}`).join(' ')}" stroke="#f1c478" stroke-width="2.25" vector-effect="non-scaling-stroke" fill="none"/></svg><span class="bornes"><span>${nb(trend[0].p[i])}</span><span>${nb(pop)}</span></span></figure>`:''}
  ${measure('Habitants du bassin',nb(pop))}${measure('Capacité nourricière',nb(frame.cap[i]))}${measure('Arrivées / départs',nb(inFlow)+' / '+nb(outFlow))}${measure('Produit par habitant',pop?nb(frame.wealth[i])+' unités':'—')}
  ${step?`<small class="periode">${an(before.year)} → ${an(year)} : ${!inFlow&&!outFlow?'aucun mouvement migratoire simulé dans ce bassin.':'flux du bassin sur cet intervalle.'}</small>`:''}
  ${ports}${bilan}<details ${q?'':'open'}><summary>Lire les comptes</summary>${measure('Population à '+an(before.year),nb(before.p[i]))}${c.habitat.includes(z[0])?'<small>Habitat forestier : pas de distinction entre ville et campagne.</small>':measure('Urbains à '+an(year),nb(frame.urban[i]))+measure('Dont centre principal',nb(frame.city[i]))}${measure('Réserves',nb(frame.stored[i]))}${measure('Minerai extrait',nb(frame.ore[i]))}${Object.entries(frame.tech).map(([k,v])=>measure(k.replaceAll('_',' '),nb(v[i])+' %')).join('')}<small>Présence mesurée : ${d.found[i]!=null&&d.found[i]<=year?an(d.found[i]):'pas encore relevée'}. Les effectifs urbains sont inclus dans le bassin. Flux du dernier pas, non cumulés.</small></details></section>
  <div class="renvois"><a href="${slug}.html">Dans le codex →</a><button id="voisins">Chronique locale</button></div>
  ${rels.length?`<details><summary>Dans cette région</summary>${rels.map(e=>`<button data-id="${html(e.id)}">${an(e.annee)} · ${html(e.titre)}</button>`).join('<br>')}</details>`:''}
  <p class="note">${y>=c.chute?'Calendrier ancien : '+nb(y-c.chute):''} ${y>=c.fondation?' · Lumineux : '+nb(y-c.fondation):''}</p><small>Les nombres et les frontières sont des résultats de simulation.</small></div>`;
  $('voisins').onclick=()=>{clear();$('region').value=b.r;results();main.className='gauche'};$('fiche').scrollTop=0;
 }
 function show(scroll=true){step=F.findLastIndex(f=>f.year<=y);frame=F[step];$('temps').value=pos(y);$('annee').value=y;$('calque').value=layer;
  for(const b of $('eres').children)b.classList.toggle('on',+b.dataset.ere===era(y));
  selected(scroll);draw();detail();let u=new URLSearchParams({an:y,vue:layer});if(sel)u.set('ev',sel.id);else u.set('b',site);if(scar>=0)u.set('s',scar);history.replaceState(null,'','?'+u)
 }
 function showEntry(e,open=false){if(!e)return;scar=e.scar??-1;y=e.annee;sel=scar<0?e:null;site=sel?(sel.type==='m'&&sel.b!=null?sel.b:sel.a):S[scar].b;
  if(scar>=0)layer='cicatrices';if(zoom>1)focus(site,zoom);main.className=open&&mobile()?'droite':'';show()}
 function visit(i){stop();sel=null;scar=-1;site=i;focus(i,zoom<1.8?2.4:4.5);show(false);main.className=mobile()?'droite':''}
 function go(t){stop();y=clamp(Math.round(t),first,last);scar=-1;sel=E.find(e=>e.annee===y&&e.ancre)||E.find(e=>e.annee===y)||null;if(sel){site=sel.a;if(zoom>1)focus(site,zoom)}show()}
 function stop(){clearTimeout(timer);timer=null;$('jouer').textContent='▶';$('jouer').setAttribute('aria-label','Lecture');$('jouer').setAttribute('aria-pressed','false')}
 function chapter(k,start=true){stop();$('cycle').value=k;seq=chapters[k][1];if(start){clear();showEntry(seq[0])}}
 function cursor(){return seq.findIndex(e=>sel?e.id===sel.id:e.annee===y&&e.scar===scar)}
 function play(){if(timer){stop();return}let i=cursor();if(i<0||i===seq.length-1)i=0;
  $('jouer').textContent='Ⅱ';$('jouer').setAttribute('aria-label','Pause');$('jouer').setAttribute('aria-pressed','true');
  const tick=()=>{showEntry(seq[i]);i++;if(i===seq.length){stop();return}timer=setTimeout(tick,6000/speed)};tick()}
 $('cycle').onchange=e=>chapter(e.target.value);$('jouer').onclick=play;$('vitesse').onclick=()=>{speed=speed===4?1:speed*2;$('vitesse').textContent=speed+'×'};
 for(const [k,n] of [['avant',-1],['apres',1]])$(k).onclick=()=>{stop();let i=cursor();showEntry(seq[clamp(i<0?0:i+n,0,seq.length-1)])};
 $('temps').oninput=e=>go(fromPos(+e.target.value));$('annee').min=first;$('annee').max=last;$('annee').onchange=e=>go(+e.target.value);$('annee').onkeydown=e=>{if(e.key==='Enter')go(+e.target.value)};
 $('calque').onchange=e=>{layer=e.target.value;if(layer!=='cicatrices')scar=-1;show(false)};
 $('sommaire').onclick=()=>main.className='gauche';$('ouvrir').onclick=()=>main.className='droite';
 document.addEventListener('click',e=>{const b=e.target.closest('[data-b],[data-s],[data-id],[data-ere],.fermer');if(!b||dragged&&svg.contains(b))return;
  if(b.classList.contains('fermer')){main.className='';return}stop();const v=b.dataset;
  if(v.id){$('archives').close();showEntry(find(v.id),true)}else if(v.b!=null)visit(+v.b);else if(v.s!=null){chapter('bal'+v.s);focus(S[+v.s].b,2.4);if(mobile())main.className='droite'}else if(v.ere!=null){chapter('ep'+v.ere,false);clear();$('ere').value=c.eres[+v.ere][1];results();go(c.eres[+v.ere][0]);reset()}});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'){main.className='';stop()}if(e.target===document.body&&e.code==='Space'){e.preventDefault();play()}});
 new ResizeObserver(()=>labels()).observe(svg);
 clear();chapter(Object.hasOwn(chapters,params.get('cycle'))?params.get('cycle'):Object.keys(c.cycles).find(k=>c.cycles[k][1].includes(params.get('ev')))||'quai',false);
 if([...$('calque').options].some(o=>o.value===params.get('vue')))layer=params.get('vue');
 if(params.has('s')&&Number.isFinite(+params.get('an'))&&S[+params.get('s')])showEntry({annee:clamp(+params.get('an'),S[+params.get('s')].year,last),scar:+params.get('s')});
 else if(params.has('cycle'))showEntry(seq[0]);else if(find(params.get('ev')))showEntry(find(params.get('ev')));
 else if(params.has('an')&&Number.isFinite(+params.get('an'))){go(+params.get('an'));const r=C.findIndex(z=>z[0]===params.get('lieu'));if(r>=0)visit(d.main[r]);else if(params.has('b')&&B[+params.get('b')])visit(+params.get('b'))}
 else showEntry(find(c.entree));$('chargement').hidden=true;
}
