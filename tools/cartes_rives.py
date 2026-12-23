from regles_table import *
from PIL import Image,ImageDraw,ImageFont,ImageOps
from weasyprint import HTML
import pypdfium2 as pdf
import math,zipfile
O=R/'edition/cartes';O.mkdir(exist_ok=True)
F=Path('/home/debian/.fonts');fs=sorted((R/'wiki/assets/illus').glob('*.webp'))+sorted((R/'wiki').glob('?.webp'))
rows='''Aldren|Le confesseur des routes|3233343|Bouclier|J’ai promis le dernier lit à un déserteur.|Qui osera le réclamer devant ma suite ?|Les trois veilles|Répartis 3 jetons à la Veillée. Dépense un jeton préparé ou 2 RE pour un secours imprévu. À ton action s’ajoute un ordre collectif. Le MJ joue le templier.|Ordonne une extraction : la suite ramène un blessé mais quitte le seuil.
Yselle|La boursière de la Citadelle|2332452|Bâton|Mon premier sort a fendu la cloche du bac.|Je dois la remplacer avant le dégel.|La dépense|Nomme l’effet et son procédé. Le MJ annonce le coût avant ton accord. À 0 RE tu restes consciente ; paie le surplus en PV.|Pousse la cheville pour 2 RE ou soutiens la grille une passe pour 4 RE.
Sile|La veilleuse des semis|2433333|Arc|J’ai planté un saule sur la tombe d’un inconnu.|À présent deux familles me demandent où.|L’accord du lieu|Le MJ révèle le besoin local. Un accord donne de l’aide sans jet. Pour un compromis sous pression, vise 12. Un refus ne se force pas.|Offre de dégager les semis. Les branches pourront alors porter le blessé.
Orvek|Le graveur de harnais|3343323|Masse|Ma marque figure sur une boucle contrefaite.|Je veux retrouver la main qui l’a copiée.|Le dernier usage|Un acte ouvre un mot à l’achat par XP. Lie un souvenir au tracé. À la halte, 1 RE donne une charge. Le porteur décide quand la dépenser.|Tenir : la sangle rompue tient une passe. Si la charge sert sa vocation, note une maturation.
Varo|Le pisteur des salines|4334322|Dague|Je reconnais à l’odeur les chiens de mon frère.|Depuis hier, ils suivent notre caravane.|Le prix du flair|À la halte, transforme un trophée en une dose. Consomme-la pour emprunter un sens animal pendant la scène. Un grand rite modifie le corps durablement.|Le flair autorise une piste dans le noir. La pluie peut encore en effacer la trace.
Adèle|La mesureuse de crues|2332443|Dague|Je grave le niveau de l’eau au dos des portes.|Cette année, quelqu’un rabote mes marques.|Le dé en réserve|Observe et calcule. Inscris une condition, une cible et un jet précis. Lance son dé. Si la condition se réalise, ce résultat s’impose. Sinon, efface-le.|Même cadence du treuil : réserve le d20 du pilote. Ni transfert ni relance. Le cristal garde des RE, jamais le dé.
Nara|La courrière des falaises|3433323|Arc|Le pli est cousu dans la doublure de mon col.|Le destinataire est mort. À qui le donner ?|Trois élans|Trace entrée, passage et sortie. Dépense 1 élan par manœuvre exceptionnelle, sur 3 par expédition. Même sur échec, poursuis ta sortie.|Au grappin, remplace le piqué par une montée, le passage par la fenêtre et la sortie par un rappel.
Belis|Le sauveteur des récifs|3333324|Armes d’hast|J’ai vendu ma place sur le premier bac.|Le billet porte le nom d’un noyé.|La gourde|Une action partagée avec le triton. Change sa forme librement, sans déplacement. À la halte, prépare 2 doses. Boire une dose rend 1 RE.|Garde une dose : réduis de 1 la première perte de RE par agression de la scène. Ou bois-la maintenant.
Mira|La passeuse du bac|3343323|Gaffe|La concession de mon maître dépend de moi.|Je sais quelle corde cédera la première.|Le métier|Avec 24 XP, apprends six pratiques à 4 XP. Un arc entier sans Art ni compagnon magique rapporte 4 XP réservés aux pratiques communes.|Accoster sous pression : 1d20 + 4 en Dextérité + 1 en Batellerie. Un 7 suffit contre 12.'''.splitlines()
ink='#251e19';gold='#bf9558';paper='#f3e6c8';red='#812f26';W,H=1080,1570
fonts=['IMFeENrm28P.ttf','IMFeENsc28P.ttf','IMFeENit28P.ttf','EBGaramond-Variable.ttf']
def ft(n,k=0):return ImageFont.truetype(str(F/fonts[k]),n)
def line(coords,c=ink,w=3):d.line(coords,fill=c,width=w)
def tx(x,y,t,size=42,k=0,c=ink,width=935):
 while d.textlength(t,font=ft(size,k))>width:size-=1
 d.text((x,y),t,font=ft(size,k),fill=c,anchor='mm');return size
def para(y,t,n=43,width=908,k=3):
 a=[];s='';f=ft(n,k)
 for word in t.split():
  if d.textlength(s+' '+word,font=f)>width:a.append(s);s=''
  s=(s+' '+word).strip()
 a.append(s)
 for j,l in enumerate(a):tx(540,y+j*(n+4),l,n,k,width=width)
 return y+len(a)*(n+4)
def band(y,label):
 for a,b in [(75,302),(778,1005)]:line((a,y,b,y),accent,3)
 tx(540,y,label,37,1,accent,460)
def frame(i,kind):
 global im,d
 im=ImageOps.colorize(Image.effect_noise((W,H),16),'#d6bd91','#fff9e2',mid=paper);d=ImageDraw.Draw(im)
 for m,w,c in [(13,15,ink),(24,4,gold),(34,4,ink),(44,2,ink)]:d.rectangle((m,m,W-m,H-m),outline=c,width=w)
 for x in (43,W-43):
  for y in (43,H-43):
   d.regular_polygon((x,y,35),4,45,fill=ink);d.regular_polygon((x,y,23),4,45,outline=gold,width=3);d.ellipse((x-7,y-7,x+7,y+7),fill=gold)
 tx(540,93,'LES CHRONIQUES DES ARTS',32,1,accent);tx(540,1490,kind+'    /    '+str(i+1).zfill(2)+'    •    LA COMPAGNIE DU BAC',30,1,accent)
def art(idx,y,h,center=.5):
 x=72;w=W-2*x;src=Image.open(fs[idx]).convert('L');pic=ImageOps.fit(src,(w,h),centering=(.5,center));pic=ImageOps.colorize(ImageOps.autocontrast(pic),ink,paper);im.paste(pic,(x,y));d.rectangle((x,y,x+w,y+h),outline=ink,width=7);d.rectangle((x+10,y+10,x+w-10,y+h-10),outline=gold,width=2)
 for cx,dx in [(x,1),(x+w,-1)]:
  for cy,dy in [(y,1),(y+h,-1)]:
   d.polygon([(cx,cy),(cx+dx*73,cy),(cx,cy+dy*73)],fill=ink);d.ellipse((cx+dx*21-6,cy+dy*21-6,cx+dx*21+6,cy+dy*21+6),fill=gold)
def ribbon(y,t):
 d.polygon([(57,y-39),(1023,y-39),(998,y),(1023,y+39),(57,y+39),(82,y)],fill=accent);tx(540,y,t,46,1,paper,880)
imgs=[]
for i,row in enumerate(rows):
 name,job,nums,weapon,bond,goal,rule,how,eg=row.split('|');v=list(map(int,nums));assert sum(v)==21 and len(v)==7 and min(v)>=2
 n=profiles[i][0] if i<8 else 'Sans-Art';a=records.get(n,{});kit=a.get('kit',['Batellerie','Lecture des courants','Armes d’hast','Médecine','Négociation','Comptabilité']);branches=list(a.get('branches',{})) or ['Passeuse','Voleuse','Élève du maître d’armes'];accent=[red,'#44304c','#294635','#6e3422','#6e241d','#203e51','#493922','#1d4948','#743725'][i];frame(i,'Personnage');tx(540,177,name,108);art([60,61,62,63,64,65,68,69,41][i],239,523,[.36,.20,.36,.23,.21,.21,.2,.22,.56][i]);ribbon(770,job);tx(540,851,n+'   ·   Initié',47,2)
 for j,(label,value) in enumerate(zip(['FOR','AGI','DEX','END','INT','VOL','CHA'],v)):
  x=78+132*j;d.rectangle((x,902,x+132,1038),outline=ink,width=3);d.rectangle((x,902,x+132,957),fill=ink);tx(x+66,932,label,32,1,paper);tx(x+66,1002,str(value),63)
 tx(540,1098,f'PV  {11+2*v[3]}      •      RE  {12 if i==1 else 6}      •      Défense  {10+v[1]}',46,1,accent)
 damage,hands,dist=next((r[1:4] for r in stats if r[0]==weapon),['1d6','2','3']);tx(540,1164,f'{weapon}   ·   {damage}   ·   {hands} main'+('s' if hands=='2' else '')+f'   ·   {dist} m',43)
 band(1240,'Ce que je tais');tx(540,1313,bond,43,2);tx(540,1378,goal,43,2);imgs.append(im)
 frame(i,'Classe');tx(540,177,n,78,0,ink,930);art([3,6,4,5,1,0,14,27,39][i],242,326,[.63,.46,.46,.46,.46,.25,.34,.23,.46][i]);ribbon(576,rule);y=para(675,how);assert y<922,(i,y);line((180,909,900,909),gold);y=para(958,eg,38,910,2);assert y<1150,(i,y);band(1157,'Pratiques  +1');k=len(kit)//2;tx(540,1220,'  ·  '.join(kit[:k]),40);tx(540,1270,'  ·  '.join(kit[k:]),40);band(1345,'Voies' if i<8 else 'Métiers possibles');tx(540,1411,'  ·  '.join(branches),41,2);imgs.append(im)
for i,im in enumerate(imgs):im.save(O/f'{i:02}.jpg',quality=95,subsampling=0)
for mobile in [True,False]:
 h='<meta charset=utf-8><title>La compagnie du bac</title><style>@page{size:'+('90mm 130.833mm' if mobile else 'A4')+';margin:0}body{margin:0}section{break-before:page;position:relative}img{position:absolute;width:90mm;height:130.833mm}</style>'
 for i in range(0,len(imgs),1 if mobile else 4):
  h+='<section>'
  for j in range(1 if mobile else 4):
   if i+j>=len(imgs):break
   x,y=(0,0) if mobile else (12+j%2*96,14+j//2*137);h+=f'<img src="{i+j:02}.jpg" style="left:{x}mm;top:{y}mm">'
  h+='</section>'
 dest=O/('Compagnie.pdf' if mobile else 'Planches-A4.pdf');HTML(string=h,base_url=str(O)+'/').write_pdf(dest);doc=pdf.PdfDocument(dest);print(dest,len(doc),dest.stat().st_size);assert len(doc)==(18 if mobile else 5)
 if not mobile:
  for j,pg in enumerate(doc):pg.render(scale=2).to_pil().save(O/f'planche{j}.jpg',quality=92)
with zipfile.ZipFile(O/'Cartes.zip','w') as z:
 for i in range(len(imgs)):z.write(O/f'{i:02}.jpg',f'{i//2+1:02}-'+('classe' if i%2 else 'personnage')+'.jpg')
