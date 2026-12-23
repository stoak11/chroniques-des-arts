from pathlib import Path
import re,sys,base64,unicodedata
from weasyprint import HTML
from PIL import Image
from html import escape
import pypdfium2 as pdf
root=Path(__file__).resolve().parents[1];s=Path(sys.argv[1]);d=root/'edition/lectures'/(s.stem+'-lecture');d.mkdir(exist_ok=True)
t,l,*ps=s.read_text().strip().split('\n\n');t=t[2:];l=l.strip('*')
fonts=''.join('@font-face{font-family:'+k+';src:url(data:font/woff2;base64,'+base64.b64encode((root/'wiki'/(k+'.woff2')).read_bytes()).decode()+')}' for k in ['eb','fell','cinzel'])
css='''@page{size:145mm 218mm;background:#fffaf0;margin:17mm 14mm 17mm;@top-center{content:"'''+t+'''";font:8pt cinzel;letter-spacing:1.6pt;color:#89623b}@bottom-center{content:counter(page);font:11pt eb;color:#785737}}@page:first{@top-center{content:none}}body{margin:0;font:13.3pt/1.39 eb;color:#211b16}header{text-align:center;margin:3mm 0 8mm;color:#704128;font:11pt eb}small{font:9pt cinzel;letter-spacing:1.5pt}h1{font:36pt fell;margin:3mm 0 1mm;color:#31251a}p{margin:0;text-indent:1.12em;text-align:justify;hyphens:auto;hyphenate-limit-chars:8 4 3;orphans:2;widows:2}header+p,aside+p,.talk{text-indent:0}.talk{text-align:left;margin:.15em 0;hyphens:none}aside{text-align:center;break-after:avoid;margin:3mm auto;color:#985c32;font:12pt eb}'''
h='<html lang="fr"><title>'+t+'</title><style>'+fonts+css+'</style><body><header><small>Les Chroniques des Arts</small><h1>'+t+'</h1>'+l+'</header>'
for p in ps:
 if p=='***':h+='<aside>⁂</aside>';continue
 p=re.sub(' ([?!;:])',r' \1',p).replace('— ','— ').replace('« ','« ').replace(' »',' »');h+=('<p class="talk">' if p.startswith('—') else '<p>')+escape(p)+'</p>'
out=d.with_suffix('.pdf');HTML(string=h).write_pdf(out);book=pdf.PdfDocument(out);sheet=Image.new('RGB',(1100,335*((len(book)+4)//5)),'gray');alltext=''
for i,page in enumerate(book):
 im=page.render(scale=2.8,fill_color=(255,250,240,255)).to_pil();im.save(d/f'{i+1:02}.png');sheet.paste(im.resize((218,331)),(220*(i%5),335*(i//5)));x=page.get_textpage().get_text_range();alltext+=x if not i else x.rsplit('\n',2)[0]
 if i==0:im.resize((580,872)).save(d/'debut.jpg',quality=94)
sheet.save(d/'pages.jpg',quality=94);print(out,len(book),len(x));norm=lambda x:''.join(c for c in unicodedata.normalize('NFKC',x).lower() if c.isalpha());a,b=norm(''.join(ps)),norm(alltext);print(len(a),len(b),a in b);assert a in b
