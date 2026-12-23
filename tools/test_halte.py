from playwright.sync_api import sync_playwright
import sys
with sync_playwright() as w:
 b=w.webkit.launch();errors=[]
 for width in (390,320,1366):
  p=b.new_page(viewport={'width':width,'height':880});p.set_default_timeout(4000);p.on('pageerror',lambda e:errors.append(str(e)));p.goto(sys.argv[1].rstrip('/')+'/rpg.html#halte');assert p.locator('#halte').count()==1
  p.fill('#cQty','4');p.click('#cHit');p.click('#cAct');p.click('#hOpen');p.select_option('#hA','Soins');p.select_option('#hB','Soins');assert p.is_disabled('#hApply');p.select_option('#hB','Lien');p.fill('#hText','Convaincre Nèle');p.click('#hApply');assert '15 / 17' in p.inner_text('#cVitals');assert p.is_disabled('#hApply');p.reload();assert p.is_disabled('#hApply');p.select_option('#cWho','1');p.select_option('#hA','Enquête');p.select_option('#hB','Atelier');p.fill('#hText','Relever la marque');p.click('#hApply');p.click('#hEnd');p.reload();assert 'Convaincre Nèle' in p.inner_text('#hHistory') and 'Relever la marque' in p.inner_text('#hHistory');assert not p.is_disabled('#cAct');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.locator('#halte').scroll_into_view_if_needed();p.screenshot(path=f'edition/lectures/regles/halte{width}.png');print(width,'OK');p.close()
 assert not errors,errors;b.close()
