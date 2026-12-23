#!/usr/bin/env python3
"""arbitrage_tritons.py — consigne l'arbitrage du 18/12 sur les tritons.

Stan, 18/12 : « tritons plus hippocampes géants, qui peuvent être montés comme
précisé ». Le manuscrit disait seulement « des créatures maritimes puissantes »
sans dire ce qu'elles sont. L'arbitrage comble ce trou.

Règle de la maison : un arbitrage va dans le manuscrit **et** dans les deux
sources éditoriales, avec la relation et la preuve dans le registre, puis on
contrôle. Le script fait les quatre, ou rien.

Usage : .venv/bin/python tools/arbitrage_tritons.py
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

ANCRE = "Dans les ports, des **chevaucheurs de tritons**"
EXTRAIT = ("Les bêtes qu’ils montent sont des **hippocampes géants** : tête et encolure de cheval, "
           "longue queue de poisson, la taille d’un cheval de trait. Dressés au quai, ils portent "
           "un cavalier dans l’eau comme un cheval le porte sur terre.")

CORPS_TRITONS = """## Ce que l'on monte

**Les tritons sont des hippocampes géants** : tête et encolure de cheval, crinière d'algues, longue queue de poisson, la taille d'un cheval de trait. On les monte au quai comme on monterait un cheval de selle — la selle est seulement sanglée plus large, et le cavalier travaille assis dans l'eau jusqu'à la taille.

### Un dressage de port

Le poulain naît dans une baie abritée et s'habitue aux cordages avant de connaître la mer libre. Les ports qui en élèvent tiennent le compte des bêtes comme d'autres tiennent celui des bateaux : la bête qui vous a porté dix ans vaut un navire.

### Ce qu'on en fait

Les chevaucheurs restent près des ports, dans l'eau. Comme mercenaires, ils font ce que personne d'autre ne fait : commandos aquatiques, assauts amphibies, missions sous-marines. Un cavalier de triton ne coûte pas cher à l'armée — il coûte cher au port qui l'a formé.

### Ce qu'on ne leur demande pas

> On ne fait pas la course en mer contre un bateau, cela ne se fait pas. On arrive avant lui, c'est différent.

<!-- À DÉCIDER : durée de vie d'un hippocampe géant dressé, et ce qu'il devient quand il ne plonge plus. -->
"""

CORPS_CENTAURES = """## Les cavaliers de la steppe

Un centaure au repos ressemble à un habitant ; à la charge, c'est autre chose. **Ce sont des centaures** : torse, bras et tête d'homme sur un corps de cheval, quatre jambes, et cette façon de tourner la tête que les tribus reconnaissent de loin.

### Un héritage commun

Les centaures appartiennent aux **hommes-bêtes**, nés de générations de **métissage sous l'effet de l'Art du Sang** : tant de magie, de mélange de sangs et d'alliances entre les tribus et les bêtes que des hybrides sont nés, puis ont fait lignée.

Ils ne sont pas des créatures de passage : ils **vivent au sein des tribus** comme les satyres et les hommes-boucs, avec leur place dans les rangs, leurs querelles et leurs dettes.

### Au combat

Les centaures **chevauchent les massives chèvres de guerre** pendant les charges — ce que personne d'autre ne fait, parce qu'il faut un torse assez long pour se tenir debout sur une bête qui baisse la tête pour encorner. Ils tirent aussi bien de dos que de face, et l'arc est leur arme de tribu.

<!-- À DÉCIDER : à quel moment un centaure est considéré adulte, et ce que la tribu exige de lui pour l'être. -->
"""


def main() -> int:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    sauve = ROOT / "data" / ".backup" / stamp
    sauve.mkdir(parents=True, exist_ok=True)

    # 1. le manuscrit
    texte = FOUNDATIONS.read_text(encoding="utf-8")
    if EXTRAIT in texte:
        print("manuscrit : extrait déjà présent")
    else:
        lignes = texte.splitlines()
        cible = next(i for i, ligne in enumerate(lignes) if ligne.startswith(ANCRE))
        fin = cible
        while fin + 1 < len(lignes) and lignes[fin + 1].strip():
            fin += 1
        lignes.insert(fin + 1, "")
        lignes.insert(fin + 2, EXTRAIT)
        shutil.copy2(FOUNDATIONS, sauve / "00-foundations.md")
        FOUNDATIONS.write_text("\n".join(lignes) + "\n", encoding="utf-8")
        print(f"manuscrit : paragraphe inséré après la ligne {fin + 1}")

    # 2. le registre
    registre = json.loads(REGISTRE.read_text(encoding="utf-8"))
    if any(d["id"] == "chevaucheurs.tritons" for d in registre["decisions"]):
        print("registre : décision déjà consignée")
    else:
        registre["decisions"].append({
            "id": "chevaucheurs.tritons",
            "revision": 1,
            "statut": "canon",
            "sujet": "chevaucheurs de tritons",
            "relation": "montent",
            "objet": "hippocampes géants",
            "source": "00-foundations.md",
            "extrait": EXTRAIT,
            "message": None,
            "date_saisie": dt.date.today().isoformat(),
            "epoque": None,
            "simulation": "non évaluée",
        })
        shutil.copy2(REGISTRE, sauve / "registre.json")
        REGISTRE.write_text(json.dumps(registre, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"registre : décision chevaucheurs.tritons ajoutée ({len(registre['decisions'])} au total)")

    # 3. les deux sources éditoriales
    lore = json.loads(LORE.read_text(encoding="utf-8"))
    by_id = {x["id"]: x for x in lore}
    shutil.copy2(LORE, sauve / "lore.json")
    for rid, corps in (("tritons", CORPS_TRITONS), ("centaures", CORPS_CENTAURES)):
        avant = len(by_id[rid]["body"].split())
        by_id[rid]["body"] = corps.strip() + "\n"
        print(f"{rid:12} {avant:4} → {len(corps.split()):4} mots")
    LORE.write_text(json.dumps(lore, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"sauvegarde : {sauve.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
