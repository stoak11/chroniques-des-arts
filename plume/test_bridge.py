import json,sys
from pathlib import Path
sys.path.insert(0,'tools')
import cycles
m=json.load(open('edition/terres/run.json'));c=dict(cycles.C);base=cycles.run(m,'temoin',c);c['feuillets']=[dict(source='TEST',basin='Aethelar',year=-100,harvest=.65)];test=cycles.run(m,'temoin',c);a={f['year']:f for f in base['frames']};b={f['year']:f for f in test['frames']};assert all(a[y]==b[y] for y in a if y<-100);print(a[-100]['cap'][0],b[-100]['cap'][0]);assert a[-100]['cap'][0]>b[-100]['cap'][0]
