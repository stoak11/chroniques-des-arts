"""Calcul privé. Stocks entiers ; taux annualisés ; état en fin d'intervalle.
Une mauvaise récolte frappe une campagne, pas les dix années du pas.
"""
from collections import deque
from hashlib import sha256
from pathlib import Path
import json
import math
import random

from terres import C, D, W, ground, harvest, read


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def path(adj, start, target):
    queue = deque([[start]])
    seen = {start}
    while queue:
        line = queue.popleft()
        if line[-1] == target:
            return line
        for j, k in adj[line[-1]]:
            if j not in seen and k > 0:
                seen.add(j)
                queue.append(line + [j])
    return []


def build(without=None, exile=True):
    m = ground()
    c = read(D/'canon.json')
    c.update(seed=C['seed'], scenarios={'temoin': C['scenarios']['temoin']},
             version=sha256(Path(__file__).read_bytes()).hexdigest()[:16])
    m['config'] = c
    bs, z = m['basins'], m['centres']
    n = len(bs)
    I = range(n)
    region = [b['r'] for b in bs]
    ids = [v[0] for v in z]
    seats = [region.index(r) for r in range(len(z))]
    for key,year in c.get('foundingYears',{}).items():
        z[ids.index(key)][5]=year
    loc={b['name']:i for i,b in enumerate(bs)}
    campaigns=[(lo,hi,ids.index(k),damage,[loc[label] for label in names]) for lo,hi,k,damage,names in c.get('campaigns',[])]
    restored={}
    site = dict(zip(ids, seats))
    ruin = seats[m['ruin']]
    fall, peace = c['wars'][0][:2]
    war, defeat = c['wars'][1][:2]
    src, dst = [ids.index(c['defeat'][k]) for k in ('from','to')]
    assert z[ids.index(c['foundation'][0])][5] == c['foundation'][1]
    m['basins'][ruin].update(before=c['livingName'], until=fall)
    for s, y in zip(m['scars'], c['scarYears'], strict=True):
        s.update(year=y)
    water=c['water']
    scar,=[s for s in m['scars'] if s['name']==water['scar']]
    assert abs(scar['power']+water['loss']-1)<1e-9
    distributed={ids.index(k) for k in c['distributedHousing']}
    arts = c['arts']
    if without is not None and without not in arts:
        raise ValueError(without)
    rules = {ids.index(k): v for k, v in c['succession'].items()}
    regimes = {v['id']: v for v in W['regions']}
    geo = [regimes[C['heritage'].get(k, k)]['geologie'] for k in ids]
    soil = [0.] * n
    base = [0.] * n
    size = [v['size'] for v in bs]
    for a in m['cells']:
        i = a['b']
        base[i] += harvest(c['yield'], a['f'], a['w'], 1 + .27*a['t'])
        soil[i] += a['f']/size[i]
    mineral = [0.] * n
    mines = []
    for q, d in enumerate(m['deposits']):
        if d['stock'] is not None:
            i = m['cells'][d['cell']]['b']
            mines.append((q, i, d))
            mineral[i] += d['access']/size[i]
    endowment = []
    for i, b in enumerate(bs):
        g = geo[region[i]]
        rich = sum(a['abondance']*a['accessibilite'] for a in g['mineraux'])
        b.update(fertility=soil[i], minerals=mineral[i], capacity=round(base[i]))
        # Sous-sol régional + affleurements locaux, distincts de la production effective.
        endowment.append(.53*(g['fertilite']+rich) + 1.32*soil[i] + min(.18, 1.45*mineral[i]))
    rng = random.Random(c['seed'])
    political = random.Random(c['seed']+1)
    techniques = c['techniques']
    tech = {key: [0.]*n for key in techniques}
    first = {key: [None]*n for key in techniques}
    p = [size[i]*c['initialPopulationPerCell'] for i in I]
    for k in C['origins']:
        p[site[k]] += c['originSettlers']
    stock = [0]*n
    mutual = read(D/'ouest.json')
    hub = seats[m['hub']]
    partners = {site[k]: [] for k in mutual['partenaires']}
    council = None
    reserve = 0
    remaining = [d['stock'] for d in m['deposits']]
    fertility = [1.]*n
    urban = [0]*n
    owners = [-1]*n
    tenures = [0]*len(z)
    trace = [0.]*n
    famine_budget = [0]*n
    starving = [False]*n
    frames = []
    start = c['eras'][0][0]
    years = sorted(set(range(start, war, 10)) | set(range(war, c['end']+1)) |
                   set(c['scarYears']) | {v[1] for v in arts.values()})
    local = {key: [0.]*n for key in arts}
    active_scars = [1.]*n
    after = [[] for _ in I]
    for y in years:
        dt = y-frames[-1]['year'] if frames else 0
        power = next((a for lo, hi, a in c['wars'] if lo <= y <= hi), 0)
        combat = sum(max(0, min(y,hi)-max(y-dt,lo-1)) for lo,hi,_ in c['wars'])
        closed = {ruin} if y >= fall else set()
        for s in m['scars']:
            if y == s['year'] and without != 'event':
                active_scars[s['b']] *= s['power']
        # L'eau montait déjà. La blessure change la salinité ; les centrales
        # limitent la perte sans réparer la source. Fin au repère du livre III.
        salty = without != 'event' and scar['year'] <= y < water['repair']
        adapted = 1-math.exp(-(y-scar['year'])/water['adaptation']) if salty else 0.
        water_factor = scar['power']+water['loss']*water['recovery']*adapted if salty else 1.
        active_scars[scar['b']] = water_factor
        # Avant la diffusion, seules les liaisons pratiquées transmettent.
        roads, adj, sea = [], [[] for _ in I], []
        for h, (i,j,k,is_sea) in enumerate(m['routes']):
            if i in closed or j in closed:
                continue
            if is_sea:
                sail = tech[c['navigation']]
                if max(sail[i], sail[j]) < c['seaThreshold']:
                    continue
                sea.append(h)
            k *= 1 + .25*max(local['forecast'][i],local['forecast'][j])
            k *= 1 + (2 if not is_sea and k < .9 else .12)*min(local['tools'][i],local['tools'][j])
            adj[i].append((j,k))
            adj[j].append((i,k))
            roads.append((i,j,k))
        entries = []
        for key, (art,birth,home) in arts.items():
            origin = site[home]
            if y < birth or key == without or key == 'event':
                continue
            old = local[key]
            new = old.copy()
            for i in I:
                if i in closed:
                    new[i] = 0.
                    continue
                contact = max((old[j]*min(1,k) for j,k in adj[i]), default=0.)
                target = 1. if i == origin else contact*(.94 if region[i] == region[origin] else .46)
                new[i] += (target-old[i])*(1-math.exp(-dt/42))
                if old[i] < .3 <= new[i]:
                    entries.append([i,art, round(old[i],6),round(new[i],6)])
            local[key] = new
        relief, tools, craft, forecast, renew, herd, levy = (local[k] for k in
            ('relief','tools','craft','forecast','soil','herd','levy'))
        for key, (birth,home,rate,gain) in techniques.items():
            origin = site[home]
            if y < birth:
                continue
            old = tech[key]
            new = old.copy()
            for i in I:
                if i in closed:
                    new[i] = 0.
                    continue
                contact = max((old[j]*min(1,k) for j,k in adj[i] if old[j] >= .05), default=0.)
                a = max(old[i], .025 if i == origin else 0.)
                if not a and not contact:
                    continue
                speed = rate*(1+.3*forecast[i]+.08*tools[i])
                new[i] = a + (1-a)*(1-math.exp(-dt*speed*(a+.09*contact)))
                if first[key][i] is None:
                    first[key][i] = y
            tech[key] = new
        mastery = [sum(t[i] for t in tech.values())/len(tech) for i in I]
        ore = [0]*n
        low = []
        for q,i,d in mines:
            if i in closed or y < d['start'] or not remaining[q]:
                continue
            rate = int(p[i]*d['access']*.00006*(1+tech[c['metallurgy']][i]+craft[i]))
            taken = min(remaining[q],rate*dt)
            if rate and remaining[q] >= rate*10 > remaining[q]-taken:
                low.append([q,i,remaining[q],remaining[q]-taken,rate])
            remaining[q] -= taken
            ore[i] += taken
        # Les sièges datés sont des graines, non des frontières. Les voisins
        # projettent une influence par les passages, avec inertie du détenteur.
        prior = owners
        owners = prior.copy()
        contention, successions = [], []
        for i in I:
            r = region[i]
            if i in closed or (y == defeat and prior[i] == src):
                owners[i] = -1
                continue
            if i == seats[r] and y >= z[r][5] and not (r == src and y >= defeat):
                owners[i] = r
                continue
            scores = {}
            for j,k in adj[i]:
                a = prior[j]
                if a < 0 or (a == src and y >= defeat) or (a == m['ruin'] and y >= fall):
                    continue
                # Avant les États, le rayonnement d'un siège reste local.
                if y < fall and r != a:
                    continue
                score = k*(1+urban[j]/(p[j]+1))*(p[j]/size[j])**.34
                score /= 1+math.dist((bs[i]['x'],bs[i]['y']),z[a][1:3])/130
                score *= (1.34 if r == a else 1)*(1.15 if a == prior[i] else 1)
                scores[a] = max(scores.get(a,0),score)
            if scores:
                a = max(scores,key=scores.get)
                if prior[i] >= 0 and a != prior[i] and not (prior[i] == m['ruin'] and y >= fall) and (mineral[i] or len(adj[i]) >= 5):
                    contention.append([i,prior[i],a,len(adj[i]),round(mineral[i],5)])
                owners[i] = a
            elif prior[i] == m['ruin'] and y >= fall:
                owners[i] = -1
        # Les campagnes imposent le contrôle, pas les populations ni les flux.
        local_loss={}
        for lo,hi,who,intensity,area in campaigns:
            if lo <= y < hi:
                for i in area:
                    assert i not in local_loss and i not in closed
                    local_loss[i]=intensity
                    owners[i]=who
            elif hi==y and who==src:
                area=[i for i in area if region[i]!=src]
                for i in area:
                    owners[i]=region[i]
                    restored[i]=region[i]
        if war<=y<=defeat:
            for i,a in restored.items():owners[i]=a
            for i in I:
                if i not in local_loss and region[i]!=src and owners[i]==src: owners[i]=region[i]
        contention=[[i,prior[i],owners[i],len(adj[i]),round(mineral[i],5)] for i in I if prior[i]>=0 and owners[i]>=0 and prior[i]!=owners[i] and (mineral[i] or len(adj[i])>=5)]
        for r,rule in rules.items():
            roll = political.random()
            if prior[seats[r]] == r == owners[seats[r]]:
                tenures[r] += dt
                risk = 1-math.exp(-dt*(.011+.0006*tenures[r]))
                if roll < risk:
                    successions.append([seats[r],tenures[r],roll,risk,rule])
                    tenures[r] = 0
        potential, cap, hazards, warloss = [], [], {}, []
        for i in I:
            roll = rng.random()
            risks = m['risks'][region[i]]
            kind = None
            for label, risk, severity in [('sécheresse','secheresse',.33), ('crue','inondation',.52),
                                          ('séisme','seisme',.7), ('éruption','eruption',.12)]:
                roll -= risks[risk]*dt*.006
                if roll < 0:
                    kind = label
                    break
            if y == C['eruption'] and region[i] == m['vol']:
                kind, severity = 'éruption', .09
            stress = after[i].pop(0) if after[i] else 1.
            if kind and i not in closed:
                hazards[i] = kind
                stress *= severity
                after[i] = C['after'][kind].copy()
            fertility[i] += (1+.16*renew[i]-fertility[i])*(1-math.exp(-dt/360))
            factor = c['initialYield'] + sum(tech[k][i]*v[3] for k,v in techniques.items())
            natural = base[i]*factor*fertility[i]*(1+.16*relief[i]+.09*herd[i])
            frontier = any(owners[j] != owners[i] and owners[j] >= 0 for j,k in adj[i])
            damage = power*(1 if frontier or region[i] == src else .25)
            damage=max(damage,local_loss.get(i,0))
            warloss.append(damage)
            potential.append(int(natural) if i not in closed else 0)
            cap.append(int(potential[i]*active_scars[i]*(stress+(1-stress)*.42*relief[i])*(1-damage)))
        # Bilan en rations. Pas long : campagnes ordinaires, puis la dernière
        # campagne (aléa). Les stocks intermédiaires sont consommés en premier.
        harvests = [cap[i]+int(potential[i]*active_scars[i]*(dt-1-warloss[i]*max(0,combat-1))) if dt else 0 for i in I]
        loss = [int(stock[i]*(.17-.07*forecast[i])) for i in I]
        available = [stock[i]+cap[i]-loss[i] if dt else 0 for i in I]
        trade, market = [], [0]*n
        for i,j,k in roads:
            if available[i] < p[i]:
                i,j = j,i
            send = min(available[i]-p[i], p[j]-available[j], int(24000*k))
            if send > 0:
                available[i] -= send
                available[j] += send
                market[i] += send
                market[j] += send
                trade.append([i,j,send])
        # Caisse distincte du grain domestique. Au moins trois échanges
        # espacés sur la durée minimale ; un contact isolé ne suffit pas.
        regular = []
        for j, history in partners.items():
            if owners[hub] != m['hub'] or owners[j] != region[j]:
                continue
            if any({a,b} == {hub,j} for a,b,v in trade if v >= C['pacte']['grain']):
                history.append(y)
            while history and y-history[0] > 4*mutual['anciennete']:
                history.pop(0)
            if len(history)>=3 and history[-1]-history[0]>=mutual['anciennete']:
                regular.append(j)
        if regular and council is None:
            council = y
        prior_reserve = reserve
        spoiled = int(reserve*(1-(1-mutual['pertes'])**(dt/10)))
        reserve -= spoiled
        aid = min(reserve,max(0,p[hub]-available[hub]))
        reserve -= aid
        available[hub] += aid
        contributions = []
        if not aid:
            for j in regular:
                gift = min(max(0,int(p[hub]*mutual['plafond'])-reserve),
                           int(max(0,available[j]-p[j])*mutual['cotisation']*dt/10))
                if gift:
                    available[j] -= gift
                    reserve += gift
                    contributions.append([j,gift])
        common = dict(avant=prior_reserve,verse=sum(v for j,v in contributions),
                      reste=reserve,livre=aid,perte=spoiled)
        eaten, stored, hunger = [], [], []
        for i in I:
            prior_food = harvests[i] - (cap[i] if dt else 0)
            used = min(prior_food, p[i]*max(0,dt-1)) + min(p[i],available[i])
            eaten.append(used)
            left = prior_food+available[i]-used
            stay = min(int(.13*cap[i]),max(0,available[i]-p[i]))
            stored.append(stay)
            loss[i] += left-stay
            hunger.append(max(0,p[i]-available[i]) if dt and i not in closed else 0)
        bilan = dict(avant=sum(stock)+prior_reserve, verse=sum(harvests), reste=sum(stored)+reserve,
                     livre=sum(eaten), perte=sum(loss)+spoiled)
        if bilan['avant']+bilan['verse'] != bilan['reste']+bilan['livre']+bilan['perte']:
            raise ArithmeticError(y)
        stock = stored
        born, deaths, famine, plague, signs = [], [], [], [], []
        for i in I:
            risk = rng.random()
            density = urban[i]/size[i]
            intensity = market[i]/max(p[i],1)
            infected = (density >= c['thresholds']['density'] and intensity >= c['thresholds']['exchange']
                        and risk < .007*dt)
            sick = int(p[i]*.032) if infected else 0
            plague.append(sick)
            if not starving[i]:
                famine_budget[i] = int(.08*p[i])
            starving[i] = bool(hunger[i])
            famine.append(min(famine_budget[i],int(.079*hunger[i])))
            famine_budget[i] -= famine[i]
            deaths.append(sick+famine[i]+int(p[i]*(dt*(.00024*craft[i]+.00006*herd[i])+.006*combat*warloss[i])))
            room = max(0,1-(p[i]/max(1,1.04*potential[i]*active_scars[i]))**3)
            born.append(int(p[i]*dt*c['growth']*room))
            before = trace[i]
            if y > peace and region[i] != src:
                trace[i] += dt*levy[i]*(.002+min(.1,intensity))
            if before < c['thresholds']['evidence'] <= trace[i]:
                signs.append([i,round(before,6),round(trace[i],6)])
        alive = [p[i]+born[i]-deaths[i] for i in I]
        flows, refugees, net = [], [], [0]*n

        def move(i,j,count):
            flows.append([i,j,count])
            net[i] -= count
            net[j] += count

        for i in I:
            if not dt or not alive[i]:
                continue
            if i in closed:
                neighbors = [j if i == a else a for a,j,k,water in m['routes'] if i in (a,j) and not water]
                if not neighbors:
                    raise ValueError('Évacuation sans issue')
                move(i,max(neighbors,key=lambda j: cap[j]-p[j]),alive[i])
                continue
            free = alive[i]
            if exile and war <= y <= defeat and region[i] == src:
                fraction = c['defeat']['final' if y == defeat else 'rate']
                amount = int(free*fraction)
                route = path(adj,i,seats[dst])
                if route and amount:
                    move(i,seats[dst],amount)
                    refugees.append([i,seats[dst],amount,route])
                    free -= amount
            due = min(free,int(.19*hunger[i]+free*dt*.0011*(1+.6*herd[i])))
            options = [(k*(cap[j]-p[j]-net[j])/max(1,cap[j]),j) for j,k in adj[i]]
            if due and options:
                score,j = max(options)
                if score > .04 and (hunger[i] or score > (cap[i]-p[i])/max(1,cap[i])+.08):
                    move(i,j,min(due,cap[j]-p[j]-net[j]))
        p = [alive[i]+net[i] for i in I]
        if sum(net) or min(p) < 0:
            raise ArithmeticError(y)
        wealth, urban, city, levies = [], [], [], []
        for i in I:
            trade_share = min(.20,market[i]/max(1,p[i]))
            mining = min(1,ore[i]*5000/max(1,p[i]*dt))
            product = (440+175*endowment[i])*(1+.66*mastery[i])
            product *= 1+.055*tools[i]+.07*craft[i]+.038*mining+.18*trade_share-.19*warloss[i]
            tax = int(product*p[i]*.065*levy[i])
            levies.append(tax)
            wealth.append(round(product-tax/max(1,p[i]),2) if p[i] else 0)
            seat = i == seats[region[i]] and owners[i] == region[i]
            shares=c['townShare']
            share=shares['start']+mastery[i]*(shares['technique']+shares['seat']*seat+shares['mining']*mining+shares['trade']*trade_share+shares['craft']*craft[i])
            # La concentration en bourgs n'est pas une catégorie de l'habitat
            # forestier. Pas de coefficient ajouté à la mobilité des habitants.
            urban.append(0 if region[i] in distributed else int(p[i]*share))
            city.append(int(urban[i]*(.79 if seat else .42)))
        frames.append(dict(year=y,pop=sum(p),p=p,cap=cap,potential=potential,stored=stock,ore=ore,
                           wealth=wealth,urban=urban,city=city,owners=owners,flows=flows,trade=trade,
                           tech={k:[round(a,5) for a in v] for k,v in tech.items()},
                           born=born,deaths=deaths,net=net,famine=famine,hunger=hunger,plague=plague,haz=hazards,
                           harvest=harvests,consumed=eaten,loss=loss,balance=bilan,grenier=common,
                           contributions=contributions,levies=levies,network=sum(levies),
                           water=dict(b=scar['b'],salty=salty,upward=True,factor=round(water_factor,5),plants=round(adapted,5)), 
                           sea=sea,low=low,entries=entries,signs=signs,successions=successions,
                           fronts=contention,war=power,refugees=refugees))
    m['runs'] = {'temoin':dict(frames=frames, first=first,remaining=remaining,conseil=council)}
    return m
