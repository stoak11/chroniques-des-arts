"""Contrat de lecture. Contrôle les destinations, dont celles qui répondent 200 mais ouvrent le mauvais univers."""
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urlsplit, unquote
from collections import Counter
import json, re, sys
R=Path(__file__).resolve().parents[1]
load=lambda f:json.loads((R/f).read_text())
plan=load('data/pages.json');game=load('data/game.json')
world={p['url']:p for p in plan if p['generated_by']=='data'}
classes=[f'classe-{n}.html' for n in range(len(game['classes']))]
jdr=['rpg.html',*classes,'regles.html','adversaires.html','scenarios.html','fiche.html']
books=['index.html','sommaire.html','chapitre-i.html','carnets.html','atlas-vivant.html']
active=set(world)|set(jdr)|set(books)
old={'atlas/','atlas/index.html','simulation.html','carte.html','timeline.html','bestiaire.html','terres/','classe-9.html','classe-8.html'}

def check(folder):
    docs={p:BeautifulSoup((folder/p).read_text(),'html.parser')for p in sorted(active)}
    errors=[];checked=0;seen=set()
    def want(test,*detail):
        if not test:errors.append(' '.join(map(str,detail)))
    for name,doc in docs.items():
        main=doc.main
        if name!='atlas-vivant.html':
            want(doc.select_one('aside script[src^="reliure.js"]'),name,'reliure absente')
            nav=[a['href'] for a in doc.select('aside #contents a[href]')]
            want(not set(nav)&old and len(nav)==len(set(nav)),name,'menu : archives ou doublons')
            want(set(nav)==(active-{'index.html'})|{'la-releve.html','les-petits.html','les-places-au-soleil.html'},name,'menu incomplet')
            current=doc.select('aside [aria-current="page"]')
            want(len(current)==1 and current[0]['href']==name,name,'page active')
            want(len(doc.select('main h1'))==1 or name=='fiche.html',name,'nombre de titres')
        if name in world:
            want(not main.select('a[href^="classe-"],a[href^="fiche.html"],a[href^="rpg.html"]'),name,'raccourci JDR dans une lecture')
            want(not re.search('Jouer :|non jouable',main.get_text()),name,'libellé de jeu parasite')
            if name=='recit-corben.html':want(main.select_one('a[href="art-sorcellerie.html"]'),name,'Sorcellerie absente')
        for link in doc.select('a[href]'):
            ref=link['href'];url=urlsplit(ref);dst=url.path or name;checked+=1
            if name=='index.html' and link.find_parent('main') and dst in {'atlas/index.html','timeline.html'}:continue # accueil protégé : vérifié dans le DOM actif
            if dst.endswith(('.webp','.png')):continue
            if name=='rpg.html' and dst.endswith('.pdf'):
                from bac_table import PDFS
                want(dst in PDFS and (folder/dst).read_bytes().startswith(b'%PDF-'),name,dst,'livret manquant');continue
            if dst in {'les-petits.html','les-places-au-soleil.html','la-releve.html'}:
                feuillet=BeautifulSoup((folder/dst).read_text(),'html.parser')
                want(feuillet.h1.text==link.text and feuillet.select_one('a[href="carnets.html"]') and feuillet.select_one('.roman p'),name,dst,'feuillet incomplet')
                continue
            want(dst in active,name,ref,'destination hors parcours')
            want('.html' not in link.get_text(strip=True),name,'nom de fichier affiché')
            if url.fragment and dst in docs:want(docs[dst].find(id=unquote(url.fragment)),name,ref,'ancre manquante')
            seen.add(dst)
    want(len(docs['carnets.html'].select('main a[href="la-releve.html"]'))==1,'La relève absente ou en double')
    want(not active-seen,'pages isolées',active-seen)
    for i,klass in enumerate(game['classes']):
        main=docs[classes[i]].main
        want(main.h1.text==klass['name'] and main.select_one(f'a[href="fiche.html?c={i}"]'),classes[i],'fiche incorrecte')
        refs=[a['href'] for a in main.select('.actions a') if a['href'] in world]
        want(len(refs)==1 and world[refs[0]]['group']==('Arts' if i<6 else 'Peuples'),classes[i],'renvoi',refs)
    for i,u in enumerate(jdr):
        if i:want(docs[u].select_one(f'footer a.prev[href="{jdr[i-1]}"]'),u,'précédent')
        if i+1<len(jdr):want(docs[u].select_one(f'footer a.next[href="{jdr[i+1]}"]'),u,'suivant')
    want(len(docs['rpg.html'].select('.voies li'))==2,'voies cachées')
    rows=json.loads((folder/'entries.js').read_text().removeprefix('const entries=').rstrip(';\n'))
    want(Counter(r[1]for r in rows)==Counter(active),'recherche : URL manquante, obsolète ou dupliquée')
    renvois={p['alias']:p['url'] for p in world.values()}
    renvois.update({'classe-8.html':'rpg.html','classe-9.html':'rpg.html','timeline.html':'atlas-vivant.html','bestiaire.html':'sommaire.html#bestiaire'})
    for src,expected in renvois.items():
        soup=BeautifulSoup((folder/src).read_text(),'html.parser');tag=soup.find('link',rel='canonical')
        want(tag and tag['href']==expected and soup.select_one('meta[http-equiv="refresh"]')['content']=='0;url='+expected,src,'ancien favori')
    print(f'{len(docs)} pages actives · {len(renvois)} renvois · {checked} liens examinés · {len(errors)} anomalies')
    if errors:raise AssertionError('\n'+'\n'.join(errors[:5]+[e for e in errors if 'recit-corben' in e][:2]+errors[-7:]))
if __name__=='__main__':check(R/(sys.argv[1] if len(sys.argv)>1 else 'wiki-v2'))
