import os,sys,tempfile,threading
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as d:
 os.environ['STORE']=d
 import app
 app.init();srv=app.ThreadingHTTPServer(('127.0.0.1',0),app.API);threading.Thread(target=srv.serve_forever,daemon=True).start()
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.environ['TMPDIR']+'/chromium',args=['--no-sandbox']);c=b.new_context(viewport={'width':375,'height':820});t=c.new_page();t.set_default_timeout(3500);t.on('pageerror',lambda e:print(e));t.goto('http://127.0.0.1:%s/'%srv.server_port);t.click('#join');t.wait_for_selector('#pending:visible')
  with app.db() as con:con.execute('update devices set ok=1')
  t.click('#sync');t.wait_for_selector('article:visible');t.evaluate('navigator.serviceWorker.ready.then(()=>true)');t.screenshot(path=os.environ['TMPDIR']+'/mobile.png');assert t.evaluate('document.documentElement.scrollWidth<=375');t.click('#keep');t.get_by_text('Synchronisé',exact=False).first.wait_for();assert app.changes(0)[0]['state']=='Garder';c.set_offline(True);t.reload();t.click('#new');t.fill('#text','Un fait local');t.click('#send');t.reload();c.set_offline(False);t.click('#sync');t.get_by_text('Synchronisé',exact=False).first.wait_for();assert app.changes(0)[-1]['text']=='Un fait local';print('mobile + offline OK')
