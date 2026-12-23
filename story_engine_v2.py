#!/usr/bin/env python3
"""
Moteur d'Histoire — Codex des Chroniques
Génère et gère des événements historiques liés causalement.
Génère une timeline interactive HTML avec sidebar chronologique.
"""

import json
import os
import random
import html
from datetime import datetime

CODEX_DIR = "."
TIMELINE_JSON = os.path.join(CODEX_DIR, "timeline.json")
TIMELINE_HTML = os.path.join(CODEX_DIR, "wiki", "timeline.html")

# ============================================================
# DONNÉES DE BASE — Les 3 ères
# ============================================================

ERAS = [
    {
        "id": "age-mythique",
        "name": "Age Mythique",
        "start": -5000,
        "end": -2000,
        "description": "Les prophetes s'entretuent. L'Art de l'Eloquence disparait. Tserand disparait (cense mort). Les peuples se dispersent et commencent a batir.",
        "color": "#8b2020"
    },
    {
        "id": "age-antique",
        "name": "Age Antique",
        "start": -2000,
        "end": 0,
        "description": "Tserand active son reseau. Premieres Guerres Tisserrandes. Diaspora. L'entre-deux-guerres : infiltration silencieuse. Corben voyage et ecrit.",
        "color": "#c5a050"
    },
    {
        "id": "moyen-age",
        "name": "Moyen-Age Fantasy",
        "start": 0,
        "end": 500,
        "description": "Secondes Guerres Tisserrandes. L'intrigue principale de la trilogie. L'Empire Lumineux tombe. La coalition se forme.",
        "color": "#5a4a20"
    }
]

# ============================================================
# ÉVÉNEMENTS HISTORIQUES
# ============================================================

BASE_EVENTS = [
    # Age Mythique
    {"year": -5000, "era": "age-mythique", "type": "creation", "title": "Le Parricide Fondateur",
     "description": "Les dieux tuent l'un des leurs par ennui. De son cadavre, ils forgent la planete.",
     "cultures": ["dieux"], "importance": 10},
    {"year": -4950, "era": "age-mythique", "type": "creation", "title": "L'Instruction des 8 Prophetes",
     "description": "Les dieux instruisent 8 humains originels. Chacun recoit la technique de manipulation de l'energie divine.",
     "cultures": ["tous"], "importance": 10},
    {"year": -4900, "era": "age-mythique", "type": "divergence", "title": "La Divergence des Tribus",
     "description": "Les 8 prophetes retournent dans leurs tribus. Separation geographique. Debut des traditions culturelles.",
     "cultures": ["tous"], "importance": 9},
    {"year": -4800, "era": "age-mythique", "type": "creation", "title": "Fondation d'Aethelar",
     "description": "Le prophete Lumineux fonde la capitale de l'Empire Lumineux. Premiere cathedrale erigee.",
     "cultures": ["lumineux"], "importance": 8},
    {"year": -4700, "era": "age-mythique", "type": "creation", "title": "La Citadelle des Sorciers",
     "description": "Le prophete Sorcier fonde la Citadelle a l'ouest. Tour immence, lieu de rencontre des mercenaires.",
     "cultures": ["sorciers"], "importance": 7},
    {"year": -4600, "era": "age-mythique", "type": "creation", "title": "Enracinement des Naturels",
     "description": "Le Reveur fusionne avec la foret ancestrale du nord-est. Les Naturels s'enracinent dans les points nevralgiques.",
     "cultures": ["naturels"], "importance": 7},
    {"year": -4500, "era": "age-mythique", "type": "creation", "title": "Les Clans Runiques",
     "description": "Le prophete Runique fonde les premiers clans dans les montagnes du nord. Debut de la recherche du mot fer.",
     "cultures": ["runiques"], "importance": 7},
    {"year": -4400, "era": "age-mythique", "type": "creation", "title": "Les Tribus Nomades",
     "description": "Le Sanguinaire part dans les steppes du sud-est. Premiere tribu de shamans. La folie originelle.",
     "cultures": ["sang"], "importance": 7},
    {"year": -4300, "era": "age-mythique", "type": "creation", "title": "Les Cites-Etats Astrologues",
     "description": "Le prophete Astrologue fonde les premieres cites dans le desert du sud-ouest. Premiers temples cristal.",
     "cultures": ["astrologues"], "importance": 7},
    {"year": -4200, "era": "age-mythique", "type": "war", "title": "Les Guerres de l'Eloquence",
     "description": "Tserand tente de convaincre les autres prophetes. Echec. Guerre. Les prophetes s'entretuent.",
     "cultures": ["tous"], "importance": 10},
    {"year": -4150, "era": "age-mythique", "type": "destruction", "title": "Disparition de l'Eloquence",
     "description": "Tserand extermine tous les heritiers de l'Eloquence. Le seul art qui pouvait contrer son projet. Tserand disparait (cense mort).",
     "cultures": ["tous", "tisserrands"], "importance": 10},
    {"year": -4100, "era": "age-mythique", "type": "creation", "title": "Creation des Tisserrands",
     "description": "Tserand cree le reseau des Tisserrands. Agents semes dans toutes les civilisations. Infiltration silencieuse.",
     "cultures": ["tisserrands"], "importance": 9},
    {"year": -4000, "era": "age-mythique", "type": "treaty", "title": "Le Traite des Forets",
     "description": "L'Empire Lumineux et les Naturels signent un traite de protection des forets ancestrales. Premieres reserves.",
     "cultures": ["lumineux", "naturels"], "importance": 6},
    {"year": -3500, "era": "age-mythique", "type": "discovery", "title": "Les Cristaux de Geants",
     "description": "Les astrologues decouvrent les cimetieres de geants dans le desert. Debut de l'exploitation des cristaux.",
     "cultures": ["astrologues"], "importance": 8},
    {"year": -3000, "era": "age-mythique", "type": "migration", "title": "Les Shamans Doreurs",
     "description": "Les shamans envoient des dealers dans les villes humaines. Debut du commerce de potions et de la dependance chimique.",
     "cultures": ["sang"], "importance": 6},

    # Age Antique
    {"year": -2000, "era": "age-antique", "type": "war", "title": "Premieres Guerres Tisserrandes",
     "description": "Tserand active son reseau. Tentative de conquete ouverte. Le royaume Tisserrand emerge au centre.",
     "cultures": ["tisserrands", "tous"], "importance": 10},
    {"year": -1950, "era": "age-antique", "type": "war", "title": "Chute des Cites Libres",
     "description": "Les cites libres du centre tombent une par une devant l'armee Tisserrande.",
     "cultures": ["tisserrands"], "importance": 7},
    {"year": -1900, "era": "age-antique", "type": "treaty", "title": "La Coalition",
     "description": "L'Empire Lumineux, les Runiques, les Sorciers et les Astrologues forment une coalition contre Tserand.",
     "cultures": ["lumineux", "runiques", "sorciers", "astrologues"], "importance": 9},
    {"year": -1850, "era": "age-antique", "type": "war", "title": "Bataille de Karak-Dun",
     "description": "Les clans runiques resistent a l'assaut Tisserrand. Les golems defensifs se revelent decisifs.",
     "cultures": ["runiques", "tisserrands"], "importance": 7},
    {"year": -1800, "era": "age-antique", "type": "destruction", "title": "Annihilation du Royaume Tisserrand",
     "description": "La coalition defeat Tserand. Le royaume Tisserrand est completement annihilii. L'Art Tisserrand est interdit. Diaspora.",
     "cultures": ["tisserrands", "tous"], "importance": 10},
    {"year": -1750, "era": "age-antique", "type": "law", "title": "Edit de Proscription Tisserrande",
     "description": "L'Empire Lumineux promulgue l'edit de proscription. L'Art Tisserrand est interdit. Les Tisserrands sont traques.",
     "cultures": ["lumineux"], "importance": 8},
    {"year": -1500, "era": "age-antique", "type": "migration", "title": "Diaspora Tisserrande",
     "description": "Les survivants Tisserrands s'eparpillent dans toutes les nations. Tserand survit (cense mort). Debut de l'infiltration silencieuse.",
     "cultures": ["tisserrands"], "importance": 8},
    {"year": -1200, "era": "age-antique", "type": "creation", "title": "Fondation de l'Oasis de Zahir",
     "description": "Les astrologues fondent l'Oasis de Zahir, premiere cite-etape sur la route caravaniere du desert.",
     "cultures": ["astrologues"], "importance": 5},
    {"year": -1000, "era": "age-antique", "type": "discovery", "title": "Invention de la Dessalinisation",
     "description": "Les astrologues construisent les premieres centrales de dessalinisation. L'eau pure devient une ressource commerciale.",
     "cultures": ["astrologues"], "importance": 8},
    {"year": -800, "era": "age-antique", "type": "creation", "title": "Les Voyages de Corben",
     "description": "Corben, sorcier itinerant, commence ses voyages a travers tous les peuples. Il ecrit tout. Debut du journal de voyage mondialement connu.",
     "cultures": ["sorciers", "tous"], "importance": 9},
    {"year": -600, "era": "age-antique", "type": "discovery", "title": "Corben Decouvre les Tisserrands",
     "description": "Corben observe les premieres traces d'infiltration Tisserrande chez les nomades. Il les decrit dans son journal. Personne ne l'ecoute.",
     "cultures": ["sorciers", "tisserrands"], "importance": 8},
    {"year": -400, "era": "age-antique", "type": "creation", "title": "Les Elevages de Wyvernes",
     "description": "L'Empire Lumineux domestique les wyvernes. Premiere cavalerie aerienne. Elevages imperiaux etablis.",
     "cultures": ["lumineux"], "importance": 7},
    {"year": -200, "era": "age-antique", "type": "law", "title": "Edit de Tolerance Artistique",
     "description": "L'Empire Lumineux promulgue un edit de tolerance envers les sorciers dans les provinces. Les mercenaires sont officiellement reconnus.",
     "cultures": ["lumineux", "sorciers"], "importance": 5},

    # Moyen-Age Fantasy
    {"year": 0, "era": "moyen-age", "type": "war", "title": "Le Reveil de Tserand",
     "description": "Tserand se revele. L'infiltration de l'Empire Lumineux aboutit. Le clerge est corrompu. L'Empire devient l'Empire du Mal.",
     "cultures": ["tisserrands", "lumineux"], "importance": 10},
    {"year": 50, "era": "moyen-age", "type": "war", "title": "Chute de la Cathedrale",
     "description": "La Cathedrale de la Lumiere est corrompue. Les messes sont detournees. L'energie noire se repand. Le puits est pollue.",
     "cultures": ["lumineux", "tisserrands"], "importance": 9},
    {"year": 100, "era": "moyen-age", "type": "war", "title": "L'Assaut des Runiques",
     "description": "Les Tisserrands attaquent les clans runiques. Les golems deviennent violents. Les mines sont prises.",
     "cultures": ["runiques", "tisserrands"], "importance": 8},
    {"year": 150, "era": "moyen-age", "type": "destruction", "title": "L'Incendie de la Foret",
     "description": "Tserand attaque la foret ancestrale. Les ancetres sont draines. La foret brule. Les Naturels sont balayes.",
     "cultures": ["naturels", "tisserrands"], "importance": 9},
    {"year": 200, "era": "moyen-age", "type": "war", "title": "Les Nomades Dechaines",
     "description": "Les nomades de l'Art du Sang sont pousses a la folie par l'infiltration Tisserrande. Les tribus se dechainent.",
     "cultures": ["sang", "tisserrands"], "importance": 7},
    {"year": 250, "era": "moyen-age", "type": "creation", "title": "Le Calif Astrologue",
     "description": "Un calif astrologue commence a unir les cites-Etats. Les astrologues sont le dernier royaume intact.",
     "cultures": ["astrologues"], "importance": 8},
    {"year": 300, "era": "moyen-age", "type": "migration", "title": "L'Exode vers les Astrologues",
     "description": "Les refugies fuient vers le sud, chez les Astrologues. Le garcon arrive a l'Oasis de Zahir.",
     "cultures": ["astrologues", "lumineux"], "importance": 7},
    {"year": 350, "era": "moyen-age", "type": "creation", "title": "La Coalition du Garcon",
     "description": "Le garcon federer les cultures : Nomades, Naturels, Lumineux, Astrologues, Runiques. La coalition se forme.",
     "cultures": ["tous"], "importance": 9},
    {"year": 400, "era": "moyen-age", "type": "discovery", "title": "La Decouverte du Prophete Sorcier",
     "description": "Le garcon rassemble les artefacts du prophete sorcier. Sa conscience dispersee. Il apprend l'Art de l'Eloquence.",
     "cultures": ["sorciers", "tous"], "importance": 10},
    {"year": 450, "era": "moyen-age", "type": "war", "title": "La Bataille Finale",
     "description": "Le garcon tue la fille (elle ne se laisse pas sauver) et tue Tserand. L'Eloquence triomphe.",
     "cultures": ["tous"], "importance": 10},
    {"year": 500, "era": "moyen-age", "type": "treaty", "title": "L'Epilogue",
     "description": "Victoire objective : peuples unis, prosperite. Mais creuse : les cultures vont se rediviser. Le garcon refonde une ecole de l'Eloquence.",
     "cultures": ["tous"], "importance": 9},
]

# ============================================================
# GENERATEUR D'EVENEMENTS
# ============================================================

EVENT_TEMPLATES = [
    {"type": "creation", "templates": [
        "Fondation de {place} par les {culture}",
        "Construction du {monument} a {place}",
        "Creation de la {institution} de {culture}",
    ]},
    {"type": "destruction", "templates": [
        "Chute de {place} aux {culture}",
        "Destruction du {monument} de {place}",
        "Incendie de {place} par les {culture}",
    ]},
    {"type": "war", "templates": [
        "Bataille de {place} entre les {culture1} et les {culture2}",
        "Guerre de {place}",
        "Siege de {place} par les {culture1}",
    ]},
    {"type": "treaty", "templates": [
        "Traite de {place} entre les {culture1} et les {culture2}",
        "Alliance de {place}",
    ]},
    {"type": "law", "templates": [
        "Edit de {place} par les {culture}",
        "Decret de tolerance envers les {culture1} dans la cite de {place}",
    ]},
    {"type": "migration", "templates": [
        "Migration des {culture} vers {place}",
        "Exode des {culture} depuis {place}",
    ]},
    {"type": "discovery", "templates": [
        "Decouverte de {discovery} par les {culture}",
        "Invention de {discovery} a {place}",
    ]},
    {"type": "infiltration", "templates": [
        "Infiltration Tisserrande detectee chez les {culture}",
        "Tisserrand arrete a {place}",
        "Corben decrit l'infiltration Tisserrande chez les {culture}",
    ]},
]

PLACES = ["Aethelar", "Karak-Dun", "Sylvaen", "Zahir", "La Citadelle", "Solvère", "Clairvahl", "Port-Sel", "Halstadt"]
CULTURES = ["Lumineux", "Sorciers", "Naturels", "Runiques", "Nomades", "Astrologues", "Tisserrands"]
MONUMENTS = ["temple", "forteresse", "tour", "cathedrale", "pont", "aqueduc", "observatoire"]
INSTITUTIONS = ["guilde", "ecole", "conclave", "assemblee", "ordre"]
DISCOVERIES = ["la dessalinisation", "un cristal geant", "un gisement de fer", "une rune de phrase", "un artefact du prophete"]

def generate_event(year=None, era=None, event_type=None):
    """Genere un evenement historique aleatoire."""
    if event_type is None:
        event_type = random.choice(EVENT_TEMPLATES)["type"]
    template_group = next(t for t in EVENT_TEMPLATES if t["type"] == event_type)
    template = random.choice(template_group["templates"])
    
    culture = random.choice(CULTURES)
    culture1 = random.choice(CULTURES)
    culture2 = random.choice([c for c in CULTURES if c != culture1])
    place = random.choice(PLACES)
    monument = random.choice(MONUMENTS)
    institution = random.choice(INSTITUTIONS)
    discovery = random.choice(DISCOVERIES)
    
    title = template.format(
        place=place, culture=culture, culture1=culture1, culture2=culture2,
        monument=monument, institution=institution, discovery=discovery
    )
    
    if year is None:
        year = random.randint(-5000, 500)
    
    return {
        "year": year,
        "era": era or "age-antique",
        "type": event_type,
        "title": title,
        "description": f"Evenement genere: {title}",
        "cultures": [culture, culture1, culture2],
        "importance": random.randint(1, 10)
    }

# ============================================================
# GENERATEUR DE TIMELINE HTML
# ============================================================

def generate_timeline_html():
    """Genere la timeline HTML interactive avec sidebar chronologique."""
    
    # Load events
    events = sorted(BASE_EVENTS, key=lambda e: e["year"])
    
    # Group by era
    era_events = {}
    for era in ERAS:
        era_events[era["id"]] = [e for e in events if e["era"] == era["id"]]
    
    # Build HTML
    era_blocks = []
    for era in ERAS:
        events_html = []
        for ev in era_events[era["id"]]:
            type_colors = {
                "creation": "#4a8a4a",
                "destruction": "#8b2020",
                "war": "#8b2020",
                "treaty": "#c5a050",
                "law": "#c5a050",
                "migration": "#6a8aaa",
                "discovery": "#4a6a8a",
                "infiltration": "#6a3a6a",
                "divergence": "#8a8a4a",
            }
            color = type_colors.get(ev["type"], "#8a7e60")
            cultures_str = ", ".join(ev.get("cultures", []))
            events_html.append(f"""<div class="timeline-event" data-year="{ev['year']}" data-importance="{ev.get('importance',5)}">
  <div class="timeline-dot" style="background:{color}"></div>
  <div class="timeline-year">{ev['year']:+d}</div>
  <div class="timeline-content">
    <h3 style="color:{color}">{html.escape(ev['title'])}</h3>
    <p>{html.escape(ev['description'])}</p>
    <div class="timeline-cultures">{html.escape(cultures_str)}</div>
  </div>
</div>""")
        
        era_html = f"""<div class="era-block" id="{era['id']}" style="border-color:{era['color']}">
  <div class="era-header" style="background:{era['color']}">
    <h2>{era['name']}</h2>
    <span class="era-range">{era['start']:+d} / {era['end']:+d}</span>
  </div>
  <p class="era-description">{html.escape(era['description'])}</p>
  <div class="timeline-events">
    {''.join(events_html)}
  </div>
</div>"""
        era_blocks.append(era_html)
    
    # Sidebar
    sidebar_items = []
    for era in ERAS:
        count = len(era_events[era["id"]])
        sidebar_items.append(f'<a href="#{era["id"]}" class="timeline-nav-item" style="border-color:{era["color"]}"><span class="timeline-nav-dot" style="background:{era["color"]}"></span>{era["name"]}<span class="timeline-nav-count">{count}</span></a>')
    
    sidebar_html = '<div class="timeline-sidebar">' + "".join(sidebar_items) + '</div>'
    
    html_content = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Chronologie - Codex des Chroniques</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ background: #0a0808; color: #d4c8a8; font-family: 'EB Garamond', serif; }}
.timeline-container {{ display: grid; grid-template-columns: 250px 1fr; min-height: 100vh; }}
.timeline-sidebar {{ position: fixed; width: 250px; height: 100vh; overflow-y: auto; background: #131010; border-right: 1px solid #5a4a20; padding: 20px 16px; }}
.timeline-sidebar h2 {{ font-size: 14px; color: #c5a050; margin-bottom: 16px; text-transform: uppercase; letter-spacing: 2px; font-family: 'Cinzel', serif; }}
.timeline-nav-item {{ display: flex; align-items: center; gap: 8px; padding: 12px 12px; margin-bottom: 8px; text-decoration: none; color: #d4c8a8; border-left: 3px solid; font-size: 14px; transition: all 0.2s; }}
.timeline-nav-item:hover {{ background: rgba(197,160,80,0.05); color: #e8c870; }}
.timeline-nav-dot {{ width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }}
.timeline-nav-count {{ margin-left: auto; font-size: 12px; color: #8a7e60; }}
.timeline-main {{ margin-left: 250px; padding: 40px; }}
.era-block {{ margin-bottom: 60px; border-left: 4px solid; padding-left: 24px; }}
.era-header {{ padding: 16px 20px; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; }}
.era-header h2 {{ color: #fff; font-family: 'Cinzel', serif; font-size: 22px; }}
.era-range {{ font-size: 14px; color: rgba(255,255,255,0.7); }}
.era-description {{ font-style: italic; color: #8a7e60; margin-bottom: 24px; font-size: 16px; }}
.timeline-events {{ position: relative; padding-left: 20px; }}
.timeline-events::before {{ content: ''; position: absolute; left: 9px; top: 0; bottom: 0; width: 2px; background: #2a2218; }}
.timeline-event {{ display: grid; grid-template-columns: 40px 1fr; gap: 12px; margin-bottom: 24px; position: relative; }}
.timeline-dot {{ width: 12px; height: 12px; border-radius: 50%; margin-top: 6px; margin-left: 3px; position: relative; z-index: 2; }}
.timeline-year {{ font-family: 'Cinzel', serif; font-size: 14px; color: #c5a050; font-weight: 700; }}
.timeline-content h3 {{ font-size: 16px; margin-bottom: 6px; font-family: 'Cinzel', serif; }}
.timeline-content p {{ font-size: 15px; color: #d4c8a8; margin-bottom: 4px; }}
.timeline-cultures {{ font-size: 12px; color: #8a7e60; font-style: italic; }}
h1 {{ font-family: 'Cinzel', serif; color: #c5a050; font-size: 28px; margin-bottom: 30px; }}
</style>
</head>
<body>
<div class="timeline-container">
{sidebar_html}
<div class="timeline-main">
<h1>Chronologie du Monde</h1>
{''.join(era_blocks)}
</div>
</div>
</body>
</html>"""
    
    return html_content

# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: story_engine_v2.py [timeline|generate|list|add]")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "timeline":
        html_content = generate_timeline_html()
        with open(TIMELINE_HTML, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"Timeline generee: {TIMELINE_HTML}")
        print(f"Evenements: {len(BASE_EVENTS)}")
    
    elif cmd == "generate":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        for _ in range(n):
            ev = generate_event()
            print(f"  {ev['year']:+d} [{ev['type']}] {ev['title']}")
    
    elif cmd == "list":
        events = sorted(BASE_EVENTS, key=lambda e: e["year"])
        for ev in events:
            print(f"  {ev['year']:+d} [{ev['type']}] {ev['title']} ({', '.join(ev.get('cultures', []))})")
        print(f"\nTotal: {len(events)} evenements")
    
    elif cmd == "add":
        print("Ajouter un evenement manuellement (JSON):")
        print("Non implemente - editez BASE_EVENTS directement.")
    
    else:
        print(f"Commande inconnue: {cmd}")
        print("Usage: story_engine_v2.py [timeline|generate N|list|add]")
