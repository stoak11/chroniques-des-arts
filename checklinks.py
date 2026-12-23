from pathlib import Path
from bs4 import BeautifulSoup
from collections import Counter
import json
pages=list(Path().rglob('*.html'));broken=[]
for p in pages:
 soup=BeautifulSoup(p.read_text(),'html.parser')
 for tag in soup.select('a[href],img[src],script[src],link[href]'):
  u=tag.get('href') or tag.get('src');f=u.split('#')[0].split('?')[0]
  if f and not (p.parent/f).is_file():broken.append((str(p),u))
print(len(pages),broken[:10]);assert not broken
g=json.loads(Path('game.json').read_text());print([sum(len(c['spells']) for c in cc) for cc in [g['classes'][:8],g['classes'][8:]]]);print([x for x in g['adventures'].splitlines() if x.startswith('## ')]);print(Counter(p['group'] for p in json.loads(Path('lore.json').read_text())))