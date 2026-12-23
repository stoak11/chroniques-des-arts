from playwright.sync_api import sync_playwright
import sys
root=sys.argv[1].rstrip('/')+'/'
stories=['chapitre-i','la-releve','les-petits','les-places-au-soleil']
with sync_playwright() as w:
 b=w.webkit.launch();errors=[]
 for width in (390,1366,320):
  p=b.new_page(viewport={'width':width,'height':850});p.set_default_timeout(3500);p.on('pageerror',lambda e:errors.append(str(e)));p.goto(root+'index.html');assert p.locator('main .selection-lire a').count()==4
  for name in stories:
   p.click('main .selection-lire a[href="'+name+'.html"]');print(width,p.title());assert p.locator('main p').count()>5;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.go_back()
  p.goto(root+'sommaire.html');assert p.locator('main .selection-lire a').count()==4
  if width<870:p.click('#menu')
  p.click('aside .fiction-nav summary');assert p.locator('aside .fiction-nav a').count()==4;assert p.locator('aside .fiction-nav a').first.inner_text()=='Le prix de la terre';p.fill('aside input','la releve');p.click('.result a[href="la-releve.html"]');p.click('a[href="carnets.html"] >> nth=0');assert p.locator('main .selection-lire a').count()==4;p.close()
 assert not errors,errors;b.close()
