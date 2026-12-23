import json,os,sqlite3,re,hashlib,secrets,sys,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
P=Path(__file__).resolve().parent
D=Path(os.getenv('STORE',P.parent/'data/plume'))
def db():return sqlite3.connect(D/'journal.db',timeout=10)
def init():
 with db() as c:c.executescript("""create table if not exists devices(hash primary key,name,ok default 0,created default current_timestamp);
 create table if not exists log(n integer primary key,op text unique,id text,body text,created default current_timestamp);
 create index if not exists history on log(id,n);
 create table if not exists edge(src text,rel text,dst text,n integer references log(n),primary key(src,rel,dst,n));create index if not exists incoming on edge(dst,rel);""")
def deck():
 result=[]
 for (i,l,k,t,b,g),who in zip(json.loads((P/'01.json').read_text()),['Jeunes mariés, graveur','Gouverneur, Sorciers','Gouverneur, familles runiques','Aubergiste','Doyenne','Gardiens des refuges','Deux prêtres','Tailleurs de gestes','Famille runique','Ouvriers','Grand-mère','Corben, relieur']):
  result.append(dict(id=i,place=l,kind=k,title=t,text=b,tags=g,who=who,era={'A11':'Après la Grande Chevauchée','A12':'Après les Voyages de Corben','A04':'Après la Rive sourde'}.get(i,'Époque à préciser'),state='À lire',rev=0))
 for f in sorted(D.glob('lot-*.json')):result+=json.loads(f.read_text())
 return result
def changes(n):
 with db() as c:return [dict(json.loads(b),rev=v) for v,b in c.execute('select max(n),body from log where n>? group by id order by max(n)',(n,))]
def record(x):
 if not isinstance(x,dict) or not re.fullmatch('[A-Za-z0-9_-]{1,70}',x.get('id','')) or not re.fullmatch('[a-f0-9-]{32,36}',x.get('op','')) or x.get('state') not in ('Garder','Retoucher','Écarter','Brouillon','Transmettre'):raise ValueError()
 if not all(isinstance(x.get(k,''),str) and len(x.get(k,''))<=(16000 if k in ('text','note') else 300) for k in ('place','kind','title','text','tags','who','era','note','cause','effect','source')) or not x.get('text','').strip():raise ValueError()
 with db() as c:
  c.execute('begin immediate');old=c.execute('select n from log where op=?',(x['op'],)).fetchone()
  if old:return old[0]
  if (c.execute('select max(n) from log where id=?',(x['id'],)).fetchone()[0] or 0)!=x['rev']:raise ValueError('conflit')
  n=c.execute('insert into log(op,id,body) values (?,?,?)',(x['op'],x['id'],json.dumps(x,ensure_ascii=False))).lastrowid
  for key,rel in [('place','situé'),('kind','catégorie'),('tags','thème'),('who','implique'),('era','époque'),('source','issu_de'),('cause','causé_par'),('effect','entraîne')]:
   for w in re.split('[·,;]',x.get(key,'')):
    if w.strip():c.execute('insert or ignore into edge values(?,?,?,?)',(x['id'],rel,key+':'+w.strip().casefold(),n))
  return n
class API(BaseHTTPRequestHandler):
 def emit(self,data,status=200,mime='application/json'):
  b=data if isinstance(data,bytes) else json.dumps(data).encode();self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'");self.end_headers();self.wfile.write(b)
 def do_GET(self):
  if self.path in ('/','/sw.js','/manifest.webmanifest'):
   f={'/':'index.html'}.get(self.path,self.path[1:]);return self.emit((P/f).read_bytes(),200,{'index.html':'text/html; charset=utf-8','sw.js':'text/javascript','manifest.webmanifest':'application/manifest+json'}[f])
  self.emit({},404)
 def do_POST(self):
  try:
   size=int(self.headers.get('Content-Length','0'));key=self.headers.get('X-Plume','')
   if not 0<size<=150000 or not re.fullmatch('[a-f0-9]{64}',key):return self.emit({},403)
   h=hashlib.sha256(key.encode()).hexdigest();x=json.loads(self.rfile.read(size))
   with db() as c:
    if self.path=='/join' and c.execute('select count(*) from devices where ok=0').fetchone()[0]<50:c.execute('insert or ignore into devices(hash,name) values(?,?)',(h,str(x['name'])[:50]))
    if not c.execute('select 1 from devices where hash=? and ok=1',(h,)).fetchone():return self.emit({},403)
   if self.path=='/save':return self.emit(record(x))
   if self.path=='/sync':return self.emit(dict(deck=deck(),changes=changes(int(x['cursor'])),report=json.loads((D/'bilan.json').read_text()) if (D/'bilan.json').exists() else {}))
   self.emit({},404)
  except (TypeError,KeyError,ValueError,AttributeError) as e:self.emit({},409 if str(e)=='conflit' else 400)
if __name__=='__main__':
 init()
 if len(sys.argv)==1:ThreadingHTTPServer(('0.0.0.0',8000),API).serve_forever()
 elif sys.argv[1]=='devices':
  with db() as c:print(c.execute('select rowid,name,created,ok from devices').fetchall())
 elif sys.argv[1] in ('allow','deny'):
  with db() as c:print(c.execute('update devices set ok=? where rowid=?',(int(sys.argv[1]=='allow'),int(sys.argv[2]))).rowcount)
 elif sys.argv[1]=='review':print(json.dumps([x for x in changes(0) if x['state']!='Brouillon'],ensure_ascii=False))
