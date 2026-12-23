#!/usr/bin/env python3
"""lier_pages_ecrites_main.py — met les liens des pages écrites à la main sur les
vraies adresses du codex.

`index.html` et `carte.html` ont été écrits à la main à une époque où chaque
entrée du monde s'appelait `folio-N.html`. Ces adresses existent toujours (elles
renvoient vers la nouvelle), mais un lien qui passe par une redirection pour
arriver sur la page voisine, soixante fois, c'est ce qui donnait au site son air
bricolé. Ici, on remplace le lien par l'adresse définitive — et **seulement si
la cible existe**, jamais à l'aveugle.

Usage : .venv/bin/python tools/lier_pages_ecrites_main.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIKI = ROOT / "wiki"
CIBLES = ["index.html", "carte.html", "carnets.html"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    pages = json.loads((ROOT / "data" / "pages.json").read_text(encoding="utf-8"))
    alias = {p["alias"]: p["url"] for p in pages if p.get("alias")}
    total = 0
    for nom in CIBLES:
        chemin = WIKI / nom
        if not chemin.exists():
            print(f"  ! {nom} absent")
            continue
        texte = chemin.read_text(encoding="utf-8")
        avant = texte
        remplacés = 0
        for folio, url in alias.items():
            if f'"{folio}"' not in texte:
                continue
            if not (WIKI / url).exists() and not (ROOT / "wiki-v2" / url).exists():
                print(f"  ! cible absente, lien laissé : {url}")
                continue
            texte = texte.replace(f'"{folio}"', f'"{url}"')
            remplacés += 1
        for vieux, neuf in (("Les neuf classes", "Les huit classes"),
                            ("Les huit prophètes", "Les sept prophètes")):
            remplacés += texte.count(vieux)
            texte = texte.replace(vieux, neuf)
        if texte != avant:
            total += remplacés
            if not args.dry_run:
                chemin.write_text(texte, encoding="utf-8")
            print(f"  {nom:<16} {remplacés} lien(s)/libellé(s) mis à jour")
        else:
            print(f"  {nom:<16} déjà à jour")
    print(f"{total} remplacement(s)" + (" (dry-run)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
