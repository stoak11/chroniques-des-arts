from pathlib import Path
from weasyprint import HTML
from markdown import markdown
from PIL import Image
import pypdfium2 as pdf
from hashlib import sha256
from base64 import b64encode
root=Path(__file__).resolve().parents[1]
d=root/'data/roman/huit-v1';d.mkdir(exist_ok=True)
o=root/'edition/lectures/huit-v1';o.mkdir(exist_ok=True)
arts=['Astrologie','Art lumineux','Art runique','Art naturel','Art du Sang','Sorcellerie','Tisserrands','Éloquence']
keys='astrologie lumineux runique naturel sang sorcellerie tisserrands eloquence'.split()
fonts=''.join('@font-face{font-family:'+x+';src:url(data:font/woff2;base64,'+b64encode((root/'wiki'/(x+'.woff2')).read_bytes()).decode()+')}' for x in ['eb','fell','cinzel'])
css='''@page{size:150mm 215mm;background:#faf5e9;margin:15mm 14mm 16mm;@bottom-center{content:counter(page);color:#845e32;font:11pt eb}@top-center{content:string(titre);font:9pt cinzel;letter-spacing:1pt;color:#845e32}}@page:first{@top-center{content:none}@bottom-center{content:none}}body{margin:0;font:12pt/1.27 eb;color:#241911}header{background:#17252a;color:#f9e3bf;text-align:center;border:3pt double #b58b54;padding:6mm;margin:0 0 6mm}h1,h2{font:25pt fell;margin:2mm 0}h2{string-set:titre content()}small,span{font:10pt cinzel;letter-spacing:1pt;color:#e6bb78}section{break-before:page}p{margin:0 0 .28em;text-align:justify;hyphens:auto;widows:2;orphans:2}hr{margin:4mm auto;width:22mm;border:0;border-top:.6pt solid #99723a;break-after:avoid}a{display:block;text-decoration:none;color:inherit;border-bottom:.5pt solid #c8ae81;padding:2mm 1mm;font:15pt fell}a:after{float:right;content:target-counter(attr(href),page);color:#7a5226;font:14pt eb}span{display:block;color:#825224;font-size:8pt}footer{text-align:center;color:#825224;font:10pt cinzel;margin:6mm}'''
nav='';body='';sigs=[]
for a,k in zip(arts,keys):
 p=d/(k+'.md');src=root/'data/roman/les-petits.md' if k=='astrologie' else next(Path('/home/debian/work').glob('huit-?/'+k+'.md'))
 if not p.exists():p.write_bytes(src.read_bytes())
 t=p.read_text();title,loc,prose=t.strip().split('\n\n',2);title=title[2:];loc=loc.strip('*'); assert len(prose.split())>1500 and '<!--' not in prose
 sigs.append(sha256(t.encode()).hexdigest()+' '+k+' '+title);print(a,title,prose[:100],prose[-100:]);nav+=f'<a href="#{k}"><span>{a}</span>{title}</a>'
 body+=f'<section id="{k}"><header><small>{a}</small><h2>{title}</h2>{loc}</header>'+markdown(prose)+'</section>'
assert len(set(x[:64] for x in sigs))==8
h='<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><title>Les Chroniques des Arts · Huit nouvelles</title><style>'+fonts+css+'</style><body><header><small>Huit nouvelles</small><h1>Les Chroniques des Arts</h1></header>'+nav+'<footer>Première lecture · Atelier privé</footer>'+body+'</body></html>'
file=o/'Les-Chroniques-des-Arts.pdf';doc=HTML(string=h).render();assert len(doc.pages[0].links)==8 or len(set(x[1] for x in doc.pages[0].links))==8
print([(i+1,list(p.anchors)) for i,p in enumerate(doc.pages) if p.anchors]);doc.write_pdf(file);book=pdf.PdfDocument(file);print(len(book),file.stat().st_size);(o/'sources.txt').write_text('\n'.join(sigs)+'\n'+sha256(file.read_bytes()).hexdigest())
for i,page in enumerate(book):
 if i%16==0: sheet=Image.new('RGB',(960,1376),'#999999')
 im=page.render(scale=2.7).to_pil();im.save(o/f'{i+1:02}.jpg',quality=92);sheet.paste(im.resize((238,342)),(240*(i%4),344*((i%16)//4)))
 if i%16==15 or i+1==len(book):sheet.save(o/f'vue{i//16}.jpg',quality=90)
 if len(page.get_textpage().get_text_range())<300:print('courte',i+1)
