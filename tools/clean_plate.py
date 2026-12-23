#!/usr/bin/env python3
"""clean_plate.py — retire la signature parasite que le modèle ajoute en bas à droite.

Constat (16/12/2026) : le LoRA produit de vraies gravures, mais glisse dans l'angle inférieur
droit une fausse signature en pseudo-caractères. Sur une planche de livre, c'est disqualifiant.

Méthode, volontairement simple et déterministe :
  - on regarde la boîte de l'angle inférieur droit (6 % de hauteur, 30 % de largeur) ;
  - si cette boîte est très majoritairement du papier clair (> 70 % de pixels clairs), on
    considère qu'elle ne contient qu'un marquage parasite et on la remplace par un miroir
    vertical de la bande située juste au-dessus (le grain du papier est continu, on ne voit
    rien) ;
  - sinon, on ne touche à RIEN et on le signale : mieux vaut une signature visible qu'un
    morceau de gravure effacé.

Usage : python3 tools/clean_plate.py --dir edition/rpg/planches [--dry-run]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def clean(path: Path, dry_run: bool = False, h_pct: float = 0.06, w_pct: float = 0.30,
          light_threshold: int = 165, paper_ratio: float = 0.70) -> str:
    im = Image.open(path).convert("L")
    w, h = im.size
    x0, y0 = int(w * (1 - w_pct)), int(h * (1 - h_pct))
    box = np.asarray(im.crop((x0, y0, w, h)), dtype=np.uint8)
    light = float((box > light_threshold).mean())
    if light < paper_ratio:
        return f"{path.name} : zone chargée ({light:.0%} de papier) — laissée intacte, à vérifier à l'œil"
    if dry_run:
        return f"{path.name} : signature détectée ({light:.0%} de papier) — serait effacée"
    above = np.asarray(im.crop((x0, y0 - (h - y0), w, y0)), dtype=np.uint8)
    im.paste(Image.fromarray(above[::-1, :]), (x0, y0))
    im.convert("RGB").save(path)
    return f"{path.name} : signature effacée ({light:.0%} de papier dans l'angle)"


def crop_corner(path: Path, h_pct: float = 0.030, w_pct: float = 0.015) -> str:
    """Rogne franchement le coin inférieur droit : méthode sans faux positif.

    L'heuristique de densité ne marche pas quand la signature tombe sur une zone sombre
    (un rocher, un sol gravé) : elle refuse d'agir et la signature reste. On offre donc une
    seconde passe, brutale et sûre : retirer 3 % de hauteur en bas et 1,5 % de largeur à
    droite — l'angle d'une planche gravée n'est jamais porteur d'information.
    """
    im = Image.open(path).convert("L")
    w, h = im.size
    im.crop((0, 0, w - int(w * w_pct), h - int(h * h_pct))).convert("RGB").save(path)
    return f"{path.name} : coin rogné ({w}×{h} → {w - int(w * w_pct)}×{h - int(h * h_pct)})"


def main() -> int:
    ap = argparse.ArgumentParser(description="Nettoyage des signatures parasites.")
    ap.add_argument("--dir", default=str(ROOT / "edition/rpg/planches"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--crop", action="store_true",
                    help="rogne le coin inférieur droit au lieu de tester la densité")
    args = ap.parse_args()
    files = sorted(Path(args.dir).glob("*.png"))
    cleaned = 0
    for f in files:
        msg = crop_corner(f) if args.crop else clean(f, args.dry_run)
        print(" -", msg)
        if "effacée" in msg or "rogné" in msg:
            cleaned += 1
    print(f"\n{cleaned}/{len(files)} planche(s) nettoyée(s)" + (" (à blanc)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
