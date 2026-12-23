from playwright.sync_api import sync_playwright
import sys,os
from pathlib import Path
from PIL import Image
out=Path(os.environ['TMPDIR']);url=sys.argv[1]
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=str(out/'chromium'));p=b.new_page(viewport={'width':1440,'height':930});err=[];p.on('pageerror',lambda e:err.append(str(e)));p.on('response',lambda r:err.append(r.url) if r.status>=400 else None);p.set_default_timeout(5000);p.goto(url+'#cendres');p.wait_for_function('window.ready===true');print(p.inner_text('#info'));assert p.evaluate('f.year===-640');p.click('#guide');assert p.locator('#stories button').count()==9
 for i in range(9):
  if i:p.click('#guide')
  p.locator('#stories button').nth(i).click();print(p.url.split('#')[-1],p.inner_text('#date'),p.evaluate('b[sel].name'));assert p.evaluate('mode()')=='temoin'
 for l in ['sol','flux','food','mine','city','mag']:p.select_option('#layer',l)
 p.evaluate('jump("cendres")');p.screenshot(path=out/'volcan.png');Image.open(out/'volcan.png').resize((940,610)).save(out/'volcan-sm.png');p.set_viewport_size({'width':375,'height':812});p.click('#guide');p.locator('#stories button').nth(5).click();assert p.evaluate('document.documentElement.scrollWidth<=375');print('errors',err);assert not err;b.close()