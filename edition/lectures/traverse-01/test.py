from quai import jouer
assert jouer('dames')[40]['accord']=='dames'
assert jouer('dames',credit=False)[40]['accord'] is None
assert jouer('dames',credit=False,mode='seuil')[40]['accord']=='dames'
from itertools import product
base=jouer('temoin')
assert base[40]['accord'] is None
assert jouer('armateurs')[40]['accord']=='armateurs'
assert jouer('passerelle')[40]['accord']=='passerelle'
assert jouer('passerelle',sec=False)[40]['accord'] is None
assert jouer('dames',bras=1)[40]['accord'] is None
assert jouer('dames',acces=False)[40]['accord'] is None
assert jouer('dames')[41]['avis']=='dames'
assert jouer('passerelle')[41]['avis'] is None
assert jouer('passerelle')[42]['avis']=='passerelle'
n=0
for a,mer,courrier,credit,sec,acces in product(['temoin','dames','armateurs','passerelle','refus'],*[range(2)]*5):
 r=jouer(a,mer=mer,courrier=courrier,credit=credit,sec=sec,acces=acces)
 assert all(r[y]==base[y] for y in [38,39]);n+=1
 assert sum(r[40]['lots'].values())==25311
 if not mer or not courrier:assert not any(x['avis'] for x in r.values())
assert jouer('temoin')==base
print(n,'cas OK')
