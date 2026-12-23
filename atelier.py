from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import urllib.request,concurrent.futures,os
os.chdir(Path(__file__).parent)
ids='vhxtMVJI7IRk4qkSzWRcO_TcXYPoCC OQjOEp_mPzxUcV4jz0qa__zZXN4f7v 6CGmADeW9_xxn-reD9GtS_6AzYMMo7 mHbRvQPTpUBROQ4MVBbYI_EfKfCdbe 6XlXYXfztHSKCPmKwmtwz_e84OIA9n nQuxBum7KsAOWEtwIey81_NkBThyvM gN1rXYRWid0AlY-vT0Ney_fMv3wGna xAF-5k1gMfZu2xsrN9YCi_U27cjnHE kKi89UNQy5TbmA5isFcXR_ywmz1X7m 9ilIbC9IpHIslUTJevn5T_fZmZUrag zzEckVKDnj8m9kkVax7LV_NfhefztL HLqZhbCCQstIp1_HLpQQF_zk99UdnL'.split()
def get(i):
 k='WCA'[i//4]+str(i%4+1);p=Path('press/'+k+'.png')
 if not p.exists():urllib.request.urlretrieve('https://v3b.fal.media/files/b/0ab6a40'+('1' if i<8 else '2')+'/'+ids[i]+'.png',p)
 im=Image.open(p).convert('L');im.save('edition/atelier/'+k+'.webp',quality=96);return im
with concurrent.futures.ThreadPoolExecutor(8) as t:ims=list(t.map(get,range(len(ids))))
print(len(ims),{a.size for a in ims});out=Image.new('L',(1280,3*180));
for i,im in enumerate(ims):out.paste(im.resize((318,178)),(i%4*320,i//4*180))
out.save('da.jpg',quality=93)