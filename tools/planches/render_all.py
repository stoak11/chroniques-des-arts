#!/usr/bin/env python3
"""Rend les 21 planches atlas (11 villes/forteresses + 10 zones) de facon deterministe."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import subprocess
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

import cairosvg

from carte_zone import main as render_zone
from plan_ville import main as render_ville
from text_to_paths import convert_svg_text_to_paths

ROOT = Path(__file__).resolve().parents[2]
LIEUX_PATH = ROOT / "data" / "atlas" / "lieux.json"
WORLD_PATH = ROOT / "data" / "simulation" / "world.json"
FOUNDATIONS_PATH = ROOT / "00-foundations.md"
GEOM_DIR = ROOT / "data" / "atlas" / "geometrie"
OUT_SVG_DIR = ROOT / "wiki" / "atlas" / "plans"
APERCUS_DATA = ROOT / "data" / "atlas" / "apercus"
APERCUS_WIKI = ROOT / "wiki" / "atlas" / "apercus"


def stable_seed(text: str) -> int:
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16) % 90000 + 1000


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )


def slug(s: str) -> str:
    txt = unicodedata.normalize("NFKD", s.lower())
    return "".join(ch for ch in txt if ch.isalnum() or ch in {" ", "-", "_"}).strip()


def to_world_coords(lieu: dict) -> dict:
    return {
        "lon": round((lieu["carte"]["x"] / 100.0) * 8.5, 4),
        "lat": round(40.0 + (lieu["carte"]["y"] / 100.0) * 10.0, 4),
        "systeme": "coordonnees-monde v1",
    }


def source_context(lieu: dict, foundations_text: str) -> str:
    bag = [lieu.get("nom", ""), lieu.get("region", ""), lieu.get("source_codex", "")]
    for p in lieu.get("particularites", []):
        bag.append(str(p))
    for x in lieu.get("lieux_remarquables", []):
        bag.append(str(x.get("nom", "")))
    text = " ".join(bag)
    idx = foundations_text.lower().find(lieu.get("nom", "").split(",")[0].lower())
    if idx != -1:
        text += " " + foundations_text[max(0, idx - 600): idx + 600]
    return text.lower()


def world_region_profile(lieu: dict, world: dict) -> dict:
    region_key = slug(str(lieu.get("region", "")))
    best = None
    for reg in world.get("regions", []):
        token = f"{slug(str(reg.get('id', '')))} {slug(str(reg.get('nom', '')))}"
        score = 0
        for part in region_key.split("-"):
            if part and part in token:
                score += 1
        if best is None or score > best[0]:
            best = (score, reg)
    return dict(best[1]) if best else {}


def pick_names(base: list[str], extra: list[str], count: int, rnd: random.Random) -> list[str]:
    merged = []
    for x in base + extra:
        x = x.strip()
        if x and x not in merged:
            merged.append(x)
    if not merged:
        merged = ["Haut Quartier", "Marches", "Bas Faubourg"]
    if len(merged) >= count:
        rnd.shuffle(merged)
        return merged[:count]
    while len(merged) < count:
        merged.append(f"{merged[len(merged) % max(1, len(merged))]} {len(merged) + 1}")
    return merged


def city_target_buildings(pop: int, lieu_type: str, profile: dict) -> int:
    militarisme = float(profile.get("militarisme", 0.55))
    ouverture = float(profile.get("ouverture", 0.55))
    facteur = 0.0165 + 0.004 * ouverture - 0.002 * militarisme
    facteur = max(0.012, min(0.023, facteur))
    target = int(pop * facteur)
    if pop >= 250_000:
        target = int(target * 0.655)
    if pop >= 120_000:
        target = max(1500, target)
    if lieu_type == "forteresse":
        target = int(target * 0.88)
    return max(380, min(5000, target))


def ensure_city_geometry(lieu: dict, world: dict, foundations_text: str) -> dict:
    seed = stable_seed(lieu["id"])
    rnd = random.Random(seed + 17)
    pop = int(lieu.get("population") or 0)
    profile = world_region_profile(lieu, world)
    contexte = source_context(lieu, foundations_text)

    target = city_target_buildings(pop, lieu["type"], profile)
    avg_density = 0.47
    area_m2 = target * 260.0 / avg_density
    radius = int(max(420, min(980, math.sqrt(area_m2 / math.pi))))
    r1 = int(radius * 0.36)
    r2 = int(radius * 0.69)
    r3 = radius

    has_water = any(k in contexte for k in ("port", "quai", "darse", "canal", "riviere", "rivage", "mer"))
    is_mountain = any(k in contexte for k in ("col", "mont", "falaise", "chaine", "ravin"))
    is_marsh = any(k in contexte for k in ("marais", "delta", "vase", "lagune"))
    river_name = "la Rivière Haute"
    if "darse" in contexte or "port" in contexte:
        river_name = "Canal de la Darse"
    elif "sel" in contexte:
        river_name = "le Fleuve de Sel"
    elif "vent" in contexte:
        river_name = "le Courant Noir"
    elif lieu["nom"]:
        river_name = f"la Rivière de {lieu['nom'].split(',')[0].replace('La ', '').replace('Le ', '')}"
    river_width = 28 + (seed % 34)
    if has_water:
        river_width += 18

    tours_1 = max(8, int(10 + math.sqrt(pop) / 20))
    tours_2 = max(12, int(14 + math.sqrt(pop) / 15))
    tours_3 = max(7, int(8 + math.sqrt(pop) / 40))
    if lieu["type"] == "forteresse":
        tours_1 += 2
        tours_2 += 2

    dens_inner = 0.70 if pop > 100_000 else 0.64
    dens_mid = 0.53 if pop > 80_000 else 0.47
    dens_outer = 0.33 if pop > 60_000 else 0.28
    if lieu["type"] == "forteresse":
        dens_outer -= 0.04

    base_quartiers = max(4, min(10, int(3 + pop / 35000)))
    quartiers_noms = [x["nom"] for x in lieu.get("lieux_remarquables", []) if x.get("type") == "quartier"]
    quartiers_noms += [x.title() for x in lieu.get("particularites", [])]
    quartiers_noms += [
        "Haute-Cour",
        "Marches",
        "Halles",
        "Ateliers",
        "Faubourg des Veilleurs",
        "Quartier du Port",
        "Rempart Neuf",
        "Bastide des Forges",
    ]
    quartiers_noms = pick_names([], quartiers_noms, base_quartiers, rnd)

    quartiers = []
    for i, nom in enumerate(quartiers_noms):
        angle = int((360 / base_quartiers) * i + rnd.uniform(-10, 10)) % 360
        rr = int(r1 + (r3 - r1) * (0.18 + 0.72 * (i / max(1, base_quartiers - 1))))
        a = math.radians(angle)
        quartiers.append(
            {
                "nom": nom,
                "angle": angle,
                "r": rr,
                "importance": max(3, 10 - i),
                "anchor": {"x": round(rr * math.cos(a), 2), "y": round(rr * math.sin(a), 2), "angle": 0},
            }
        )

    monuments_noms = [x["nom"] for x in lieu.get("lieux_remarquables", []) if x.get("type") != "quartier"]
    monuments_noms += [x.title() for x in lieu.get("particularites", [])]
    monuments_noms = pick_names(
        ["Place Haute", "Tour de Guet", "Grand Portique", "Temple Civil"],
        monuments_noms,
        max(4, min(7, base_quartiers - 1)),
        rnd,
    )
    rems = []
    for i, nom in enumerate(monuments_noms):
        angle = int((seed * (i + 3)) % 360)
        rr = int(r1 * 0.7 + (r2 - r1) * rnd.uniform(0.1, 0.9))
        a = math.radians(angle)
        rems.append(
            {
                "nom": nom,
                "angle": angle,
                "r": rr,
                "importance": max(2, 9 - i),
                "anchor": {"x": round(rr * math.cos(a), 2), "y": round(rr * math.sin(a), 2), "angle": 0},
            }
        )

    portes_base = [
        "Porte du Nord",
        "Porte de l'Aube",
        "Porte des Halles",
        "Porte du Couchant",
        "Porte des Forges",
        "Porte du Pont",
        "Porte des Pèlerins",
        "Porte Neuve",
        "Porte des Étendards",
        "Porte de la Rivière",
    ]
    portes_plus = [x["nom"] for x in lieu.get("lieux_remarquables", []) if x.get("type") == "porte"]
    portes_noms = pick_names(portes_base, portes_plus, 10, rnd)
    geologie_type = "plaine"
    geologie_accident = "colline fortifiee"
    if is_mountain:
        geologie_type = "montagne"
        geologie_accident = "falaise"
    elif is_marsh or has_water:
        geologie_type = "littoral"
        geologie_accident = "marais"

    return {
        "id": lieu["id"],
        "titre": lieu["nom"].upper().replace("LA ", "").replace("LE ", ""),
        "sous_titre": f"Plan de {lieu['nom']}",
        "figure": f"Pl. {seed % 90 + 10:02d}",
        "seed": seed,
        "echelle_denom": 11000 if pop > 140000 else 13000,
        "monde": to_world_coords(lieu),
        "rayon_m": r3,
        "densite_ceintures": [round(dens_inner, 3), round(dens_mid, 3), round(max(0.20, dens_outer), 3)],
        "riviere": {
            "azimut_deg": (seed % 320) + 20,
            "largeur_m": river_width,
            "nom": river_name,
        },
        "enceintes": [
            {
                "nom": "Noyau",
                "r": r1,
                "tours": tours_1,
                "portes": [18, 102, 192, 278],
                "hachure_mm": 0.82,
            },
            {
                "nom": "Ville close",
                "r": r2,
                "tours": tours_2,
                "portes": [46, 134, 224, 314],
                "hachure_mm": 1.08,
            },
            {
                "nom": "Faubourgs",
                "r": r3,
                "tours": tours_3,
                "portes": [8, 74, 152, 236, 310],
                "hachure_mm": 1.42,
            },
        ],
        "toponymes": {
            "quartiers": quartiers,
            "remarquables": rems,
            "portes": [{"nom": n, "importance": 6 - (i % 3)} for i, n in enumerate(portes_noms)],
        },
        "geologie": {
            "type": geologie_type,
            "accident": geologie_accident,
        },
    }


def ensure_zone_geometry(lieu: dict, world: dict, foundations_text: str) -> dict:
    seed = stable_seed(lieu["id"])
    rnd = random.Random(seed + 53)
    profile = world_region_profile(lieu, world)
    contexte = source_context(lieu, foundations_text)

    montagne = any(k in contexte for k in ("col", "chaine", "mont", "falaise", "ravin"))
    desert = any(k in contexte for k in ("desert", "dune", "sel", "aride"))
    forets = any(k in contexte for k in ("foret", "bois", "liane", "canop", "resine"))
    littoral = any(k in contexte for k in ("darse", "mer", "marin", "port", "delta"))

    altitude = 2900 if montagne else 2100
    if desert:
        altitude = max(1700, altitude - 300)
    if forets:
        altitude = max(1800, altitude - 120)

    extent = [24000 + (seed % 4000), 32000 + ((seed // 3) % 5000)]
    cols_nb = 3 if montagne else 2
    cols_nb += 1 if "route" in contexte else 0
    cols_nb = max(2, min(3, cols_nb))
    cols_names = [x["nom"] for x in lieu.get("lieux_remarquables", [])]
    cols_names = pick_names(["Col des Veilleurs", "Pas Haut", "Col du Guet", "Col de l'Aube"], cols_names, cols_nb, rnd)

    cols = []
    for nom in cols_names:
        cols.append(
            {
                "nom": nom,
                "x": round(0.22 + 0.58 * rnd.random(), 3),
                "y": round(0.22 + 0.58 * rnd.random(), 3),
                "alt": int(1100 + (altitude - 450) * (0.3 + 0.7 * rnd.random())),
            }
        )

    bois = []
    if forets or not desert:
        bois_count = 2 if forets else 1
        for i in range(bois_count):
            bois.append(
                {
                    "nom": f"Bois {i + 1} de {lieu['nom'].split(' ')[0]}",
                    "x": round(0.18 + 0.64 * rnd.random(), 3),
                    "y": round(0.18 + 0.64 * rnd.random(), 3),
                    "rx": round(0.06 + 0.07 * rnd.random(), 3),
                    "ry": round(0.05 + 0.06 * rnd.random(), 3),
                }
            )

    cours_eau = []
    if not desert or littoral:
        n_riv = 2 if (montagne or littoral) else 1
        for i in range(n_riv):
            sx = round(0.22 + 0.32 * rnd.random(), 3)
            sy = round(0.18 + 0.26 * rnd.random(), 3)
            ex = round(0.66 + 0.26 * rnd.random(), 3)
            ey = round(0.70 + 0.24 * rnd.random(), 3)
            cours_eau.append(
                {
                    "nom": f"Rivière {i + 1} de {lieu['nom'].split(' ')[0]}",
                    "source": [sx, sy],
                    "embouchure": [ex, ey],
                    "delta": bool(littoral and i == 0),
                }
            )

    lieux_noms = [x.title() for x in lieu.get("particularites", [])]
    lieux_noms += [x["nom"] for x in lieu.get("lieux_remarquables", [])]
    lieux_noms = pick_names([lieu["nom"], "Relais Haut", "Camp de Route"], lieux_noms, 4, rnd)
    lieux = [
        {"nom": lieux_noms[0], "x": 0.80, "y": 0.90, "type": "texte"},
        {"nom": lieux_noms[1], "x": 0.31, "y": 0.40, "type": "tour"},
        {"nom": lieux_noms[2], "x": 0.66, "y": 0.60, "type": "texte"},
        {"nom": lieux_noms[3], "x": 0.72, "y": 0.46, "type": "ville" if littoral else "texte"},
    ]

    relief = [
        {"type": "crest", "x": 0.34, "y": 0.62, "h": int(altitude * 0.9), "sx": 0.10, "sy": 0.30, "rot": -28},
        {"type": "crest", "x": 0.62, "y": 0.30, "h": int(altitude * 0.82), "sx": 0.09, "sy": 0.26, "rot": 22},
        {"type": "peak", "x": 0.42, "y": 0.44, "h": altitude, "sx": 0.06, "sy": 0.06},
        {"type": "peak", "x": 0.20, "y": 0.24, "h": int(altitude * 0.68), "sx": 0.07, "sy": 0.07},
        {"type": "plain", "x": 0.72, "y": 0.82, "h": 120 if not montagne else 260, "sx": 0.16, "sy": 0.10},
    ]
    if desert:
        relief.append({"type": "dune", "x": 0.54, "y": 0.74, "h": 210, "sx": 0.20, "sy": 0.12, "rot": 6})

    return {
        "id": lieu["id"],
        "titre": lieu["nom"].upper(),
        "sous_titre": f"Carte de {lieu['nom']}",
        "figure": f"Pl. {seed % 90 + 10:02d}",
        "seed": seed,
        "echelle_denom": 250000,
        "monde": to_world_coords(lieu),
        "etendue_m": extent,
        "alt_max_m": altitude,
        "relief": relief,
        "cols": cols,
        "cours_eau": cours_eau,
        "bois": bois,
        "lieux": lieux,
        "toponymes": {
            "cols": [{"nom": c["nom"], "x": c["x"], "y": c["y"], "alt": c["alt"], "importance": 9} for c in cols],
            "bois": [{"nom": b["nom"], "x": b["x"], "y": b["y"], "rx": b["rx"], "ry": b["ry"], "importance": 8} for b in bois],
            "cours_eau": [
                {
                    "nom": ce["nom"],
                    "source": ce["source"],
                    "embouchure": ce["embouchure"],
                    "delta": ce.get("delta", False),
                    "importance": 7,
                }
                for ce in cours_eau
            ],
            "lieux": [{"nom": li["nom"], "x": li["x"], "y": li["y"], "type": li["type"], "importance": 6} for li in lieux],
        },
        "profil_region": {
            "stabilite": round(float(profile.get("stabilite", 0.0)), 3),
            "militarisme": round(float(profile.get("militarisme", 0.0)), 3),
            "ouverture": round(float(profile.get("ouverture", 0.0)), 3),
        },
    }


def ensure_geometry_files(lieux: list[dict], world: dict, foundations_text: str) -> None:
    for lieu in lieux:
        path = GEOM_DIR / f"{lieu['id']}.json"
        desired = (
            ensure_city_geometry(lieu, world, foundations_text)
            if lieu["type"] in {"ville", "forteresse"}
            else ensure_zone_geometry(lieu, world, foundations_text)
        )
        if not path.exists() or read_json(path) != desired:
            write_json(path, desired)


def render_svg(geom_path: Path, lieu_type: str, out_svg: Path):
    if lieu_type in {"ville", "forteresse"}:
        return render_ville(str(geom_path), str(out_svg))
    return render_zone(str(geom_path), str(out_svg))


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parse_style(value: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in value.split(";"):
        if ":" not in item:
            continue
        k, v = item.split(":", 1)
        out[k.strip()] = v.strip()
    return out


def text_halo_coverage(svg_text: str) -> tuple[int, int]:
    root = ET.fromstring(svg_text)
    total = 0
    halo_ok = 0
    for el in root.iter():
        if not el.tag.endswith("text"):
            continue
        total += 1
        style = _parse_style(el.attrib.get("style", ""))
        stroke = el.attrib.get("stroke", style.get("stroke", ""))
        paint = el.attrib.get("paint-order", style.get("paint-order", ""))
        sw = el.attrib.get("stroke-width", style.get("stroke-width", "0"))
        try:
            width_ok = float(sw or 0) >= 0.85
        except ValueError:
            width_ok = False
        if stroke and stroke.lower() != "none" and "stroke" in paint and width_ok:
            halo_ok += 1
    return total, halo_ok


def scale_gap_min_mm(svg_text: str) -> float:
    root = ET.fromstring(svg_text)
    vals = []
    for el in root.iter():
        if not el.tag.endswith("g"):
            continue
        v = el.attrib.get("data-scale-min-gap-mm")
        if v is None:
            continue
        try:
            vals.append(float(v))
        except ValueError:
            continue
    return min(vals) if vals else 0.0


def prune_outputs(expected_ids: set[str]) -> None:
    for base, ext in ((OUT_SVG_DIR, ".svg"), (APERCUS_DATA, ".png"), (APERCUS_WIKI, ".png")):
        if not base.exists():
            continue
        for item in base.glob(f"*{ext}"):
            if item.stem not in expected_ids:
                item.unlink()


def run(only: str | None = None) -> int:
    lieux = sorted(read_json(LIEUX_PATH)["lieux"], key=lambda item: item["id"])
    all_ids = {x["id"] for x in lieux}
    if only:
        lieux = [x for x in lieux if x["id"] == only]
        if not lieux:
            raise SystemExit(f"id inconnu: {only}")

    world = read_json(WORLD_PATH)
    foundations_text = FOUNDATIONS_PATH.read_text(encoding="utf-8")

    ensure_geometry_files(lieux, world, foundations_text)
    OUT_SVG_DIR.mkdir(parents=True, exist_ok=True)
    APERCUS_DATA.mkdir(parents=True, exist_ok=True)
    APERCUS_WIKI.mkdir(parents=True, exist_ok=True)
    if only is None:
        prune_outputs(all_ids)

    print("fc-match regular :", subprocess.check_output(["fc-match", "IM FELL English"], text=True).strip())
    print("fc-match italic  :", subprocess.check_output(["fc-match", "IM FELL English:style=Italic"], text=True).strip())
    print("fc-match smallcap:", subprocess.check_output(["fc-match", "IM FELL English SC"], text=True).strip())

    stats = {}
    hashes_first = {}
    hashes_second = {}
    text_left = {}
    halo_fail = []

    for render_pass in (1, 2):
        for lieu in lieux:
            geom = GEOM_DIR / f"{lieu['id']}.json"
            out_svg = OUT_SVG_DIR / f"{lieu['id']}.svg"
            st = render_svg(geom, lieu["type"], out_svg)
            svg_text = out_svg.read_text(encoding="utf-8")
            total_text, halo_text = text_halo_coverage(svg_text)
            svg_paths, converted = convert_svg_text_to_paths(svg_text)
            out_svg.write_text(svg_paths, encoding="utf-8")
            ET.parse(out_svg)
            text_count = svg_paths.count("<text")

            if render_pass == 1:
                stats[lieu["id"]] = st
                hashes_first[lieu["id"]] = file_hash(out_svg)
                text_left[lieu["id"]] = text_count
                if total_text and halo_text != total_text:
                    halo_fail.append((lieu["id"], halo_text, total_text))
                png_bytes = cairosvg.svg2png(
                    bytestring=svg_paths.encode("utf-8"),
                    output_width=2480,
                    output_height=3508,
                )
                (APERCUS_DATA / f"{lieu['id']}.png").write_bytes(png_bytes)
                (APERCUS_WIKI / f"{lieu['id']}.png").write_bytes(png_bytes)
                print(f"{lieu['id']}: textes->traces={converted}, text_restants={text_count}")
            else:
                hashes_second[lieu["id"]] = file_hash(out_svg)

    mismatches = [k for k in hashes_first if hashes_first[k] != hashes_second[k]]
    label_fail = []
    overlap_fail = []
    text_fail = [k for k, n in text_left.items() if n != 0]
    weight_fail = []
    scale_gap_fail = []
    readability_fail = []
    city_buildings = {}

    for lieu in lieux:
        lid = lieu["id"]
        st = stats.get(lid) or {}
        min_labels = 8 if lieu["type"] in {"ville", "forteresse"} else 5
        if int(st.get("labels", 0)) < min_labels:
            label_fail.append(lid)
        if int(st.get("overlaps", -1)) != 0:
            overlap_fail.append(lid)
        if int(st.get("readability_rejects", 0)) != 0:
            readability_fail.append(lid)
        if lieu["type"] in {"ville", "forteresse"}:
            city_buildings[lid] = int(st.get("batiments", 0))
        sz = (OUT_SVG_DIR / f"{lid}.svg").stat().st_size
        if lieu["type"] in {"ville", "forteresse"} and sz > 2_500_000:
            weight_fail.append((lid, sz))
        if lieu["type"] == "zone" and sz > 1_000_000:
            weight_fail.append((lid, sz))
        scale_gap = scale_gap_min_mm((OUT_SVG_DIR / f"{lid}.svg").read_text(encoding="utf-8"))
        if scale_gap < 1.5:
            scale_gap_fail.append((lid, scale_gap))

    print(f"planches_rendues: {len(lieux)}")
    print(f"determinism_mismatches: {len(mismatches)}")
    print(f"labels_insuffisants: {len(label_fail)}")
    print(f"overlap_failures: {len(overlap_fail)}")
    print(f"text_non_converti: {len(text_fail)}")
    print(f"weight_failures: {len(weight_fail)}")
    print(f"halo_failures: {len(halo_fail)}")
    print(f"scale_gap_failures: {len(scale_gap_fail)}")
    print(f"readability_failures: {len(readability_fail)}")
    for lid in sorted(city_buildings):
        print(f"batiments[{lid}]={city_buildings[lid]}")

    if mismatches:
        print("hash_mismatch:", ", ".join(mismatches))
    if label_fail:
        print("labels_trop_faibles:", ", ".join(label_fail))
    if overlap_fail:
        print("overlaps_non_zero:", ", ".join(overlap_fail))
    if text_fail:
        print("text_restants:", ", ".join(text_fail))
    if weight_fail:
        print("poids_excessifs:", ", ".join(f"{a}:{b}" for a, b in weight_fail))
    if halo_fail:
        print("halo_incomplet:", ", ".join(f"{a}:{b}/{c}" for a, b, c in halo_fail))
    if scale_gap_fail:
        print("echelle_chevauchee:", ", ".join(f"{a}:{b:.2f}mm" for a, b in scale_gap_fail))
    if readability_fail:
        print("lisibilite_insuffisante:", ", ".join(readability_fail))

    return 1 if (mismatches or label_fail or overlap_fail or text_fail or weight_fail
                 or halo_fail or scale_gap_fail or readability_fail) else 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rendu deterministe des planches atlas.")
    parser.add_argument("--only", help="Rend un unique lieu par id")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    raise SystemExit(run(only=args.only))
