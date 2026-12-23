#!/usr/bin/env python3
"""Garde-fou du registre declaratif."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import sim


ROOT = Path(__file__).resolve().parents[1]
WORLD_PATH = ROOT / "data" / "simulation" / "world.json"
SCENARIO_DIR = ROOT / "data" / "simulation" / "scenarios"
BESTIAIRE_PATH = ROOT / "data" / "bestiaire.json"
SCENARIOS_OUT = ROOT / "data" / "sim" / "scenarios.json"


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _id_set(items: list) -> set[str]:
    return {str(item["id"]) for item in items if isinstance(item, dict) and "id" in item}


def _duplicates(items: list) -> List[str]:
    seen = set()
    dup = set()
    for item in items:
        if not isinstance(item, dict) or "id" not in item:
            continue
        item_id = str(item["id"])
        if item_id in seen:
            dup.add(item_id)
        seen.add(item_id)
    return sorted(dup)


def validate_world() -> int:
    world = _read_json(WORLD_PATH)
    errors: List[str] = []
    collections = ["eras", "regions", "factions", "routes", "creatures", "arts", "lieux", "personnages", "chronologie_base"]

    for name in collections:
        dup = _duplicates(world.get(name, []))
        if dup:
            errors.append(f"[{name}] ids dupliques: {', '.join(dup)}")

    regions = world.get("regions", [])
    region_ids = _id_set(regions)
    lieu_ids = _id_set(world.get("lieux", []))
    art_ids = _id_set(world.get("arts", []))
    faction_ids = _id_set(world.get("factions", []))
    creature_ids = _id_set(world.get("creatures", []))

    shares = [float(r.get("territory_share", 0.0)) for r in regions if r.get("territory_share") is not None]
    share_sum = sum(shares)
    if not math.isclose(share_sum, 1.0, rel_tol=0.0, abs_tol=1e-6):
        errors.append(f"[regions] somme territory_share != 1.0 ({share_sum:.8f})")

    def _sum_block(region_id: str, label: str, block: dict) -> None:
        values = [float(v) for v in block.values() if isinstance(v, (int, float))]
        if not values:
            errors.append(f"[regions] {region_id} geologie.{label} vide")
            return
        if not math.isclose(sum(values), 1.0, rel_tol=0.0, abs_tol=1e-6):
            errors.append(f"[regions] {region_id} geologie.{label} somme != 1 ({sum(values):.8f})")

    for region in regions:
        rid = str(region.get("id", "na"))
        geo = region.get("geologie")
        if not isinstance(geo, dict):
            errors.append(f"[regions] {rid} geologie absente")
            continue
        fertilite = float(geo.get("fertilite", -1.0))
        if fertilite < 0.0 or fertilite > 1.0:
            errors.append(f"[regions] {rid} fertilite hors borne: {fertilite}")
        sols = geo.get("sols", {})
        if isinstance(sols, dict):
            _sum_block(rid, "sols", sols)
        else:
            errors.append(f"[regions] {rid} geologie.sols invalide")
        relief = geo.get("relief", {})
        if isinstance(relief, dict):
            _sum_block(rid, "relief", relief)
        else:
            errors.append(f"[regions] {rid} geologie.relief invalide")
        volcanisme = float(geo.get("volcanisme", -1.0))
        if volcanisme < 0.0 or volcanisme > 1.0:
            errors.append(f"[regions] {rid} volcanisme hors borne: {volcanisme}")
        for mineral in geo.get("mineraux", []):
            if not isinstance(mineral, dict):
                errors.append(f"[regions] {rid} mineral invalide")
                continue
            reserve = float(mineral.get("reserve_annees", 0.0))
            abondance = float(mineral.get("abondance", -1.0))
            access = float(mineral.get("accessibilite", -1.0))
            if reserve <= 0:
                errors.append(f"[regions] {rid} reserve_annees invalide ({mineral.get('id')})")
            if abondance < 0.0 or abondance > 1.0:
                errors.append(f"[regions] {rid} abondance hors borne ({mineral.get('id')})")
            if access < 0.0 or access > 1.0:
                errors.append(f"[regions] {rid} accessibilite hors borne ({mineral.get('id')})")
        risques = geo.get("risques", {})
        if isinstance(risques, dict):
            for key in ("seisme", "eruption", "secheresse", "inondation"):
                val = float(risques.get(key, -1.0))
                if val < 0.0 or val > 1.0:
                    errors.append(f"[regions] {rid} risque {key} hors borne: {val}")
        else:
            errors.append(f"[regions] {rid} geologie.risques invalide")

    citadelle = next((r for r in regions if str(r.get("id")) == "citadelle"), None)
    if citadelle is not None and float(citadelle.get("territory_share", 0.0)) > 0.08:
        errors.append("[regions] citadelle territory_share > 0.08")

    for route in world.get("routes", []):
        src = str(route.get("de", ""))
        dst = str(route.get("vers", ""))
        if src not in region_ids or dst not in region_ids:
            errors.append(f"[routes] reference invalide: {route.get('id')} -> {src}/{dst}")

    for region in regions:
        art = str(region.get("art", ""))
        if art and art not in art_ids:
            errors.append(f"[regions] art inconnu: {region.get('id')} -> {art}")

    for faction in world.get("factions", []):
        ter = faction.get("territoire")
        if ter is not None and str(ter) not in region_ids:
            errors.append(f"[factions] territoire inconnu: {faction.get('id')} -> {ter}")
        for rid in faction.get("regions_visitees", []):
            if str(rid) not in region_ids:
                errors.append(f"[factions] region_visitee inconnue: {faction.get('id')} -> {rid}")
        for lid in faction.get("couloirs_de_raid", []):
            if str(lid) not in lieu_ids:
                errors.append(f"[factions] couloir inconnu: {faction.get('id')} -> {lid}")

    bestiaire = _read_json(BESTIAIRE_PATH)
    bestiaire_ids = _id_set(bestiaire.get("creatures", []))
    for creature in world.get("creatures", []):
        bid = str(creature.get("bestiaire_id", ""))
        if bid not in bestiaire_ids:
            errors.append(f"[creatures] bestiaire_id inconnu: {creature.get('id')} -> {bid}")
        for rid in creature.get("regions", []):
            if str(rid) not in region_ids and str(rid) not in lieu_ids:
                errors.append(f"[creatures] region inconnue: {creature.get('id')} -> {rid}")

    eras = sorted(world.get("eras", []), key=lambda e: int(e.get("debut", 0)))
    last_end = None
    for era in eras:
        start = int(era.get("debut", 0))
        end = int(era.get("fin", 0))
        if end < start:
            errors.append(f"[eras] plage invalide: {era.get('id')} ({start}>{end})")
        if last_end is not None and start <= last_end:
            errors.append(f"[eras] chevauchement: {era.get('id')} commence a {start} avant {last_end}")
        last_end = end

    for event in world.get("chronologie_base", []):
        rid = str(event.get("region", ""))
        if rid and rid not in region_ids:
            errors.append(f"[chronologie_base] region inconnue: {event.get('id')} -> {rid}")
        for r in event.get("regions", []):
            if str(r) not in region_ids:
                errors.append(f"[chronologie_base] regions inconnues: {event.get('id')} -> {r}")
        for f in event.get("factions", []):
            if str(f) not in faction_ids:
                errors.append(f"[chronologie_base] faction inconnue: {event.get('id')} -> {f}")
        for c in event.get("creatures", []):
            if str(c) not in creature_ids:
                errors.append(f"[chronologie_base] creature inconnue: {event.get('id')} -> {c}")
        lid = event.get("lieu")
        if lid and str(lid) not in lieu_ids:
            errors.append(f"[chronologie_base] lieu inconnu: {event.get('id')} -> {lid}")

    if errors:
        print("ECHEC validate:")
        for line in errors:
            print(f"- {line}")
        return 1
    print("OK validate")
    return 0


def _effective_worlds() -> Dict[str, dict]:
    base = _read_json(WORLD_PATH)
    out: Dict[str, dict] = {}
    for path in sorted(SCENARIO_DIR.glob("*.json")):
        sc = _read_json(path)
        out[str(sc["id"])] = sim.apply_delta(base, sc.get("delta", {}))
    return out


def _ensure_outputs() -> dict:
    if not SCENARIOS_OUT.exists():
        sim.run_scenarios(None, None)
    return _read_json(SCENARIOS_OUT)


def refs_check() -> int:
    outputs = _ensure_outputs()
    worlds = _effective_worlds()
    errors: List[str] = []

    for scenario in outputs.get("scenarios", []):
        sid = str(scenario.get("id"))
        world = worlds.get(sid)
        if world is None:
            errors.append(f"{sid}: monde effectif introuvable")
            continue
        region_ids = _id_set(world.get("regions", []))
        faction_ids = _id_set(world.get("factions", []))
        creature_ids = _id_set(world.get("creatures", []))
        lieu_ids = _id_set(world.get("lieux", []))
        source = f"data/simulation/scenarios/{sid}.json"

        for event in scenario.get("events", []):
            year = int(event.get("year", 0))
            rid = str(event.get("region", ""))
            if rid and rid not in region_ids:
                errors.append(f"{source} year={year} champ=region id={rid}")
            for item in event.get("regions", []):
                if str(item) not in region_ids:
                    errors.append(f"{source} year={year} champ=regions id={item}")
            for item in event.get("factions", []):
                if str(item) not in faction_ids:
                    errors.append(f"{source} year={year} champ=factions id={item}")
            for item in event.get("creatures", []):
                if str(item) not in creature_ids:
                    errors.append(f"{source} year={year} champ=creatures id={item}")
            place = event.get("lieu")
            if place and str(place) not in lieu_ids:
                errors.append(f"{source} year={year} champ=lieu id={place}")

    if errors:
        print("ECHEC refs:")
        for line in errors:
            print(f"- {line}")
        return 1
    print("OK refs")
    return 0


def orphans_report() -> int:
    outputs = _ensure_outputs()
    worlds = _effective_worlds()
    used: Dict[str, set[str]] = {
        "regions": set(),
        "factions": set(),
        "creatures": set(),
        "lieux": set(),
        "personnages": set()
    }

    for scenario in outputs.get("scenarios", []):
        for event in scenario.get("events", []):
            rid = event.get("region")
            if rid:
                used["regions"].add(str(rid))
            for item in event.get("regions", []):
                used["regions"].add(str(item))
            for item in event.get("factions", []):
                used["factions"].add(str(item))
            for item in event.get("creatures", []):
                used["creatures"].add(str(item))
            place = event.get("lieu")
            if place:
                used["lieux"].add(str(place))

    # Entites declarees dans tous les mondes effectifs.
    declared: Dict[str, set[str]] = {
        "regions": set(),
        "factions": set(),
        "creatures": set(),
        "lieux": set(),
        "personnages": set()
    }
    for world in worlds.values():
        for key in declared:
            declared[key].update(_id_set(world.get(key, [])))

    print("Orphelins (signalement non bloquant):")
    for key in ("regions", "factions", "creatures", "lieux", "personnages"):
        missing = sorted(declared[key] - used[key])
        if missing:
            print(f"- {key}: {', '.join(missing)}")
        else:
            print(f"- {key}: aucun")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validation du monde declaratif")
    parser.add_argument("cmd", choices=["validate", "refs", "orphans"])
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.cmd == "validate":
        raise SystemExit(validate_world())
    if args.cmd == "refs":
        raise SystemExit(refs_check())
    raise SystemExit(orphans_report())


if __name__ == "__main__":
    main()
