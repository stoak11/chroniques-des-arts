"""gravure.py - socle SVG « gravure XVIIe » : papier, cadre, hachures, libelles.

Tout est deterministe (seed) et sans dependance hors shapely + stdlib.
Unites : millimetres (viewBox 0 0 210 297 = A4 portrait).
"""
from __future__ import annotations

import math
import random
from typing import Callable
from shapely.geometry import (LineString, MultiLineString, MultiPolygon, Point,
                              Polygon, box)
from shapely.affinity import rotate as sh_rotate, translate as sh_translate, scale as sh_scale
from shapely.ops import unary_union

INK = "#1b1a15"          # noir de taille
PAPER = "#f2e8d2"        # papier verge
MID = "#6d6350"          # second ton (reserve aux traits secondaires)
FAINT = "#a89a7e"

SERIF = "'IM FELL English','EB Garamond',Georgia,serif"
SERIF_SC = "'IM FELL English SC','EB Garamond',Georgia,serif"
ITAL = "'IM FELL English','EB Garamond',Georgia,serif"


# ---------------------------------------------------------------- utilitaires
def f(x: float, nd: int = 2) -> str:
    s = f"{x:.{nd}f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def path_d(geom, nd: int = 2) -> str:
    """shapely geometry -> attribut d (polygones, lignes, multi)."""
    def ring(coords, close=True):
        pts = [(f(x, nd), f(y, nd)) for x, y in coords]
        if close and pts[0] != pts[-1]:
            pts.append(pts[0])
        return "M" + " L".join(f"{a} {b}" for a, b in pts) + (" Z" if close else "")

    if geom.is_empty:
        return ""
    if isinstance(geom, Polygon):
        d = [ring(geom.exterior.coords)]
        for hole in geom.interiors:
            d.append(ring(hole.coords))
        return " ".join(d)
    if isinstance(geom, MultiPolygon):
        return " ".join(path_d(g, nd) for g in geom.geoms)
    if isinstance(geom, LineString):
        return ring(geom.coords, close=False)
    if isinstance(geom, MultiLineString):
        return " ".join(path_d(g, nd) for g in geom.geoms)
    return ""


def jitter_line(line: LineString, amp: float, rnd: random.Random, step: float = 1.4) -> LineString:
    """Casse la rectitude d'un trace (burin) : bruit bake dans la geometrie.

    Bake plutot que filtre SVG : le PDF reste 100% vectoriel.
    """
    coords = list(line.coords)
    out = []
    for i, (x, y) in enumerate(coords):
        out.append((x + rnd.uniform(-amp, amp), y + rnd.uniform(-amp, amp)))
        if i + 1 < len(coords):
            x2, y2 = coords[i + 1]
            seg = math.hypot(x2 - x, y2 - y)
            k = int(seg // step)
            for j in range(1, k):
                t = j / k
                out.append((x + (x2 - x) * t + rnd.uniform(-amp, amp),
                            y + (y2 - y) * t + rnd.uniform(-amp, amp)))
    return LineString(out)


def hatch(poly, spacing: float, angle: float, rnd: random.Random | None = None,
          dash: float = 0.0, width: float = 0.11, amp: float = 0.0,
          tone: str = INK):
    """Hachures rectilignes d'un polygone, en coordonnees papier.

    dash>0 fragmente les traits (taille taillee main), amp ajoute le tremble.
    """
    if poly.is_empty or poly.area <= 0:
        return ""
    cx, cy = poly.centroid.x, poly.centroid.y
    p = poly
    if abs(angle) > 1e-6:
        p = sh_rotate(poly, -angle, origin=(cx, cy))
    minx, miny, maxx, maxy = p.bounds
    y = miny + spacing * 0.5
    lines = []
    while y < maxy:
        seg = LineString([(minx - 1, y), (maxx + 1, y)]).intersection(p)
        if not seg.is_empty:
            for g in getattr(seg, "geoms", [seg]):
                if isinstance(g, LineString) and g.length > 0.35:
                    if dash > 0 and rnd is not None:
                        lines.extend(_cut(g, dash, rnd, gap=dash * 0.55))
                    else:
                        lines.append(g)
        y += spacing
    if not lines:
        return ""
    ml = MultiLineString(lines)
    if amp > 0 and rnd is not None:
        ml = MultiLineString([jitter_line(g, amp, rnd) for g in ml.geoms])
    if abs(angle) > 1e-6:
        ml = sh_rotate(ml, angle, origin=(cx, cy))
    d = path_d(ml, 1)
    return (f'<path d="{d}" fill="none" stroke="{tone}" stroke-width="{f(width,3)}" '
            f'stroke-linecap="round"/>')


def _cut(line: LineString, dash: float, rnd: random.Random, gap: float):
    out, t, L = [], 0.0, line.length
    while t < L:
        seg_len = dash * rnd.uniform(0.6, 1.45)
        a = line.interpolate(t)
        b = line.interpolate(min(t + seg_len, L))
        if t + seg_len < L and rnd.random() > 0.18:
            out.append(LineString([(a.x, a.y), (b.x, b.y)]))
        t += seg_len + gap * rnd.uniform(0.5, 1.8)
    return out


def stipple(poly, spacing: float, rnd: random.Random, r: float = 0.16, tone: str = INK):
    """Semis de points (sable, vases, parcs)."""
    minx, miny, maxx, maxy = poly.bounds
    dots = []
    y = miny
    while y < maxy:
        x = minx
        while x < maxx:
            px = x + rnd.uniform(-spacing * 0.35, spacing * 0.35)
            py = y + rnd.uniform(-spacing * 0.35, spacing * 0.35)
            if poly.contains(Point(px, py)):
                dots.append(f"M{f(px,1)} {f(py,1)}m-{f(r,2)} 0a{f(r,2)} {f(r,2)} 0 1 0 "
                            f"{f(2*r,2)} 0a{f(r,2)} {f(r,2)} 0 1 0 -{f(2*r,2)} 0")
            x += spacing
        y += spacing
    return f'<path d="{"".join(dots)}" fill="{tone}" stroke="none"/>' if dots else ""


def label(x, y, text, size=3.2, font=SERIF_SC, anchor="middle", fill=INK,
          spacing=0.6, rotate=None, style="normal", halo=True, weight="normal",
          opacity=1.0, halo_width=0.9):
    tr = f' transform="rotate({f(rotate,1)} {f(x,1)} {f(y,1)})"' if rotate is not None else ""
    halo_on = True if halo else False
    h = (f' stroke="{PAPER}" stroke-width="{f(halo_width,2)}" stroke-linejoin="round" '
         f'paint-order="stroke"') if halo_on else ""
    return (f'<text x="{f(x,1)}" y="{f(y,1)}" font-family="{font}" font-size="{f(size,2)}" '
            f'letter-spacing="{f(spacing,2)}" text-anchor="{anchor}" fill="{fill}" '
            f'font-style="{style}" font-weight="{weight}" opacity="{f(opacity,2)}"{h}{tr}>'
            f'{esc(text)}</text>')


def label_on_path(path_d_str, text, size=2.5, font=ITAL, fill=MID, spacing=0.9,
                  offset=0.0, halo=True, start_offset="50%", halo_width=0.9):
    h = (f' stroke="{PAPER}" stroke-width="{f(halo_width,2)}" paint-order="stroke"') if halo else ""
    return (f'<text font-family="{font}" font-size="{f(size,2)}" letter-spacing="{f(spacing,2)}" '
            f'fill="{fill}"{h}><textPath href="#{path_d_str}" startOffset="{start_offset}" '
            f'dy="{f(offset,2)}">{esc(text)}</textPath></text>')


class Labeler:
    """Placement de libelles avec anti-collision (boites englobantes).

    Suffit pour un plan a quelques dizaines d'etiquettes ; pour des centaines,
    passer a un vrai moteur (PAL/QGIS, mapbox-gl collision) ou a un recuit simule.
    """

    def __init__(self, pad=0.7, bounds=None):
        self.boxes = []
        self.pad = pad
        self.bounds = bounds          # (x0,y0,x1,y1) papier : rejette hors cadre
        self.placed = 0
        self.rejected = 0
        self.underlay_count = 0
        self.readability_rejects = 0

    def fits(self, x, y, w, h):
        b = (x - w / 2 - self.pad, y - h / 2 - self.pad, x + w / 2 + self.pad, y + h / 2 + self.pad)
        for c in self.boxes:
            if not (b[2] < c[0] or b[0] > c[2] or b[3] < c[1] or b[1] > c[3]):
                return False
        return True

    def reserve(self, x, y, w, h):
        self.boxes.append((x - w / 2 - self.pad, y - h / 2 - self.pad,
                           x + w / 2 + self.pad, y + h / 2 + self.pad))
        self.placed += 1

    def _label_markup(self, x, y, text, size, underlay_rect=None, underlay_opacity=0.94, **kw):
        txt = label(x, y, text, size=size, **kw)
        if not underlay_rect:
            return txt
        rx0, ry0, rw, rh = underlay_rect
        bg = (f'<rect x="{f(rx0,2)}" y="{f(ry0,2)}" width="{f(rw,2)}" height="{f(rh,2)}" '
              f'rx="{f(min(rw, rh) * 0.16,2)}" ry="{f(min(rw, rh) * 0.16,2)}" '
              f'fill="{PAPER}" opacity="{f(underlay_opacity,2)}" stroke="none"/>')
        return f"<g>{bg}{txt}</g>"

    def place(self, x, y, text, size, width_factor=0.62, spacing=1.0,
              ink_density_fn: Callable[[float, float, float, float], float] | None = None,
              max_ink_density: float = 0.27, allow_underlay: bool = True,
              underlay_pad: float = 0.7, underlay_opacity: float = 0.94, **kw):
        """Cherche une position libre autour de (x,y), sinon renvoie None."""
        w = len(text) * size * width_factor + len(text) * spacing
        h = size * 1.25
        fallback = None
        blocked_by_density = False
        for r in (0, 1.6, 3.2, 5.0, 7.0):
            for a in ([0] if r == 0 else [k * math.pi / 4 for k in range(8)]):
                xx, yy = x + math.cos(a) * r, y + math.sin(a) * r
                if self.bounds and not (self.bounds[0] + w / 2 < xx < self.bounds[2] - w / 2
                                        and self.bounds[1] + h < yy < self.bounds[3] - h):
                    continue
                if self.fits(xx, yy, w, h):
                    density = 0.0
                    if ink_density_fn is not None:
                        density = float(max(0.0, min(1.0, ink_density_fn(xx, yy, w, h))))
                    if density <= max_ink_density:
                        self.reserve(xx, yy, w, h)
                        return self._label_markup(xx, yy, text, size=size, **kw)
                    blocked_by_density = True
                    if fallback is None or density < fallback[0]:
                        fallback = (density, xx, yy, w, h)
        if fallback and allow_underlay:
            _, xx, yy, w, h = fallback
            self.reserve(xx, yy, w, h)
            under = (xx - w / 2 - underlay_pad, yy - h + 0.15 - underlay_pad * 0.5,
                     w + underlay_pad * 2, h + underlay_pad)
            self.underlay_count += 1
            return self._label_markup(xx, yy, text, size=size, underlay_rect=under,
                                      underlay_opacity=underlay_opacity, **kw)
        if blocked_by_density:
            self.readability_rejects += 1
        self.rejected += 1
        return None

    def reserve_if_fit(self, x, y, w, h):
        """Reserve une boite pre-calculee (textPath / labels externes)."""
        if self.bounds and not (self.bounds[0] + w / 2 < x < self.bounds[2] - w / 2
                                and self.bounds[1] + h < y < self.bounds[3] - h):
            self.rejected += 1
            return False
        if not self.fits(x, y, w, h):
            self.rejected += 1
            return False
        self.reserve(x, y, w, h)
        return True

    def overlap_count(self):
        """Compte de chevauchements residuels (doit rester a zero)."""
        n = 0
        for i, a in enumerate(self.boxes):
            for b in self.boxes[i + 1:]:
                if not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3]):
                    n += 1
        return n


def paper_stains(seed=3, n=7, w=210, h=297):
    """Taches d'humidite tres pales : profondeur de scan grave, sans raster."""
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        cx, cy = rnd.uniform(0, w), rnd.uniform(0, h)
        r = rnd.uniform(25, 95)
        out.append(f'<radialGradient id="st{i}" cx="50%" cy="50%" r="50%">'
                   f'<stop offset="0%" stop-color="#c9b489" stop-opacity="0.20"/>'
                   f'<stop offset="60%" stop-color="#cbb68d" stop-opacity="0.10"/>'
                   f'<stop offset="100%" stop-color="#cbb68d" stop-opacity="0"/>'
                   f'</radialGradient>')
        out.append(f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(r,1)}" ry="{f(r*rnd.uniform(0.6,1.0),1)}" '
                   f'fill="url(#st{i})"/>')
    # le rect de fond doit etre ajoute avant le trace : renvoye a part
    defs = "".join(o for o in out if o.startswith("<radialGradient"))
    shape = "".join(o for o in out if o.startswith("<ellipse"))
    return defs, f'<g>{shape}</g>'


# ------------------------------------------------------------------- mobilier
def compass(cx, cy, r=9.0, seed=1):
    """Rose des vents a 8 branches, pointe fleurdelisee stylisee."""
    rnd = random.Random(seed)
    out = [f'<g stroke="{INK}" fill="none" stroke-width="0.22">']
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r*0.30)}"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r*0.94)}" stroke-width="0.12"/>')
    for k in range(8):
        a = math.radians(k * 45)
        rr = r if k % 2 == 0 else r * 0.62
        x, y = cx + math.sin(a) * rr, cy - math.cos(a) * rr
        out.append(f'<line x1="{f(cx)}" y1="{f(cy)}" x2="{f(x)}" y2="{f(y)}" '
                   f'stroke-width="{0.3 if k%2==0 else 0.16}"/>')
        # petite plume
        for s in (-1, 1):
            xm = cx + math.sin(a) * rr * 0.55 + s * math.cos(a) * rr * 0.16
            ym = cy - math.cos(a) * rr * 0.55 + s * math.sin(a) * rr * 0.16
            out.append(f'<line x1="{f(cx+math.sin(a)*rr*0.28)}" y1="{f(cy-math.cos(a)*rr*0.28)}" '
                       f'x2="{f(xm)}" y2="{f(ym)}" stroke-width="0.12"/>')
    out.append("</g>")
    out.append(label(cx, cy - r - 1.6, "N", size=3.0, font=SERIF_SC, spacing=0))
    return "".join(out)


def scale_bar(x, y, scale_denom, max_mm=42.0):
    """Echelle graphique ; pas « ronds » en metres."""
    mm_per_m = 1000.0 / scale_denom
    target_m = max(1.0, max_mm / mm_per_m)
    nice_steps = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000]
    total = max([s for s in nice_steps if s <= target_m] or [1])
    tick_count = 5
    seg = max(1, int(round(total / tick_count)))
    # Re-selection pas « ronds » et espacements labels >= 1.5 mm.
    for cand_total in [s for s in nice_steps if s <= target_m][::-1] + [total]:
        for cand_tick in (6, 5, 4):
            if cand_total % cand_tick != 0:
                continue
            cand_seg = cand_total // cand_tick
            w_cand = cand_seg * mm_per_m
            if w_cand < 3.5:
                continue
            # largeur approx d'un label : 0.53 * size * chars + spacing inter-lettres.
            a = f"{cand_total:,}".replace(",", " ")
            b = f"{cand_seg * (cand_tick // 2):,}".replace(",", " ")
            wa = len(a) * 2.0 * 0.53 + max(0, len(a) - 1) * 0.18
            wb = len(b) * 2.0 * 0.53 + max(0, len(b) - 1) * 0.18
            edge_clear = cand_tick * w_cand - (wa + wb) * 0.5
            if edge_clear >= 1.5 and w_cand * 0.95 >= 1.5:
                total, tick_count, seg = int(cand_total), int(cand_tick), int(cand_seg)
                break
        else:
            continue
        break
    w = seg * mm_per_m
    def est_label_w(txt, size, spacing):
        return len(txt) * size * 0.53 + max(0, len(txt) - 1) * spacing

    label_size = 1.56
    label_spacing = 0.16
    mark_values = [(0, 0), (tick_count // 2, int(seg * (tick_count // 2))), (tick_count, int(total))]

    def calc_min_gap(values):
        specs = []
        for idx, v in values:
            txt = f"{v:,}".replace(",", " ")
            xpos = x + idx * w
            ww = est_label_w(txt, label_size, label_spacing)
            specs.append((xpos - ww / 2, xpos + ww / 2))
        gap = 999.0
        for i in range(len(specs) - 1):
            gap = min(gap, specs[i + 1][0] - specs[i][1])
        return max(0.0, gap)

    min_gap = calc_min_gap(mark_values)
    if min_gap < 1.5:
        mark_values = [(0, 0), (tick_count, int(total))]
        min_gap = calc_min_gap(mark_values)
    if min_gap < 1.5:
        label_size = 1.42
        label_spacing = 0.12
        min_gap = calc_min_gap(mark_values)

    out = [f'<g stroke="{INK}" fill="none" stroke-width="0.22" '
           f'data-scale-total-m="{int(total)}" data-scale-step-m="{int(seg)}" '
           f'data-scale-min-gap-mm="{f(min_gap,3)}">']
    for i in range(tick_count):
        x0 = x + i * w
        out.append(f'<rect x="{f(x0)}" y="{f(y)}" width="{f(w)}" height="1.5" '
                   f'fill="{"none" if i%2==0 else INK}" stroke-width="0.22"/>')
    for i in range(tick_count + 1):
        out.append(f'<line x1="{f(x+i*w)}" y1="{f(y-0.9)}" x2="{f(x+i*w)}" y2="{f(y+1.5)}" '
                   f'stroke-width="{0.28 if i in (0,tick_count) else 0.16}"/>')
    out.append("</g>")
    for idx, v in mark_values:
        out.append(label(x + idx * w, y + 3.9, f"{v:,}".replace(",", " "), size=label_size,
                         font=SERIF, spacing=label_spacing, anchor="middle", halo=True, halo_width=0.92))
    out.append(label(x + (tick_count * w) / 2, y + 7.2,
                     f"pas {int(seg)} m   ·   0 — {int(total)} m   ·   1:{scale_denom:,}".replace(",", " "),
                     size=1.54, font=ITAL, spacing=0.14, fill=MID, halo=True, halo_width=0.92))
    return "".join(out)


def cartouche(x, y, w, h, titre, sous_titre="", figure=""):
    out = [f'<g stroke="{INK}" fill="{PAPER}">',
           f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" stroke-width="0.35"/>',
           f'<rect x="{f(x+1.6)}" y="{f(y+1.6)}" width="{f(w-3.2)}" height="{f(h-3.2)}" '
           f'stroke-width="0.14"/></g>']
    cy = y + h * 0.46
    out.append(label(x + w / 2, cy, titre, size=3.0, font=SERIF_SC, spacing=1.25))
    if sous_titre:
        out.append(label(x + w / 2, cy + 4.6, sous_titre, size=2.4, font=ITAL,
                         style="italic", fill=MID, spacing=0.5, halo=True))
    if figure:
        out.append(label(x + w - 4.0, y + h - 3.0, figure, size=2.2, font=SERIF,
                         anchor="end", fill=MID, spacing=0.4, halo=True))
        out.append(f'<line x1="{f(x+3)}" y1="{f(y+h-6.2)}" x2="{f(x+w-3)}" y2="{f(y+h-6.2)}" '
                   f'stroke="{FAINT}" stroke-width="0.12"/>')
    return "".join(out)


def frame(x0, y0, x1, y1, ticks=18):
    """Cadre double + reglets : le vocabulaire visuel d'une planche gravee."""
    out = [f'<rect x="0" y="0" width="210" height="297" fill="{PAPER}"/>',
           f'<rect x="{f(x0)}" y="{f(y0)}" width="{f(x1-x0)}" height="{f(y1-y0)}" '
           f'fill="none" stroke="{INK}" stroke-width="0.5"/>',
           f'<rect x="{f(x0-1.5)}" y="{f(y0-1.5)}" width="{f(x1-x0+3)}" height="{f(y1-y0+3)}" '
           f'fill="none" stroke="{INK}" stroke-width="0.16"/>']
    step = (x1 - x0) / ticks
    for i in range(ticks + 1):
        x = x0 + i * step
        h = 1.1 if i % 2 == 0 else 0.65
        out.append(f'<line x1="{f(x)}" y1="{f(y0)}" x2="{f(x)}" y2="{f(y0-h)}" stroke="{INK}" stroke-width="0.16"/>')
        out.append(f'<line x1="{f(x)}" y1="{f(y1)}" x2="{f(x)}" y2="{f(y1+h)}" stroke="{INK}" stroke-width="0.16"/>')
    stepy = (y1 - y0) / ticks
    for i in range(ticks + 1):
        y = y0 + i * stepy
        h = 1.1 if i % 2 == 0 else 0.65
        out.append(f'<line x1="{f(x0)}" y1="{f(y)}" x2="{f(x0-h)}" y2="{f(y)}" stroke="{INK}" stroke-width="0.16"/>')
        out.append(f'<line x1="{f(x1)}" y1="{f(y)}" x2="{f(x1+h)}" y2="{f(y)}" stroke="{INK}" stroke-width="0.16"/>')
    return "".join(out)


def svg_doc(body: str, w=210, h=297, defs="") -> str:
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}mm" height="{h}mm" '
            f'viewBox="0 0 {w} {h}"><defs>{defs}</defs>{body}</svg>')
