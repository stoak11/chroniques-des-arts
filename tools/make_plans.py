#!/usr/bin/env python3
"""Génère des plans SVG déterministes pour les villes et forteresses de l'atlas."""

from __future__ import annotations

import hashlib
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ATLAS_DATA = ROOT / "data" / "atlas" / "lieux.json"
OUT_DIR = ROOT / "wiki" / "atlas"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_if_changed(path: Path, content: str) -> bool:
    new_bytes = content.encode("utf-8")
    if path.exists() and path.read_bytes() == new_bytes:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(new_bytes)
    return True


def hash_int(seed: str, modulo: int) -> int:
    digest = hashlib.sha1(seed.encode("utf-8")).hexdigest()
    return int(digest[:12], 16) % modulo


def clamp(value: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(maximum, value))


def arc_points(cx: float, cy: float, radius: float, a0: float, a1: float, steps: int = 3) -> list[tuple[float, float]]:
    points: list[tuple[float, float]] = []
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * (i / steps)
        points.append((cx + math.cos(t) * radius, cy + math.sin(t) * radius))
    return points


def polygon_path(points: list[tuple[float, float]]) -> str:
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in points)


def symbol_svg(art: str, cx: float, cy: float) -> str:
    art = (art or "").lower()
    if art == "sorcellerie":
        return f'<polygon points="{cx:.2f},{cy-14:.2f} {cx+12:.2f},{cy+14:.2f} {cx-12:.2f},{cy+14:.2f}" fill="none" stroke="#111" stroke-width="2"/>'
    if art == "lumineux":
        return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="11" fill="none" stroke="#111" stroke-width="2"/><line x1="{cx-16:.2f}" y1="{cy:.2f}" x2="{cx+16:.2f}" y2="{cy:.2f}" stroke="#111" stroke-width="2"/><line x1="{cx:.2f}" y1="{cy-16:.2f}" x2="{cx:.2f}" y2="{cy+16:.2f}" stroke="#111" stroke-width="2"/>'
    if art == "runique":
        return f'<rect x="{cx-11:.2f}" y="{cy-11:.2f}" width="22" height="22" fill="none" stroke="#111" stroke-width="2"/><line x1="{cx-11:.2f}" y1="{cy:.2f}" x2="{cx+11:.2f}" y2="{cy:.2f}" stroke="#111" stroke-width="2"/>'
    if art == "sang":
        return f'<path d="M {cx:.2f} {cy-13:.2f} C {cx+11:.2f} {cy-2:.2f}, {cx+8:.2f} {cy+9:.2f}, {cx:.2f} {cy+14:.2f} C {cx-8:.2f} {cy+9:.2f}, {cx-11:.2f} {cy-2:.2f}, {cx:.2f} {cy-13:.2f} Z" fill="none" stroke="#111" stroke-width="2"/>'
    if art == "astrologie":
        return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="11" fill="none" stroke="#111" stroke-width="2"/><circle cx="{cx:.2f}" cy="{cy:.2f}" r="3" fill="#111"/><path d="M {cx-16:.2f} {cy+8:.2f} L {cx+16:.2f} {cy-8:.2f}" stroke="#111" stroke-width="2"/>'
    if art == "eloquence":
        return f'<path d="M {cx-13:.2f} {cy+9:.2f} L {cx-3:.2f} {cy-11:.2f} L {cx+3:.2f} {cy-11:.2f} L {cx+13:.2f} {cy+9:.2f} Z" fill="none" stroke="#111" stroke-width="2"/>'
    if art == "naturel":
        return f'<path d="M {cx:.2f} {cy-13:.2f} C {cx+10:.2f} {cy-10:.2f}, {cx+11:.2f} {cy+1:.2f}, {cx:.2f} {cy+12:.2f} C {cx-11:.2f} {cy+1:.2f}, {cx-10:.2f} {cy-10:.2f}, {cx:.2f} {cy-13:.2f} Z" fill="none" stroke="#111" stroke-width="2"/>'
    if art == "tisserrand":
        return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="11" fill="none" stroke="#111" stroke-width="2"/><line x1="{cx-11:.2f}" y1="{cy-11:.2f}" x2="{cx+11:.2f}" y2="{cy+11:.2f}" stroke="#111" stroke-width="2"/><line x1="{cx+11:.2f}" y1="{cy-11:.2f}" x2="{cx-11:.2f}" y2="{cy+11:.2f}" stroke="#111" stroke-width="2"/>'
    return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="10" fill="none" stroke="#111" stroke-width="2"/>'


def make_city_svg(lieu: dict) -> str:
    city_id = lieu["id"]
    nom = lieu.get("nom", city_id)
    population = int(lieu.get("population") or 0)
    particularites = [p for p in lieu.get("particularites", []) if isinstance(p, str) and p.strip()]
    quartier_count = clamp(4 + population // 35000 + len(particularites) // 2, 5, 16)
    ring_count = 2 if population < 90000 else 3
    has_water = "port" in nom.lower() or any("quai" in p.lower() or "bassin" in p.lower() for p in particularites)

    width = 920
    height = 760
    cx = 410.0
    cy = 380.0
    outer_r = 250.0
    inner_r = 80.0
    ring_step = (outer_r - inner_r) / ring_count
    gate_labels = ["Porte du Nord", "Porte de l'Aube", "Porte du Midi", "Porte du Couchant"]
    gate_shift = hash_int(city_id + "-gates", 4)

    parts: list[str] = []
    parts.append('<?xml version="1.0" encoding="UTF-8"?>')
    parts.append(
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="Plan de {nom}">'
    )
    parts.append(f"<title>Plan de {nom}</title>")
    parts.append(
        "<defs>"
        '<pattern id="hachure" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        '<line x1="0" y1="0" x2="0" y2="8" stroke="#9a9a9a" stroke-width="1"/>'
        "</pattern>"
        "</defs>"
    )
    parts.append(f'<rect x="0" y="0" width="{width}" height="{height}" fill="#f8f5ec"/>')

    if has_water:
        river_y_offset = -60 + hash_int(city_id + "-river", 120)
        parts.append(
            f'<path d="M 35 {cy + river_y_offset:.2f} C 240 {cy - 130:.2f}, 520 {cy + 140:.2f}, 885 {cy + river_y_offset + 10:.2f}" '
            'fill="none" stroke="#3d3d3d" stroke-width="6" stroke-linecap="round" opacity="0.65"/>'
        )
        parts.append(
            f'<path d="M 40 {cy + river_y_offset + 18:.2f} C 240 {cy - 112:.2f}, 520 {cy + 158:.2f}, 885 {cy + river_y_offset + 28:.2f}" '
            'fill="none" stroke="#8f8f8f" stroke-width="1.5" stroke-dasharray="5 5"/>'
        )

    for ring in range(ring_count):
        r = inner_r + ring * ring_step
        parts.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="none" stroke="#111" stroke-width="2.2"/>')
    parts.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{outer_r:.2f}" fill="none" stroke="#111" stroke-width="3.0"/>')

    for i in range(4):
        angle = (math.pi / 2) * i + (math.pi / 2) * (gate_shift / 4.0)
        gx = cx + math.cos(angle) * outer_r
        gy = cy + math.sin(angle) * outer_r
        ix = cx + math.cos(angle) * (outer_r - 20)
        iy = cy + math.sin(angle) * (outer_r - 20)
        name = gate_labels[(i + gate_shift) % len(gate_labels)]
        parts.append(f'<line x1="{ix:.2f}" y1="{iy:.2f}" x2="{gx:.2f}" y2="{gy:.2f}" stroke="#111" stroke-width="4"/>')
        parts.append(f'<text x="{gx + 10:.2f}" y="{gy - 6:.2f}" font-size="13" fill="#111">{name}</text>')

    for i in range(quartier_count):
        angle = ((math.pi * 2) / quartier_count) * i + (hash_int(city_id + "-aoff", 360) / 360.0)
        ox = cx + math.cos(angle) * outer_r
        oy = cy + math.sin(angle) * outer_r
        ix = cx + math.cos(angle) * (inner_r - 8)
        iy = cy + math.sin(angle) * (inner_r - 8)
        parts.append(f'<line x1="{ix:.2f}" y1="{iy:.2f}" x2="{ox:.2f}" y2="{oy:.2f}" stroke="#555" stroke-width="1.4"/>')

    quartier_names = []
    for i in range(quartier_count):
        if i < len(particularites):
            quartier_names.append(f"Quartier {i + 1} — {particularites[i]}")
        else:
            quartier_names.append(f"Quartier {i + 1}")

    for i in range(quartier_count):
        a0 = (2 * math.pi / quartier_count) * i
        a1 = (2 * math.pi / quartier_count) * (i + 1)
        jitter = hash_int(f"{city_id}-jr-{i}", 12) - 6
        r_in = inner_r + ring_step * 0.55 + jitter
        r_out = inner_r + ring_step * 1.4 + jitter
        outer_arc = arc_points(cx, cy, r_out, a0, a1, 3)
        inner_arc = arc_points(cx, cy, r_in, a1, a0, 3)
        poly = outer_arc + inner_arc
        dense = hash_int(f"{city_id}-dense-{i}", 3) == 0
        fill = 'url(#hachure)' if dense else '#efebe0'
        qname = quartier_names[i]
        parts.append(
            f'<polygon points="{polygon_path(poly)}" fill="{fill}" stroke="#222" stroke-width="1.0" '
            f'aria-label="{qname}"><title>{qname}</title></polygon>'
        )

    main_building = particularites[0] if particularites else "Citadelle centrale"
    bx = cx - 24
    by = cy - 22
    parts.append(
        f'<a href="#edifice-principal" aria-label="Édifice principal: {main_building}">'
        f'<title>Édifice principal: {main_building}</title>'
        f'<rect x="{bx:.2f}" y="{by:.2f}" width="48" height="44" fill="#d7d0c0" stroke="#111" stroke-width="2.5"/>'
        "</a>"
    )
    parts.append(symbol_svg(lieu.get("art_dominant", ""), cx, cy))

    for i, thing in enumerate(particularites[:4]):
        angle = (2 * math.pi / 4) * i + (hash_int(city_id + "-poi-off", 360) / 180.0) * math.pi
        px = cx + math.cos(angle) * (inner_r + ring_step * 1.7)
        py = cy + math.sin(angle) * (inner_r + ring_step * 1.7)
        parts.append(
            f'<circle cx="{px:.2f}" cy="{py:.2f}" r="5.5" fill="#111"><title>{thing}</title></circle>'
            f'<text x="{px + 8:.2f}" y="{py - 8:.2f}" font-size="12" fill="#111">{thing}</text>'
        )

    parts.append('<g aria-label="Rose des vents">')
    parts.append('<circle cx="780" cy="120" r="42" fill="none" stroke="#111" stroke-width="2"/>')
    parts.append('<line x1="780" y1="74" x2="780" y2="166" stroke="#111" stroke-width="2"/>')
    parts.append('<line x1="734" y1="120" x2="826" y2="120" stroke="#111" stroke-width="2"/>')
    parts.append('<text x="775" y="67" font-size="13" fill="#111">N</text>')
    parts.append('<text x="776" y="182" font-size="13" fill="#111">S</text>')
    parts.append('<text x="721" y="124" font-size="13" fill="#111">O</text>')
    parts.append('<text x="833" y="124" font-size="13" fill="#111">E</text>')
    parts.append("</g>")

    scale_units = 300 + (population // 1000)
    parts.append('<g aria-label="Échelle">')
    parts.append('<line x1="680" y1="690" x2="860" y2="690" stroke="#111" stroke-width="4"/>')
    parts.append('<line x1="680" y1="684" x2="680" y2="696" stroke="#111" stroke-width="3"/>')
    parts.append('<line x1="770" y1="684" x2="770" y2="696" stroke="#111" stroke-width="3"/>')
    parts.append('<line x1="860" y1="684" x2="860" y2="696" stroke="#111" stroke-width="3"/>')
    parts.append(f'<text x="690" y="675" font-size="13" fill="#111">0 / {scale_units} pas / {scale_units * 2} pas</text>')
    parts.append("</g>")

    parts.append(f'<text x="52" y="70" font-size="28" fill="#111">{nom}</text>')
    parts.append(f'<text x="54" y="98" font-size="14" fill="#444">Population estimée: {population}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    data = read_json(ATLAS_DATA)
    lieux = data.get("lieux", [])
    city_like = [l for l in lieux if l.get("type") in {"ville", "forteresse"} and l.get("plan")]
    generated = 0
    unchanged = 0
    invalid = 0

    for lieu in city_like:
        rel_plan = lieu["plan"]
        dst = OUT_DIR / rel_plan
        svg = make_city_svg(lieu)
        try:
            ET.fromstring(svg)
        except ET.ParseError as exc:
            print(f"[ERREUR XML] {rel_plan}: {exc}")
            invalid += 1
            continue
        changed = write_if_changed(dst, svg)
        if changed:
            generated += 1
        else:
            unchanged += 1
        size = dst.stat().st_size if dst.exists() else len(svg.encode("utf-8"))
        if size >= 120_000:
            print(f"[ERREUR TAILLE] {rel_plan}: {size} octets (>= 120000)")
            invalid += 1

    print(f"plans visés: {len(city_like)}")
    print(f"plans écrits: {generated}")
    print(f"plans inchangés: {unchanged}")
    print(f"plans invalides: {invalid}")
    return 2 if invalid else 0


if __name__ == "__main__":
    raise SystemExit(main())
