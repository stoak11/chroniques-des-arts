import cycles as c
m=c.ground();assert len(m['scars'])>=12 and len(set(i['b'] for i in m['scars']))==len(m['scars'])
assert len(c.C['petites'])==len(m['centres'])
a=c.run(m,'temoin');assert any(f.get('pactes') for f in a['frames'])
for f in a['frames']:
 for i,j in f['pactes']:
  assert f['p'][i] and f['p'][j] and any({i,j}=={x,y} for x,y,*_ in m['routes'])
print(len(m['scars']),len(c.C['petites']),a['frames'][-1]['pop'],len(a['frames'][-1]['pactes']))
