"""Tiré à part du récit : page unique, polices et gravure embarquées, sans modèle ni réseau."""
from base64 import b64encode
from pathlib import Path
import sys
from lecture import REC,ROOT,SITE,load,escape,markdown,math

def feuille(source=None):
    c=load(REC/'lecture.json');body=(source or REC/'chapitre-i.md').read_text();txt=(SITE/'chapitre.html').read_text().split('<section class="marge">')[0].split('<article',1)[1].replace('@@TITLE@@',escape(c['chapitre'])).replace('@@LIEU@@',escape(c['lieu'])).replace('@@MIN@@',str(math.ceil(len(body.split())/220))).replace('@@BODY@@',markdown(body))
    if source is not None:
        txt=txt.replace('Nouvelle proposée','Épreuve privée · II',1)
    txt=txt[:txt.index('<a href=')]+txt[txt.index('</a>')+4:]
    def embed(f,mime):return 'data:'+mime+';base64,'+b64encode((ROOT/'wiki'/f).read_bytes()).decode()
    fonts=''.join('@font-face{font-family:'+f+';src:url('+embed(f+'.woff2','font/woff2')+')}'for f in ('eb','fell','cinzel'))
    txt=txt.replace('planches/commerce.webp',embed('planches/commerce.webp','image/webp'))
    style='*{box-sizing:border-box}body{margin:0;background:#efe4cd;color:#2b2118}main{padding:clamp(12px,5vw,76px)}.roman{text-wrap:pretty}small{display:block;text-align:center;font:16px cinzel,serif;letter-spacing:.12em}.notice{margin-bottom:0}'+(SITE/'lecture.css').read_text()
    if source is not None:
        style+='.cahier .roman>p:first-child:first-letter{float:none;font:inherit;padding:0;color:inherit}.cahier .roman>p:first-child:first-line{font-variant:small-caps;letter-spacing:.04em}.cahier .frontispice .notice{opacity:1}.cahier .roman p+p{margin-top:.23em}small{font-size:13px;letter-spacing:.08em}'
    return '<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(c['chapitre'])+'</title><style>'+fonts+style+'</style><body><main><article'+txt+'<small>Les Chroniques des Arts · Épreuve de lecture</small></article></main></body></html>'
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sortie',type=Path)
    parser.add_argument('--v2',action='store_true',help='Épreuve privée, ne remplace pas le chapitre soumis.')
    args=parser.parse_args()
    if args.v2 and (not args.sortie.resolve().is_relative_to((ROOT/'edition/lectures').resolve()) or args.sortie.name=='Le-prix-de-la-terre.html'):
        parser.error('Créer un fichier distinct dans edition/lectures pour cette épreuve privée.')
    args.sortie.write_text(feuille(REC/'essais/chapitre-i-v2.md' if args.v2 else None))
