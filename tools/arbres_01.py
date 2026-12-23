from pathlib import Path
from weasyprint import HTML
import pypdfium2 as pdf
from PIL import Image
root=Path(__file__).resolve().parents[1]
out=root/'edition/lectures/arbres-01';out.mkdir(exist_ok=True,parents=True)
s=(root/'docs/rpg-arbres-01.txt').read_text().splitlines()
h='''<meta charset=utf-8><style>@page{size:165mm 273mm;margin:10mm;background:#f7efd9}body{margin:0;font:16px/1.14 EB Garamond;color:#28211b}section{break-before:page}header{text-align:center;background:#30251e;color:#f6dfac;padding:10px}small,b{font:bold 11px sans-serif;letter-spacing:1px}h1{margin:3px;font:32px IM Fell English}aside{text-align:center;border:1px solid #aa8853;padding:7px;background:#fff9eb}span{color:#802c22;font-weight:bold}table{border-spacing:10px 0;width:100%;table-layout:fixed}td{vertical-align:top;padding:7px 8px;border-top:2px solid #ab8750;background:#fffbef}h3{margin:3px 0;font-size:19px;color:#802c22}b{color:#705329}footer{margin:10px 0;padding:9px;border-left:3px solid #8a3022;font-style:italic;font-size:17px}p{margin:8px 0}svg{display:block;margin:auto}</style>'''
for i in range(4):
 name,test,story=s[i*4].split('|');a,b=[x.split('|') for x in s[i*4+1:i*4+3]]
 h+=f'''<section><header><small>CHRONIQUES DES ARTS　 /　 ARBRES COMMUNS　 0{i+1}</small><h1>{name}</h1></header><p>Essai · Lancez 1d20 + attribut + le meilleur bonus applicable. Choisissez une branche après le tronc. Lisez chaque colonne de haut en bas.</p><aside><b>INITIÉ　·　TRONC COMMUN</b><br><span>+1</span> {test}<br><i>Dynastie · {story}</i></aside><svg width="500" height="20"><path d="M250 0V10H112V20M250 10H388V20" stroke="#98733e" fill="none"/></svg><table>'''
 for j,rank in enumerate(['PRATICIEN','EXPERT','MAÎTRE','GRAND MAÎTRE']):
  h+='<tr>'
  for x in [a,b]:
   attr=x[1].split(':')[0].strip();txt=[f'<h3>{x[0]}</h3><span>+2</span> {x[1]}<br><i>Passif transmis · {x[2]}</i>',f'<h3>{x[3]}</h3><span>+3 {attr}</span> · {x[4]}<br><i>Technique transmise · {x[5]}</i>',f'<h3>{x[6]}</h3>{x[7]}',x[8]][j]
   h+=f'<td><b>{rank} · {("HÉRITAGE" if j>1 else "JET")}</b><br>{txt}</td>'
  h+='</tr>'
 h+='</table><footer>'+s[i*4+3]+'</footer><p>'+['Les jets restent au personnage. La chronique du joueur conserve tous les héritages ; un successeur peut mobiliser un effet transmis sans acheter la branche. Aucun échange avec un Tisserrand.','Essai : une manœuvre offensive remplace les dégâts. Test contre la Défense adverse. Une riposte est une attaque ordinaire. Chaque actif de maîtrise est utilisable une fois par scène.','Un tir préparé demande une action de visée avant le tir. La couverture remplace les dégâts. L’avantage fait garder le meilleur de deux dés, sans se cumuler avec un second avantage.','L’héritage de maîtrise reste acquis même sans descendance. Un ami formé peut le mobiliser. Un souvenir personnel lié à une aventure commune reste distinct de ce déblocage.'][i]+'</p></section>'
f=out/'Arbres.pdf';HTML(string=h).write_pdf(f);d=pdf.PdfDocument(f);print(len(d));assert len(d)==4
sheet=Image.new('RGB',(1000,1460),'white')
for i in range(4):
 page=d[i];im=page.render(scale=2.6).to_pil();im.save(out/f'{i+1}.png');im.thumbnail((500,730));sheet.paste(im,(500*(i%2),730*(i//2)));print(page.get_textpage().get_text_range()[-48:])
sheet.save(out/'vue.jpg',quality=92)