from pathlib import Path
from weasyprint import HTML
from PIL import Image
import pypdfium2 as pdf
r=Path(__file__).resolve().parents[1];o=r/'edition/lectures/manuels-02';o.mkdir(exist_ok=True,parents=True)
css='''<meta charset=utf-8><style>@page{size:A4;margin:17mm 18mm 18mm;background:#fcf8ec;@bottom-center{content:'LES CHRONIQUES DES ARTS    /    ÉPREUVE DE TABLE 02      •      ' counter(page);font:10px sans-serif;color:#724928}}body{margin:0;color:#30251e;font:21px/1.26 EB Garamond}section{break-before:page}header{text-align:center;color:#ffe8b6;padding:18px;background:#33271e;border-bottom:4px double #bf9352}h1{font:40px IM Fell English;margin:7px 0}small,b{font:bold 12px sans-serif;letter-spacing:1px}h2{font:26px IM Fell English;color:#832c21;margin:18px 0 6px}p{margin:10px 0}blockquote{font:italic 23px/1.18 EB Garamond;margin:16px 0;padding:5px 18px;border-left:3px solid #ab7738}aside{padding:12px 15px;background:#eee7d4;margin:12px 0;color:#254b45;border-top:1px solid #998151}table{width:100%;table-layout:fixed;border-spacing:5px 4px}td{font:17px EB Garamond;border-bottom:1px solid #8b7756;vertical-align:top}label{display:block;font:bold 10px sans-serif;color:#803728;text-transform:uppercase;margin:3px 0}input,div{font:16px sans-serif;height:25px;width:100%;padding:1px;border:none;box-sizing:border-box}form{font-size:17px}form h2{margin:10px 0 2px;font-size:22px}form header{background:white;color:#4d2c1d;padding:6px}form h1{font-size:31px}</style>'''
def head(n,s):return f'<section><header><small>LES CHRONIQUES DES ARTS</small><h1>{n}</h1><i>{s}</i></header>'
pre=[('Mira','Passeuse · Sans-Art','22',[3,3,4,3,3,2,3],6,['Batellerie · Dextérité · accoster malgré le courant','Lecture des courants · Intellect · sonder la dérive','Armes d’hast · Force · retenir un passage à 3 m','Médecine · Intellect · stabiliser au contact','Négociation · Charisme · obtenir une condition','Comptabilité · Intellect · retrouver une ligne manquante'],'Gaffe · Force +1 (arrêt) · 1d6 · 3 m · 2 mains · charge totale 9/11','La concession de mon maître dépend de moi.'),('Éloi','Sorcier · apprenti de la Citadelle','21',[2,3,3,2,4,5,2],12,['Sorcellerie · Volonté · imaginer un effet bref','Perception · Intellect · isoler une voix','Artisanat · Dextérité · réparer un outil pour la scène','Athlétisme · Agilité · franchir un obstacle','Enseignement · Intellect · montrer un geste connu'],'Bâton · Agilité sans bonus · 1d6 · 2 m · 2 mains · charge totale 9/10','Je dois ma formation à une batelière.')]
sheet=Image.new('RGB',(1200,3420),'white');idx=0
for name in ['joueur','mj','fiche','Mira','Eloi','inventaire']:
 h=css;count=0
 if name in ('joueur','mj'):
  source=(r/f'docs/manuels-02/{name}.txt').read_text()
  if name=='mj':
   source=source.strip()+'%'+(r/'docs/manuels-02/arbitrer.txt').read_text()
   h=h.replace('ÉPREUVE DE TABLE 02','GUIDE MJ 0.6')
  for part in source.split('%'):
   title,*lines=part.strip().splitlines();h+=head(*title.split('|'))
   for l in lines:
    tag={'#':'h2','>':'blockquote','!':'aside'}.get(l[0],'p');h+=f'<{tag}>{l if tag=="p" else l[1:]}</{tag}>'
   h+='</section>'
  if name=='joueur':
   from bac_table import annexes
   h+=annexes()
 elif name=='inventaire':
  h+='<style>@page{background:white}label{font-size:11px}input{height:28px}</style><form>'+head('Inventaire','Inscris la charge du lot entier, même porté ou équipé.')
  for i in range(13):
   h+='<table><tr>'
   for l,w in [('Objet' if i else 'Nom',29),('Qté' if i else 'Force',10),('Lieu' if i else 'Armure',16),('Charge' if i else 'Total',12),('Effet, dégâts, portée' if i else 'Capacité : 8 + Force',33)]:
    count+=1;h+=f'<td style="width:{w}%"><label>{l}</label><input name="inv{count}" title="{l} {i}"></td>'
   h+='</tr></table>'
  h+='<aside>Une action pour fouiller le sac. Deux mains au maximum. En surcharge : 5 m par passe, désavantage à la nage et en escalade.</aside></section></form>'
 else:
  blank=name=='fiche';n,prof,age,stats,re,skills,gear,bond=pre[int(name=='Eloi')];assert sum(stats)==21 and min(stats)>=2 and max(stats)<=5 and len(skills)*4+4*(name=='Eloi')==24
  h+='''<style>@page{background:white;margin:12mm}table{border-spacing:4px 1px}input,div{font-size:14px;height:23px}form h2{margin-top:4px}</style><form>'''+head('Feuille de personnage' if blank else n,'Chronique personnelle' if blank else prof)
  def row(labels,vals):
   global h,count
   h+='<table><tr>'
   for label,v in zip(labels.split('|'),vals):
    count+=1;cell=f'<input type="text" name="champ{count}" title="{label}">' if blank else f'<div>{v}</div>';h+=f'<td><label>{label}</label>{cell}</td>'
   h+='</tr></table>'
  row('Nom|Profil|Âge civil / physique',[n,prof.split(" · ")[0],age+' / '+age]);row('Force|Agilité|Dextérité|Endurance|Intellect|Volonté|Charisme',stats);hp=11+2*stats[3];row('PV / max|RE / max|Défense|Affinité|Sensibilité|XP libres',[f'{hp} / {hp}',f'{re} / {re}',10+stats[1],'—','—',0]);h+='<h2>Gestes · attribut, palier et effet</h2>'
  for j in range(6):row('Geste '+str(j+1),['I  +1   '+skills[j] if j<len(skills) else ''])
  h+='<h2>Sur la route</h2>';row('Équipement et provisions',[gear]);row('Pratique, ressource et coût',['Corde 20 m, linge ×2, registre, gourde, 2 rations, sac.' if name=='Mira' else 'Poussée 2 RE · Soutien 4 RE/passe · À sec : PV.']);row('Contenu du sac ou de la ceinture',['Gaffe en main. Registre à la ceinture.' if name=='Mira' else 'Corde 20 m, craie et parchemin, outils de menuisier, gourde, 2 rations, sac.']);row('Lien et dette',[bond]);row('Blessures et états|Promesse du voyage',['','']);row('Écho débloqué · palier, bénéficiaire, condition et effet',['']);h+='<aside>1d20 + attribut + un geste · 12 / 16 / 20. Par passe : 10 m, une action, une réaction. Aider coûte une action et donne avantage.</aside></section></form>'
 f=o/(name+'.pdf');HTML(string=h).write_pdf(f,pdf_forms=name in ('fiche','inventaire'));d=pdf.PdfDocument(f);d.init_forms();print(name,len(d),f.stat().st_size);assert len(d)=={'joueur':5,'mj':5,'inventaire':1}.get(name,1)
 for j in range(len(d)):
  pg=d[j];txt=pg.get_textpage().get_text_range();assert len(txt)>300
  if name in ('fiche','inventaire'):
   raw=pdf.raw;assert raw.FPDFPage_GetAnnotCount(pg)==count;print('champs',count);rects=[]
   for k in range(count):
    a=raw.FPDFPage_GetAnnot(pg,k);box=raw.FS_RECTF();assert raw.FPDFAnnot_GetRect(a,box);raw.FPDFPage_CloseAnnot(a);x,y,X,Y=box.left,box.bottom,box.right,box.top;y,Y=sorted((y,Y));assert 0<x<X<pg.get_width() and 0<y<Y<pg.get_height() and Y-y>=12;assert all(X<=l or x>=rr or Y<=b or y>=t for l,b,rr,t in rects);rects.append((x,y,X,Y))
  im=pg.render(scale=2).to_pil();im.save(o/f'{name}{j+1}.png');im.thumbnail((400,570));sheet.paste(im,(idx%3*400,idx//3*570));idx+=1
sheet.save(o/'vue.jpg',quality=94)