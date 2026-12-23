from playwright.sync_api import sync_playwright
from PIL import Image
import os,random,json,math
from pathlib import Path
os.chdir(Path(__file__).parent);random.seed(147)
names='''Solvère Clairvahl Luminia Saint-Aurèle Orsenne Val-des-Cloches Monteil Sainte-Cire Prieuré-Haut
Tour-des-Vents Halstadt Forgevert Carmine Les-Degrés Lanterne-Froide Nacreval Rochebrune Cabestan
Thunderfell Hall-des-Pères Mine-Profonde Forge-du-Fer Skarheim Laitier-Noir Dûn-Haut Brisecol Bas-Fourneau
Mycelia Vert-Profond Clairière-qui-parle Sylvael Frêne-Creux Les-Fougères Ormaie Racine-Blanche Haut-Sève
Plaine-Rouge Dune-des-Os Gué-des-Crin Crête-Rase Lait-Noir Cercle-Roux Épine-Sèche Les-Sept-Feux Piste-Sourde
Zodiaque Cité-de-Cristal Miraj Zahrâ Al-Sef Tel-Azir Zouraq Kharem Dahr
Verselle La-Césure Répons Chambre-Vide Octave Le-Refrain Anaphore Muetteval Les-Seuils
Véline Les-Loges La-Trame Filandre Le-Revers Contrejour Le-Plis Muerive Ourlet
Nahar Cale-des-Astres Souk-des-Vents Habra Dar-Naël Aïn-Sel Razia Bas-Prisme Grand-Bassin
Francmarché Orme-Libre La-Tresse Deux-Ponts Villedon L’Écluse Clos-Franc Argence La-Pesée
Mont-des-Fièvres Fort-aux-Draps Rougeval Clairgué Fosse-Brune La-Borne Virelande Marchegrise Champ-Salé
Grand-Quai Vingt-Voiles Havre-Court Grèvehaute Corderie Estacade Sablon Rive-Sèche Bassin-Vieux'''.replace('Le-Plis','Le-Pli').replace('Gué-des-Crin','Gué-des-Crins').splitlines()
mask=Image.open('edition/atlas/masque.png').convert('L');points=[[x,y] for x in range(20,980,5) for y in range(35,570,5) if all(mask.getpixel(((x+a)*3,(y+b)*3))>200 for a,b in [(0,0),(3,0),(-3,0),(0,3),(0,-3)]) and not(404<x<665 and y>536)]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('TMPDIR')+'/chromium');p=b.new_page();p.goto('http://127.0.0.1:8912/atlas/');sites=p.evaluate('sites.slice(0,19).map(s=>s.slice(1,3))');groups=p.evaluate('pts=>pts.map(([x,y])=>Array.from(document.querySelectorAll("#zones path")).findIndex(path=>path.isPointInFill(new DOMPoint(x,y))))',points);b.close()
allp=sites[:];data=[]
for i,line in enumerate(names):
 opts=[v for v,g in zip(points,groups) if g==i];print(i,len(opts));
 for j,name in enumerate(line.split()):
  def score(v):return min(math.dist(v,p) for p in allp)*random.uniform(.81,1.0)-.08*math.dist(v,sites[i])
  a=max(opts,key=score);allp.append(a);data.append([name,*a,i,j,[0,0,3,7,11,16,23,32,41][j]+(i*3+j)%3 if j>1 else 0])
print(len(data),len(set(t[0] for t in data)),min(math.dist(a,b) for i,a in enumerate(allp) for b in allp[i+1:]));Path('edition/atlas/bourgs.js').write_text('const bourgs='+json.dumps(data,ensure_ascii=False)+';')