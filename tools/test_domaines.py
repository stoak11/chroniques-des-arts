from playwright.sync_api import sync_playwright
from pathlib import Path
import sys,pypdfium2 as pdf
url=sys.argv[1].rstrip('/')+'/'
with sync_playwright() as w:
 b=w.webkit.launch(); errors=[]
 for width in (390,1366,320):
  p=b.new_page(viewport={'width':width,'height':850});p.on('pageerror',lambda e:errors.append(str(e)));p.set_default_timeout(4500);p.goto(url+'rpg.html');assert p.locator('#dynasties').count()==1
  p.click('a[href="#dynasties"]');assert p.locator('.domaine05').count()==9
  names=p.locator('.domaine05 summary').all_inner_texts();assert len(set(names))==9
  for i in range(9):
   t=p.locator('.domaine05').nth(i);t.locator('summary').click();assert 'À la relève' in t.inner_text();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');t.locator('summary').click()
  for i in range(8):
   p.goto(url+f'classe-{i}.html');assert 'À la relève' in p.inner_text('#campagne05');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert names[i].split(' · ')[0].casefold() in p.inner_text('#campagne05').casefold()
  p.click('#campagne05 a[href="rpg.html#dynasties"]');p.wait_for_selector('#dynasties');print(width,len(names),'OK')
  if width==390:p.screenshot(path='edition/lectures/regles/dynasties.png')
 resp=p.request.get(url+'bac-regles.pdf');assert resp.ok;d=pdf.PdfDocument(resp.body());texts=[' '.join(pg.get_textpage().get_text_range().split()) for pg in d];print(len(d),sum('À la relève' in t for t in texts));assert sum('À la relève' in t for t in texts)==9;assert not errors,errors;b.close()
