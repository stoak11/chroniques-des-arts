#!/usr/bin/env python3
"""plan_pages.py — attribue à chaque entrée du codex une URL de wiki lisible.

Pourquoi : `data/pages.json` câblait les 60 entrées de `data/lore.json` sur
`edition/folio-N.html`, c'est-à-dire sur la numérotation du livre. Une URL
`folio-37.html` ne dit pas ce qu'elle contient, et le menu du site servait donc
soixante liens numérotés. Ici, chaque entrée reçoit une adresse stable et
descriptive, rangée par section, avec un précédent/suivant **dans sa section**,
et l'ancienne adresse conservée en `alias` (page de renvoi) pour ne casser aucun
lien déjà publié.

Le script est idempotent et refuse de perdre une page : toute entrée de
`data/lore.json` doit sortir avec une URL, toute page `legacy` doit rester
déclarée, et aucune URL ne doit être attribuée deux fois.

Usage : .venv/bin/python tools/plan_pages.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "data" / "pages.json"
LORE = ROOT / "data" / "lore.json"

JDR_SECTION = "Jeu de rôle"
CODEX_SECTION = "Le codex"

# URL cible, par identifiant de data/lore.json. Écrite à la main : une URL
# publiée ne se déduit pas d'un titre qui peut changer.
URLS = {
    # Monde
    "cosmogonie": "cosmogonie.html",
    "l-énergie-divine": "energie-divine.html",
    "les-huit-prophètes": "sept-prophets.html",
    "le-continent-et-ses-routes": "continent-et-routes.html",
    "chronologie": "chronologie.html",
    "les-guerres-de-l-éloquence": "guerres.html",
    "les-guerres-tisserrandes": "guerres-tisserrandes.html",
    # Arts
    "l-art-lumineux": "art-lumineux.html",
    "la-sorcellerie": "art-sorcellerie.html",
    "l-art-naturel": "art-naturel.html",
    "l-art-runique": "art-runique.html",
    "l-art-du-sang": "art-du-sang.html",
    "l-astrologie": "art-astrologie.html",
    "les-tisseurs-de-rangs": "art-tisserrand.html",
    "l-éloquence": "art-eloquence.html",
    # Peuples
    "l-empire-lumineux": "peuple-empire-lumineux.html",
    "les-sorciers-de-la-citadelle": "peuple-sorciers-citadelle.html",
    "les-naturels": "peuple-naturels.html",
    "les-clans-runiques": "peuple-clans-runiques.html",
    "les-nomades-du-sang": "peuple-nomades-du-sang.html",
    "les-cités-états-astrologues": "peuple-cites-etats-astrologues.html",
    "la-diaspora-tisserrande": "peuple-diaspora-tisserrande.html",
    "le-peuple-de-l-éloquence": "peuple-eloquence.html",
    "les-chevaucheurs-de-condors": "peuple-chevaucheurs-de-condors.html",
    "les-commerçants-maritimes-et-les-chevaucheurs-de-tritons": "peuple-commercants-maritimes.html",
    "les-cités-libres-—-proposition": "peuple-cites-libres.html",
    "les-cités-marchandes-de-l-est-—-proposition": "peuple-cites-marchandes-est.html",
    "les-territoires-frontières-—-proposition": "peuple-territoires-frontieres.html",
    "les-royaumes-assimilés-—-proposition": "peuple-royaumes-assimilies.html",
    # Bestiaire
    "dragons": "bestiaire-dragons.html",
    "wyvernes": "bestiaire-wyvernes.html",
    "griffons": "bestiaire-griffons.html",
    "hippogriffes": "bestiaire-hippogriffes.html",
    "géants": "bestiaire-geants.html",
    "bêtes-de-guerre-du-sang": "bestiaire-betes-de-guerre-du-sang.html",
    "chevaux-des-steppes": "bestiaire-chevaux-des-steppes.html",
    "chiens-de-guerre": "bestiaire-chiens-de-guerre.html",
    "hommes-bêtes": "bestiaire-hommes-betes.html",
    "centaures": "bestiaire-centaures.html",
    "satyres": "bestiaire-satyres.html",
    "hommes-boucs": "bestiaire-hommes-boucs.html",
    "chèvres-de-guerre": "bestiaire-chevres-de-guerre.html",
    "lézards-de-traîneau": "bestiaire-lezards-de-traineau.html",
    "raies-des-dunes": "bestiaire-raies-des-dunes.html",
    "poissons-volants-sableux": "bestiaire-poissons-volants-sableux.html",
    "condors-géants": "bestiaire-condors-geants.html",
    "ratopieds-ou-taupes-géantes": "bestiaire-ratopieds.html",
    "tritons": "bestiaire-tritons.html",
    "anges": "bestiaire-anges.html",
    "golems": "bestiaire-golems.html",
    "zombies": "bestiaire-zombies.html",
    # Récits
    "corben-et-ses-voyages": "recit-corben.html",
    "tserand": "recit-isandre.html",
    "les-deux-héros": "recit-deux-heros.html",
    "le-garçon": "recit-le-garcon.html",
    "la-fille": "recit-la-fille.html",
    "la-trilogie-—-secondes-guerres-tisserrandes": "trilogie.html",
    "la-marche-des-cendres-—-variante": "variante-marche-des-cendres.html",
    "le-concert-des-astres-—-variante": "variante-concert-des-astres.html",
    "le-sel-et-le-sang-—-variante": "variante-sel-et-sang.html",
}

# Sections du menu, dans l'ordre d'affichage. Le générateur ne lit que ça.
SECTIONS = [
    ("Monde", "Le monde"),
    ("Arts", "Les huit arts"),
    ("Peuples", "Les peuples"),
    ("Bestiaire", "Bestiaire"),
    ("Récits", "Récits et roman"),
]

# Adresses historiques. La propriété de chaque page est déclarée au plan.
# `nav` = faut-il y réécrire le bloc de navigation (oui partout sauf là où un
# script tiers possède la page).
LEGACY = {
    "index.html": {"title": "Accueil", "nav": True},
    "carte.html": {"title": "Carte du monde", "nav": False},
    "carnets.html": {"title": "Carnets de cendre", "nav": True},
    "timeline.html": {"title": "Frise chronologique", "nav": False},
    "regles.html": {"title": "Règles de jeu", "nav": True},
    "fiche.html": {"title": "Ma fiche", "nav": True},
    "adversaires.html": {"title": "Adversaires", "nav": True},
    "scenarios.html": {"title": "Scénarios", "nav": True},
    "atlas/index.html": {"title": "Atlas des âges", "nav": False},
    "simulation.html": {"title": "Terres (simulation)", "nav": False},
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    lore = json.loads(LORE.read_text(encoding="utf-8"))
    old = json.loads(PAGES.read_text(encoding="utf-8"))
    alias_by_lore: dict[str, str] = {}
    for entry in old:
        url = entry.get("url", "")
        if entry.get("alias") and entry.get("lore_id"):
            alias_by_lore[entry["lore_id"]] = entry["alias"]
        if url.startswith("edition/folio-"):
            alias_by_lore[entry["lore_id"]] = url.split("/", 1)[1]
    # Repli : une deuxième exécution ne retrouve plus les anciennes adresses dans
    # pages.json (elles ont déjà été réécrites). Le livre numérotait les folios
    # dans l'ordre de lore.json — on garde donc la même correspondance.
    if not alias_by_lore:
        alias_by_lore = {item["id"]: f"folio-{i}.html" for i, item in enumerate(lore)}

    missing = [x["id"] for x in lore if x["id"] not in URLS]
    if missing:
        raise SystemExit(f"URL manquante pour : {missing}")
    unknown = [k for k in URLS if k not in {x["id"] for x in lore}]
    if unknown:
        raise SystemExit(f"URL attribuée à une entrée absente de lore.json : {unknown}")

    order = {g: [] for g, _ in SECTIONS}
    for item in lore:
        order[item["group"]].append(item)

    pages: list[dict] = []
    for group, _label in SECTIONS:
        items = order[group]
        for index, item in enumerate(items):
            url = URLS[item["id"]]
            prev_url = URLS[items[index - 1]["id"]] if index > 0 else None
            next_url = URLS[items[index + 1]["id"]] if index + 1 < len(items) else None
            pages.append(
                {
                    "url": URLS[item["id"]],
                    "title": item["title"],
                    "group": group,
                    "lore_id": item["id"],
                    "generated_by": "data",
                    "emblem": item.get("emblem"),
                    "prev": prev_url,
                    "next": next_url,
                    "alias": alias_by_lore.get(item["id"]),
                }
            )

    # classes jouables : rendues depuis data/game.json, une page par voie
    game = json.loads((ROOT / "data" / "game.json").read_text(encoding="utf-8"))
    pages.append(
        {
            "url": "rpg.html",
            "title": "Les huit classes",
            "group": JDR_SECTION,
            "lore_id": None,
            "generated_by": "game",
            "emblem": None,
            "prev": None,
            "next": None,
            "alias": None,
            "nav": True,
        }
    )
    for index, klass in enumerate(game["classes"]):
        pages.append(
            {
                "url": f"classe-{index}.html",
                "title": klass["name"],
                "group": JDR_SECTION,
                "lore_id": None,
                "generated_by": "game",
                "emblem": None,
                "prev": None,
                "next": None,
                "alias": None,
                "nav": True,
            }
        )

    for url, meta in LEGACY.items():
        pages.append(
            {
                "url": url,
                "title": meta["title"],
                "group": JDR_SECTION if url in
                {"rpg.html", "regles.html", "fiche.html", "adversaires.html", "scenarios.html"}
                else CODEX_SECTION,
                "lore_id": None,
                "generated_by": ("game" if url in {"regles.html", "adversaires.html", "scenarios.html", "fiche.html"}
                                 else "carnets" if url == "carnets.html" else "redirect" if url == "timeline.html" else "legacy"),
                "emblem": None,
                "prev": None,
                "next": None,
                "alias": None,
                "nav": meta["nav"],
            }
        )

    ouverture = json.loads((ROOT / 'data/site/ouverture.json').read_text())
    for url, title, kind in [('sommaire.html', 'Sommaire général', 'sommaire'),
                             ('bestiaire.html', 'Bestiaire', 'redirect'),
                             *((ouverture[k]['url'], ouverture[k]['titre'], 'lecture') for k in ('chapitre','atlas'))]:
        pages.append(dict(url=url, title=title, group=CODEX_SECTION, lore_id=None,
                          generated_by=kind, emblem=None, prev=None, next=None, alias=None, nav=kind!='redirect'))
    for page in pages:
        page.setdefault('nav', True)
        if page['url'].startswith('variante-'):
            page['group']='Variantes'
    for group in ('Récits','Variantes',JDR_SECTION):
        sequence=[p for p in pages if p['group']==group]
        if group==JDR_SECTION:
            sequence.sort(key=lambda p: p['url']=='fiche.html')
        for i,p in enumerate(sequence):
            p['prev']=sequence[i-1]['url'] if i else None
            p['next']=sequence[i+1]['url'] if i+1<len(sequence) else None
    urls = [p["url"] for p in pages]
    if len(urls) != len(set(urls)):
        raise SystemExit("URL en double dans le plan")
    if len(pages) != len(lore) + len(LEGACY) + len(game["classes"]) + 5:
        raise SystemExit("Le plan ne couvre pas toutes les pages")
    print(f"{len(pages)} pages · {len(lore)} entrées de codex · {sum(p.get('nav',True) for p in pages)} pages actives")
    for group, label in SECTIONS + [("Variantes", "Variantes hors canon")]:
        urls_g = [p["url"] for p in pages if p["group"] == group]
        print(f"  {label:22} {len(urls_g):2} pages  {urls_g[0]}")
    aliases = sum(1 for p in pages if p.get("alias"))
    print(f"  renvois d'anciennes adresses : {aliases}")

    if args.dry_run:
        print("(dry-run : rien n'a été écrit)")
        return 0
    PAGES.write_text(json.dumps(pages, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"écrit : {PAGES.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
