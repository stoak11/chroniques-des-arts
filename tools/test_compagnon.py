import sys
from playwright.sync_api import sync_playwright
url=sys.argv[1].rstrip('/')+'/rpg.html'
with sync_playwright() as w:
 b=w.webkit.launch();errors=[]
 for width in (390,320,1366):
  p=b.new_page(viewport={'width':width,'height':900});p.set_default_timeout(4000);p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);assert p.locator('#compagnon').count()==1
  p.click('a[href="#compagnon"]');p.click('#cHit');assert '16 / 17' in p.inner_text('#cVitals');p.click('#cUndo');assert '17 / 17' in p.inner_text('#cVitals');p.click('#cReact');assert p.is_disabled('#cReact');p.click('#cNext');assert not p.is_disabled('#cReact');p.fill('#cQty','7');p.click('#cPay');assert 'coma' in p.inner_text('#cVitals').lower() and '16 / 17' in p.inner_text('#cVitals');p.select_option('#cWho','1');p.fill('#cQty','13');p.click('#cPay');assert 'coma' not in p.inner_text('#cVitals').lower();p.select_option('#cMode','max');p.click('#cRoll');assert 'd20' in p.inner_text('#cLog');p.click('#cAgain');assert p.is_disabled('#cAgain');p.click('#cGM summary');p.fill('#cNotes','Le garde hésite');p.click('#cTick');p.reload();assert not p.is_visible('#cNotes');p.click('#cGM summary');assert p.input_value('#cNotes')=='Le garde hésite' and '2 / 6' in p.inner_text('#cClock') and '20 m' in p.inner_text('#cClock');p.fill('#nomPJ','Lise');p.click('#sauver');p.click('#cImport');assert 'Lise' in p.inner_text('#cVitals');p.locator('#compagnon').scroll_into_view_if_needed();p.screenshot(path=f'edition/lectures/regles/jeu06-{width}.png');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');print(width,'OK');p.close()
 assert not errors,errors;b.close()
