"""Parcours réels et graphe du DOM, y compris accueil protégé, index et fiche dynamique."""
from test_navigation import active,classes,world,jdr,game,books,load
from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import urlsplit
import sys,os,json
base=sys.argv[1].rstrip('/')+'/'
shots=Path(sys.argv[2]);shots.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
 chrome=os.environ.get('CHROME',os.environ['TMPDIR']+'/chromium')
 b=pw.chromium.launch(executable_path=chrome,args=['--no-sandbox']) if Path(chrome).is_file() else pw.webkit.launch()
 p=b.new_page(viewport={'width':1440,'height':950});p.set_default_timeout(7000);errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('response',lambda r:errors.append(r.url) if r.status>=400 else None)
 def go(path):
  p.goto(base+path)
  if path not in ('folio-51.html','timeline.html','bestiaire.html'):p.evaluate('document.fonts.ready')
 def click(selector,expect):
  p.locator(selector).first.click();p.wait_for_url(base+expect)
 go('index.html');assert p.locator('aside a[href="carte.html"]').count()==0,'Ancienne carte dans l’index'
 assert p.locator('main .couvert .atlas,main .couvert [href="atlas-vivant.html"]').count()==1
 assert p.locator('main .entree[href="sommaire.html#recits"]').count()==1
 assert 'à l’an 0,' not in p.locator('main').inner_text()
 click('main .entree[href="sommaire.html#recits"]','sommaire.html#recits')
 click('main a[href="recit-corben.html"]','recit-corben.html')
 assert 'Jouer' not in p.locator('main').inner_text()
 click('main a[href="art-sorcellerie.html"]','art-sorcellerie.html')
 if p.locator('#plier').count():
  p.click('#plier');assert not p.locator('.chapitre[open]').count();p.locator('.toc a').first.click();assert p.locator('.chapitre[open]').count()
 p.locator('.agrandir').first.click();p.wait_for_selector('dialog[open]');p.keyboard.press('Escape');assert not p.locator('dialog[open]').count()
 go('carnets.html');assert p.locator('section.note').count()==14
 p.locator('section.note .agrandir').first.click();p.locator('dialog button').click();assert not p.locator('dialog[open]').count()
 click('main a[href="atlas-vivant.html"]','atlas-vivant.html');p.wait_for_selector('#detail h2');click('header a[href="sommaire.html"]','sommaire.html')
 go('folio-51.html');p.wait_for_url(base+'recit-corben.html')
 go('timeline.html');p.wait_for_url(base+'atlas-vivant.html**');p.wait_for_selector('#detail h2')
 go('bestiaire.html');p.wait_for_url(base+'sommaire.html#bestiaire')
 for i,u in enumerate(classes):
  go('rpg.html');click(f'main .plate[href="{u}"]',u)
  assert p.locator('main h1').inner_text()==game['classes'][i]['name']
  if p.locator('[data-dice]').count():p.locator('[data-dice]').first.click();assert '=' in p.locator('section.spell:has([data-dice]) output').first.inner_text()
  click('main .actions a[href^="fiche.html"]',f'fiche.html?c={i}')
  assert p.locator('#voie').input_value()==str(i) and p.locator('#voie option').count()==len(classes)
  assert p.locator('#sheet .portrait').get_attribute('src').startswith('assets/illus/')
  assert game['classes'][i]['name'] in p.locator('#sheet h1').inner_text(), 'Le nom complet doit rester visible même sur petit écran'
  assert p.locator('#sheet .portrait').evaluate('(i)=>i.naturalWidth>0')
  p.fill('#nom',f'Test {i}');p.click('#test');assert p.locator('#rollout').inner_text()
  click('#sheet a[href^="classe-"]',u)
 go('fiche.html?c=6');assert p.input_value('#nom')=='Test 6';p.select_option('#voie','7');p.wait_for_url(base+'fiche.html?c=7');assert p.input_value('#nom')=='Test 7'
 print('Accueil, sommaire, Corben, carnets, atlas, renvois, 8 classes, dés et fiches OK',flush=True)
 for width in (1440,390):
  p.set_viewport_size({'width':width,'height':930});go('index.html')
  if width==390:p.click('#menu');assert p.locator('aside').is_visible()
  field=p.locator('aside input');field.fill('carte');assert p.locator('.result a').first.get_attribute('href')=='atlas-vivant.html'
  field.fill('corben');field.press('Enter');p.wait_for_url(base+'recit-corben.html')
  if width==390:p.click('#menu');p.keyboard.press('Escape');assert not p.locator('aside').is_visible()
  for path in ['recit-corben.html','sommaire.html','rpg.html','carnets.html','fiche.html?c=7','index.html']:
   go(path);p.screenshot(path=shots/(path.split('.')[0]+str(width)+'.png'))
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,path)
  if width==390:p.click('#menu');p.screenshot(path=shots/'menu.png');click('aside .atlas','atlas-vivant.html');p.wait_for_selector('#carte')
 if '--court' not in sys.argv:
  rows={};p.set_viewport_size({'width':1440,'height':936})
  for name in sorted(active):
   go(name)
   if name=='atlas-vivant.html':p.wait_for_selector('#detail h2')
   row=p.evaluate('''()=>({links:[...document.links].map(a=>a.getAttribute('href')),ids:[...document.querySelectorAll('[id]')].map(t=>t.id),width:document.documentElement.scrollWidth,title:document.title})''')
   assert row['width']<=1441,(name,row['width'])
   p.set_viewport_size({'width':320,'height':782});row['narrow']=p.evaluate('document.documentElement.scrollWidth');p.set_viewport_size({'width':1440,'height':936})
   rows[name]=row
  (shots/'graphe.json').write_text(json.dumps(rows,ensure_ascii=False))
  total=0
  for name,row in rows.items():
   if row['narrow']>321:errors.append((name,'320px',row['narrow']))
   for link in row['links']:
    u=urlsplit(link);to=u.path or name;total+=1
    if name=='rpg.html' and to.endswith('.pdf'):
     from bac_table import PDFS
     assert to in PDFS and p.request.get(base+to).body()==PDFS[to].read_bytes();continue
    if to not in rows or u.fragment and u.fragment not in rows[to]['ids']:errors.append((name,link))
  print(len(rows),'pages ·',total,'liens dans le navigateur, contrôle des fragments et largeurs 1440 et 320 px')
 assert not errors,(len(errors),errors[:12]);print('Aucune erreur navigateur, ressource ou destination');b.close()
