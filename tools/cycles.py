from terres import *
def exchange(food,pop,links):
 a=food.copy();road=[]
 for i,j,k,sea in links:
  if a[i]<pop[i]:i,j=j,i
  n=max(0,min(a[i]-pop[i],pop[j]-a[j],int(110000*k)))
  if n:a[i]-=n;a[j]+=n;road.append([i,j,n])
 return a,road

def run(m,mode,c=C):
 rng=random.Random(c['seed']);herd=random.Random(c['seed']+1);bs=m['basins'];N=len(bs);I=range(N);z=m['centres'];r=[b['r'] for b in bs];hub=r.index(m['hub']);dead=r.index(m['ruin']);flux=mode!='sansflux';base=[0.]*N;wet=[0.]*N;fire=[0.]*N
 for cell in m['cells']:
  b=cell['b'];q=cell['t']*flux;base[b]+=harvest(c['yield'],cell['f'],cell['w'],1+.27*q);wet[b]+=cell['w']/bs[b]['size'];fire[b]+=cell['v']*(.6+.4*flux)/bs[b]['size']
 base[hub]*=.12
 pop=[0]*N
 for k in c['origins']:pop[r.index(next(j for j,v in enumerate(z) if v[0]==k))]=120000
 start=sum(pop);storage=[0]*N;routes=m['routes'];scars={v['b']:v for v in m['scars']};mines=[dict(d,b=m['cells'][d['cell']]['b']) for d in m['deposits'] if d['stock']!=None];cultures={};founded={};streak=[0]*N;arrivals=[0]*N;frames=[];moves=0;events=[];empty={};war={a:(k,title) for a,k,title in c['wars']};camps=[i for i in I if pop[i]];memory=[[] for _ in I];influence=[0.]*N;counts=collections.Counter();totals=[0]*N;imports=0;papers=0;roads=set()
 def log(kind,i,n=0,j=None):events.append([y,kind,i,n,j]);counts[kind]+=1
 ouest=read(D/'ouest.json');partenaires={next(i for i in I if z[r[i]][0]==key) for key in ouest['partenaires']}
 if routes:assert all(any({i,j}=={hub,a} for i,j,*_ in routes) for a in partenaires)
 ages={i:0 for i in partenaires};reserve=0;conseil=None;actes=[]
 bilan=dict(avant=0,verse=0,reste=0,livre=0,perte=0)
 accords=set();credit=collections.Counter();rules=c["pacte"]
 impacts={}
 for f in c.get('feuillets',[]):
  indices=[i for i,b in enumerate(bs) if b['name']==f['basin']]
  if len(indices)!=1 or not f['source'] or f['year'] not in range(-5990,1,10) or not 0<=f['harvest']<=2:raise ValueError(f)
  key=(f['year'],indices[0])
  if key in impacts:raise ValueError('Double effet de récolte')
  impacts[key]=f['harvest']
 for y in range(-6000,1,10):
  if y==-6000:
   frames.append(dict(year=y,grenier=bilan,pactes=[],soilMemory=[1]*N,transfer=[0]*N,pop=start,p=pop.copy(),net=[0]*N,cap=[int(v*.25) for v in base],ore=[0]*N,stored=storage.copy(),papers=0,flows=[],trade=[],camps=camps.copy(),haz={}))
   continue
  time=(y+6000)/6000;tech=.25+1.41*time;shock=[1.]*N;attr=[1.]*N;ore=[0]*N;closed=set();famine=[];haz={};isolate=mode=='isolat' and c['blockade'][0]<=y<=c['blockade'][1]
  if y in war:
   k,title=war[y];i=r.index(next(j for j,v in enumerate(z) if v[0]==k));shock[i]=.1;log('guerre',i,title)
  if y>=c['scarYear']:
   base[dead]=0;attr[dead]=0
   if mode!='muet':
    for i,v in scars.items():
     shock[i]*=v['power'];attr[i]*=v['power']**2
     if y==c['scarYear']:log('balafre',i,v['name'])
  for i in I:
   risks=m['risks'][r[i]];roll=rng.random();kind=None
   if roll<risks['secheresse']*.045:kind='sécheresse'
   elif .1<=roll<.1+risks['inondation']*wet[i]*.055:kind='crue'
   elif .2<=roll<.2+risks['seisme']*.012:kind='séisme'
   elif .3<=roll<.3+risks['eruption']*fire[i]*.06:kind='éruption'
   if mode=='sec' and c['drought'][0]<=y<=c['drought'][1] and z[r[i]][0] in c['drought'][2]:kind='sécheresse'
   if y==c['eruption'] and r[i]==m['vol'] and mode!='calme':kind='éruption'
   if memory[i]:shock[i]*=memory[i].pop(0)
   if kind:
    shock[i]*={'sécheresse':.29,'crue':.55,'séisme':.78,'éruption':.09}[kind];haz[i]=kind
    memory[i]=list(c['after'][kind]);
    if kind in ['séisme','éruption']:closed.add(i)
   if y>=z[m['hub']][5] and i==hub and mode!='sanscollege':attr[i]*=4.2
  for n,d in enumerate(mines):
   i=d['b'];take=min(d['stock'],int(pop[i]*.0011*d['access'])) if y>=d['start'] else 0
   ore[i]+=take;d['stock']-=take
   if take and not d['stock']:empty[n]=y;log('épuisement',i,d['kind'])
  links=[];nbr=[[] for _ in I]
  for i,j,k,sea in routes:
   if (sea and y<-4500) or (isolate and hub in (i,j)):continue
   if i in closed or j in closed:k*=.18
   if tuple(sorted((i,j))) in accords:k*=rules["gain"]
   links.append((i,j,k,sea));nbr[i].append((j,k));nbr[j].append((i,k))
  if mode!='sanscollege' and y>=c['centres'][m['hub']][5] and pop[hub]>1000:
   peers={j for j,k in nbr[hub] if pop[j]>10000};roads.update(peers);papers+=int(math.sqrt(pop[hub])*len(peers)*.12)
  # Chaque relais transmet une part des méthodes connues avant ce pas.
  last=influence.copy();influence[hub]=min(.12,papers/90000)
  for i,j,k,sea in links:
   if min(pop[i],pop[j])<10000:continue
   spread=min(.85,k*.75)
   influence[i]=max(influence[i],last[j]*spread);influence[j]=max(influence[j],last[i]*spread)
  cap=[int(base[i]*tech*shock[i]*(1+influence[i])*impacts.get((y,i),1)) for i in I];supply=[cap[i]+storage[i] for i in I];a,trade=exchange(supply,pop,links);assert sum(supply)==sum(a)
  # Ouest : une caisse de secours en nature, distincte des stocks domestiques.
  for i in partenaires:
   ages[i]=ages[i]+10 if i in founded and hub in founded and tuple(sorted((i,hub))) in accords else 0
  if conseil is None and max(ages.values())>=ouest['anciennete']:
   conseil=y;log('grenier',hub,'Premier dépôt commun')
  avant=reserve;perte=int(reserve*ouest['pertes']);reserve-=perte;verse=livre=0;donateurs=[]
  if conseil is not None:
   livre=min(reserve,max(0,pop[hub]-a[hub]));reserve-=livre;a[hub]+=livre
   if not livre:
    for i in sorted(partenaires):
     if not ages[i] or not any(j==i and k>.2 for j,k in nbr[hub]):continue
     n=min(int(max(0,a[i]-pop[i])*ouest['cotisation']),max(0,int(pop[hub]*ouest['plafond'])-reserve))
     if n:donateurs.append([i,n]);a[i]-=n;reserve+=n;verse+=n
   if livre or verse:actes.append([y,livre,donateurs])
  bilan=dict(avant=avant,verse=verse,reste=reserve,livre=livre,perte=perte)
  assert sum(a)+reserve+perte==sum(supply)+avant
  imports+=sum(n for i,j,n in trade if j==hub)*10
  net=[0]*N;flow=[];new=[];arr=[0]*N
  for i in I:
   deficit=max(0,pop[i]-a[i]);storage[i]=int(min(.14*cap[i],max(0,a[i]-pop[i]))*.83)
   volontaire=c.get("freinForestier",1) if r[i]==m["wild"] else 1
   due=round(pop[i]*.011*volontaire+deficit*.48);death=round(deficit*.073);room=max(0,a[i]-pop[i]);born=round(pop[i]*10*c['growth']*max(0,1-pop[i]/max(a[i]*1.25,1)))
   if i==dead and y>=c['scarYear']:due=pop[i];death=0;born=0
   new.append(pop[i]+born-death)
   if not due:continue
   opts=[]
   for j,k in nbr[i]:
    free=max(0,a[j]-pop[j]-arr[j]);score=k*attr[j]*(free/(a[j]+1)+.02)*(1+min(.5,ore[j]/1000))
    if i==dead and y>=c['scarYear']:free=due;k=100;score=1
    if mode!='sanscollege' and j==hub and y>=z[m['hub']][5] and not isolate and i!=dead and k>.2 and pop[hub]<cap[hub]*2.4:
     free=max(0,int(cap[hub]*2.4-pop[hub]-arr[hub]));score=3
    if score and free:opts.append((score,j,free,k))
   for score,j,free,k in sorted(opts,reverse=True):
    n=min(due,free,int(k*55000))
    if not n:continue
    due-=n;net[i]-=n;net[j]+=n;arr[j]+=n;flow.append([i,j,n]);moves+=n
    if due<=0:break
  assert sum(net)==0
  pop=[new[i]+net[i] for i in I];assert min(pop)>=0
  for i in I:
   totals[i]+=arr[i]
   if y>=c['scarYear']:arrivals[i]+=arr[i]
   if pop[i]>=11000 and i not in founded and y>=z[r[i]][5] and i!=dead:founded[i]=y;log('fondation',i,pop[i])
   if i in scars and mode!='muet' and y>=c['scarYear']:
    streak[i]=streak[i]+10 if pop[i]>22000 else 0
    if streak[i]>=120 and arrivals[i]>3500 and i not in cultures:cultures[i]=y;log('coutume',i,scars[i]['people'])
  for i,kind in haz.items():
   f=max((e for e in flow if e[0]==i),key=lambda e:e[2],default=[i,None,0]);
   if f[2]>=800 or y in (c['eruption'],-1200):log(kind,i,f[2],f[1])
  # Un pacte commercial exige des livraisons récurrentes, pas une frontière commune.
  active={tuple(sorted((i,j))) for i,j,n in trade if n>=rules['grain']}
  for i,j,*_ in routes:
   edge=tuple(sorted((i,j)))
   if not min(pop[i],pop[j]):credit[edge]=0
   elif edge in active:credit[edge]=min(rules['annees']+rules['oubli']-10,credit[edge]+10)
   else:credit[edge]=max(0,credit[edge]-10)
   if edge not in accords and credit[edge]>=rules['annees']:accords.add(edge);log('pacte',i,0,j)
   if edge in accords and credit[edge]==0:accords.remove(edge);log('rupture',i,0,j)
  noise=[[herd.random() for _ in I] for _ in camps]
  land={tuple(sorted((a,b))) for a,b,k,s in links if not s}
  camps=[max([j for j in [i]+[a for a,k in nbr[i] if tuple(sorted((a,i))) in land] if pop[j]],key=lambda j:wet[j]*min(1.4,shock[j])+noise[t][j]*.55-.28*(j==i),default=i) for t,i in enumerate(camps)]
  camps=[i for i in camps if pop[i]]
  if y==conseil or livre or y%50==0 or y in war or -1220<=y<=-1150 or c['eruption']-10<=y<=c['eruption']+110 or y in (-4200,-4190,-4090):frames.append(dict(year=y,grenier=bilan,pactes=sorted(accords),soilMemory=[round(shock[i]/(scars[i]['power'] if i in scars and y>=c['scarYear'] and mode!='muet' else 1),3) for i in I],transfer=[round(x*100,2) for x in influence],pop=sum(pop),p=pop,net=net,cap=cap,ore=ore,stored=storage.copy(),papers=papers,flows=sorted(flow,key=lambda a:-a[2])[:25],trade=trade,camps=camps,haz=haz))
 return dict(conseil=conseil,actes=actes,frames=frames,cultures=cultures,founded=founded,moves=moves,depleted=empty,events=events,counts=counts,imports=imports,arrivals=totals,start=start)
# API précédente conservée pour les expériences et tests historiques seulement.
if __name__ == '__main__':
    from dynamique import build, encode
    model = build()
    frames = model['runs']['temoin']['frames']
    payload = encode(model)
    (OUT/'run.json').write_bytes(payload)
    print(len(frames), 'états,', len(payload), 'octets')
    for f in frames:
        if f['year'] % 1000 == 0 or f is frames[-1]:
            print(f['year'], f['pop'], 'cap', sum(f['cap']), 'urbain %.2f%%' % (100*sum(f['urban'])/f['pop']))