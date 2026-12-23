import json
from pathlib import Path
d=json.loads(Path('edition/terres/run.json').read_text());assert list(d['runs'])==['temoin']
u=d['runs']['temoin'];assert any(f['grenier']['livre'] for f in u['frames'])
for f in u['frames']:
 g=f['grenier'];assert g['avant']+g['verse']==g['reste']+g['livre']+g['perte'];assert min(g.values())>=0
 if f['year']<-3700:assert not g['reste']
print(u['conseil'],u['frames'][-1]['pop'])