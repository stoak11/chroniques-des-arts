from pathlib import Path
from PIL import Image,ImageOps
import urllib.request,concurrent.futures,shutil
rows=[('1/y15ZRDbmpvcoNtsBX-hfW_4H7csPcV','exode'),('4/YMrcVgGu-Te32zPytU-vl_B47BPrzE','iles'),('4/thQ3HcNecHN1KipOyGaMM_yR4YyFFk','siege famine invention chantier'),('4/xTn12w2qmTfYuXXeUnvEY_rneE5kW1','traite commerce culte ombre'),('4/si18HikMlYEqeCes9FPOQ_TaUgF1tm','fer ecorce gue bazar')]
d=Path('edition/planches');old=Path('press/premier');
if not old.exists():shutil.move(d,old)
d.mkdir(exist_ok=True)
def save(row):
 id,keys=row;p=Path('press/'+keys.split()[0]+'.png')
 if not p.exists():urllib.request.urlretrieve('https://v3b.fal.media/files/b/0ab6a34'+id+'.png',p)
 a=Image.open(p).convert('L');w=a.width//2;h=a.height//2
 for i,k in enumerate(keys.split()):
  x=i%2*w;y=i//2*h;b=a if ' ' not in keys else a.crop((x+10,y+10,x+w-10,y+h-10));b.save(d/(k+'.webp'),quality=95)
with concurrent.futures.ThreadPoolExecutor(5) as t:list(t.map(save,rows))
print(len(list(d.glob('*.webp'))))