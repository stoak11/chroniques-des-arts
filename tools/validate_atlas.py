#!/usr/bin/env python3
"""Validation structurelle de l'atlas des lieux."""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ATLAS_DATA = ROOT / "data" / "atlas" / "lieux.json"
SCENARIO_PATHS = [
    ROOT / "data" / "sim" / "scenarios.json",
    ROOT / "data" / "simulation" / "scenarios.json",
]
WORLD_PATHS = [
    ROOT / "data" / "simulation" / "world.json",
    ROOT / "data" / "sim" / "world.json",
]
WIKI_ATLAS = ROOT / "wiki" / "atlas"
GEOM_DIR = ROOT / "data" / "atlas" / "geometrie"
GENERATED_PLANS = WIKI_ATLAS / "plans"
APERCUS_DIR = WIKI_ATLAS / "apercus"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def collect_years(node, out: set[int]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            low = str(key).lower()
            if low in {"annee", "year"} and isinstance(value, int):
                out.add(value)
            collect_years(value, out)
    elif isinstance(node, list):
        for item in node:
            collect_years(item, out)


def collect_regions(node) -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        for key, value in node.items():
            low = str(key).lower()
            if low in {"id", "slug", "region", "name", "nom"} and isinstance(value, str):
                found.add(value)
            if low in {"regions", "factions"} and isinstance(value, list):
                for item in value:
                    if isinstance(item, str):
                        found.add(item)
                    elif isinstance(item, dict):
                        for k in ("id", "slug", "name", "nom", "region"):
                            v = item.get(k)
                            if isinstance(v, str):
                                found.add(v)
            found.update(collect_regions(value))
    elif isinstance(node, list):
        for item in node:
            found.update(collect_regions(item))
    return found


def load_first_existing(paths: list[Path]) -> tuple[Path | None, dict | None]:
    for path in paths:
        if path.exists():
            return path, read_json(path)
    return None, None


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    if not ATLAS_DATA.exists():
        print(f"[ERREUR] Fichier atlas manquant: {ATLAS_DATA}")
        return 2

    data = read_json(ATLAS_DATA)
    lieux = data.get("lieux", [])
    if not isinstance(lieux, list):
        print("[ERREUR] `lieux` doit être une liste.")
        return 2

    scenario_path, scenario_data = load_first_existing(SCENARIO_PATHS)
    scenario_years: set[int] = set()
    if scenario_data is not None:
        collect_years(scenario_data, scenario_years)
    else:
        warnings.append("scénario canon introuvable: vérification des années impossible")

    world_path, world_data = load_first_existing(WORLD_PATHS)
    world_regions: set[str] = set()
    if world_data is not None:
        world_regions = {r.strip() for r in collect_regions(world_data) if isinstance(r, str) and r.strip()}
    else:
        warnings.append("world.json introuvable: vérification des régions ignorée")

    ids: set[str] = set()
    regions_seen: set[str] = set()
    city_plan_count = 0
    plan_count = 0
    zones = 0
    city_or_fort = 0

    for idx, lieu in enumerate(lieux):
        lid = str(lieu.get("id", "")).strip()
        if not lid:
            errors.append(f"lieu[{idx}] id manquant")
            continue
        if lid in ids:
            errors.append(f"{lid}: id dupliqué")
        ids.add(lid)

        region = str(lieu.get("region", "")).strip()
        if not region:
            errors.append(f"{lid}: region manquante")
        else:
            regions_seen.add(region)
            if world_regions and region not in world_regions:
                warnings.append(f"{lid}: region `{region}` absente de {world_path}")

        carte = lieu.get("carte", {})
        x = carte.get("x")
        y = carte.get("y")
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            errors.append(f"{lid}: carte.x / carte.y doivent être numériques")
        else:
            if not (0 <= float(x) <= 100):
                errors.append(f"{lid}: carte.x hors bornes 0..100 ({x})")
            if not (0 <= float(y) <= 100):
                errors.append(f"{lid}: carte.y hors bornes 0..100 ({y})")

        ltype = str(lieu.get("type", "")).strip()
        if ltype in {"ville", "forteresse"}:
            city_or_fort += 1
        if ltype == "zone":
            zones += 1

        geom_path = GEOM_DIR / f"{lid}.json"
        if geom_path.exists():
            plan_path = GENERATED_PLANS / f"{lid}.svg"
            if not plan_path.exists():
                errors.append(f"{lid}: planche gravure attendue introuvable ({plan_path})")
            else:
                plan_count += 1
                if ltype in {"ville", "forteresse"}:
                    city_plan_count += 1
                try:
                    tree = ET.parse(plan_path)
                except ET.ParseError as exc:
                    errors.append(f"{lid}: plan SVG invalide ({plan_path.name}) -> {exc}")
                    tree = None
                if tree is not None:
                    svg_text = plan_path.read_text(encoding="utf-8")
                    if "<text" in svg_text:
                        errors.append(f"{lid}: texte non converti en tracés dans {plan_path.name}")
                    root = tree.getroot()
                    for el in root.iter():
                        if not str(el.tag).endswith("g"):
                            continue
                        gap = el.attrib.get("data-scale-min-gap-mm")
                        if gap is None:
                            continue
                        try:
                            if float(gap) < 1.5:
                                errors.append(f"{lid}: échelle illisible (écart mini {float(gap):.2f} mm < 1.5 mm)")
                        except ValueError:
                            errors.append(f"{lid}: attribut d'échelle invalide ({gap})")
                size = plan_path.stat().st_size
                if ltype in {"ville", "forteresse"} and size > 2_500_000:
                    errors.append(f"{lid}: plan de ville trop lourd ({size} octets > 2500000)")
                if ltype == "zone" and size >= 1_000_000:
                    errors.append(f"{lid}: carte de zone trop lourde ({size} octets >= 1000000)")
        else:
            plan_rel = lieu.get("plan")
            if isinstance(plan_rel, str) and plan_rel.strip():
                plan_path = WIKI_ATLAS / plan_rel
                if not plan_path.exists():
                    errors.append(f"{lid}: plan référencé introuvable ({plan_rel})")
                else:
                    plan_count += 1
                    if ltype in {"ville", "forteresse"}:
                        city_plan_count += 1
                    try:
                        ET.parse(plan_path)
                    except ET.ParseError as exc:
                        errors.append(f"{lid}: plan SVG invalide ({plan_rel}) -> {exc}")

        vue_rel = lieu.get("vue")
        if isinstance(vue_rel, str) and vue_rel.strip():
            vue_path = WIKI_ATLAS / vue_rel
            if not vue_path.exists():
                warnings.append(f"{lid}: vue absente ({vue_rel})")

        for j, item in enumerate(lieu.get("lieux_remarquables", [])):
            nom = str(item.get("nom", "")).strip() if isinstance(item, dict) else ""
            if not nom:
                errors.append(f"{lid}: lieux_remarquables[{j}] nom vide")

        for j, evt in enumerate(lieu.get("evenements_lies", [])):
            annee = evt.get("annee") if isinstance(evt, dict) else None
            if not isinstance(annee, int):
                errors.append(f"{lid}: evenements_lies[{j}].annee non entier")
            elif scenario_years and annee not in scenario_years:
                warnings.append(f"{lid}: année {annee} absente du scénario canon ({scenario_path})")

    if len(lieux) < 18:
        errors.append(f"couverture insuffisante: {len(lieux)} lieux (< 18)")
    if len(regions_seen) < 13:
        errors.append(f"couverture insuffisante: {len(regions_seen)} régions/factions (< 13)")
    if city_or_fort < 8:
        errors.append(f"couverture insuffisante: {city_or_fort} villes/forteresses (< 8)")
    if zones < 8:
        errors.append(f"couverture insuffisante: {zones} zones (< 8)")
    if city_plan_count < 10:
        errors.append(f"couverture insuffisante: {city_plan_count} plans référencés (< 10)")
    if plan_count < 21:
        errors.append(f"couverture insuffisante: {plan_count} planches (< 21)")
    svg_count = len(list(GENERATED_PLANS.glob("*.svg"))) if GENERATED_PLANS.exists() else 0
    png_count = len(list(APERCUS_DIR.glob("*.png"))) if APERCUS_DIR.exists() else 0
    if svg_count < 21:
        errors.append(f"rendu incomplet: {svg_count} SVG générés (< 21)")
    if png_count < 21:
        errors.append(f"rendu incomplet: {png_count} PNG générés (< 21)")

    print("=== Validation Atlas ===")
    print(f"lieux: {len(lieux)}")
    print(f"régions couvertes: {len(regions_seen)}")
    print(f"villes/forteresses: {city_or_fort}")
    print(f"zones: {zones}")
    print(f"plans villes/forteresses: {city_plan_count}")
    print(f"planches totales: {plan_count}")
    print(f"années canon connues: {len(scenario_years)}")
    print(f"svg générés: {svg_count}")
    print(f"png générés: {png_count}")
    print(f"erreurs: {len(errors)}")
    print(f"avertissements: {len(warnings)}")

    if warnings:
        print("\n[AVERTISSEMENTS]")
        for msg in warnings:
            print(f"- {msg}")

    if errors:
        print("\n[ERREURS]")
        for msg in errors:
            print(f"- {msg}")
        return 1

    print("\nOK: zéro référence orpheline bloquante.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
