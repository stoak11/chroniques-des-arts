import cycles as c
m=c.ground();w=c.run(m,'temoin');frames=w['frames'];assert len({b['name'] for b in m['basins']})==len(m['basins'])
assert all(len(f['soilMemory'])==len(m['basins']) for f in frames)
assert all(sum(f['p'])==f['pop'] and sum(f['net'])==0 for f in frames)
assert frames[0]['pop']==w['start'] and sum(a>0 for a in frames[0]['p'])==8
for y in [-4200,-1200,-1160,-1150,-640,-630,-610,-550,0]:assert y in [f['year']for f in frames]
hub=next(i for i,b in enumerate(m['basins']) if b['r']==m['hub']);dead=next(i for i,b in enumerate(m['basins']) if b['r']==m['ruin']);assert all(not f['p'][dead]for f in frames if f['year']>=-4200)
assert all(all(f['p'][i]>0 for i in f['camps'])for f in frames)
for k in ['muet','isolat','sec','calme','sansflux','sanscollege']:
 z=c.run(m,k);t={'muet':-4200,'isolat':-1200,'sec':-1200,'calme':-640,'sansflux':-6000,'sanscollege':-3700}[k];assert all(a==b for a,b in zip(frames,z['frames']) if a['year']<t),k
 assert z['frames'][-1]!=frames[-1],k
 if k=='isolat':assert not any(hub in row[:2] for f in z['frames'] if -1200<=f['year']<=-1160 for row in f['flows']+f['trade'])
 if k=='sanscollege':assert not z['frames'][-1]['papers']
print('OK : chronologie, déterminisme avant bifurcation, populations, isolement, recherche')