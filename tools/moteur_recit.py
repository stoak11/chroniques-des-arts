"""Détecteur de seuils privés. Les diagnostics ne sont ni une chronique ni des votes."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def candidates(m):
    c, bs = m['config'], m['basins']
    frames = m['runs']['temoin']['frames']
    rules = c['thresholds']
    seen = {frames[0]['year']:frames[0]}
    founded = {i for i,v in enumerate(frames[0]['city']) if v>=c['town']}
    trade_prev, surplus, rising = {}, defaultdict(int), set()
    proposals = []
    for old,f in zip(frames,frames[1:]):
        y = f['year']
        seen[y] = f
        ago = seen.get(y-rules['generation'])
        exchange = Counter()
        traffic = {}
        for i,j,v in f['trade']:
            exchange[i] += v
            exchange[j] += v
            traffic[i,j] = v

        def add(kind,i,metric,level,outcome,value,weight,detail='',dest=None):
            r = bs[i]['r']
            def name(b):
                a = bs[b]
                return a['before'] if y < a.get('until',y) else a['name']
            title = ' · '.join(filter(None,[c['titles'][kind],detail,name(i)]))
            code = json.dumps([kind,y,bs[i]['name'],detail,dest],ensure_ascii=False)
            proposals.append(dict(id='tr-'+sha256(code.encode()).hexdigest()[:16],annee=y,
                ere=next(label for start,label in reversed(c['eras']) if start <= y),
                bassin=i,region=r,lieu=name(i),acteur=m['centres'][r][4],type=kind,titre=title,
                cause=f'{metric} : {level}', consequence=f'{outcome} : {value}',
                mesure=[metric,level],effet=[outcome,value],poids=round(weight,5),
                vers=name(dest) if dest is not None else None,destination=dest,detail=detail))
            if detail == 'accueil':
                proposals[-1].update(origine=name(dest),vers=name(i),source=dest,destination=i)

        for q,i,before,after,rate in f['low']:
            add('epuisement',i,'réserve < 10 ans ; stock initial, final, débit/an',[before,after,rate],
                'années restantes',round(after/rate,3),rate,str(q)+' · '+m['deposits'][q]['kind'])
        for i,key,a,b in f['entries']:
            if a < .3 <= b:
                add('art',i,'implantation ≥ 0,30',[a,b],'population du bassin',f['p'][i],b-a,key)
        for i,a,b in f['signs']:
            if a < rules['evidence'] <= b and f['levies'][i]:
                add('infiltration',i,'indice de traces ≥ '+str(rules['evidence']),[a,b],
                    'prélèvement local',f['levies'][i],f['levies'][i])
        for i,years,roll,risk,rule in f['successions']:
            if years and roll < risk:
                add('succession',i,'tirage de décès < risque',[roll,risk],'mandat clos (ans)',years,years,rule)
        for i,a,b,count,ore in f['fronts']:
            if a != b and min(a,b)>=0 and (count>=5 or ore>0):
                add('front',i,'passages ≥ 5 ou accès minéral > 0',[count,ore],'détenteurs avant/après',[a,b],count+10*ore)
        for s in m['scars']:
            i = s['b']
            if y == s['year'] and s['power'] != 1:
                add('balafre',i,'facteur local ≠ 1',s['power'],'capacité avant/après',
                    [old['cap'][i],f['cap'][i]],abs(s['power']-1),s['name'])
            if s['name']==c['water']['scar'] and old['water']['salty'] and not f['water']['salty']:
                add('balafre',i,'salinité (1 → 0) ; eau ascendante (1 → 1)',[1,0,1,1],
                    'part de capacité retrouvée', round(f['water']['factor']-old['water']['factor'],5),1,s['name']+' · réparation')
        for i,j in traffic:
            a,b = trade_prev.get((i,j),0), traffic[i,j]
            if a >= rules['market'] and b >= 1.5*a:
                add('commerce',i,'rations sur la route ≥ ×1,50',[a,b],'gain (rations)',b-a,b-a, dest=j)
        for h in set(f['sea'])-set(old['sea']):
            i,j = m['routes'][h][:2]
            add('commerce',i,'liaison praticable (0 → 1)',h,'volume observé',traffic.get((i,j),0)+traffic.get((j,i),0),1,dest=j)
        trade_prev = traffic
        for i,basin in enumerate(bs):
            if not f['p'][i]:
                continue
            if ago and ago['potential'][i]:
                a,b = ago['potential'][i],f['potential'][i]
                if b >= 1.15*a:
                    if i not in rising:
                        add('agriculture',i,'rendement structurel ≥ +15 % / génération',[a,b],'rations supplémentaires',b-a,b/a)
                    rising.add(i)
                else:
                    rising.discard(i)
            for k,series in f['tech'].items():
                a,b = old['tech'][k][i],series[i]
                for level in (.2,.5,.85):
                    if a < level <= b:
                        add('technique',i,'adoption ≥ '+str(level),[a,b],'points gagnés',round(100*(b-a),4),b-a,k)
            a,b = old['city'][i],f['city'][i]
            if i not in founded and a < c['town'] <= b and basin['name'] != m['centres'][basin['r']][3]:
                founded.add(i)
                add('fondation',i,'bourg ≥ '+str(c['town']),[a,b],'habitants supplémentaires',b-a,b)
            if f['cap'][i] and f['p'][i] > f['cap'][i]*1.1 and f['famine'][i] and (str(i) in f['haz'] or f['war']):
                add('famine',i,'population > 1,1 × récolte',[f['p'][i],f['cap'][i]],'décès de faim',f['famine'][i],f['famine'][i])
            density = old['urban'][i]/basin['size']
            ratio = exchange[i]/max(1,old['p'][i])
            if density >= rules['density'] and ratio >= rules['exchange'] and f['plague'][i]:
                add('epidemie',i,'densité, échanges/tête ≥ '+str([rules['density'],rules['exchange']]),
                    [round(density,4),round(ratio,6)],'décès épidémiques',f['plague'][i],f['plague'][i])
            # Surplus au lieu d'accueil pendant toute la décennie observée.
            if min(v['cap'][i]-1.1*v['p'][i] for v in (old,f))>0:
                surplus[i] += y-old['year']
            else:
                surplus[i] = 0
        for i,j,v in f['flows']:
            if surplus[j]>=10 and v >= rules['market']:
                add('migration',j,'excédent > 10 % ; années, capacité, population',
                    [surplus[j],f['cap'][j],f['p'][j]],'arrivées',v,v,'accueil',i)
        # L'exil imposé est distinct de l'appel par capacité : seulement à
        # la disparition mesurée du détenteur, et pour les transferts réels.
        for i,j,v,line in f['refugees']:
            if (bs[i]['name'] == m['centres'][bs[i]['r']][3] and
                    old['owners'][i] == bs[i]['r'] and old['owners'][i] != f['owners'][i]):
                total = sum(a[2] for a in f['refugees'] if a[1]==j)
                add('migration',i,'perte du siège ; détenteurs avant/après',[old['owners'][i],f['owners'][i]],
                    'départs régionaux vers la destination',total,total,'exil',j)
    return proposals


def select(m, digest):
    provenance = dict(moteur='cycles', version=m['config']['version'], graine=m['config']['seed'],
                      scenario=m['config']['scenario'],run=digest,detecteur=sha256(Path(__file__).read_bytes()).hexdigest()[:16])
    grouped = defaultdict(list)
    for e in candidates(m):
        grouped[e['type'],e['region']].append(e)
    by_kind = defaultdict(list)
    for (kind,r),events in grouped.items():
        ordered = sorted(events,key=lambda e:(e['annee'],-e['poids'],e['id']))
        if kind in ('famine','epidemie','front'):
            chain = []
            for e in ordered:
                if chain and e['annee']-chain[-1]['annee']>10:
                    by_kind[kind].append(cycle(chain))
                    chain = []
                chain.append(e)
            by_kind[kind].append(cycle(chain))
        else:
            by_kind[kind].extend(ordered)
    pool = []
    for kind,events in by_kind.items():
        chosen = []
        for e in sorted(events,key=lambda e:(-e['poids'],e['id'])):
            if any(a['region']==e['region'] and abs(e['annee']-a['annee'])<40 for a in chosen):
                continue
            chosen.append(e)
            if len(chosen)>=12:  # présélection privée, à découper en lots
                break
        pool.extend(chosen)
    while pool:
        kind,n = Counter(e['type'] for e in pool).most_common(1)[0]
        if n*4 <= len(pool):
            break
        pool.remove(min((e for e in pool if e['type']==kind),key=lambda e:e['poids']))
    for e in pool:
        e['provenance'] = provenance
        if not e['cause'] or not any(c.isdigit() for c in e['cause']):
            raise ValueError(e)
    return sorted(pool,key=lambda e:(e['annee'],e['id']))


def cycle(chain):
    if len(chain)==1:
        return chain[0]
    keys = ('annee','bassin','lieu','mesure','effet','cause','consequence')
    return dict(chain[0],cycle=True,phases=[{k:e[k] for k in keys} for e in chain],
                poids=max(e['poids'] for e in chain))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--scenario',choices=['canon'],required=True)
    args = parser.parse_args()
    data = (ROOT/'edition/terres/run.json').read_bytes()
    model = json.loads(data)
    if model['config']['scenario'] != args.scenario:
        raise ValueError('Scénario incompatible')
    props = select(model,sha256(data).hexdigest())
    (ROOT/'data/recit/propositions.json').write_text(json.dumps(props,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(len(props), Counter(e['type'] for e in props), 'cycles',sum('phases' in e for e in props))
