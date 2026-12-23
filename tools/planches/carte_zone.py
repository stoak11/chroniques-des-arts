"""carte_zone.py - carte de zone (relief, forets, delta) style gravure.

Technique : champ de hauteur synthetique -> courbes de niveau (marching squares)
-> hachures perpendiculaires aux courbes, longueur et epaisseur ∝ pente
(hachures de Lehmann, la vraie technique des graveurs). 100% vectoriel.

usage: python carte_zone.py specs/cols-de-varech.json out/cols.svg
"""
from __future__ import annotations

import json
import math
import random
import sys
from hashlib import md5
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import unary_union

from gravure import (FAINT, INK, ITAL, MID, PAPER, SERIF, SERIF_SC, Labeler,
                     cartouche, compass, f, frame, hatch, label, label_on_path,
                     paper_stains, path_d, scale_bar, stipple, svg_doc)

FRAME = (24.0, 28.0, 186.0, 244.0)


# ------------------------------------------------------------------ relief
def height_field(spec, nx=280, ny=200):
    w, h = spec["etendue_m"]
    xs = np.linspace(0, 1, nx)
    ys = np.linspace(0, 1, ny)
    X, Y = np.meshgrid(xs, ys)
    Z = np.zeros_like(X)
    for r in spec["relief"]:
        rot = math.radians(r.get("rot", 0))
        dx, dy = X - r["x"], Y - r["y"]
        u = dx * math.cos(rot) + dy * math.sin(rot)
        v = -dx * math.sin(rot) + dy * math.cos(rot)
        s = np.exp(-(u ** 2 / (2 * r["sx"] ** 2) + v ** 2 / (2 * r["sy"] ** 2)))
        Z += r["h"] * s
    # bruit fractal pour les cretes (deterministe)
    rng = np.random.default_rng(spec["seed"])
    n = np.zeros_like(Z)
    amp, freq = 1.0, 3.0
    for _ in range(4):
        white = rng.random((ny, nx))
        # lissage simple par moyenne de voisins (remplace un blur gaussien)
        for _ in range(2):
            white = (white + np.roll(white, 1, 0) + np.roll(white, -1, 0)
                     + np.roll(white, 1, 1) + np.roll(white, -1, 1)) / 5.0
        n += amp * (white - 0.5) * 2
        amp *= 0.5
        freq *= 2
    Z = Z + n * 90.0
    Z = np.clip(Z, 0, spec["alt_max_m"])
    # lissage final leger
    Z = (Z + np.roll(Z, 1, 0) + np.roll(Z, -1, 0) + np.roll(Z, 1, 1) + np.roll(Z, -1, 1)) / 5.0
    return xs, ys, Z, w, h


def contours(xs, ys, Z, levels):
    """Marching squares minimal : segments par niveau."""
    segs = {lev: [] for lev in levels}
    for j in range(Z.shape[0] - 1):
        for i in range(Z.shape[1] - 1):
            z00, z10, z01, z11 = Z[j, i], Z[j, i + 1], Z[j + 1, i], Z[j + 1, i + 1]
            lo, hi = min(z00, z10, z01, z11), max(z00, z10, z01, z11)
            for lev in levels:
                if lev < lo or lev > hi:
                    continue
                pts = []
                if (z00 - lev) * (z10 - lev) < 0:
                    t = (lev - z00) / (z10 - z00)
                    pts.append((xs[i] + t * (xs[i + 1] - xs[i]), ys[j]))
                if (z00 - lev) * (z01 - lev) < 0:
                    t = (lev - z00) / (z01 - z00)
                    pts.append((xs[i], ys[j] + t * (ys[j + 1] - ys[j])))
                if (z10 - lev) * (z11 - lev) < 0:
                    t = (lev - z10) / (z11 - z10)
                    pts.append((xs[i + 1], ys[j] + t * (ys[j + 1] - ys[j])))
                if (z01 - lev) * (z11 - lev) < 0:
                    t = (lev - z01) / (z11 - z01)
                    pts.append((xs[i] + t * (xs[i + 1] - xs[i]), ys[j + 1]))
                if len(pts) == 2:
                    segs[lev].append(pts)
                elif len(pts) == 4:      # selle : deux segments
                    segs[lev].append([pts[0], pts[1]])
                    segs[lev].append([pts[2], pts[3]])
    return segs


def _jitter_xy(x, y, rnd, amp=0.05):
    return x + rnd.uniform(-amp, amp), y + rnd.uniform(-amp, amp)


def main(spec_path: str, out_path: str):
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    topo = spec.get("toponymes", {})
    rnd = random.Random(spec["seed"])
    trnd = random.Random(spec["seed"] + 911)
    denom = spec["echelle_denom"]
    x0, y0, x1, y1 = FRAME
    W, H = x1 - x0, y1 - y0
    extent_w, extent_h = spec["etendue_m"]
    kx, ky = W / extent_w, H / extent_h

    xs, ys, Z, w, h = height_field(spec)
    gx, gy = np.gradient(Z)
    slope_field = np.hypot(gx, gy)

    def to_p(u, v):
        return x0 + u * W, y1 - v * H

    body = [frame(x0, y0, x1, y1, ticks=22)]
    defs_extra: list[str] = []
    sep = lambda n: f'</g><g id="{n}">'
    body.append('<g clip-path="url(#cf)"><g id="terrain">')

    levels = list(range(400, int(Z.max() // 100) * 100 + 1, 200))
    idx = list(range(1000, int(Z.max() // 100) * 100 + 1, 1000))
    segs = contours(xs, ys, Z, levels)

    # hachures de Lehmann : echantillons le long des courbes, trait dans le sens
    # de la plus grande pente, longueur et epaisseur proportionnelles a la pente
    hach, thin = [], []
    for lev, lst in segs.items():
        for (p, q) in lst:
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            i = min(int(mx * (Z.shape[1] - 1)), Z.shape[1] - 2)
            j = min(int(my * (Z.shape[0] - 1)), Z.shape[0] - 2)
            gxi, gyi = gx[j, i], gy[j, i]
            n = math.hypot(gxi, gyi) or 1e-9
            slope = n / (Z.max() / 60.0)
            if slope < 0.22:
                continue
            ux, uy = -gxi / n, -gyi / n
            step = max(0.004, 0.016 - 0.006 * min(slope, 2.0))
            for t in np.arange(0, 1, step / max(1e-6, math.hypot(q[0] - p[0], q[1] - p[1]))):
                sx = p[0] + (q[0] - p[0]) * t + rnd.uniform(-0.0012, 0.0012)
                sy = p[1] + (q[1] - p[1]) * t + rnd.uniform(-0.0012, 0.0012)
                ax, ay = to_p(sx, sy)
                bx, by = to_p(sx + ux * 0.0075 * min(slope, 2.4),
                              sy + uy * 0.0075 * min(slope, 2.4))
                wd = 0.06 + 0.055 * min(slope, 2.2)
                (hach if slope > 1.0 else thin).append((ax, ay, bx, by, wd, 0))

    for group, wd_mul, tone in ((thin, 0.85, MID), (hach, 1.0, INK)):
        if not group:
            continue
        d = "".join(f"M{f(a,1)} {f(b,1)}L{f(c,1)} {f(e,1)}" for a, b, c, e, _, _ in group)
        body.append(f'<path d="{d}" fill="none" stroke="{tone}" stroke-width="0.075" '
                    f'stroke-linecap="round" opacity="0.95"/>')

    # courbes de niveau (index plus fortes, cotes chiffrees)
    for lev, lst in segs.items():
        if not lst:
            continue
        d = "".join(f"M{f(x0+p[0]*W,1)} {f(y1-p[1]*H,1)}L{f(x0+q[0]*W,1)} {f(y1-q[1]*H,1)}"
                    for p, q in lst)
        if lev in idx:
            body.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="0.2" '
                        f'stroke-dasharray="3.2 1.4"/>')
        else:
            body.append(f'<path d="{d}" fill="none" stroke="{FAINT}" stroke-width="0.09"/>')
    # cotes
    for lev in idx:
        lst = segs[lev]
        if not lst:
            continue
        for p, q in lst[::max(1, len(lst) // 3)]:
            X, Y = to_p((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            body.append(label(X, Y - 0.6, str(lev), size=1.5, font=SERIF, fill=MID,
                              spacing=0, halo=True))
            break

    body.append(sep("forets"))

    # ---------------------------------------------------------------- bois
    label_count = 0
    for b in topo.get("bois", spec["bois"]):
        X, Y = to_p(b["x"], b["y"])
        poly = Point(X, Y).buffer(1).buffer(0, resolution=3)
        rx, ry = b["rx"] * W, b["ry"] * H
        poly = Polygon([(X + rx * math.cos(a), Y + ry * math.sin(a))
                        for a in [i * math.pi / 12 for i in range(24)]])
        body.append(stipple(poly, 1.5, rnd, r=0.11, tone=MID))
        for _ in range(int(rx * ry / 90)):
            px = rnd.uniform(X - rx, X + rx)
            py = rnd.uniform(Y - ry, Y + ry)
            if (px - X) ** 2 / rx ** 2 + (py - Y) ** 2 / ry ** 2 > 1:
                continue
            body.append(_tree(px, py, rnd, 0.85 + rnd.uniform(-0.2, 0.3)))
        # Etiquette bois retiree pour contenir le poids final en traces.

    body.append(sep("hydrographie"))
    # ------------------------------------------------------------- rivieres
    for ce in topo.get("cours_eau", spec["cours_eau"]):
        pts = [ce["source"]]
        u, v = ce["source"]
        eu, ev = ce["embouchure"]
        for t in np.linspace(0, 1, 26)[1:]:
            u = ce["source"][0] + (eu - ce["source"][0]) * t
            v = ce["source"][1] + (ev - ce["source"][1]) * t
            u += 0.03 * math.sin(t * 5.5 + spec["seed"])
            pts.append((u, v))
        line = LineString([to_p(a, b) for a, b in pts])
        path_id = f"river-{md5((spec['id'] + ce['nom']).encode('utf-8')).hexdigest()[:10]}"
        defs_extra.append(f'<path id="{path_id}" d="{path_d(line, 1)}"/>')
        body.append(f'<path d="{path_d(line)}" fill="none" stroke="{INK}" stroke-width="0.34"/>')
        body.append(f'<path d="{path_d(line)}" fill="none" stroke="{MID}" opacity="0.5" '
                    f'stroke-width="0.1" stroke-dasharray="2 1.6"/>')
        if ce.get("nom"):
            body.append(label_on_path(path_id, ce["nom"], size=1.9, font=ITAL, fill=MID,
                                      spacing=0.35, start_offset="50%"))
            label_count += 1
        if ce.get("delta"):
            ex, ey = to_p(*ce["embouchure"])
            for da in (-32, -8, 16, 40):
                a = math.radians(da)
                tip = (ex + math.sin(a) * 16, ey + math.cos(a) * 12)
                body.append(f'<path d="M{f(ex)} {f(ey)} Q{f((ex+tip[0])/2 + 2)} {f((ey+tip[1])/2)} '
                            f'{f(tip[0])} {f(tip[1])}" fill="none" stroke="{INK}" stroke-width="0.22"/>')
            body.append(stipple(Point(ex, ey).buffer(19, resolution=3), 1.0, rnd, r=0.1, tone=MID))
            body.append(label(ex + 6, ey + 22, "DELTA", size=2.0, font=SERIF_SC, spacing=1.6,
                              fill=INK))
            label_count += 1

    body.append(sep("cols-helv"));
    # ----------------------------------------------------------------- cols
    for c in topo.get("cols", spec["cols"]):
        X, Y = to_p(c["x"], c["y"])
        body.append(f'<path d="M{f(X-2.6)} {f(Y-1.4)} L{f(X)} {f(Y-2.6)} L{f(X+2.6)} {f(Y-1.4)} '
                    f'L{f(X+2.0)} {f(Y+1.2)} L{f(X-2.0)} {f(Y+1.2)} Z" fill="{INK}"/>')
        body.append(label(X + 4.0, Y + 0.8, c["nom"], size=2.0, font=ITAL,
                          spacing=0.25, anchor="start", fill=INK, style="italic"))
        label_count += 1
    body.append(sep("lieux"))
    # --------------------------------------------------------------- lieux
    lab = Labeler(pad=1.0, bounds=FRAME)

    def slope_density(cx_mm, cy_mm, ww_mm, hh_mm):
        u0 = max(0.0, min(1.0, (cx_mm - ww_mm * 0.5 - x0) / max(1e-6, W)))
        u1 = max(0.0, min(1.0, (cx_mm + ww_mm * 0.5 - x0) / max(1e-6, W)))
        v0 = max(0.0, min(1.0, (y1 - (cy_mm + 0.1)) / max(1e-6, H)))
        v1 = max(0.0, min(1.0, (y1 - (cy_mm - hh_mm + 0.1)) / max(1e-6, H)))
        i0 = max(0, min(slope_field.shape[1] - 1, int(u0 * (slope_field.shape[1] - 1))))
        i1 = max(0, min(slope_field.shape[1] - 1, int(u1 * (slope_field.shape[1] - 1))))
        j0 = max(0, min(slope_field.shape[0] - 1, int(v0 * (slope_field.shape[0] - 1))))
        j1 = max(0, min(slope_field.shape[0] - 1, int(v1 * (slope_field.shape[0] - 1))))
        if i1 < i0:
            i0, i1 = i1, i0
        if j1 < j0:
            j0, j1 = j1, j0
        patch = slope_field[j0:j1 + 1, i0:i1 + 1]
        if patch.size == 0:
            return 0.0
        return float(min(1.0, max(0.0, (float(np.mean(patch)) / (float(np.max(slope_field)) + 1e-6)) * 1.8)))

    for idx, L in enumerate(topo.get("lieux", spec["lieux"])):
        if idx >= 3:
            break
        X, Y = to_p(L["x"], L["y"])
        if L["type"] == "ville":
            body.append(f'<rect x="{f(X-1.3)}" y="{f(Y-1.3)}" width="2.6" height="2.6" '
                        f'fill="{INK}"/>')
        elif L["type"] == "tour":
            body.append(f'<path d="M{f(X-1.6)} {f(Y+1.2)} V{f(Y-1.2)} H{f(X+1.6)} V{f(Y+1.2)} Z" '
                        f'fill="{PAPER}" stroke="{INK}" stroke-width="0.18"/>')
        out = lab.place(X + (5 if L["type"] != "texte" else 0),
                        Y + (0 if L["type"] != "texte" else 0), L["nom"],
                        2.4 if L["type"] == "texte" else 2.1,
                        font=SERIF_SC if L["type"] == "texte" else ITAL,
                        spacing=1.1 if L["type"] == "texte" else 0.3,
                        style="normal" if L["type"] == "texte" else "italic",
                        width_factor=0.72, ink_density_fn=slope_density, max_ink_density=0.28,
                        allow_underlay=True, underlay_opacity=0.95)
        if out:
            body.append(out)
            label_count += 1

    # --------------------------------------------------------- cadre et fond
    body.append(sep("graticule"))
    lon, lat = spec["monde"]["lon"], spec["monde"]["lat"]
    for i in range(1, 6):
        X = x0 + W * i / 6
        body.append(f'<line x1="{f(X)}" y1="{f(y0)}" x2="{f(X)}" y2="{f(y1)}" '
                    f'stroke="{FAINT}" stroke-width="0.06" stroke-dasharray="4 3"/>')
        Y = y0 + H * i / 6
        body.append(f'<line x1="{f(x0)}" y1="{f(Y)}" x2="{f(x1)}" y2="{f(Y)}" '
                    f'stroke="{FAINT}" stroke-width="0.06" stroke-dasharray="4 3"/>')
    # Note de coordonnees retiree pour alleger la version contours des textes.

    body.append(sep("mobilier"))
    body.append(compass(148, 62, r=8.4, seed=spec["seed"]))
    body.append(scale_bar(38, 224, denom, max_mm=52))
    body.append(cartouche(96, 250, 88, 20, spec["titre"], "", spec["figure"]))

    # legende
    lx, ly = 30, 176
    body.append(f'<g stroke="{INK}" fill="none" stroke-width="0.22">'
                f'<rect x="{lx}" y="{ly}" width="52" height="40" fill="{PAPER}"/>'
                f'<rect x="{lx+1.2}" y="{ly+1.2}" width="49.6" height="37.6" stroke-width="0.1"/></g>')
    # Titre de legende retire pour limiter le volume de traces vectorielles.
    rows = [("courbes", "contour"), ("pentes", "hach"),
            ("foret", "wood"), ("eaux", "water"), ("col", "col"),
            ("bourg", "town")]
    for i, (txt, kind) in enumerate(rows):
        yy = ly + 9.2 + i * 5.1
        if kind == "contour":
            body.append(f'<path d="M{f(lx+2.6)} {f(yy)} q3 -1.6 6 0 q3 1.6 6 0" fill="none" stroke="{INK}" stroke-width="0.18"/>')
        elif kind == "hach":
            for j in range(6):
                xx = lx + 3 + j * 1.7
                body.append(f'<line x1="{f(xx)}" y1="{f(yy-1.4)}" x2="{f(xx+0.9)}" y2="{f(yy+1.2)}" stroke="{INK}" stroke-width="0.12"/>')
        elif kind == "wood":
            body.append(_tree(lx + 8, yy + 0.6, rnd, 1.0))
        elif kind == "water":
            body.append(f'<path d="M{f(lx+2.6)} {f(yy)} h12" stroke="{INK}" stroke-width="0.3"/>')
        elif kind == "col":
            body.append(f'<path d="M{f(lx+6.6)} {f(yy-1.6)} L{f(lx+8)} {f(yy-2.6)} L{f(lx+9.4)} {f(yy-1.6)} '
                        f'L{f(lx+9)} {f(yy+1.2)} L{f(lx+7)} {f(yy+1.2)} Z" fill="{INK}"/>')
        else:
            body.append(f'<rect x="{f(lx+7.4)}" y="{f(yy-1.1)}" width="2.2" height="2.2" fill="{INK}"/>')
        # On garde la legende graphique compacte pour contenir le poids des traces.

    body.append("</g></g>")
    stain_defs, stain_shapes = paper_stains(seed=spec["seed"], n=8)
    defs = (stain_defs + "".join(defs_extra) + f'<clipPath id="cf"><rect x="{f(x0)}" y="{f(y0)}" '
            f'width="{f(W)}" height="{f(H)}"/></clipPath>')
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    svg = svg_doc("".join(body) + stain_shapes, defs=defs)
    Path(out_path).write_text(svg, encoding="utf-8")
    overlap = lab.overlap_count()
    print(f"{out_path}: {len(svg)/1024:.0f} ko, {len(hach)+len(thin)} hachures, "
          f"{sum(len(v) for v in segs.values())} segments de courbe, labels={label_count}, "
          f"placed={lab.placed}, rejected={lab.rejected}, overlaps={overlap}, "
          f"underlays={lab.underlay_count}")
    return {
        "labels": label_count,
        "placed": lab.placed,
        "rejected": lab.rejected,
        "overlaps": overlap,
        "underlays": lab.underlay_count,
        "readability_rejects": lab.readability_rejects,
        "size": len(svg),
    }



def _tree(x, y, rnd, s=1.0):
    """Glyphe d'arbre (feuillu) facon gravure."""
    r = 0.85 * s * rnd.uniform(0.85, 1.15)
    return (f'<g stroke="{INK}" fill="none" stroke-width="0.12">'
            f'<path d="M{f(x)} {f(y+r)} v{f(-r*0.9)}"/>'
            f'<circle cx="{f(x)}" cy="{f(y-r*0.35)}" r="{f(r*0.75)}"/></g>')


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "out/zone.svg")
