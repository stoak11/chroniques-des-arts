"""Terres · moteur expérimental indépendant des sorties du simulateur historique."""
from pathlib import Path
from PIL import Image
import numpy as np, math,random,json,collections
ROOT=Path(__file__).resolve().parents[1]; D=ROOT/'data/simulation/terres'; OUT=ROOT/'edition/terres'
def read(p):return json.loads(p.read_text())
C=read(D/'registre.json'); W=read(D.parent/'world.json'); B=read(D/'bassin.json')
def harvest(surface,soil,water,tech):return surface*soil*water*tech
def fertile(soil,water,slope):
 l,a,c,b=soil;return (l+.54*a+.36*c+.86*b)/100*(1-.62*slope)*(.6+.4*water)
def points(chain):
 q=list(map(int,chain.split()));return list(zip(q[::2],q[1::2]))
def distance(x,y,chains):
 d=1e6
 for chain in chains:
  for (u,v),(i,j) in zip(chain,chain[1:]):
   a=i-u;b=j-v;t=np.clip(((x-u)*a+(y-v)*b)/(a*a+b*b),0,1);d=np.minimum(d,np.hypot(x-u-a*t,y-v-b*t))
 return d
def ground(config=C,world=W):
 c=config;rng=random.Random(c['seed']);step=c['step'];mask=Image.open(ROOT/'edition/atlas/masque.png'); coords=[(x,y) for x in range(4,1000,step) for y in range(4,650,step) if mask.getpixel((x*3,y*3))>128];x,y=np.array(coords).T
 stream=distance(x,y,list(map(points,B['rivers'])));vein=distance(x,y,c['veins']);height=np.maximum.reduce([np.exp(-distance(x,y,[points(q)])/(w*.54))*min(1,w/43) for q,w,n in B['ridges']]);flux=np.exp(-vein/19)
 regions={v['id']:v for v in world['regions']};zones=c['centres'];ids=[z[0] for z in zones];hub=ids.index(c['hub']);ruin=ids.index(c['ruin']);wild=ids.index(c['wild']);vol=ids.index(c['volcano']);isles=set(sum(c['seas'][:2],[]))
 def nearest(u,v):return min(range(len(coords)),key=lambda j:(coords[j][0]-u)**2+(coords[j][1]-v)**2)
 seeds=[nearest(z[1],z[2]) for z in zones];assert len(set(seeds))==len(zones)
 d=np.array([np.hypot(x-x[j],y-y[j]) for j in seeds]);d[hub]*=1.95;d[ruin]*=1.65;d[vol]*=.9;d[:,(y>=534)&(x>408)&(x<645)]*=np.array([1 if j>=17 and j<=19 else 10 for j in range(len(ids))])[:,None]
 d[17:20,y<530]=1e6;reg=np.argmin(d,axis=0);cells=[];groups=[[] for z in zones];glist=[regions[c['heritage'].get(k,k)]['geologie'] for k in ids]
 for j,(u,v) in enumerate(coords):
  i=int(reg[j]);g=glist[i];h=min(.99,height[j]*.82+g['relief']['montagne']*.18+rng.random()*.1);w=min(1,.5*g['eau']['nappes']+.08*g['eau']['fleuves']+.42*math.exp(-stream[j]/20)+rng.uniform(.01,.15));t=float(flux[j]);lava=min(1,g['volcanisme']*(.58+t*.75)+t*h*.51)
  soil=np.array([g['sols'][k] for k in ['limon','argile','calcaire','basalte']])*[rng.uniform(.7,1.3) for _ in range(4)]+[.6*math.exp(-stream[j]/10),.1*w,h*.4,lava*.42];soil=list(map(int,np.rint(100*soil/soil.sum())));soil[soil.index(max(soil))]+=100-sum(soil)
  f=fertile(soil,w,h)*(.68+.45*g['fertilite']);cells.append(dict(x=u,y=v,r=i,soil=soil,h=round(float(h),3),w=round(w,3),t=round(t,3),v=round(float(lava),3),f=round(float(f),3)));groups[i].append(j)
 basins=[];deposits=[];names=json.loads((ROOT/'edition/atlas/bourgs.js').read_text().split('=',1)[1].strip().rstrip(';'));used={z[3] for z in zones}
 for i,g in enumerate(groups):
  z=zones[i];anchors=[seeds[i]]
  while len(anchors)<min(10,max(1,round(len(g)/39))):anchors.append(max(g,key=lambda a:min(math.dist(coords[a],coords[b]) for b in anchors)*(cells[a]['f']+.32)))
  off=len(basins)
  for k,a in enumerate(anchors):
   u,v=coords[a];nm=z[3]
   if k:
    nm=min((l for l in names if l[0] not in used),key=lambda l:math.dist((u,v),l[1:3]))[0];used.add(nm)
   basins.append(dict(r=i,x=u,y=v,name=nm,size=0))
  for j in g:
   b=off+min(range(len(anchors)),key=lambda k:math.dist(coords[j],coords[anchors[k]]));cells[j]['b']=b;basins[b]['size']+=1
  for m in glist[i]['mineraux']:
   n=max(1,round(len(g)/31));loc=sorted(g,key=lambda j:rng.random()+cells[j]['h']*.6,reverse=True)[:n]
   for j in loc:deposits.append(dict(cell=j,kind=m['id'],access=round(m['accessibilite']*(1-.6*cells[j]['h']),3),stock=int(m['reserve_annees']*m['abondance']*1000/n),start=-5000+rng.randrange(410)*10))
  for j in sorted(g,key=lambda j:cells[j]['t']+rng.random()*.3,reverse=True)[:max(1,len(g)//67)]:deposits.append(dict(cell=j,kind='Source vive' if cells[j]['w']>.53 else 'Faille',access=1,stock=None,start=-6000))
 scars=[]
 for name,u,v,power,people,story in c['scars']:
  a=nearest(u,v);scars.append(dict(name=name,cell=a,b=cells[a]['b'],power=power,people=people,story=story))
 # Liaisons terrestres : seuls les voisins par une face sont admis. Les détroits sont explicites.
 grid={xy:j for j,xy in enumerate(coords)};edges={}
 for j,(u,v) in enumerate(coords):
  for k in [grid.get((u+step,v)),grid.get((u,v+step))]:
   if k is None:continue
   a,b=sorted([cells[j]['b'],cells[k]['b']]);
   if a!=b:edges[a,b]=max(edges.get((a,b),0),round((1-.8*max(cells[j]['h'],cells[k]['h']))*(1+.3*min(cells[j]['w'],cells[k]['w'])),3))
 routes=[[a,b,f,0] for (a,b),f in edges.items()]
 for a,b in c['seas']:
  i,j=[next(k for k,v in enumerate(basins) if v['r']==ids.index(s)) for s in [a,b]];routes.append([i,j,.64,1])
 return dict(cells=cells,basins=basins,deposits=deposits,routes=routes,scars=scars,share=len(groups[hub])/len(cells),hub=hub,ruin=ruin,wild=wild,vol=vol,centres=zones,notes=c['notes'],veins=c['veins'],risks=[g['risques'] for g in glist])
