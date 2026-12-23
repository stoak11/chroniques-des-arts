from PIL import Image
import io,urllib.request,concurrent.futures
ids='5/K1LZf4Lm-7kXAk0hQWuYe_T15cRWly 5/2x2g--KjcfJ5dvt28LaKc_pa1eyMH3 5/GfiWY-9m22DBY4Zl3j3BQ_N09vLTQo 7/rghCnhy4U_7g4sd3-McV__zRHVcNrg 7/VSxkUHXDD0l_JWtEPI-lR_p11MBFU5'.split()
ids+=['c/QjXNnoJtVSABz5Cy5RzG0_Gir5lLzy','c/WyXVwHCcxQ2W7tMaJyK2N_H58cDuvv']
out=Image.new('RGB',(800,920))
def save(k):
 a=Image.open(io.BytesIO(urllib.request.urlopen('https://v3b.fal.media/files/b/0ab68cc'+ids[k]+'.png').read())).convert('RGB');w,h=a.size;print(k,w,h);a.save('../plate%d.png'%k)
 out.paste(a.resize((400,230)),(400*(k%2),230*(k//2)))
 if k==0:a.save('cover.webp',quality=93)
 else:
  for i in range(3):a.crop((w*i//3+10,0,w*(i+1)//3-10,h)).save(f'{3*(k-1)+i}.webp',quality=91)
with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(save,range(5,7)))
out.save('../proof.jpg')
Image.effect_noise((256,256),30).save('grain.png')