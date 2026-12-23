"""Régression : texte et mesures lisibles sur la fiche de droite, même en grand écran."""
import os,sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
from io import BytesIO
base=sys.argv[1].rstrip('/')+'/'
shots=Path(sys.argv[2]);shots.mkdir(exist_ok=True,parents=True)
probe='''() => {
 const panel=document.querySelector('#fiche');
 const light=c=>c.match(/[0-9.]+/g).slice(0,3).map(x=>+x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((v,x,i)=>v+x*[.2126,.7152,.0722][i],0);
 const nodes=[...panel.querySelectorAll('#detail *')].filter(e=>e.getClientRects().length&&[...e.childNodes].some(c=>c.nodeType===3&&c.textContent.trim()));
 const ratio=e=>{let t=e;while(getComputedStyle(t).backgroundColor==='rgba(0, 0, 0, 0)')t=t.parentElement;
 const a=light(getComputedStyle(e).color), b=light(getComputedStyle(t).backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
 const scores=nodes.map(e=>[+ratio(e).toFixed(2),e.localName,e.textContent.slice(0,18)]).sort((a,b)=>a[0]-b[0]);
 return {min:scores[0],overflow:panel.scrollWidth-panel.clientWidth,body:parseFloat(getComputedStyle(panel.querySelector('.feuillet p')).fontSize),measure:parseFloat(getComputedStyle(panel.querySelector('.registre strong')).fontSize)};
}'''
with sync_playwright() as pw:
 chrome=os.environ.get('CHROME',os.environ['TMPDIR']+'/chromium')
 b=pw.chromium.launch(executable_path=chrome,args=['--no-sandbox']) if Path(chrome).is_file() else pw.webkit.launch()
 errors=[]
 for width,height,scale in [(2560,1186,1.5),(1440,900,1),(390,844,1),(320,690,1)]:
  p=b.new_page(viewport={'width':width,'height':height},device_scale_factor=scale, color_scheme='dark' if width!=1440 else 'light')
  p.on('pageerror',lambda e: errors.append(str(e)))
  p.goto(base+'atlas-vivant.html?ev=h046');p.wait_for_selector('#detail h2',state='attached');p.evaluate('document.fonts.ready')
  if width<=850:p.locator('#ouvrir').click()
  panel=p.locator('#fiche');panel.wait_for();assert panel.locator('h2').inner_text()=='Le grand exode'
  img=Image.open(BytesIO(panel.screenshot(path=shots/f'fiche-{width}.png'))).convert('L')
  x=int(8*scale);delta=ImageStat.Stat(img.crop((x,img.height//2,x+4,img.height-10))).stddev[0]
  res=p.evaluate(probe);print(width,'fiche',res,'écart-type du fond',round(delta,1))
  assert delta<5,'Le grain brouille les lettres et les chiffres'
  assert 'Simulation' in panel.locator('.registre').inner_text() and 'Population du bassin' in panel.locator('figcaption').inner_text()
  assert '−4010' in panel.locator('.periode').inner_text()
  assert 'aucun mouvement' in panel.locator('.periode').inner_text()
  assert panel.locator('.bornes').count()==1 and panel.locator('.bornes').inner_text().endswith(panel.locator('.registre strong').first.inner_text())
  assert res['min'][0]>=7 and res['measure']>=18 and res['body']>=19, res
  for code in ['h046','h104','h145','h014']:
   if code!='h046':p.locator('#fiches button[data-id='+code+']').evaluate('(e)=>e.click()')
   if width<=850 and not panel.is_visible():p.locator('#ouvrir').click()
   p.locator('#detail details').evaluate_all('els=>els.forEach(e=>e.open=true)');res=p.evaluate(probe)
   assert res['overflow']<=1 and res['min'][0]>=7,(code,res)
   assert panel.evaluate('(e)=>{e.scrollTop=e.scrollHeight;return e.querySelector(".feuillet>small:last-child").getBoundingClientRect().bottom<=e.getBoundingClientRect().bottom+1}')
  if width<=850:p.locator('#fiche .fermer').click();assert not panel.is_visible()
  p.close()
 assert not errors, errors
 b.close()
