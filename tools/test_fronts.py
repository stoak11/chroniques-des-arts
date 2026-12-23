from pathlib import Path
import json,sys
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];base=sys.argv[1].rstrip('/')+'/';m=json.loads((root/'wiki-v2/etat-atlas.json').read_bytes());F={f['year']:f['owners'] for f in m['frames']};B=m['basins'];D={x['id']:x for x in m['events']};assert F[-3310][3]==4 and F[-3300][3]==0 and F[-3750][28]==0 and F[-3640][28]==4
assert F[-4930][33]==5 and F[-4400][44]==7 and 12 not in F[0];o=F[-10];assert o[9]==1 and o[107]==o[13]==o[6]==12 and o[65:75].count(12)==9
print('Pic',max((o.count(12),y)for y,o in F.items()if -15<=y<=0))
with sync_playwright() as pw:
 b=pw.webkit.launch();p=b.new_page(viewport={'width':1440,'height':900});err=[];p.on('pageerror',lambda e:err.append(str(e)));p.set_default_timeout(7000)
 assert p.request.get(base+'etat-atlas.json').body()==(root/'wiki-v2/etat-atlas.json').read_bytes()
 for k in ['etau','chevauchee','astres',*m['c']['livres']]:
  p.goto(base+'atlas-vivant.html?ev='+k);p.wait_for_selector('#detail h2');assert p.inner_text('#detail h2')==D[k]['titre'],(k,p.inner_text('#detail h2'));print(k,p.inner_text('#detail h2'))
  if k in m['c']['livres']:
   p.click('#detail a[href="'+m['c']['livres'][k]+'"]');p.wait_for_load_state();assert D[k]['titre'] in p.title()
  else:p.screenshot(path=str(root/'edition/terres'/f'{k}.png'))
 assert not err,err;b.close()
