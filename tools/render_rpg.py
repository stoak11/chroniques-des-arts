#!/usr/bin/env python3
"""Render du livre RPG complet vers edition/rpg et wiki/rpg.

Sources:
- data/rpg/*.md (chapitres longs)
- data/rpg/illustrations.json (planches reservees ou images reelles)
- data/game.json (classes)
- data/bestiaire.json (creatures)
"""

from __future__ import annotations

import html
import json
import re
import shutil
import unicodedata
from pathlib import Path

from weasyprint import CSS, HTML

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RPG_DATA_DIR = DATA_DIR / "rpg"
EDITION_DIR = ROOT / "edition" / "rpg"
WIKI_DIR = ROOT / "wiki" / "rpg"

CHAPTERS: list[tuple[str, str]] = [
    ("01-monde", "Le monde et ses fractures"),
    ("02-personnage", "Creer un personnage"),
    ("03-regles", "Regles et resolution"),
    ("04-classes", "Les huit classes jouables"),
    ("10-voies-cachees", "Voies cachees"),
    ("05-bestiaire", "Bestiaire"),
    ("06-adversaires", "Adversaires humains"),
    ("07-mener", "Mener cette campagne"),
    ("08-scenarios", "Scenarios jouables"),
    ("09-colophon", "Colophon"),
    ("annexe-fiches", "Annexe: fiches"),
    ("annexe-index", "Annexe: index"),
]

PALETTE = {
    "ink": "#201611",
    "muted": "#5b4332",
    "line": "#8f6d45",
    "paper": "#f2e7ce",
    "box": "#f7efdc",
    "gold": "#c59d57",
    "red": "#821d18",
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def inline_markdown(text: str) -> str:
    escaped = html.escape(text, quote=False)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    return escaped


def markdown_to_html(markdown: str) -> str:
    lines = markdown.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    i = 0

    def is_table_line(line: str) -> bool:
        return line.strip().startswith("|") and line.strip().endswith("|")

    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            lvl = len(heading.group(1))
            out.append(f"<h{lvl}>{inline_markdown(heading.group(2).strip())}</h{lvl}>")
            i += 1
            continue

        if stripped.startswith(">"):
            block: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                block.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote>" + inline_markdown(" ".join(block)) + "</blockquote>")
            continue

        if stripped.startswith("- "):
            items: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            out.append("<ul>")
            for item in items:
                out.append(f"<li>{inline_markdown(item)}</li>")
            out.append("</ul>")
            continue

        if stripped.startswith("<!--") and stripped.endswith("-->"):
            out.append(stripped)
            i += 1
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[i].strip()))
                i += 1
            out.append("<ol>")
            for item in items:
                out.append(f"<li>{inline_markdown(item)}</li>")
            out.append("</ol>")
            continue

        if is_table_line(stripped):
            table_lines: list[str] = []
            while i < len(lines) and is_table_line(lines[i].strip()):
                table_lines.append(lines[i].strip())
                i += 1
            if len(table_lines) >= 2 and re.match(
                r"^\|\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|$",
                table_lines[1],
            ):
                headers = [c.strip() for c in table_lines[0].strip("|").split("|")]
                col_count = max(1, len(headers))
                col_width = 100.0 / col_count
                table_classes = ["table-fixed"]
                if col_count >= 6:
                    table_classes.append("table-paysage")
                out.append(f'<table class="{" ".join(table_classes)}"><colgroup>')
                for _ in range(col_count):
                    out.append(f'<col style="width:{col_width:.4f}%">')
                out.append("</colgroup><thead><tr>")
                for cell in headers:
                    out.append(f"<th>{inline_markdown(cell)}</th>")
                out.append("</tr></thead><tbody>")
                for raw in table_lines[2:]:
                    cells = [c.strip() for c in raw.strip("|").split("|")]
                    if len(cells) < col_count:
                        cells.extend([""] * (col_count - len(cells)))
                    elif len(cells) > col_count:
                        cells = cells[:col_count]
                    out.append("<tr>")
                    for cell in cells:
                        out.append(f"<td>{inline_markdown(cell)}</td>")
                    out.append("</tr>")
                out.append("</tbody></table>")
            else:
                out.append("<p>" + inline_markdown(" ".join(table_lines)) + "</p>")
            continue

        paragraph: list[str] = []
        while i < len(lines):
            probe = lines[i].strip()
            if (
                not probe
                or re.match(r"^(#{1,6})\s+", probe)
                or probe.startswith("> ")
                or probe.startswith("- ")
                or re.match(r"^\d+\.\s+", probe)
                or probe.startswith("<!--")
                or is_table_line(probe)
            ):
                break
            paragraph.append(probe)
            i += 1
        out.append("<p>" + inline_markdown(" ".join(paragraph)) + "</p>")

    return "\n".join(out)


def slugify(value: str) -> str:
    clean = unicodedata.normalize("NFKD", value)
    clean = "".join(ch for ch in clean if not unicodedata.combining(ch))
    clean = clean.lower()
    clean = re.sub(r"[^\w\s-]", "", clean, flags=re.UNICODE)
    clean = re.sub(r"[\s_]+", "-", clean)
    clean = re.sub(r"-{2,}", "-", clean).strip("-")
    return clean


def render_class_cards(game: dict) -> str:
    parts: list[str] = ['<section class="generated-block"><h2>Dossiers de classe</h2>']
    for class_data in game.get("classes", []):
        name = str(class_data.get("name", "Classe"))
        role = str(class_data.get("role", "Role"))
        intro = str(class_data.get("intro", ""))
        body = str(class_data.get("body", ""))
        stats = class_data.get("stats", [])
        spells = class_data.get("spells", [])
        equip = [
            "arme de voyage",
            "provisions x3",
            "vetement de route",
            "corde de 15 metres",
            "outil de metier",
        ]
        lowered = name.lower()
        if "pretre" in lowered:
            equip = ["insigne de sanctuaire", "manuel liturgique", "trousse de soins"] + equip
        elif "sorcier" in lowered:
            equip = ["focus grave", "parchemins vierges x4", "fiole de recharge"] + equip
        elif "runique" in lowered:
            equip = ["marteau de gravure", "supports runiques x4", "sac de poudre de fer"] + equip
        elif "condor" in lowered:
            equip = ["harnachement de vol", "lunettes anti-sable", "lance legere"] + equip
        elif "triton" in lowered or "maritime" in lowered:
            equip = ["charte de traite", "harpon de sauvetage", "lanterne etanche"] + equip
        elif "tisserrand" in lowered:
            equip = ["gant de reception", "masque social", "deux cachets anonymes"] + equip

        parts.append(f'<article class="class-card" data-classe="{html.escape(slugify(name))}">')
        parts.append(f"<h3>{inline_markdown(name)}</h3>")
        parts.append(f"<p><strong>Role:</strong> {inline_markdown(role)}</p>")
        parts.append(markdown_to_html(intro))
        parts.append(markdown_to_html(body))
        if stats:
            labels = [
                "Force",
                "Agilite",
                "Endurance",
                "Intellect",
                "Volonte",
                "Charisme",
                "Reserve energetique",
                "Affinite telurique",
                "Sensibilite energetique",
            ]
            parts.append(
                '<table class="table-fixed"><colgroup><col style="width:65%"><col style="width:35%"></colgroup>'
                "<thead><tr><th>Attribut</th><th>Valeur</th></tr></thead><tbody>"
            )
            for label, value in zip(labels, stats):
                parts.append(f"<tr><td>{label}</td><td>{value}</td></tr>")
            parts.append("</tbody></table>")
        parts.append("<h4>Equipement de depart</h4><ul>")
        for item in equip:
            parts.append(f"<li>{inline_markdown(item)}</li>")
        parts.append("</ul>")
        if spells:
            parts.append("<h4>Voie de progression en 5 rangs</h4>")
            rank_names = ["Rang I", "Rang II", "Rang III", "Rang IV", "Rang V"]
            chunks: list[list[dict]] = [[], [], [], [], []]
            for idx, spell in enumerate(spells):
                chunks[min(idx, 4)].append(spell)
            for rank, block in zip(rank_names, chunks):
                parts.append(f"<p><strong>{rank}:</strong></p><ul>")
                if block:
                    for spell in block:
                        n = inline_markdown(str(spell.get("name", "Capacite")))
                        e = inline_markdown(str(spell.get("effect", "")))
                        parts.append(f"<li><strong>{n}</strong>: {e}</li>")
                else:
                    parts.append("<li>Perfectionnement, doctrine, prestige de metier.</li>")
                parts.append("</ul>")
        parts.append("</article>")
    parts.append("</section>")
    return "\n".join(parts)


def render_bestiary_blocks(bestiary: dict) -> str:
    parts: list[str] = ['<section class="generated-block"><h2>Creatures structurees</h2>']
    for creature in bestiary.get("creatures", []):
        cid = str(creature.get("id", "creature"))
        name = str(creature.get("nom", "Creature"))
        desc = str(creature.get("description", ""))
        attrs = creature.get("attributs", {})
        parts.append(f'<article class="creature-card" data-creature="{html.escape(cid)}">')
        parts.append(f"<h3>{inline_markdown(name)}</h3>")
        parts.append(markdown_to_html(desc))
        parts.append(
            '<table class="table-fixed"><colgroup><col style="width:65%"><col style="width:35%"></colgroup>'
            "<thead><tr><th>Stat</th><th>Valeur</th></tr></thead><tbody>"
        )
        for src, label in [
            ("force", "Force"),
            ("agilité", "Agilite"),
            ("endurance", "Endurance"),
            ("intellect", "Intellect"),
            ("volonté", "Volonte"),
            ("charisme", "Charisme"),
        ]:
            parts.append(f"<tr><td>{label}</td><td>{attrs.get(src, '-')}</td></tr>")
        parts.append(
            f"<tr><td>Reserve energetique</td><td>{creature.get('reserve_energetique', '-')}</td></tr>"
        )
        parts.append(f"<tr><td>Affinite telurique</td><td>{creature.get('affinite_telurique', '-')}</td></tr>")
        parts.append(f"<tr><td>Dangerosite</td><td>{creature.get('dangerosite', '-')}</td></tr>")
        parts.append("</tbody></table>")
        atks = creature.get("attaques", [])
        if atks:
            parts.append(
                '<table class="table-fixed"><colgroup><col style="width:34%"><col style="width:22%">'
                '<col style="width:22%"><col style="width:22%"></colgroup>'
                "<thead><tr><th>Attaque</th><th>Type</th><th>Degats</th><th>Portee</th></tr></thead><tbody>"
            )
            for attack in atks:
                parts.append(
                    "<tr>"
                    f"<td>{inline_markdown(str(attack.get('nom', 'Attaque')))}</td>"
                    f"<td>{inline_markdown(str(attack.get('type', '-')))}</td>"
                    f"<td>{inline_markdown(str(attack.get('degats', '-')))}</td>"
                    f"<td>{inline_markdown(str(attack.get('portee', '-')))}</td>"
                    "</tr>"
                )
            parts.append("</tbody></table>")
        parts.append("<p><strong>Traits:</strong> " + inline_markdown(", ".join(creature.get("traits", []))) + "</p>")
        parts.append(
            "<p><strong>Resistances:</strong> "
            + inline_markdown(", ".join(creature.get("resistance", [])))
            + "</p>"
        )
        parts.append(
            "<p><strong>Faiblesses:</strong> " + inline_markdown(", ".join(creature.get("faiblesse", []))) + "</p>"
        )
        parts.append('<aside class="encadre en-scene"><h4>En scene</h4>')
        parts.append("<p>" + inline_markdown(str(creature.get("usage_narratif", ""))) + "</p>")
        parts.append("</aside>")
        parts.append("</article>")
    parts.append("</section>")
    return "\n".join(parts)


def render_illustration_block(
    plate: dict,
    output_dir: Path,
    image_exists: bool,
) -> str:
    pid = str(plate.get("id", "planche"))
    caption = str(plate.get("legende", ""))
    position = str(plate.get("position", "encart"))
    if pid.startswith("bandeau-"):
        position = "bandeau"
    future = f"edition/rpg/planches/{pid}.png"
    img_rel = f"planches/{pid}.png"
    if image_exists:
        content = f'<img class="planche-image" src="{img_rel}" alt="{html.escape(caption)}">'
    else:
        content = (
            '<div class="planche-cadre">'
            f'<span class="planche-attente">planche à venir — {html.escape(future)}</span>'
            "</div>"
        )
    return (
        f'<figure class="planche planche--{html.escape(position)}" data-planche="{html.escape(pid)}">\n'
        f"  {content}\n"
        f"  <figcaption>{inline_markdown(caption)}</figcaption>\n"
        "</figure>"
    )


def inject_illustrations(
    slug: str,
    html_body: str,
    illustrations: list[dict],
    output_dir: Path,
    image_ids: set[str],
) -> str:
    items = [item for item in illustrations if item.get("page") == slug]
    if not items:
        return html_body

    def is_bandeau(item: dict) -> bool:
        pid = str(item.get("id", ""))
        pos = str(item.get("position", "")).lower()
        return pid.startswith("bandeau-") or pos == "bandeau"

    bandeau_items = [item for item in items if is_bandeau(item)]
    other_items = [item for item in items if item not in bandeau_items]
    bandeau_blocks = [
        render_illustration_block(
            item,
            output_dir,
            str(item.get("id", "")) in image_ids,
        )
        for item in bandeau_items
    ]
    other_blocks = [
        render_illustration_block(
            item,
            output_dir,
            str(item.get("id", "")) in image_ids,
        )
        for item in other_items
    ]
    if bandeau_blocks:
        m = re.search(r"<h1>.*?</h1>", html_body, flags=re.DOTALL)
        if m:
            html_body = html_body[: m.end()] + "\n" + "\n".join(bandeau_blocks) + html_body[m.end() :]
        else:
            html_body = "\n".join(bandeau_blocks) + "\n" + html_body
    if not other_blocks:
        return html_body
    wrapper = '<section class="illustrations"><h2>Planches</h2>\n' + "\n".join(other_blocks) + "\n</section>"
    marker = "{{ILLUSTRATIONS}}"
    paragraph_marker = f"<p>{marker}</p>"
    if paragraph_marker in html_body:
        return html_body.replace(paragraph_marker, wrapper)
    if marker in html_body:
        return html_body.replace(marker, wrapper)
    return html_body + wrapper


def list_existing_images() -> set[str]:
    plates_dir = EDITION_DIR / "planches"
    if not plates_dir.exists():
        return set()
    found: set[str] = set()
    for path in plates_dir.glob("*.png"):
        found.add(path.stem)
    return found


def copy_existing_images_to_wiki(image_ids: set[str]) -> None:
    src_dir = EDITION_DIR / "planches"
    dst_dir = WIKI_DIR / "planches"
    dst_dir.mkdir(parents=True, exist_ok=True)
    for pid in sorted(image_ids):
        src = src_dir / f"{pid}.png"
        if src.exists():
            shutil.copy2(src, dst_dir / src.name)


def page_template(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)} - Livre RPG</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <main>
    {body}
  </main>
</body>
</html>"""


def style_css() -> str:
    return f"""@font-face {{
  font-family: "IM Fell English";
  src: url("file:///home/debian/.fonts/IMFeENrm28P.ttf") format("truetype");
  font-style: normal;
  font-weight: 400;
}}

@font-face {{
  font-family: "IM Fell English SC";
  src: url("file:///home/debian/.fonts/IMFeENsc28P.ttf") format("truetype");
  font-style: normal;
  font-weight: 400;
}}

@font-face {{
  font-family: "EB Garamond";
  src: url("file:///home/debian/.fonts/EBGaramond-Variable.ttf") format("truetype");
  font-style: normal;
  font-weight: 400;
}}

@page {{
  size: A5;
  margin: 14mm;
}}

* {{
  box-sizing: border-box;
}}

html, body {{
  margin: 0;
  padding: 0;
  color: {PALETTE["ink"]};
  background: {PALETTE["paper"]};
  font: 18px/1.5 "IM Fell English", "EB Garamond", serif;
}}

main {{
  max-width: 920px;
  margin: 0 auto;
  padding: 28px;
}}

h1, h2, h3, h4 {{
  font-family: "IM Fell English SC", "IM Fell English", "EB Garamond", serif;
  letter-spacing: 0.02em;
  color: #2f1f15;
}}

h1 {{
  font-size: 2.2rem;
  margin: 0 0 0.5em;
}}

h2 {{
  margin: 1.6em 0 0.5em;
  border-bottom: 1px solid {PALETTE["line"]};
  padding-bottom: 0.2em;
}}

h3 {{
  margin-top: 1.25em;
}}

table {{
  width: 100%;
  max-width: 100%;
  table-layout: fixed;
  border-collapse: collapse;
  margin: 12px 0 18px;
}}

th, td {{
  border: 1px solid {PALETTE["line"]};
  padding: 6px 8px;
  vertical-align: top;
  overflow-wrap: break-word;
  word-wrap: break-word;
  hyphens: auto;
  word-break: normal;
}}

th {{
  background: #ead8b4;
}}

blockquote {{
  margin: 16px 0;
  padding: 10px 14px;
  border-left: 4px solid {PALETTE["red"]};
  background: {PALETTE["box"]};
}}

.toc {{
  border: 1px solid {PALETTE["line"]};
  padding: 14px 16px;
  background: {PALETTE["box"]};
}}

.illustrations {{
  margin-top: 24px;
}}

.planche {{
  margin: 12px 0 22px;
  border: 1px solid {PALETTE["line"]};
  background: #fbf5e6;
  padding: 10px;
}}

.planche-image {{
  width: 100%;
  display: block;
  border: 1px solid {PALETTE["line"]};
}}

.planche-cadre {{
  width: 100%;
  min-height: 220px;
  border: 2px dashed {PALETTE["line"]};
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  padding: 16px;
  background: #fffaf0;
}}

.planche-attente {{
  color: {PALETTE["muted"]};
  font-size: 0.92rem;
}}

.planche--portrait .planche-cadre {{
  min-height: 320px;
}}

.planche--paysage .planche-cadre {{
  min-height: 180px;
}}

figcaption {{
  margin-top: 8px;
  font-style: italic;
}}

.class-card, .creature-card {{
  break-inside: avoid;
  page-break-inside: avoid;
  border-top: 2px solid {PALETTE["gold"]};
  margin-top: 20px;
  padding-top: 12px;
}}

@page paysage-table {{
  size: A5 landscape;
  margin: 12mm;
}}

table.table-paysage {{
  page: paysage-table;
}}
"""


def _iter_layout_boxes(box):
    yield box
    for child in getattr(box, "children", []):
        yield from _iter_layout_boxes(child)


def run_layout_audit(html_path: Path) -> tuple[bool, str]:
    page_css = CSS(string="@page { size: 1100px 12000px; margin: 0 }")
    doc = HTML(filename=str(html_path)).render(stylesheets=[page_css])
    if not doc.pages:
        return False, f"{html_path.name}: aucune page rendue"

    overflow_issues: list[str] = []
    max_overflow = 0.0
    for page_index, page in enumerate(doc.pages, start=1):
        page_box = page._page_box
        page_right = page.width
        for box in _iter_layout_boxes(page_box):
            tag = getattr(box, "element_tag", "")
            if tag not in {"td", "th"}:
                continue
            right = getattr(box, "position_x", 0.0) + getattr(box, "width", 0.0)
            overflow = right - page_right
            if overflow > 0.5:
                max_overflow = max(max_overflow, overflow)
                overflow_issues.append(f"page {page_index}: depassement cellule {overflow:.2f}px")
                break

    bandeau_ok = True
    bandeau_msg = "aucun bandeau"
    for page_index, page in enumerate(doc.pages, start=1):
        page_height = page.height
        main_top = None
        main_height = None
        h1_bottom = None
        for box in _iter_layout_boxes(page._page_box):
            if getattr(box, "element_tag", "") == "main":
                main_top = getattr(box, "position_y", 0.0)
                main_height = getattr(box, "height", page_height)
            if getattr(box, "element_tag", "") == "h1" and h1_bottom is None:
                h1_bottom = getattr(box, "position_y", 0.0) + getattr(box, "height", 0.0)
        for box in _iter_layout_boxes(page._page_box):
            if getattr(box, "element_tag", "") != "figure":
                continue
            element = getattr(box, "element", None)
            classes = element.get("class", "") if element is not None else ""
            if "planche--bandeau" not in classes:
                continue
            figure_y = getattr(box, "position_y", 0.0)
            if h1_bottom is not None and main_height:
                top_ratio = max(0.0, (figure_y - h1_bottom) / main_height)
                bandeau_msg = f"page {page_index}: {top_ratio * 100:.2f}% apres le titre"
            elif main_top is not None and main_height:
                top_ratio = max(0.0, (figure_y - main_top) / main_height)
                bandeau_msg = f"page {page_index}: {top_ratio * 100:.2f}% depuis le haut du contenu"
            else:
                top_ratio = (figure_y / page_height) if page_height else 1.0
                bandeau_msg = f"page {page_index}: {top_ratio * 100:.2f}% depuis le haut de page"
            if top_ratio > 0.05:
                bandeau_ok = False
            break
        if "page" in bandeau_msg:
            break

    ok = not overflow_issues and bandeau_ok
    if ok:
        return True, f"{html_path.name}: audit OK ({bandeau_msg}, depassement max 0px)"
    if overflow_issues:
        return False, f"{html_path.name}: " + "; ".join(overflow_issues[:3]) + f" (max {max_overflow:.2f}px)"
    return False, f"{html_path.name}: bandeau hors zone ({bandeau_msg})"


def toc_page() -> str:
    links = "".join(
        f'<li><a href="{slug}.html">{inline_markdown(title)}</a></li>' for slug, title in CHAPTERS
    )
    body = (
        "<h1>Livre de jeu de role - Codex des Chroniques</h1>"
        '<section class="toc"><h2>Sommaire</h2><ol>'
        + links
        + "</ol></section>"
    )
    return page_template("Livre RPG", body)


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def render() -> None:
    for out in (EDITION_DIR, WIKI_DIR):
        out.mkdir(parents=True, exist_ok=True)

    for out in (EDITION_DIR, WIKI_DIR):
        write(out / "style.css", style_css())
        write(out / "index.html", toc_page())

    illustrations_doc = read_json(RPG_DATA_DIR / "illustrations.json")
    plates = illustrations_doc.get("planches", [])
    image_ids = list_existing_images()
    copy_existing_images_to_wiki(image_ids)

    game = read_json(DATA_DIR / "game.json")
    bestiary = read_json(DATA_DIR / "bestiaire.json")

    for slug, title in CHAPTERS:
        md = read_text(RPG_DATA_DIR / f"{slug}.md")
        html_body = markdown_to_html(md)
        if slug == "04-classes":
            html_body += render_class_cards(game)
        if slug == "05-bestiaire":
            html_body += render_bestiary_blocks(bestiary)

        page_title = f"{title} - {slug}"
        for out in (EDITION_DIR, WIKI_DIR):
            body_with_plates = inject_illustrations(slug, html_body, plates, out, image_ids)
            content = page_template(page_title, body_with_plates)
            write(out / f"{slug}.html", content)

    audited = [f"{slug}.html" for slug, _ in CHAPTERS]
    for name in audited:
        ok, message = run_layout_audit(EDITION_DIR / name)
        status = "OK" if ok else "ECHEC"
        print(f"[audit:{status}] {message}")

    print("Livre RPG genere :")
    print("- edition/rpg")
    print("- wiki/rpg")
    print(f"- chapitres: {len(CHAPTERS)} + index")
    print(f"- planches declarees: {len(plates)}")


if __name__ == "__main__":
    render()
