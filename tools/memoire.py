"""Consultation sans écriture. Reconstruit l'index en mémoire depuis les sources actuelles."""
import json, re, sys, unicodedata
from pathlib import Path
R=Path(__file__).resolve().parents[1]
D=R/'data/ontologie'
def norm(s):return ' '.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',s.casefold()).encode('ascii','ignore').decode()))
reg=json.loads((D/'registre.json').read_text()); src=R/'00-foundations.md'; lines=src.read_text().splitlines(); facts={};missing=[]
for x in reg['decisions']:
    k=x['id'];prev=facts.get(k,{}).get('revision',0)
    if x['revision']!=prev+1 or x['statut'] not in ['canon','retiré','à vérifier'] or not all(x[z] for z in ('sujet','relation','objet','extrait')):raise ValueError(k)
    facts[k]=x
for k,x in facts.items():
    if x['statut']!='canon':continue
    matches=[i for i,s in enumerate(lines,1) if x['extrait'] in s]
    if len(matches)!=1:missing.append(k);continue
    x['ligne']=matches[0]
if missing:sys.exit('Sources à réconcilier avant reprise : '+str(missing))
active=[x for x in facts.values() if x['statut']=='canon'];args=sys.argv[1:] or ['reprise'];cmd=args[0];docs=[src,*sorted((R/'data/roman').rglob('*.md'))]
if cmd in ('auteur','audit','reprise'):
    # Ces jugements situés ne participent jamais aux résultats de `canon`.
    retours=json.loads((D/'auteur.json').read_text())['retours']
    auteurs={}
    for avis in retours:
        k=avis['id']
        if (avis['revision']!=auteurs.get(k,{}).get('revision',0)+1 or
            not all(avis['source'][f] for f in ('auteur','date','session')) or
            avis['vote_texte'] not in ('non tranché','garder','retoucher','écarter') or
            not avis['relations'] or not all(r[f].strip() for r in avis['relations'] for f in ('sujet','relation','objet','portee','extrait'))):
            raise ValueError('Retour d’auteur incomplet : '+k)
        auteurs[k]=avis
    if cmd=='auteur':
        terms=norm(' '.join(args[1:])).split()
        for avis in auteurs.values():
            corpus=norm(json.dumps(avis,ensure_ascii=False))
            if not all(t in corpus for t in terms):continue
            print(avis['id'],avis['texte'],'| vote sur le texte :',avis['vote_texte'],'|',avis['source']['date'])
            for r in avis['relations']:
                print(' · '.join(r[k] for k in ('sujet','relation','objet','portee')),'|',r['extrait'])
            if avis.get('piste_de_travail'):print('Piste de rédaction (Hermes) :',avis['piste_de_travail'])
        sys.exit()
    print('Retours privés : tools/memoire.py auteur <termes> ·',len(auteurs),'hors canon')
if cmd=='revue':
    terms=norm(' '.join(args[1:])).split(); count=0
    for lot in sorted((D/'revue').glob('[ABCD].json')):
        for row in json.loads(lot.read_text()):
            for i,fact in enumerate(row['faits'],1):
                ref=f"{lot.stem}.{row['message']}.{i}"
                if all(t in norm(ref+' '+' '.join(fact)) for t in terms):
                    print(ref, fact[-1], *fact[:-1],sep=' | ');count+=1
    print(count,'mentions historiques, pas nécessairement canoniques. Contrôler le manuscrit et les corrections ultérieures.');sys.exit()
if cmd in ['audit','reprise']:
    print('Historique classé : tools/memoire.py revue <termes> (y compris refus, anciennes versions et pistes).')
    print(len(active),'relations sourcées ;',len(docs),'documents consultables')
    if cmd=='audit':
        errors=[]
        for f,s in [('RPG',(R/'data/rpg/01-monde.md').read_text()),('wiki source',' '.join(x['body'] for x in json.loads((R/'data/lore.json').read_text())) )]:
            body=norm(s);absent=[x['id'] for x in active if norm(x['extrait']) not in body];print(f,'passages à comparer',len(absent),absent)
            errors.extend(absent)
        sys.exit(int(bool(errors)))
    print((R/'REPRISE.md').read_text());print('PISTES NON VALIDÉES:',*reg['pistes'],sep='\n');args=['gouvernance','naturels']
terms=norm(' '.join(args[1:] if cmd=='canon' else args)).split()
def has(s):return all(t in norm(s) for t in terms)
for x in active:
    if has(' '.join(x[k] for k in ['id','sujet','relation','objet','extrait'])):
        print(x['id'],'|',x['sujet'],x['relation'],x['objet'],'|',x['source'],x['ligne'],'| message',x['message'] or 'non lié','\n',x['extrait'])
if cmd=='canon':sys.exit()
for path in docs:
    titles={};hits=[]
    for n,line in enumerate(path.read_text().splitlines(),1):
        if line.startswith('#'):
            level=len(line)-len(line.lstrip('#'));titles={i:s for i,s in titles.items() if i<level};titles[level]=line
        elif line.strip() and has(' '.join(titles.values())+' '+line):hits.append((not has(line),n,line))
    if hits:
        print('Contexte brut (vérifier statut) :',path.relative_to(R),len(hits),'résultats')
        for _,n,s in sorted(hits)[:8]:print(n,s[:330])
