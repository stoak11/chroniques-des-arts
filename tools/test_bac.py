import sys
from bac_table import PDFS,R
from playwright.sync_api import sync_playwright
base=sys.argv[1].rstrip('/')+'/'
with sync_playwright() as pw:
 b=pw.webkit.launch();p=b.new_page();p.set_default_timeout(3500);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 for w in [320,390,1366]:
  p.set_viewport_size({'width':w,'height':900});p.goto(base+'rpg.html');p.evaluate('document.fonts.ready');p.screenshot(path=str(R/f'edition/lectures/manuels-02/site{w}.png'));assert p.locator('#traversee').count()==1;assert p.locator('.profil').count()==9 and p.locator('.arme').count()==12 and p.locator('.geste').count()==24
  p.click('[href="#inventaire"]');p.click('#mira');assert '9 / 11' in p.inner_text('#poids');p.click('#eloi');assert '9 / 10' in p.inner_text('#poids');p.fill('[data-charge] >> nth=0','2');assert 'Surcharge' in p.inner_text('#bilan');p.click('#vide');assert '0 /' in p.inner_text('#poids');p.fill('#filtre','escrime');assert p.locator('.geste:visible').count()==1;p.fill('#filtre','');p.click('#traversee details:first-of-type > summary >> nth=0');p.click('#lancer');assert 'contre 12' in p.inner_text('#verdict');p.click('#secret summary');p.click('#passe');p.click('#passe');assert 'enfant' in p.inner_text('#horloge');p.click('#retour');p.evaluate('document.querySelectorAll("#traversee details").forEach(d=>d.open=true)');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert p.evaluate('Array.from(document.querySelectorAll("#traversee img")).every(i=>i.naturalWidth>0)');print(w,'OK');p.click('#traversee .profil a >> nth=0');p.wait_for_url('**/art-lumineux.html');p.go_back()
 for f,src in PDFS.items():assert p.request.get(base+f).body()==src.read_bytes(),f
 assert not errors,errors;print(len(PDFS),'PDF conformes');b.close()
