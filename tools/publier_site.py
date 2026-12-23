#!/usr/bin/env python3
"""publier_site.py — publie le wiki construit vers le site servi, avec preuves.

Ce que ce script remplace, et pourquoi il existe : le 16/12, une copie d'arbre
a effacé la page d'accueil, la feuille de style et la carte, puis un job d'atlas
a remplacé l'atlas dynamique par une page statique. Aucune erreur, aucune alerte.

Trois règles tenues ici :
  1. **Liste blanche implicite** : on publie ce que le build vient d'écrire dans
     `wiki-v2/`, rien d'autre. Aucun `cp -a` d'arbre.
  2. **Pages à design écrit à la main** (`index.html`, `carte.html`) : on n'y
     remplace QUE le bloc `<aside>` (la navigation). Le reste du fichier est
     vérifié identique, octet pour octet.
  3. **Contrôle après copie** : chaque lien et chaque image de chaque page
     publiée doit exister sur disque ; sinon, restauration automatique.

Usage :
  python3 tools/publier_site.py --dry-run
  python3 tools/publier_site.py
"""
from __future__ import annotations

import argparse
import re
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "wiki"
NEW = ROOT / "wiki-v2"
BACKUP = Path("/home/debian/work")

# Pages dont seul le bloc de navigation est repris.
ASIDE_ONLY = {"index.html", "carte.html"}
# Pages possédées par un autre outil (ou une autre chaîne) : jamais touchées.
INTERDITS = {"atlas/index.html", "simulation.html", "atelier/index.html"}

LIEN = re.compile(r'(?:href|src)="([^"#?]+)"')
EXT = (".html", ".css", ".js", ".webp", ".png", ".jpg", ".svg", ".woff2", ".ico", ".mp4", ".txt")


def aside_block(text: str) -> str | None:
    match = re.search(r"<aside>.*?</aside>", text, flags=re.S)
    return match.group(0) if match else None


def pages_construites() -> list[str]:
    plan = NEW / ".build-plan.json"
    if not plan.exists():
        raise SystemExit("wiki-v2/.build-plan.json absent — relancer tools/build.py")
    return json.loads(plan.read_text(encoding="utf-8"))


def cibles(pages, root=PUB):
    from bs4 import BeautifulSoup
    from urllib.parse import urlsplit,unquote
    found=set()
    for rel in pages:
        if not rel.endswith('.html'):continue
        doc=BeautifulSoup((root/rel).read_text(),'html.parser')
        for tag in doc.select('[href],[src],[data-fichier]'):
            for attr in ('href','src','data-fichier'):
                u=urlsplit(tag.get(attr,''))
                if not u.path or u.netloc or u.scheme:continue
                target=(root/rel).parent / unquote(u.path)
                found.add(target.resolve().relative_to(root.resolve()).as_posix())
    return sorted(found)


def controler_liens(pages):
    return [ref for ref in cibles(pages) if not (PUB/ref).exists()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verifier-http", help="URL du site ; vérifier ses ressources et restaurer sur erreur")
    args = ap.parse_args()

    if not (NEW / "sommaire.html").exists():
        print("wiki-v2/ n'est pas construit — lancer tools/build.py --out wiki-v2")
        return 2

    pages = pages_construites()
    refus = [p for p in pages if p in INTERDITS]
    from filecmp import cmp
    # Ne jamais recopier les sorties statiques préexistantes d'un autre atelier.
    pages = [p for p in pages if p not in INTERDITS]
    if any(not isinstance(p,str) or p.startswith('.') or not (NEW/p).resolve().is_relative_to(NEW) or not (PUB/p).resolve().is_relative_to(PUB) for p in pages):
        raise ValueError('Chemin de publication invalide')
    a_publier = [p for p in pages if not (PUB/p).exists() or not cmp(NEW/p,PUB/p,shallow=False)]
    autorises={'entries.js','profiles.js','lecture.css','atlas-vivant.js','atlas-vivant.css','etat-atlas.json'}
    autorises.update(p.name for p in (ROOT/'data/site').glob('*') if p.suffix in ('.js','.css'))
    from bac_table import PDFS
    autorises.update(PDFS)
    for p in a_publier:
        if '/' in p or not (p.endswith('.html') or p in autorises):
            raise ValueError('Hors liste de diffusion : '+p)
    a_publier.sort(key=lambda p:(p in ASIDE_ONLY,p.endswith('.html'),p))
    print(f"pages construites : {len(pages)}")
    print(f"protégées (non copiées) : {', '.join(sorted(INTERDITS))}")
    if refus:
        print(f"  ⚠ ignorées bien que présentes dans le build : {refus}")
    print(f"navigation seule reprise : {', '.join(sorted(ASIDE_ONLY))}")

    if args.dry_run:
        for rel in a_publier:
            ancien = (PUB / rel)
            taille = ancien.stat().st_size if ancien.exists() else 0
            print(f"  {rel:<46} {taille:>7} → {(NEW / rel).stat().st_size:>7} o"
                  + ("   (aside seul)" if rel in ASIDE_ONLY else ""))
        print("\n(dry-run : rien n'a été écrit)")
        return 0

    sauve = BACKUP / f"wiki-{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns()}"
    sauve.mkdir(parents=True)
    remplaces=[]
    try:
        for rel in a_publier:
            dst,src=PUB/rel,NEW/rel
            if dst.exists():shutil.copy2(dst,sauve/rel)
            content=src.read_bytes()
            if rel in ASIDE_ONLY:
                avant=dst.read_bytes().decode();bloc=aside_block(content.decode())
                if not bloc or not aside_block(avant):raise ValueError('Navigation introuvable '+rel)
                after=avant.replace(aside_block(avant),bloc,1)
                if after.replace(bloc,'',1)!=avant.replace(aside_block(avant),'',1):raise ValueError(rel)
                content=after.encode()
            tmp=dst.with_name('.'+rel+'.codex-part')
            tmp.write_bytes(content);tmp.replace(dst);remplaces.append(rel)
        casses=controler_liens(pages)
        if casses:raise ValueError('Liens cassés : '+str(casses[:12]))
        if args.verifier_http:
            import subprocess
            subprocess.run([sys.executable,str(ROOT/'tools/recette_http.py'),args.verifier_http],check=True)
    except BaseException:
        for rel in reversed(remplaces):
            if (sauve/rel).exists():shutil.copy2(sauve/rel,PUB/rel)
            else:(PUB/rel).unlink(missing_ok=True)
        print('Site restauré après échec');raise
    print(f'{len(remplaces)} fichiers publiés · sauvegarde dans {sauve}')
    print('Tous les liens et toutes les images des pages publiées existent')
    return 0

if __name__=='__main__':raise SystemExit(main())
