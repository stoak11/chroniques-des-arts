"""Recette des deux inventaires : témoin historique immuable et frise datée."""
import json,sys,os
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1]
read=lambda n:json.loads((R/'data/recit'/n).read_text())
base=sys.argv[1].rstrip('/')+'/'
old=sys.argv[2].rstrip('/')+'/' if len(sys.argv)>2 else base
shots=Path(sys.argv[3] if len(sys.argv)>3 else os.environ['TMPDIR']);shots.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
 chrome=os.environ.get('CHROME',os.environ['TMPDIR']+'/chromium')
 b=pw.chromium.launch(executable_path=chrome,args=['--no-sandbox']) if Path(chrome).is_file() else pw.webkit.launch()
 p=b.new_page(viewport={'width':1536,'height':940});errors=[]
 p.on('pageerror',lambda e: errors.append(str(e)));p.on('response',lambda r:errors.append(r.url) if r.status>=400 else None)
 p.goto(old+'atlas/');p.wait_for_function('events.length>0');a=p.evaluate('events.map(e=>[e.year,e.title,sites[e.a][0],e.a===e.b?null:sites[e.b]?.[0]||null])');p.screenshot(path=shots/'temoin.png')
 def rows(L):return [[e[k] for k in ('annee','titre','lieu','vers')]for e in L]
 assert a==rows(read('archives-atlas.json')),[(x,y)for x,y in zip(a,rows(read('archives-atlas.json')))if x!=y][:2]
 print('Témoin en production :',len(a),flush=True)
 p.goto(base+'atlas-vivant.html');p.wait_for_selector('#fiches button',state='attached',timeout=10000);p.evaluate('document.fonts.ready');p.wait_for_timeout(500)
 p.screenshot(path=shots/'atlas.png');d=read('evenements.json');items=p.locator('#fiches button').evaluate_all('(els)=>els.map(el=>[+el.dataset.an,el.querySelector("span").textContent,el.dataset.lieu,el.dataset.vers||null])');assert items==rows(d)
 assert sorted(e['archive']for e in d if 'archive' in e)==list(range(len(a)))
 print('Frise :',len(items),'· lignes intégralement identiques au témoin :',sum(rows([e])[0]==a[e['archive']]for e in d if 'archive'in e))
 p.click('#repertoire');p.wait_for_selector('#temoin tr');q=p.locator('#temoin tr').evaluate_all('(els)=>els.map(el=>[...el.cells].map(c=>c.textContent))');assert [[int(y),t,l,v or None]for y,t,l,v in q]==a;p.keyboard.press('Escape');print('Fac-similé au tableau :',len(q))
 for layer in ['routes','fortunes','peuple','betes','cicatrices','politique']:
  p.select_option('#calque',layer);p.wait_for_timeout(150);assert p.locator('#legende').inner_text().strip()
  if layer=='routes':p.screenshot(path=shots/'flux.png')
 p.click('#plus');p.click('#moins');p.select_option('#cycle','guerre');p.click('#jouer');p.wait_for_timeout(250);p.click('#jouer');assert p.locator('#jouer').get_attribute('aria-pressed')=='false'
 for y in [-6000,-5010,-5000,-4900,-15,0,120]:
  p.fill('#annee',str(y));p.press('#annee','Enter');p.wait_for_timeout(100);assert p.locator('#annee').input_value()==str(y)
  if y==-6000:assert not p.locator('#limites path').count()
 data=read('lecture.json');p.fill('#mot',next(e['acteur'] for e in d if e.get('acteur')));assert 0<p.locator('#fiches button[data-id]').count()<len(d)
 p.fill('#mot','');p.select_option('#cycle','quai');p.click('#apres');assert p.locator('#annee').input_value()==str(next(e['annee']for e in d if e['id']==data['cycles']['quai'][1][1]))
 p.select_option('#cycle','bal2');p.click('#apres');assert p.locator('#calque').input_value()=='cicatrices';p.click('#apres');p.click('#apres');assert p.locator('#detail details').first.inner_text().startswith('Livre III')
 p.goto(base+'atlas-vivant.html?an=0&vue=routes&ev='+data['entree']);p.wait_for_selector('#detail h2');p.locator('#detail summary').filter(has_text='Pourquoi').click();assert 'Population finale' in p.locator('#detail').inner_text()
 p.goto(base+'index.html');p.locator('aside input[type=search]').fill('atlas vivant');assert p.locator('aside .result a[href="atlas-vivant.html"]').count()==1
 p.locator('aside input[type=search]').fill('');p.locator('.invitation a').click();p.wait_for_url('**/chapitre-i.html');p.locator('.carte-lien').click();p.wait_for_selector('#detail h2');assert p.locator('#calque').input_value()=='routes'
 print('Chapitre, moteur local, recherche et balafre vérifiés')
 for width,height in [(1440,900),(390,844)]:
  p.set_viewport_size({'width':width,'height':height})
  for file in ['index.html','chapitre-i.html','chronologie.html','atlas-vivant.html?an=0&lieu=ports','atlas-vivant.html']:
   p.goto(base+file);p.evaluate('document.fonts.ready');p.wait_for_timeout(600)
   if file.startswith('atlas-'):p.wait_for_selector('#fiches button',state='attached')
   print(width,file,p.title(),p.evaluate('document.documentElement.scrollWidth'),flush=True)
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
   p.screenshot(path=shots/(file.split('.')[0]+('-port' if '?'in file else '')+str(width)+'.png'))
 assert not errors,errors[:12];print('Aucune erreur de page ou de ressource');b.close()
