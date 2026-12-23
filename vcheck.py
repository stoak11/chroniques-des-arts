import os,sys
from playwright.sync_api import sync_playwright
from PIL import Image
base=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8912/'
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['TMPDIR']+'/chromium');p=b.new_page(viewport={'width':1440,'height':900});err=[];p.on('pageerror',lambda x:err.append(str(x)));p.on('response',lambda r:err.append(r.url) if r.status>=400 else None)
 for u in ['rpg.html','folio-14.html','classe-7.html','fiche.html?c=7','fiche.html','carnets.html','atlas/']:
  p.goto(base+u);p.wait_for_timeout(350);print(u,p.title(),p.locator('.note img,.plate,#voie option').count());assert not p.locator('[href="classe-7.html"]').count()
  if u=='carnets.html':assert p.evaluate('Array.from(document.images).every(i=>i.naturalWidth)')
 p.wait_for_selector('#maskImg[href]',state='attached');p.screenshot(path='carte2.png');a=Image.open('carte2.png');a.thumbnail((900,650));a.save('carte2-sm.png');p.select_option('#speed','4');p.click('#play');p.wait_for_function('document.querySelector("#time").value!="0"',timeout=10000);p.click('#play');print(p.inner_text('#date'),p.inner_text('#count'));p.click('#legend');p.click('#borders');p.keyboard.press('Escape');p.click('#indexBtn');print('étapes',p.locator('[data-n]').count());p.locator('[data-n]').last.click();print(p.inner_text('#count'));p.set_viewport_size({'width':375,'height':812});print('mobile',p.evaluate('document.documentElement.scrollWidth'));print('errors',err);assert not err;b.close()