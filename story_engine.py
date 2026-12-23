#!/usr/bin/env python3
"""
Moteur de création d'histoire pour le monde du Codex des Chroniques.
Permet de générer, ajouter et visualiser des événements historiques
qui étoffent l'histoire du monde.

Usage:
    python3 story_engine.py list          # Liste tous les événements
    python3 story_engine.py add            # Ajoute un événement (interactif)
    python3 story_engine.py generate <n>   # Génère n événements aléatoires
    python3 story_engine.py timeline       # Affiche la chronologie complète
"""

import json
import os
import random
import sys
from datetime import datetime

TIMELINE_PATH = "./timeline.json"

# Types d'événements possibles
EVENT_TYPES = [
    "creation",      # Création d'une ville, d'un objet, d'une institution
    "destruction",   # Destruction d'une ville, d'une forêt, d'un peuple
    "war",           # Guerre, bataille, conflit
    "treaty",        # Traité, accord, paix
    "law",           # Édit, loi, décret
    "migration",     # Mouvement de population
    "infiltration",  # Infiltration politique ou culturelle
    "discovery",     # Découverte d'un artefact, d'une technique
    "epidemic",      # Épidémie, maladie
    "famine",        # Famine, crise agricole
    "renaissance",   # Renaissance culturelle, âge d'or
    "schism",        # Schisme, division religieuse ou politique
    "coronation",    # Couronnement, intronisation
    "construction",  # Construction d'un monument, d'un temple
]

# Peuples et cultures
PEOPLES = [
    "Empire Lumineux", "Sorcellerie", "Art Naturel", "Art Runique",
    "Art du Sang", "Art de l'Astrologie", "Tiseurs de Rangs", "Art de l'Éloquence",
    "Nomades", "Commerçants Maritimes", "Chevaucheurs de Condors"
]

# Templates d'événements
EVENT_TEMPLATES = {
    "creation": [
        "Fondation de {city} par les {people}",
        "Création de l'{institution} à {city}",
        "Les {people} établissent {city} comme nouvelle capitale régionale",
        "Construction du {monument} à {city}",
    ],
    "destruction": [
        "Chute de {city} face aux {people}",
        "Destruction de {city} par les {people}",
        "La forêt de {city} est rasée par l'Empire Lumineux",
        "Le {monument} de {city} est détruit",
    ],
    "war": [
        "Bataille de {city} — les {people} contre les {enemy}",
        "Guerre éclate entre {people} et {enemy}",
        "Siège de {city} par les {enemy}",
        "Les {people} lancent une offensive sur {city}",
    ],
    "treaty": [
        "Traité de {city} — paix entre {people} et {enemy}",
        "Alliance conclue entre {people} et {enemy} à {city}",
        "Armistice signé à {city}",
        "Le traité de {city} établit des réserves pour les {people}",
    ],
    "law": [
        "Édit de tolérance artistique à {city}",
        "Interdiction de l'art {art} à {city}",
        "Décret royal : les {people} sont bannis de {city}",
        "Loi de {city} : régulation des cristaux de géant",
    ],
    "migration": [
        "Migration des {people} vers {region}",
        "Exode des {people} depuis {city}",
        "Les {people} s'installent dans les {region}",
        "Diaspora des {people} après la chute de {city}",
    ],
    "infiltration": [
        "Infiltration Tisserrand découverte à {city}",
        "Un noble de {city} se révèle être un Tisserrand",
        "Le clergé de {city} est corrompu par les Tisserrands",
        "Les {people} découvrent un agent Tisserrand parmi eux",
    ],
    "discovery": [
        "Découverte d'un cimetière de géants dans le désert de {region}",
        "Un nouveau sort est inventé à la Citadelle par un sorcier de {people}",
        "Les {people} découvrent une ancienne ruine de l'Art de l'Éloquence",
        "Un cristal de géant exceptionnel est extrait à {city}",
    ],
}

CITIES = [
    "Lumière", "Aurora", "Forgefer", "Citadelle", "Sylvandre", "Dune-Astra",
    "Port-Noir", "Cristallia", "Ombreval", "Mont-Chant", "Rivière-Sèche",
    "Val-Sang", "Pierre-Rune", "Cendre", "Brume", "Sel-de-Mer", "Rocaille",
    "Fougère", "Épine", "Givreval", "Sable-Doré", "Creuse-Fer", "Haute-Tour"
]

REGIONS = [
    "les Montagnes du Nord", "les Steppes du Sud", "le Désert de l'Ouest",
    "les Forêts Anciennes", "les Plaines Centrales", "la Côte Maritime",
    "les Collines Rocailleuses", "le Plateau Cristallin", "les Mines Profondes"
]

MONUMENTS = [
    "Temple de Cristal", "Cathédrale de la Lumière", "Tour de la Citadelle",
    "Forge Ancestrale", "Autel du Sang", "Observatoire Stellaire",
    "Cairne Runique", "Arbre-Mère", "Puits d'Énergie"
]

INSTITUTIONS = [
    "Académie des Runes", "Conclave des Prêtres", "Conseil des 11",
    "Tribunal des Arts", "École de l'Éloquence", "Ordre des Chevaliers"
]

def load_timeline():
    with open(TIMELINE_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_timeline(data):
    with open(TIMELINE_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def generate_event(event_type=None, year=None):
    """Génère un événement aléatoire ou spécifié."""
    if event_type is None:
        event_type = random.choice(list(EVENT_TEMPLATES.keys()))
    
    if event_type not in EVENT_TEMPLATES:
        print(f"Type inconnu: {event_type}. Types disponibles: {', '.join(EVENT_TYPES)}")
        return None
    
    template = random.choice(EVENT_TEMPLATES[event_type])
    city = random.choice(CITIES)
    people = random.choice(PEOPLES)
    enemy = random.choice([p for p in PEOPLES if p != people])
    region = random.choice(REGIONS)
    monument = random.choice(MONUMENTS)
    institution = random.choice(INSTITUTIONS)
    art = random.choice(["Lumineux", "Naturel", "Runique", "du Sang", "de l'Astrologie"])
    
    description = template.format(
        city=city, people=people, enemy=enemy, region=region,
        monument=monument, institution=institution, art=art
    )
    
    event = {
        "type": event_type,
        "title": description,
        "description": description,
        "actors": [people] if "people" in template else [],
        "impact": "minor",
        "affected_peoples": [people, enemy] if enemy else [people],
        "year": year or random.randint(-2000, 500)
    }
    
    return event

def list_events():
    """Liste tous les événements de la chronologie."""
    data = load_timeline()
    count = 0
    for era in data["timeline"]:
        print(f"\n=== {era['era']} ({era['year_label']}) ===")
        for event in era["events"]:
            count += 1
            print(f"  [{event['type']}] {event['title']}")
            if event.get("description") != event.get("title"):
                print(f"    → {event['description']}")
            print(f"    Peuples: {', '.join(event.get('affected_peoples', []))}")
    print(f"\nTotal: {count} événements")

def generate_random(n=5):
    """Génère n événements aléatoires et les ajoute à la chronologie."""
    data = load_timeline()
    
    for era in data["timeline"]:
        for _ in range(n // len(data["timeline"]) + 1):
            event = generate_event(year=era["year"] + random.randint(0, 500))
            if event:
                era["events"].append(event)
                print(f"  + [{event['type']}] {event['title']}")
    
    save_timeline(data)
    print(f"\n{n} événements générés et sauvegardés.")

def add_interactive():
    """Ajoute un événement en mode interactif."""
    print("Types disponibles:")
    for i, t in enumerate(EVENT_TYPES):
        print(f"  {i+1}. {t}")
    
    type_idx = input("Type (numéro): ")
    try:
        event_type = EVENT_TYPES[int(type_idx) - 1]
    except (ValueError, IndexError):
        print("Type invalide.")
        return
    
    title = input("Titre: ")
    description = input("Description: ")
    actors = input("Acteurs (séparés par virgule): ").split(",")
    affected = input("Peuples affectés (séparés par virgule): ").split(",")
    year = input("Année (défaut: 0): ") or "0"
    
    event = {
        "type": event_type,
        "title": title.strip(),
        "description": description.strip(),
        "actors": [a.strip() for a in actors if a.strip()],
        "impact": "minor",
        "affected_peoples": [a.strip() for a in affected if a.strip()],
        "year": int(year)
    }
    
    data = load_timeline()
    # Trouver l'ère appropriée
    if event["year"] < -3000:
        era = data["timeline"][0]
    elif event["year"] < 0:
        era = data["timeline"][1]
    else:
        era = data["timeline"][2]
    
    era["events"].append(event)
    save_timeline(data)
    print(f"Événement ajouté à l'ère: {era['era']}")

def show_timeline():
    """Affiche la chronologie complète formatée."""
    data = load_timeline()
    for era in data["timeline"]:
        print(f"\n{'='*60}")
        print(f"  {era['era']} — {era['year_label']} ({era['year']:+d})")
        print(f"{'='*60}")
        for event in era["events"]:
            print(f"\n  ⚔ [{event['type'].upper()}] {event['title']}")
            if event.get("description") and event["description"] != event["title"]:
                print(f"    {event['description']}")
            if event.get("actors"):
                print(f"    Acteurs: {', '.join(event['actors'])}")
            if event.get("affected_peoples"):
                print(f"    Peuples: {', '.join(event['affected_peoples'])}")
            if event.get("casualties"):
                print(f"    Pertes: {event['casualties']}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 story_engine.py [list|add|generate|timeline]")
        print("  list      — Liste tous les événements")
        print("  add       — Ajoute un événement (interactif)")
        print("  generate N — Génère N événements aléatoires")
        print("  timeline  — Affiche la chronologie complète")
        return
    
    cmd = sys.argv[1]
    
    if cmd == "list":
        list_events()
    elif cmd == "add":
        add_interactive()
    elif cmd == "generate":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        generate_random(n)
    elif cmd == "timeline":
        show_timeline()
    else:
        print(f"Commande inconnue: {cmd}")

if __name__ == "__main__":
    main()
