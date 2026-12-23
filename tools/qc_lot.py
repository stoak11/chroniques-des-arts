#!/usr/bin/env python3
"""qc_lot.py — contrôle qualité automatique d'un lot de planches.

Aucun contrôle automatique ne remplace l'œil sur une gravure : il réduit seulement
le nombre de planches à regarder. Ce script trie et alerte.

Ce qu'il vérifie :
  1. résolution réelle vs format d'impression visé (300 dpi) ;
  2. flou (variance du laplacien) et exposition (moyenne/écart-type de luminance) ;
  3. doublons et quasi-doublons (pHash DCT + distance de Hamming) ;
  4. dérive de style : histogramme d'orientation de gradient de chaque planche
     comparé au centroïde des planches de référence (`--refs`), cosinus.

Sorties : rapport texte, JSON exploitable, et planche-contact des planches à revoir.

Usage :
  python3 tools/qc_lot.py --dir planches/ --refs press/ --format a5
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

FORMATS = {
    "a5": (148.0, 210.0, 3.0),
    "a4": (210.0, 297.0, 3.0),
    "carre": (150.0, 150.0, 0.0),
}


def target_px(name: str) -> tuple[int, int]:
    mm_w, mm_h, bleed = FORMATS[name]
    return (int(round((mm_w + 2 * bleed) / 25.4 * 300)), int(round((mm_h + 2 * bleed) / 25.4 * 300)))


def load_gray(path: Path, size: int = 256) -> np.ndarray:
    img = Image.open(path).convert("L")
    ratio = size / max(img.size)
    img = img.resize((max(1, int(img.width * ratio)), max(1, int(img.height * ratio))), Image.LANCZOS)
    return np.asarray(img, dtype=np.float32) / 255.0


def lap_var(g: np.ndarray) -> float:
    k = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float32)
    h, w = g.shape
    out = np.zeros_like(g)
    for dy in range(3):
        for dx in range(3):
            out[1:-1, 1:-1] += k[dy, dx] * g[dy:h - 2 + dy, dx:w - 2 + dx]
    return float(out.var())


def phash(g: np.ndarray, n: int = 8) -> int:
    """pHash par DCT approchée : on garde les basses fréquences d'un bloc 32x32."""
    img = Image.fromarray((g * 255).astype(np.uint8)).resize((32, 32), Image.LANCZOS)
    a = np.asarray(img, dtype=np.float32)
    # DCT 2D réelle via transformée cosinus séparable (matrice DCT-II)
    m = np.arange(32)
    dct = np.cos(math.pi * (2 * m + 1) * m[:, None] / 64) * np.sqrt(2 / 32)
    dct[:, 0] = dct[:, 0] / math.sqrt(2)
    coef = dct.T @ a @ dct
    low = coef[:n, :n].flatten()[1:]  # on écarte la composante continue
    med = np.median(low)
    bits = (low > med).astype(np.uint8)
    out = 0
    for b in bits:
        out = (out << 1) | int(b)
    return out


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def orientation_hist(g: np.ndarray, bins: int = 12) -> np.ndarray:
    """Histogramme pondéré d'orientation de gradient : signature de style simple.

    Une gravure a une signature d'orientation très marquée (hachures alignées) :
    deux planches du même style ont des histogrammes proches, une image lisse et
    dégradée s'en écarte nettement. C'est un substitut léger à un embedding
    profond (DINOv2/CLIP), utilisable sans GPU.
    """
    gy, gx = np.gradient(g)
    mag = np.hypot(gx, gy)
    ang = (np.arctan2(gy, gx) + math.pi) % math.pi  # orientation, pas direction
    idx = np.clip((ang / math.pi * bins).astype(int), 0, bins - 1)
    hist = np.bincount(idx.ravel(), weights=mag.ravel(), minlength=bins)
    norm = np.linalg.norm(hist)
    return hist / norm if norm else hist


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return float(a @ b / (na * nb)) if na and nb else 0.0


def main() -> int:
    ap = argparse.ArgumentParser(description="QC d'un lot de planches gravure.")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--refs", default="press")
    ap.add_argument("--format", default="a5", choices=sorted(FORMATS))
    ap.add_argument("--dup-distance", type=int, default=6)
    ap.add_argument("--min-style", type=float, default=0.80)
    ap.add_argument("--out", default="data/illustration/qc")
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    tw, th = target_px(args.format)
    files = sorted([p for p in Path(args.dir).glob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}])
    refs = sorted([p for p in Path(args.refs).glob("*.png")])[:60]

    ref_hists = [orientation_hist(load_gray(p)) for p in refs]
    centroid = np.mean(ref_hists, axis=0) if ref_hists else None
    if centroid is not None:
        centroid = centroid / (np.linalg.norm(centroid) or 1)

    rows, hashes, alerts = [], [], []
    for f in files:
        im = Image.open(f)
        g = load_gray(f)
        with Image.open(f) as probe:
            w, h = probe.size
        entry = {
            "fichier": f.name,
            "px": f"{w}x{h}",
            "assez_grand": w >= tw * 0.95 and h >= th * 0.95,
            "flou": round(lap_var(g), 5),
            "luminance": round(float(g.mean()), 3),
            "contraste": round(float(g.std()), 3),
            "style": None,
            "doublon_de": None,
        }
        ph = phash(g)
        for other_name, other_hash in hashes:
            if hamming(ph, other_hash) <= args.dup_distance:
                entry["doublon_de"] = other_name
                break
        hashes.append((f.name, ph))
        if centroid is not None:
            entry["style"] = round(cosine(orientation_hist(g), centroid), 3)

        problems = []
        if not entry["assez_grand"]:
            problems.append(f"résolution insuffisante pour {args.format.upper()} 300 dpi ({tw}x{th} attendu)")
        if entry["flou"] < 0.0008:
            problems.append("flou / peu de trait")
        if entry["luminance"] > 0.93:
            problems.append("planche lavée (trop claire)")
        if entry["luminance"] < 0.12:
            problems.append("planche bouchée (trop sombre)")
        if entry["doublon_de"]:
            problems.append(f"quasi-doublon de {entry['doublon_de']}")
        if entry["style"] is not None and entry["style"] < args.min_style:
            problems.append(f"dérive de style (cosinus {entry['style']} < {args.min_style})")
        entry["problemes"] = problems
        if problems:
            alerts.append(entry)
        rows.append(entry)

    (out_dir / "qc.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"lot : {len(rows)} planches · format visé : {args.format.upper()} 300 dpi ({tw}x{th})")
    print(f"références de style : {len(ref_hists)}")
    print(f"à revoir : {len(alerts)}")
    for e in alerts:
        print(f"  - {e['fichier']}: " + " ; ".join(e["problemes"]))
    if centroid is not None:
        styles = [r["style"] for r in rows if r["style"] is not None]
        if styles:
            print(f"cosinus de style : min {min(styles)} · moy {sum(styles)/len(styles):.3f} · max {max(styles)}")

    # planche-contact des planches à revoir
    if alerts:
        cols, tw_, th_ = 4, 200, 260
        rows_n = (len(alerts) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw_, rows_n * th_), (255, 255, 255))
        d = ImageDraw.Draw(sheet)
        for i, e in enumerate(alerts):
            im = Image.open(out_dir.parent.parent / "data" / "illustration" / "dataset" / e["fichier"]) \
                if (out_dir.parent.parent / "data" / "illustration" / "dataset" / e["fichier"]).exists() \
                else Image.open(Path(args.dir) / e["fichier"])
            im = im.convert("L").resize((tw_, th_ - 16), Image.LANCZOS)
            x, y = (i % cols) * tw_, (i // cols) * th_
            sheet.paste(im.convert("RGB"), (x, y))
            d.text((x + 4, y + th_ - 14), e["fichier"][:28], fill=(0, 0, 0))
        sheet.save(out_dir / "a-revoir.png")
        print(f"planche-contact des rejets : {out_dir / 'a-revoir.png'}")
    return 1 if alerts else 0


if __name__ == "__main__":
    raise SystemExit(main())
