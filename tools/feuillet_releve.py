from feuillet_nouvelle import *
from playwright.sync_api import sync_playwright
from hashlib import sha256
from bs4 import BeautifulSoup
from urllib.request import urlopen
import sys, shutil
out=ROOT/'edition/lectures';site=ROOT/'wiki-v2';live='https://wie-be80.stanislasbanaszuk.com/codex/'
mode=sys.argv[1]; docs={}; expected=(out/'huit-v1/sources.txt').read_text()
for key,name,plate in [('releve','la-releve','siege')]:
 s=ROOT/'data/roman/la-releve.md';t,l,text=s.read_text().split('\n\n',2);assert s.read_text()==(ROOT/'data/.backup/releve-1608/la-releve.md').read_text().replace('— Vous êtes un des onze ?', '— Vous êtes un des onze qu’il a rachetés ?')
 n=name+'.html';h=build(s,t[2:],l.strip('*'),'Les Chroniques des Arts',plate+'.webp','Nouvelle').replace('<small>Les Chroniques des Arts · Feuillet de lecture</small>','<small><a style="color:inherit" href="carnets.html">Retour aux Carnets de cendre</a></small>').replace('</style>','@media(max-width:680px){.cahier .frontispice>div{padding:30px 16px}.cahier .frontispice{display:block}.cahier .frontispice img{opacity:.35}.cahier .frontispice h1{font-size:36px}}</style>')
 assert [p.get_text() for p in BeautifulSoup(h,'html.parser').select('.roman p')]==[p.get_text() for p in BeautifulSoup(markdown(text),'html.parser').select('p')]
 if mode=='test':(out/n).write_text(h);(site/n).write_text(h)
 assert (site/n).read_text()==h;docs[n]=t[2:]
if mode=='publish':
 for n in docs:assert not (WIKI/n).exists()
 for n in docs:shutil.copyfile(site/n,WIKI/n)
if mode=='publish':sys.exit()
with sync_playwright() as pw:
 b=pw.webkit.launch();pg=b.new_page();base=live if mode=='live' else site.as_uri()+'/'
 if mode=='live':
  for n in [*docs,'carnets.html']:
   res=urlopen(base+n);assert res.status==200 and res.read()==(site/n).read_bytes();print(base+n,res.status)
 for w in (320,390,1366):
  pg.set_viewport_size({'width':w,'height':740});pg.goto(base+'carnets.html');pg.set_default_timeout(4500)
  for n,title in docs.items():
   pg.locator(f'a[href="{n}"]').first.click();pg.wait_for_url('**/'+n);pg.evaluate('document.fonts.ready');assert pg.locator('h1').inner_text()==title and pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1 && document.images[0].naturalWidth>0');print(w,title,pg.locator('.roman p').count());
   if w==390:pg.screenshot(path=str(out/(n+'.png')))
   assert pg.locator('.roman p').all_text_contents()==[el.get_text() for el in BeautifulSoup(markdown(text),'html.parser').select('p')];pg.locator('small a').click();pg.wait_for_url('**/carnets.html')
 b.close()