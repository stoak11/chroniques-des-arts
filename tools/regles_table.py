from pathlib import Path
from html import escape
import json
R=Path(__file__).resolve().parents[1]
S=R/'data/site'
OUT=R/'edition/lectures/regles'
OUT.mkdir(exist_ok=True,parents=True)
def lines(f):return [l.split('|') for l in (R/f).read_text().splitlines() if '|' in l]
profiles=lines('docs/rpg-profils-03.txt');stories=lines('docs/rpg-arts-04.txt');schools={n:v for n,*v in lines('data/site/ecoles.txt')};assert len(schools)==24
basic=[x for x in lines('docs/rpg-arbres-02.txt') if x[0] not in ['Archerie','Bouclier','Armes d’hast']]
weap=lines('docs/rpg-armes-03.txt');stats=lines('data/site/arsenal.csv');gear=lines('data/site/bagage.csv')
ranks=['','Initié','Praticien','Expert','Maître','Grand maître']
astro='Observe un phénomène mesurable. Décris ton calcul, puis inscris la condition et le jet exact de ta cible (toi, allié ou adversaire). Lance le dé de ce jet maintenant et garde sa valeur visible. Si la condition se produit, ce résultat remplace obligatoirement le dé désigné, même mauvais. Ajoute les bonus ordinaires du jet. Pas de transfert, de cumul avec un autre effet de prévision ni de nouveau lancer. Si les conditions changent ou la scène finit, efface le dé. Une seule prévision en attente pour cet essai.'
clues=['À la Veillée, place trois jetons de ta part sur trois personnes ou lieux. Dépense un jeton pour une bénédiction prévue, ou donne 2 RE personnelles pour un secours imprévu. Une action et un ordre collectif par passe. Le templier reste au MJ.','Nomme ce que tu modifies et ce que tu épargnes. Prix annoncé avant engagement : 2 RE pour une poussée brève, 4 pour soutenir une charge une passe. Le parchemin optimise un procédé éprouvé.','Le MJ donne sans jet le besoin du lieu. Une demande conforme reçoit de l’aide ; pour un compromis, joue le geste. Un refus du vivant ne se surmonte pas avec un dé.','Note le mot, son acte fondateur, un souvenir et la vocation de l’objet. Un seul mot appris ou approfondi par palier. Confie la carte au porteur : il décide de la dernière dépense.','Décris le trophée et le trait convoité. La dose est consommée ; le grand rite, lui, change le corps. La voie extrême du berserker réduit aussi les effets des soins et des renforts magiques.',astro,'Trois élans par sortie pour les manœuvres exceptionnelles, jamais pour le voyage ordinaire. Annonce entrée, passage et issue. Pas de vol stationnaire. En intérieur, transpose le trajet sur paroi au grappin.','Une action commune par passe. La métamorphose libre ne déplace personne. La gourde chargée protège légèrement ; boire ou dresser un écran consomme une dose. Un naufragé prend ta place sur la monture.']
extra=[('La part du veilleur','Dépense un jeton préparé : le gardien peut déclencher ta bénédiction en ton absence.'),('Même effet, autre prise','Avant de payer, compare le coût d’une poussée sur la grille et sur son cliquet. Choisis un seul procédé.'),('Le prix du passage','Propose une réparation concrète au lieu. Le MJ nomme l’aide partielle offerte tant que tu tiens parole.'),('La carte confiée','Inscris le mot et la vocation sur une carte. Remets-la à un autre joueur : lui seul choisit quand vider la charge.'),('Le trophée partagé','Sépare le trophée avec un autre chasseur. Renonce à ta dose pour lui préparer un sens animal jusqu’à la fin de la scène.'),('Le dé en réserve',astro),('Le chemin aveugle','Trace un trajet à couvert sur la paroi. Si tu ne t’y arrêtes pas, la sentinelle perd ta trace à la sortie.'),('Le bout de ligne','En petite forme, fais passer une corde par la grille. Il reste à la fixer et à la tendre.')]
for i,x in enumerate(basic):
 if x[0]=='Escrime':basic[i]=['Escrime','Agilité','Dégage-toi d’un pas sans riposte avec une arme de mêlée.','Distance','Attire l’autre d’un pas ou romps le contact.','Amène-le à ta place précédente.','Garde','Change de front en protégeant ton voisin.','R · Écarte la frappe qui le visait.','Lis la garde et fais annoncer la première cible.','Échange ta place avec un allié et ferme les deux angles jusqu’à ton tour.','une garde familière','rompre un duel à reculons']
records={}
for i,x in enumerate(profiles+basic+weap):
 prof=i<len(profiles);n,a=x[:2];start=3 if prof or x in weap else 2;end=start+1+(9 if prof else 6);cards=[];branches={}
 def add(rank,title,text,branch='',cost=''):
  unless='Réaction' if text.startswith('R ·') or 'En réaction' in text else 'Halte' if 'À la halte' in text else 'Action'
  cards.append(dict(rank=rank,title=title,text=text,branch=branch,cost=cost or unless+(' · 1/scène' if rank>=4 else ''),jet='Sans jet de préparation' if title=='Le dé en réserve' else 'Sans jet' if cost=='Libre' else a+' +'+str(min(rank,3))+' si risque'))
 add(1,n+' · premier geste',x[start],cost='Libre' if n=='Chevaucheur de triton' else 'Halte' if n=='Maître runique' else '')
 if prof:add(1,*extra[i])
 for k in range(start+1,end,3):
  b,u,v=x[k:k+3];branches[b]='';add(2,b,u,b);add(3,b+' · approfondissement',v,b)
  if prof:
   culture,lev,name,txt=schools[b];branches[b]=culture;add(len(lev),name,txt,b)
 add(4,'Maîtrise · '+n,x[end]);add(5,'Grande maîtrise · '+n,x[end+1]);echo=x[-2:] if len(x)!=12 else [x[-1],'reprendre un geste de Praticien de la branche transmise']
 records[n]=dict(cards=cards,branches=branches,attr=a,echo=echo,kit=x[2].replace('Archerie','Arc').split(', ') if prof else [],rule=clues[i] if prof else '',limit=x[15] if prof else '')
assert all(v in records for d in records.values() for v in d['kit'])
conditions=lines('data/site/gestes04.txt')
assert len(conditions)==len(records)==len({r[0] for r in conditions})
for n,title,when,mode,effect in conditions:
 d=records[n]
 test={'Lutte':'Défense','Dressage':'12'}.get(n,'Défense' if mode in ('Frappe','Riposte') else None)
 jet='1d20 + '+d['attr']+' +2 contre '+test if test else 'Sans jet supplémentaire'
 cost={'Frappe':'Action · attaque','Riposte':'Réaction · attaque'}.get(mode,mode)
 d['cards'].insert(1,dict(rank=2,branch='',title=title,declencheur=when,jet=jet,cost=cost+' · 1/scène',text='Quand : '+when+' Effet : '+effect))
armors=[['Sans armure','0','0','Aucune gêne'],['Veste matelassée','1','2','Souple, se porte sous un manteau'],['Cuirasse rigide','2','4','Désavantage à la nage'],['Bouclier','0','2','Parade +2 en réaction, une main']]
def table(names,rows):return '<div class="rtable"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in names.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+escape(t)+'</td>' for t in row)+'</tr>' for row in rows)+'</tbody></table></div>'
tables=table('Arme|Attribut|Dégâts|Mains|Portée|Charge',[[n,x[1],d,m,t+' m',c] for (n,d,m,t,c,s),x in zip(stats,weap)])+'<h3>Armures et parade</h3>'+table('Protection|Absorption|Charge|Particularité',armors)
chronique=(S/'chronique05.html').read_text()
chapters=[]
for i,block in enumerate((S/'domaines05.txt').read_text().split('%')):
 head,hook,rule,example,limit,place,legacy=block.strip().splitlines()
 n,home=head.split('|');assert n==([v[0] for v in profiles]+['Sans-Art'])[i]
 d=records[n if i<8 else 'Épée à une main']
 echo=f"Expert : reconnaître {d['echo'][0]}. Maître : +2 pour {d['echo'][1]}. Grand maître, geste transmis : {d['cards'][-2]['text']}"
 body=f'<blockquote>{hook}</blockquote><h3>Comment jouer</h3><p>{rule}</p><h3>En situation</h3><p>{example}</p><p>{limit}</p><h3>Domaine · {home}</h3><p>{place}</p><h3>À la relève</h3><p>{legacy}</p><p><b>Échos de {n if i<8 else "l’épée à une main"}</b> · {echo} Sans le +3, avec les conditions du geste.</p>'
 chapters.append((n,home,body))
assert len(chapters)==9
def class05(i):
 n,home,body=chapters[i]
 return f'<section id="campagne05" class="prose"><h2>Campagne · {n}</h2><p>Règles d’essai 0.5 · <a href="rpg.html#dynasties">Chroniques et domaines</a> · <a href="rpg.html#createur">Créer une fiche de table</a></p>{body}</section><h2>Édition courte · fiche historique</h2><p>Les valeurs et techniques ci-dessous appartiennent à l’ancienne version. Pour la campagne, utilise les cartes du livre de table.</p>'
def insert(h):
 h=h.replace('<a href="#profils">','<a href="#dynasties">Chroniques et domaines</a><a href="#profils">',1)
 bloc=chronique+''.join(f'<details class="domaine05"><summary>{n} · {home}</summary>{body}</details>' for n,home,body in chapters)
 h=h.replace('<h2 id="profils">',bloc+'<h2 id="profils">')
 for i,x in enumerate(profiles):
  text='<p class="papier">'+clues[i]+'</p>'+''.join('<p><b>'+b+'</b> · '+t+'</p>' for b,t in records[x[0]]['branches'].items())
  h=h.replace(x[0]+'</summary>',x[0]+'</summary>'+text)
 data=dict(records=records,roles=[x[0] for x in profiles],inventory=[[n,q,s] for n,q,c,s in gear]+[[n,d+' · '+t+' m',s] for n,d,m,t,c,s in stats])
 guide=''
 for part in (R/'docs/manuels-02/arbitrer.txt').read_text().split('%'):
  title,*paras=part.strip().splitlines();guide+='<h3>'+escape(title.split('|')[0])+'</h3>'
  for l in paras:guide+=('<p><b>'+escape(l[1:])+'</b></p>' if l[0] in '#!' else '<p>'+escape(l)+'</p>')
 h=h.replace('<a href="bac-mj.pdf">',guide+'<a href="bac-mj.pdf">',1)
 inject='<script type="application/json" id="catalogue">'+json.dumps(data,ensure_ascii=False).replace('<','\\u003c')+'</script>'+(S/'compagnon.html').read_text()+(S/'arbitrage06.html').read_text()+(S/'personnage.html').read_text()
 return h.replace('<a href="#profils">','<a href="#compagnon">Jouer · compagnon</a><a href="#talents">Talents</a><a href="#chroniques">Mes chroniques</a><a href="#halte">Entre deux séances</a><a href="#meneur">Écran MJ</a><a href="#createur">Créer mon personnage</a><a href="#cartes">Cartes de gestes</a><a href="bac-regles.pdf">Livre de règles · PDF</a><a href="#profils">',1).replace('<h2 id="profils">',inject+'<h2 id="profils">').replace('Armes et protections</h2>','Armes et protections</h2>'+tables).replace('src="traversee.js"','src="traversee.js?v=3"').replace('</script>\n','</script>\n')+'<script src="personnage.js?v=4"></script><script src="compagnon.js?v=8"></script>'
