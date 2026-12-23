"""Projection publique en liste blanche. Ce module ne calcule pas l'histoire."""
from pathlib import Path
from collections import defaultdict,Counter
from html import escape
from markdown import markdown
import hashlib,json,random,math
import shapely as geo
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'; REC=DATA/'recit'; SITE=DATA/'lecture'

def load(path):return json.loads(path.read_text())
def compact(data):return json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def fmt(n):return f'{n:,}'.replace(',','\u202f')

def contours(m):
    # Les limites sont partagées, sans « pixels » carrés. La côte est découpée
    # par le même masque que le terrain, y compris sur les frontières intérieures.
    cells=m['cells']; rng=random.Random(704)
    points=geo.MultiPoint([(c['x']+rng.uniform(-2,2),c['y']+rng.uniform(-2,2))for c in cells])
    box=geo.box(-2,-2,1002,652)
    polygons=geo.voronoi_polygons(points,extend_to=box,ordered=True).geoms
    clusters=defaultdict(list)
    for c,poly in zip(cells,polygons,strict=True):clusters[c['b']].append(poly)
    units=[geo.coverage_union_all(clusters[i]).intersection(box) for i in range(len(m['basins']))]
    def path(pts,close=False):
        return 'M'+' '.join(f'{x:.1f},{y:.1f}'for x,y in pts)+('Z' if close else '')
    def rings(p):
        return ''.join(path(r.coords,True)for q in geo.get_parts(p) for r in [q.exterior,*q.interiors])
    out=[];edges=[];tree=geo.STRtree(units)
    for i,g in enumerate(units):
        b=m['basins'][i]; assert g.covers(geo.Point(b['x'],b['y'])),b
        out.append(rings(g))
        for j in sorted(tree.query(g)):
            if j<=i:continue
            shared=g.boundary.intersection(units[j].boundary)
            if shared.length>0:edges.append([i,int(j),''.join(path(line.coords)for line in geo.get_parts(geo.line_merge(shared)))])
    return out,edges

def projection(m,c,events):
    centres=m['centres'];basins=m['basins'];cells=m['cells'];n=len(basins)
    keys=[z[0]for z in centres]; main=[next(i for i,b in enumerate(basins)if b['r']==r)for r in range(len(keys))]
    assert len(set(keys))==len(c['acteurs'])==len(c['couleurs'])==len(centres)
    names={**{z[3]:z[0]for z in centres},**c['alias'],c['vivante']:c['ruine']}
    assert m['config']['livingName']==c['vivante'] and m['config']['foundation'][1]==c['fondation']
    assert m['config']['wars'][0][0]==c['chute'] and m['config']['wars'][1][:2]==[c['eres'][3][0],0] and m['config']['end']==c['eres'][-1][0]
    c['types'].update(m['config']['titles'])
    byname={b['name']:i for i,b in enumerate(basins)}
    def basin(label):return main[keys.index(names[label])] if label in names else byname[label]
    ids={e['id']for e in events};assert len(ids)==len(events) and all(x in ids for _,seq in c['cycles'].values()for x in seq)
    assert c['entree'] in ids and set(c['lecture'])<=ids
    assert all(e['annee']<=k['annee']for e,k in zip(events,events[1:]))
    assert sorted(e['archive']for e in events if e['source']=='atlas')==list(range(len(load(REC/'archives-atlas.json'))))
    pages={x['url']for x in load(DATA/'pages.json')if x['generated_by']=='data'}
    for slug in [*c['pages'].values(),*c['bestiary']]:
        if not all(x.isalnum() or x=='-' for x in slug):raise ValueError(slug)
        assert slug+'.html' in pages and (ROOT/'wiki/assets/illus'/(slug+'.webp')).is_file(),slug
    public=[]
    for e in events:
        a=basin(e['lieu']);b=basin(e['vers']) if e.get('vers') else None
        if e['source'] in ('chronique','nouvelle'):
            assert e.get('repere') and e.get('provenance') and not e.get('cause')
        elif e['source']!='atlas':
            if not e['cause'] or not e['provenance'] or not e.get('consequence') or not any(ch.isdigit() for ch in str(e['cause'])):raise ValueError(e['id'])
        event={k:e[k]for k in ['id','annee','titre','texte','ere','type','lieu','vers','source','repere','ancre','cause','consequence','archive'] if k in e}
        event.update(a=a,b=b,acteur=e.get('acteur')or c['acteurs'][basins[a]['r']]);public.append(event)
    world=load(DATA/'simulation/world.json');creatures=[]
    for z,slug in zip(world['creatures'],c['bestiary'],strict=True):
        for zone in z['regions']:
            r=keys.index(c['faune'].get(zone,zone));creatures.append([main[r],z['nom'].replace(' geant',' géant'),slug])
    scars=[dict(name=s['name'],year=s['year'],b=s['b'],power=s['power'],story=s['story'],x=cells[s['cell']]['x'],y=cells[s['cell']]['y'])for s in m['scars']]
    deps=[[cells[d['cell']]['b'],cells[d['cell']]['x'],cells[d['cell']]['y'],d['kind'],d['start'],d['access']]for d in m['deposits']]
    bounds,edges=contours(m);frames=m['runs']['temoin']['frames'];years=[f['year'] for f in frames]
    assert years==sorted(set(years)) and {0,c['chute'],*map(lambda x:x[0],c['eres'])}<=set(years)
    assert all(f['p'][main[keys.index(c['ruine'])]]==0 for f in frames if f['year']>=c['chute'])
    assert all(0<=a<n and 0<=b<n for a,b,*_ in m['routes'])
    assert c['eres']==m['config']['eras']
    c['habitat']=m['config']['distributedHousing']
    water=m['config']['water']
    for s in scars:
        if s['name']==water['scar']:s.update(repair=water['repair'],restored=water['restored'])
    rows=[];found=[None]*n
    for k,f in enumerate(frames):
        for field in ['p','wealth','urban','stored','cap','owners','ore']:
            if len(f[field])!=n:raise ValueError(field)
        assert sum(f['p'])==f['pop'] and all(-1<=r<len(keys)for r in f['owners'])
        for i,v in enumerate(f['p']):
            if found[i] is None and v>0:found[i]=years[k]
        for i,j,v in f['trade']+f['flows']:assert 0<=i<n and 0<=j<n and v>0
        # Ne sauter aucun pas : un flux est le total depuis le relevé précédent.
        row={t:f[t]for t in ('year','p','pop','cap','urban','city','owners','stored','ore','flows','trade','refugees','sea')}
        row['water']=f['water']
        row['gains']={str(i):[f['born'][i],f['deaths'][i]] for i in range(n) if f['born'][i] or f['deaths'][i]}
        row['chocs']={str(i):[f['haz'].get(str(i),''),f['hunger'][i],f['famine'][i],f['plague'][i]] for i in range(n) if f['hunger'][i] or f['plague'][i] or str(i) in f['haz']}
        row['wealth']=[round(x,1) for x in f['wealth']];row['tech']={t:[round(v*100)for v in vs]for t,vs in f['tech'].items()}
        for field in ['flows','trade']:row[field]=sorted(row[field],key=lambda z:-z[2])
        rows.append(row)
    return dict(c=c,centres=centres,main=main,basins=basins,found=found,frames=rows,events=public,scars=scars,creatures=creatures,deposits=deps,routes=m['routes'],shapes=bounds,edges=edges,archive=load(REC/'archives-atlas.json'))

def chapitre(d,body):
    c=d['c'];year=0;regions=[z[0] for z in d['centres']];src,dst=[regions.index(c[k]) for k in ('exil','port')];bs=d['basins'];f=next(x for x in d['frames']if x['year']==year)
    entrees=sum(v for i,j,v in f['flows'] if bs[i]['r']==src and bs[j]['r']==dst)
    imm=sum(v for i,j,v in f['flows'] if bs[i]['r']!=dst and bs[j]['r']==dst)
    pop=sum(n for i,n in enumerate(f['p']) if bs[i]['r']==dst)
    assert 0<entrees<=imm, 'Trajet de la diaspora absent ou mal raccordé'
    legs={tuple(sorted(d['routes'][k][:2])) for k in f['sea']}
    maritime=sum(n for i,j,n,route in f['refugees'] if tuple(sorted(route[-2:])) in legs)
    assert 0<maritime<entrees and len({path[-2] for *_,path in f['refugees']})==2
    return (SITE/'chapitre.html').read_text().replace('@@BODY@@',markdown(body)).replace('@@TITLE@@',escape(c['chapitre'])).replace('@@LIEU@@',escape(c['lieu'])).replace('@@SEA@@',fmt(maritime)).replace('@@POP@@',fmt(pop)).replace('@@MIG@@',fmt(entrees)).replace('@@MIN@@',str(math.ceil(len(body.split())/220)))

def edition(emit,wrap,pages,search,logo):
    c=load(REC/'lecture.json');m=load(ROOT/'edition/terres/run.json');events=load(REC/'evenements.json')
    # L’URL des scripts change aussi en cas de correction de l’interface seule.
    d=projection(m,c,events);text=compact(d)
    rev=hashlib.sha256(text.encode()+(SITE/'atlas-vivant.js').read_bytes()+(SITE/'atlas-vivant.css').read_bytes()).hexdigest()[:12]
    def put(f,s):emit(f,s,None,None)
    put('etat-atlas.json',text)
    for name in ['lecture.css','atlas-vivant.css','atlas-vivant.js']:put(name,(SITE/name).read_text())
    path='chapitre-i.html';body=(REC/'chapitre-i.md').read_text();put(path,wrap(c['chapitre'],pages,path,chapitre(d,body)))
    search.append([c['chapitre'],path,'Nouvelles','nouvelles chapitre i '+body[:2000]])
    path='atlas-vivant.html';put(path,(SITE/'atlas.html').read_text().replace('@@LOGO@@',logo).replace('@@TITLE@@',escape(c['titre'])).replace('@@REV@@',rev))
    search.append(['Atlas vivant · '+c['titre'],path,'Carte et frise','carte du monde frise interactive atlas des âges simulation terres cartographie '+ ' '.join(z[3] for z in d['centres'])])
