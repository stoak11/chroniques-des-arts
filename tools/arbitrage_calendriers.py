#!/usr/bin/env python3
"""arbitrage_calendriers.py — consigne les trois calendriers du monde (18/12).

Stan, 18/12 : « l'an 0 c'est la fin des premières guerres tisserandes. Auparavant
(ancien calendrier toujours de vigueur) c'est la chute supposée de Symphonie, le
fameux −6000 avant la trilogie. Et les lumineux c'est la fondation de leur
capitale par le prophète. »

Trois origines, donc. Le script les écrit au manuscrit, au registre et dans les
deux sources éditoriales, comme la règle l'exige. Il **ne tranche pas** le point
resté ouvert — ce que devient l'an 0 du calendrier courant à l'époque de la
trilogie — et le laisse en `À DÉCIDER` au lieu de l'inventer.

Usage : .venv/bin/python tools/arbitrage_calendriers.py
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

TITRE = "### Les calendriers"
E_PREMIERES = "**L’an 0 marque la fin des Premières Guerres Tisserrandes.**"
E_ANCIEN = ("**Le calendrier ancien**, toujours en vigueur, compte depuis la **chute supposée de Symphonie** — "
            "six mille ans avant la trilogie.")
E_LUMINEUX = "**Le calendrier lumineux** compte depuis la **fondation de leur capitale par leur prophète**."
A_DECIDER = ("<!-- À DÉCIDER : ce que vaut l’an 0 du calendrier courant à l’époque de la trilogie. "
             "Les Secondes Guerres Tisserrandes se situent-elles après l’an 0, et à quelle distance ? "
             "Le relevé de l’atlas s’arrête aujourd’hui sur l’an 0 comme s’il était la fin des Secondes. -->")

BLOC = "\n".join(["", TITRE, "", E_PREMIERES, E_ANCIEN, E_LUMINEUX, "", A_DECIDER, ""])

DECISIONS = [
    {
        "id": "calendriers.an-zero",
        "sujet": "an 0",
        "relation": "marque",
        "objet": "fin des Premières Guerres Tisserrandes",
        "extrait": E_PREMIERES,
        "message": None,
    },
    {
        "id": "calendriers.ancien",
        "sujet": "calendrier ancien",
        "relation": "compte depuis",
        "objet": "chute supposée de Symphonie, six mille ans avant la trilogie",
        "extrait": E_ANCIEN,
        "message": None,
    },
    {
        "id": "calendriers.lumineux",
        "sujet": "calendrier lumineux",
        "relation": "compte depuis",
        "objet": "fondation de leur capitale par le prophète",
        "extrait": E_LUMINEUX,
        "message": None,
    },
]


def main() -> int:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    sauve = ROOT / "data" / ".backup" / stamp
    sauve.mkdir(parents=True, exist_ok=True)
    for chemin in (FOUNDATIONS, REGISTRE, LORE, MONDE):
        shutil.copy2(chemin, sauve / chemin.name)

    # 1. le manuscrit — le bloc s'ajoute à la suite de la chronologie générale
    texte = FOUNDATIONS.read_text(encoding="utf-8")
    if TITRE in texte:
        print("manuscrit : bloc déjà présent")
    else:
        lignes = texte.splitlines()
        cible = next(i for i, l in enumerate(lignes) if l.startswith("## IVter. Chronologie"))
        fin = cible
        while fin + 1 < len(lignes) and not (lignes[fin + 1].startswith("## ") and fin + 1 != cible):
            fin += 1
        lignes.insert(fin + 1, BLOC)
        FOUNDATIONS.write_text("\n".join(lignes), encoding="utf-8")
        print(f"manuscrit : bloc « {TITRE} » inséré après la ligne {fin + 1}")

    # 2. le registre
    registre = json.loads(REGISTRE.read_text(encoding="utf-8"))
    ajoutees = 0
    for dec in DECISIONS:
        if any(d["id"] == dec["id"] for d in registre["decisions"]):
            continue
        registre["decisions"].append({
            "id": dec["id"],
            "revision": 1,
            "statut": "canon",
            "sujet": dec["sujet"],
            "relation": dec["relation"],
            "objet": dec["objet"],
            "source": "00-foundations.md",
            "extrait": dec["extrait"],
            "message": None,
            "date_saisie": dt.date.today().isoformat(),
            "epoque": None,
            "simulation": "non évaluée",
        })
        ajoutees += 1
    REGISTRE.write_text(json.dumps(registre, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"registre : {ajoutees} décision(s) ajoutée(s) — {len(registre['decisions'])} au total")

    # 3. les deux sources éditoriales
    lore = json.loads(LORE.read_text(encoding="utf-8"))
    chrono = next(x for x in lore if x["id"] == "chronologie")
    ancien = "Les dates sont approximatives. L’an 0 situe les Secondes Guerres Tisserrandes."
    neuf = (E_PREMIERES + " " + E_ANCIEN + " " + E_LUMINEUX
            + "\n\nLes dates de ce codex sont approximatives et suivent le relevé de l’atlas.")
    if ancien in chrono["body"]:
        chrono["body"] = chrono["body"].replace(ancien, neuf)
        print("lore.json : ligne de datation remplacée")
    else:
        print("lore.json : ligne de datation déjà remplacée")
    LORE.write_text(json.dumps(lore, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    monde = MONDE.read_text(encoding="utf-8")
    if E_PREMIERES in monde:
        print("01-monde.md : déjà présent")
    else:
        lignes = monde.splitlines()
        cible = next((i for i, l in enumerate(lignes) if "Secondes Guerres Tisserrandes" in l), 0)
        lignes.insert(cible + 1, "\n".join(["", E_PREMIERES, E_ANCIEN, E_LUMINEUX, ""]))
        MONDE.write_text("\n".join(lignes), encoding="utf-8")
        print(f"01-monde.md : bloc inséré après la ligne {cible + 1}")

    print(f"sauvegarde : {sauve.relative_to(ROOT)}")
    print("point laissé ouvert : l’an 0 du calendrier courant à l’époque de la trilogie")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
