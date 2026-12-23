from carnet import notebook,vignette
from pathlib import Path as P
from html import escape as e
from markdown import markdown
from bs4 import BeautifulSoup
import json,re,os
os.chdir(P(__file__).parent/'edition')
load=lambda f:json.loads(P(f+'.json').read_text())
game=load('game');classes=game['classes'];lore=load('lore')
roman='I II III IV V VI VII VIII IX X'.split(); labels='Prêtre lumineux|Sorcier|Druidon|Maître runique|Shaman|Astrologue|Tisserrand|Éloquence|Chevaucheur de condors|Chevaucheur de tritons'.split('|')
attrs='Force Agilité Endurance Intellect Volonté Charisme Réserve Affinité Sensibilité'.split()
icons=re.findall(r'<svg .*?</svg>',P('../wiki/emblems.svg').read_text(),re.S)
logo='<svg viewBox="0 0 100 100" fill="none" stroke="#c59d57">'+''.join(f'<path transform="rotate({i*15} 50 50)" d="M48 26L50 {1 if i%3==0 else 10 if i%2 else 6} 52 26"/>' for i in range(24))+'<circle cx="50" cy="50" r="25"/><circle cx="50" cy="50" r="22"/><path d="M29 50Q50 28 71 50Q50 72 29 50Z"/><circle cx="50" cy="50" r="9" fill="#821d18"/><path d="M50 41L53 50 50 59 47 50Z" fill="#f3d595"/></svg>'
def md(s):return markdown(s,extensions=['extra','sane_lists','nl2br']).replace('<table>','<div class=scroll><table>').replace('</table>','</table></div>')
def portrait(i):return f'<img class=portrait alt="Planche illustrée" src="{i}.webp">' if i!=None else ''
def gallery(n):return '<div class=tiles>'+''.join(f'<a class=plate href="classe-{i}.html"><img src="{i}.webp" alt=""><i>{roman[i-(i>7)]}</i><div>{labels[i]}</div></a>' for i in range(n) if i!=7)+'</div>'
arts={};pages={};search=[]
for i,p in enumerate(lore):
 p['url']=f'folio-{i}.html'
 if p['group']=='Arts':arts[p['art']]=p['url']
jdr='Jeu de rôle'; groups=['Monde','Arts','Peuples','Bestiaire','Récits'];nav={'Le codex':[('Accueil','index.html'),('Atlas des âges','atlas/index.html'),('Carnets de cendre','carnets.html')],jdr:[('Les neuf classes','rpg.html'),('Ma fiche','fiche.html'),('Règles de jeu','regles.html'),('Adversaires','adversaires.html'),('Scénarios','scenarios.html')]}
for g in groups:nav[g]=[(p['title'],p['url']) for p in lore if p['group']==g]
first=nav['Monde'][0][1]
home=f'''<div class=cover><small>✦ &nbsp; Les archives de Stan Bana</small><h1>Codex<span>des Chroniques</span></h1><div class=star>✦</div><p>Les dieux ont tué l’un des leurs.<br>Nous marchons sur son corps.</p><div class=actions><a class="btn red" href="{first}">Ouvrir le codex &nbsp;→</a><a class=btn href="atlas/index.html">Explorer la carte</a></div></div><div class=wrap><h2 class=rule>Les classes <a href=rpg.html>Les neuf classes →</a></h2>{gallery(5)}<h2 class=rule>Carnets de cendre <a href=carnets.html>Les planches →</a></h2><a href=carnets.html><img src=planches/exode.webp alt="La rue des seuils" style="width:100%;max-height:440px;object-fit:cover"></a><h2>Les huit arts</h2><div class=actions>{''.join(f'<a class=btn href="{u}">{t}</a>' for t,u in nav['Arts'])}</div></div>'''
pages['index.html']=('Codex des Chroniques','Le codex',home)
for p in lore:
 t,g,i=p['title'],p['group'],p['art'];img=i
 if g=='Bestiaire':img=next((v for k,v in [('dragon',10),('wyverne',12),('griffon',13),('géant de cristal',14),('lézard',15),('raie',16),('ratopied',17),('taupe',17),('géants',14)] if k in t.lower()),None)
 if g=='Récits':img=11
 if 'cosmogonie' in t.lower():img=None
 link=f'<a class=btn href="classe-{i}.html">Jouer : {labels[i]} →</a>' if i not in (None,7) else ('<p class=cap>Art perdu · non jouable</p>' if i==7 else '')
 body=portrait(img)+f'<h1>{t}</h1>'+('<img src=cover.webp style="width:100%" alt="Le dieu mort">' if 'cosmogonie' in t.lower() else '')+f'<blockquote><small>✦ &nbsp; Voix du monde · apocryphe</small>« {p["quote"]} »</blockquote>{link}'+f'<div class=prose>{md(p["body"])}</div>'
 pages[p['url']]=(t,g,body+vignette(p['url']))
pages['carnets.html']=('Carnets de cendre','Le codex',notebook())
P('classe-7.html').write_text('<!doctype html><html lang=fr><meta charset=utf-8><meta name=robots content=noindex><meta http-equiv=refresh content="0;url=folio-14.html"><title>Art perdu</title><a href=folio-14.html>Éloquence · art perdu</a></html>')
pages['rpg.html']=('Les neuf classes',jdr,'<h1>Les neuf classes</h1><p class=lead>Qui paie le prix de votre pouvoir ? Le sorcier donne de sa vie. Le Tisserrand prend celle des autres.</p><div class=actions><a class="btn red" href=fiche.html>Créer un personnage</a><a href=regles.html>Lire les règles →</a></div><p>Les deux dernières voies se jouent sans magie. Pour une campagne fidèle aux Chroniques, réservez le Tisserrand aux tables qui acceptent une intrigue d’infiltration. L’<a href="folio-14.html">Éloquence</a> est un art perdu, non jouable.</p>'+gallery(10))
def spells(c):
 out=''
 for s in c['spells']:
  dice=set(re.findall(r'\b[1-9]\d?d(?:6|10|20)\b',s['effect'],re.I));buttons=''.join(f'<button data-dice="{d.lower()}">Lancer {d}</button>' for d in sorted(dice))
  out+=f'''<section class=spell><h3>{s['name']}</h3>{md(s['effect'])}{buttons}<output aria-live=polite></output></section>'''
 return out
for i,c in enumerate(classes):
 if i==7:continue
 t=c['name'];stats=''.join(f'<label>{k}<b>{v}</b></label>' for k,v in zip(attrs,c['stats']));link=f'<a href="{arts[i]}">Découvrir cet art →</a>' if i in arts else ''
 body=f'''{portrait(i)}<small>Voie {roman[i-(i>7)]} · {c['role']}</small><h1>{t}</h1><div class=lead>{md(c['intro'])}</div><div class=actions><a class="btn red" href="fiche.html?c={i}">Jouer cette classe</a>{link}</div><div class=stats>{stats}</div>{md(c['body'])}<h2>{'Grimoire' if i<8 else 'Techniques'}</h2>{spells(c)}'''
 pages[f'classe-{i}.html']=(t,jdr,body)
for key,u,t in [('rules','regles','Règles de jeu'),('bestiary','adversaires','Adversaires'),('adventures','scenarios','Scénarios')]:pages[u+'.html']=(t,jdr,'<h1>'+t+'</h1>'+md(game[key]))
pages['fiche.html']=('Ma fiche',jdr,'<div id=sheet></div><script src=profiles.js></script>')
P('profiles.js').write_text('const profiles='+json.dumps([dict(name=c['name'],stats=c['stats'],book=spells(c)) if i!=7 else None for i,c in enumerate(classes)],ensure_ascii=False)+';const attributes='+json.dumps(attrs)+';')
for n,(url,(title,group,body)) in enumerate(pages.items()):
 side='';prev,nxt=[list(pages)[(n+j)%len(pages)] for j in [-1,1]]
 for g,items in nav.items():
  side+=f'<details {"open" if g in (group,"Le codex",jdr) or (n==0 and g=="Monde") else ""}><summary>{g}</summary><nav>'
  for k,(t,u) in enumerate(items):side+=f'<a class="{"on" if url==u or u=="rpg.html" and url.startswith("classe-") else ""}" href="{u}">{icons[k] if g=="Arts" and k<8 else ""}{t}</a>'
  side+='</nav></details>'
 soup=BeautifulSoup(body,'html.parser');search.append([title,url,group,soup.get_text(' ',strip=True)])
 if n:
  hs=soup.select('h2');links=''
  for j,h in enumerate(hs):h['id']='s'+str(j);links+=f'<a href="#s{j}">{h.get_text()}</a>'
  if len(hs)>1:hs[0].insert_before(BeautifulSoup('<div class=toc>'+links+'</div>','html.parser'))
  body=f'''<article><div class="crumb cap"><a href=index.html>Codex</a> ✧ {group}{' · édition de jeu à tester' if group==jdr else ''}</div>{soup}<footer><a href="{prev}">← {pages[prev][0]}</a><a href="{nxt}">{pages[nxt][0]} →</a></footer></article>'''
 P(url).write_text(f'''<!doctype html><html lang=fr><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><meta name=robots content="noindex,nofollow,noarchive"><title>{e(title)} · Chroniques de Stan Bana</title><link rel=stylesheet href=folio.css><link rel=stylesheet href=notes.css><body><header><button id=menu>☰ &nbsp; Index</button><a href=index.html>Codex des Chroniques</a></header><aside><a href=index.html class=brand>{logo}Codex<span>des Chroniques</span></a><input type=search aria-label="Rechercher" placeholder="Rechercher dans le codex…"><div class=result></div><div id=contents>{side}</div></aside><main>{body}</main><script src=entries.js></script><script src=folio.js></script></body></html>''')
P('entries.js').write_text('const entries='+json.dumps(search,ensure_ascii=False)+';');P('robots.txt').write_text('User-agent: *\nDisallow: /\n');print(len(pages),list(nav),len(lore),len(classes),sum(len(c['spells']) for c in classes))