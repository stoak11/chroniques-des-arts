#!/usr/bin/env python3
"""shot.py — rend une page HTML en PNG pour l'inspecter à l'œil.

Pourquoi : le navigateur autonome refuse les fichiers locaux (`file://` bloqué), donc
on ne pouvait pas *regarder* les pages produites — ce qui a laissé passer un plan
schématique et une police substituée. WeasyPrint (moteur d'impression, sans JS) rend le
HTML+CSS en PDF, puis on rastérise la première page en PNG.

Limite assumée : pas de JavaScript, et le support CSS est celui d'un moteur d'impression,
pas d'un navigateur. Pour vérifier une mise en page éditoriale ou une typographie, c'est
suffisant et c'est déterministe.

Usage :
  python3 tools/shot.py <fichier.html> <sortie.png> [--largeur 1400] [--page 1]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pypdfium2 as pdfium
from weasyprint import HTML, CSS


def rogner_bas(image):
    """Retire la partie basse sans contenu.

    Pourquoi : la capture se fait sur une page de 12 000 px de haut (assez pour tenir une
    longue page en un seul morceau). Une page courte laisse donc un grand vide en bas, qu'on
    a déjà pris pour un défaut de mise en page. Ce vide est celui de l'outil, pas de la page.

    Détection : on mesure, ligne par ligne, l'écart-type des niveaux de gris dans la colonne
    de contenu (à droite de la barre latérale). Une ligne de texte ou d'image a un écart-type
    élevé, un fond vide non. Comparer deux lignes entre elles ne marche pas : le fond porte un
    dégradé très lent, donc deux lignes voisines diffèrent d'un cran et ne sont jamais égales.
    """
    import numpy as np

    if image.mode != "L":
        gris = image.convert("L")
    else:
        gris = image
    larg, haut = gris.size
    colonne = np.asarray(gris)[:, int(larg * 0.34):]
    ecarts = colonne.std(axis=1)
    seuil = 12.0
    lignes_pauvres = ecarts < seuil
    # dernière ligne réellement porteuse de contenu, à la fin d'un bloc pauvre d'au moins 200 px
    borne = haut
    i = haut - 1
    while i > 10 and lignes_pauvres[i]:
        i -= 1
    if haut - i > 200:
        borne = min(haut, i + 80)
    return image.crop((0, 0, larg, borne)) if borne < haut else image


def render(src: Path, dst: Path, width_px: int, page: int, echelle: float = 2.5,
           rogner: bool = True) -> tuple[int, int]:
    """Rend `src` en PNG. `width_px` fixe la largeur CSS de la fenêtre, `echelle` la
    résolution de rastérisation (2,5 ≈ 240 dpi, assez pour juger une typographie)."""
    page_css = CSS(string=f"@page {{ size: {width_px}px 12000px; margin: 0 }}")
    pdf_bytes = HTML(filename=str(src)).write_pdf(stylesheets=[page_css])
    pdf = pdfium.PdfDocument(pdf_bytes)
    index = max(0, min(page - 1, len(pdf) - 1))
    bitmap = pdf[index].render(scale=echelle)
    image = bitmap.to_pil()
    if rogner:
        image = rogner_bas(image)
    dst.parent.mkdir(parents=True, exist_ok=True)
    image.save(dst)
    return image.size


def main() -> int:
    ap = argparse.ArgumentParser(description="Capture PNG d'une page HTML locale.")
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--largeur", type=int, default=1400)
    ap.add_argument("--page", type=int, default=1)
    ap.add_argument("--sans-rogner", action="store_true",
                    help="garder le bas vide (utile pour mesurer la hauteur réelle du contenu)")
    args = ap.parse_args()
    size = render(Path(args.src).resolve(), Path(args.dst), args.largeur, args.page,
                  rogner=not args.sans_rogner)
    print(f"{args.src} → {args.dst}  {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
