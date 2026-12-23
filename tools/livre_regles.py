from regles_table import *
from bac_table import attack,damage,load
from weasyprint import HTML
from PIL import Image
import pypdfium2 as pdf
h='''<meta charset=utf-8><title>Les Chroniques des Arts · Règles de table</title><style>@page{size:A4;margin:16mm;background:#faf5e8;@bottom-center{content:'CHRONIQUES DES ARTS   /   RÈGLES DE TABLE     •     ' counter(page);font:10px sans-serif;color:#684737}}body{color:#312619;font:18px/1.2 EB Garamond;margin:0}section{break-before:page}h1,h2{font:34px IM Fell English;color:#752916;border-bottom:2px solid #b39661;margin:10px 0}h3{color:#783321;margin:12px 0 5px}p{margin:7px 0}small,b{font:bold 12px sans-serif;color:#823929}blockquote{font:italic 20px EB Garamond;margin:14px 0;color:#315446}table{width:100%;border-collapse:collapse;font-size:16px}td,th{padding:5px;border-bottom:1px solid #ac9769;text-align:left}th{background:#34291e;color:#ffedbd}article{padding:10px 12px;border:1px solid #baa276;margin:6px 0;background:#fffdf5;break-inside:avoid}img{width:100%;height:80mm;object-fit:cover}a{color:#663823}a:after{content:leader('.') target-counter(attr(href),page)}.profile img{height:42mm}.fiche{font:16px/1.14 EB Garamond}.fiche article{padding:6px 9px;margin:5px 0}.fiche p{margin:3px 0}.fiche .cas{background:#eff3e6;border-left:4px solid #315446}.cas b{color:#245044}.fiche blockquote{font-size:17px;margin:6px 0}</style>'''
world=json.loads((R/'data/site/parcours.json').read_text())['classes'];h+='''<section><small>ÉDITION DE JEU · VERSION DE TRAVAIL 0.6</small><h1>Les Chroniques des Arts</h1><img src="wiki/assets/illus/peuple-commercants-maritimes.webp"><h2>Règles de table</h2><p>La batelière a déjà passé la corde sous le banc. L’Astrologue à côté d’elle regarde le reflet d’une fenêtre. Il attend que le reflet se brise pour lui dire de tirer.</p><p>Ce livre rassemble les règles à éprouver avant la première édition. Le scénario et ses secrets restent dans le manuel du meneur.</p>'''
for i,n in enumerate(['Commencer','Création','Résolution','Combat et bagages','Les neuf départs','Cartes des Arts et des compagnons','Compétences communes','Armes spécialistes']):h+=f'<p><a href="#s{i}">{n}</a></p>'
h+='<p><a href="#effets">Relances et dégâts · deux exemples</a></p><p><a href="#dynasties">Chroniques, domaines et neuf exemples</a></p></section>'
for i,part in enumerate((R/'docs/manuels-02/joueur.txt').read_text().split('%')):
 title,*lines2=part.strip().splitlines();h+=f'<section id="s{i}"><small>{title.split("|")[1]}</small><h2>{title.split("|")[0]}</h2>'
 for l in lines2:
  tag={'#':'h3','>':'blockquote','!':'blockquote'}.get(l[0],'p');h+=f'<{tag}>{escape(l if tag=="p" else l[1:])}</{tag}>'
 h+='</section>'
h+=(S/'effets04.html').read_text()+(S/'arbitrage06.html').read_text()
h+=f'<section id="s3"><h2>La portée du coup</h2><p>{attack}</p><p>{damage}</p>'+tables+'<p>À zéro PV, tu es hors d’action. Un voisin te stabilise sur Intellect 12. À zéro RE, tu perds conscience sauf si tu es Sorcier : tu restes éveillé et paies les points manquants en PV, un pour un dans cet essai.</p></section><section><h2>Équipement de route</h2><p>'+load+'</p>'+table('Lot|Quantité|Charge|Emploi',gear)+'</section>'
h+='''<section id="s4"><small>LES NEUF DÉPARTS · I</small><h2>Sans-Art</h2><p>Tu peux consacrer une carrière à un métier. En l’absence d’Art ou de compagnon magique, un arc entièrement joué ainsi rapporte 4 XP de pratique commune. Ils ne paient jamais une initiation magique. Une initiation ultérieure conserve les gestes appris.</p><h3>Trois métiers pour commencer</h3><p>Passeuse : Batellerie, Lecture des courants, Armes d’hast, Médecine, Négociation, Comptabilité.</p><p>Voleuse : Serrurerie, Dague, Escalade, Perception, Discrétion, Interprétation.</p><p>Élève du maître d’armes : Escrime, Épée à une main, Bâton, Lutte, Perception, Enseignement.</p><h3>Vécu et apprentissage</h3><p>À la création, ajoute aux 24 XP libres un budget de gestes initiaux de métier : 4 XP dès 25 ans, 8 dès 35 ans, 12 dès 45 ans. Applique une seule tranche, une seule fois.</p><p>À la halte, choisis deux activités : te soigner, t’entraîner, revoir une invention ou cultiver un lien. Une décision qui engage le groupe rapporte 2 XP en fin de séance. Pour cet essai, paie successivement 8, 8, 12 puis 12 XP après l’initiation. Les deux maîtrises demandent chacune une épreuve vécue.</p><h3>Lire les cartes</h3><p>Conserve le tronc commun et une branche. Chaque carte s’ouvre au palier indiqué, sans nouvel achat. Dès Expert, tu peux viser Maître puis Grand maître. Les coûts et matériaux indiqués dans le texte s’ajoutent à l’action. Les gestes de métier prennent le temps nécessaire. Les Échos s’inscrivent dans la chronique, sans transfert avec un Tisserrand.</p></section>'''
for i,x in enumerate(profiles):
 n=x[0];d=records[n];img=Path(world[i][1]).stem;h+=f'<section class="profile"><small>PROFIL · {i+2:02}</small><h2>{n}</h2><img src="wiki/assets/illus/{img}.webp"><p><b>Départ</b> · {x[2]}</p>'
 if i<6:h+=f'<blockquote>{stories[i][1]}</blockquote><p>{stories[i][2]}</p>'
 h+=f'<p>{d["rule"]}</p><p>{d["limit"]}</p>'
 for b,c in d['branches'].items():h+=f'<h3>{b}</h3><p>{c}</p>'
 h+='</section>'
h+=chronique
for n,home,body in chapters:
 h+=f'<section><small>CAMPAGNE · {home}</small><h2>{n}</h2>{body}</section>'
for i,(n,d) in enumerate(records.items()):
 anchor={0:'id="s5"',8:'id="s6"',32:'id="s7"'}.get(i,'');h+=f'<section class="fiche" {anchor}><small>RÉPERTOIRE · {i+1:02}</small><h2>{n}</h2>'
 if i>=32:h+='<p>'+stats[i-32][-1]+'</p>'
 for pos,c in enumerate(d['cards']):
  if i<8 and pos==6:h+=f'</section><section class="fiche"><small>RÉPERTOIRE · {i+1:02} / SUITE</small><h2>{n}</h2><blockquote>{stories[i][4] if i<6 else d["rule"]}</blockquote>'
  txt=c['text'].replace('Quand : ','<b>Quand</b> ').replace(' Effet : ','<br><b>Effet</b> ')
  cls='cas' if 'declencheur' in c else ''
  h+=f'''<article class="{cls}"><b>{ranks[c['rank']]} · {c['title']}</b> {c['branch'] if c['branch'] and not c['title'].startswith(c['branch']) else ''}<p>{c['jet']} · {c['cost']}</p>{txt}</article>'''
 h+=f'<p>Échos · III : reconnaître {d["echo"][0]}. IV : +2 pour {d["echo"][1]}. V : transmettre le geste de Maître avec ses conditions.</p></section>'
f=OUT/'Regles.pdf';doc=HTML(string=h.replace('　',' · '),base_url=str(R)+'/').render();doc.write_pdf(f);d=pdf.PdfDocument(f);print(len(d),len(records),sum(len(v['cards']) for v in records.values()),len(schools),len(doc.pages[0].links));sheet=Image.new('RGB',(1200,((len(d)+9)//10)*172),'white')
for i,page in enumerate(d):
 t=page.get_textpage().get_text_range();im=page.render(scale=.2).to_pil();sheet.paste(im,((i%10)*120,i//10*172));
 if len(t)<320 or (i>=29 and 'RÉPERTOIRE' not in t):print(i+1,len(t),t[:36])
sheet.save(OUT/'planche.jpg',quality=95)