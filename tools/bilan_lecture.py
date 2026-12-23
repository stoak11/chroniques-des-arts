"""Contrôles croisés sur les sources et la sortie du générateur. Aucune écriture dans le projet."""
import sys,json,tempfile,shutil,re,hashlib
from pathlib import Path
from collections import Counter
from bs4 import BeautifulSoup
from choix_recit import lot,voter,REC,ROOT
from publier_site import cibles,pages_construites,INTERDITS
load=lambda f:json.loads(f.read_bytes())
root=ROOT/('wiki' if '--live' in sys.argv else 'wiki-v2');old=Path(sys.argv[1])
paths=[p for p in pages_construites() if p.endswith('.html') and p not in INTERDITS]
links=cibles(paths,root)
absent=[p for p in links if not (root/p).is_file() and not (ROOT/'wiki'/p).is_file()];assert not absent,absent
print('Pages / cibles :',len(paths),len(links))
records=load(root/'etat-atlas.json');c=records['c'];frames=records['frames'];B=records['basins'];C=records['centres'];idx=[z[0]for z in C];port=idx.index(c['port']);site=records['main'][port];facts=records['events'];assert len(records['shapes'])==len(B)
print('États, centres, bassins, gisements, routes, balafres',len(frames),len(C),len(B),len(records['deposits']),len(records['routes']),len(records['scars']))
for y in [-5010,-5000,-15,-1,0,1,5,20,62,120]:
 f=next(f for f in frames if f['year']==y);t=f['refugees'];n=sum(v for i,j,v in f['flows'] if j==site);print(y,'port : hab, cap, stock, entrants, exil, ville, région, monde',f['p'][site],f['cap'][site],f['stored'][site],n,sum(a[2] for a in t),f['city'][site],sum(v for i,v in enumerate(f['p'])if B[i]['r']==port),f['pop'],'ruine',f['p'][records['main'][idx.index(c['ruine'])]])
 if y==0:print('Chemins',[(n,[B[i]['name']for i in path])for a,b,n,path in t]);print('Détenteur régional des Défilés',f['owners'][records['main'][idx.index(c['exil'])]])
print('Notices',Counter(e['ere']for e in facts),'changements de détenteur',sum(a['owners']!=b['owners']for a,b in zip(frames,frames[1:])))
assert not set(p['id'] for p in load(REC/'propositions.json')) & {p['id'] for p in facts if p['source']=='atlas'}
assert not any(k in (root/'etat-atlas.json').read_text()for k in ('data/ontologie','date_saisie','data/plume','propositions.json','REPRISE.md','draft'))
for p in ('atlas/index.html','world_map.png','simulation.html','carte.html','index.html'):
 def clean(b):return re.sub(b'<aside>.*?</aside>',b'',b,flags=re.S)if p in ('index.html','carte.html') else b
 assert clean((old/p).read_bytes())==clean(((root/p)if (root/p).exists()and p not in INTERDITS else (ROOT/'wiki'/p)).read_bytes()),p
images=[];sizes=[];anchors=0
for v in load(ROOT/'data/pages.json'):
 if v['generated_by']!='data':continue
 name=v['url'];p=BeautifulSoup((root/name).read_bytes().decode(),'html.parser');prev=BeautifulSoup((old/name).read_bytes().decode(),'html.parser')
 def words(s):return len(s.select_one('[data-src]').get_text(' ',strip=True).split())
 ratio=words(p)/words(prev);sizes.append((round(ratio,4),name));assert len(p.select('blockquote'))>=len(prev.select('blockquote'))
 for a in p.select('a[href^="#s"]'):
  assert p.find(id=a['href'][1:]),(name,a);anchors+=1
 images.extend(i['src'] for i in p.select('figure.illustration img'))
print('Gravures, ancres, 5 ratios les plus bas',len(set(images)),anchors,sorted(sizes)[:5]);assert len(set(images))==60
print('Écarts de longueur',[(r,n)for r,n in sizes if r<.98]);print('Chapitre',BeautifulSoup((root/'chapitre-i.html').read_text(),'html.parser').select_one('.marge').get_text(' ',strip=True))
with tempfile.TemporaryDirectory() as tmp:
 dest=Path(tmp)
 for p in ('evenements.json','propositions.json','decisions.json'):
  if (REC/p).exists():shutil.copy2(REC/p,dest/p)
 batch,ref=lot(dest);a,b,d=[p['id']for p in batch[:3]]
 for p in batch: print(p['annee'],p['titre'],p.get('vers'),p.get('detail'),len(p.get('phases',[])))
 voter(dest,ref,{a:{'vote':'écarter'},b:{'vote':'retoucher','note':'essai'},d:{'vote':'garder','texte':'notice de test privée'}})
 nxt,new=lot(dest);assert new!=ref and all(p['id']not in [a,d] for p in nxt) and next(x for x in nxt if x['id']==b)['retouche']=='essai';assert next(x for x in load(dest/'evenements.json')if x['id']==d)['provenance']==batch[2]['provenance']
 try:voter(dest,ref,{a:{'vote':'écarter'}})
 except ValueError:pass
 else:raise AssertionError('lot périmé accepté')
 print('Journal : 3 choix et refus du lot périmé vérifiés en copie')
