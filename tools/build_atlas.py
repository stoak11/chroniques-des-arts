#!/usr/bin/env python3
"""Construit les pages wiki/atlas à partir de data/atlas/lieux.json."""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ATLAS_DATA = ROOT / "data" / "atlas" / "lieux.json"
GEOM_DIR = ROOT / "data" / "atlas" / "geometrie"
WIKI_ATLAS = ROOT / "wiki" / "atlas"
GENERATED_PLANS = WIKI_ATLAS / "plans"
APERCUS_DIR = WIKI_ATLAS / "apercus"
WORLD_MAP = ROOT / "wiki" / "world_map_v3.png"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_if_changed(path: Path, content: str) -> bool:
    new_bytes = content.encode("utf-8")
    if path.exists() and path.read_bytes() == new_bytes:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(new_bytes)
    return True


def slugify(value: str) -> str:
    return (
        value.lower()
        .replace(" ", "-")
        .replace("'", "-")
        .replace("é", "e")
        .replace("è", "e")
        .replace("ê", "e")
        .replace("à", "a")
        .replace("ù", "u")
    )


def region_label(region: str) -> str:
    return region.replace("-", " ").replace("leloquence", "l'éloquence").title()


def base_head(title: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} — Atlas des lieux</title>
  <link rel="stylesheet" href="../assets/style-v2.css">
  <style>
    :root {{
      --ink: #1f1a14;
      --paper: #f3e9d2;
      --muted: #7e6f56;
      --accent: #8a2f1f;
      --line: #b59f78;
    }}
    body {{
      margin: 0;
      padding: 2rem;
      background: var(--paper);
      color: var(--ink);
      font-family: "EB Garamond", Georgia, serif;
    }}
    main {{
      max-width: 1200px;
      margin: 0 auto;
    }}
    h1, h2, h3 {{
      font-family: "Cinzel", "Times New Roman", serif;
      letter-spacing: 0.02em;
    }}
    a {{
      color: #4b2016;
    }}
    .intro {{
      margin: 0.4rem 0 1rem;
      color: #3f3528;
    }}
    .back {{
      display: inline-block;
      margin-bottom: 0.9rem;
    }}
    .card {{
      border: 1px solid var(--line);
      background: #f9f1de;
      padding: 1rem;
      border-radius: 6px;
      margin: 1rem 0;
    }}
    .meta-grid {{
      display: grid;
      gap: 0.8rem;
      grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
      margin: 1rem 0 0.2rem;
    }}
    .meta-grid strong {{
      display: block;
      font-size: 0.95rem;
      color: #4a3f2f;
    }}
    .placeholder-vue {{
      border: 2px dashed #7d7058;
      padding: 1.6rem;
      text-align: center;
      font-style: italic;
      color: #5d503c;
      background: #efe4cc;
    }}
    .plan-wrap svg {{
      width: 100%;
      height: auto;
      border: 1px solid #c5b28a;
      background: #faf5ea;
    }}
    .chips {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.45rem;
      margin-top: 0.5rem;
    }}
    .chip {{
      border: 1px solid #b9a780;
      padding: 0.2rem 0.6rem;
      border-radius: 999px;
      font-size: 0.95rem;
      background: #f3e9d2;
    }}
    .small-list {{
      margin: 0.3rem 0 0;
      padding-left: 1.1rem;
    }}
    .atlas-map {{
      position: relative;
      border: 1px solid #bfae85;
      background: #efe3ca;
      border-radius: 8px;
      overflow: hidden;
      margin-bottom: 1.2rem;
    }}
    .atlas-map img {{
      display: block;
      width: 100%;
      height: auto;
      filter: saturate(0.85) contrast(1.02);
    }}
    .marker {{
      position: absolute;
      transform: translate(-50%, -50%);
      width: 1rem;
      height: 1rem;
      border-radius: 50%;
      background: #8b2c1b;
      border: 1px solid #2d1d16;
      text-decoration: none;
      display: block;
      z-index: 2;
    }}
    .marker.type-forteresse {{ background: #1f3f6a; }}
    .marker.type-zone {{ background: #3c6c3f; }}
    .marker .tt {{
      display: none;
      position: absolute;
      left: 0.8rem;
      top: -0.2rem;
      white-space: nowrap;
      font-size: 0.86rem;
      color: #fff;
      background: rgba(17, 12, 8, 0.92);
      border: 1px solid #746042;
      border-radius: 4px;
      padding: 0.2rem 0.45rem;
      z-index: 5;
    }}
    .marker:hover .tt,
    .marker:focus .tt {{
      display: inline-block;
    }}
    .filters {{
      border: 1px solid #c7b487;
      background: #f8f0de;
      border-radius: 8px;
      padding: 0.8rem;
      margin: 0.4rem 0 1rem;
      display: grid;
      gap: 0.8rem;
    }}
    .group {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.4rem;
      align-items: center;
    }}
    .group strong {{
      margin-right: 0.3rem;
    }}
    .filters input[type="radio"] {{
      position: absolute;
      opacity: 0;
      pointer-events: none;
    }}
    .filters label {{
      border: 1px solid #b39f74;
      border-radius: 999px;
      padding: 0.18rem 0.55rem;
      cursor: pointer;
      font-size: 0.95rem;
      background: #f1e5c9;
    }}
    #type-all:checked ~ .filters label[for="type-all"],
    #type-ville:checked ~ .filters label[for="type-ville"],
    #type-forteresse:checked ~ .filters label[for="type-forteresse"],
    #type-zone:checked ~ .filters label[for="type-zone"] {{
      background: #4d271c;
      color: #fff;
      border-color: #4d271c;
    }}
    .atlas-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.96rem;
      background: #fbf5e7;
    }}
    .atlas-table th,
    .atlas-table td {{
      border: 1px solid #cfbf98;
      padding: 0.48rem 0.55rem;
      vertical-align: top;
    }}
    .atlas-table th {{
      background: #e9dcc0;
      text-align: left;
    }}
    #type-ville:checked ~ .atlas-table tbody tr:not(.type-ville),
    #type-forteresse:checked ~ .atlas-table tbody tr:not(.type-forteresse),
    #type-zone:checked ~ .atlas-table tbody tr:not(.type-zone) {{
      display: none;
    }}
    .legend {{
      color: #5a4f3e;
      font-size: 0.92rem;
      margin-top: 0.3rem;
    }}
  </style>
</head>
"""


def marker_anchor(lieu: dict) -> str:
    carte = lieu.get("carte", {})
    x = float(carte.get("x", 0))
    y = float(carte.get("y", 0))
    type_cls = f"type-{lieu.get('type', 'zone')}"
    region_cls = f"region-{slugify(lieu.get('region', 'inconnue'))}"
    nom = html.escape(lieu.get("nom", lieu["id"]))
    accroche = html.escape(lieu.get("accroche", ""))
    return (
        f'<a class="marker {type_cls} {region_cls}" href="{lieu["id"]}.html" '
        f'style="left:{x:.2f}%; top:{y:.2f}%;" data-lieu="{lieu["id"]}" '
        f'aria-label="{nom} — {accroche}"><span class="tt">{nom}</span></a>'
    )


def build_index(lieux: list[dict]) -> str:
    regions = sorted({slugify(str(l.get("region", "inconnue"))) for l in lieux})
    region_labels = {slugify(str(l.get("region", "inconnue"))): region_label(str(l.get("region", "inconnue"))) for l in lieux}

    region_inputs = ['<input type="radio" name="region-filter" id="region-all" checked>']
    region_labels_html = ['<label for="region-all">Toutes</label>']
    region_filter_rules = []

    for region in regions:
        region_inputs.append(f'<input type="radio" name="region-filter" id="region-{region}">')
        region_labels_html.append(f'<label for="region-{region}">{html.escape(region_labels[region])}</label>')
        region_filter_rules.append(
            f'#region-{region}:checked ~ .atlas-table tbody tr:not(.region-{region})' + "{display:none;}\n"
            f'#region-{region}:checked ~ .atlas-map .marker:not(.region-{region})' + "{display:none;}"
        )

    rows = []
    for lieu in lieux:
        t = lieu.get("type", "zone")
        r = slugify(str(lieu.get("region", "inconnue")))
        pop_txt = f"{int(lieu.get('population') or 0):,}".replace(",", " ")
        thumb = APERCUS_DIR / f"{lieu['id']}.png"
        thumb_html = (f'<img src="apercus/{lieu["id"]}.png" alt="Aperçu {html.escape(lieu.get("nom", lieu["id"]))}" '
                      f'style="width:88px;height:124px;object-fit:cover;border:1px solid #cdb88e;">') if thumb.exists() else "—"
        rows.append(
            "<tr "
            f'class="type-{t} region-{r}">'
            f"<td><a href=\"{lieu['id']}.html\">{html.escape(lieu.get('nom', lieu['id']))}</a></td>"
            f"<td>{thumb_html}</td>"
            f"<td>{html.escape(t)}</td>"
            f"<td>{html.escape(str(lieu.get('region', '')))}</td>"
            f"<td>{pop_txt}</td><td>{html.escape(lieu.get('accroche', ''))}</td>"
            "</tr>"
        )

    markers = "\n".join(marker_anchor(lieu) for lieu in lieux)
    rows_html = "\n".join(rows)
    extra_rules = "\n".join(region_filter_rules)
    world_map_rel = "../world_map_v3.png" if WORLD_MAP.exists() else ""
    map_html = (
        f'<img src="{world_map_rel}" alt="Carte du monde des Chroniques">'
        if world_map_rel
        else '<div class="placeholder-vue">Carte du monde absente (`wiki/world_map_v3.png` introuvable).</div>'
    )

    body = f"""
<body>
<main>
  <a class="back" href="../index.html">&larr; Retour au Codex</a>
  <h1>Atlas des lieux</h1>
  <p class="intro">Villes majeures, forteresses et zones remarquables. Une entrée dans <code>data/atlas/lieux.json</code> produit une page, un marqueur et une ligne de table.</p>

  <input type="radio" name="type-filter" id="type-all" checked>
  <input type="radio" name="type-filter" id="type-ville">
  <input type="radio" name="type-filter" id="type-forteresse">
  <input type="radio" name="type-filter" id="type-zone">
  {''.join(region_inputs)}

  <section class="filters">
    <div class="group">
      <strong>Type :</strong>
      <label for="type-all">Tous</label>
      <label for="type-ville">Villes</label>
      <label for="type-forteresse">Forteresses</label>
      <label for="type-zone">Zones</label>
    </div>
    <div class="group">
      <strong>Région :</strong>
      {''.join(region_labels_html)}
    </div>
  </section>

  <section class="atlas-map">
    {map_html}
    {markers}
  </section>
  <p class="legend">Marqueurs : rouge = ville, bleu = forteresse, vert = zone.</p>

  <table class="atlas-table">
    <thead>
      <tr>
        <th>Lieu</th>
        <th>Aperçu</th>
        <th>Type</th>
        <th>Région</th>
        <th>Population</th>
        <th>Accroche</th>
      </tr>
    </thead>
    <tbody>
      {rows_html}
    </tbody>
  </table>
</main>
<style>
{extra_rules}
</style>
</body>
</html>
"""
    return base_head("Atlas des lieux") + body


def render_vue(lieu: dict) -> str:
    vue_rel = lieu.get("vue")
    if not vue_rel:
        return '<div class="placeholder-vue">Vue à venir</div>'
    vue_file = WIKI_ATLAS / vue_rel
    if vue_file.exists():
        return f'<img src="{html.escape(vue_rel)}" alt="Vue de {html.escape(lieu.get("nom", lieu["id"]))}" style="width:100%;height:auto;border:1px solid #c7b58d;">'
    return '<div class="placeholder-vue">Vue à venir</div>'


def render_plan_inline(lieu: dict) -> str:
    generated = GENERATED_PLANS / f"{lieu['id']}.svg"
    if (GEOM_DIR / f"{lieu['id']}.json").exists():
        if generated.exists():
            return generated.read_text(encoding="utf-8")
        return '<div class="placeholder-vue">Planche gravure à générer (`tools/planches/render_all.py`).</div>'

    plan_rel = lieu.get("plan")
    if not plan_rel:
        return '<div class="placeholder-vue">Plan non disponible pour ce lieu.</div>'
    plan_file = WIKI_ATLAS / plan_rel
    if not plan_file.exists():
        return '<div class="placeholder-vue">Plan à générer (fichier absent).</div>'
    return plan_file.read_text(encoding="utf-8")


def build_lieu_page(lieu: dict) -> str:
    nom = html.escape(lieu.get("nom", lieu["id"]))
    type_ = html.escape(lieu.get("type", "zone"))
    region = html.escape(str(lieu.get("region", "")))
    population = int(lieu.get("population") or 0)
    accroche = html.escape(lieu.get("accroche", ""))
    description = html.escape(lieu.get("description", ""))
    source = html.escape(lieu.get("source_codex", ""))
    partic = "".join(f'<span class="chip">{html.escape(str(p))}</span>' for p in lieu.get("particularites", []))
    remarq = "".join(
        f'<li><strong>{html.escape(str(item.get("nom", "")))}</strong> — {html.escape(str(item.get("type", "lieu")))}</li>'
        for item in lieu.get("lieux_remarquables", [])
    )
    events = "".join(
        f'<li><strong>{html.escape(str(item.get("annee", "")))}</strong> — {html.escape(str(item.get("titre", "")))}</li>'
        for item in lieu.get("evenements_lies", [])
    )

    body = f"""
<body>
<main>
  <a class="back" href="index.html">&larr; Retour à l'atlas</a>
  <h1>{nom}</h1>
  <p class="intro">{accroche}</p>

  <section class="card">
    <div class="meta-grid">
      <div><strong>Type</strong>{type_}</div>
      <div><strong>Région</strong>{region}</div>
      <div><strong>Population</strong>{population:,}</div>
      <div><strong>Art dominant</strong>{html.escape(str(lieu.get("art_dominant", "mixte")))}</div>
    </div>
  </section>

  <section class="card">
    <h2>Vue</h2>
    {render_vue(lieu)}
  </section>

  <section class="card plan-wrap">
    <h2>Plan</h2>
    {render_plan_inline(lieu)}
  </section>

  <section class="card" id="edifice-principal">
    <h2>Description</h2>
    <p>{description}</p>
  </section>

  <section class="card">
    <h2>Particularités</h2>
    <div class="chips">{partic}</div>
  </section>

  <section class="card">
    <h2>Lieux remarquables</h2>
    <ul class="small-list">{remarq}</ul>
  </section>

  <section class="card">
    <h2>Événements liés</h2>
    <ul class="small-list">{events}</ul>
  </section>

  <section class="card">
    <h2>Source codex</h2>
    <p>{source}</p>
  </section>
</main>
</body>
</html>
"""
    return base_head(lieu.get("nom", lieu["id"])) + body


def main() -> int:
    data = read_json(ATLAS_DATA)
    lieux = data.get("lieux", [])
    lieux = sorted(lieux, key=lambda item: (item.get("type", ""), item.get("nom", "")))

    written = 0
    unchanged = 0
    WIKI_ATLAS.mkdir(parents=True, exist_ok=True)

    idx_changed = write_if_changed(WIKI_ATLAS / "index.html", build_index(lieux))
    if idx_changed:
        written += 1
    else:
        unchanged += 1

    for lieu in lieux:
        changed = write_if_changed(WIKI_ATLAS / f"{lieu['id']}.html", build_lieu_page(lieu))
        if changed:
            written += 1
        else:
            unchanged += 1

    print(f"pages atlas: {1 + len(lieux)}")
    print(f"fichiers écrits: {written}")
    print(f"fichiers inchangés: {unchanged}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
