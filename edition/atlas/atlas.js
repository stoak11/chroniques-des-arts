"use strict";
const events=historyOf(generate()),lastStep=events.length-1, towns=sites.slice(0,12), map=$('map');
const themes=`exode exode exode exode exode exode exode exode exode exode exode exode culte culte culte culte culte culte chantier chantier chantier chantier chantier chantier chantier chantier chantier commerce commerce commerce invention invention invention siege siege siege siege siege siege siege siege siege culte culte culte commerce commerce commerce chantier chantier chantier chantier chantier chantier invention invention invention siege siege siege exode exode exode chantier chantier chantier commerce commerce commerce famine famine famine siege siege siege siege siege siege siege siege siege exode exode exode siege siege siege famine famine famine commerce commerce commerce commerce commerce commerce ombre ombre ombre ombre ombre ombre ombre ombre ombre ombre ombre ombre ombre ombre ombre siege siege siege`.split(/\s+/);
const palette=['#eeb53d','#4089ab','#8799ba','#42965c','#c74f36','#36aaa3','#a08771','#9054ac','#36aaa3','#e88442','#b6b449','#cb6591'];
const ink={m:'#55f4f5',o:'#ffda60',c:'#ff5034'},type={m:'Migration',o:'Richesses',c:'Conquête'};
const num=n=>n.toLocaleString('fr-FR'),year=n=>'An '+num(n).replace('-','−'),clamp=(x,l,h)=>Math.min(h,Math.max(l,x));
let index=0,elapsed=0,playing=false,follow=true,selected=-1,showWild=false;
const reduced=matchMedia('(prefers-reduced-motion:reduce)').matches;
$('rose').innerHTML='<circle r="16" fill="none" stroke="#b59560"/>'+Array.from({length:8},(_,i)=>`<g transform="rotate(${45*i}) scale(${i%2?.68:1})"><path fill="#dfb873" d="M0 -23 4 -4 0 0 -4 -4Z"/><path fill="#836133" d="M0 -23 4 -4 0 0Z"/></g>`).join('');
// Pas de teinte politique avant disponibilité du couple fond/masque.
function asset(src){return new Promise((ok,no)=>{const img=new Image();img.onload=()=>ok(src);img.onerror=no;img.src=src})}
Promise.all(['relief.webp','masque.png'].map(asset)).then(([r,m])=>{
 $('relief').onload=()=>$('maskImg').setAttribute('href',m);
 $('relief').setAttribute('href',r);
}).catch(()=>$('notice').hidden=false);
// Topologie commune : chaque frontière est dessinée une seule fois, puis
// parcourue en sens contraire par la province voisine, sans fissures.
const nodes={a:[0,0],b:[256,0],c:[596,0],d:[1000,0],e:[0,354],f:[284,352],g:[301,215],h:[419,201],i:[557,209],j:[619,248],k:[770,237],l:[1000,178],m:[1000,382],n:[845,347],o:[716,305],p:[707,405],q:[579,407],r:[541,331],s:[437,307],t:[402,371],u:[391,511],v:[0,464],w:[0,650],x:[408,650],y:[557,650],z:[1000,650]};
const regions=['ijkopqr','abgfe','bcihg','cdlkji','qpmzy','eftuv','ghstf','hirs','vuxw','tsrqyu','onmp','klmno'].map(s=>s.replaceAll(' ',''));
// Le point n est le coude de la limite Vauriac / Comptoir.
const edges=new Map();let seed=457;
function rough(A,B){
 const [x,y]=A,dx=B[0]-x,dy=B[1]-y,len=Math.hypot(dx,dy);
 if(len<4)return [A];
 const noise=((seed=seed*16807%2147483647)/2147483647-.5)*(len>80?.31:.46);
 const mid=[x+dx*.5-dy*noise,y+dy*.5+dx*noise];
 return rough(A,mid).concat(rough(mid,B));
}
regions.forEach((ring,id)=>{
 let points=[];
 for(let t=0;t<ring.length;t++){
  const a=ring[t],b=ring[(t+1)%ring.length],key=[a,b].sort().join('');
  if(!edges.has(key))edges.set(key,{a,ids:[],pts:[...rough(nodes[a],nodes[b]),nodes[b]]});
  const edge=edges.get(key);edge.ids.push(id);
  points.push(...(edge.a===a?edge.pts:[...edge.pts].reverse()));
 }
 $('zones').insertAdjacentHTML('beforeend',`<path d="M${points.join('L')}Z"/>`);
});
for(const edge of edges.values())if(edge.ids.length===2){
 $('lines').insertAdjacentHTML('beforeend',`<path d="M${edge.pts.join('L')}"/>`);edge.path=$('lines').lastElementChild;
}
function political(state){
 towns.forEach((_,i)=>$('zones').children[i].style.fill=palette[state[i].l]);
 for(const {ids:[a,b],path} of edges.values())if(path){
  const internal=palette[state[a].l]===palette[state[b].l];
  path.style.stroke=internal?'#3b241688':'#291914';path.style.strokeWidth=internal?.8:2.5;
 }
}
const point=n=>sites[n].slice(1,3).join(' '),curve=(a,b)=>`M${point(a)} Q${(sites[a][1]+sites[b][1])/2} ${(sites[a][2]+sites[b][2])/2-62} ${point(b)}`;
$('roads').innerHTML=[1,2,3,4,5,9,10,11].map(b=>`<path d="${curve(0,b)}"/>`).join('')+'<path d="M278 412L230 516 Q400 425 568 482L696 478"/><path stroke="#263d43" d="M230 516 C200 690 416 539 548 599 S1100 493 842 285"/>';
function flow({a,b,kind}){if(kind==='local'){$('flow').innerHTML='';return}
 const color=ink[kind],path=curve(a,b),width=kind==='c'?9:5;
 $('flow').innerHTML=`<path d="${path}" stroke="#211713" stroke-width="${width+3}" fill="none" opacity=".87"/><path class="running" d="${path}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-dasharray="${kind==='m'?'1 11':kind==='o'?'11 13':'none'}"/>`;
 const line=$('flow').firstElementChild,len=line.getTotalLength();
 for(const t of (kind==='c'?[.45,.74]:[.72])){
  const p=line.getPointAtLength(len*t),q=line.getPointAtLength(len*t+1);
  $('flow').insertAdjacentHTML('beforeend',`<path transform="translate(${p.x} ${p.y}) rotate(${Math.atan2(q.y-p.y,q.x-p.x)*180/Math.PI})" d="M-8 -9L10 0 -8 9 -4 0Z" fill="${color}" stroke="#261609" stroke-width="2"/>`);
 }
}
function rows({state,a,b}){
 return towns.map(([name,,,people],i)=>`<button class="row ${i===a||i===b?'active':''}" data-site="${i}"><i style="--swatch:${palette[state[i].l]}"></i><span>${label(i)}<em>${folk(i)}${!ruled(i)||state[i].l===i?'':' · sous '+sites[state[i].l][3]}</em></span><strong>${num(state[i].p)}</strong></button>`).join('');
}
function places({state,a,b,kind}){
 $('places').innerHTML=sites.slice(0,firstVillage).map(([name,x,y,people],i)=>{
  const minor=i>=12,hot=i===a||i===b;
  if((minor&&!showWild)||(!minor&&!known(i)&&!hot))return '';
  return `<g transform="translate(${x} ${y})" data-site="${i}" tabindex="0" role="button" aria-label="${name}" class="${hot?'hot':''}"><g class="mark">
  ${hot?`<circle r="${i===b?17:13}" stroke="#291809" stroke-width="5" fill="none"/><circle r="${i===b?17:13}" stroke="${ink[kind]}" stroke-width="3" fill="none"/>`:''}
  ${i===6?'<path d="M-7 -7L7 7M7 -7L-7 7" stroke="#392219" stroke-width="4"/>':i===4?'<path d="M-9 6L0 -10 9 6Z" fill="#922d1a"/>':minor||!known(i)?'<circle r="3"/>':`<path d="M0 -11 10 0 0 11 -10 0Z" fill="${palette[state[i].l]}" stroke="#281a10" stroke-width="2.7"/><circle r="3.4" fill="#fff3bf"/>`}
  <text y="${minor?16:32}" class="${minor?'minor':''}">${label(i)}</text>${minor?'':`<text class="pop" y="48">${folk(i)} · ${num(state[i].p)}</text>`}</g></g>`;
 }).join('')+settlementMarks()+`<g transform="translate(542 586)"><text class="ash" y="0">Îles de Suie</text><text class="minor" y="17">Archipel volcanique</text></g>`;
 layout();
}
function inspect(i){
 selected=i;$('info').hidden=i<0;if(i<0)return;
 const [name,,,people,text]=sites[i];
 if(i>=firstVillage){const v=settlements[i-firstVillage];$('info').innerHTML=`<button aria-label="Fermer">×</button><small>${v.type} · ${people}</small><h2>${name}</h2><p>${num(v.p)} habitants · ${label(v.i)}<br>${v.home===4?"Bande itinérante":ruled(v.i)?"Pouvoir : "+sites[v.l][3]:"Aire : "+folk(v.i)}</p><p>${text}</p><p>Attesté depuis : ${year(v.born)}</p>`;$('info').firstElementChild.onclick=()=>inspect(-1);return}
 const {p,g,l}=events[index].state[i];
 $('info').innerHTML=`<button aria-label="Fermer">×</button><small>${i<12?folk(i):people}</small><h2>${label(i)}</h2><p>${i<12?details(i):text}</p>${i<12&&ruled(i)?`<p>Pouvoir : ${sites[l][3]}<br>Centre : ${num(citySize(i,events[index].state))} hab.<br>Territoire : ${num(p)} hab.<br>${num(g)} couronnes</p>`:''}`;
 $('info').firstElementChild.onclick=()=>inspect(-1);
}
// Caméra en coordonnées cartographiques ; échelle typographique indépendante.
let cam=[500,325,1],goal=cam,start=cam,progress=1,W,H,fit;
function layout(){
 const [x,y,k]=cam,w=W/k,h=H/k;
 map.setAttribute('viewBox',`${x-w/2} ${y-h/2} ${w} ${h}`);
 const scale=clamp(1.05/k,.52,1.28);
 for(const el of $('places').children){
  const mark=el.querySelector('.mark');if(!mark)continue;
  const i=+el.dataset.site,hot=el.classList.contains('hot');
  mark.setAttribute('transform',`scale(${hot?Math.min(1.68,1.06/k):scale})`);
  const px=W/2+(sites[i][1]-x)*k,py=H/2+(sites[i][2]-y)*k;
  const margin=Math.min(74,W*.2),off=px<margin||px>W-margin||py>H-57;
  const up=i===7||i===2||i===3||i===11;
  const size=hot?Math.min(1.68,1.06/k):scale;
  mark.querySelectorAll('text').forEach(t=>{
   const pop=t.classList.contains('pop');
   t.style.display=(!hot&&(off||k<.57||(k<.83&&pop)))?'none':'';
   if(i<12){
    t.setAttribute('y',up?(pop?-23:-39):(pop?48:32));
    t.setAttribute('x',hot?(clamp(px,margin,W-margin)-px)/(k*size):0);
   }
  });
 }
 localLayout(x,y,k);
}
function target(x,y,k,instant=false){
 k=clamp(k,fit,Math.max(4,fit*5));
 const dx=Math.min(500,W/k/2),dy=Math.min(325,H/k/2);
 goal=[clamp(x,dx,1000-dx),clamp(y,dy,650-dy),k];start=cam;progress=0;
 if(instant||reduced){progress=1;cam=goal;layout()}
}
function frame(instant=false){if(yr()<-5200){target(500,325,fit,instant);return}
 const {a,b}=events[index], [,x,y]=sites[a],[,u,v]=sites[b];
 const zoom=Math.min((W-Math.min(W*.4,168))/Math.max(1,Math.abs(u-x)),H/(Math.abs(v-y)+195),fit*(W<620?3.15:1.28));
 target((x+u)/2,(y+v)/2+15,zoom,instant);
}
function resize(){W=map.clientWidth;H=map.clientHeight;fit=Math.min(W/1000,H/650);if(follow)frame(true);else target(...cam,true)}
function tracking(v){follow=v;$('auto').setAttribute('aria-pressed',v)}
$('auto').onclick=()=>{tracking(!follow);if(follow)frame()};
$('home').onclick=()=>{tracking(false);target(500,325,fit)};
function zoom(f,x=W/2,y=H/2){tracking(false);const [u,v,k]=goal;target(u+(x-W/2)*(1-1/f)/k,v+(y-H/2)*(1-1/f)/k,k*f)}
$('plus').onclick=()=>zoom(1.35);$('minus').onclick=()=>zoom(1/1.35);
map.onwheel=e=>{e.preventDefault();const r=map.getBoundingClientRect();zoom(e.deltaY<0?1.2:1/1.2,e.clientX-r.left,e.clientY-r.top)};
let drag;
map.onpointerdown=e=>{drag=[e.clientX,e.clientY,...cam];e.target.setPointerCapture(e.pointerId)};
map.onpointermove=e=>{if(!drag)return;const [x,y,u,v,k]=drag;if(Math.hypot(e.clientX-x,e.clientY-y)<5)return;drag.moved=true;tracking(false);target(u+(x-e.clientX)/k,v+(y-e.clientY)/k,k,true)};
map.onpointercancel=()=>drag=null;
map.onpointerup=e=>{if(drag&&!drag.moved){const item=e.target.closest('[data-site]');if(item){pause();inspect(+item.dataset.site)}else inspect(-1)}drag=null};
map.onkeydown=e=>{if(e.key==='Enter'){pause();inspect(+e.target.dataset.site)}};
function choose(e){const item=e.target.closest('[data-site]');if(!item)return;$('panel').close();pause();const i=+item.dataset.site;inspect(i);tracking(false);target(sites[i][1],sites[i][2]+35,Math.max(1.8,fit*2))}
$('rows').onclick=choose;
function clock(){
 const from=events[index].year,to=events[index+1]?.year??from;
 const n=from+Math.floor((to-from)*clamp((elapsed/7000-.5)*2,0,1));
 $('date').textContent=year(n);$('era').textContent=n<-5200?'Tribus':n<-4200?'Âge mythique':n<-2000?'Âge antique':n<-100?'Infiltration':'Moyen Âge';
 $('time').style.setProperty('--t',Math.min(100,(index+elapsed/7000)/lastStep*100)+'%');
}
function go(n){
 index=clamp(n,0,lastStep);elapsed=0;inspect(-1);
 const e=events[index],{a,b,kind,title,text,amount}=e;
 $('story').innerHTML=`<div class="plate"><img alt="" src="../planches/${e.art||themes[e.step]}.webp"></div><small>${year(e.year)} · Étape ${index+1} / ${events.length}</small><h2>${title}</h2><p>${text}</p><div class="effect"><b class="${kind}">${kind==='local'?'Chronique locale':type[kind]+' · '+amount}</b>${label(a)}${a===b?'':' → '+label(b)}</div>`;
 $('story').querySelector('img').onerror=function(){this.remove()};
 $('rows').innerHTML=rows(e);$('story').parentElement.scrollTop=0;
 $('time').value=index;$('count').textContent=`${index+1} / ${events.length}`;$('prev').disabled=!index;$('next').disabled=index===lastStep;
 moveBorders(index);$('total').textContent=num(e.state.slice(0,12).reduce((v,s)=>v+s.p,0))+' habitants · '+(settlements.filter(Boolean).length+towns.filter((v,i)=>known(i)).length)+' lieux';political(e.state);originLayer();flow(e);places(e);clock();if(follow)frame();
}
function pause(){playing=false;$('play').textContent='▶';$('play').setAttribute('aria-label','Lecture');document.body.classList.add('still')}
function toggle(){if(playing)return pause();if(index===lastStep)go(0);playing=true;$('play').textContent='Ⅱ';$('play').setAttribute('aria-label','Pause');document.body.classList.remove('still')}
$('play').onclick=toggle;
$('speed').onchange=()=>document.body.style.setProperty('--duration',1/+$('speed').value+'s');
$('time').oninput=e=>{pause();go(+e.target.value)};
$('next').onclick=()=>{pause();go(index+1)};$('prev').onclick=()=>{pause();go(index-1)};
const panel=$('panel'),content=$('content');
$('indexBtn').onclick=()=>{
 pause();$('heading').textContent='Chronologie';content.innerHTML=events.map((e,i)=>`<button data-n="${i}" ${i===index?'aria-current="step"':''}><span>${num(e.year)}</span>${e.title}</button>`).join('');
 content.onclick=e=>{let btn=e.target.closest('button');if(btn){panel.close();tracking(true);go(+btn.dataset.n)}};
 panel.showModal();content.children[index].scrollIntoView({block:'center'});
};
$('legend').onclick=()=>{
 pause();$('heading').textContent='Légende';content.innerHTML=$('key').innerHTML;$('table').innerHTML=rows(events[index]);content.onclick=choose;
 $('borders').checked=$('politics').style.display!=='none';$('borders').onchange=e=>$('politics').style.display=e.target.checked?'':'none';
 $('routes').checked=$('roads').style.display!=='none';$('routes').onchange=e=>$('roads').style.display=e.target.checked?'':'none';
 $('wild').checked=showWild;$('wild').onchange=e=>{showWild=e.target.checked;places(events[index])};panel.showModal();panel.scrollTop=0;
};
document.onkeydown=e=>{if(panel.open||e.target.matches('select,input,button'))return;if(e.key===' '){e.preventDefault();toggle()}if(e.key==='ArrowRight')$('next').click();if(e.key==='ArrowLeft')$('prev').click();if(e.key==='Escape')inspect(-1)};
let last=0;
function tick(t){
 const dt=Math.min(150,t-last);last=t;borderTick(dt);
 if(playing&&!document.hidden){elapsed+=dt*+$('speed').value;if(elapsed>=7000){if(index===lastStep)pause();else go(index+1)}else clock()}
 if(progress<1){progress=Math.min(1,progress+dt/1350);let f=progress**2*(3-2*progress);cam=start.map((v,i)=>v+(goal[i]-v)*f);layout()}
 requestAnimationFrame(tick);
}
window.addEventListener("DOMContentLoaded",()=>{$('time').max=lastStep;resize();go(0);new ResizeObserver(resize).observe(map);requestAnimationFrame(tick)});