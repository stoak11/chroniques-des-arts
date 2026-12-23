from pathlib import Path
import urllib.request,shutil,datetime,sys
R=Path(__file__).resolve().parents[1];S=R/'edition/terres';P=R/'wiki/terres';files=['run.json','atlas.js','style.css','index.html'];base='https://wie-be80.stanislasbanaszuk.com/codex/terres/'
assert all((S/f).is_file() for f in files);print(files)
if '--publish' not in sys.argv:quit()
B=R/'data/.backup'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')/'terres';B.mkdir(parents=True);P.mkdir(exist_ok=True)
for f in files:
 if (P/f).exists():shutil.copy2(P/f,B/f)
try:
 for f in files:shutil.copyfile(S/f,P/(f+'.tmp'));(P/(f+'.tmp')).replace(P/f)
 for f in files+['../atlas/','../atlas/masque.png','../atlas/relief.webp','../eb.woff2','../cinzel.woff2','../']:
  with urllib.request.urlopen(urllib.parse.urljoin(base,f),timeout=30) as u:
   assert u.status==200
   if f in files:assert u.read()==(S/f).read_bytes()
 print('OK',B)
except Exception:
 for f in files:
  if (B/f).exists():shutil.copy2(B/f,P/f)
  else:(P/f).unlink(missing_ok=True)
 raise
