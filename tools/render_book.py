#!/usr/bin/env python3
"""Render premiere-edition RPG booklets from data sources.

This script reads structured data from `data/` and long-form content from
`data/edition/*.md`, then renders a complete printable first edition in:
`edition/premiere-edition/`.
"""

from __future__ import annotations

import html
import json
import math
import re
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
EDITION_DATA_DIR = DATA_DIR / "edition"
OUTPUT_DIR = ROOT / "edition" / "premiere-edition"
FICHES_DIR = OUTPUT_DIR / "fiches"

PALETTE = {
    "gold": "#c59d57",
    "red": "#821d18",
    "parchment": "#f3e9d2",
    "ink": "#221712",
    "muted": "#5b4636",
}


def read_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8") as handle:
        return handle.read().strip()


def ensure_dirs() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    FICHES_DIR.mkdir(parents=True, exist_ok=True)


def inline_markdown(text: str) -> str:
    escaped = html.escape(text, quote=False)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', escaped)
    return escaped


def markdown_to_html(markdown: str) -> str:
    """Small markdown renderer (headings, lists, blockquote, tables, paragraphs)."""
    lines = markdown.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    i = 0

    def is_table_line(line: str) -> bool:
        return line.strip().startswith("|") and line.strip().endswith("|")

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline_markdown(heading.group(2).strip())}</h{level}>")
            i += 1
            continue

        if stripped.startswith(">"):
            block: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                block.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote>" + inline_markdown(" ".join(block)) + "</blockquote>")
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
                out.append("<table><thead><tr>")
                for cell in headers:
                    out.append(f"<th>{inline_markdown(cell)}</th>")
                out.append("</tr></thead><tbody>")
                for raw in table_lines[2:]:
                    cells = [c.strip() for c in raw.strip("|").split("|")]
                    out.append("<tr>")
                    for cell in cells:
                        out.append(f"<td>{inline_markdown(cell)}</td>")
                    out.append("</tr>")
                out.append("</tbody></table>")
            else:
                out.append("<p>" + inline_markdown(" ".join(table_lines)) + "</p>")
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

        paragraph: list[str] = []
        while i < len(lines):
            probe = lines[i].strip()
            if not probe:
                break
            if (
                re.match(r"^(#{1,6})\s+", probe)
                or probe.startswith("> ")
                or probe.startswith("- ")
                or re.match(r"^\d+\.\s+", probe)
                or is_table_line(probe)
            ):
                break
            paragraph.append(probe)
            i += 1
        out.append("<p>" + inline_markdown(" ".join(paragraph)) + "</p>")

    return "\n".join(out)


def class_stats_table(stats: list[int]) -> str:
    names = [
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
    rows = ["<table><thead><tr><th>Attribut</th><th>Valeur</th></tr></thead><tbody>"]
    for name, value in zip(names, stats):
        rows.append(f"<tr><td>{name}</td><td>{value}</td></tr>")
    rows.append("</tbody></table>")
    return "".join(rows)


def chunked(values: list[dict], parts: int) -> list[list[dict]]:
    if not values:
        return [[] for _ in range(parts)]
    size = max(1, math.ceil(len(values) / parts))
    chunks = [values[i : i + size] for i in range(0, len(values), size)]
    while len(chunks) < parts:
        chunks.append([])
    return chunks[:parts]


def class_equipment(name: str, role: str) -> list[str]:
    base = ["arme de voyage", "provisions x3", "vetement de route", "corde et briquet"]
    low = f"{name} {role}".lower()
    if "pretre" in low or "lumineux" in low:
        return ["insigne sacerdotal", "manuel liturgique", "trousse de soin", *base]
    if "sorcier" in low:
        return ["focus personnel", "parchemin vierge", "sac de reagents", *base]
    if "druidon" in low or "naturel" in low:
        return ["totem de clairiere", "onguent vegetal", "lame courte", *base]
    if "runique" in low:
        return ["marteau de gravure", "supports runiques x4", "plaque de clan", *base]
    if "shaman" in low or "sang" in low:
        return ["bol rituel", "lames de scarification", "herbes de transe", *base]
    if "astrologue" in low:
        return ["cristal de reserve", "carte d'alignement", "outil de mesure", *base]
    if "tisserrand" in low:
        return ["gant de dissimulation", "masque social", "fiole de sedatif", *base]
    if "condor" in low:
        return ["harnachement de vol", "lunettes de sable", "lance legere", *base]
    if "triton" in low or "maritime" in low:
        return ["charte de traite", "harpon de sauvetage", "lanterne etanche", *base]
    return base


def class_signature(class_data: dict) -> str:
    spells = class_data.get("spells", [])
    if spells:
        first = spells[0]
        return f"{first.get('name', 'Technique signature')} : {first.get('effect', '')}"
    return "Technique de metier : adaptation de terrain."


def render_class_sections(classes: list[dict]) -> str:
    rank_names = [
        "Rang I - Aspirant",
        "Rang II - Compagnon",
        "Rang III - Veteran",
        "Rang IV - Maitre",
        "Rang V - Legende",
    ]
    sections: list[str] = []
    for idx, class_data in enumerate(classes, start=1):
        name = html.escape(class_data.get("name", f"Classe {idx}"))
        role = html.escape(class_data.get("role", "Role polyvalent"))
        intro = markdown_to_html(class_data.get("intro", ""))
        body = markdown_to_html(class_data.get("body", ""))
        stats = class_data.get("stats", [])
        spells = class_data.get("spells", [])
        path_chunks = chunked(spells, 5)
        equipment = class_equipment(class_data.get("name", ""), class_data.get("role", ""))
        signature = class_signature(class_data)
        sections.append(f'<section class="class-sheet" id="classe-{idx}">')
        sections.append(f"<h2>Classe {idx} - {name}</h2>")
        sections.append(f'<p class="class-role"><strong>Niche :</strong> {role}</p>')
        sections.append('<div class="grid-two">')
        sections.append('<div class="card">')
        sections.append("<h3>Roleplay</h3>")
        sections.append(intro)
        sections.append(body)
        sections.append("</div>")
        sections.append('<div class="card">')
        sections.append("<h3>Stats de depart</h3>")
        sections.append(class_stats_table(stats))
        sections.append("<h3>Equipement initial</h3><ul>")
        for item in equipment:
            sections.append(f"<li>{inline_markdown(item)}</li>")
        sections.append("</ul>")
        sections.append("<h3>Capacite signature</h3>")
        sections.append(f"<p>{inline_markdown(signature)}</p>")
        sections.append("</div>")
        sections.append("</div>")
        sections.append('<div class="card">')
        sections.append("<h3>Voie de progression (5 rangs)</h3>")
        for rank, spells_at_rank in zip(rank_names, path_chunks):
            sections.append(f"<h4>{rank}</h4>")
            if spells_at_rank:
                sections.append("<ul>")
                for spell in spells_at_rank:
                    s_name = inline_markdown(spell.get("name", "Technique"))
                    s_eff = inline_markdown(spell.get("effect", "Effet a preciser"))
                    sections.append(f"<li><strong>{s_name}</strong> - {s_eff}</li>")
                sections.append("</ul>")
            else:
                sections.append("<p>Perfectionnement, doctrine et mentorat de la voie.</p>")
        sections.append("</div>")
        sections.append("</section>")
    return "\n".join(sections)


def lore_by_keywords(lore_entries: list[dict], keywords: Iterable[str]) -> list[dict]:
    needles = [k.lower() for k in keywords]
    found: list[dict] = []
    for entry in lore_entries:
        title = str(entry.get("title", "")).lower()
        entry_id = str(entry.get("id", "")).lower()
        if any(n in title or n in entry_id for n in needles):
            found.append(entry)
    return found


def render_lore_extract(entries: list[dict], heading_level: int = 3) -> str:
    blocks: list[str] = []
    for entry in entries:
        title = inline_markdown(str(entry.get("title", "Entree")))
        quote = entry.get("quote")
        blocks.append(f"<h{heading_level}>{title}</h{heading_level}>")
        if quote:
            blocks.append(f'<p class="quote">"{inline_markdown(str(quote))}"</p>')
        blocks.append(markdown_to_html(str(entry.get("body", ""))))
    return "\n".join(blocks)


def render_creature_block(creature: dict) -> str:
    cid = html.escape(str(creature.get("id", "creature")))
    nom = inline_markdown(str(creature.get("nom", "Creature")))
    desc = markdown_to_html(str(creature.get("description", "")))
    attrs = creature.get("attributs", {})
    attacks = creature.get("attaques", [])
    traits = creature.get("traits", [])
    resist = creature.get("resistance", [])
    weak = creature.get("faiblesse", [])

    parts = [f'<section class="creature" data-creature="{cid}">']
    parts.append(f"<h3>{nom}</h3>")
    parts.append(desc)
    parts.append("<table><thead><tr><th>Stat</th><th>Valeur</th></tr></thead><tbody>")
    for key in ["force", "agilite", "endurance", "intellect", "volonte", "charisme"]:
        source_key = key
        if key == "agilite":
            source_key = "agilité"
        if key == "volonte":
            source_key = "volonté"
        label = key.capitalize()
        parts.append(f"<tr><td>{label}</td><td>{attrs.get(source_key, attrs.get(key, '-'))}</td></tr>")
    parts.append(f"<tr><td>Reserve energetique</td><td>{creature.get('reserve_energetique', '-')}</td></tr>")
    parts.append(f"<tr><td>Affinite telurique</td><td>{creature.get('affinite_telurique', '-')}</td></tr>")
    parts.append(f"<tr><td>Dangerosite</td><td>{creature.get('dangerosite', '-')}</td></tr>")
    parts.append("</tbody></table>")

    parts.append("<table><thead><tr><th>Attaque</th><th>Type</th><th>Degats</th><th>Portee</th></tr></thead><tbody>")
    for atk in attacks:
        parts.append(
            "<tr>"
            f"<td>{inline_markdown(str(atk.get('nom', 'Attaque')))}</td>"
            f"<td>{inline_markdown(str(atk.get('type', '-')))}</td>"
            f"<td>{inline_markdown(str(atk.get('degats', '-')))}</td>"
            f"<td>{inline_markdown(str(atk.get('portee', '-')))}</td>"
            "</tr>"
        )
    parts.append("</tbody></table>")

    parts.append('<div class="grid-two">')
    parts.append("<div><h4>Traits</h4><ul>")
    for item in traits:
        parts.append(f"<li>{inline_markdown(str(item))}</li>")
    parts.append("</ul></div>")
    parts.append("<div><h4>Resistances / faiblesses</h4><ul>")
    for item in resist:
        parts.append(f"<li><strong>Resiste :</strong> {inline_markdown(str(item))}</li>")
    for item in weak:
        parts.append(f"<li><strong>Faible :</strong> {inline_markdown(str(item))}</li>")
    parts.append("</ul></div>")
    parts.append("</div>")
    parts.append(
        "<p><strong>Usage en scene :</strong> "
        f"{inline_markdown(str(creature.get('usage_narratif', 'Usage tactique ou narratif selon la table.')))}</p>"
    )
    parts.append("</section>")
    return "\n".join(parts)


def base_style(title: str) -> str:
    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" href="print.css">
  <style>
    @font-face {{ font-family: "Cinzel"; src: url("../cinzel.woff2"); }}
    @font-face {{ font-family: "EB Garamond"; src: url("../eb.woff2"); }}
    :root {{
      --gold: {PALETTE["gold"]};
      --red: {PALETTE["red"]};
      --parchment: {PALETTE["parchment"]};
      --ink: {PALETTE["ink"]};
      --muted: {PALETTE["muted"]};
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 0;
      color: var(--ink);
      background: var(--parchment);
      font: 18px/1.5 "EB Garamond", serif;
    }}
    main {{ max-width: 980px; margin: 0 auto; padding: 24px 30px 70px; }}
    h1, h2, h3, h4 {{ font-family: "Cinzel", serif; color: #2b1b12; }}
    h1 {{ font-size: 2.4rem; margin: 0 0 0.4em; }}
    h2 {{ font-size: 1.8rem; margin: 1.5em 0 0.5em; border-bottom: 1px solid #ac8958; padding-bottom: 0.25em; }}
    h3 {{ font-size: 1.35rem; margin: 1.2em 0 0.4em; }}
    h4 {{ font-size: 1.12rem; margin: 1em 0 0.35em; color: var(--red); }}
    a {{ color: var(--red); }}
    .cover {{
      border: 2px solid var(--gold);
      padding: 26px;
      margin: 8px 0 24px;
      background: linear-gradient(180deg, #f8f1de 0%, #f0e3c5 100%);
    }}
    .tag {{ letter-spacing: 0.08em; text-transform: uppercase; color: var(--red); font-family: "Cinzel", serif; }}
    .toc {{ border: 1px solid #b49361; padding: 12px 16px; background: #f7edda; }}
    .toc li {{ margin: 0.25em 0; }}
    .note-box {{ border-left: 4px solid var(--red); padding: 10px 14px; background: #f7ead0; }}
    table {{ width: 100%; border-collapse: collapse; margin: 12px 0 18px; }}
    th, td {{ border: 1px solid #8f7045; padding: 6px 8px; vertical-align: top; }}
    th {{ background: #ead8b4; font-family: "Cinzel", serif; }}
    .grid-two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
    .card {{ border: 1px solid #b38f5f; background: #f8efdc; padding: 12px 14px; }}
    .class-sheet, .creature {{ break-inside: avoid; page-break-inside: avoid; border-top: 2px solid var(--gold); margin-top: 24px; padding-top: 14px; }}
    .quote {{ color: #4f3d32; font-style: italic; border-left: 3px solid #ad8a5e; padding-left: 10px; }}
    .panel {{ border: 1px solid #8e6d47; padding: 12px; margin-bottom: 16px; min-height: 240px; background: #f8efdc; }}
    .sheet-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
    .box {{ border: 1px solid #8f7048; min-height: 70px; padding: 7px; background: #fffefb; }}
    .small {{ font-size: 0.92rem; color: #3f3026; }}
    @media (max-width: 860px) {{
      main {{ padding: 16px; }}
      .grid-two, .sheet-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
"""


def wrap_page(title: str, body: str, relative_prefix: str = "") -> str:
    return (
        base_style(title).replace('href="print.css"', f'href="{relative_prefix}print.css"')
        + f"<main>{body}</main></body></html>"
    )


def index_page(classes: list[dict], creatures: list[dict]) -> str:
    class_names = ", ".join(inline_markdown(c.get("name", "Classe")) for c in classes)
    notes = [
        "Seuils de difficulte normalises (10 a 20) pour toutes les actions.",
        "Jauge de corruption Tisserrand harmonisee sur 12 paliers avec effets progressifs.",
        "Surcharge magique structuree en etats jouables (vertige, saignement, hallucinose).",
        "Progression en 5 rangs par classe pour aligner les niches de puissance.",
        "Cadre de panique unifie (4 niveaux) pour combat, horreur et chaos social.",
    ]
    body = f"""
<section class="cover">
  <p class="tag">Codex des Chroniques</p>
  <h1>Premiere edition jouable</h1>
  <p>Version <strong>1.0 - premiere edition</strong></p>
  <p class="small">Livret joueur, livret MJ, ecran meneur, fiches imprimables.</p>
</section>
<section class="toc">
  <h2>Sommaire de l'edition</h2>
  <ol>
    <li><a href="livret-joueur.html">Livret joueur</a></li>
    <li><a href="livret-mj.html">Livret meneur</a></li>
    <li><a href="ecran-mj.html">Ecran MJ (4 volets)</a></li>
    <li><a href="fiches/personnage.html">Fiche personnage</a></li>
    <li><a href="fiches/creature.html">Fiche creature</a></li>
    <li><a href="fiches/combat.html">Feuille de combat</a></li>
  </ol>
</section>
<section>
  <h2>Perimetre</h2>
  <p>Cette edition s'appuie exclusivement sur les donnees de <code>data/</code> et etend le systeme v0.1 en premiere edition jouable, sans changer ses fondations : six attributs, reserve energetique, affinite telurique et sensibilite energetique.</p>
  <p><strong>Classes couvertes :</strong> {class_names}</p>
  <p><strong>Bestiaire structure :</strong> {len(creatures)} creatures referencees.</p>
</section>
<section>
  <h2>Notes de version</h2>
  <div class="note-box">
    <ul>
      {"".join(f"<li>{inline_markdown(item)}</li>" for item in notes)}
    </ul>
  </div>
</section>
"""
    return wrap_page("Premiere edition", body)


def player_book_page(
    game: dict,
    lore_entries: list[dict],
    system: dict,
    regles_joueur_md: str,
) -> str:
    classes = game.get("classes", [])
    rules_html = markdown_to_html(game.get("rules", ""))
    class_sections = render_class_sections(classes)
    selected_lore = lore_by_keywords(
        lore_entries,
        [
            "cosmogonie",
            "energie",
            "huit prophetes",
            "art lumineux",
            "sorcellerie",
            "art naturel",
            "art runique",
            "art du sang",
            "astrologie",
            "tisseurs",
            "eloquence",
        ],
    )
    lore_html = render_lore_extract(selected_lore, heading_level=3)

    attrs = system.get("character_sheet", {}).get("attributes", {})
    attr_rows = []
    for key in ["force", "agilité", "endurance", "intellect", "volonté", "charisme"]:
        entry = attrs.get(key, attrs.get(key.replace("é", "e").replace("à", "a"), {}))
        attr_rows.append(
            "<tr>"
            f"<td>{inline_markdown(key.capitalize())}</td>"
            f"<td>{inline_markdown(str(entry.get('description', '-')))}</td>"
            f"<td>{entry.get('min', '-')}-{entry.get('max', '-')}</td>"
            "</tr>"
        )
    attr_table = (
        "<table><thead><tr><th>Attribut</th><th>Signification</th><th>Echelle</th></tr></thead><tbody>"
        + "".join(attr_rows)
        + "</tbody></table>"
    )

    body = f"""
<section class="cover">
  <p class="tag">Livret Joueur</p>
  <h1>Chroniques - personnages et survie</h1>
  <p>Creer, jouer, survivre et progresser dans un monde ou chaque victoire a un prix.</p>
</section>
<section class="toc">
  <h2>Plan du livret joueur</h2>
  <ul>
    <li>Creation de personnage, attributs et ressources energetiques</li>
    <li>Resolution, combat, magie, panique et corruption</li>
    <li>Dix classes jouables, chacune avec roleplay, stats, progression, equipement et signature</li>
    <li>Progression, blessures, guerison et conseils de jeu</li>
  </ul>
</section>
<section>
  <h2>Creation et regles de base</h2>
  {markdown_to_html(regles_joueur_md)}
</section>
<section>
  <h2>Attributs du systeme</h2>
  {attr_table}
</section>
<section>
  <h2>Resolution canonique (source game.json)</h2>
  {rules_html}
</section>
<section>
  <h2>Les 10 classes de la premiere edition</h2>
  <p>Chaque classe ci-dessous suit un budget jouable commun : niche claire, role social lisible, progression en 5 rangs et couts explicites.</p>
  {class_sections}
</section>
<section>
  <h2>Ancrage du monde pour les joueurs</h2>
  {lore_html}
</section>
"""
    return wrap_page("Livret joueur - Premiere edition", body)


def mj_tables() -> str:
    return """
<section>
  <h2>Tables de resolution avancees</h2>
  <table>
    <thead><tr><th>Difficulte</th><th>Seuil</th><th>Usage</th></tr></thead>
    <tbody>
      <tr><td>Routine sous tension</td><td>10</td><td>Urgence logistique, foule animee</td></tr>
      <tr><td>Obstacle net</td><td>12</td><td>Escalade, poursuite courte, negociation ferme</td></tr>
      <tr><td>Difficulte soutenue</td><td>14</td><td>Scene sociale conflictuelle, infiltration exigeante</td></tr>
      <tr><td>Dangereux</td><td>16</td><td>Combat serre, magie sous pression, exfiltration</td></tr>
      <tr><td>Exploit</td><td>18</td><td>Acte heroique, action impossible sans risque majeur</td></tr>
      <tr><td>Prouesse</td><td>20+</td><td>Legende locale, retournement de front</td></tr>
    </tbody>
  </table>
  <table>
    <thead><tr><th>Condition d'opposition</th><th>Modificateur conseille</th></tr></thead>
    <tbody>
      <tr><td>Terrain favorable a la defense</td><td>+2 defenseur</td></tr>
      <tr><td>Preparation tactique avancee</td><td>+2 initiateur</td></tr>
      <tr><td>Fatigue severe</td><td>-2 a l'acteur fatigue</td></tr>
      <tr><td>Superiorite numerique nette</td><td>+1 a +3 selon ecart</td></tr>
      <tr><td>Information partielle</td><td>Desavantage narratif ou +2 seuil</td></tr>
    </tbody>
  </table>
</section>
<section>
  <h2>Tables de panique</h2>
  <table>
    <thead><tr><th>Niveau</th><th>Declencheur</th><th>Effet</th></tr></thead>
    <tbody>
      <tr><td>I - Trouble</td><td>Vision de masse blessee, cri surnaturel</td><td>Hesitation, -2 au prochain test</td></tr>
      <tr><td>II - Fracture</td><td>Horreur intime, revelation de trahison</td><td>Perte d'action ou fuite courte</td></tr>
      <tr><td>III - Deroute</td><td>Charge monstrueuse, ligne qui cede</td><td>Repli desordonne, rupture d'un plan</td></tr>
      <tr><td>IV - Effondrement</td><td>Massacre visible, possession</td><td>Action incoherente sous contrainte de survie</td></tr>
    </tbody>
  </table>
  <table>
    <thead><tr><th>d6</th><th>Reaction immediate de panique</th></tr></thead>
    <tbody>
      <tr><td>1</td><td>Fuite vers la sortie la plus proche</td></tr>
      <tr><td>2</td><td>Paralysie de quelques secondes</td></tr>
      <tr><td>3</td><td>Cris et ordres contradictoires</td></tr>
      <tr><td>4</td><td>Agression defensive aveugle</td></tr>
      <tr><td>5</td><td>Abandon d'equipement essentiel</td></tr>
      <tr><td>6</td><td>Fixation sur une personne a sauver</td></tr>
    </tbody>
  </table>
</section>
<section>
  <h2>Tables de corruption Tisserrand</h2>
  <table>
    <thead><tr><th>Jauge</th><th>Etat</th><th>Effets suggerees</th></tr></thead>
    <tbody>
      <tr><td>0-2</td><td>Trace</td><td>Rumeurs, fatigue, envies de controle</td></tr>
      <tr><td>3-5</td><td>Alteration</td><td>Mensonge reflexe, regard vide en stress</td></tr>
      <tr><td>6-8</td><td>Emprise</td><td>Voix parasite, pertes de memoire courtes</td></tr>
      <tr><td>9-11</td><td>Servitude</td><td>Ordres interieurs, priorite au fil</td></tr>
      <tr><td>12</td><td>Rupture</td><td>Passage en controle narratif ou pacte irreparable</td></tr>
    </tbody>
  </table>
  <table>
    <thead><tr><th>d8</th><th>Symptome visible</th><th>Piste de remediation</th></tr></thead>
    <tbody>
      <tr><td>1</td><td>Veines assombries</td><td>Rituel lumineux public</td></tr>
      <tr><td>2</td><td>Voix double</td><td>Silence guide + coupe runique</td></tr>
      <tr><td>3</td><td>Insomnie rageuse</td><td>Repos naturel en foret consciente</td></tr>
      <tr><td>4</td><td>Compulsion de domination</td><td>Pacte de service inverse</td></tr>
      <tr><td>5</td><td>Perte d'empathie</td><td>Confession temoin et dette reelle</td></tr>
      <tr><td>6</td><td>Crises de drain involontaire</td><td>Confinement astrologique</td></tr>
      <tr><td>7</td><td>Hallucinations de fils</td><td>Sevrage et surveillance de groupe</td></tr>
      <tr><td>8</td><td>Signature du maitre</td><td>Exorcisme combine des six arts</td></tr>
    </tbody>
  </table>
</section>
<section>
  <h2>Tables aleatoires</h2>
  <table>
    <thead><tr><th>d10</th><th>Rencontre de voyage</th></tr></thead>
    <tbody>
      <tr><td>1</td><td>Patrouille lumineuse a court de rations</td></tr>
      <tr><td>2</td><td>Convoi runique endommage</td></tr>
      <tr><td>3</td><td>Nomades du Sang en pourparlers</td></tr>
      <tr><td>4</td><td>Sorcier mercenaire sans employeur</td></tr>
      <tr><td>5</td><td>Temoin de corruption en fuite</td></tr>
      <tr><td>6</td><td>Condor blessé et chevaucheur disparu</td></tr>
      <tr><td>7</td><td>Escorte astrologue perdue</td></tr>
      <tr><td>8</td><td>Village sous panique diffuse</td></tr>
      <tr><td>9</td><td>Foyer de zombies errants</td></tr>
      <tr><td>10</td><td>Lieutenant tisserrand sous couverture</td></tr>
    </tbody>
  </table>
  <table>
    <thead><tr><th>d10</th><th>Tresor utile</th></tr></thead>
    <tbody>
      <tr><td>1</td><td>Cache de provisions stables</td></tr>
      <tr><td>2</td><td>Rune de protection incomplete</td></tr>
      <tr><td>3</td><td>Cristal de charge mineure</td></tr>
      <tr><td>4</td><td>Lettre de dette signee</td></tr>
      <tr><td>5</td><td>Carte de relais oublie</td></tr>
      <tr><td>6</td><td>Armure de campagne reparable</td></tr>
      <tr><td>7</td><td>Objet de preuve politique</td></tr>
      <tr><td>8</td><td>Outil rituel polyvalent</td></tr>
      <tr><td>9</td><td>Passage diplomatique temporaire</td></tr>
      <tr><td>10</td><td>Fragment du remede anti-lien</td></tr>
    </tbody>
  </table>
  <table>
    <thead><tr><th>d8</th><th>Effet de corruption environnementale</th></tr></thead>
    <tbody>
      <tr><td>1</td><td>La foule murmure la meme phrase</td></tr>
      <tr><td>2</td><td>Les animaux fuient une place precise</td></tr>
      <tr><td>3</td><td>Un sanctuaire ne produit plus de soin</td></tr>
      <tr><td>4</td><td>Un golem ignore les ordres allies</td></tr>
      <tr><td>5</td><td>Des ombres suivent la parole d'un PNJ</td></tr>
      <tr><td>6</td><td>L'eau prend un gout metallique noir</td></tr>
      <tr><td>7</td><td>Les reves des habitants convergent</td></tr>
      <tr><td>8</td><td>Le silence tombe avant chaque attaque</td></tr>
    </tbody>
  </table>
</section>
"""


def mj_book_page(
    game: dict,
    lore_entries: list[dict],
    bestiary_data: dict,
    regles_mj_md: str,
    scenarios_md: str,
) -> str:
    creatures = bestiary_data.get("creatures", [])
    bestiary_summary_rows = []
    for creature in creatures:
        bestiary_summary_rows.append(
            "<tr>"
            f"<td>{inline_markdown(str(creature.get('nom', '-')))}</td>"
            f"<td>{inline_markdown(str(creature.get('categorie', '-')))}</td>"
            f"<td>{inline_markdown(str(creature.get('dangerosite', '-')))}</td>"
            f"<td>{inline_markdown(str(creature.get('rareté', creature.get('rarete', '-'))))}</td>"
            "</tr>"
        )
    bestiary_summary = (
        "<table><thead><tr><th>Creature</th><th>Categorie</th><th>Dangerosite</th><th>Rarete</th></tr></thead>"
        "<tbody>"
        + "".join(bestiary_summary_rows)
        + "</tbody></table>"
    )
    bestiary_blocks = "\n".join(render_creature_block(creature) for creature in creatures)

    adversary_table = """
<table>
  <thead><tr><th>Adversaire humain</th><th>Profil</th><th>Usage en scene</th></tr></thead>
  <tbody>
    <tr><td>Chevalier lumineux</td><td>Discipline, serment, commandement</td><td>Conflit d'ordres entre foi et pouvoir temporel</td></tr>
    <tr><td>Sorcier de front</td><td>Projection, risque de surcharge</td><td>Duel, siege, contrat ambigu</td></tr>
    <tr><td>Shaman nomade</td><td>Modulation des sensations</td><td>Raid, intimidation, soutien tribal</td></tr>
    <tr><td>Lieutenant Tisserrand</td><td>Infiltration et drain</td><td>Boss social puis combat asymetrique</td></tr>
    <tr><td>Operateur astrologue</td><td>Technique et logistique</td><td>Gestion de centrale, crise de ressources</td></tr>
  </tbody>
</table>
"""

    pnj_table = """
<table>
  <thead><tr><th>d10</th><th>PNJ secondaire</th><th>Besoin</th><th>Peur</th></tr></thead>
  <tbody>
    <tr><td>1</td><td>Archiviste runique</td><td>Sauver les annales</td><td>Emeute anti-clan</td></tr>
    <tr><td>2</td><td>Porteuse de reliques</td><td>Passage securise</td><td>Controle tisserrand</td></tr>
    <tr><td>3</td><td>Eclaireur condor</td><td>Eau et soins</td><td>Perdre sa monture</td></tr>
    <tr><td>4</td><td>Marchand maritime</td><td>Garantir sa cargaison</td><td>Blocus politique</td></tr>
    <tr><td>5</td><td>Novice lumineux</td><td>Prouver sa bonne foi</td><td>Scandale doctrinal</td></tr>
    <tr><td>6</td><td>Forgeronne de phrase</td><td>Verifier un faux rune</td><td>Guerre entre clans</td></tr>
    <tr><td>7</td><td>Messager sorcier</td><td>Retrouver un artefact</td><td>Dettes de duel</td></tr>
    <tr><td>8</td><td>Herboriste du Sang</td><td>Un ingredient rare</td><td>Chasse aux shamans</td></tr>
    <tr><td>9</td><td>Operatrice de centrale</td><td>Maintenir la vapeur</td><td>Panne totale</td></tr>
    <tr><td>10</td><td>Temoin des Guerres</td><td>Etre cru</td><td>Retorsion tisserrande</td></tr>
  </tbody>
</table>
"""

    balance_table = """
<table>
  <thead><tr><th>Classe</th><th>Combat</th><th>Social</th><th>Exploration</th><th>Soutien</th><th>Niche</th></tr></thead>
  <tbody>
    <tr><td>Pretre lumineux</td><td>Moyen</td><td>Fort</td><td>Moyen</td><td>Fort</td><td>Soin et legitimite</td></tr>
    <tr><td>Sorcier</td><td>Fort</td><td>Moyen</td><td>Fort</td><td>Moyen</td><td>Projection a cout vital</td></tr>
    <tr><td>Druidon / Naturel</td><td>Moyen</td><td>Moyen</td><td>Fort</td><td>Fort</td><td>Terrain vivant</td></tr>
    <tr><td>Maitre runique</td><td>Moyen</td><td>Moyen</td><td>Moyen</td><td>Fort</td><td>Stabilisation et outils</td></tr>
    <tr><td>Shaman</td><td>Fort</td><td>Moyen</td><td>Moyen</td><td>Fort</td><td>Amplification sensorielle</td></tr>
    <tr><td>Astrologue</td><td>Moyen</td><td>Moyen</td><td>Fort</td><td>Moyen</td><td>Fenetre et stockage</td></tr>
    <tr><td>Tisserrand</td><td>Fort</td><td>Fort</td><td>Moyen</td><td>Faible</td><td>Drain et infiltration</td></tr>
    <tr><td>Praticien de l'Eloquence</td><td>Variable</td><td>Fort</td><td>Fort</td><td>Fort</td><td>Resonance narrative</td></tr>
    <tr><td>Chevaucheur de Condors</td><td>Moyen</td><td>Faible</td><td>Fort</td><td>Moyen</td><td>Mobilite aerienne</td></tr>
    <tr><td>Commercant / Triton</td><td>Moyen</td><td>Fort</td><td>Fort</td><td>Moyen</td><td>Acces et logistique</td></tr>
  </tbody>
</table>
"""

    lore_wars = render_lore_extract(
        lore_by_keywords(
            lore_entries,
            ["guerres", "tisserrandes", "trilogie", "tserand", "chronologie"],
        ),
        heading_level=3,
    )
    game_bestiary_html = markdown_to_html(game.get("bestiary", ""))
    game_adv_html = markdown_to_html(game.get("adventures", ""))

    body = f"""
<section class="cover">
  <p class="tag">Livret Meneur</p>
  <h1>Conduire les Chroniques</h1>
  <p>Regles avancees, tables, bestiaire complet, adversaires humains et scenarios prets a jouer.</p>
</section>
<section>
  <h2>Mener dans ce monde</h2>
  {markdown_to_html(regles_mj_md)}
</section>
{mj_tables()}
<section>
  <h2>Bestiaire complet</h2>
  {bestiary_summary}
  {game_bestiary_html}
  {bestiary_blocks}
</section>
<section>
  <h2>Adversaires humains et PNJ</h2>
  {adversary_table}
  {pnj_table}
  {balance_table}
</section>
<section>
  <h2>Scenarios courts prets a jouer</h2>
  {markdown_to_html(scenarios_md)}
  <h3>Scenarios additionnels (source game.json)</h3>
  {game_adv_html}
</section>
<section>
  <h2>Chronologie et contexte de campagne</h2>
  {lore_wars}
</section>
"""
    return wrap_page("Livret MJ - Premiere edition", body)


def mj_screen_page() -> str:
    panel1 = """
<h2>Volet I - Tests et difficultes</h2>
<table>
  <thead><tr><th>Action</th><th>Seuil</th><th>Notes</th></tr></thead>
  <tbody>
    <tr><td>Routine sous pression</td><td>10</td><td>Risque limite</td></tr>
    <tr><td>Obstacle standard</td><td>12</td><td>Cible de base</td></tr>
    <tr><td>Difficulte soutenue</td><td>14</td><td>Stress actif</td></tr>
    <tr><td>Action dangereuse</td><td>16</td><td>Blessure probable</td></tr>
    <tr><td>Exploit</td><td>18</td><td>Cout narratif eleve</td></tr>
  </tbody>
</table>
<p class="small">Jet : d20 + attribut. Marge > 4 = avantage de position.</p>
"""
    panel2 = """
<h2>Volet II - Combat</h2>
<table>
  <thead><tr><th>Etape</th><th>Regle</th></tr></thead>
  <tbody>
    <tr><td>Initiative</td><td>Agilite opposee ou par camps</td></tr>
    <tr><td>Attaque</td><td>Force (contact) / Agilite (distance)</td></tr>
    <tr><td>Defense</td><td>Agilite, couverture, posture</td></tr>
    <tr><td>Blessures</td><td>Etats a seuils : sonne, entrave, saignement</td></tr>
    <tr><td>Panique</td><td>Volonte en scene d'horreur</td></tr>
  </tbody>
</table>
<p class="small">A 0 PV : test d'Endurance pour eviter la mort.</p>
"""
    panel3 = """
<h2>Volet III - Magie et energie</h2>
<table>
  <thead><tr><th>Source</th><th>Mode</th><th>Risque</th></tr></thead>
  <tbody>
    <tr><td>Lumineux</td><td>Canalisation collective</td><td>Capture de rite</td></tr>
    <tr><td>Sorcellerie</td><td>Depense vitale directe</td><td>Surcharge corporelle</td></tr>
    <tr><td>Naturel</td><td>Don des lieux vivants</td><td>Rupture du pacte</td></tr>
    <tr><td>Runique</td><td>Mots incarnes</td><td>Instabilite de gravure</td></tr>
    <tr><td>Sang</td><td>Modulation sensorielle</td><td>Dependance</td></tr>
    <tr><td>Astrologie</td><td>Cristaux et alignements</td><td>Panne de fenetre</td></tr>
    <tr><td>Tisserrand</td><td>Drain des autres</td><td>Corruption majeure</td></tr>
  </tbody>
</table>
"""
    panel4 = """
<h2>Volet IV - Panique, corruption et prix</h2>
<table>
  <thead><tr><th>Jauge corruption</th><th>Etat</th></tr></thead>
  <tbody>
    <tr><td>0-2</td><td>Trace</td></tr>
    <tr><td>3-5</td><td>Alteration</td></tr>
    <tr><td>6-8</td><td>Emprise</td></tr>
    <tr><td>9-11</td><td>Servitude</td></tr>
    <tr><td>12</td><td>Rupture</td></tr>
  </tbody>
</table>
<table>
  <thead><tr><th>Service</th><th>Prix indicatif</th></tr></thead>
  <tbody>
    <tr><td>Nuit sure en ville</td><td>1 unite courante</td></tr>
    <tr><td>Soin complet</td><td>1 unite precieuse</td></tr>
    <tr><td>Cristal de reserve</td><td>1 unite rare</td></tr>
    <tr><td>Monture specialisee</td><td>1 unite strategique</td></tr>
    <tr><td>Artefact unique</td><td>Dette ou serment</td></tr>
  </tbody>
</table>
"""
    body = f"""
<section class="cover">
  <p class="tag">Ecran MJ imprimable</p>
  <h1>Quatre volets de reference</h1>
  <p>Impression sans JS, lisible en noir et blanc, usage en table.</p>
</section>
<section class="panel">{panel1}</section>
<section class="panel">{panel2}</section>
<section class="panel">{panel3}</section>
<section class="panel">{panel4}</section>
"""
    return wrap_page("Ecran MJ - Premiere edition", body)


def character_sheet_page() -> str:
    body = """
<section class="cover">
  <p class="tag">Fiche PJ</p>
  <h1>Personnage - Premiere edition</h1>
</section>
<section>
  <div class="sheet-grid">
    <div class="box"><strong>Nom</strong><br><br></div>
    <div class="box"><strong>Classe</strong><br><br></div>
    <div class="box"><strong>Culture / Origine</strong><br><br></div>
    <div class="box"><strong>Niveau</strong><br><br></div>
  </div>
  <h2>Attributs</h2>
  <table>
    <thead><tr><th>Attribut</th><th>Valeur</th><th>Modif.</th><th>Notes</th></tr></thead>
    <tbody>
      <tr><td>Force</td><td></td><td></td><td></td></tr>
      <tr><td>Agilite</td><td></td><td></td><td></td></tr>
      <tr><td>Endurance</td><td></td><td></td><td></td></tr>
      <tr><td>Intellect</td><td></td><td></td><td></td></tr>
      <tr><td>Volonte</td><td></td><td></td><td></td></tr>
      <tr><td>Charisme</td><td></td><td></td><td></td></tr>
    </tbody>
  </table>
  <h2>Energies</h2>
  <table>
    <thead><tr><th>Ressource</th><th>Actuel</th><th>Max</th><th>Commentaires</th></tr></thead>
    <tbody>
      <tr><td>PV</td><td></td><td></td><td></td></tr>
      <tr><td>Reserve energetique</td><td></td><td></td><td></td></tr>
      <tr><td>Affinite telurique</td><td></td><td></td><td></td></tr>
      <tr><td>Sensibilite energetique</td><td></td><td></td><td></td></tr>
      <tr><td>Corruption Tisserrand (0-12)</td><td></td><td></td><td></td></tr>
    </tbody>
  </table>
  <h2>Competences, pratiques et equipement</h2>
  <div class="box"></div>
  <h2>Liens, dettes, serments</h2>
  <div class="box"></div>
  <h2>Blessures et cicatrices</h2>
  <div class="box"></div>
</section>
"""
    return wrap_page("Fiche personnage - Premiere edition", body, relative_prefix="../")


def creature_sheet_page() -> str:
    body = """
<section class="cover">
  <p class="tag">Fiche Creature</p>
  <h1>Fiche vierge - MJ</h1>
</section>
<section>
  <div class="sheet-grid">
    <div class="box"><strong>Nom / ID</strong><br><br></div>
    <div class="box"><strong>Categorie / Rarete</strong><br><br></div>
    <div class="box"><strong>Dangerosite</strong><br><br></div>
    <div class="box"><strong>Terrain privilegie</strong><br><br></div>
  </div>
  <h2>Statistiques</h2>
  <table>
    <thead><tr><th>Stat</th><th>Valeur</th><th>Notes</th></tr></thead>
    <tbody>
      <tr><td>Force</td><td></td><td></td></tr>
      <tr><td>Agilite</td><td></td><td></td></tr>
      <tr><td>Endurance</td><td></td><td></td></tr>
      <tr><td>Intellect</td><td></td><td></td></tr>
      <tr><td>Volonte</td><td></td><td></td></tr>
      <tr><td>Charisme</td><td></td><td></td></tr>
      <tr><td>Reserve energetique</td><td></td><td></td></tr>
      <tr><td>Affinite telurique</td><td></td><td></td></tr>
    </tbody>
  </table>
  <h2>Attaques et effets</h2>
  <table>
    <thead><tr><th>Attaque</th><th>Type</th><th>Degats</th><th>Portee</th></tr></thead>
    <tbody>
      <tr><td></td><td></td><td></td><td></td></tr>
      <tr><td></td><td></td><td></td><td></td></tr>
      <tr><td></td><td></td><td></td><td></td></tr>
    </tbody>
  </table>
  <h2>Usage en scene</h2>
  <div class="box"></div>
</section>
"""
    return wrap_page("Fiche creature - Premiere edition", body, relative_prefix="../")


def combat_sheet_page() -> str:
    rows = "".join(
        "<tr><td></td><td></td><td></td><td></td><td></td><td></td></tr>" for _ in range(16)
    )
    body = f"""
<section class="cover">
  <p class="tag">Suivi de combat</p>
  <h1>Initiative, PV et etats</h1>
</section>
<section>
  <table>
    <thead><tr><th>Ordre</th><th>Nom</th><th>Initiative</th><th>PV</th><th>Etat</th><th>Notes</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
  <h2>Effets de scene</h2>
  <div class="box"></div>
  <h2>Panique et corruption actives</h2>
  <div class="box"></div>
  <h2>Objectifs tactiques</h2>
  <div class="box"></div>
</section>
"""
    return wrap_page("Fiche combat - Premiere edition", body, relative_prefix="../")


def print_css() -> str:
    return """@page {
  size: A4;
  margin: 18mm 16mm 20mm 22mm;
}

@page :left {
  margin-left: 24mm;
  margin-right: 14mm;
}

@page :right {
  margin-left: 14mm;
  margin-right: 24mm;
}

* {
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}

html, body {
  background: #fff !important;
  color: #111 !important;
}

main {
  counter-reset: section;
}

h1, h2, h3, h4 {
  page-break-after: avoid;
  break-after: avoid;
}

table, .card, .class-sheet, .creature, .panel {
  break-inside: avoid;
  page-break-inside: avoid;
}

p, li, td, th {
  orphans: 3;
  widows: 3;
}

a, a:visited {
  color: inherit;
  text-decoration: none;
}

body::after {
  content: counter(page);
  position: fixed;
  bottom: 8mm;
  right: 12mm;
  font-size: 10pt;
}

.cover {
  border: 1.5pt solid #111 !important;
  background: #fff !important;
}

.toc, .note-box, .card, .panel, .box {
  border-color: #222 !important;
  background: #fff !important;
}

th {
  background: #eee !important;
}
"""


def write_output(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main() -> None:
    ensure_dirs()
    game = read_json(DATA_DIR / "game.json")
    lore = read_json(DATA_DIR / "lore.json")
    bestiary = read_json(DATA_DIR / "bestiaire.json")
    system = read_json(ROOT / "rpg_system.json")

    regles_joueur_md = read_text(EDITION_DATA_DIR / "regles-joueur.md")
    regles_mj_md = read_text(EDITION_DATA_DIR / "regles-mj.md")
    scenarios_md = read_text(EDITION_DATA_DIR / "scenarios.md")

    classes = game.get("classes", [])
    creatures = bestiary.get("creatures", [])

    files = {
        OUTPUT_DIR / "index.html": index_page(classes, creatures),
        OUTPUT_DIR / "livret-joueur.html": player_book_page(
            game,
            lore,
            system,
            regles_joueur_md,
        ),
        OUTPUT_DIR / "livret-mj.html": mj_book_page(
            game,
            lore,
            bestiary,
            regles_mj_md,
            scenarios_md,
        ),
        OUTPUT_DIR / "ecran-mj.html": mj_screen_page(),
        FICHES_DIR / "personnage.html": character_sheet_page(),
        FICHES_DIR / "creature.html": creature_sheet_page(),
        FICHES_DIR / "combat.html": combat_sheet_page(),
        OUTPUT_DIR / "print.css": print_css(),
    }

    for path, content in files.items():
        write_output(path, content)

    print("Premiere edition generee :")
    for path in files:
        print("-", path.relative_to(ROOT))


if __name__ == "__main__":
    main()
