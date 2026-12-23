from pathlib import Path
from weasyprint import HTML
from html import escape
import pypdfium2 as pdf
from PIL import Image
r=Path(__file__).resolve().parents[1];o=r/'edition/lectures/bac-campagne';o.mkdir(parents=True,exist_ok=True)
css='''<meta charset=utf-8><style>@page{size:A4;margin:18mm;background:#faf6ea;@bottom-center{content:'LES CHRONIQUES DES ARTS    /    LE BAC DES ABSENTS      •      ' counter(page);font:10px sans-serif;color:#674530}}body{margin:0;font:20px/1.26 EB Garamond,serif;color:#2d231d}section{break-before:page}small{font:bold 12px sans-serif;letter-spacing:1px;color:#31584b}h1{font:38px IM Fell English,serif;color:#762e20;margin:8px 0 18px;border-bottom:2px solid #ad8855}h2{font:bold 19px EB Garamond;color:#79321f;margin:15px 0 3px}p{margin:6px 0}blockquote{margin:12px 0;padding:11px 16px;border-left:4px solid #34584a;color:#24463b;font-style:italic;background:#eef0df}aside{background:#eddfc3;padding:12px;margin:12px 0;font-size:18px}</style>'''
for dest in ['MJ','Joueurs']:
 blocks=(r/f'docs/bac-{dest}.txt').read_text().strip().split('%');h=css+'<title>Le bac des absents · '+dest+'</title>'
 for part in blocks:
  title,sub,*lines=part.strip().splitlines();h+=f'<section><small>{sub}</small><h1>{title}</h1>'
  for l in lines:
   tag={'#':'h2','>':'blockquote','!':'aside'}.get(l[0],'p');h+=f'<{tag}>{escape(l if tag=="p" else l[1:])}</{tag}>'
  h+='</section>'
 f=o/f'Le-bac-des-absents-{dest}.pdf';HTML(string=h).write_pdf(f);d=pdf.PdfDocument(f);print(dest,len(d),len(blocks));sheet=Image.new('RGB',(900,((len(d)+2)//3)*428),'white')
 for i,pg in enumerate(d):
  im=pg.render(scale=1.7).to_pil();im.save(o/f'{dest}-{i+1}.jpg',quality=92);im.thumbnail((300,426));sheet.paste(im,(i%3*300,i//3*428));print(i+1,pg.get_textpage().get_text_range()[:34])
 sheet.save(o/f'{dest}.jpg',quality=95);assert len(d)==len(blocks)
