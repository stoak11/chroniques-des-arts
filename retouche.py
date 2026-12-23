from PIL import Image,ImageDraw,ImageOps,ImageFilter
from pathlib import Path
import os
os.chdir(Path(__file__).parent)
d=Path('edition/atelier2')
a=Image.open('press/II-W1.png').convert('L');m=Image.new('L',a.size);p=[(423,332),(431,331),(440,338),(449,346),(464,352),(479,357),(486,360),(492,366),(505,372),(514,380),(522,393),(528,410),(532,418),(534,428),(531,440),(520,460),(515,504),(403,504),(393,350)];ImageDraw.Draw(m).polygon(p,fill=255);a.paste(a.crop((220,329,370,510)),(390,329),m.crop((390,329,540,510)).filter(ImageFilter.GaussianBlur(.65)));ImageDraw.Draw(a).line(p[2:14],fill=35,width=2);a.save(d/'W1.webp',quality=97);a.crop((337,258,690,526)).resize((706,536)).save('feet.png')
a=Image.open('press/final2.png').convert('L');a.crop((120,0,904,441)).resize((1024,576)).save(d/'W2.webp',quality=96)
Image.open('press/final1.png').convert('L').save(d/'W3.webp',quality=96)
out=Image.new('L',(1536,654));
for i,k in enumerate('WCA'):
 for j in range(4):out.paste(Image.open(d/f'{k}{j+1}.webp').resize((381,215)),(384*j,218*i))
out.save('comparatif.jpg',quality=95)