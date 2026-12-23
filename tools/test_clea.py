"""Recette privée indépendante : lire les deux sorties, ne jamais les remplacer."""
import json
import math
import unittest
from collections import Counter
from pathlib import Path
from statistics import correlation

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT/'edition/terres/run.json'
PROPS = ROOT/'data/recit/propositions.json'


def ranks(xs):
    return [sum(a < b for a in xs) + .5*xs.count(b) for b in xs]


class Recette(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = json.loads(RUN.read_bytes())
        cls.frames = cls.m['runs']['temoin']['frames']
        cls.f = {v['year']: v for v in cls.frames}
        cls.bs = cls.m['basins']
        cls.I = range(len(cls.bs))
        cls.r = [b['r'] for b in cls.bs]
        cls.cfg = cls.m['config']

    def test_contrat(self):
        self.assertEqual(set(self.m['runs']), {'temoin'})
        self.assertEqual((min(self.f), max(self.f)), (-6000, 120))
        self.assertTrue(set(range(-6000, 1, 10)) | set(range(-15, 121)) <= self.f.keys())
        self.assertEqual(list(self.f), sorted(x['year'] for x in self.frames))
        d = self.r.index(self.m['ruin'])
        self.assertGreater(self.f[-5010]['p'][d], 0)
        for s in self.m['scars']:
            self.assertIn(s['year'], self.f)
        for y, f in self.f.items():
            self.assertEqual(f['pop'], sum(f['p']))
            if y >= -5000:
                self.assertEqual((f['p'][d], f['owners'][d]), (0, -1))
            for k in 'p cap stored ore urban wealth owners'.split():
                self.assertEqual(len(f[k]), len(self.bs))
                self.assertTrue(all(math.isfinite(x) and x >= -(k == 'owners') for x in f[k]))
            self.assertTrue(all(-1 <= r < len(self.m['centres']) for r in f['owners']))
            self.assertTrue(f['tech'])
            for v in f['tech'].values():
                self.assertEqual(len(v), len(self.bs))
                self.assertTrue(all(0 <= a <= 1 for a in v))
            for i,j,n in f['trade'] + f['flows']:
                self.assertTrue(i in self.I and j in self.I and i != j and n > 0)


    def test_eau_et_habitat(self):
        w=self.cfg['water']; scar,=[s for s in self.m['scars'] if s['name']==w['scar']]; b=scar['b'];y=scar['year']
        self.assertFalse(self.f[y-10]['water']['salty'])
        self.assertLess(self.f[y]['cap'][b],self.f[y-10]['cap'][b])
        self.assertLess(self.f[y]['water']['factor'],self.f[y+100]['water']['factor'])
        self.assertTrue(self.f[w['repair']-1]['water']['salty'])
        self.assertFalse(self.f[w['repair']]['water']['salty'])
        self.assertEqual(self.f[w['repair']]['water']['factor'],1.)
        for f in self.frames:
            self.assertTrue(f['water']['upward'])
            self.assertEqual(f['network'],sum(f['levies']))
            for i in self.I:
                if self.m['centres'][self.r[i]][0] in self.cfg['distributedHousing']:
                    self.assertEqual(f['city'][i]+f['urban'][i],0)
        print('Source avant / blessure / siècle suivant / réparation',[(t,self.f[t]['cap'][b],self.f[t]['p'][b]) for t in (y-10,y,y+10,y+100,w['repair'])])

    def test_frontieres(self):
        self.assertTrue(all(a < 0 for a in self.f[-6000]['owners']))
        self.assertLess(self.f[-5010]['owners'].count(self.m['ruin']),len(self.bs)//2)
        ids = [z[0] for z in self.m['centres']]
        a,b = [ids.index(self.cfg['defeat'][k]) for k in ('from','to')]
        self.assertIn(a,self.f[-1]['owners'])
        self.assertNotIn(a,self.f[0]['owners'])
        self.assertEqual([y for y in range(-20,121) if y in self.f and self.f[y]['war']],list(range(-15,1))+[120])
        self.assertTrue(all(self.f[y]['refugees'] for y in range(-15,1)))
        for f in self.frames:
            for i,j,v,path in f['refugees']:
                self.assertEqual((self.r[i],self.r[j]),(a,b))
                self.assertIn([i,j,v],f['flows'])
                self.assertEqual((path[0],path[-1]),(i,j))
                links = [{x,y} for h,(x,y,k,s) in enumerate(self.m['routes']) if not s or h in f['sea']]
                self.assertTrue(all({x,y} in links for x,y in zip(path,path[1:])))
        self.assertTrue(any(f['fronts'] for f in self.frames))

    def test_conservation(self):
        taken = Counter()
        toll = [0]*len(self.bs)
        for old,f in zip(self.frames,self.frames[1:]):
            h = f['balance']
            g = f['grenier']
            self.assertEqual(g['avant']+g['verse'],g['reste']+g['livre']+g['perte'])
            self.assertEqual(g['avant'],old['grenier']['reste'])
            self.assertEqual(g['verse'],sum(v for _,v in f['contributions']))
            self.assertEqual(h['avant']+h['verse'],h['reste']+h['livre']+h['perte'])
            self.assertEqual(h,dict(avant=sum(old['stored'])+g['avant'],verse=sum(f['harvest']),reste=sum(f['stored'])+g['reste'],
                                    livre=sum(f['consumed']),perte=sum(f['loss'])+g['perte']))
            moves, food = Counter(), Counter()
            food[self.r.index(self.m['hub'])] += g['livre']
            for j,v in f['contributions']:
                food[j] -= v
            for kind,net in [('flows',moves),('trade',food)]:
                for i,j,v in f[kind]:
                    net[i] -= v
                    net[j] += v
            for i in self.I:
                self.assertEqual(f['net'][i],moves[i])
                self.assertEqual(f['p'][i],old['p'][i]+f['born'][i]-f['deaths'][i]+moves[i])
                self.assertEqual(old['stored'][i]+f['harvest'][i]+food[i],f['stored'][i]+f['consumed'][i]+f['loss'][i])
                if not old['hunger'][i]:
                    toll[i] = .08*old['p'][i]
                toll[i] -= f['famine'][i]
                self.assertGreaterEqual(toll[i],0)
                taken[i] += f['ore'][i]
        expected = Counter()
        for d,left in zip(self.m['deposits'],self.m['runs']['temoin']['remaining'],strict=True):
            if left is not None:
                self.assertTrue(0 <= left <= d['stock'])
                expected[self.m['cells'][d['cell']]['b']] += d['stock']-left
        self.assertEqual(taken,expected)

    def test_realism(self):
        peak = max((f['pop']/o['pop'])**(1/(f['year']-o['year']))-1 for o,f in zip(self.frames,self.frames[1:]))
        largest = max(max(f['city']) for f in self.frames)
        w = [v for f in self.frames for i,v in enumerate(f['wealth']) if f['p'][i]]
        print('Pic annuel par intervalle, ville, richesse',peak,largest,min(w),max(w))
        self.assertTrue(peak <= .002 and largest <= 1e6 and 400 <= min(w) < max(w) <= 4000)
        self.assertTrue(90e6 <= self.f[0]['pop'] <= 110e6)
        for y in (-6000,0,100,120):
            ratio = sum(self.f[y]['urban'])/self.f[y]['pop']
            self.assertTrue(.02 <= ratio <= .03 if y<0 else .05 <= ratio <= .10)
        for f in self.frames:
            self.assertTrue(all(f['city'][i] <= f['urban'][i] <= f['p'][i] for i in self.I))
        for v in self.m['runs']['temoin']['first'].values():
            dates = [x for x in v if x is not None]
            self.assertGreater(max(dates)-min(dates),100)

    def test_geologie(self):
        data = ROOT/'data/simulation'
        geo = {e['id']:e['geologie'] for e in json.loads((data/'world.json').read_bytes())['regions']}
        inherit = json.loads((data/'terres/registre.json').read_bytes())['heritage']
        groups = [[i for i in self.I if self.r[i]==r] for r in range(len(self.m['centres']))]
        rg = []
        for key,*_ in self.m['centres']:
            g = geo[inherit.get(key,key)]
            rg.append(g['fertilite']+sum(x['accessibilite']*x['abondance'] for x in g['mineraux']))
        soil,ore = Counter(),Counter()
        for a in self.m['cells']:
            soil[a['b']] += a['f']
        for d in self.m['deposits']:
            if d['stock'] is not None:
                ore[self.m['cells'][d['cell']]['b']] += d['access']
        bg = [(soil[i]+ore[i])/self.bs[i]['size'] for i in self.I]
        region,basin,gap = [],[],[]
        for f in self.frames:
            w,p = f['wealth'],f['p']
            aw = [sum(p[i]*w[i] for i in g)/sum(p[i] for i in g) for g in groups]
            region.append(correlation(ranks(rg),ranks(aw)))
            basin.append(correlation(ranks([bg[i] for i in self.I if p[i]]),ranks([w[i] for i in self.I if p[i]])))
            self.assertEqual(len(aw),len(set(aw)))
            for i,j,*_ in self.m['routes']:
                for a,b in [(w[i],w[j]),(aw[self.r[i]],aw[self.r[j]])]:
                    if min(a,b)>0:
                        gap.append(max(a,b)/min(a,b)-1)
        print('Spearman minimum région / bassin ; écart maximal',min(region),min(basin),max(gap))
        self.assertGreaterEqual(min(region),.5)
        self.assertGreaterEqual(min(basin),.5)
        self.assertLessEqual(max(gap),.4)

    def test_rejeu(self):
        from dynamique import build, encode
        self.assertEqual(encode(build()) == RUN.read_bytes(), True)
        for options in [dict(without='relief'),dict(exile=False)]:
            alt = build(**options)['runs']['temoin']['frames']
            target = self.cfg['arts']['relief'][1] if 'without' in options else -15
            for f,g in zip(self.frames,alt,strict=True):
                if f['year']<target:
                    self.assertEqual(f,json.loads(encode(g)))
            delta = max(abs(1-a['pop']/b['pop']) for a,b in zip(self.frames,alt))
            self.assertLess(delta,.05)
            q = next(f for f in alt if f['year']==0)
            if 'without' in options:
                local = max(abs(1-b/a) for a,b in zip(self.f[0]['urban'],q['urban']) if a)
                self.assertGreater(local,.05)
                print('Retrait : max monde / urbain local an 0',delta,local)
            else:
                j = self.f[0]['refugees'][0][1]
                effect = self.f[0]['p'][j]-q['p'][j]
                self.assertGreater(effect,0)
                print('Réfugiés, dont an 0, effet net port vs sans exil',sum(a[2] for f in self.frames for a in f['refugees']),sum(a[2] for a in self.f[0]['refugees']),effect)

    def test_causalite(self):
        from hashlib import sha256
        from moteur_recit import select
        entries = json.loads(PROPS.read_bytes())
        self.assertTrue(entries == select(self.m,sha256(RUN.read_bytes()).hexdigest()))
        years = list(self.f)
        checks = 0
        for e in entries:
            k = e['type']
            for phase in e.get('phases',[e]):
                checks += 1
                i,y = phase['bassin'],phase['annee']
                old = self.f[years[years.index(y)-1]]
                f = self.f[y]
                self.assertEqual(self.r[i],e['region'])
                b = self.bs[i]
                self.assertEqual(phase['lieu'],b['before'] if y<b.get('until',y) else b['name'])
                a = phase['mesure'][1]
                v = phase['effet'][1]
                j = e['destination']
                self.assertEqual(phase['cause'],'%s : %s'%tuple(phase['mesure']))
                self.assertEqual(phase['consequence'],'%s : %s'%tuple(phase['effet']))
                if k == 'migration':
                    if e['detail']=='exil':
                        self.assertEqual(y,0)
                        self.assertNotEqual(old['owners'][i],f['owners'][i])
                        self.assertEqual(v,sum(n for x,z,n,_ in f['refugees'] if z==j))
                    else:
                        self.assertGreaterEqual(a[0],10)
                        self.assertTrue(all(h['cap'][i]>1.1*h['p'][i] for t,h in self.f.items() if y-10<=t<=y))
                        self.assertEqual(j,i)
                        self.assertIn([e['source'],i,v],f['flows'])
                elif k == 'famine':
                    self.assertTrue(f['p'][i]>1.1*f['cap'][i]>0 and (f['war'] or str(i) in f['haz']))
                    self.assertEqual(v,f['famine'][i])
                elif k == 'agriculture':
                    self.assertEqual(a,[self.f[y-30]['potential'][i],f['potential'][i]])
                    self.assertGreaterEqual(a[1],1.15*a[0])
                elif k == 'technique':
                    self.assertEqual(a,[s['tech'][e['detail']][i] for s in (old,f)])
                    self.assertTrue(any(a[0]<x<=a[1] for x in (.2,.5,.85)))
                elif k == 'art':
                    self.assertIn([i,e['detail'],*a],f['entries'])
                    self.assertTrue(a[0]<.3<=a[1])
                elif k == 'front':
                    self.assertEqual(v,[old['owners'][i],f['owners'][i]])
                    self.assertTrue(v[0]!=v[1] and min(v)>=0 and (a[0]>=5 or a[1]>0))
                    self.assertIn([i,*v,*a],f['fronts'])
                elif k == 'commerce':
                    if isinstance(a,int):
                        self.assertIn(a,set(f['sea'])-set(old['sea']))
                    else:
                        self.assertTrue(a[1]>=1.5*a[0]>0)
                        for h,n in zip((old,f),a):
                            self.assertIn([i,j,n],h['trade'])
                elif k == 'fondation':
                    self.assertTrue(old['city'][i]<self.cfg['town']<=f['city'][i])
                    self.assertTrue(all(h['city'][i]<self.cfg['town'] for h in self.frames if h['year']<y))
                elif k == 'infiltration':
                    self.assertIn([i,*a],f['signs'])
                    self.assertTrue(a[0]<1<=a[1] and v==f['levies'][i]>0)
                elif k == 'balafre':
                    if isinstance(a,list):
                        self.assertEqual(a,[int(old['water']['salty']),int(f['water']['salty']),int(old['water']['upward']),int(f['water']['upward'])])
                        self.assertEqual(v,round(f['water']['factor']-old['water']['factor'],5))
                    else:
                        self.assertTrue(any((s['b'],s['power'],s['year'],s['name'])==(i,a,y,e['detail']) for s in self.m['scars']))
                elif k == 'succession':
                    self.assertIn([i,v,*a,e['detail']],f['successions'])
                    self.assertTrue(a[0]<a[1] and old['owners'][i]==f['owners'][i]>=0)
                elif k == 'epidemie':
                    volume = sum(n for x,z,n in f['trade'] if i in (x,z))
                    self.assertTrue(old['urban'][i]/b['size']>=350 and volume/old['p'][i]>=.009)
                    self.assertEqual(f['plague'][i],v)
                elif k == 'epuisement':
                    self.assertTrue(a[0]>=10*a[2]>a[1])
                    self.assertIn([int(e['detail'].split()[0]),i,*a],f['low'])
                else:
                    self.fail(k)
        print('Causes revérifiées, phases comprises',checks)

    def test_propositions(self):
        self.assertTrue(PROPS.is_file())
        props = json.loads(PROPS.read_bytes())
        counts = Counter(e['type'] for e in props)
        print('Propositions', len(props), counts)
        self.assertEqual(len(counts),13)
        self.assertLessEqual(4*max(counts.values()),len(props))
        self.assertEqual(len({e['id'] for e in props}),len(props))
        last = {}
        for e in props:
            i = e['bassin']
            key = (e['type'],self.r[i])
            self.assertGreaterEqual(e['annee']-last.get(key,-9999),40)
            last[key] = e['annee']
            self.assertTrue(e['cause'] and any(x.isdigit() for x in e['cause']))
            self.assertTrue(all(e[k] for k in ('consequence','lieu','acteur','ere','provenance','titre','poids')))
            self.assertIn(e['annee'],self.f)


if __name__ == '__main__':
    unittest.main(verbosity=2)
