from playwright.sync_api import sync_playwright
import sys
with sync_playwright() as w:
 b=w.webkit.launch();errors=[]
 for width in (390,320,1366):
  p=b.new_page(viewport={'width':width,'height':890});p.on('pageerror',lambda e:errors.append(str(e)));p.set_default_timeout(4000);p.goto(sys.argv[1].rstrip('/')+'/rpg.html#talents');assert p.locator('#tPick option').count()==44
  p.select_option('#tPick','Astrologue');assert p.locator('.tBranch').count()==3;p.get_by_text('Le dé en réserve',exact=True).first.click();assert 'condition' in p.inner_text('#tDetail');p.locator('#talents').screenshot(path=f'edition/lectures/regles/tree{width}.png');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.click('#cHit');p.fill('#tEvent','La corde');p.click('#tAdd');p.fill('#iName','Test');p.click('#iNew');assert 'La corde' not in p.inner_text('#tBook');assert p.locator('#cWho option').count()==1;p.click('#cHit');p.click('#cHit');p.reload();assert '15 / 17' in p.inner_text('#cVitals');p.select_option('#iList','base');assert '16 / 17' in p.inner_text('#cVitals') and 'La corde' in p.inner_text('#tBook');p.select_option('#tPick','Batellerie');assert p.locator('#tMap .learned').count()==1;print(width,'OK');p.close()
 assert not errors,errors;b.close()
