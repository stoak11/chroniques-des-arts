"""Contrôle du site effectivement servi : chaque URL et ses octets, pas seulement le statut."""
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from urllib.parse import quote
import sys,hashlib,json
from publier_site import PUB,INTERDITS,pages_construites,cibles

def controle(url):
    pages=[p for p in pages_construites() if p.endswith('.html') and p not in INTERDITS]
    refs=set(pages)|set(cibles(pages))
    atlas=json.loads((PUB/'etat-atlas.json').read_text())
    refs.update('assets/illus/'+s+'.webp' for s in [*atlas['c']['pages'].values(),*atlas['c']['bestiary']])
    refs.update(['grain.png','eb.woff2','cinzel.woff2','fell.woff2','atlas/terre.webp'])
    def get(p):
        with urlopen(url.rstrip('/')+'/'+quote(p),timeout=25) as response:
            data=response.read()
            if response.status!=200 or not data or data!=(PUB/p).read_bytes():raise ValueError((p,response.status,'octets différents'))
            return (p,len(data),hashlib.sha256(data).hexdigest())
    with ThreadPoolExecutor(max_workers=5) as pool:res=list(pool.map(get,sorted(refs)))
    print('HTTP 200, octets identiques :',len(res),'ressources dont',len(pages),'pages,',sum(x[1]for x in res),'octets')
    for p,n,h in res:
        if p in ('index.html','chapitre-i.html','atlas-vivant.html','etat-atlas.json'):print(p,n,h)
if __name__=='__main__':controle(sys.argv[1])
