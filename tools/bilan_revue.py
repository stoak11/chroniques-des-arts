from pathlib import Path
import json,sqlite3,re,collections,zipfile,textwrap
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter as col
R=Path(__file__).resolve().parents[1];D=R/'data/ontologie';base=Path.home()/'Chroniques-phase-2.xlsx'
db=sqlite3.connect(f'file:{Path.home()}/.hermes/state.db?mode=ro',uri=True)
reg=json.loads((D/'registre.json').read_text());active={r['id']:r for r in reg['decisions']};tags=['auteur','piste','rejet','question','dépassé','projet'];tours=[];facts=[];counts=collections.defaultdict(collections.Counter);areas={}
for group,names in {'Roman et narration':'roman|trilogie|livre i|livre ii|livre iii|narration|personnage|dénouement|poétique','Sorcellerie':'sorcellerie|citadelle|duels','Empire et Lumière':'empire|lumière|lexique lumineux','Art naturel':'naturels|art naturel','Runiques':'runiques|runes|golems','Sang et Nomades':'sang|nomades','Astrologie':'astrologie|géants','Tisserrands':'tissage|tisserrands|réplique','Origines':'genèse|prophètes|cosmologie|cosmogonie','JDR':'jeu|jdr','Bestiaire':'bestiaire|faune souterraine','Atlas et Terres':'atlas|simulation|balafres|géographie','Arts et énergie':'arts|arts mêlés|énergie|magie|liens','Histoire':'guerre|entre-deux-guerres|histoire|chronologie|cavaliers','Peuples et échanges':'économie|cultures|culture|politique|gastronomie|peuples|comptoirs','Édition et images':'édition|illustration|iconographie|héraldique|audiovisuel','Éloquence':'éloquence'}.items():
 for k in names.split('|'):areas[k]=group
for lot,prefix,lo,hi in [('C','8d81c80a',2228,3546),('B','64fa36e3',4685,7183),('A','49c7a430',3270,8499),('D','49c7a430',8500,10503)]:
 data=json.loads((D/'revue'/f'{lot}.json').read_text()); expected={i for i, in db.execute('select id from messages where role=? and session_id like ? and id between ? and ?',('user','local-'+prefix+'%',lo,hi))}; assert len(data)==len(expected) and {r['message'] for r in data}==expected,lot
 print(lot,len(data),sum(len(r['faits']) for r in data))
 for r in data:
  i=r['message'];tours.append([lot,i,r['classe'],len(r['faits']),', '.join(dict.fromkeys(x[0] for x in r['faits']))]);
  for j,(d,s,p,o,st) in enumerate(r['faits'],1):
   assert st in tags and all(isinstance(t,str) and t.strip() for t in (d,s,p,o));g=areas.get(d.casefold(),'Projet et méthode');counts[g][st]+=1;facts.append([f'{lot}.{i}.{j}',g,d,st,s,p.replace('_',' '),o,i]);
assert len({x[1] for x in tours})==len(tours)==471
assert not any(re.search(r'(?i)sk-[a-z0-9]{16}|plume-[a-f0-9]{10}|[A-Za-z0-9_]{42,}',str(x)) for x in facts)
w=Workbook();w.remove(w.active)
def sheet(name,head,widths,rows):
 s=w.create_sheet(name);s.sheet_view.showGridLines=False;s.freeze_panes='B2';s.append(head)
 for i,v in enumerate(widths,1):s.column_dimensions[col(i)].width=v
 for row in rows:s.append(row)
 for i,row in enumerate(s.rows,1):
  height=1
  for c,b in zip(row,widths):
   if c.data_type=='f':c.data_type='s'
   height=max(height,len(textwrap.wrap(str(c.value),int(.82*b))));c.font=Font(name='Calibri',size=11,bold=i==1 or c.column==1,color='F9D892' if i==1 else '562428' if c.column==1 else '30281D');c.fill=PatternFill('solid',fgColor='27191A' if i==1 else 'F4ECDB' if i%2 else 'FFFCF6');c.alignment=Alignment(wrap_text=True,vertical='center')
  s.row_dimensions[i].height=max(29,16*height+9)
 s.auto_filter.ref=s.dimensions
summary=[[g,*[a[t] for t in tags],sum(a.values())]for g,a in sorted(counts.items(),key=lambda kv:-sum(kv[1].values()))];total=['Ensemble',*[sum(r[i] for r in summary) for i in range(1,8)]];print(total,summary[:6]);sheet('Matières',['Cycle · 15–17 décembre 2026',*tags,'Mentions'],[35,14,14,14,14,14,14,15],[total,*summary]);sheet('Lecture',['Repère','Comment lire ce classeur privé'],[28,105],[['Périmètre','Trois conversations, lots C et B puis session A et D. Les numéros de messages renvoient à la base locale. Les tours comprennent reprises, questions techniques et hors sujet.'],['Unité','Une ligne = une mention contextualisée, pas nécessairement un fait distinct. Les réponses sont rattachées à la discussion, pas au mot près. Une question peut avoir reçu réponse plus tard.'],['Auteur','Position attribuée à Stan au cours de la séance. Consulter le message et les corrections plus récentes avant toute intégration. Ne pas additionner aux 52 relations du registre.'],['Piste','Suggestion non validée à ce stade. Rejet et dépassé gardent trace des exclusions et évolutions. Projet regroupe aussi des préférences éditoriales.'],['Contrôles','Sept prophètes, huit Arts. Symphonie avant sa chute puis Silencium. Les jardins naturels sont exclusivement urbains. La réplique des Rochefer est attribuée. Les noms des forêts rivales ne sont pas fixés.'],['Arbitrages','Le registre ancré constitue un sous-ensemble contrôlé du manuscrit. Les lots de revue ne le remplacent pas. Le classeur ne contient aucun texte brut des chats.']]);sheet('Mentions',['Réf.','Cycle','Domaine','Statut','Sujet','Relation','Objet et portée','Message'],[17,25,20,14,32,30, seventy:=70,13],sorted(facts,key=lambda x:x[-1]));sheet('Tours',['Lot','Message','Classe','Mentions','Domaines'],[12,16,18,14,75],sorted(tours,key=lambda x:x[1]));sheet('Registre ancré',['Identifiant','Sujet','Relation','Objet','Message lié','Extrait des fondations'],[36,24,24,26,16,99],[[k,*[r[x] for x in ['sujet','relation','objet','message','extrait']]] for k,r in active.items()]);w.save(base);v=load_workbook(base,read_only=True);assert list(v['Mentions'].values)[1:]==[tuple(r) for r in sorted(facts,key=lambda x:x[-1])];print([(s.title,s.max_row-1) for s in v]);print(collections.Counter(r[2] for r in tours))
