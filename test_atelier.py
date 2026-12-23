from playwright.sync_api import sync_playwright
from PIL import Image
import sys,os
url=sys.argv[1]
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['TMPDIR']+'/chromium');p=b.new_page(viewport={'width':1380,'height':1024});errors=[];p.on('pageerror',lambda x:errors.append(str(x)));p.goto(url+'atelier2/');p.set_default_timeout(5000)
 for k in 'WCA':
  p.click('[data-key='+k+']');p.wait_for_selector('[data-pick='+k+'2]');p.wait_for_function('Array.from(document.images).filter(i=>i.naturalWidth).length>=4');p.evaluate('Promise.all([...document.querySelectorAll("main img")].map(i=>i.decode()))');p.screenshot(path=k+'.png',full_page=True);p.click('[data-pos="1"]');p.click('#next');assert p.inner_text('#desc').startswith(k+'3');p.keyboard.press('Escape');p.click('[data-pick='+k+'2]')
 p.click('[data-key="*"]');p.wait_for_selector('figure:nth-child(3)');p.reload();assert p.locator('figure').count()==3;p.set_viewport_size({'width':375,'height':812});assert p.evaluate('document.documentElement.scrollWidth<=375');assert not errors;print('12 images · zoom · choix · mobile OK');b.close()