from pathlib import Path
from weasyprint import HTML
import pypdfium2 as pdf
from PIL import Image
r=Path(__file__).resolve().parents[1];o=r/'edition/lectures/arts-04';o.mkdir(exist_ok=True,parents=True)
def get(s):return [l.split('|') for l in (r/f'docs/rpg-{s}.txt').read_text().splitlines()]
classes=get('profils-03')[:6];stories=get('arts-04');assert len(classes)==len(stories)==6
h='''<meta charset=utf-8><style>@page{size:178mm 327mm;margin:9mm;background:#f7efdc;@bottom-center{content:'CHRONIQUES DES ARTS   /   ESSAI PRIVÉ 04     •     ' counter(page);font:10px sans-serif;color:#774b34}}body{margin:0;color:#31241d;font:18px/1.16 EB Garamond}section{break-before:page}header{text-align:center;background:#302620;color:#f5d99c;padding:10px}h1{font:35px IM Fell English;margin:4px 0}small,b{font:bold 11.5px sans-serif;letter-spacing:.6px}h2{color:#862c23;font:24px EB Garamond;margin:10px 0 3px}p{margin:6px 0}blockquote{border-left:3px solid #aa8042;padding:5px 12px;margin:8px 0;font:italic 20px/1.12 EB Garamond}article{background:#fffaf0;padding:7px 12px;border-top:2px solid #a88041;margin:9px 0}b,strong{color:#862c23}aside{color:#225349;border-top:1px solid #457567;padding:6px 0}aside b{color:#225349}footer{font-size:16px;line-height:1.13}em{color:#72502d}</style>'''
for k,(row,story) in enumerate(zip(classes,stories),1):
 n,att,kit,init,*rest=row;q,scene,lore,play,dilemma,growth,role=story;m,g,limit,sig,bonus=rest[9:];h+=f'<section><header><small>{role.upper()}</small><h1>{n}</h1><i>{q}</i></header><blockquote>{scene}</blockquote><p>{lore}</p><h2>À ta table</h2>{play}<p><b>DÉPART · {att.upper()}</b> {kit}.</p><article><b>I · INITIÉ +1</b> {init}<p><em>Choisis une voie. Praticien +2 puis Expert +3 dans la même branche.</em></p>'
 for i in range(0,9,3):
  a,u,v=rest[i:i+3];h+=f'<p><strong>{a} · II</strong> {u} <strong>III</strong> {v}</p>'
 h+=f'<p><b>IV · MAÎTRE</b> {m}</p><p><b>V · GRAND MAÎTRE</b> {g}</p></article><p>{limit}</p><h2>Au passage du bac</h2><p>{dilemma}</p><p><em>{growth}</em></p><aside><b>ÉCHOS DYNASTIQUES</b> Dès ton palier III, un successeur formé reconnaît sans jet {sig}. Au IV, il débloque +2 pour {bonus}, une fois par scène, sans cumul. Au V, il peut reprendre ton geste de Maître sans le +3, avec initiation et coûts requis.</aside><footer>Essai · d20 + {att} + bonus du geste sous pression. IV et V : +3, chacun une fois par scène. Les Échos s’inscrivent dans la chronique ; ils ne transmettent pas l’Art.</footer></section>'
f=o/'Classes-Arts.pdf';HTML(string=h).write_pdf(f);d=pdf.PdfDocument(f);print(len(d));sheet=Image.new('RGB',(1200,1470),'white')
for i in range(len(d)):
 page=d[i];text=page.get_textpage().get_text_range();print(i+1,len(text),text[-78:]);im=page.render(scale=2.5).to_pil();im.save(o/f'{i+1}.png');im.thumbnail((400,735));sheet.paste(im,(400*(i%3),735*(i//3)))
 assert len(d)!=6 or (classes[i][0] in text and 'DYNASTIQUES' in text and 'transmettent' in text)
sheet.save(o/'vue.jpg',quality=94);assert len(d)==6