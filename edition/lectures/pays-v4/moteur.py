from pathlib import Path
import json,copy
P=Path(__file__).resolve().parent
R=P.parents[2]
d=json.loads((R/'edition/terres/run.json').read_text())
fr={x['year']:x for x in d['runs']['temoin']['frames']}
events=[e for e in json.loads((R/'data/recit/evenements.json').read_text()) if 0<=e['annee']<120]
names=[a['name'] for a in d['basins']]
regions=[a[0] for a in d['centres']]
reg=[regions[a['r']] for a in d['basins']]
# Hypothèses privées : écarts à la situation initiale, pas des parts de souveraineté.
impacts=dict(row.split(':') for row in """h102:coalition force 12
h104:passeurs confiance 6
terre:terrassiers commerce 1
h105:passeurs commerce 6
h106:absents information 8
h107:couronne force 8
h108:conseils force -9
h109:couronne commerce 8
h110:meuniers commerce -10
releve:passeurs commerce 3
h122:absents information 12
h123:clerge information 8
h124:toile force 12
h103:absents information 7
petits:familles confiance 1
places:arenes commerce 1
h135:inspecteurs information 4
h136:inspecteurs information 6
h137:inspecteurs confiance -4
h138:inspecteurs information 4
h139:inspecteurs information 6
h140:garde force 4
h141:toile information 8
h142:toile commerce 8
h143:toile force 10
h144:toile force 12""".splitlines())
assert set(impacts)=={e['id'] for e in events}
def jouer(choix=None):
 assert choix in (None,'ouvrir','reserver')
 out=[];state={r:{'influence':{}} for r in regions};pending=[]
 for y in range(120):
  t=fr[y]; journal=[]; sources=[]
  for zone in state.values():
   for values in zone['influence'].values():
    for k in values:values[k]=round(values[k]*.95,4)
  def apply(i,f,k,v,ref,via=None):
   a=state[reg[i]]['influence'].setdefault(f,{})
   a[k]=round(a.get(k,0)+v,4);journal.append([ref,names[i],f,k,v,via])
  for args in pending:apply(*args)
  pending=[]
  for e in events:
   if e['annee']!=y:continue
   ref=e['id'];sources.append(ref);i=names.index(e['lieu']);f,k,v=impacts[ref].split();v=int(v);apply(i,f,k,v,ref)
   if k=='force':continue
   sent=set()
   for n,(a,b,c,sea) in enumerate(d['routes']):
    if i not in (a,b) or (sea and n not in t['sea']):continue
    j=a+b-i
    if reg[j]==reg[i] or reg[j] in sent or not t['p'][j]:continue
    sent.add(reg[j]);pending.append((j,f,k,round(v*.2,4),ref,names[i]))
  grain=sum(q for a,b,q in t['trade'] if names[a]=='Bassin-Vieux' and names[b]=='Le Comptoir')
  accord=None
  if y==40 and grain and choix:
   i=names.index('Le Comptoir');j=names.index('Port-Salé')
   for faction,part in [('dames',.7 if choix=='ouvrir' else .3),('armateurs',.3 if choix=='ouvrir' else .7)]:
    v=round(min(10,grain/2500)*part,2)
    apply(i,faction,'commerce',v,'table:'+choix)
    if any({a,b}=={i,j} and n in t['sea'] for n,(a,b,_,s) in enumerate(d['routes']) if s):
     pending.append((j,faction,'information',round(.2*v,3),'table:'+choix,names[i]))
   inf=state['ports']['influence'];leader=max(['dames','armateurs'],key=lambda z:inf[z]['commerce'])
   if inf[leader]['commerce']>=6:accord=('Dames' if leader=='dames' else leader)+' et greniers'
  out.append(dict(an=y,grain=grain,accord=accord,regions=copy.deepcopy(state),sources=sources,journal=journal))
 return out

if __name__=='__main__':
 for c in [None,'ouvrir','reserver']:
  o=jouer(c);print(c,o[40]['journal'],o[41]['journal']);(P/((c or 'base')+'.json')).write_text(json.dumps(o,ensure_ascii=False))
