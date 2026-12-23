from PIL import Image,ImageDraw,ImageFilter
from pathlib import Path
import os
os.chdir(Path(__file__).parent)
a=Image.open('press/III-4.png').convert('L');tower=Image.open('press/vitres.png').convert('L').resize((345,230),Image.Resampling.LANCZOS);m=Image.new('L',tower.size);ImageDraw.Draw(m).polygon([(91,48),(211,47),(232,112),(248,138),(246,200),(223,216),(81,213),(66,186),(70,98)],255);a.paste(tower,(340,190),m.filter(ImageFilter.GaussianBlur(4)))
duel=Image.open('press/duel-ref.png').convert('L').resize(a.size,Image.Resampling.LANCZOS);m=Image.new('L',a.size);ImageDraw.Draw(m).polygon([(381,487),(429,471),(484,452),(565,457),(600,478),(649,524),(616,559),(393,554),(356,535)],255);a.paste(duel,(0,0),m.filter(ImageFilter.GaussianBlur(7)));a.save('edition/atelier3/arene.png')