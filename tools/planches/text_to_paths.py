"""Convertit les elements <text> SVG en <path> pour figer la typographie."""

from __future__ import annotations

import math
import re
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)

NUMBER_RE = re.compile(r"-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
TOKEN_RE = re.compile(r"[MmLlHhVvZz]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _tag(local: str) -> str:
    return f"{{{SVG_NS}}}{local}"


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def _parse_style_attr(value: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in value.split(";"):
        if ":" not in item:
            continue
        k, v = item.split(":", 1)
        out[k.strip()] = v.strip()
    return out


def _svg_length_to_float(value: str | None, default: float = 0.0) -> float:
    if not value:
        return default
    m = NUMBER_RE.search(value)
    return float(m.group(0)) if m else default


def _compact_path_d(d: str) -> str:
    def repl(match: re.Match[str]) -> str:
        num = float(match.group(0))
        txt = f"{num:.2f}".rstrip("0").rstrip(".")
        if txt in {"-0", ""}:
            return "0"
        return txt

    compact = NUMBER_RE.sub(repl, d)
    compact = re.sub(r"\s+", " ", compact).strip()
    return compact


def _split_families(value: str) -> list[str]:
    out: list[str] = []
    for part in value.split(","):
        p = part.strip().strip("\"'").strip()
        if p:
            out.append(p)
    return out


@dataclass
class FontFace:
    family: str
    style: str
    path: Path
    font: TTFont
    glyph_set: object
    cmap: dict[int, str]
    hmtx: dict[str, tuple[int, int]]
    upm: int


class FontResolver:
    def __init__(self) -> None:
        self._font_cache: dict[tuple[str, str], FontFace] = {}
        self._path_cache: dict[tuple[str, str], Path | None] = {}

    def resolve(self, family_list: list[str], style: str) -> FontFace:
        wanted_style = "Italic" if style.lower() == "italic" else "Regular"
        candidates = family_list + ["IM FELL English", "IM FELL English SC", "EB Garamond"]
        for fam in candidates:
            key = (fam, wanted_style)
            if key in self._font_cache:
                return self._font_cache[key]
            font_path = self._font_file(fam, wanted_style)
            if not font_path:
                continue
            tt = TTFont(font_path)
            face = FontFace(
                family=fam,
                style=wanted_style,
                path=font_path,
                font=tt,
                glyph_set=tt.getGlyphSet(),
                cmap=tt.getBestCmap() or {},
                hmtx=tt["hmtx"].metrics,
                upm=int(tt["head"].unitsPerEm),
            )
            self._font_cache[key] = face
            return face
        raise RuntimeError("Aucune police exploitable n'a ete trouvee pour convertir les textes.")

    def _font_file(self, family: str, style: str) -> Path | None:
        cache_key = (family, style)
        if cache_key in self._path_cache:
            return self._path_cache[cache_key]
        pattern = f"{family}:style={style}"
        try:
            resolved = subprocess.check_output(
                ["fc-match", "-f", "%{file}\n", pattern],
                text=True,
            ).strip()
        except Exception:
            resolved = ""
        if resolved:
            p = Path(resolved)
            if p.exists():
                self._path_cache[cache_key] = p
                return p
        self._path_cache[cache_key] = None
        return None


def _glyph_path(face: FontFace, ch: str) -> tuple[str, float]:
    gname = face.cmap.get(ord(ch))
    if gname is None:
        gname = face.cmap.get(ord("?")) or ".notdef"
    pen = SVGPathPen(face.glyph_set)
    face.glyph_set[gname].draw(pen)
    d = _compact_path_d(pen.getCommands())
    advance = float(face.hmtx.get(gname, (face.upm * 0.5, 0))[0])
    return d, advance


def _parse_polyline_path(d: str) -> list[tuple[float, float]]:
    tokens = TOKEN_RE.findall(d)
    pts: list[tuple[float, float]] = []
    i = 0
    cmd = None
    cx = 0.0
    cy = 0.0
    sx = 0.0
    sy = 0.0
    while i < len(tokens):
        tok = tokens[i]
        if tok.isalpha():
            cmd = tok
            i += 1
            if cmd in "Zz":
                pts.append((sx, sy))
                cx, cy = sx, sy
            continue
        if cmd is None:
            i += 1
            continue
        if cmd in ("M", "L"):
            x = float(tok)
            y = float(tokens[i + 1])
            i += 2
            cx, cy = x, y
            if cmd == "M":
                sx, sy = x, y
            pts.append((cx, cy))
        elif cmd in ("m", "l"):
            x = cx + float(tok)
            y = cy + float(tokens[i + 1])
            i += 2
            cx, cy = x, y
            if cmd == "m":
                sx, sy = x, y
            pts.append((cx, cy))
        elif cmd == "H":
            cx = float(tok)
            i += 1
            pts.append((cx, cy))
        elif cmd == "h":
            cx = cx + float(tok)
            i += 1
            pts.append((cx, cy))
        elif cmd == "V":
            cy = float(tok)
            i += 1
            pts.append((cx, cy))
        elif cmd == "v":
            cy = cy + float(tok)
            i += 1
            pts.append((cx, cy))
        else:
            i += 1
    return pts


def _polyline_metrics(points: list[tuple[float, float]]) -> tuple[list[float], float]:
    if len(points) < 2:
        return [0.0], 0.0
    cum = [0.0]
    total = 0.0
    for a, b in zip(points, points[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        total += seg
        cum.append(total)
    return cum, total


def _point_tangent(points: list[tuple[float, float]], cum: list[float], dist: float) -> tuple[float, float, float]:
    if len(points) < 2:
        x, y = points[0] if points else (0.0, 0.0)
        return x, y, 0.0
    total = cum[-1]
    d = max(0.0, min(dist, total))
    idx = 0
    for i in range(len(cum) - 1):
        if cum[i + 1] >= d:
            idx = i
            break
    a = points[idx]
    b = points[idx + 1]
    seg_len = max(cum[idx + 1] - cum[idx], 1e-9)
    t = (d - cum[idx]) / seg_len
    x = a[0] + (b[0] - a[0]) * t
    y = a[1] + (b[1] - a[1]) * t
    angle = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    return x, y, angle


def _copy_paint_attrs(src: ET.Element, dst: ET.Element) -> None:
    keep = (
        "fill",
        "stroke",
        "stroke-width",
        "stroke-linejoin",
        "stroke-linecap",
        "paint-order",
        "opacity",
    )
    style_raw = src.attrib.get("style", "")
    style_map = _parse_style_attr(style_raw) if style_raw else {}
    for key in keep:
        if key in src.attrib:
            dst.set(key, src.attrib[key])
        elif key in style_map:
            dst.set(key, style_map[key])


def _text_content(el: ET.Element) -> str:
    pieces: list[str] = []
    if el.text:
        pieces.append(el.text)
    for child in list(el):
        if child.text:
            pieces.append(child.text)
        if child.tail:
            pieces.append(child.tail)
    return "".join(pieces)


def _glyph_runs_linear(
    text: str,
    x: float,
    y: float,
    font_size: float,
    letter_spacing: float,
    anchor: str,
    face: FontFace,
) -> list[tuple[str, str]]:
    glyphs: list[tuple[str, float, float]] = []
    advances: list[float] = []
    scale = font_size / face.upm
    for ch in text:
        d, adv_units = _glyph_path(face, ch)
        adv = adv_units * scale
        advances.append(adv)
        glyphs.append((d, adv_units, adv))
    total = sum(advances) + max(0, len(glyphs) - 1) * letter_spacing
    if anchor == "middle":
        cx = x - total / 2
    elif anchor == "end":
        cx = x - total
    else:
        cx = x

    out: list[tuple[str, str]] = []
    for idx, (d, _, adv) in enumerate(glyphs):
        if d:
            transform = f"translate({cx:.2f} {y:.2f}) scale({scale:.6f} {-scale:.6f})"
            out.append((d, transform))
        cx += adv
        if idx != len(glyphs) - 1:
            cx += letter_spacing
    return out


def _glyph_runs_on_path(
    text: str,
    points: list[tuple[float, float]],
    start_offset: float,
    font_size: float,
    letter_spacing: float,
    face: FontFace,
) -> list[tuple[str, str]]:
    if len(points) < 2:
        return []
    scale = font_size / face.upm
    cum, _ = _polyline_metrics(points)
    cursor = 0.0
    out: list[tuple[str, str]] = []
    for idx, ch in enumerate(text):
        d, adv_units = _glyph_path(face, ch)
        adv = adv_units * scale
        px, py, angle = _point_tangent(points, cum, start_offset + cursor)
        if d:
            transform = (
                f"translate({px:.2f} {py:.2f}) rotate({angle:.2f}) "
                f"scale({scale:.6f} {-scale:.6f})"
            )
            out.append((d, transform))
        cursor += adv
        if idx != len(text) - 1:
            cursor += letter_spacing
    return out


def convert_svg_text_to_paths(svg_text: str) -> tuple[str, int]:
    root = ET.fromstring(svg_text)
    resolver = FontResolver()
    path_by_id: dict[str, str] = {}
    for el in root.iter():
        if _local_name(el.tag) != "path":
            continue
        pid = el.attrib.get("id")
        d = el.attrib.get("d")
        if pid and d:
            path_by_id[pid] = d

    converted = 0

    def visit(parent: ET.Element) -> None:
        nonlocal converted
        children = list(parent)
        for idx, child in enumerate(children):
            if _local_name(child.tag) != "text":
                visit(child)
                continue
            style_map = _parse_style_attr(child.attrib.get("style", ""))
            family_value = child.attrib.get("font-family", style_map.get("font-family", "IM FELL English"))
            families = _split_families(family_value)
            font_style = child.attrib.get("font-style", style_map.get("font-style", "normal"))
            font_size = _svg_length_to_float(child.attrib.get("font-size", style_map.get("font-size")), 2.0)
            letter_spacing = _svg_length_to_float(child.attrib.get("letter-spacing", style_map.get("letter-spacing")), 0.0)
            anchor = child.attrib.get("text-anchor", style_map.get("text-anchor", "start"))
            face = resolver.resolve(families, font_style)

            g = ET.Element(_tag("g"))
            _copy_paint_attrs(child, g)
            text_transform = child.attrib.get("transform")
            if text_transform:
                g.set("transform", text_transform)

            text_path = None
            for maybe in list(child):
                if _local_name(maybe.tag) == "textPath":
                    text_path = maybe
                    break
            if text_path is not None:
                href = text_path.attrib.get("href") or text_path.attrib.get(f"{{{XLINK_NS}}}href") or ""
                d = path_by_id.get(href.lstrip("#"), "")
                points = _parse_polyline_path(d)
                start_offset_attr = text_path.attrib.get("startOffset", "0")
                if start_offset_attr.strip().endswith("%"):
                    pct = _svg_length_to_float(start_offset_attr, 0.0) / 100.0
                    _, total_len = _polyline_metrics(points)
                    start_offset = total_len * pct
                else:
                    start_offset = _svg_length_to_float(start_offset_attr, 0.0)
                content = _text_content(text_path)
                for d_glyph, tr in _glyph_runs_on_path(
                    content,
                    points,
                    start_offset,
                    font_size,
                    letter_spacing,
                    face,
                ):
                    gp = ET.SubElement(g, _tag("path"))
                    gp.set("d", d_glyph)
                    gp.set("transform", tr)
            else:
                x = _svg_length_to_float(child.attrib.get("x"), 0.0)
                y = _svg_length_to_float(child.attrib.get("y"), 0.0)
                content = _text_content(child)
                for d_glyph, tr in _glyph_runs_linear(
                    content,
                    x,
                    y,
                    font_size,
                    letter_spacing,
                    anchor,
                    face,
                ):
                    gp = ET.SubElement(g, _tag("path"))
                    gp.set("d", d_glyph)
                    gp.set("transform", tr)

            parent.remove(child)
            parent.insert(idx, g)
            converted += 1

    visit(root)
    out = ET.tostring(root, encoding="unicode")
    return out, converted
