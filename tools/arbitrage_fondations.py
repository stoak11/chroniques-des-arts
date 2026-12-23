#!/usr/bin/env python3
"""arbitrage_fondations.py — les dates de fondation et de guerre (18/12, second tour).

Ce que Stan a arrêté ce soir :
  · **Aethelar est fondée en −4900** par le prophète lumineux, qui fonde son art
    très vite pour recruter des soldats contre Isandre, pendant les longues
    Guerres de l'Éloquence ;
  · **les Premières Guerres Tisserrandes** courent de **−120 à −105** : quinze ans
    qui ravagent beaucoup de terrain, puis on rebâtit sans tout guérir ;
  · **les huit arts sont créés par les prophètes** entre la chute de Symphonie et
    cent ans après : **−5000 → −4900** ;
  · l'origine du **calendrier ancien** est bien la chute de Symphonie (−5000) ;
  · pas de « frein forestier » : le monde se calcule avec le modèle décrit dans
    `docs/MODELE-TERRES.md`, sans paramètre expérimental.

Le point laissé ouvert est écrit noir sur blanc : l'an 0 déclaré par les vainqueurs
et la fin de la guerre en −105 ne peuvent pas être la même date sur un seul axe.

Usage : .venv/bin/python tools/arbitrage_fondations.py
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOUNDATIONS = ROOT / "00-foundations.md"
REGISTRE = ROOT / "data" / "ontologie" / "registre.json"
LORE = ROOT / "data" / "lore.json"
MONDE = ROOT / "data" / "rpg" / "01-monde.md"

E_AETHELAR = ("**Aethelar est fondée en −4900** par le prophète lumineux, qui fonde son art très vite "
              "pour recruter des soldats contre Isandre, pendant les longues Guerres de l’Éloquence.")
E_PREMIERES = ("**Les Premières Guerres Tisserrandes** courent de **−120 à −105** : quinze ans qui ravagent "
               "beaucoup de terrain. On rebâtit ensuite, sans tout guérir.")
E_ARTS = ("**Les huit arts sont créés par les prophètes** entre la chute de Symphonie et cent ans après, "
          "soit de **−5000 à −4900**.")
A_DECIDER = ("<!-- À DÉCIDER : l’an 0 déclaré par les vainqueurs et la fin de la guerre en −105 ne peuvent pas "
             "être la même date sur un seul axe. Deux lectures : ou le calendrier des vainqueurs a son zéro à la "
             "fin de la guerre (−105 de l’ancien comput, qui devient l’an 0 du nouveau) et les Secondes suivent "
             "cent ans plus tard ; ou l’an 0 reste l’an 0 de l’atlas et la guerre se termine avant. "
             "Trancher avant de recompter les 146 événements. -->")

BLOC = "\n".join(["", "### Les fondations et les guerres", "", E_AETHELAR, E_PREMIERES, E_ARTS, "", A_DECIDER, ""])

DECISIONS = [
    {"id": "dates.aethelar", "sujet": "Aethelar", "relation": "est fondée en",
     "objet": "−4900 par le prophète lumineux", "extrait": E_AETHELAR},
    {"id": "dates.premieres-guerres", "sujet": "Premières Guerres Tisserrandes", "relation": "courent de",
     "objet": "−120 à −105", "extrait": E_PREMIERES},
    {"id": "dates.naissance-arts", "sujet": "les huit arts", "relation": "sont créés",
     "objet": "par les prophètes, de −5000 à −4900", "extrait": E_ARTS},
]


def main() -> int:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    sauve = ROOT / "data" / ".backup" / stamp
    sauve.mkdir(parents=True, exist_ok=True)
    for chemin in (FOUNDATIONS, REGISTRE, LORE, MONDE):
        shutil.copy2(chemin, sauve / chemin.name)

    texte = FOUNDATIONS.read_text(encoding="utf-8")
    if "### Les fondations et les guerres" in texte:
        print("manuscrit : bloc déjà présent")
    else:
        lignes = texte.splitlines()
        ancre = max(i for i, l in enumerate(lignes) if "À DÉCIDER" in l and "an 0" in l)
        lignes.insert(ancre + 1, BLOC)
        FOUNDATIONS.write_text("\n".join(lignes), encoding="utf-8")
        print(f"manuscrit : bloc « Les fondations et les guerres » inséré en {ancre + 1}")

    registre = json.loads(REGISTRE.read_text(encoding="utf-8"))
    ajoutees = 0
    for dec in DECISIONS:
        if any(d["id"] == dec["id"] for d in registre["decisions"]):
            continue
        registre["decisions"].append({
            "id": dec["id"], "revision": 1, "statut": "canon", "sujet": dec["sujet"],
            "relation": dec["relation"], "objet": dec["objet"], "source": "00-foundations.md",
            "extrait": dec["extrait"], "message": None,
            "date_saisie": dt.date.today().isoformat(), "epoque": None, "simulation": "non évaluée",
        })
        ajoutees += 1
    REGISTRE.write_text(json.dumps(registre, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"registre : {ajoutees} décision(s) — {len(registre['decisions'])} au total")

    lore = json.loads(LORE.read_text(encoding="utf-8"))
    by_id = {x["id"]: x for x in lore}
    for rid in ("chronologie", "cosmogonie", "les-huit-prophètes"):
        corps = by_id[rid]["body"]
        if E_AETHELAR in corps:
            continue
        by_id[rid]["body"] = corps.rstrip() + "\n\n" + E_ARTS + " " + E_AETHELAR + " " + E_PREMIERES + "\n"
    LORE.write_text(json.dumps(lore, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("lore.json : datation reportée dans chronologie, cosmogonie et les prophètes")

    monde = MONDE.read_text(encoding="utf-8")
    if E_AETHELAR not in monde:
        MONDE.write_text(monde.rstrip() + "\n\n" + E_ARTS + " " + E_AETHELAR + " " + E_PREMIERES + "\n", encoding="utf-8")
        print("01-monde.md : datation ajoutée")

    print(f"sauvegarde : {sauve.relative_to(ROOT)}")
    print("point ouvert consigné : an 0 des vainqueurs contre fin de guerre en −105")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
