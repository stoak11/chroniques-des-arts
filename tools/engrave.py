#!/usr/bin/env python3
"""engrave.py — ramène n'importe quelle image générée au style « gravure maison ».

Principe (et pourquoi c'est nécessaire) :
les modèles texte→image produisent des dégradés lisses, ce qui se lit immédiatement
comme « image IA ». Une vraie gravure ne code pas les valeurs par un gris continu
mais par la DENSITÉ DE TRAITS : plus la zone est sombre, plus les tailles sont
épaisses et serrées. Ce script refait ce geste :

  1. niveaux de gris + contraste normalisé ;
  2. tramage par traits (hachures à 45°) : pour chaque pixel, la densité d'encre
     voulue d = 1 - luminance est comparée à une rampe en dents de scie alignée
     sur la trame. On obtient des hachures dont l'épaisseur suit l'ombre ;
  3. seconde trame croisée à -45° dans les ombres profondes (hachures croisées) ;
  4. papier vieilli : on reprend la teinte/nuisance d'une planche de référence
     (press/) au lieu d'un blanc numérique ;
  5. marge + filet simple, comme une planche gravée de livre.

Tout est déterministe : même entrée + mêmes paramètres = même sortie.

Usage :
  python3 tools/engrave.py --in image.png --out planche.png [options]
  python3 tools/engrave.py --batch dossier/ --out-dir sortie/ [options]

Options :
  --width N        largeur cible en px (défaut 1800, ≈300 dpi sur 15 cm)
  --screen N       période de la trame en px (défaut 6 ; plus petit = plus fin)
  --cross N        seuil de densité au-delà duquel on croise la trame (défaut 0.62)
  --paper PATH     planche de référence pour le papier (défaut press/0.png)
  --margin N       marge en px autour de la vignette (défaut 48)
  --no-frame       ne pas dessiner le filet
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent


# ----------------------------------------------------------------- papier
def paper_field(size: tuple[int, int], sample: Path | None) -> tuple[np.ndarray, float]:
    """Renvoie un champ de papier (0-255) + la teinte moyenne, tiré d'une planche."""
    if sample and sample.exists():
        ref = Image.open(sample).convert("L")
        ref = ImageOps.fit(ref, size, method=Image.LANCZOS)
        arr = np.asarray(ref, dtype=np.float32)
        # on garde la texture (bruit local) et on aplatit l'image pour n'avoir
        # que le grain du papier, pas le dessin de la planche de référence
        low = np.asarray(ref.filter(ImageFilter.GaussianBlur(24)), dtype=np.float32)
        grain = arr - low
        mean = float(low.mean())
        field = mean + grain * 0.5
    else:
        mean = 236.0
        noise = np.random.default_rng(7).normal(0, 3.0, size=size)
        field = mean + noise
    return np.clip(field, 0, 255), mean


# ----------------------------------------------------------------- trames
def hatch_mask(shape: tuple[int, int], density: np.ndarray, period: int, angle: float,
               phase: float = 0.0) -> np.ndarray:
    """Vrai là où l'encre est posée : hachures dont l'épaisseur suit `density`."""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rad = math.radians(angle)
    # coordonnée le long de l'axe perpendiculaire aux traits
    coord = xx * math.sin(rad) + yy * math.cos(rad)
    ramp = ((coord / period) + phase) % 1.0  # dents de scie 0..1
    return density > ramp


def engrave_array(lum: np.ndarray, period: int, cross_threshold: float) -> np.ndarray:
    """lum : 0 = noir, 1 = blanc. Renvoie un masque booléen « encre »."""
    density = np.clip(1.0 - lum, 0.0, 1.0)
    ink = hatch_mask(lum.shape, density, period, 45.0)
    # ombres : on croise la trame pour densifier
    deep = np.clip((density - cross_threshold) / max(1e-6, 1.0 - cross_threshold), 0.0, 1.0)
    if deep.max() > 0:
        ink |= hatch_mask(lum.shape, deep, max(3, period - 1), -45.0, phase=0.5)
    return ink


def trim_frame(img: Image.Image, thresh: float = 0.45, ratio: float = 0.72,
               edge_pct: float = 0.02) -> Image.Image:
    """Retire la bordure de l'image générée : bord perdu + filet éventuel.

    Deux passes indépendantes par axe :
      1. un rognage de sécurité (`edge_pct` de chaque côté) élimine le demi-tour
         de pixel et les liserés que les modèles laissent sur les bords ;
      2. si une ligne très encrée est détectée près d'un bord (filet dessiné par
         le modèle), on coupe à l'intérieur de ce filet, axe par axe — un seul
         axe détecté suffit, on ne bloque plus sur les quatre.
    """
    arr = np.asarray(img, dtype=np.float32) / 255.0
    ink = arr < thresh
    h, w = ink.shape
    band = max(2, int(min(h, w) * 0.08))
    rows = ink.mean(axis=1)
    cols = ink.mean(axis=0)

    def first_long(profile: np.ndarray, span: int) -> int | None:
        for i, v in enumerate(profile[:span]):
            if v > ratio:
                return int(i)
        return None

    top = first_long(rows, band)
    bottom = first_long(rows[::-1], band)
    left = first_long(cols, band)
    right = first_long(cols[::-1], band)

    y0 = (top + 2) if top is not None else int(h * edge_pct)
    y1 = (h - bottom - 2) if bottom is not None else h - int(h * edge_pct)
    x0 = (left + 2) if left is not None else int(w * edge_pct)
    x1 = (w - right - 2) if right is not None else w - int(w * edge_pct)

    if x1 - x0 < w * 0.3 or y1 - y0 < h * 0.3:
        return img
    return img.crop((x0, y0, x1, y1))


# ----------------------------------------------------------------- formats
# Arithmétique d'impression (300 dpi), vérifiée : 1 pouce = 25,4 mm.
#   A5 = 148 × 210 mm  → 1748 × 2480 px
#   A4 = 210 × 297 mm  → 2480 × 3508 px
# + fond perdu (bleed) de 3 mm par côté quand l'image va à fond de page.
FORMATS = {
    "a5": (148.0, 210.0, 3.0),
    "a4": (210.0, 297.0, 3.0),
    "a5-paysage": (210.0, 148.0, 3.0),
    "carre": (150.0, 150.0, 0.0),
}
DPI = 300.0


def format_size(name: str) -> tuple[int, int]:
    """Dimensions exactes en pixels pour 300 dpi réels (fond perdu inclus)."""
    mm_w, mm_h, bleed = FORMATS[name]
    w = int(round((mm_w + 2 * bleed) / 25.4 * DPI))
    h = int(round((mm_h + 2 * bleed) / 25.4 * DPI))
    return w, h


def fit_to_format(plate: Image.Image, name: str, mode: str = "cover") -> Image.Image:
    """Recadre la planche au format d'impression, puis redimensionne en Lanczos.

    `cover` remplit le cadre (peut rogner légèrement les bords), `contain` garde
    toute l'image en la complétant de papier clair. On ne passe JAMAIS par un
    upscaler génératif : sur de la gravure, il transforme les hachures fines en
    bouillie grise (cf. docs/RECHERCHE-GENERATION-IMAGES.md).
    """
    target = format_size(name)
    if mode == "contain":
        canvas = Image.new("L", target, 238)
        ratio = min(target[0] / plate.width, target[1] / plate.height)
        resized = plate.resize((max(1, int(plate.width * ratio)), max(1, int(plate.height * ratio))),
                               Image.LANCZOS)
        canvas.paste(resized, ((target[0] - resized.width) // 2, (target[1] - resized.height) // 2))
        return canvas
    ratio = max(target[0] / plate.width, target[1] / plate.height)
    resized = plate.resize((max(1, int(plate.width * ratio)), max(1, int(plate.height * ratio))),
                           Image.LANCZOS)
    left = (resized.width - target[0]) // 2
    top = (resized.height - target[1]) // 2
    return resized.crop((left, top, left + target[0], top + target[1]))


# ----------------------------------------------------------------- pipeline
def engrave(
    src: Path,
    dst: Path,
    width: int = 1800,
    period: int = 6,
    cross_threshold: float = 0.62,
    paper: Path | None = None,
    margin: int = 48,
    frame: bool = True,
    print_format: str | None = None,
    fit: str = "cover",
) -> tuple[int, int]:
    img = Image.open(src).convert("L")
    img = trim_frame(img)
    ratio = width / img.width
    img = img.resize((width, max(1, int(img.height * ratio))), Image.LANCZOS)
    img = ImageOps.autocontrast(img, cutoff=(1, 1))
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=90, threshold=3))

    lum = np.asarray(img, dtype=np.float32) / 255.0
    ink = engrave_array(lum, period, cross_threshold)

    paper_img, _ = paper_field(img.size, paper)
    out = np.where(ink, paper_img * 0.16, paper_img).astype(np.uint8)
    plate = Image.fromarray(out, mode="L").convert("RGB")

    if print_format:
        plate = fit_to_format(plate, print_format, fit).convert("RGB")

    # vignette + marge + filet
    if margin or frame:
        canvas = Image.new("RGB", (plate.width + 2 * margin, plate.height + 2 * margin), (238, 232, 214))
        canvas.paste(plate, (margin, margin))
        if frame:
            d = ImageDraw.Draw(canvas)
            d.rectangle([margin - 7, margin - 7, canvas.width - margin + 6, canvas.height - margin + 6],
                        outline=(30, 26, 22), width=1)
    else:
        canvas = plate

    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst)
    return canvas.size


def main() -> int:
    ap = argparse.ArgumentParser(description="Style gravure maison (trames + papier).")
    ap.add_argument("--in", dest="src")
    ap.add_argument("--out", dest="dst")
    ap.add_argument("--batch", dest="batch")
    ap.add_argument("--out-dir", dest="out_dir")
    ap.add_argument("--width", type=int, default=1800)
    ap.add_argument("--screen", type=int, default=6)
    ap.add_argument("--cross", type=float, default=0.62)
    ap.add_argument("--paper", default=str(ROOT / "press" / "0.png"))
    ap.add_argument("--margin", type=int, default=48)
    ap.add_argument("--no-frame", action="store_true")
    ap.add_argument("--format", dest="print_format", choices=sorted(FORMATS),
                    help="dimensionne la planche aux pixels exacts d'un format d'impression 300 dpi")
    ap.add_argument("--fit", choices=["cover", "contain"], default="cover")
    args = ap.parse_args()

    paper = Path(args.paper)
    jobs: list[tuple[Path, Path]] = []
    if args.batch:
        out_dir = Path(args.out_dir or (Path(args.batch) / "engraved"))
        for src in sorted(Path(args.batch).glob("*.png")) + sorted(Path(args.batch).glob("*.jpg")):
            jobs.append((src, out_dir / f"{src.stem}.png"))
    elif args.src and args.dst:
        jobs.append((Path(args.src), Path(args.dst)))
    else:
        ap.error("il faut --in/--out ou --batch/--out-dir")

    for src, dst in jobs:
        size = engrave(src, dst, args.width, args.screen, args.cross, paper, args.margin,
                       not args.no_frame, args.print_format, args.fit)
        print(f"{src.name} → {dst}  {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
