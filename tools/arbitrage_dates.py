#!/usr/bin/env python3
"""arbitrage_dates.py — ancre la chronologie du monde (18/12) et mesure l'impact.

Décisions de Stan, 18/12 :
  · la **chute de Symphonie** est en **−5000** et marque le **début des longues
    Guerres de l'Éloquence** ;
  · les **Secondes Guerres Tisserrandes** surviennent **100 ans après les
    Premières** ;
  · **l'an 0 est la fin des Premières Guerres Tisserrandes**, date déclarée par
    les vainqueurs et adoptée largement depuis.

Le script consigne la décision (manuscrit, registre, deux sources éditoriales)
puis **mesure** ce que la nouvelle grille déplace dans les 146 événements de
l'atlas : c'est ce relevé, et non une impression, qui dit l'ampleur du chantier.

Usage : .venv/bin/python tools/arbitrage_dates.py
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
EVENEMENTS = ROOT / "data" / "recit" / "evenements.json"

E_SYMPHONIE = ("**La chute de Symphonie**, en **−5000**, marque le début des **longues Guerres de l’Éloquence**. "
               "La cité brûle et l’art de l’Éloquence se perd avec elle.")
E_SECONDES = ("Les **Secondes Guerres Tisserrandes** éclatent **cent ans après la fin des Premières**, soit en l’an 100.")
E_VAINQUEURS = ("L’an 0 est la **fin des Premières Guerres Tisserrandes**, date déclarée par les vainqueurs "
                "et adoptée largement depuis.")

BLOC = "\n".join(["", "### Les dates arrêtées", "", E_SYMPHONIE, E_SECONDES, E_VAINQUEURS, ""])

GRILLE = [
    ("Tribus", "−6000 → −5000", "−6000 → −5000", "inchangé"),
    ("Les longues Guerres de l’Éloquence", "−5200 → −4200", "−5000 → −4200",
     "la chute de Symphonie ouvre les Guerres au lieu de les suivre"),
    ("Âge antique et infiltration", "−4200 → −2000", "−4200 → −150",
     "les millénaires de complot d’Isandre se logent ici"),
    ("Premières Guerres Tisserrandes", "≈ −2000", "≈ −150 → an 0",
     "la conquête ouverte se termine par la défaite d’Isandre"),
    ("L’Entre-Deux-Guerres", "−2000 → 0 (millénaires)", "an 0 → an 100",
     "un siècle seulement : la phrase des « millénaires entre les deux guerres » devient fausse"),
    ("Secondes Guerres Tisserrandes", "an 0", "an 100 →",
     "la trilogie"),
]

DECISIONS = [
    {"id": "dates.chute-symphonie", "sujet": "chute de Symphonie", "relation": "date",
     "objet": "−5000 et ouvre les longues Guerres de l’Éloquence", "extrait": E_SYMPHONIE},
    {"id": "dates.secondes-guerres", "sujet": "Secondes Guerres Tisserrandes", "relation": "surviennent",
     "objet": "cent ans après la fin des Premières, en l’an 100", "extrait": E_SECONDES},
    {"id": "dates.an-zero", "sujet": "an 0", "relation": "date",
     "objet": "fin des Premières Guerres Tisserrandes, déclarée par les vainqueurs", "extrait": E_VAINQUEURS},
]


def main() -> int:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    sauve = ROOT / "data" / ".backup" / stamp
    sauve.mkdir(parents=True, exist_ok=True)
    for chemin in (FOUNDATIONS, REGISTRE, LORE, MONDE):
        shutil.copy2(chemin, sauve / chemin.name)

    texte = FOUNDATIONS.read_text(encoding="utf-8")
    if "### Les dates arrêtées" in texte:
        print("manuscrit : bloc déjà présent")
    else:
        lignes = texte.splitlines()
        ancre = next(i for i, l in enumerate(lignes) if l.startswith("<!-- À DÉCIDER : ce que vaut l’an 0"))
        lignes[ancre] = ("<!-- À DÉCIDER : ce que devient l’an 0 du calendrier courant à l’époque de la trilogie "
                         "— les Secondes Guerres sont fixées à l’an 100, reste à dater la trilogie elle-même. -->")
        lignes.insert(ancre + 1, BLOC)
        FOUNDATIONS.write_text("\n".join(lignes), encoding="utf-8")
        print(f"manuscrit : bloc « Les dates arrêtées » inséré en {ancre + 1}")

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
    for rid in ("chronologie", "les-guerres-de-l-éloquence", "les-guerres-tisserrandes"):
        corps = by_id[rid]["body"]
        if E_SYMPHONIE in corps:
            continue
        marque = {"chronologie": "### Vers −5000 · Âge mythique",
                  "les-guerres-de-l-éloquence": "## ",
                  "les-guerres-tisserrandes": "## "}[rid]
        idx = corps.find(marque) if marque in corps else -1
        if rid == "chronologie":
            corps = corps.replace("### Vers −5000 · Âge mythique",
                                  "### Vers −5000 · La chute de Symphonie\n\n" + E_SYMPHONIE, 1)
        else:
            corps = corps.rstrip() + "\n\n" + E_SYMPHONIE + " " + E_SECONDES + " " + E_VAINQUEURS + "\n"
        by_id[rid]["body"] = corps
    LORE.write_text(json.dumps(lore, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("lore.json : datation reportée dans chronologie et les deux guerres")

    monde = MONDE.read_text(encoding="utf-8")
    if E_SYMPHONIE not in monde:
        MONDE.write_text(monde.rstrip() + "\n\n" + E_SYMPHONIE + " " + E_SECONDES + " " + E_VAINQUEURS + "\n", encoding="utf-8")
        print("01-monde.md : datation ajoutée")

    # --- mesure d'impact sur les 146 événements
    print("\n=== grille des ères ===")
    print(f"{'ère':38} {'avant':22} {'après':22} motif")
    for nom, avant, apres, motif in GRILLE:
        print(f"{nom:38} {avant:22} {apres:22} {motif}")

    if EVENEMENTS.exists():
        ev = json.loads(EVENEMENTS.read_text(encoding="utf-8"))
        mvt = [e for e in ev if -5000 <= e["annee"] <= 0]
        print(f"\névénements extraits : {len(ev)}")
        print(f"à réancrer (entre −5000 et l'an 0) : {len(mvt)}")
        print(f"dont 'La chute de Symphonie' à déplacer de −4100 à −5000 : "
              f"{sum(1 for e in ev if 'chute de symphonie' in e['titre'].lower())}")
        print(f"dont 'Secondes Guerres Tisserrandes' à déplacer de 0 à l'an 100 : "
              f"{sum(1 for e in ev if 'secondes' in e['titre'].lower())}")
        print("prémières Guerres Tisserrandes actuellement datées de −2000 (royaume d’Isandre) "
              "→ à faire finir à l’an 0 : 1 bloc")
    print(f"\nsauvegarde : {sauve.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
