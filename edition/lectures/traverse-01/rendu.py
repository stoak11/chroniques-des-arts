from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,os,pypdfium2 as pdf
from weasyprint import HTML
os.chdir(Path(__file__).parent)
from pathlib import Path
import json
for y in [40,45]:
 s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 158"><rect width="600" height="158" fill="#f0e7d1" stroke="#855a35"/><g stroke="#9d9074" stroke-width="0.7">'
 for x in range(4,598,16):
  for z in range(116,155,7):s+=f'<path d="M{x} {z}q4 -3 8 0t7 0"/>'
 s+='</g><path d="M85 76H504M315 76V122M504 76V122" stroke="#8e452b" stroke-width="3" fill="none"/><g text-anchor="middle" font-family="EB Garamond" font-size="17" fill="#22392f">'
 def box(x,z,w,t):return f'<rect x="{x-w/2}" y="{z-19}" width="{w}" height="28" fill="#faf5e8" stroke="#553b27"/><text x="{x}" y="{z}">{t}</text>'
 s+=f'<text x="300" y="23">LE COMPTOIR   •   AN {y}   /   '+('LES CLEFS' if y==40 else 'SI LES DAMES ONT GAGNÉ')+'</text>'
 for x,z,w,t in [(84,81,148,'Bassin-Vieux'),(212,81,70,'Cour'),(330,81,125,'Chez Iven' if y==40 else 'Mur neuf'),(506,81,134,'Greniers'),(315,136,128,'La Grive'),(504,136,148,'Port-Salé'),(330,48,124,'Refuge')]:s+=box(x,z,w,t)
 s+='<path d="M330 57v5 M380 130h50" stroke="#20423a" stroke-width="2" stroke-dasharray="5 3"/><text x="102" y="136">Mer • schéma</text></g></svg>'
 Path(str(y)+'.svg').write_text(s)

css="""@page{size:160mm 247mm;margin:13mm 13mm 16mm;background:#faf5e8;@bottom-center{content:'CHRONIQUES DES ARTS    /    LES ANNÉES JOUABLES     •     ' counter(page);font:8pt DejaVu Sans;color:#865329}}body{margin:0;color:#241e19;font:12.4pt/1.19 'EB Garamond'}section{break-before:page}header{border-bottom:1pt solid #b18b55;padding-bottom:6pt;letter-spacing:1pt;color:#875425;font:8pt DejaVu Sans}h1{font-size:24pt;line-height:1.03;color:#20423a;margin:10pt 0 5pt}h2{color:#883925;font-size:14.4pt;line-height:1.06;margin:10pt 0 2pt}p{margin:0 0 4pt}i{display:block;color:#385049;margin:5pt 0 9pt;font-size:13.2pt}aside{padding:7pt 9pt;background:#ece3ce;border-left:2pt solid #986437;margin-top:10pt;font-size:11.5pt}img{width:100%;display:block;margin:5pt 0}section:first-child{font-size:12.4pt}section:first-child h2{margin-top:5pt}section:first-child aside{font-size:10pt}section:first-child i{font-size:11pt} """
s='<style>'+css+'</style>'
for j,t in enumerate(Path('pays.txt').read_text().strip().split('%')):
 a,b,*ls=t.strip().splitlines();s+=f'<section><header>LES CHRONIQUES DES ARTS　 /　 PROPOSITIONS　 •　 {j+1:02}</header><h1>{a}</h1><i>{b}</i>'
 for l in ls:
  if l.startswith('@'):s+='<img src="'+('40' if j==0 else '45')+'.svg">';continue
  k={'#':'h2','!':'aside'}.get(l[:1],'p');s+=f'<{k}>{l.lstrip("#!")}</{k}>'
 s+='</section>'
book=HTML(string=s,base_url=os.getcwd()).render();assert len(book.pages)==6,len(book.pages)
for name,ps in [('Joueurs',book.pages[:2]),('Meneur',book.pages[2:])]:book.copy(ps).write_pdf(name+'.pdf')
book.write_pdf('Le-pain-de-la-traverse.pdf');doc=pdf.PdfDocument('Le-pain-de-la-traverse.pdf');print(len(doc));board=Image.new('RGB',(1050,1082),'white')
for i,p in enumerate(doc):
 im=p.render(scale=2.6).to_pil();im.save(f'p{i+1:02}.jpg',quality=91);im.thumbnail((350,541));board.paste(im,(350*(i%3),541*(i//3)))
board.save('pages.jpg',quality=90)