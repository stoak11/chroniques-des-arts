from pathlib import Path
import json
P=Path(__file__).resolve().parent
R=P.parents[2]
d=json.loads((R/'edition/terres/run.json').read_text())
fr={t['year']:t for t in d['runs']['temoin']['frames']}
b=[a['name'] for a in d['basins']];B,C,S=map(b.index,['Bassin-Vieux','Le Comptoir','Port-Salé'])
sea=next(i for i,(a,z,_,s) in enumerate(d['routes']) if s and {a,z}=={C,S})
ev=json.loads((R/'data/recit/evenements.json').read_text())
def jouer(action,credit=True,mode='moyens',mer=True,courrier=True,sec=True,acces=True,bras=4):
 out={};accord=avis=arrivee=None;fonds=0
 for y in range(38,46):
  grain=sum(q for a,z,q in fr[y]['trade'] if (a,z)==(B,C));lots={};depart=False
  if y==40:
   # Un chantier local, non le volume de l'année. Capacités d'essai.
   part=min(1000,grain);lots['autres']=grain-part
   voies={'dames':250,'armateurs':300,'passerelle':275}
   score=7 if action in voies else 0
   possible=acces and credit and (action!='passerelle' or sec)
   avance=200 if action=='temoin' else 0
   if action in voies and possible:avance=min(part,bras*voies[action])
   lots['sec']=min(part,avance);lots['expose']=part-lots['sec']
   if (score>=6 if mode=='seuil' else part and avance>=part and action in voies):
    accord=action;fonds={'dames':4,'armateurs':6,'passerelle':5}[action]
  if y>40 and accord:
   if fonds==0:accord=None
   else:fonds-=1
  if avis is None and arrivee==y:avis=out[y-1]['accord']
  if accord and y==(41 if accord=='passerelle' else 40) and mer and courrier and sea in fr[y]['sea']:
   depart=True;arrivee=y+1
  out[y]=dict(grain=grain,accord=accord,avis=avis,depart=depart,lots=lots,fonds=fonds,sources=[e['id'] for e in ev if e['annee']==y])
 return out
if __name__=='__main__':
 cases={a:jouer(a) for a in ['temoin','dames','armateurs','passerelle','refus']}
 for k,r in cases.items():print(k,r[40]['lots'],r[45]['accord'],r[45]['avis'])
 (P/'branches.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
