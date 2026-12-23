from playwright.sync_api import sync_playwright
import sys,os
from pathlib import Path
from PIL import Image
base=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8912/'
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['TMPDIR']+'/chromium');p=b.new_page(viewport={'width':1440,'height':960});err=[];p.on('pageerror',lambda x:err.append(str(x)));p.on('response',lambda r:err.append(r.url) if r.status>=400 else None)
 def go(u):
  assert p.goto(base+u).ok;p.evaluate('document.fonts.ready');assert p.locator('meta[name=robots]').count() or 'atlas' in u
  if p.evaluate('document.documentElement.scrollWidth>innerWidth+2'):err.append('overflow '+u)
 def snap(name):
  p.screenshot(path='../'+name+'.png');a=Image.open('../'+name+'.png');a.thumbnail((950,750));a.save('../'+name+'-sm.png')
 go('');snap('front');p.fill('input[type=search]','sorcier');assert p.locator('.result a').count();go('rpg.html');assert p.locator('.plate').count()==9;p.locator('.plate').nth(1).click();snap('sorcier');p.locator('[data-dice]').first.click();print(p.locator('output').all_text_contents());p.locator('.red').first.click();p.fill('#nom','Corben');p.click('#test');print(p.inner_text('#rollout'));p.check('#kn0');p.reload();assert p.input_value('#nom')=='Corben' and p.is_checked('#kn0');p.select_option('#voie','0');p.wait_for_url('**/fiche.html?c=0');assert not p.input_value('#nom');go('atlas/index.html');snap('mapcheck');p.set_viewport_size({'width':375,'height':812});go('');snap('pocket');p.click('#menu');assert p.locator('aside').is_visible();go('atlas/index.html');
 for path in Path('.').glob('*.html'):go(path.name)
 print('issues',err[:20]);b.close()