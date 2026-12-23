"""Revue privée des propositions. Aucun vote sans id et version du lot. Aucun accès à Plume."""
from pathlib import Path
from hashlib import sha256
import argparse,json,os,shutil,tempfile,datetime
from html import escape
ROOT=Path(__file__).resolve().parents[1];REC=ROOT/'data/recit'

def atomic(p,data):
    with tempfile.NamedTemporaryFile(mode='w',dir=p.parent,delete=False)as f:
        json.dump(data,f,ensure_ascii=False,indent=1,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
    os.replace(f.name,p)

def load(p):return json.loads(p.read_text())
def desc(x):return json.dumps(x,ensure_ascii=False) if isinstance(x,(list,dict))else str(x)

def lot(folder=REC):
    offers=load(folder/'propositions.json');done=load(folder/'decisions.json') if (folder/'decisions.json').exists()else []
    previous={v['id']:v for v in done};accepted={p['id']for p in load(folder/'evenements.json')};visible=[]
    for p in offers:
        k=p['id'];vote=previous.get(k,{})
        if k in accepted or vote.get('vote') in ('garder','écarter'):continue
        if not all(p.get(f)for f in ('titre','type','lieu','cause','consequence','acteur','provenance')) or not any(c.isdigit()for c in desc(p['cause'])):raise ValueError('Proposition incomplète : '+k)
        copy=p.copy()
        if vote:copy['retouche']=vote['note']
        visible.append(copy)
    if len({p['id']for p in visible})!=len(visible):raise ValueError('Identifiants non uniques')
    # Un classement par intensité brute écraserait les fractions d’adoption sous les volumes de grain.
    from collections import defaultdict
    ranks=defaultdict(int)
    def priorite(p):
        k=p['type'];ranks[k]+=1
        return ('retouche' not in p,ranks[k],p['detail']!='exil',abs(p['annee']),p['id'])
    visible.sort(key=lambda p:(p.get('detail')!='exil',-p['poids'],p['id']))
    visible.sort(key=priorite)
    picked=[];count={}
    for p in visible:
        k=p['type']
        if count.get(k,0)>=3:continue
        count[k]=count.get(k,0)+1;picked.append(p)
        if len(picked)==12:break
    while picked and (len(picked)<10 or max(count.values())*4>len(picked)):
        if len(picked)<10:return [],'vide'
        k=max(count,key=count.get);picked.pop(max(i for i,p in enumerate(picked) if p['type']==k));count[k]-=1
    picked.sort(key=lambda p:p['annee']);return picked,sha256(json.dumps(picked,sort_keys=True).encode()).hexdigest()[:12]

def voter(folder,version,bulletin):
    batch,ref=lot(folder);byid={p['id']:p for p in batch}
    if not batch or version!=ref:raise ValueError('Lot périmé')
    if not bulletin or not set(bulletin)<=byid.keys():raise ValueError('Hors lot')
    journal=folder/'decisions.json';mem=load(journal) if journal.exists()else [];rec=folder/'evenements.json';events=load(rec)
    for k,choice in bulletin.items():
        p=byid[k];v=choice['vote'];note=choice.get('note','').strip()
        if v not in ('garder','retoucher','écarter') or (v=='retoucher' and not note):raise ValueError(k)
        if v=='garder':
            text=choice.get('texte','').strip()
            if not text:raise ValueError('Rédiger la notice retenue avant intégration : '+k)
            item=dict(p,source='terres',texte=text,vers=p.get('vers'),provenance=p['provenance'])
            if p.get('origine'):
                item.update(lieu=p['origine'],vers=p['lieu'],depart=p['source'])
            item.pop('retouche',None)
            events.append(item)
        mem.append(dict(id=k,vote=v,note=note,lot=version,origine=p['provenance']))
    events.sort(key=lambda x:x['annee'])
    for i,e in enumerate(events):e['ordre']=i
    backup=folder/'.sauvegardes'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');backup.mkdir(parents=True)
    for f in [rec,journal]:
        if f.exists():shutil.copy2(f,backup/f.name)
    try:
        if any(v['vote']=='garder'for v in bulletin.values()):atomic(rec,events)
        atomic(journal,mem)
    except BaseException:
        for f in backup.iterdir():shutil.copy2(f,folder/f.name)
        raise

def render(picked,ref,path):
    if not picked:raise ValueError('Pas assez de propositions pour un lot équilibré')
    text=['# Terres · Feuillets de lecture',f'Lot {ref} · propositions de simulation, hors canon.','Garder / retoucher (avec une indication) / écarter. On peut répondre par numéro dans la conversation.']
    for j,p in enumerate(picked,1):
        text.extend([f"## {j:02} · {p['titre']} · {p['annee']} · {p['lieu']}",f"{p['acteur']} · {p['type']} · {p['id']}",desc(p['cause']),desc(p['consequence'])])
        if p.get('retouche'):text.append('À reprendre : '+p['retouche'])
    path.write_text('\n\n'.join(text)+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--bulletin',type=Path);a.add_argument('--fiche',type=Path);args=a.parse_args()
    if args.bulletin:
        payload=load(args.bulletin);voter(REC,payload['lot'],payload['votes'])
    picked,ref=lot();print('Lot',ref,len(picked),'propositions')
    if args.fiche:render(picked,ref,args.fiche)
    for i,p in enumerate(picked,1):print(i,p['id'],p['annee'],p['type'],p['lieu'])
