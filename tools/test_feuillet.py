"""Tester l'épreuve privée et l'absence d'effet sur la version de lecture."""
from pathlib import Path
from feuillet import feuille,ROOT,REC
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
import os
source=REC/'essais'/'chapitre-i-v2.md'
original=feuille()
assert source.is_file(), 'Aucune proposition privée'
texte=source.read_text(); preuve=feuille(source)
assert 'Épreuve privée · II' in preuve and 'Épreuve privée · II' not in original
assert len(texte.split())>len((REC/'chapitre-i.md').read_text().split())
parsed=BeautifulSoup(preuve,'html.parser')
assert not parsed.select('a,script,link') and all(e['src'].startswith('data:')for e in parsed.select('img'))
paragraphes=[p.strip() for p in texte.split('\n\n') if p.strip() not in ('','* * *')]
assert paragraphes==[p.text for p in parsed.select('.roman p')]
assert paragraphes[-1] not in original and original==feuille()
with TemporaryDirectory() as tmp, sync_playwright() as pw:
 f=Path(tmp)/'epreuve.html';f.write_text(preuve)
 b=pw.chromium.launch(executable_path=os.environ['TMPDIR']+'/chromium',args=['--no-sandbox'])
 for width in [390,1440]:
  p=b.new_page(viewport={'width':width,'height':930},offline=True);p.goto(f.as_uri());p.evaluate('document.fonts.ready');assert p.evaluate('document.documentElement.scrollWidth <= innerWidth && document.images[0].naturalWidth>0')
  p.screenshot(path=Path(os.environ['TMPDIR'])/f'teve-{width}.png');p.evaluate('scrollTo(0,document.body.scrollHeight)');assert p.locator('.roman p').last.inner_text()==paragraphes[-1];p.close()
 b.close()
print(len(texte.split()),'mots,',len(paragraphes),'paragraphes, HTML autonome, version publique distincte, 390 et 1440 px OK')
