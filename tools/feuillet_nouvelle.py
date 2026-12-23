"""Feuillet d'une nouvelle : page autonome, polices et planche encodées dans le fichier.

Sert aux nouvelles qui ne passent pas par le cycle de `data/recit/` (chapitre, atlas, carte).
Usage : python tools/feuillet_nouvelle.py data/recit/nouvelles/X.md edition/lectures/X.html \
        --titre "..." --lieu "..." --planche iles.webp
"""
from base64 import b64encode
from html import escape
from pathlib import Path
import argparse
import math
import re

from markdown import markdown

ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / 'wiki'


def data_uri(path, mime):
    return 'data:' + mime + ';base64,' + b64encode(path.read_bytes()).decode()


def build(source, titre, lieu, tampon, planche, notice='Nouvelle proposée'):
    body = source.read_text(encoding='utf-8')
    body = re.sub(r'^#\s+.*\n+', '', body)                      # le titre est porté par le frontispice
    body = re.sub(r'^\*[^\n]*·[^\n]*\*\n+', '', body, count=1)  # la ligne de lieu aussi
    body = body.replace("'", '\u2019')
    minutes = math.ceil(len(body.split()) / 220)
    corps = markdown(body, extensions=['extra'])
    fonts = ''.join(
        '@font-face{font-family:%s;src:url(%s)}' % (f, data_uri(WIKI / (f + '.woff2'), 'font/woff2'))
        for f in ('eb', 'fell', 'cinzel')
    )
    style = (
        '*{box-sizing:border-box}body{margin:0;background:#efe4cd;color:#2b2118}'
        'main{padding:clamp(12px,5vw,76px)}.roman{text-wrap:pretty}'
        '.cahier .roman h2{font:400 clamp(26px,2.4vw,33px)/1.2 fell,serif;color:#6b4a22;'
        'margin:2.1em 0 .15em;padding-top:.9em;border-top:1px solid rgba(150,124,80,.45);'
        'letter-spacing:.01em}'
        '.cahier .roman h2+p{margin-top:.9em}'
        'small{display:block;text-align:center;font:16px cinzel,serif;letter-spacing:.12em}'
        + fonts
        + (WIKI / 'lecture.css').read_text(encoding='utf-8')
    )
    front = (
        '<article class="cahier"><div class="frontispice"><div>'
        '<div class="tampon">%s</div><h1>%s</h1><div class="lieu">%s</div>'
        '<p class="notice">%s · %d min de lecture</p></div>'
        '<img src="%s" alt=""></div><div class="roman">%s</div>'
        '<div class="fin">❦</div></article>'
        '<small>Les Chroniques des Arts · Feuillet de lecture</small>'
        % (escape(tampon), escape(titre), escape(lieu), escape(notice), minutes,
           data_uri(WIKI / 'planches' / planche, 'image/webp'), corps)
    )
    return ('<!doctype html><html lang="fr"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s</title><style>%s</style><body><main>%s</main></body></html>'
            % (escape(titre), style, front))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('sortie', type=Path)
    p.add_argument('--titre', required=True)
    p.add_argument('--lieu', required=True)
    p.add_argument('--tampon', default='Les Chroniques des Arts · Nouvelle')
    p.add_argument('--planche', default='iles.webp')
    a = p.parse_args()
    a.sortie.parent.mkdir(parents=True, exist_ok=True)
    a.sortie.write_text(build(a.source, a.titre, a.lieu, a.tampon, a.planche), encoding='utf-8')
    print(a.sortie, a.sortie.stat().st_size, 'octets')
