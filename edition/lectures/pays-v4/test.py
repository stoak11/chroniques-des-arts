from moteur import jouer
base=jouer()
assert len(base)==120 and all(len(y['regions'])==22 for y in base)
assert len({e for y in base for e in y['sources']})==26
assert base[38]['regions']['ports']['influence']['absents']['information']>0
assert base[39]['regions']['cites-califat']['influence']['absents']['information']>0
a=jouer('ouvrir');b=jouer('reserver')
assert a[:40]==b[:40]==base[:40] and jouer()==base
assert a[40]['accord']=='Dames et greniers' and b[40]['accord']=='armateurs et greniers'
assert a[41]['regions']['cites-califat']!=b[41]['regions']['cites-califat']
assert a[40]['grain']==25311
print('OK',len(base),len(base[0]['regions']),sum(len(y['sources']) for y in base),a[40]['accord'],b[40]['accord'])
