"""plan_ville.py - plan de ville « gravure » depuis un JSON.

usage: python plan_ville.py specs/aurevelle.json out/aurevelle.svg
"""
from __future__ import annotations

import json
import math
import random
import sys
from hashlib import md5
from pathlib import Path

from shapely.affinity import rotate as sh_rotate
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep

from gravure import (FAINT, INK, ITAL, MID, PAPER, SERIF, SERIF_SC, Labeler,
                     cartouche, compass, f, frame, hatch, jitter_line, label,
                     label_on_path, paper_stains, path_d, scale_bar, stipple,
                     svg_doc)

FRAME = (22.0, 26.0, 188.0, 246.0)


def ring_polygon(cx, cy, r, rnd, verts=96, wob=0.12):
    """Enceinte organique (6..12 points de controle, jamais cercle parfait)."""
    n_ctrl = rnd.randint(6, 12)
    ctrl_a = []
    ctrl_r = []
    for i in range(n_ctrl):
        a = (2 * math.pi * i / n_ctrl) + rnd.uniform(-0.16, 0.16)
        k = 1.0 + rnd.uniform(-wob, wob)
        ctrl_a.append(a % (2 * math.pi))
        ctrl_r.append(r * k)
    pairs = sorted(zip(ctrl_a, ctrl_r), key=lambda p: p[0])
    ctrl_a = [p[0] for p in pairs] + [pairs[0][0] + 2 * math.pi]
    ctrl_r = [p[1] for p in pairs] + [pairs[0][1]]

    def radius_at(a):
        aa = a % (2 * math.pi)
        for i in range(len(ctrl_a) - 1):
            if ctrl_a[i] <= aa <= ctrl_a[i + 1]:
                t = (aa - ctrl_a[i]) / max(1e-9, ctrl_a[i + 1] - ctrl_a[i])
                ts = t * t * (3 - 2 * t)
                return ctrl_r[i] * (1 - ts) + ctrl_r[i + 1] * ts
        return r

    pts = []
    phase = rnd.uniform(0, 2 * math.pi)
    for i in range(verts):
        a = 2 * math.pi * i / verts
        rr = radius_at(a) * (1 + 0.03 * math.sin(5 * a + phase))
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return Polygon(pts).buffer(0)


def _jitter_xy(x, y, rnd, amp=0.05):
    return x + rnd.uniform(-amp, amp), y + rnd.uniform(-amp, amp)


def _toponymes_ville(spec):
    topo = spec.get("toponymes") or {}
    if topo:
        return topo
    # Compatibilite ancien schema
    q = [{"nom": item["nom"], "angle": item.get("angle", 0), "r": item.get("r", 0), "importance": 10}
         for item in spec.get("quartiers", [])]
    m = [{"nom": item["nom"], "angle": item.get("angle", 0), "r": item.get("r", 0), "importance": 8}
         for item in spec.get("monuments", [])]
    p = [{"nom": item, "importance": 5} for item in spec.get("portes_noms", [])]
    return {"quartiers": q, "remarquables": m, "portes": p}


def main(spec_path: str, out_path: str):
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    rnd = random.Random(spec["seed"])
    trnd = random.Random(spec["seed"] + 907)
    denom = spec["echelle_denom"]
    s = 1000.0 / denom                      # mm par metre
    cx_m = cy_m = 0.0
    px0, py0 = 105.0, 132.0                 # centre papier
    to_p = lambda x, y: (px0 + (x - cx_m) * s, py0 - (y - cy_m) * s)
    to_m = lambda X, Y: ((X - px0) / s, (py0 - Y) / s)
    P = lambda geom: _project(geom, s, px0, py0)

    body: list[str] = []
    defs_extra: list[str] = []
    x0, y0, x1, y1 = FRAME
    sep = lambda name: f'</g><g id="{name}">'      # couches nommees = editable
    body.append(frame(x0, y0, x1, y1, ticks=20))
    body.append('<g clip-path="url(#cf)"><g id="hydrographie">')

    # ---------------------------------------------------------- hydrographie
    riv = spec["riviere"]
    ang = math.radians(riv["azimut_deg"])
    half = riv["largeur_m"] / 2
    L = 2600
    spine = LineString([(-math.cos(ang) * L, -math.sin(ang) * L),
                        (-math.cos(ang) * L * 0.45 + 120, -math.sin(ang) * L * 0.45 - 60),
                        (0, 0),
                        (math.cos(ang) * L * 0.5 + 90, math.sin(ang) * L * 0.5 + 130),
                        (math.cos(ang) * L, math.sin(ang) * L)])
    spine = jitter_line(spine, 9.0, rnd, step=40)
    river = spine.buffer(half, resolution=24)

    # ------------------------------------------------------------- enceintes
    belts = []
    prev = None
    wall_drift = (rnd.uniform(-24, 24), rnd.uniform(-20, 20))
    for i, e in enumerate(spec["enceintes"]):
        drift_mul = i / max(1, len(spec["enceintes"]) - 1)
        cxw = wall_drift[0] * drift_mul * 0.46
        cyw = wall_drift[1] * drift_mul * 0.46
        poly = ring_polygon(cxw, cyw, e["r"], rnd, wob=0.085 + i * 0.02)
        if prev is not None and not poly.buffer(4).contains(prev):
            poly = poly.buffer(18)
        zone = poly if prev is None else poly.difference(prev)
        belts.append({"spec": e, "wall": poly, "zone": zone, "i": i})
        prev = poly
    outer = belts[-1]["wall"]

    # portes + arteres
    gates_out = []
    for i, b in enumerate(belts):
        b["gates"] = []
        for a_deg in b["spec"]["portes"]:
            a = math.radians(a_deg + rnd.uniform(-4, 4))
            r = b["spec"]["r"]
            gx, gy = math.cos(a) * r, math.sin(a) * r
            b["gates"].append((gx, gy, a_deg))
        gates_out += [(gx, gy) for gx, gy, _ in b["gates"]]

    arteries = []
    for a_deg in spec["enceintes"][0]["portes"]:
        a = math.radians(a_deg)
        r_end = spec["rayon_m"] * 0.99
        mid = (math.cos(a + 0.13) * r_end * 0.5, math.sin(a + 0.13) * r_end * 0.5)
        end = (math.cos(a) * r_end, math.sin(a) * r_end)
        arteries.append(jitter_line(
            LineString([(0, 0), mid, end]), 5.0, rnd, step=25))
    for b in belts[1:]:
        for gx, gy, ad in b["gates"]:
            a = math.radians(ad)
            r_in = belts[b["i"] - 1]["spec"]["r"] * 0.92
            arteries.append(jitter_line(LineString([
                (math.cos(a + 0.09) * r_in, math.sin(a + 0.09) * r_in), (gx, gy)]),
                5.0, rnd, step=22))
    outbound_roads = []
    for gx, gy, ad in belts[-1]["gates"]:
        a = math.radians(ad + rnd.uniform(-6, 6))
        r0 = math.hypot(gx, gy)
        mid = (math.cos(a + rnd.uniform(-0.2, 0.2)) * (r0 + rnd.uniform(90, 170)),
               math.sin(a + rnd.uniform(-0.2, 0.2)) * (r0 + rnd.uniform(90, 170)))
        end = (math.cos(a + rnd.uniform(-0.12, 0.12)) * (r0 + rnd.uniform(260, 440)),
               math.sin(a + rnd.uniform(-0.12, 0.12)) * (r0 + rnd.uniform(260, 440)))
        outbound_roads.append(jitter_line(LineString([(gx, gy), mid, end]), 6.5, rnd, step=20))
    # rocades
    ring_streets = []
    for b in belts:
        rr = b["spec"]["r"] - 16
        ring_streets.append(ring_polygon(0, 0, rr, random.Random(spec["seed"] + b["i"] + 3)))

    streets_all = MultiLineString([g for g in arteries + outbound_roads] +
                                  [p.exterior for p in ring_streets])

    # parcs
    parks = []
    for a_deg, rr in ((58, 640), (196, 520), (330, 760), (120, 760)):
        a = math.radians(a_deg + rnd.uniform(-8, 8))
        c = Point(math.cos(a) * rr, math.sin(a) * rr)
        parks.append(c.buffer(rnd.uniform(48, 92), resolution=32))
    parks_u = unary_union(parks)

    # ----------------------------------------------------- accidents naturels
    accidents = []
    geol = spec.get("geologie", {})
    contexte = f"{geol.get('type', '')} {geol.get('accident', '')} {spec.get('titre', '')}".lower()
    if "marais" in contexte or "delta" in contexte or "darse" in contexte:
        p = spine.interpolate(spine.length * rnd.uniform(0.26, 0.72))
        accidents.append(("marais", Point(p.x + rnd.uniform(-90, 90),
                                          p.y + rnd.uniform(-90, 90)).buffer(rnd.uniform(70, 130), resolution=8)))
    if "falaise" in contexte or "colline" in contexte or "mont" in contexte or rnd.random() > 0.55:
        a = math.radians(rnd.uniform(0, 360))
        rr = spec["rayon_m"] * rnd.uniform(0.42, 0.78)
        c = Point(math.cos(a) * rr, math.sin(a) * rr)
        accidents.append(("colline", c.buffer(rnd.uniform(55, 110), resolution=7)))

    # ----------------------------------------------------------- faubourgs ext
    suburbs = []
    for road in outbound_roads:
        if rnd.random() < 0.15:
            continue
        p = road.interpolate(min(road.length * rnd.uniform(0.34, 0.75), road.length - 1))
        w = rnd.uniform(58, 110)
        h = rnd.uniform(38, 74)
        patch = sh_rotate(box(p.x - w, p.y - h, p.x + w, p.y + h),
                          -math.degrees(math.atan2(road.coords[-1][1] - road.coords[0][1],
                                                   road.coords[-1][0] - road.coords[0][0])),
                          origin=(p.x, p.y))
        suburbs.append(patch)
    suburbs_u = unary_union(suburbs).difference(outer.buffer(8)) if suburbs else Polygon()

    # ------------------------------------------------------ campagne (dehors)
    paper_rect_m = Polygon([to_m(x0, y0), to_m(x1, y0), to_m(x1, y1), to_m(x0, y1)])
    country = paper_rect_m.difference(outer.buffer(26)).difference(suburbs_u.buffer(8))
    body.append(sep("campagne"))
    body.append(hatch(P(country), 2.3, 17, rnd, dash=1.1, width=0.075,
                      amp=0.05, tone=MID))
    # bosquets (en metres, puis projetes)
    groves = []
    for _ in range(30):
        p = Point(rnd.uniform(-1300, 1300), rnd.uniform(-1600, 1600))
        if not country.contains(p) or river.buffer(220).contains(p):
            continue
        groves.append(p.buffer(rnd.uniform(35, 100), resolution=6))
    if groves:
        body.append(stipple(P(unary_union(groves).intersection(country)), 1.15, rnd, r=0.13))
    for kind, geom in accidents:
        if kind == "marais":
            body.append(stipple(P(geom.intersection(country)), 1.0, rnd, r=0.11, tone=MID))
        else:
            body.append(hatch(P(geom.intersection(country)), 0.9, 34, rnd, dash=0.4, width=0.085, tone=MID))

    # ------------------------------------------------------------- riviere
    body.append(f'<path d="{path_d(P(river))}" fill="{PAPER}" stroke="none"/>')
    body.append(hatch(P(river), 1.15, 0, rnd, dash=0.9, width=0.08, amp=0.04, tone=MID))
    body.append(f'<path d="{path_d(P(river.exterior))}" fill="none" stroke="{INK}" stroke-width="0.26"/>')
    body.append(f'<path d="{path_d(P(river.buffer(-9).exterior))}" fill="none" stroke="{MID}" stroke-width="0.12"/>')
    river_label_path_id = f"river-{md5(spec['id'].encode('utf-8')).hexdigest()[:8]}"
    defs_extra.append(f'<path id="{river_label_path_id}" d="{path_d(P(spine), 1)}"/>')
    for xx in (0.22, 0.36, 0.68, 0.8):
        p = spine.interpolate(spine.length * xx)
        bx, by = to_p(p.x, p.y)
        body.append(f'<path d="M{f(bx-3)} {f(by)} q1.5 -1.4 3 0 q1.5 1.4 3 0" fill="none" '
                    f'stroke="{MID}" stroke-width="0.14"/>')

    body.append(sep("trame-batie"))
    # -------------------------------------------------- trame batie (hachures)
    def clipframe(g):
        return g  # clipPath s'en charge

    river_m = river.buffer(3)
    for b in belts:
        z = b["zone"].difference(parks_u).difference(river_m)
        body.append(hatch(P(z), b["spec"]["hachure_mm"], 55, rnd, dash=0.5,
                          width=0.095, amp=0.06))
    if not suburbs_u.is_empty:
        body.append(hatch(P(suburbs_u.difference(parks_u).difference(river_m)), 1.55, 56, rnd,
                          dash=0.55, width=0.09, amp=0.06, tone=MID))
    for p in parks:
        body.append(stipple(P(p), 1.25, rnd, r=0.14, tone=MID))

    body.append(sep("voiries"))
    # ------------------------------------------------------------- voiries
    body.append(f'<g stroke="{PAPER}" fill="none" stroke-linecap="round">')
    for a in arteries:
        body.append(f'<path d="{path_d(P(a))}" stroke-width="{f(5.4,2)}"/>')
    for a in outbound_roads:
        body.append(f'<path d="{path_d(P(a))}" stroke-width="{f(4.6,2)}"/>')
    for p in ring_streets:
        body.append(f'<path d="{path_d(P(p.exterior))}" stroke-width="{f(4.2,2)}"/>')
    body.append("</g>")
    body.append(f'<g stroke="{FAINT}" fill="none" stroke-width="0.1" stroke-dasharray="1.4 1.1">')
    for a in arteries:
        body.append(f'<path d="{path_d(P(a))}"/>')
    for a in outbound_roads:
        body.append(f'<path d="{path_d(P(a))}"/>')
    body.append("</g>")

    body.append(sep("eaux"))
    # ------------------------------------------------ riviere par-dessus voiries
    body.append(f'<path d="{path_d(P(river))}" fill="{PAPER}" stroke="none"/>')
    body.append(hatch(P(river.difference(river.buffer(-4))), 1.0, 0, rnd, dash=0.8,
                      width=0.08, amp=0.04, tone=MID))
    body.append(hatch(P(river.buffer(-10)), 1.15, 0, rnd, dash=0.75, width=0.08,
                      amp=0.05, tone=MID))
    body.append(f'<path d="{path_d(P(river.exterior))}" fill="none" stroke="{INK}" stroke-width="0.26"/>')
    body.append(f'<path d="{path_d(P(river.buffer(-11).exterior))}" fill="none" stroke="{MID}" stroke-width="0.12"/>')
    # quais du port + ponts
    for k in (0.42, 0.48, 0.55, 0.62, 0.69, 0.75, 0.81):
        q = spine.interpolate(spine.length * k)
        side = 1 if k < 0.6 else -1
        qy = q.y + side * (riv["largeur_m"] / 2 + 14)
        qua = box(q.x - 26, qy - 9, q.x + 26, qy + 9)
        body.append(f'<path d="{path_d(P(qua))}" fill="{PAPER}" stroke="{INK}" stroke-width="0.14"/>')
    for k in (0.46, 0.64, 0.76):
        s0, s1 = spine.interpolate(spine.length * k - 3), spine.interpolate(spine.length * k + 3)
        a0 = math.degrees(math.atan2(s1.y - s0.y, s1.x - s0.x))
        c0 = spine.interpolate(spine.length * k)
        br = box(c0.x - 13, c0.y - riv["largeur_m"] * 0.75, c0.x + 13,
                 c0.y + riv["largeur_m"] * 0.75)
        br = sh_rotate(br, -a0, origin=(c0.x, c0.y))
        body.append(f'<path d="{path_d(P(br))}" fill="{PAPER}" stroke="{INK}" stroke-width="0.22"/>')

    body.append(sep("batiments"))
    # ------------------------------------------------------------ batiments
    street_m = streets_all
    river_m = river.buffer(9)
    n_tot = 0
    ink_features = []
    densites = spec.get("densite_ceintures", [0.62, 0.5, 0.3])
    if not isinstance(densites, list) or not densites:
        densites = [0.62, 0.5, 0.3]
    for b in belts:
        zone = b["zone"].buffer(-3)
        minx, miny, maxx, maxy = zone.bounds
        dens = float(densites[min(b["i"], len(densites) - 1)])
        target = int(zone.area * dens / 260)
        placed, tries = 0, 0
        w0, d0 = [(15, 22), (20, 28), (26, 34)][min(b["i"], 2)]
        bld = []
        while placed < target and tries < target * 14:
            tries += 1
            p = Point(rnd.uniform(minx, maxx), rnd.uniform(miny, maxy))
            if not zone.contains(p):
                continue
            if river_m.contains(p) or parks_u.buffer(4).contains(p):
                continue
            if street_m.distance(p) < 14:
                continue
            w = w0 * rnd.uniform(0.55, 1.25) * s
            d = d0 * rnd.uniform(0.5, 1.3) * s
            th = math.atan2(p.y, p.x) + math.pi / 2 + rnd.uniform(-0.09, 0.09)
            X, Y = to_p(p.x, p.y)
            r = box(X - w / 2, Y - d / 2, X + w / 2, Y + d / 2)
            r = sh_rotate(r, -math.degrees(th), origin=(X, Y))
            bld.append(f'<path d="{path_d(r)}" fill="{PAPER}" stroke="{INK}" stroke-width="0.085"/>')
            ink_features.append(r)
            placed += 1
        n_tot += placed
        body.append("".join(bld))
    if not suburbs_u.is_empty:
        zone = suburbs_u.buffer(-2).difference(parks_u).difference(river_m)
        if not zone.is_empty:
            minx, miny, maxx, maxy = zone.bounds
            target = int(zone.area * 0.34 / 260)
            placed, tries = 0, 0
            bld = []
            while placed < target and tries < target * 12:
                tries += 1
                p = Point(rnd.uniform(minx, maxx), rnd.uniform(miny, maxy))
                if not zone.contains(p) or streets_all.distance(p) < 12:
                    continue
                w = 14 * rnd.uniform(0.55, 1.2) * s
                d = 18 * rnd.uniform(0.5, 1.2) * s
                th = math.atan2(p.y, p.x) + math.pi / 2 + rnd.uniform(-0.12, 0.12)
                X, Y = to_p(p.x, p.y)
                r = sh_rotate(box(X - w / 2, Y - d / 2, X + w / 2, Y + d / 2),
                              -math.degrees(th), origin=(X, Y))
                bld.append(f'<path d="{path_d(r)}" fill="{PAPER}" stroke="{INK}" stroke-width="0.08"/>')
                ink_features.append(r)
                placed += 1
            n_tot += placed
            body.append("".join(bld))

    body.append(sep("remparts"))
    # -------------------------------------------------------------- remparts
    for b in belts:
        wall = b["wall"]
        shade = wall.buffer(13).difference(wall)
        body.append(hatch(P(shade), 0.62, 55, rnd, dash=0.45, width=0.075,
                          amp=0.05, tone=MID))
        body.append(f'<path d="{path_d(P(wall.exterior))}" fill="none" stroke="{INK}" '
                    f'stroke-width="0.5" stroke-linejoin="round"/>')
        ink_features.append(P(wall.buffer(0.7)))
        inner = wall.buffer(-7, resolution=8)
        body.append(f'<path d="{path_d(P(inner.exterior))}" fill="none" stroke="{INK}" stroke-width="0.14"/>')
        # tours
        n = b["spec"]["tours"]
        for k in range(n):
            a = 2 * math.pi * k / n + 0.07
            p = Point(*_pt_on(wall, a))
            tw = 11 * s
            X, Y = to_p(p.x, p.y)
            t = sh_rotate(box(X - tw / 2, Y - tw / 2, X + tw / 2, Y + tw / 2),
                          -math.degrees(a) + 90, origin=(X, Y))
            body.append(f'<path d="{path_d(t)}" fill="{PAPER}" stroke="{INK}" stroke-width="0.16"/>')
        # portes : trouee + deux tours basses
        for gx, gy, ad in b["gates"]:
            X, Y = to_p(gx, gy)
            body.append(f'<circle cx="{f(X)}" cy="{f(Y)}" r="{f(13*s,2)}" fill="{PAPER}" '
                        f'stroke="{INK}" stroke-width="0.22"/>')
            body.append(f'<path d="M{f(X-2.6)} {f(Y)} L{f(X)} {f(Y-2.6)} L{f(X+2.6)} {f(Y)} '
                        f'L{f(X)} {f(Y+2.6)} Z" fill="{INK}"/>')

    body.append(sep("monuments"))
    # ----------------------------------------------------------- monuments
    ink_union = unary_union(ink_features).buffer(0) if ink_features else Polygon()
    ink_prep = prep(ink_union) if not ink_union.is_empty else None

    def ink_density(cx, cy, w, h):
        if ink_prep is None:
            return 0.0
        rect = box(cx - w / 2, cy - h + 0.1, cx + w / 2, cy + 0.15)
        if not ink_prep.intersects(rect):
            return 0.0
        hit = ink_union.intersection(rect).area
        return hit / max(1e-6, rect.area)

    lab = Labeler(pad=0.8, bounds=FRAME)
    topo = _toponymes_ville(spec)
    for m in topo.get("remarquables", []):
        a = math.radians(m.get("angle", 0))
        p = Point(math.cos(a) * m.get("r", 0), math.sin(a) * m.get("r", 0))
        X, Y = to_p(p.x, p.y)
        body.append(f'<path d="M{f(X)} {f(Y-3.2)} V{f(Y+3.2)} M{f(X-3.2)} {f(Y)} H{f(X+3.2)}" '
                    f'stroke="{INK}" stroke-width="0.4"/>')
        body.append(f'<rect x="{f(X-1.1)}" y="{f(Y-1.1)}" width="2.2" height="2.2" '
                    f'fill="{PAPER}" stroke="{INK}" stroke-width="0.2"/>')
        xj, yj = _jitter_xy(X + 6.5, Y - 1.0, trnd)
        out = lab.place(xj, yj, m["nom"], 2.0, font=ITAL, fill=INK,
                        spacing=0.26, style="italic", width_factor=0.5,
                        ink_density_fn=ink_density, max_ink_density=0.24,
                        allow_underlay=True, underlay_opacity=0.96)
        if out:
            body.append(out)

    body.append(sep("libelles"))
    # --------------------------------------------------------------- libelles
    labels_all = []
    for q in topo.get("quartiers", []):
        labels_all.append(("quartier", q.get("importance", 10), q))
    for m in topo.get("remarquables", []):
        labels_all.append(("remarquable", m.get("importance", 8), m))
    for p in topo.get("portes", []):
        labels_all.append(("porte", p.get("importance", 4), p))
    labels_all.sort(key=lambda item: item[1], reverse=True)
    labels_all = labels_all[:35]

    label_count = 0
    for kind, _, q in labels_all:
        if kind != "quartier":
            continue
        a = math.radians(q.get("angle", 0))
        rr = q.get("r", spec["rayon_m"] * 0.5)
        X, Y = to_p(math.cos(a) * rr, math.sin(a) * rr)
        anc = q.get("anchor")
        if isinstance(anc, dict):
            X, Y = to_p(anc.get("x", 0), anc.get("y", 0))
        X, Y = _jitter_xy(X, Y, trnd)
        out = lab.place(X, Y, q["nom"].upper(), 2.46, font=SERIF_SC, spacing=2.34,
                        fill=INK, width_factor=0.72, ink_density_fn=ink_density,
                        max_ink_density=0.22, allow_underlay=True, underlay_opacity=0.95)
        if out:
            body.append(out)
            label_count += 1

    # noms de portes : limitez a la densite cible
    gate_names = [item for item in labels_all if item[0] == "porte"]
    k = 0
    gate_label_budget = 5
    for b in belts:
        for gx, gy, ad in b["gates"]:
            if gate_label_budget <= 0:
                break
            nom = gate_names[k % len(gate_names)][2]["nom"] if gate_names else ""
            k += 1
            if not nom:
                continue
            X, Y = to_p(gx * 0.9, gy * 0.9)
            X, Y = _jitter_xy(X, Y, trnd)
            out = lab.place(X, Y, nom, 1.58, font=ITAL, fill=MID, spacing=0.22,
                            style="italic", width_factor=0.55, ink_density_fn=ink_density,
                            max_ink_density=0.26, allow_underlay=True, underlay_opacity=0.96)
            if out:
                body.append(out)
                label_count += 1
                gate_label_budget -= 1

    # libelles sur trace : riviere, remparts, rue nommee
    if spec.get("riviere", {}).get("nom"):
        if lab.reserve_if_fit(104.0, 132.0, 34.0, 3.0):
            body.append(label_on_path(river_label_path_id, spec["riviere"]["nom"], size=1.9,
                                      font=ITAL, fill=MID, spacing=0.5, start_offset="54%"))
            label_count += 1

    body.append(sep("mobilier"))
    # ------------------------------------------------------------- mobilier
    body.append(compass(170, 223, r=7.4, seed=spec["seed"]))
    body.append(scale_bar(112, 230, denom, max_mm=46))
    body.append(cartouche(46, 253, 118, 22, spec["titre"], "", spec["figure"]))

    # legende
    lx, ly = 26, 200
    body.append(f'<g stroke="{INK}" fill="none" stroke-width="0.22">'
                f'<rect x="{lx}" y="{ly}" width="58" height="34" fill="{PAPER}"/>'
                f'<rect x="{lx+1.2}" y="{ly+1.2}" width="55.6" height="31.6" stroke-width="0.1"/></g>')
    body.append(label(lx + 3, ly + 4.4, "RENVOIS", size=2.1, font=SERIF_SC, anchor="start", spacing=1.2))
    rows = [("remparts", "wall"), ("bati", "hatch"),
            ("jardins", "stipple"), ("eaux", "water"), ("monument", "mon")]
    for i, (txt, kind) in enumerate(rows):
        yy = ly + 9.0 + i * 5.0
        if kind == "wall":
            body.append(f'<path d="M{f(lx+3)} {f(yy)} H{f(lx+11)}" stroke="{INK}" stroke-width="0.5"/>')
            body.append(f'<rect x="{f(lx+6.4)}" y="{f(yy-1)}" width="2" height="2" fill="{PAPER}" stroke="{INK}" stroke-width="0.14"/>')
        elif kind == "hatch":
            body.append(f'<g>{hatch(Polygon([(lx+3, yy-1.6), (lx+11, yy-1.6), (lx+11, yy+1.2), (lx+3, yy+1.2)]), 0.85, 55, rnd, dash=0.45, width=0.08)}</g>')
        elif kind == "stipple":
            body.append(stipple(Polygon([(lx+3, yy-1.6), (lx+11, yy-1.6), (lx+11, yy+1.2), (lx+3, yy+1.2)]), 0.95, rnd, r=0.12))
        elif kind == "water":
            body.append(f'<path d="M{f(lx+3)} {f(yy-0.6)} q1.5 -1.2 3 0 q1.5 1.2 3 0 q1.5 -1.2 2 0" fill="none" stroke="{MID}" stroke-width="0.14"/>')
        else:
            body.append(f'<path d="M{f(lx+7)} {f(yy-1.5)} V{f(yy+1.3)} M{f(lx+5.2)} {f(yy)} H{f(lx+8.8)}" stroke="{INK}" stroke-width="0.34"/>')
        body.append(label(lx + 13, yy + 0.9, txt, size=1.6, font=ITAL, anchor="start",
                          fill=INK, spacing=0.12, style="italic", halo=True))

    # note marginale : ancrage monde
    m = spec["monde"]
    body.append(label(x0 + 1, y0 - 4.6, f"{spec['titre']}  ·  {m['lat']:.3f} N  {m['lon']:.3f} E",
                      size=1.58, font=SERIF, anchor="start", fill=MID, spacing=0.16, halo=True))
    body.append(label(x1 - 1, y0 - 4.6, f"graine {spec['seed']} · {n_tot} bâtiments", size=1.58,
                      font=SERIF, anchor="end", fill=MID, spacing=0.16, halo=True))

    body.append("</g></g>")  # derniere couche + clip

    stain_defs, stain_shapes = paper_stains(seed=spec["seed"], n=8)
    defs = (stain_defs + "".join(defs_extra) + '<clipPath id="cf"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath>'
            % (f(x0), f(y0), f(x1 - x0), f(y1 - y0)))

    svg = svg_doc("".join(body) + stain_shapes, defs=defs)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(svg, encoding="utf-8")
    overlap = lab.overlap_count()
    print(f"{out_path}: {len(svg)/1024:.0f} ko, {n_tot} batiments, labels={label_count}, "
          f"placed={lab.placed}, rejected={lab.rejected}, overlaps={overlap}, "
          f"underlays={lab.underlay_count}")
    return {
        "batiments": n_tot,
        "labels": label_count,
        "placed": lab.placed,
        "rejected": lab.rejected,
        "overlaps": overlap,
        "underlays": lab.underlay_count,
        "readability_rejects": lab.readability_rejects,
        "size": len(svg),
    }


def _pt_on(poly, a):
    """Point de l'enceinte dans la direction a (approx. par rayon)."""
    from shapely.geometry import LineString
    c = poly.centroid
    far = Point(c.x + math.cos(a) * 5000, c.y + math.sin(a) * 5000)
    inter = LineString([c, far]).intersection(poly.exterior)
    if inter.is_empty:
        return c.x, c.y
    g = inter.geoms[0] if hasattr(inter, "geoms") else inter
    return g.x, g.y


def _project(geom, s, px0, py0):
    """metres -> mm papier (y inverse)."""
    from shapely.ops import transform
    return transform(lambda x, y, z=None: (px0 + x * s, py0 - y * s), geom)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "out/plan.svg")
