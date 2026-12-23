from feuillet_nouvelle import build,ROOT
from pathlib import Path
from weasyprint import HTML
import pypdfium2 as pdf
from PIL import Image
import sys
for arg in sys.argv[1:]:
 s=Path(arg); title,lieu,*_=s.read_text().split('\n\n'); d=ROOT/'edition/lectures'/s.stem;d.mkdir(exist_ok=True)
 h=build(s,title[2:],lieu.strip('*'),'Les Chroniques des Arts','siege.webp' if s.stem=='la-releve' else 'chantier.webp','Première lecture')
 style="""@page{size:150mm 215mm;margin:13mm 13mm 16mm;background:#faf4e6;@bottom-center{content:counter(page);font:11pt eb;color:#876536}}@media print{body,main,main article.cahier,.cahier .roman{margin:0;padding:0;background:none;max-width:none}.cahier .frontispice{display:block;min-height:0;margin:0 0 6mm;text-align:center}.cahier .frontispice>div{padding:6mm}.cahier .frontispice h1{font:26pt fell;text-align:center;margin:2mm}.cahier .lieu{font:12pt eb}small,.frontispice img,.notice{display:none}.cahier .roman,.cahier .roman p{font:12pt/1.26 eb;text-align:justify;hyphens:auto;widows:2;orphans:2}.cahier .roman p{margin:0 0 .24em}.cahier .roman hr{margin:4mm auto;width:22mm;height:0;border:0;border-top:1px solid #aa824a;break-after:avoid}.cahier .fin{margin:2mm;font-size:17pt}}"""
 h=h.replace('</style>',style+'</style>');d.with_suffix('.html').write_text(h);out=d.with_suffix('.pdf');HTML(string=h).write_pdf(out);doc=pdf.PdfDocument(out);print(out,len(doc)); sheet=Image.new('RGB',(960,345*((len(doc)+3)//4)),'gray')
 for i,page in enumerate(doc):
  im=page.render(scale=3).to_pil();im.save(d/f'{i+1:02}.png');sheet.paste(im.resize((238,342)),(240*(i%4),345*(i//4)))
 sheet.save(d/'planche.jpg')
