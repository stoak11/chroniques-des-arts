from pathlib import Path
from weasyprint import HTML
import pypdfium2 as pdf
from PIL import Image
r=Path(__file__).resolve().parents[1];o=r/'edition/lectures/arbres-02';o.mkdir(exist_ok=True,parents=True)
s=(r/'docs/rpg-arbres-02.txt').read_text().splitlines(); groups=[(s[i],[l.split('|') for l in s[i+1:i+4]]) for i in range(0,len(s),4)]
h='''<meta charset=utf-8><style>@page{size:174mm 320mm;margin:8mm;background:#f7efda}body{margin:0;font:17px/1.12 EB Garamond;color:#30241c}section{break-before:page}header{background:#30231c;text-align:center;padding:10px;color:#fae6b8}small,b{font:bold 11px sans-serif;letter-spacing:.7px}h1{font:31px IM Fell English;margin:4px 0}article{background:#fffaf0;padding:9px 13px;margin-top:11px;border-top:2px solid #ad8041}h2{font:bold 24px EB Garamond;color:#802b22;margin:0 0 4px}b{color:#873a2b}h2 b{float:right;margin-top:8px}table{width:100%;table-layout:fixed;border-spacing:0;margin:5px 0;background:#eee4cf}td{vertical-align:top;padding:5px 8px}td+td{border-left:3px solid #fffaf0}i{color:#305850}p{margin:4px 0}a{color:#30241c;text-decoration:none;display:block;padding:7px;border-bottom:1px solid #bc9c66;font-size:19px}a b{font-size:13px}aside{margin:13px 0;line-height:1.23}strong{color:#832e23}</style><section><header><small>LES CHRONIQUES DES ARTS   /   ESSAI PRIVÉ  02</small><h1>Les compétences communes</h1>Personnages et PNJ · hors Arts et aptitudes de classe</header>'''
for k,(title,rows) in enumerate(groups):h+=f'<a href="#g{k}"><b>0{k+2}  /  {title.upper()}</b><br>'+ '  ·  '.join(x[0] for x in rows)+'</a>'
h+='''<aside><h2>Ce que tu choisis de faire</h2><strong>Initié +1</strong> ouvre le geste de départ. Choisis ensuite une colonne : <strong>Praticien +2</strong>, puis <strong>Expert +3</strong> dans cette branche. Les deux chemins mènent à <strong>Maître</strong>, puis <strong>Grand maître</strong> : deux actions personnelles, chacune une fois par scène à +3. Les anciens gestes restent disponibles avec leur propre bonus.</aside><aside><strong>En cas de risque</strong> · 1d20 + attribut indiqué + bonus du seul geste tenté, contre 12, 16 ou 20 selon la difficulté, ou la Défense adverse. Les textes décrivent une réussite. En combat, prépare une réaction avec ton action ; une manœuvre remplace les dégâts sauf frappe explicite. Hors combat, prends le temps et les outils nécessaires.</aside><aside><h2>Ce qui reste à la dynastie</h2><strong>Expert</strong> · Un successeur reconnaît sans jet un détail familier si son histoire le justifie. Les exemples en vert sont libres : choisis l’équivalent à ta table. <strong>Maître</strong> · Transmets un geste d’Expert de ta branche. <strong>Grand maître</strong> · Tu peux transmettre à la place ton action de Maître. L’héritier joue le geste sans le bonus personnel, avec ses propres moyens. La chronique garde tous les acquis ; aucun transfert avec un Tisserrand.</aside><i>Proposition de jeu, non testée. Un héritage ne donne ni classe ni Art.</i></section>'''
names=set();acts=set()
for k,(title,rows) in enumerate(groups):
 h+=f'<section id="g{k}"><header><small>LES CHRONIQUES DES ARTS  /  0{k+2}  ·  ESSAI PRIVÉ</small><h1>{title}</h1>Initié +1 → Praticien +2 → Expert +3 → Maître → Grand maître</header>'
 for x in rows:
  name,attr,start,a,u,v,b,w,y,m,g,t=x;names.add(name);acts.update([start,u,v,w,y,m,g]);h+=f'<article><h2><b>{attr.upper()}</b>{name}</h2><b>INITIÉ +1</b>  {start}<table><tr>'
  for z,i,j in [(a,u,v),(b,w,y)]:h+=f'<td><b>{z.upper()}</b><p><strong>+2</strong> {i}</p><strong>+3</strong> {j}</td>'
  h+=f'</tr></table><p><b>MAÎTRE</b>  {m}</p><p><b>GRAND MAÎTRE</b>  {g}</p><i>Écho possible · {t}.</i></article>'
 h+='</section>'
f=o/'Competences.pdf';doc=HTML(string=h).render();print(len(names),len(acts),len(doc.pages),len(set(l[1] for l in doc.pages[0].links)));assert len(doc.pages)==10 and len(names)==27 and len(acts)==189;doc.write_pdf(f);d=pdf.PdfDocument(f)
for i in range(10):
 if i%5==0:sheet=Image.new('RGB',(1800,665),'white')
 pg=d[i];im=pg.render(scale=2.45).to_pil();im.save(o/f'{i+1}.png');im.thumbnail((360,665));sheet.paste(im,(360*(i%5),0));print(i+1,pg.get_textpage().get_text_range()[-25:]);
 if i%5==4:sheet.save(o/f'vue{i}.jpg',quality=92)
