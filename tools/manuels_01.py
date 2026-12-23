from pathlib import Path
from weasyprint import HTML
from PIL import Image
import pypdfium2 as pdf
r=Path(__file__).resolve().parents[1];o=r/'edition/lectures/manuels-01';o.mkdir(exist_ok=True,parents=True)
css='''<meta charset=utf-8><style>@page{size:A4;margin:17mm 18mm 18mm;background:#fcf8ec;@bottom-center{content:'LES CHRONIQUES DES ARTS    /    ÉPREUVE DE TABLE 01      •      ' counter(page);font:10px sans-serif;color:#724928}}body{margin:0;color:#30251e;font:21px/1.26 EB Garamond}section{break-before:page}header{text-align:center;color:#ffe8b6;padding:18px;background:#33271e;border-bottom:4px double #bf9352}h1{font:40px IM Fell English;margin:7px 0}small,b{font:bold 12px sans-serif;letter-spacing:1px}h2{font:26px IM Fell English;color:#832c21;margin:18px 0 6px}p{margin:10px 0}blockquote{font:italic 23px/1.18 EB Garamond;margin:16px 0;padding:5px 18px;border-left:3px solid #ab7738}aside{padding:12px 15px;background:#eee7d4;margin:12px 0;color:#254b45;border-top:1px solid #998151}table{width:100%;table-layout:fixed;border-spacing:5px 4px}td{font:17px EB Garamond;border-bottom:1px solid #8b7756;vertical-align:top}label{display:block;font:bold 10px sans-serif;color:#803728;text-transform:uppercase;margin:3px 0}input,div{font:16px sans-serif;height:25px;width:100%;padding:1px;border:none;box-sizing:border-box}form{font-size:17px}form h2{margin:10px 0 2px;font-size:22px}form header{background:white;color:#4d2c1d;padding:6px}form h1{font-size:31px}</style>'''
def head(n,s):return f'<section><header><small>LES CHRONIQUES DES ARTS</small><h1>{n}</h1><i>{s}</i></header>'
pre=[('Mira','Passeuse · Sans-Art','22',[1,2,2,1,2,1,1],6,['Batellerie · Dextérité · accoster malgré le courant','Lecture des courants · Intellect · sonder la dérive','Armes d’hast · Force · retenir un passage à 3 m','Médecine · Intellect · stabiliser au contact','Négociation · Charisme · obtenir une condition','Comptabilité · Intellect · retrouver une ligne manquante'],'Gaffe, corde de 20 m, linge, registre','La concession de mon maître dépend de moi.'),('Éloi','Sorcier · apprenti de la Citadelle','21',[1,1,1,1,2,3,1],12,['Sorcellerie · Volonté · imaginer un effet bref','Perception · Intellect · isoler une voix','Artisanat · Dextérité · réparer un outil pour la scène','Athlétisme · Agilité · franchir un obstacle','Enseignement · Intellect · montrer un geste connu'],'Corde de 20 m, parchemin, craie, outils','Je dois ma formation à une batelière.')]
sheet=Image.new('RGB',(1200,1710),'white');idx=0
for name in ['joueur','mj','fiche','Mira','Eloi']:
 h=css;count=0
 if name in ('joueur','mj'):
  for part in (r/f'docs/manuels-01/{name}.txt').read_text().split('%'):
   title,*lines=part.strip().splitlines();h+=head(*title.split('|'))
   for l in lines:
    tag={'#':'h2','>':'blockquote','!':'aside'}.get(l[0],'p');h+=f'<{tag}>{l if tag=="p" else l[1:]}</{tag}>'
   h+='</section>'
 else:
  blank=name=='fiche';n,prof,age,stats,re,skills,gear,bond=pre[int(name=='Eloi')];assert sum(stats)==10 and len(skills)*4+4*(name=='Eloi')==24
  h+='''<style>@page{background:white;margin:12mm}table{border-spacing:4px 1px}input,div{font-size:14px;height:23px}form h2{margin-top:4px}</style><form>'''+head('Feuille de personnage' if blank else n,'Chronique personnelle' if blank else prof)
  def row(labels,vals):
   global h,count
   h+='<table><tr>'
   for label,v in zip(labels.split('|'),vals):
    count+=1;cell=f'<input type="text" name="champ{count}" title="{label}">' if blank else f'<div>{v}</div>';h+=f'<td><label>{label}</label>{cell}</td>'
   h+='</tr></table>'
  row('Nom|Profil|Âge civil / physique',[n,prof.split(" · ")[0],age+' / '+age]);row('Force|Agilité|Dextérité|Endurance|Intellect|Volonté|Charisme',stats);hp=11+2*stats[3];row('PV / max|RE / max|Défense|Affinité|Sensibilité|XP libres',[f'{hp} / {hp}',f'{re} / {re}',10+stats[1],'—','—',0]);h+='<h2>Gestes · attribut, palier et effet</h2>'
  for j in range(6):row('Geste '+str(j+1),['I  +1   '+skills[j] if j<len(skills) else ''])
  h+='<h2>Sur la route</h2>';row('Équipement et provisions',[gear]);row('Pratique, ressource et coût',['La gaffe donne une prise, la corde une amarre.' if name=='Mira' else 'Poussée : 2 RE. Soutien : 4 RE par passe. À sec, dépense tes PV.']);row('Lien et dette',[bond]);row('Blessures et états|Promesse du voyage',['','']);row('Écho débloqué · palier, bénéficiaire, condition et effet',['']);h+='<aside>1d20 + attribut + un geste · 12 / 16 / 20. Par passe : 10 m, une action, une réaction. Aider coûte une action et donne avantage.</aside></section></form>'
 f=o/(name+'.pdf');HTML(string=h).write_pdf(f,pdf_forms=name=='fiche');d=pdf.PdfDocument(f);d.init_forms();print(name,len(d),f.stat().st_size);assert len(d)==(3 if name in ['mj','joueur'] else 1)
 for j in range(len(d)):
  pg=d[j];txt=pg.get_textpage().get_text_range();assert len(txt)>300
  if name=='fiche':
   raw=pdf.raw;assert raw.FPDFPage_GetAnnotCount(pg)==count;print('champs',count);rects=[]
   for k in range(count):
    a=raw.FPDFPage_GetAnnot(pg,k);box=raw.FS_RECTF();assert raw.FPDFAnnot_GetRect(a,box);raw.FPDFPage_CloseAnnot(a);x,y,X,Y=box.left,box.bottom,box.right,box.top;y,Y=sorted((y,Y));assert 0<x<X<pg.get_width() and 0<y<Y<pg.get_height() and Y-y>=12;assert all(X<=l or x>=rr or Y<=b or y>=t for l,b,rr,t in rects);rects.append((x,y,X,Y))
  im=pg.render(scale=2).to_pil();im.save(o/f'{name}{j+1}.png');im.thumbnail((400,570));sheet.paste(im,(idx%3*400,idx//3*570));idx+=1
sheet.save(o/'vue.jpg',quality=94)
