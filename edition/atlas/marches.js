// Déformation continue du réseau de frontières communes, selon les périodes du scénario.
const phases=[
[0,{}],
[49,{j:[36,23],i:[28,20],r:[42,-13],q:[24,-45],p:[-12,-40],k:[-39,16],h:[20,-4]}],
[60,{i:[-10,0],q:[-8,-8],r:[10,5],s:[20,8],j:[0,-12]}],
[70,{g:[27,-15],f:[28,14],h:[-16,18],i:[-22,20],k:[-5,18],r:[-18,6],q:[-13,4]}],
[80,{p:[22,23],q:[-22,24],o:[46,-15],i:[-19,-8],j:[-1,-19],k:[30,-12],r:[-24,-8]}],
[95,{k:[30,-44],j:[9,-53],i:[-3,-37],q:[-8,16],r:[-28,-3],p:[17,25],o:[41,3]}],
[100,{j:[7,14],k:[-8,17],i:[22,6],r:[12,1],q:[20,-11],p:[0,-9]}],
[104,{h:[-47,-37],i:[44,-42],j:[35,-7],s:[-24,37],r:[23,37],q:[28,19],t:[-24,-1],u:[-24,18]}],
[108,{h:[-23,-14],i:[7,-2],s:[-20,21],r:[12,14],q:[20,19],t:[-30,6]}],
[112,{h:[25,13],i:[-26,11],s:[23,-21],r:[-28,-29],j:[-29,-12],q:[-17,-12]}],
[120,{j:[-27,-30],k:[23,-28],p:[46,37],q:[-21,31],u:[-33,20],t:[-33,-7],f:[-15,0]}],
[125,{q:[-38,-36],p:[-12,-49],u:[-12,-24],o:[18,-4],t:[-15,-8]}],
[130,{t:[35,9],f:[-4,-23],u:[41,17],v:[0,-27],q:[-5,-18],p:[16,-13],l:[0,-20],k:[-5,-15]}],
[135,{j:[-18,-23],i:[-15,-12],k:[-28,1],o:[-18,-8],n:[-29,13],t:[7,0],u:[18,9]}],
[140,{i:[24,-18],r:[30,11],s:[-24,30],h:[-27,-17],q:[15,-24],p:[-22,-18]}],
[145,{i:[44,-19],j:[27,5],h:[-42,-23],r:[43,3],s:[-35,30],q:[10,24],p:[37,19],k:[32,-22],o:[23,-12]}],
[146,{i:[44,-19],j:[27,5],h:[-42,-23],r:[43,3],s:[-35,30],q:[10,24],p:[37,19],k:[32,-22],o:[23,-12]}]];
const entryList=[...edges.values()];
const rings=regions.map(r=>Array.from(r,(c,j)=>{const edge=edges.get([c,r[(j+1)%r.length]].sort().join(''));return [entryList.indexOf(edge),edge.a!==c]}));
const meshes=phases.map(([year,delta])=>entryList.map(({a,pts})=>{const b=Object.keys(nodes).find(k=>nodes[k]===pts.at(-1)),A=delta[a]||[0,0],B=delta[b]||[0,0];return pts.map(([x,y],j)=>{const u=j/(pts.length-1),f=Math.min(1,Math.hypot(x-775,y-362)/85,Math.hypot(x-230,y-516)/110);return [x+f*(A[0]*(1-u)+B[0]*u),y+f*(A[1]*(1-u)+B[1]*u)]})}));
function mesh(n){let j=phases.findIndex(([x])=>x>=n);if(j<=0)return meshes[j===0?0:meshes.length-1];return mix(meshes[j-1],meshes[j],(n-phases[j-1][0])/(phases[j][0]-phases[j-1][0]))}
function mix(a,b,t){return a.map((pts,i)=>pts.map(([x,y],j)=>[x+(b[i][j][0]-x)*t,y+(b[i][j][1]-y)*t]))}
let shape=mesh(0),motion=null;
function draw(data){shape=data;const lines=data.map((pts,i)=>{const a=pts.map(([x,y])=>x.toFixed(1)+','+y.toFixed(1));if(entryList[i].path)entryList[i].path.setAttribute('d','M'+a.join('L'));return [a.join('L'),a.reverse().join('L')]});rings.forEach((ring,i)=>$('zones').children[i].setAttribute('d','M'+ring.map(([id,rev])=>lines[id][+rev]).join('L')+'Z'))}
function moveBorders(n){const to=mesh(n);motion={from:shape,to,ms:0};draw(to);updateSettlements(n);if(reduced||n===0&&!playing){motion=null;return}draw(motion.from)}
function borderTick(dt){if(!motion)return;const t=Math.min(1,(motion.ms+=dt*Math.sqrt(+$('speed').value))/1750);draw(mix(motion.from,motion.to,t*t*(3-2*t)));if(t===1)motion=null}
const firstVillage=sites.length;
const localColor=['Le conclave y tient un registre des foyers privés de soins.','Les copistes y évaluent les parchemins au souffle économisé.','Les familles s’y partagent la garde des galeries.','Les anciens y confient leurs souvenirs aux arbres.','Les tribus y reviennent à la saison des poulains.','Des bassins de pierre y recueillent la condensation des temples.','On y conserve les seuils des maisons de Silencium.','Les familles y tiennent deux registres, l’un sans patronymes.','La guilde du sel y garantit la mesure des chargements.','Les assemblées s’y tiennent les jours de marché.','Les éleveurs et les pèlerins s’y disputent les points d’eau.','Les familles de marins y font crédit aux absents.'];
const traits=['On y bat monnaie.','Le marché dure neuf jours.','Les familles logent les messagers.','Les artisans ont leur propre cour de justice.','Les caravanes y changent de guide.','On y paie les taxes en grain.','Les convois y font halte à la nuit tombée.','Les voyageurs y apprennent les nouvelles du pays.','Les mariages s’y concluent au solstice.'];
bourgs.forEach(([name,x,y,i,j])=>sites.push([name,x,y,towns[i][3],localColor[i]+' '+traits[j]]));
let settlements=[],showCities=true;
const citySize=(i,state)=>Math.round(state[i].p*[.084,.066,.049,.026,.013,.071,.004,.012,.083,.059,.043,.095][i]);
function updateSettlements(n){const st=events[n].state;settlements=bourgs.map(([name,x,y,home,j,born],id)=>{
 if(n<born)return null;
 const pt=new DOMPoint(x,y),region=Array.from($('zones').children).findIndex(z=>z.isPointInFill(pt));const i=region<0?home:region;
 const share=[.034,.022,.014,.008,.005,.004,.003,.002,.001][j];const p=Math.round(st[i].p*share*Math.min(1,.38+(n-born+2)/12));
 return {id:id+firstVillage,name,i,p,j,home,born,l:st[i].l,type:home===4?'Camp saisonnier':j<2?'Cité majeure':j<5?'Ville':'Bourg'}
 });}
function settlementMarks(){return !showCities?'':settlements.map(v=>{if(!v)return '';const {id,name,j,p,l}=v,[,x,y]=sites[id];return `<g data-site="${id}" role="button" tabindex="0" aria-label="${name}" transform="translate(${x} ${y})"><title>${name} · ${num(p)} hab.</title><g class="smallmark"><circle r="9" fill="transparent"/>${j<2?`<rect x="-5" y="-5" width="10" height="10" fill="${palette[l]}" stroke="#1e160c" stroke-width="2"/>`:`<circle r="${j<5?3.8:2.6}" fill="${palette[l]}" stroke="#2c1f12" stroke-width="1.5"/>`}<text class="minor" y="-10">${name}</text><text class="pop" y="17">${num(p)}</text></g></g>`}).join('')}
function localLayout(x,y,k){const occupied=[];for(const el of $('places').querySelectorAll('.mark')){const i=+el.parentNode.dataset.site,px=W/2+(sites[i][1]-x)*k,py=H/2+(sites[i][2]-y)*k;occupied.push([px,py+(el.querySelector('text').getAttribute('y')<0?-19:19),79,40])}
 for(const mark of $('places').querySelectorAll('.smallmark')){const id=+mark.parentNode.dataset.site,v=settlements[id-firstVillage],px=W/2+(sites[id][1]-x)*k,py=H/2+(sites[id][2]-y)*k,sz=Math.min(1.25,1/k),width=v.name.length*3.55+9;
 mark.setAttribute('transform',`scale(${sz})`);const ok=k>=[1,1.5,2,2,2,2.5,2.5,2.5,2.5][v.j]&&px>width&&px<W-width&&py>25&&py<H-26&&!occupied.some(([a,b,w,h])=>Math.abs(a-px)<width+w&&Math.abs(b-py)<h+21);
 if(ok)occupied.push([px,py,width,21]);mark.children[2].style.display=ok?'':'none';mark.children[3].style.display=ok&&k>1.85?'':'none'} }
function directory(){pause();$('heading').textContent='Villes et campements';content.innerHTML='<input type=search id=findTown placeholder="Rechercher un lieu…" aria-label="Rechercher un lieu"><div id=listTown></div>';const list=()=>{let q=$('findTown').value.toLocaleLowerCase();$('listTown').innerHTML=settlements.filter(v=>v&&v.name.toLocaleLowerCase().includes(q)).sort((a,b)=>b.p-a.p).map(v=>`<button class=row data-site="${v.id}"><i style="--swatch:${palette[v.l]}"></i><span>${v.name}<em>${v.type} · ${towns[v.i][0]}</em></span><strong>${num(v.p)}</strong></button>`).join('')||'Aucun lieu à cette date.'};list();$('findTown').oninput=list;content.onclick=choose;panel.showModal();panel.scrollTop=0}
$('directory').onclick=directory;