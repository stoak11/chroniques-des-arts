// Hypothèses d’implantation, distinctes des 54 jalons de la trame.
const extra=`-4900|0|culte|Les pierres du refuge|Trois villages déposent leurs réserves dans la nef. Les malades restent après le dégel. Le refuge prend le nom d’Aethelar.
-4800|3|traite|La clairière commune|Les gardiens de la forêt conviennent d’un lieu où rendre les morts aux racines. Les premières maisons de Sylvaën poussent autour.
-4680|4|exode|Les premières haltes|Des bandes nomades remontent les chemins du sel. Les pâturages se transmettent par le récit du voyage, jamais par une borne.
-4520|0|chantier|Les fours de Solvère|Au pied du plateau, les maçons installent leurs familles autour des fours à chaux. La cuisson ne s’arrête plus l’hiver.
-4370|0|culte|Les deux sièges|Le conclave garde les clefs du grenier et les familles élisent un arbitre des routes. Les deux autorités réclament désormais leur part des récoltes.
-4210|9|commerce|Une foire sur le gué|Des artisans assemblent un pont de bois. Les boutiques se fixent sur les deux rives de Pont-aux-Cendres.
-4010|11|commerce|La criée du Comptoir|Les pilotes financent un quai commun. Les marchandises qui passent la nuit à terre sont désormais inscrites au registre.
-3850|1|invention|Le droit de copie|À la Citadelle, les marchands paient les premiers copistes à demeure. Une galerie de pierre abrite leurs rouleaux.
-3730|1|traite|La place des témoins|Les compagnies exigent des témoins pour chaque changement de rang. La cour du marché devient une arène et les mieux classés font loi.
-3610|5|chantier|La margelle de Zahir|Les familles qui entretiennent le puits construisent un premier observatoire. L’ombre du cadran règle le partage de l’eau.
-3480|8|commerce|Le débarcadère blanc|Le sel paie la jetée. À Port-Salé, les premières barques restent amarrées après la saison des échanges.
-3340|2|chantier|La galerie d’hiver|Les familles du fer renoncent à redescendre. Karak-Dûn passe son premier hiver sous terre.
-3240|4|exode|Les cols de feutre|Les tribus du nord transportent les vivres des mineurs. Leurs cousins de l’ouest échangent des montures contre du papier.
-3110|2|traite|La loi des galeries|Un éboulement menace trois mines. Les familles créent un forum pour régler ensemble les travaux de soutènement.
-3070|10|commerce|Les enclos de Vauriac|Au croisement des transhumances, des palissades protègent les bêtes blessées. Les soigneurs s’installent à l’année.
-3040|9|traite|Les chartes des gués|Les villes du centre se garantissent le libre passage. Un péage levé contre une seule cité sera boycotté par toutes.
-3000|5|invention|Les maîtres des eaux|À Zahir, les bâtisseurs qui prévoient les pénuries reçoivent le droit de répartir les terres. Chaque cité conserve ses calculs.
-2950|11|traite|La table des capitaines|Au Comptoir, les pilotes se donnent une cour de justice. Les ports voisins acceptent ses sentences pour leurs propres navires.
-2870|10|siege|Le registre des foyers|Vauriac doit fournir les noms des nouveaux arrivants. Plusieurs familles reprennent la piste pour ne pas être inscrites.
-2700|3|chantier|Les coupes du plateau|Des clairières gagnent sur les terres des ancêtres. Les gardiens de Sylvaën dressent la première carte des arbres menacés.
-2400|4|exode|La route des semences|Des cavaliers conduisent les exilés de la lisière jusqu’aux plaines. Leurs descendants reviennent chaque année réclamer une part des graines.
-2120|3|traite|Les bornes vivantes|Les réserves prennent la forme d’une chaîne de bosquets. Un arbre témoin marque chaque passage concédé par le traité.
-2010|7|ombre|Le courrier sans sceau|Des messagers empruntent tous le même relais. On ignore encore qui paie les chevaux du Nœud.
-1996|9|ombre|Le dernier conseil|Une seule maison garde ses portes ouvertes pour les familles des magistrats disparus. Maëlle en connaît l’adresse.
-1989|4|exode|Les bandes dispersées|Les clans qui refusent les serments se séparent. On retrouve leurs tentes dans les vallées de l’ouest et aux abords des ports.
-1910|11|commerce|Les quais de la diaspora|Les exilés prennent des noms de métier. À la troisième génération, seuls les registres du quai rapprochent encore leurs familles.
-1460|9|famine|Le pain de la dîme|La taxe est due en grain même les mauvaises années. Les moulins du centre ferment avant les premières neiges.
-1080|4|exode|Les marchés de selle|Des foires itinérantes passent des mines aux oasis. Un camp peut réunir des familles de cinq peuples avant de se disperser à l’aube.
-760|8|chantier|Les rues des bassins|Les ouvriers des condensateurs bâtissent sur les terrasses sèches. Les quartiers de Port-Salé remontent la côte.
-360|1|commerce|La cour du cristal|Les artefactiers de la Citadelle achètent le cristal au poids. Les porteurs aménagent un marché en contrebas de la tour.
-85|0|ombre|Les doubles de Solvère|Deux scribes de la même chancellerie perçoivent une seule solde. Le compte est bon, mais les signatures ne se ressemblent pas.
-12|7|ombre|Les relais endormis|Des relais abandonnés reçoivent du fourrage neuf. Les postiers n’ont pourtant annoncé aucun départ.`;
const ancient=['Plateau des refuges','Hauts cols','Veines du Nord','Forêts anciennes','Pistes du Sang','Puits du Sud','Silencium','Plaines centrales','Salines','Gués du centre','Marches orientales','Rades orientales'];
const bornAt=[-5000,-3700,-4800,-4600,-4700,-4400,-6000,-2000,-5400,-3100,-2900,-2300],pacts=[-3900,-3700,-3500,-3300,Infinity,-3100,Infinity,-2000,-3100,-3100,-2900,-2300];
const cultures=['Fidèles','Compagnies','Clans du fer','Naturels','Nomades','Observateurs','Ruines','Familles des plaines','Sauniers','Passeurs','Pasteurs','Marins'];
function historyOf(original){const all=original.map((e,n)=>({...e,step:n}));for(const line of extra.split('\n')){let [y,i,art,title,text]=line.split('|');let n=original.findLastIndex(e=>e.year<=+y),lo=original[n],hi=original[n+1],ratio=(y-lo.year)/(hi.year-lo.year),state=structuredClone(lo.state);state.forEach((s,j)=>s.p=Math.round(s.p*(hi.state[j].p/s.p||1)**ratio));all.push({year:+y,a:+i,b:+i,kind:'local',title,text,art,state,step:n+ratio})}return all.sort((a,b)=>a.year-b.year).map((e,i)=>({...e,cause:i-1}))}
const yr=()=>events[index].year,known=i=>i>=12||yr()>=bornAt[i],label=i=>known(i)?sites[i][0]:ancient[i],ruled=i=>yr()>=pacts[i]&&(i!==7||yr()<-1985||yr()>=-1),folk=i=>i===6?'Ruines':i===7&&yr()>=-1985&&yr()<-1?'Diaspora':ruled(i)?sites[i][3]:cultures[i];
function originLayer(){let y=yr();$('mists').innerHTML=towns.map(([name,x,y0],i)=>{if(ruled(i)||[4,6,7].includes(i))return '';const radius=78+Math.min(54,(y+6000)/32);return `<radialGradient id="a${i}"><stop stop-color="${palette[i]}" stop-opacity=".7"/><stop offset="1" stop-color="${palette[i]}" stop-opacity="0"/></radialGradient><ellipse cx="${x}" cy="${y0}" rx="${radius}" ry="${radius*.72}" fill="url(#a${i})"/>`}).join('');
 for(const [i,z] of Array.from($('zones').children).entries()){z.style.opacity=ruled(i)?1:0;z.style.transition='opacity 1.2s,fill 1.2s'}
 for(const {path,ids:[a,b]} of edges.values())if(path){path.style.opacity=ruled(a)||ruled(b)?1:0;path.style.strokeDasharray=ruled(a)&&ruled(b)?'':'5 4'}
 $('roads').style.opacity=y<-4200?0:.65;
 $('phase').textContent=y<-5200?'Tribus':y<-4200?'Prophètes':y<-2000?'Premières chartes':'Pouvoirs et itinérances';
}
const trails=[[0,10,4,9],[2,7,1,2],[8,5,9,1],[11,3,10,4],[1,6,9,2],[4,5,8,9],[3,2,0,7],[10,11,0,9],[4,10,9,5]];
function camp(j,n){const path=trails[j],region=path[(Math.floor(n/4)+j)%path.length];return bourgs[region*9+((j*5+Math.floor(n/3))%9)]}
function firstDate(home,j,born){if(home===4)return -4680+j*135;if(home===6)return -3100+j*260;if(home===0&&j===0)return -4520;return Math.max(bornAt[home]+20,Math.round(-4800+born*99+j*39+home*13))}
function details(i){const s=events[index].state[i];if(i===6)return 'Silencium est déserte. Les estimations portent sur les plaines alentour.';if(i===4)return 'Les bandes du Sang parcourent le continent. Ce décompte réunit les familles itinérantes, sans leur attribuer un royaume.';if(!known(i))return 'Aire culturelle diffuse. À cette époque, aucun centre permanent n’est attesté ici.';return sites[i][4]}
