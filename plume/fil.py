from app import *
m=json.loads((P.parent/'edition/terres/run.json').read_text());r=m['runs']['temoin'];pool=[]
for y,k,i,n,j in reversed(r['events']):
 if y>=0 or k not in ('rupture','crue','pacte','sécheresse') or y<=r['founded'].get(str(i),1):continue
 a=m['basins'][i]['name'];b=m['basins'][j]['name'] if j!=None else ''
 if k in ('pacte','rupture') and y<=r['founded'].get(str(j),1):continue
 pool.append(dict(id='T'+hashlib.sha256(str([y,k,a,b]).encode()).hexdigest()[:12],place=a,era=str(y),kind=k,title=f'{k.capitalize()} · {a}',who='',tags='Terres',source=f'Terres · {y} · bassin {i}'+(f' ↔ {b}' if k in ('rupture','pacte') else ''),rev=0,state='À lire'))
if __name__=='__main__':print([(x['era'],x['title'],x['source']) for x in pool[:8]])
