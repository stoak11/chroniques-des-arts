from PIL import Image,ImageOps
from pathlib import Path
import urllib.request,concurrent.futures,json
names='siege famine invention exode traite commerce culte ombre chantier tour bazar duel ville ange ecuries hospice canopee ecorce mycele plume forge forum golems fer iles veuve grotte detroit camp marque gue tambour temple sel geant condor theatre niches voyage pont port tritons voiles conseil'.split()
ids='ySyVigmBOx3od-62ZbzGi_3aUzOXf9 wm1bwYixUrFf2aH_cihjG_4jdUTGvP VF8-j5M14TpK2ugoFLb48_GghuR2n1 p3FXA_5BN42w1wuoZOKZN_2cbSrdJT WL8KN3SjhUddCKYGY2G2y_KkSIgGCo EsMvUeE1FymFz0mg2Lcwi_RQhN6lqE eHgrRI2OE2c3CqPxTetS1_Xo7BzH6U WwKVta7k6BmhwnK2HENUt_oQMf9otW LVPKfmGHEDBOTxbNpjIba_8IuUu6A2 F6eMigWfH61z5Gu62aVOe_81EGnysV Qpt42TRr1bEwyWf5SCLJW_DNWyZtzo'.split()
Path('edition/planches').mkdir(exist_ok=True);Path('press').mkdir(exist_ok=True)
canvas=Image.new('RGB',(1080,11*153))
def job(i):
 p=Path('press')/f'{i}.png'
 if not p.exists():urllib.request.urlretrieve('https://v3b.fal.media/files/b/0ab6a32'+('7' if i<6 else 'a')+'/'+ids[i]+'.png',p)
 a=Image.open(p).convert('L');w=a.width//2;h=a.height//2
 for j in range(4):
  x=j%2*w;y=j//2*h;name=names[i*4+j];im=ImageOps.colorize(ImageOps.autocontrast(a.crop((x+9,y+9,x+w-9,y+h-9)),cutoff=.4),'#090808','#fff9e9');im.save('edition/planches/'+name+'.webp',quality=95);canvas.paste(im.resize((267,149)),(j*270,i*153))
with concurrent.futures.ThreadPoolExecutor(6) as pool:list(pool.map(job,range(len(ids))))
canvas.save('contact.jpg',quality=90)
print([(i,x['title']) for i,x in enumerate(json.load(open('edition/lore.json')))])