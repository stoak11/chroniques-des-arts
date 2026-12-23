from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,os,pypdfium2 as pdf
from weasyprint import HTML
os.chdir(Path(__file__).parent)
r=Path('../../..'); m=Image.open(r/'edition/atlas/relief.webp').convert('RGB');d=ImageDraw.Draw(m);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',69)
for v in json.loads((r/'data/simulation/terres/registre.json').read_text())['veins']:d.line([(x*3,y*3) for x,y in v],'#eab857',10)
for l,(x,y) in zip('ABCDEFGHI',[(740,180),(612,68),(680,225),(628,300),(132,204),(316,412),(380,404),(516,524),(532,556)]):
 x*=3;y*=3;d.ellipse((x-51,y-51,x+51,y+51),'#133930','#ffedc2',6);d.text((x,y),l,font=font,fill='white',anchor='mm')
m.save('carte.jpg',quality=94)
css="""@page{size:160mm 247mm;margin:13mm 13mm 16mm;background:#faf5e8;@bottom-center{content:'CHRONIQUES DES ARTS    /    PAYS ET FACTIONS     •     ' counter(page);font:8pt DejaVu Sans;color:#865329}}body{margin:0;color:#241e19;font:12.4pt/1.19 'EB Garamond'}section{break-before:page}header{border-bottom:1pt solid #b18b55;padding-bottom:6pt;letter-spacing:1pt;color:#875425;font:8pt DejaVu Sans}h1{font-size:24pt;line-height:1.03;color:#20423a;margin:10pt 0 5pt}h2{color:#883925;font-size:14.4pt;line-height:1.06;margin:10pt 0 2pt}p{margin:0 0 4pt}i{display:block;color:#385049;margin:5pt 0 9pt;font-size:13.2pt}aside{padding:7pt 9pt;background:#ece3ce;border-left:2pt solid #986437;margin-top:10pt;font-size:11.5pt}img{width:100%;display:block;margin:5pt 0}section:first-child{font-size:11.4pt}section:first-child h2{margin-top:5pt}section:first-child aside{font-size:10pt}section:first-child i{font-size:11pt} """
s='<style>'+css+'</style>'
for j,t in enumerate(Path('pays.txt').read_text().strip().split('%')):
 a,b,*ls=t.strip().splitlines();s+=f'<section><header>LES CHRONIQUES DES ARTS　 /　 PROPOSITIONS　 •　 {j+1:02}</header><h1>{a}</h1><i>{b}</i>'
 for l in ls:
  if l=='@carte':s+='<img src="carte.jpg">';continue
  k={'#':'h2','!':'aside'}.get(l[:1],'p');s+=f'<{k}>{l.lstrip("#!")}</{k}>'
 s+='</section>'
HTML(string=s,base_url=os.getcwd()).write_pdf('Pays-et-factions.pdf');doc=pdf.PdfDocument('Pays-et-factions.pdf');print(len(doc));board=Image.new('RGB',(1400,1623),'white')
for i,p in enumerate(doc):
 im=p.render(scale=2.6).to_pil();im.save(f'p{i+1:02}.jpg',quality=91);im.thumbnail((350,541));board.paste(im,(350*(i%4),541*(i//4)))
board.save('pages.jpg',quality=90)
