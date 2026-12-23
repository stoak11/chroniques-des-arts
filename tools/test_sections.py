from playwright.sync_api import sync_playwright
import sys
base=sys.argv[1].rstrip('/')+'/'
with sync_playwright() as w:
 b=w.webkit.launch();errors=[]
 for width in (390,1366,320):
  p=b.new_page(viewport={'width':width,'height':850});p.set_default_timeout(4500);p.on('pageerror',lambda e:errors.append(str(e)));p.goto(base+'index.html');assert p.locator('main .portails a').count()==4
  p.click('main .portails a >> nth=3');p.wait_for_url('**/rpg.html');assert p.locator('aside .partie').count()==4
  p.select_option('#repere','halte');p.wait_for_url('**/#halte' if False else '**/rpg.html#halte');assert p.locator('#halte').bounding_box()['y']<220
  p.select_option('#repere','createur');p.fill('#nomPJ','Louve');p.select_option('#repere','cartes');p.go_back();assert p.input_value('#nomPJ')=='Louve'
  if width<870:p.click('#menu')
  p.screenshot(path=f'edition/lectures/regles/nav-{width}.png');p.fill('aside input','halte');p.click('.result a[href="rpg.html#halte"]');assert not p.evaluate('document.querySelector("main").inert');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');print(width,'OK');p.close()
 assert not errors,errors;b.close()
