#!/usr/bin/env python3
"""reancrer_evenements.py — applique la grille validée du 18/12 aux événements.

Grille arrêtée par Stan : an 0 = fin des Premières Guerres Tisserrandes ; chute de
Symphonie en −5000, qui **ouvre** les longues Guerres de l'Éloquence ; Secondes
Guerres en l'an 100.

Ce que le relevé des 146 événements a montré, et ce que ce script corrige :

1. **La conquête ouverte venait avant l'infiltration.** Le bloc « royaume
   d'Isandre » (les Premières Guerres Tisserrandes) était daté de −2000, donc
   avant les millénaires de complot. Il passe au dernier siècle avant l'an 0 :
   −100, −50, 0.
2. **La chute de Symphonie était en double et mal placée** : la cité vivante
   (« les disciples affluent ») à −4998 et sa chute à −4100. La chute vient en
   **−5000** et ouvre les Guerres ; la cité vivante recule en −5010.
3. **Le bloc final était à l'an 0** (Ysée, la cloche muette, la chute d'Aethelar,
   les Secondes) alors que l'an 0 est la fin des Premières. Il se décale de
   **+100 ans** : l'entre-deux-guerres occupe l'an 0 → l'an 100, et les Secondes
   éclatent à l'an 100.

Aucun événement n'est perdu ni inventé : on ne fait que redater, et le script
vérifie la monotonie, le compte et l'étendue.

Usage : .venv/bin/python tools/reancrer_evenements.py [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENEMENTS = ROOT / "data" / "recit" / "evenements.json"

ERES = [
    (-6000, -5000, "Les Tribus"),
    (-5000, -4200, "Les longues Guerres de l’Éloquence"),
    (-4200, -101, "L’Âge antique et l’infiltration"),
    (-100, -1, "Les Premières Guerres Tisserrandes"),
    (0, 99, "L’Entre-Deux-Guerres"),
    (100, 10000, "Les Secondes Guerres Tisserrandes"),
]


def ere(annee: int) -> str:
    for debut, fin, nom in ERES:
        if debut <= annee <= fin:
            return nom
    return "—"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    ev = json.loads(EVENEMENTS.read_text(encoding="utf-8"))
    marqueur = ROOT / "data" / "recit" / ".reancrage.json"
    if marqueur.exists() and not args.dry_run:
        info = json.loads(marqueur.read_text(encoding="utf-8"))
        print(f"⛔ événements déjà réancrés le {info.get('date', '?')} — "
              "relancer ce script décalerait le bloc final de cent ans de trop.")
        print("   Les années se corrigent maintenant à la main dans data/recit/evenements.json.")
        return 2
    avant = [(e["ordre"], e["annee"], e["titre"]) for e in ev]

    for e in ev:
        # 1. la conquête ouverte passe après l'infiltration
        if e["annee"] in (-2000, -1999, -1998):
            e["annee"] = {-2000: -100, -1999: -50, -1998: -1}[e["annee"]]
        # 2. la chute de Symphonie vient en −5000, la cité vivante recule
        elif "chute de symphonie" in e["titre"].lower():
            e["annee"] = -5000
        elif e["titre"].strip().lower() == "symphonie":
            e["annee"] = -5010
            e["titre"] = "Symphonie, la cité des Arts"
        # 3. le bloc final (entre-deux-guerres et Secondes) se décale de cent ans
        elif -100 <= e["annee"] <= 0:
            e["annee"] = e["annee"] + 100

    for e in ev:
        e["ere"] = ere(e["annee"])
    ev.sort(key=lambda e: (e["annee"], e["ordre"]))
    for i, e in enumerate(ev):
        e["ordre"] = i
        e["cause"] = i - 1 if i else None

    annees = [e["annee"] for e in ev]
    problemes = []
    if len(ev) != 146:
        problemes.append(f"compte d’événements : {len(ev)} au lieu de 146")
    if annees != sorted(annees):
        problemes.append("les années ne sont plus croissantes")
    if max(annees) != 100:
        problemes.append(f"dernière année : {max(annees)} au lieu de 100")
    if min(annees) != -6000:
        problemes.append(f"première année : {min(annees)} au lieu de −6000")

    print("=== événements redatés ===")
    vus: set[str] = set()
    for ordre, annee, titre in avant:
        if titre in vus:
            continue
        vus.add(titre)
        nouveau = next((x["annee"] for x in ev if x["titre"] == titre), None)
        if nouveau is not None and nouveau != annee:
            print(f"  {annee:6} → {nouveau:5}   {titre[:58]}")

    print("\n=== ères après réancrage ===")
    for debut, fin, nom in ERES:
        n = sum(1 for e in ev if debut <= e["annee"] <= fin)
        print(f"  {nom:38} {debut:>6} → {fin:<6} {n:3} événements")

    if problemes:
        print("\n❌ " + "\n❌ ".join(problemes))
        return 1
    print("\n✅ 146 événements, −6000 → an 100, années croissantes")

    if args.dry_run:
        print("(dry-run : rien n'a été écrit)")
        return 0
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    sauve = ROOT / "data" / ".backup" / stamp
    sauve.mkdir(parents=True, exist_ok=True)
    shutil.copy2(EVENEMENTS, sauve / "evenements.json")
    EVENEMENTS.write_text(json.dumps(ev, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"sauvegarde : {sauve.relative_to(ROOT)}/evenements.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
