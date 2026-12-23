#!/usr/bin/env python3
"""build.py — génère le site du codex depuis data/.

Une base (`data/lore.json`, `data/game.json`, `data/pages.json`), une sortie.
Les pages naissent avec le gabarit du site (folio.css) : fil d'Ariane, citation
d'ouverture, sommaire à ancres réelles, chapitres repliables, précédent/suivant
dans la section, et un menu où chaque section est un `<aside> > details`.

Remplaçait un gabarit qui produisait une page « style wiki » distincte du reste
du site : l'accueil, les fiches de classe et l'éditeur parlaient une langue
visuelle, les 60 pages de monde une autre, et le menu servait 91 liens à plat.

Contrat inchangé : chaque corps porte `data-src="lore.json#<id>#body"` et son
empreinte, donc `tools/mirror.py` remonte toujours une correction faite dans le
HTML ; le build n'écrase jamais une page éditée à la main (manifeste).

Usage :
  python3 tools/build.py --out wiki-v2        # build de contrôle
  python3 tools/publier_site.py --dry-run    # diffusion contrôlée uniquement
  python3 tools/build.py --force              # migration de gabarit assumée
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import unicodedata
from pathlib import Path

from markdown import markdown

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
WIKI_SRC_DIR = ROOT / "wiki"
MANIFEST_PATH = ROOT / ".build-manifest.json"

SECTIONS = [
    ("Monde", "Le monde"),
    ("Arts", "Les huit arts"),
    ("Peuples", "Les peuples"),
    ("Bestiaire", "Bestiaire"),
    ("Récits", "Récits et roman"),
    ("Variantes", "Variantes hors canon"),
]
JDR = "Jeu de rôle"

GAME_TEXT = {"regles.html":"rules", "adversaires.html":"bestiary", "scenarios.html":"adventures"}

EMBLEM_BY_ART = {
    0: "art-lumineux",
    1: "art-sorcellerie",
    2: "art-naturel",
    3: "art-runique",
    4: "art-sang",
    5: "art-astrologie",
    6: "art-tisserrand",
    7: "art-eloquence",
}
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]

LOGO = ('<svg viewBox="0 0 100 100" fill="none" stroke="#c59d57">'
        + "".join(f'<path transform="rotate({i * 15} 50 50)" d="M48 26L50 '
                  f'{1 if i % 3 == 0 else 10 if i % 2 else 6} 52 26"/>' for i in range(24))
        + '<circle cx="50" cy="50" r="25"/><circle cx="50" cy="50" r="22"/>'
          '<path d="M29 50Q50 28 71 50Q50 72 29 50Z"/><circle cx="50" cy="50" r="9" fill="#821d18"/>'
          '<path d="M50 41L53 50 50 59 47 50Z" fill="#f3d595"/></svg>')

HEAD = ('<!doctype html><html lang=fr><meta charset=utf-8>'
        '<meta name=viewport content="width=device-width,initial-scale=1">'
        '<meta name=robots content="noindex,nofollow,noarchive">'
        '<title>{title} · Les Chroniques des Arts</title>'
        '<link rel=stylesheet href=folio.css><link rel=stylesheet href=notes.css>'
        '<link rel=stylesheet href=codex.css>')


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


SITE = DATA_DIR / "site"
OUVERTURE = read_json(SITE / "ouverture.json")
RELIURE = ("reliure.css", "reliure.js")
REV = hashlib.sha256(b''.join((SITE / name).read_bytes() for name in RELIURE)).hexdigest()[:12]
PARCOURS = read_json(SITE / 'parcours.json')
CARNETS = read_json(SITE / 'carnets.json')


def sha1_text(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"


# ---------------------------------------------------------------- rendu markdown
def render_prose(body: str) -> tuple[str, list[tuple[int, str, str]]]:
    """Rend le markdown en posant des ancres réelles sur les titres.

    Renvoie le HTML et la liste (niveau, ancre, libellé) des titres, pour que le
    sommaire de page pointe sur quelque chose qui existe : l'ancien wiki portait
    des `[..](#s0)` écrits à la main sans ancre en face.
    """
    rendered = markdown(body, extensions=["extra", "sane_lists", "nl2br"])
    headings: list[tuple[int, str, str]] = []

    def add_id(match: re.Match) -> str:
        level, inner = int(match.group(1)), match.group(2)
        label = re.sub(r"<[^>]+>", "", inner).strip()
        anchor = f"s{len(headings)}"
        headings.append((level, anchor, label))
        return f'<h{level} id="{anchor}">{inner}</h{level}>'

    rendered = re.sub(r"<h([234])>(.*?)</h\1>", add_id, rendered, flags=re.S)
    rendered = rendered.replace("<table>", "<div class=scroll><table>").replace("</table>", "</table></div>")
    return rendered, headings


def toc_html(headings: list[tuple[int, str, str]]) -> str:
    """Sommaire de page : chapitres de niveau 2, sous-titres en retrait.

    Seuil : au moins trois titres. Un seul chapitre et deux sous-titres suffisent
    à s'y perdre dans une page de deux cents mots, mais un sommaire de deux lignes
    n'aide personne.
    """
    if len(headings) < 3:
        return ""
    parts = []
    for level, anchor, label in headings:
        if level > 3:
            continue
        cls = "" if level == 2 else ' class="sub"'
        parts.append(f'<a{cls} href="#{anchor}">{esc(label)}</a>')
    return ('<div class=toc><button type=button id=plier class=plier>Replier</button>'
            + "".join(parts) + "</div>")


# ---------------------------------------------------------------- navigation
def page(pages, url):
    return next(p for p in pages if p['url']==url and p.get('nav',True))


def collection(pages, group):
    entries=[p for p in pages if p['group']==group and p.get('nav',True)]
    if group==JDR:
        by_url={p['url']:p for p in entries}
        seq=[]; current='rpg.html'
        while current:
            entry=by_url.pop(current)
            seq.append(entry); current=entry['next']
        if by_url:raise ValueError('Pages de jeu isolées : '+str(list(by_url)))
        return seq
    return entries


FICTIONS=[('chapitre-i.html','Le prix de la terre'),('la-releve.html','La relève'),('les-petits.html','Les petits'),('les-places-au-soleil.html','Les places au soleil')]
def selection(panel=False,active=None):
    links=''.join('<a '+('aria-current="page" ' if u==active else '')+f'href="{u}">{t}</a>' for u,t in FICTIONS)
    if panel:return '<details class="fiction-nav"'+(' open' if active==FICTIONS[0][0] else '')+'><summary>Nouvelles<small>4</small></summary><nav aria-label="Nouvelles">'+links+'</nav></details>'
    return '<div class="selection-lire" id="nouvelles"><strong>Roman et nouvelles</strong><div>'+links+'</div></div>'

PORTAILS='<nav class="portails" aria-label="Grandes sections"><a href="sommaire.html#nouvelles">Lire</a><a href="sommaire.html#monde">Univers</a><a href="atlas-vivant.html">Atlas</a><a href="rpg.html">Jeu de rôle</a></nav>'
def build_nav(pages,active):
    def link(url,title,cls=''):
        on=' aria-current="page"' if active==url else ''
        return f'<a class="{cls}" href="{url}"{on}>{esc(title)}</a>'
    def group(g,title,keep=lambda e:True):
        rows=[e for e in collection(pages,g) if keep(e)]
        op=' open' if any(e['url']==active for e in rows) else ''
        return f'<details{op}><summary>{title}<small>{len(rows)}</small></summary><nav aria-label="{title}">'+''.join(link(e['url'],e['title']) for e in rows)+'</nav></details>'
    def part(title,body):
        return f'<section class="partie"><strong>{title}</strong>{body}</section>'
    timeline={'chronologie.html','guerres.html','guerres-tisserrandes.html','continent-et-routes.html'}
    return (link('sommaire.html','Sommaire général','guide')+
        part('I · Lire',selection(True,active)+link('carnets.html','Carnets de cendre','guide')+group('Récits','Personnages et roman'))+
        part('II · Univers',group('Monde','Origines',lambda e:e['url'] not in timeline)+group('Arts','Les arts')+group('Peuples','Peuples')+group('Bestiaire','Bestiaire')+group('Variantes','Variantes hors canon'))+
        part('III · Atlas et histoire','<div class="acces">'+link('atlas-vivant.html','Atlas vivant','atlas')+'</div>'+group('Monde','Routes et chronologie',lambda e:e['url'] in timeline))+
        part('IV · Jeu de rôle',link('rpg.html','Table et compagnon','guide')+group(JDR,'Classes',lambda e:e['url'].startswith('classe-'))+group(JDR,'Édition courte',lambda e:e['url']!='rpg.html' and not e['url'].startswith('classe-'))))


def acces(active: str, panel=False) -> str:
    c=OUVERTURE['chapitre'];a=OUVERTURE['atlas']
    items=[('chapitre',c['url'],c['numero']+' · '+c['titre']),
           ('carnets','carnets.html','Carnets de cendre'),('atlas',a['url'],'Atlas vivant · Carte et frise')]
    items.pop(0)
    if panel:items.insert(0,('sommaire','sommaire.html','Sommaire général'))
    links=[]
    for key,url,title in items:
        on=' aria-current="page"' if url==active else ''
        links.append(f'<a class="{key}" href="{esc(url)}"{on}>{esc(title)}</a>')
    return '<div class="acces">'+''.join(links)+'</div>'


def frontispice() -> str:
    c, image = OUVERTURE["chapitre"], OUVERTURE["frontispice"]
    return (f'<template id="frontispice" data-ancien="{esc(OUVERTURE["atlas"]["ancienne_url"])}">'
            f'<img class="mer" src="{esc(image["src"])}" alt="{esc(image["alt"])}" fetchpriority="high">'
            f'<div class="invitation"><small>{esc(c["numero"])} · {esc(c["statut"])}</small>'
            f'<h2>{esc(c["titre"])}</h2><span>{esc(c["lieu"])}</span>'
            f'<a class="btn red" href="{esc(c["url"])}">Lire le chapitre →</a></div>'+selection()+PORTAILS+'</template>')


def aside(pages: list[dict], active: str) -> str:
    home=' aria-current="page"' if active=='index.html' else ''
    return (f'<aside><link rel="stylesheet" href="reliure.css?v={REV}"><script defer src="reliure.js?v={REV}"></script>' 
            + (frontispice() if active == "index.html" else "")
            + f'<a href=index.html class=brand aria-label="Accueil"{home}>' + LOGO
            + 'Les Chroniques<span>des Arts</span></a>'
              '<input type=search aria-label="Rechercher dans le codex" placeholder="Rechercher dans le codex…">'
              '<div class="decompte" role="status"></div><div class=result></div><div id=contents>'
            + build_nav(pages, active) + "</div></aside>")


def wrap(title: str, pages: list[dict], active: str, body: str) -> str:
    return (HEAD.format(title=esc(title))
            + "<body><header><button id=menu>☰ &nbsp; Index</button>"
              "<a href=index.html>Les Chroniques des Arts</a></header>"
            + aside(pages, active)
            + f"<main>{body}</main>"
              "<script src=entries.js></script><script src=folio.js></script>"
              "<script src=codex.js></script></body></html>")


def footer(pages: list[dict], entry: dict) -> str:
    titles = {p["url"]: p["title"] for p in pages}
    group = entry.get("group", "")
    links = []
    if entry.get("prev"):
        prev = entry["prev"]
        links.append(f'<a class="prev" href="{esc(prev)}">← {esc(titles.get(prev, prev))}</a>')
    if group in dict(SECTIONS) or group == JDR:
        links.append(f'<a href="sommaire.html#{slug(group)}">↑ {esc(dict(SECTIONS).get(group, group))}</a>')
    if entry.get("next"):
        nxt = entry["next"]
        links.append(f'<a class="next" href="{esc(nxt)}">{esc(titles.get(nxt, nxt))} →</a>')
    return "<footer>" + "".join(links) + "</footer>"


# ---------------------------------------------------------------- pages de codex
def embleme(identifier: str) -> str:
    # Le fichier historique juxtapose des symboles hors du <svg> racine.
    sprite = (WIKI_SRC_DIR / "assets/emblems.svg").read_text(encoding="utf-8")
    match = re.search(rf'<symbol id="{re.escape(identifier)}"[^>]*>(.*?)</symbol>', sprite, re.S)
    return match.group(1) if match else ""


def illustration_html(spec: dict) -> str:
    """Une planche par page, déclarée dans data/illustrations/pages.json.

    Le cadre est réservé même si le fichier manque : la mise en page ne bouge pas
    quand la gravure arrive, et une page sans planche reste lisible.
    """
    src = str(spec.get("src") or "")
    if not src:
        return ""
    alt = esc(spec.get("alt") or "Planche")
    caption = esc(spec.get("caption") or "")
    cap_html = f'<figcaption class="caption">{caption}</figcaption>' if caption else ""
    return (f'<figure class="illustration" data-illustration="{esc(spec.get("id") or "")}">'
            f'<img src="{esc(src)}" alt="{alt}" loading="lazy">{cap_html}</figure>')


def lore_page(entry: dict, item: dict, pages: list[dict], illos: dict) -> str:
    rendered, headings = render_prose(item["body"])
    src_hash = sha1_text(item["body"])
    group_label = dict(SECTIONS).get(entry["group"], entry["group"])

    parts = ['<article><div class="crumb cap"><a href=index.html>Accueil</a> ✧ ',
             f'<a href="sommaire.html#{slug(entry["group"])}">{esc(group_label)}</a></div>']

    art = item.get("art")
    parts.append('<div class="ouverture"><div class="titre">')
    if entry["group"] == "Arts" and art in EMBLEM_BY_ART:
        emblem = EMBLEM_BY_ART[art].replace("art-", "emblem-", 1)
        parts.append('<div class="art-header"><svg class="art-emblem" width="80" height="80" '
                     'viewBox="0 0 80 80" aria-hidden="true">'
                     + embleme(emblem) + '</svg></div>')
    parts.append(f'<h1>{esc(item["title"])}</h1>')

    if item.get("quote"):
        parts.append('<blockquote><small>✦ &nbsp; Voix du monde · apocryphe</small>'
                     f'« {esc(item["quote"])} »</blockquote>')

    spec = (illos.get("by_lore_id") or {}).get(item["id"]) or (illos.get("by_url") or {}).get(entry["url"]) or {}
    figure = illustration_html(spec)
    # Le champ art identifie une affiliation, jamais une classe de départ.
    if entry['url'] in PARCOURS['carte']:
        label,query=PARCOURS['carte'][entry['url']]
        parts.append(f'<a class="vers-atlas" href="atlas-vivant.html?{esc(query)}">{esc(label)} →</a>')
    if entry['group']=='Variantes':
        parts.append('<p class="cap">Hypothèse de récit · hors chronologie commune</p>')

    parts.extend(["</div>", figure, "</div>", toc_html(headings)])
    parts.append(f'<div class="prose" data-src="lore.json#{esc(item["id"])}#body" '
                 f'data-hash="sha1:{src_hash}">{rendered}</div>')
    refs=[]
    for pair in PARCOURS['correspondances']:
        if entry['url'] not in pair:continue
        target=page(pages,next(u for u in pair if u!=entry['url']))
        refs.append(f'<a href="{esc(target["url"])}">{esc(target["title"])} →</a>')
    if refs:
        parts.append('<nav class="prolonger" aria-label="Lectures liées"><small>À lire aussi</small>'+''.join(refs)+'</nav>')
    parts.append(footer(pages, entry))
    parts.append("</article>")
    return wrap(item["title"], pages, entry["url"], "".join(parts))


def sommaire_page(pages: list[dict], lore_by_id: dict) -> str:
    total = sum(len(x["body"].split()) for x in lore_by_id.values())
    count = sum(1 for p in pages if p["generated_by"] == "data")
    parts = ['<article><div class="crumb cap"><a href=index.html>Accueil</a> ✧ Sommaire</div>',
             '<h1 id="debut">Sommaire du codex</h1>' ,
             f'<p class=lead>{count} entrées de monde · {total:,} mots</p>'.replace(",", " "),
             PORTAILS, selection(), acces("sommaire.html"), '<div class="rubriques">',
             *(f'<a href="#{slug(g)}">{esc(label)}</a>' for g, label in SECTIONS + [(JDR, JDR)]),
             '</div>']
    for group, label in SECTIONS:
        entries = [p for p in pages if p["group"] == group and p["generated_by"] == "data"]
        parts.append(f'<h2 id="{slug(group)}">{esc(label)}<small>{len(entries)}</small></h2>'
                     "<div class=indexe>")
        for entry in entries:
            words = len(lore_by_id[entry["lore_id"]]["body"].split())
            parts.append(f'<a href="{esc(entry["url"])}">{esc(entry["title"])}'
                         f"<small>{words} mots</small></a>")
        parts.append("</div>")
    parts.append(f'<h2 id="{slug(JDR)}">Jeu de rôle</h2><div class=indexe>')
    for e in collection(pages,JDR):
        parts.append(f'<a href="{esc(e["url"])}">{esc(e["title"])}</a>')
    parts.append("</div>")
    parts.append('<footer><a href="index.html">← Accueil</a><a href="#debut">Retour au sommaire ↑</a></footer>')
    parts.append("</article>")
    return wrap("Sommaire du codex", pages, "sommaire.html", "".join(parts))


# ---------------------------------------------------------------- pages de jeu
ATTRS = "Force Agilité Endurance Intellect Volonté Charisme Réserve Affinité Sensibilité".split()


def spells_html(klass: dict) -> str:
    out = []
    for spell in klass.get("spells", []):
        dice = sorted(set(re.findall(r"\b[1-9]\d?d(?:6|10|20)\b", spell["effect"], re.I)))
        buttons = "".join(f'<button data-dice="{d.lower()}">Lancer {d}</button>' for d in dice)
        body, _ = render_prose(spell["effect"])
        out.append(f"<section class=spell><h3>{esc(spell['name'])}</h3>{body}"
                   f"{buttons}<output aria-live=polite></output></section>")
    return "".join(out)


def classe_page(index, klass, pages):
    from regles_table import class05
    stats = ''.join(f'<label>{esc(k)}<b>{v}</b></label>' for k, v in zip(ATTRS,klass['stats'],strict=True))
    entry=page(pages,f'classe-{index}.html')
    ref=page(pages,PARCOURS['classes'][index][1])
    body,_=render_prose(klass['body'])
    title='Grimoire' if ref['group']=='Arts' else 'Techniques'
    parts=[
        '<article><div class="crumb cap"><a href="index.html">Accueil</a> ✧ '
        f'<a href="rpg.html">Jeu de rôle</a> ✧ Classe {ROMAN[index]}</div>',
        f'<h1>{esc(klass["name"])}</h1><p class="cap">{esc(klass["role"])}</p>',
        f'<p class="lead">{esc(klass["intro"])}</p>',
        f'<div class="actions"><a class="btn red" href="fiche.html?c={index}">Ouvrir ma fiche</a>'
        f'<a href="{esc(ref["url"])}">Dans le codex : {esc(ref["title"])} →</a></div>',
        class05(index),
        f'<div class="stats">{stats}</div><div class="prose">{body}</div>',
        f'<h2>{title}</h2>',spells_html(klass),footer(pages,entry),'</article>'
    ]
    return wrap(klass['name'],pages,entry['url'],''.join(parts))


def rpg_page(game,pages,portraits):
    tiles=''.join(f'<a class="plate" href="classe-{i}.html"><img src="{esc(portraits[i])}" alt="">'
                  f'<i>{ROMAN[i]}</i><div>{esc(k["name"])}</div></a>' for i,k in enumerate(game['classes']))
    hidden=[]
    for key,(name,url) in PARCOURS['voies'].items():
        desc=game['voies_cachees'][key]['nature']
        hidden.append(f'<li><a href="{esc(page(pages,url)["url"])}">{esc(name)}</a> · {esc(desc)}</li>')
    body=('<article class="jeu"><div class="crumb cap"><a href="index.html">Accueil</a> ✧ Jeu de rôle</div>'
          '<h1>Neuf départs pour l’aventure</h1><p class="lead">Huit fiches prêtes à jouer et une nouvelle voie à découvrir : <a href="#sans-art">le Sans-Art</a>.</p>'
          '<div class="actions"><a href="fiche.html">Retrouver ma fiche →</a><a href="regles.html">Règles de jeu →</a>'
          '<a href="adversaires.html">Adversaires →</a><a href="scenarios.html">Scénarios →</a></div>'
          f'<div class="tiles">{tiles}</div><h2 id="sans-art">Le Sans-Art</h2><p>Dans la prochaine édition, chacun commencera sans Art et composera son profil en dépensant son expérience. Partir sans Art ni compagnon magique donnera un important bonus d’XP réservé aux compétences de base. Vous pourrez apprendre un Art en chemin ou rester Sans-Art toute votre vie.</p><p>Le négociateur sait qui peut engager sa parole et à quel prix. Le maître d’armes lit une garde et enseigne à la rompre. Le voleur repère les passages et choisit ce qu’il peut emporter sans donner l’alerte.</p><p><em>Profil en conception. La fiche numérique actuelle propose les huit profils ci-dessus.</em></p><h2>Les deux voies cachées</h2>'
          f'<ul class="voies">{"".join(hidden)}</ul>'+footer(pages,page(pages,'rpg.html'))+'</article>')
    from bac_table import presentation
    body=body.replace('<h1>Neuf départs pour l’aventure</h1>',presentation(portraits)+'<h2>Première édition · Archives</h2><p>Ces anciens profils à six caractéristiques et leurs sauvegardes sont conservés séparément. Pour la traversée, utilise les fiches ci-dessus.</p>').replace('Dans la prochaine édition,','Dans le créateur de première édition, contrairement à la table ci-dessus,').replace('Dans le créateur de première édition, contrairement à la table ci-dessus, chacun commencera sans Art et composera son profil en dépensant son expérience.', 'À la table, chacun commence sans Art et compose son profil en dépensant son expérience.')
    return wrap('La première traversée · Jeu de rôle',pages,'rpg.html',body)


def jeu_annexe(entry,game,pages):
    url=entry['url']
    text='<article><div class="crumb cap"><a href="index.html">Accueil</a> ✧ <a href="rpg.html">Jeu de rôle</a> ✧ Édition à tester</div>'
    if url=='fiche.html':
        text+='<div id="sheet"></div><script src="profiles.js"></script>'
    else:
        body,heads=render_prose(game[GAME_TEXT[url]])
        # Conserver s0, s1, s2 des scénarios même en présence de sous-titres.
        numbers={a:f's{i}' for i,(_,a,_) in enumerate(h for h in heads if h[0]==2)}
        key=lambda a:numbers.get(a,'sub-'+a)
        body=re.sub(r'id="(s[0-9]+)"',lambda m:f'id="{key(m[1])}"',body)
        toc=toc_html([(n,key(a),t) for n,a,t in heads])
        text+=f'<h1>{esc(entry["title"])}</h1>{toc}<div class="prose">{body}</div>'
    return wrap(entry['title'],pages,url,text+footer(pages,entry)+'</article>')


def carnets(pages):
    entry=page(pages,'carnets.html')
    parts=['<article class="carnets"><div class="crumb cap"><a href="index.html">Accueil</a> ✧ <a href="sommaire.html">Sommaire</a></div>',
           '<h1>Carnets de cendre</h1><p class="lead">Quatorze lieux et coutumes à l’essai. Ces feuillets ne fixent ni les frontières ni l’histoire entre les guerres.</p>',
           '<div class="actions"><a href="atlas-vivant.html">Explorer l’atlas vivant →</a></div>',
           selection(),
           '<details class="table-notes"><summary>Choisir un feuillet</summary><div class="indexe">']
    for note in CARNETS:
        parts.append(f'<a href="#{esc(note["id"])}">{esc(note["titre"])}</a>')
    parts.append('</div></details>')
    for note in CARNETS:
        ref=page(pages,note['page'])
        parts.append(f'<section class="note" id="{esc(note["id"])}"><figure class="illustration">'
                     f'<img loading="lazy" src="{esc(note["image"])}" alt="{esc(note["titre"])}"></figure>'
                     f'<div><small>{esc(note["lieu"])}</small><h3>{esc(note["titre"])}</h3><p>{esc(note["texte"])}</p>'
                     f'<a href="{esc(ref["url"])}">{esc(ref["title"])} →</a></div></section>')
    parts.append('<footer><a href="sommaire.html">← Sommaire</a><a href="atlas-vivant.html">Atlas vivant →</a></footer></article>')
    return wrap(entry['title'],pages,entry['url'],''.join(parts))


def redirect_page(target: str, title: str) -> str:
    return ('<!doctype html><html lang=fr><meta charset=utf-8>'
            f"<title>{esc(title)}</title>"
            f'<meta http-equiv=refresh content="0;url={esc(target)}">'
            f'<link rel=canonical href="{esc(target)}">'
            f'<body><p><a href="{esc(target)}">{esc(title)}</a></p></body></html>')


# ---------------------------------------------------------------- fichiers
def write_if_changed(dst: Path, content: str | bytes) -> bool:
    new_bytes = content.encode("utf-8") if isinstance(content, str) else content
    if dst.exists() and dst.read_bytes() == new_bytes:
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(new_bytes)
    return True


def load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        try:
            return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def save_manifest(manifest: dict) -> None:
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def manifest_key(dst: Path) -> str:
    try:
        return dst.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return dst.resolve().as_posix()


def is_hand_edited(dst: Path, manifest: dict, key: str) -> bool:
    """Vrai si le fichier sur disque a été modifié depuis le dernier build."""
    entry = manifest.get(key)
    if not entry or not dst.exists():
        return False
    current = sha1_text(dst.read_bytes().decode("utf-8", errors="ignore"))
    return entry.get("hash_html") not in (None, current)


def copy_static_assets(out_dir: Path) -> list[str]:
    copied: list[str] = []
    for src in WIKI_SRC_DIR.rglob("*"):
        if not src.is_file() or src.suffix.lower() == ".html":
            continue
        rel = src.relative_to(WIKI_SRC_DIR)
        if rel.as_posix() in (*RELIURE, 'compagnon.js', 'personnage.js', 'traversee.js', 'lecture.css', 'atlas-vivant.css', 'atlas-vivant.js', 'etat-atlas.json', 'entries.js', 'profiles.js') or rel.parts[0] in {'atlas', 'atelier', 'atelier2', 'terres'} or rel.suffix in {'.py','.json'}:
            continue
        dst = out_dir / src.name if len(rel.parts) == 1 else out_dir / rel
        if write_if_changed(dst, src.read_bytes()):
            copied.append(rel.as_posix())
        copied.append(rel.as_posix())
    return sorted(set(copied))


def rewrite_nav(source_html: str, pages: list[dict], active: str) -> str:
    """Remplace le seul bloc `<aside>` d'une page écrite à la main."""
    new_aside = aside(pages, active)
    if re.search(r"<aside>.*?</aside>", source_html, flags=re.S):
        return re.sub(r"<aside>.*?</aside>", lambda _m: new_aside, source_html,
                      count=1, flags=re.S)
    return re.sub(r"(<header>.*?</header>)", lambda m: m.group(1) + new_aside,
                  source_html, count=1, flags=re.S)


def run(out_dir: Path, force: bool) -> int:
    lore = read_json(DATA_DIR / "lore.json")
    # Garder le dénouement dans le manuscrit, hors pages et index de recherche.
    for item in lore:
        item['body'] = item['body'].replace(' C’est ce lien que détruit le rituel de la trilogie.', '')
    lore_by_id = {x["id"]: x for x in lore}
    pages = read_json(DATA_DIR / "pages.json")
    game = read_json(DATA_DIR / "game.json")
    illos_path = DATA_DIR / "illustrations" / "pages.json"
    illos = read_json(illos_path) if illos_path.exists() else {}
    manifest = load_manifest()

    if [item[0] for item in PARCOURS['classes']] != [k['name'] for k in game['classes']]:
        raise ValueError('Correspondances de classe à réviser avant publication')
    portraits=[illos['by_lore_id'][page(pages,url)['lore_id']]['src'] for _,url in PARCOURS['classes']]
    for a,z in PARCOURS['correspondances']:
        page(pages,a); page(pages,z)
        if a==z:raise ValueError(a)
    for url in PARCOURS['carte']:page(pages,url)

    counters = {"written": 0, "unchanged": 0}
    blocked: list[str] = []
    search: list[list[str]] = []
    plan: list[str] = []
    ecrits_data: set[str] = set()

    def emit(rel_url: str, content: str, data_src: str | None, src_hash: str | None) -> None:
        dst = out_dir / rel_url
        key = manifest_key(dst)
        if not force and data_src and is_hand_edited(dst, manifest, key):
            blocked.append(rel_url)
            return
        plan.append(rel_url)
        if data_src:
            ecrits_data.add(key)
        if write_if_changed(dst, content):
            counters["written"] += 1
            manifest[key] = {"data_src": data_src, "hash_html": sha1_text(content),
                             "hash_source": src_hash}
        else:
            counters["unchanged"] += 1
            manifest.setdefault(key, {"data_src": data_src, "hash_html": sha1_text(content),
                                      "hash_source": src_hash})

    # 1. les pages de monde
    for entry in pages:
        if entry["generated_by"] != "data":
            continue
        item = lore_by_id[entry["lore_id"]]
        emit(entry["url"], lore_page(entry, item, pages, illos), f"lore.json#{item['id']}#body",
             sha1_text(item["body"]))
        search.append([entry["title"], entry["url"],
                       dict(SECTIONS).get(entry["group"], entry["group"]),
                       re.sub(r"[#*`>]", " ", item["body"])])

    # 2. sommaire
    emit("sommaire.html", sommaire_page(pages, lore_by_id), None, None)

    # 3. jeu de rôle : huit classes lisibles depuis data/game.json
    for index, klass in enumerate(game["classes"]):
        emit(f"classe-{index}.html", classe_page(index, klass, pages),
             None, None)
        search.append([klass["name"], f"classe-{index}.html", JDR, klass["body"]])
    emit("rpg.html", rpg_page(game, pages, portraits), None, None)
    search.append(["Neuf départs dont le Sans-Art", "rpg.html", JDR,
                   " ".join(c["name"] for c in game["classes"])])

    # la fiche de personnage lit `profiles` : la régénérer depuis la même base,
    # sinon `fiche.html` propose dix classes quand le livre en décrit huit.
    profiles=[{'name':k['name'],'stats':k['stats'],'book':spells_html(k),'portrait':portraits[i],
               'capacites':'Grimoire' if page(pages,PARCOURS['classes'][i][1])['group']=='Arts' else 'Techniques'}
              for i,k in enumerate(game['classes'])]
    plan.append("profiles.js")
    write_if_changed(out_dir / "profiles.js",
                     "const profiles=" + json.dumps(profiles, ensure_ascii=False)
                     + ";const attributes=" + json.dumps(ATTRS) + ";")

    # 4. renvois : anciennes adresses folio-N et classes retirées
    redirects = 0
    for entry in pages:
        alias = entry.get("alias")
        if alias:
            plan.append(alias)
            if write_if_changed(out_dir / alias, redirect_page(entry["url"], entry["title"])):
                counters["written"] += 1
            redirects += 1
    for stale,target,title in [('classe-8.html','rpg.html','Les huit classes'), ('classe-9.html','rpg.html','Les huit classes'),
                               ('timeline.html','atlas-vivant.html','Atlas vivant'),('bestiaire.html','sommaire.html#bestiaire','Bestiaire')]:
        emit(stale, redirect_page(target,title), None, None)
        redirects += 1

    for url in [*GAME_TEXT,'fiche.html']:
        entry=page(pages,url)
        emit(url,jeu_annexe(entry,game,pages),None,None)
        search.append([entry['title'],url,JDR,game[GAME_TEXT[url]] if url in GAME_TEXT else 'fiche de personnage'])
    emit('carnets.html',carnets(pages),None,None)
    search.append(['Carnets de cendre','carnets.html','Lectures',' '.join(n['titre']+' '+n['texte'] for n in CARNETS)])

    # Le chapitre et la carte proviennent du même état daté, jamais du JS ancien.
    from lecture import edition
    edition(emit,wrap,pages,search,LOGO)
    # 5. index de recherche du menu
    search.extend([['Accueil','index.html','Le codex',''],['Sommaire général','sommaire.html','Le codex','index']])
    if len(search)!=len({row[1] for row in search}) or {row[1] for row in search}!={p['url'] for p in pages if p['nav']}:
        raise ValueError('L’index de recherche diverge du plan des pages actives')
    plan.append("entries.js")
    write_if_changed(out_dir / "entries.js",
                     "const entries=" + json.dumps(search, ensure_ascii=False) + ";")

    # 6. Accueil protégé (aside seul) ; témoins hors navigation, conservés à part.
    legacy = 0
    for entry in pages:
        if entry["generated_by"] != "legacy":
            continue
        src = WIKI_SRC_DIR / entry["url"]
        if not src.exists():
            raise FileNotFoundError(src)
        text = src.read_bytes().decode("utf-8")
        content = rewrite_nav(text, pages, entry["url"]) if entry.get("nav", True) else text
        plan.append(entry["url"])
        if write_if_changed(out_dir / entry["url"], content):
            counters["written"] += 1
        legacy += 1

    # 7. fichiers statiques
    statiques = copy_static_assets(out_dir)
    plan.extend(statiques)
    # Les extensions publiées précédemment ne doivent pas écraser les sources.
    for name in RELIURE:
        emit(name, (SITE / name).read_text(encoding="utf-8"), None, None)
    from bac_table import PDFS
    for name, src in PDFS.items():
        plan.append(name)
        write_if_changed(out_dir / name, src.read_bytes())
    emit('compagnon.js',(SITE/'compagnon.js').read_text(),None,None)
    emit('personnage.js',(SITE/'personnage.js').read_text(),None,None)
    emit('traversee.js', (SITE/'traversee.js').read_text(), None, None)
    plan = sorted(set(plan))
    (out_dir / ".build-plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    copied = len(statiques)
    if out_dir.resolve().is_relative_to(ROOT):
        # Le manifeste ne garde que des pages miroir réellement présentes :
        # une adresse abandonnée (`folio-N.html` renvoyé vers la nouvelle) laisse
        # sinon une divergence que le miroir signale à chaque contrôle.
        couverts = {manifest_key(out_dir / rel) for rel in plan}
        gardes: dict = {}
        for cle, entree in manifest.items():
            if cle in couverts:
                if entree.get("data_src") and cle in ecrits_data:
                    gardes[cle] = entree
                continue
            chemin = ROOT / cle
            if chemin.exists() and sha1_text(chemin.read_bytes().decode("utf-8", errors="ignore")) == entree.get("hash_html"):
                gardes[cle] = entree
        save_manifest(gardes)

    print(f"sortie: {out_dir}")
    print(f"pages de monde: {sum(1 for p in pages if p['generated_by'] == 'data')}")
    print(f"pages écrites à la main: {legacy}")
    print(f"renvois: {redirects}")
    print(f"fichiers écrits: {counters['written']}")
    print(f"fichiers inchangés: {counters['unchanged']}")
    print(f"statiques copiés: {copied}")
    print(f"bloquées: {len(blocked)}")
    for rel in blocked:
        print(f"- {rel} (éditée à la main : tools/mirror.py pull ou --force)")
    return 3 if blocked else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Génère le site du codex depuis data/.")
    parser.add_argument("--out", default="wiki-v2", help="Dossier de sortie.")
    parser.add_argument("--force", action="store_true",
                        help="Écrase même les pages éditées à la main depuis le dernier build.")
    args = parser.parse_args()
    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    if out_dir.resolve().is_relative_to(WIKI_SRC_DIR.resolve()):
        parser.error("Utiliser wiki-v2 puis tools/publier_site.py")
    return run(out_dir, args.force)


if __name__ == "__main__":
    raise SystemExit(main())
