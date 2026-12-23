from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import urllib.request,concurrent.futures,os
os.chdir(Path(__file__).parent)
ids='EpB3KRP1UByRfaiom9jWS_zeXJXOVh U5h0kYYnOsyQFIXe6Jn6Z_1Z0Z2zgf 1lB53_-jcCdIzqJh2Zl_O_RiaUrZyl Ot5b_GLcpm_Oh87BdIjFK_fTZoeh7d A9tgo3P-Yd76UtNyUIO-X_KZdDwjoF 2qhOrnXSNsSZTU7F4of_8_1ceNE03g XPAAKYAOcO2u2nUPJ8wky_osr47ioq spGl4RrE7nGGu738we6rF_C7JTaWZC 1f_COq-TS67GQR_Z0fjlV_vz14WZiG bn-bnU2IFaHmQBWgstTs7_VdKigYuA wcKAiw-Fe7-18pJgF_rDj_DJGeOxk4 JvmR25Zq_aF34GQ8Psndk_Nsau8m1J'.split()
def get(i):
 k='WCA'[i//4]+str(i%4+1);p=Path('press/II-'+k+'.png')
 if not p.exists():urllib.request.urlretrieve('https://v3b.fal.media/files/b/0ab6a41'+('b' if i<11 else 'c')+'/'+ids[i]+'.png',p)
 im=Image.open(p).convert('L');im.save('edition/atelier2/'+k+'.webp',quality=96);return im
with concurrent.futures.ThreadPoolExecutor(8) as t:ims=list(t.map(get,range(len(ids))))
print(len(ims),{a.size for a in ims});out=Image.new('L',(1280,3*180));
for i,im in enumerate(ims):out.paste(im.resize((318,178)),(i%4*320,i//4*180))
out.save('da2.jpg',quality=93)