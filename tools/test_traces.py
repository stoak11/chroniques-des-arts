import os,sys
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['TMPDIR']+'/chromium');p=b.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.goto(sys.argv[1]+'#asra');p.wait_for_function('window.ready',timeout=5000);assert 'saumons' in p.inner_text('#info');names=set()
 for _ in range(12):
  names.add(p.inner_text('#info h2'));assert 'À jouer' in p.inner_text('#info');p.click('#scar')
 assert len(names)==12;p.click('#start');assert 'À jouer' not in p.inner_text('#info');p.goto(sys.argv[1]+'#pactes');p.wait_for_function('layer()==="pactes"',timeout=2500);assert 'Accords' in p.inner_text('#info');assert not errors;print(len(names),p.inner_text('#key'));b.close()