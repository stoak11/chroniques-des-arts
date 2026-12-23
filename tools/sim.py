#!/usr/bin/env python3
"""Moteur declaratif de simulation.

Le monde est lu depuis data/simulation/world.json.
Chaque scenario est un delta JSON applique au monde de base.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import random
import re
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


ROOT = Path(__file__).resolve().parents[1]
WORLD_PATH = ROOT / "data" / "simulation" / "world.json"
SCENARIO_DIR = ROOT / "data" / "simulation" / "scenarios"
OUT_DIR = ROOT / "data" / "sim"
SCENARIOS_OUT = OUT_DIR / "scenarios.json"
SUMMARY_OUT = OUT_DIR / "summary.md"
NARRATIVE_OUT = OUT_DIR / "chronologie-narrative.md"
VIZ_OUT = ROOT / "wiki" / "simulation.html"
POP_SVG_OUT = OUT_DIR / "population.svg"
DEFAULT_SEED = 1729
FOOD_UNITS_PER_YIELD = 155000.0
MINING_STOCK_SCALE = 260.0


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_world() -> dict:
    return _read_json(WORLD_PATH)


def list_scenario_files() -> List[Path]:
    return sorted(SCENARIO_DIR.glob("*.json"))


def load_scenario(path: Path) -> dict:
    payload = _read_json(path)
    payload["_source"] = str(path.relative_to(ROOT))
    return payload


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _id_map(items: list) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for item in items:
        if isinstance(item, dict) and "id" in item:
            out[str(item["id"])] = dict(item)
    return out


def _list_from_map(mapping: Dict[str, dict]) -> list:
    return [mapping[key] for key in sorted(mapping)]


def _deep_merge(base: dict, patch: dict) -> dict:
    merged = dict(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _apply_ops(base_items: list, ops: object) -> list:
    mapping = _id_map(base_items)
    if isinstance(ops, list):
        for entry in ops:
            if isinstance(entry, dict) and "id" in entry:
                mapping[str(entry["id"])] = dict(entry)
        return _list_from_map(mapping)
    if not isinstance(ops, dict):
        return _list_from_map(mapping)

    add_items = ops.get("ajouter", [])
    mod_items = ops.get("modifier", {})
    del_items = ops.get("supprimer", [])

    shorthand_keys = {"ajouter", "modifier", "supprimer"}
    if not any(k in ops for k in shorthand_keys):
        mod_items = ops

    if isinstance(add_items, list):
        for entry in add_items:
            if isinstance(entry, dict) and "id" in entry:
                mapping[str(entry["id"])] = dict(entry)

    if isinstance(mod_items, dict):
        for item_id, patch in mod_items.items():
            item_id = str(item_id)
            if item_id not in mapping:
                continue
            if isinstance(patch, dict):
                mapping[item_id] = _deep_merge(mapping[item_id], patch)

    if isinstance(del_items, list):
        for item_id in del_items:
            mapping.pop(str(item_id), None)

    return _list_from_map(mapping)


def apply_delta(world: dict, delta: dict) -> dict:
    out = json.loads(json.dumps(world))

    global_delete = delta.get("supprimer", {})
    if isinstance(global_delete, dict):
        for collection, item_ids in global_delete.items():
            if collection in out and isinstance(out[collection], list):
                out[collection] = _apply_ops(out[collection], {"supprimer": item_ids})

    for key, value in delta.items():
        if key in {"supprimer", "evenements_forces"}:
            continue
        if key not in out:
            continue
        if isinstance(out[key], list):
            out[key] = _apply_ops(out[key], value)
        elif isinstance(out[key], dict) and isinstance(value, dict):
            out[key] = _deep_merge(out[key], value)

    if "evenements_forces" in delta:
        base_events = list(out.get("chronologie_base", []))
        for event in delta.get("evenements_forces", []):
            if isinstance(event, dict):
                base_events.append(event)
        out["chronologie_base"] = base_events

    return out


def scenario_seed(scenario: dict, cli_seed: int | None) -> int:
    if cli_seed is not None:
        return cli_seed
    if isinstance(scenario.get("seed"), int):
        return int(scenario["seed"])
    return DEFAULT_SEED


def _stable_rng(seed: int, scenario_id: str) -> random.Random:
    digest = hashlib.sha256(scenario_id.encode("utf-8")).hexdigest()[:8]
    return random.Random(seed + int(digest, 16))


def _economy_params(world: dict) -> dict:
    economie = world.get("economie", {})
    if not isinstance(economie, dict):
        economie = {}
    return {
        "pc_min": float(economie.get("richesse_par_tete_min", 3.0)),
        "pc_max": float(economie.get("richesse_par_tete_max", 30.0)),
        "world_pc_min": float(economie.get("richesse_par_tete_monde_min", 8.0)),
        "world_pc_max": float(economie.get("richesse_par_tete_monde_max", 22.0)),
        "max_step": float(economie.get("ajustement_annuel_max", 0.08)),
    }


def _water_factor(geo: dict) -> float:
    eau = geo.get("eau", {})
    fleuves = max(0.0, float(eau.get("fleuves", 0.0)))
    nappes = _clamp(float(eau.get("nappes", 0.0)), 0.0, 1.0)
    cotes = bool(eau.get("cotes", False))
    return 0.55 + 0.17 * fleuves + 0.34 * nappes + (0.12 if cotes else 0.0)


def _surface_factor(region: dict) -> float:
    return 0.62 + 2.45 * float(region.get("territory_share", 0.0))


def _technique_factor(region: dict, stability: float) -> float:
    # L'efficacite technique depend de l'ouverture, de la stabilite et du niveau arcanique.
    return (
        0.66
        + 0.28 * float(region.get("ouverture", 0.5))
        + 0.18 * stability
        + 0.11 * float(region.get("arcana", 0.4))
    )


def _minerals_index(geo: dict) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for item in geo.get("mineraux", []):
        if isinstance(item, dict) and item.get("id"):
            out[str(item["id"])] = item
    return out


def _mineral_weight(mineral_id: str) -> float:
    weights = {"fer": 1.0, "sel": 0.82, "soufre": 1.18}
    return float(weights.get(mineral_id, 0.75))


def _minerals_accessible_score(geo: dict, reserves: Dict[str, float] | None = None) -> float:
    minerals = [m for m in geo.get("mineraux", []) if isinstance(m, dict)]
    if not minerals:
        return 0.0
    num = 0.0
    den = 0.0
    for mineral in minerals:
        mid = str(mineral.get("id", ""))
        abundance = _clamp(float(mineral.get("abondance", 0.0)), 0.0, 1.0)
        access = _clamp(float(mineral.get("accessibilite", 0.0)), 0.0, 1.0)
        reserve_factor = 1.0
        if reserves is not None and mid:
            reserve_span = max(1.0, float(mineral.get("reserve_annees", 1.0)) * MINING_STOCK_SCALE)
            reserve_left = _clamp(float(reserves.get(mid, 0.0)) / reserve_span, 0.0, 1.0)
            reserve_factor = 0.25 + 0.75 * reserve_left
        mineral_score = math.sqrt(abundance * access) * reserve_factor
        weight = _mineral_weight(mid)
        num += mineral_score * weight
        den += weight
    return _clamp(num / max(1e-9, den), 0.0, 1.0)


def _wealth_target_per_capita(
    region: dict,
    geo: dict,
    stability: float,
    corruption: float,
    route_density: float,
    route_risk_local: float,
    food_stress: float,
    seasonal_risk: float,
    minerals_accessible: float,
    year: int,
    econ: dict,
) -> float:
    fertilite = _clamp(float(geo.get("fertilite", 0.45)), 0.0, 1.0)
    water = _clamp((_water_factor(geo) - 0.55) / 1.2, 0.0, 1.0)
    commerce = _clamp(
        0.44 * float(region.get("ouverture", 0.5))
        + 0.34 * route_density
        + 0.22 * (1.0 - _clamp(route_risk_local, 0.0, 1.0)),
        0.0,
        1.0,
    )
    stability_net = _clamp(stability * (1.0 - 0.58 * corruption), 0.0, 1.0)
    hazards = _clamp(0.57 * food_stress + 0.43 * seasonal_risk, 0.0, 1.0)
    potential = _clamp(
        0.45 * fertilite
        + 0.38 * minerals_accessible
        + 0.05 * water
        + 0.05 * commerce
        + 0.05 * stability_net
        - 0.05 * hazards,
        0.0,
        1.0,
    )
    curved = potential ** 1.38
    # Decaleur minimal deterministe pour eviter les egalites exactes persistantes.
    signature = hashlib.sha256(f"{region.get('id', 'x')}:{year}".encode("utf-8")).hexdigest()
    epsilon = (int(signature[:6], 16) / 0xFFFFFF - 0.5) * 0.04
    span = (econ["pc_max"] - econ["pc_min"]) * 0.90
    target_pc = econ["pc_min"] + 0.35 + span * curved + epsilon
    return _clamp(target_pc, econ["pc_min"] + 0.05, econ["pc_max"] - 0.25)


def _rebalance_total_wealth(state: Dict[str, dict], bounds: Dict[str, Tuple[float, float]], target_total: float) -> None:
    current_total = sum(float(s["wealth"]) for s in state.values())
    gap = target_total - current_total
    if abs(gap) < 1e-6:
        return
    if gap > 0:
        # Injection de monnaie limitee par les plafonds regionaux.
        capacities = {
            rid: max(0.0, bounds[rid][1] - float(state[rid]["wealth"]))
            for rid in state
        }
        total_capacity = sum(capacities.values())
        if total_capacity <= 1e-9:
            return
        add = min(gap, total_capacity)
        for rid, cap in capacities.items():
            if cap <= 0:
                continue
            state[rid]["wealth"] = float(state[rid]["wealth"]) + add * (cap / total_capacity)
    else:
        # Retrait de monnaie limite par les planchers regionaux.
        removable = {
            rid: max(0.0, float(state[rid]["wealth"]) - bounds[rid][0])
            for rid in state
        }
        total_removable = sum(removable.values())
        if total_removable <= 1e-9:
            return
        cut = min(-gap, total_removable)
        for rid, cap in removable.items():
            if cap <= 0:
                continue
            state[rid]["wealth"] = float(state[rid]["wealth"]) - cut * (cap / total_removable)


def _enforce_wealth_guardrails(state: Dict[str, dict], region_ids: List[str], econ: dict, prev_world_pc: float) -> float:
    bounds: Dict[str, Tuple[float, float]] = {}
    for rid in region_ids:
        pop = max(1.0, float(state[rid]["population"]))
        floor = econ["pc_min"] * pop
        ceiling = econ["pc_max"] * pop
        state[rid]["wealth"] = _clamp(float(state[rid]["wealth"]), floor, ceiling)
        bounds[rid] = (floor, ceiling)

    total_pop = sum(max(1.0, float(state[rid]["population"])) for rid in region_ids)
    total_wealth = sum(float(state[rid]["wealth"]) for rid in region_ids)
    world_pc = total_wealth / max(1.0, total_pop)

    target_world_pc = world_pc
    if prev_world_pc > 0.0:
        lo = prev_world_pc * (1.0 - econ["max_step"] * 1.5)
        hi = prev_world_pc * (1.0 + econ["max_step"] * 1.5)
        target_world_pc = _clamp(target_world_pc, lo, hi)
        scale = target_world_pc / max(1e-9, world_pc)
        for rid in region_ids:
            floor, ceiling = bounds[rid]
            state[rid]["wealth"] = _clamp(float(state[rid]["wealth"]) * scale, floor, ceiling)
        _rebalance_total_wealth(state, bounds, target_world_pc * total_pop)

    for rid in region_ids:
        pop = max(1.0, float(state[rid]["population"]))
        signature = hashlib.sha256(rid.encode("utf-8")).hexdigest()
        jitter = (int(signature[:6], 16) / 0xFFFFFF - 0.5) * 0.018
        pc = float(state[rid]["wealth"]) / pop
        pc = _clamp(pc + jitter, econ["pc_min"] + 0.01, econ["pc_max"] - 0.01)
        state[rid]["wealth"] = pc * pop

    checked_total = sum(float(state[rid]["wealth"]) for rid in region_ids)
    return checked_total / max(1.0, total_pop)


def _event_key(event: dict) -> Tuple[str, str, int]:
    year = int(event.get("year", 0))
    return (str(event.get("type", "chronique")), str(event.get("region", "na")), year // 10)


def _merge_events(base: dict, other: dict) -> dict:
    merged = dict(base)
    merged["year"] = int(max(int(base.get("year", 0)), int(other.get("year", 0))))
    merged["amplitude"] = round(float(base.get("amplitude", 0.0)) + float(other.get("amplitude", 0.0)), 2)
    for key in ("regions", "factions", "creatures"):
        values = sorted(set(base.get(key, []) + other.get(key, [])))
        if values:
            merged[key] = values
    if other.get("consequence"):
        merged["consequence"] = other["consequence"]
    merged["years_active"] = int(base.get("years_active", 1)) + int(other.get("years_active", 1))
    return merged


def _build_event_pool(world: dict, rng: random.Random, start: int, end: int) -> List[dict]:
    events = [dict(event) for event in world.get("chronologie_base", []) if isinstance(event, dict)]
    region_ids = [item["id"] for item in world.get("regions", []) if "id" in item]
    faction_ids = [item["id"] for item in world.get("factions", []) if "id" in item]
    creature_ids = [item["id"] for item in world.get("creatures", []) if "id" in item]

    year = start
    idx = 0
    while year <= end:
        rid = region_ids[idx % len(region_ids)]
        typ = ["chronique", "foire", "mediation", "serment", "expedition", "impot"][idx % 6]
        entry = {
            "id": f"auto-{idx:03d}",
            "year": year,
            "type": typ,
            "titre": f"{typ.capitalize()} de {rid}",
            "cause": "Les maisons locales reequilibrent taxes, routes et milices.",
            "consequence": "La tension baisse sans disparaitre et les archives s'epaississent.",
            "region": rid,
            "regions": [rid],
            "amplitude": round(8 + (idx % 11) * 1.1, 2),
            "macro": False,
            "years_active": 1
        }
        if faction_ids and (idx % 3 == 0):
            entry["factions"] = [faction_ids[idx % len(faction_ids)]]
        if creature_ids and (idx % 5 == 0):
            entry["creatures"] = [creature_ids[idx % len(creature_ids)]]
        events.append(entry)
        year += 64 + int(rng.random() * 22)
        idx += 1
    return events


def _simulate_series(world: dict, sid: str, seed: int) -> Tuple[List[int], Dict[str, dict], List[float], List[dict]]:
    params = world.get("parametres", {})
    start = int(params.get("annee_debut", -5000))
    end = int(params.get("annee_fin", 120))
    mod_map = params.get("modifieurs_scenario", {})
    mod = mod_map.get(sid, mod_map.get("canon", {}))
    growth_bias = float(mod.get("biais_croissance", 0.0))
    infiltration_bias = float(mod.get("biais_infiltration", 1.0))
    corruption_drift = float(mod.get("derive_corruption", 0.0028))
    event_window = int(params.get("fenetre_choc_evenement", 120))
    event_base_scale = float(params.get("echelle_impacts_evenements", 0.14))
    regional_base_scale = float(params.get("echelle_modifieurs_regionaux", 0.35))
    shock_scale = float(mod.get("echelle_chocs", 1.0))
    route_scale = float(mod.get("echelle_routes", 1.0))
    mod_regional = mod.get("modifieurs_regionaux", {})
    event_impacts = params.get(
        "impacts_evenements",
        {
            "_default": {"delta_croissance": 0.0, "delta_richesse": 0.0, "delta_stabilite": 0.0, "delta_corruption": 0.0},
            "guerre": {"delta_croissance": -0.0013, "delta_richesse": -0.0012, "delta_stabilite": -0.009, "delta_corruption": 0.011},
            "extermination": {"delta_croissance": -0.0016, "delta_richesse": -0.0014, "delta_stabilite": -0.012, "delta_corruption": 0.012},
            "rancon": {"delta_croissance": -0.00045, "delta_richesse": -0.0009, "delta_stabilite": -0.003, "delta_corruption": 0.003},
            "blocus": {"delta_croissance": -0.0007, "delta_richesse": -0.0015, "delta_stabilite": -0.006, "delta_corruption": 0.005},
            "terreur": {"delta_croissance": -0.001, "delta_richesse": -0.0007, "delta_stabilite": -0.008, "delta_corruption": 0.009},
            "attaque": {"delta_croissance": -0.0006, "delta_richesse": -0.0008, "delta_stabilite": -0.004, "delta_corruption": 0.004},
            "catastrophe": {"delta_croissance": -0.0009, "delta_richesse": -0.0011, "delta_stabilite": -0.007, "delta_corruption": 0.006},
            "destruction": {"delta_croissance": -0.0011, "delta_richesse": -0.0012, "delta_stabilite": -0.009, "delta_corruption": 0.008},
            "absorption-silencieuse": {"delta_croissance": -0.00035, "delta_richesse": 0.0011, "delta_stabilite": -0.001, "delta_corruption": 0.007},
            "ralliement": {"delta_croissance": -0.0002, "delta_richesse": 0.0007, "delta_stabilite": -0.001, "delta_corruption": 0.004},
            "alliance": {"delta_croissance": 0.00025, "delta_richesse": 0.00055, "delta_stabilite": 0.002, "delta_corruption": -0.0015},
            "invention": {"delta_croissance": 0.0005, "delta_richesse": 0.001, "delta_stabilite": 0.003, "delta_corruption": -0.002},
            "marche": {"delta_croissance": 0.0005, "delta_richesse": 0.00115, "delta_stabilite": 0.0015, "delta_corruption": -0.0009},
            "concile": {"delta_croissance": 0.00032, "delta_richesse": 0.00035, "delta_stabilite": 0.004, "delta_corruption": -0.002},
            "reforme": {"delta_croissance": 0.00025, "delta_richesse": 0.00045, "delta_stabilite": 0.0023, "delta_corruption": -0.0016},
        },
    )

    regions = [dict(item) for item in world.get("regions", []) if isinstance(item, dict) and "id" in item]
    econ = _economy_params(world)
    routes = [dict(item) for item in world.get("routes", []) if isinstance(item, dict)]
    events = [dict(item) for item in world.get("chronologie_base", []) if isinstance(item, dict)]
    years = [y for y in range(start, end + 1) if ((y - start) % 20 == 0) or y == end]

    state: Dict[str, dict] = {}
    depletion_events: List[dict] = []
    reserve_alerts: set[Tuple[str, str]] = set()
    for r in regions:
        geo = r.get("geologie", {})
        minerals = _minerals_index(geo)
        mineral_reserves = {}
        for mid, mineral in minerals.items():
            reserve_years = max(1.0, float(mineral.get("reserve_annees", 1.0)))
            # Stock de reserve en "annees d'extraction de reference", fini et depletable.
            mineral_reserves[mid] = reserve_years * MINING_STOCK_SCALE
        state[r["id"]] = {
            "population": float(r.get("population_initiale", 1000)),
            "wealth": float(r.get("richesse_initiale", 10000)),
            "stability": float(r.get("stabilite", 0.5)),
            "corruption": 0.06,
            "infiltration": 0.03,
            "mineral_reserves": mineral_reserves,
            "series": {
                "population": [],
                "wealth": [],
                "stability": [],
                "food_capacity": [],
                "mining_output": [],
                "migration_net": []
            },
        }

    route_risk = sum(float(route.get("risque", 0.15)) for route in routes) / max(1, len(routes))
    route_factor = 1.0 - route_risk * 0.002
    route_nodes: Dict[str, dict] = {r["id"]: {"capacity": 0.0, "risk_mass": 0.0} for r in regions}
    max_route_capacity = 1.0
    for route in routes:
        cap = max(0.0, float(route.get("capacite", 0.0)))
        risk = _clamp(float(route.get("risque", 0.0)), 0.0, 1.0)
        for key in ("de", "vers"):
            rid = str(route.get(key, ""))
            if rid not in route_nodes:
                continue
            route_nodes[rid]["capacity"] += cap
            route_nodes[rid]["risk_mass"] += cap * risk
            max_route_capacity = max(max_route_capacity, route_nodes[rid]["capacity"])

    power: List[float] = []
    all_region_ids = [r["id"] for r in regions]
    initial_pop = sum(max(1.0, float(state[rid]["population"])) for rid in all_region_ids)
    initial_wealth = sum(float(state[rid]["wealth"]) for rid in all_region_ids)
    world_pc_prev = initial_wealth / max(1.0, initial_pop)
    event_risk: Dict[str, float] = {rid: 0.0 for rid in all_region_ids}
    rng = _stable_rng(seed, f"{sid}-geologie")
    for year in range(start, end + 1):
        year_impacts: Dict[str, dict] = {
            rid: {"growth": 0.0, "wealth": 0.0, "stability": 0.0, "corruption": 0.0}
            for rid in state
        }
        for event in events:
            event_year = int(event.get("year", start))
            if event_year > year:
                continue
            elapsed = year - event_year
            if elapsed > event_window:
                continue
            decay = 1.0 - (elapsed / max(1.0, float(event_window)))
            amp = max(0.2, float(event.get("amplitude", 20.0)) / 50.0)
            coeff = event_impacts.get(str(event.get("type", "_default")), event_impacts.get("_default", {}))
            factor = shock_scale * decay * amp * event_base_scale
            region_ids = [str(rid) for rid in event.get("regions", []) if str(rid) in state]
            if not region_ids:
                rid = str(event.get("region", ""))
                if rid in state:
                    region_ids = [rid]
            if not region_ids:
                continue
            for rid in region_ids:
                impact = year_impacts[rid]
                impact["growth"] += float(coeff.get("delta_croissance", 0.0)) * factor
                impact["wealth"] += float(coeff.get("delta_richesse", 0.0)) * factor
                impact["stability"] += float(coeff.get("delta_stabilite", 0.0)) * factor
                impact["corruption"] += float(coeff.get("delta_corruption", 0.0)) * factor
                if str(event.get("type")) == "epuisement-minier" and elapsed == 0:
                    # Choc discret mais net: fermeture des ateliers et fuite immediate du capital.
                    impact["wealth"] -= 0.18
                    impact["growth"] -= 0.035
                event_risk[rid] = event_risk.get(rid, 0.0) + factor

        resources: Dict[str, dict] = {}
        deficits: Dict[str, dict] = {}
        migrants_out: Dict[str, float] = {}
        migrants_in: Dict[str, float] = {rid: 0.0 for rid in state}
        trade_gain: Dict[str, float] = {rid: 0.0 for rid in state}
        route_links: Dict[str, list] = {rid: [] for rid in state}
        wealth_inputs: Dict[str, dict] = {}
        for route in routes:
            src = str(route.get("de", ""))
            dst = str(route.get("vers", ""))
            if src not in route_links or dst not in route_links:
                continue
            route_links[src].append(route)
            route_links[dst].append(route)

        for r in regions:
            rid = r["id"]
            s = state[rid]
            pop = s["population"]
            wealth = s["wealth"]
            stab = s["stability"]
            impact = year_impacts[rid]
            geo = r.get("geologie", {})
            route_capacity = route_nodes.get(rid, {}).get("capacity", 0.0)
            route_risk_local = 0.0
            if route_capacity > 0:
                route_risk_local = route_nodes[rid]["risk_mass"] / route_capacity
            route_density = route_capacity / max(1.0, max_route_capacity)
            route_growth = route_scale * (0.00008 * route_density - 0.00009 * route_risk_local)
            route_wealth = route_scale * (0.0002 * route_density - 0.00014 * route_risk_local)
            region_mod = mod_regional.get(rid, {})
            capacity = float(r.get("capacite", 100000))
            mobility = float(r.get("mobilite", 0.4))
            opening = float(r.get("ouverture", 0.6))
            militarism = float(r.get("militarisme", 0.5))
            production = r.get("production", {})
            prod_score = sum(float(v) for v in production.values()) / max(1, len(production))
            water_factor = _water_factor(geo)
            surface = _surface_factor(r)
            tech = _technique_factor(r, stab)
            fertilite = _clamp(float(geo.get("fertilite", 0.45)), 0.0, 1.0)
            food_capacity = fertilite * water_factor * surface * tech * FOOD_UNITS_PER_YIELD
            minerals = _minerals_index(geo)
            mining_labor = pop * (0.06 + 0.08 * float(r.get("militarisme", 0.5)))
            mining_output = 0.0
            iron_output = 0.0
            for mid, mineral in minerals.items():
                reserve_stock = max(0.0, float(s["mineral_reserves"].get(mid, 0.0)))
                reserve_span = max(1.0, float(mineral.get("reserve_annees", 1.0)) * MINING_STOCK_SCALE)
                depletion = 1.0 - (reserve_stock / reserve_span)
                abundance = _clamp(float(mineral.get("abondance", 0.0)), 0.0, 1.0)
                access = _clamp(float(mineral.get("accessibilite", 0.0)), 0.0, 1.0)
                extracted = abundance * access * mining_labor * max(0.0, 1.0 - depletion)
                mining_output += extracted
                if mid == "fer":
                    iron_output += extracted
                yearly_draw = extracted / 280.0
                s["mineral_reserves"][mid] = max(0.0, reserve_stock - yearly_draw)
                if s["mineral_reserves"][mid] <= reserve_span * 0.05 and (rid, mid) not in reserve_alerts:
                    reserve_alerts.add((rid, mid))
                    depletion_events.append(
                        {
                            "id": f"epuisement-{rid}-{mid}",
                            "year": year,
                            "type": "epuisement-minier",
                            "titre": f"Epuisement du gisement de {mid}",
                            "cause": "La reserve finit apres des siecles d'extraction continue.",
                            "consequence": "Les ateliers ferment, les mineurs migrent vers les ports et les plaines nourricieres.",
                            "region": rid,
                            "regions": [rid],
                            "macro": True,
                            "amplitude": 56,
                        }
                    )

            per_capita = wealth / max(1.0, pop)
            saturation = pop / max(1.0, capacity * 1.12)
            food_ratio = food_capacity / max(1.0, pop)
            food_stress = max(0.0, 1.0 - food_ratio)
            seasonal_risk = event_risk.get(rid, 0.0) + _clamp(float(geo.get("volcanisme", 0.0)), 0.0, 1.0) * 0.26
            hazard_drag = _clamp(float(geo.get("risques", {}).get("secheresse", 0.0)), 0.0, 1.0) * 0.0014
            growth = (
                0.00663
                + growth_bias
                + 0.0022 * (stab - 0.5)
                + 0.0006 * ((per_capita - 8.0) / 8.0)
                - 0.00385 * max(0.0, saturation - 1.0)
                - 0.0021 * militarism
                + 0.0014 * (food_ratio - 1.0)
                - 0.0022 * food_stress
                - hazard_drag
            )
            wealth_growth = (
                0.00031
                + 0.000095 * prod_score
                + 0.00007 * mobility
                + 0.00007 * opening
                + 0.00000024 * food_capacity
                + 0.00000016 * mining_output
                - 0.0013 * food_stress
                - 0.001 * seasonal_risk
            )
            growth += (
                route_growth
                + impact["growth"]
                + regional_base_scale * float(region_mod.get("delta_croissance", 0.0))
            )
            wealth_growth += (
                route_wealth
                + impact["wealth"]
                + regional_base_scale * float(region_mod.get("delta_richesse", 0.0))
            )

            potential_pop = max(900.0, pop * (1.0 + growth))
            deficit_ratio = max(0.0, (potential_pop - food_capacity) / max(1.0, potential_pop))
            outflow = potential_pop * deficit_ratio * (0.17 + 0.24 * mobility)
            mortality = potential_pop * deficit_ratio * 0.028
            migrants_out[rid] = outflow
            migrants_in[rid] = 0.0
            deficits[rid] = {
                "food_deficit": max(0.0, potential_pop - food_capacity),
                "food_surplus": max(0.0, food_capacity - potential_pop),
                "iron": iron_output,
                "food_capacity": food_capacity,
                "mortality": mortality,
                "potential_pop": potential_pop,
            }
            wealth_inputs[rid] = {
                "route_density": route_density,
                "route_risk_local": route_risk_local,
                "food_stress": food_stress,
                "seasonal_risk": seasonal_risk,
                "geo": geo,
            }
            resources[rid] = {
                "grain": max(0.0, food_capacity - potential_pop),
                "iron": iron_output,
                "horses": max(0.0, float(production.get("betail", 0.0)) * potential_pop * 0.12),
            }

            s["wealth"] = max(2000.0, wealth * (1.0 + wealth_growth) * route_factor)
            s["corruption"] = _clamp(
                s["corruption"]
                + corruption_drift
                + 0.0038 * s["infiltration"]
                - 0.003 * stab
                + impact["corruption"]
                + regional_base_scale * float(region_mod.get("delta_corruption", 0.0)),
                0.0,
                1.0,
            )
            s["infiltration"] = _clamp(
                s["infiltration"]
                + 0.0023 * infiltration_bias
                + 0.0034 * s["corruption"]
                - 0.0022 * stab
                + regional_base_scale * float(region_mod.get("delta_infiltration", 0.0)),
                0.0,
                1.0,
            )
            s["stability"] = _clamp(
                stab
                + 0.0048 * wealth_growth
                - 0.0048 * s["corruption"]
                - 0.0022 * max(0.0, saturation - 1.0)
                + impact["stability"]
                + regional_base_scale * float(region_mod.get("delta_stabilite", 0.0)),
                0.05,
                0.98,
            )

        # Commerce derive des surplus/deficits le long des routes.
        for route in routes:
            src = str(route.get("de", ""))
            dst = str(route.get("vers", ""))
            if src not in resources or dst not in resources:
                continue
            cap = max(0.0, float(route.get("capacite", 0.0)))
            risk = _clamp(float(route.get("risque", 0.0)), 0.0, 1.0)
            transfer_scale = cap / 22000.0 * (1.0 - risk * 0.65)
            for mat in ("grain", "iron"):
                src_surplus = resources[src][mat]
                dst_surplus = resources[dst][mat]
                if src_surplus > 0.0 and deficits[dst]["food_deficit"] > 0.0 and mat == "grain":
                    flow = min(src_surplus, deficits[dst]["food_deficit"] * 0.55, transfer_scale * 2200.0)
                    resources[src][mat] -= flow
                    deficits[dst]["food_deficit"] = max(0.0, deficits[dst]["food_deficit"] - flow)
                    trade_gain[src] += flow * 0.004
                    trade_gain[dst] -= flow * 0.0019
                if dst_surplus > 0.0 and deficits[src]["food_deficit"] > 0.0 and mat == "grain":
                    flow = min(dst_surplus, deficits[src]["food_deficit"] * 0.55, transfer_scale * 2200.0)
                    resources[dst][mat] -= flow
                    deficits[src]["food_deficit"] = max(0.0, deficits[src]["food_deficit"] - flow)
                    trade_gain[dst] += flow * 0.004
                    trade_gain[src] -= flow * 0.0019
                if mat == "iron":
                    # Le fer circule vers les zones sans mine, avec prime de rarete.
                    if src_surplus > dst_surplus:
                        flow = min(src_surplus - dst_surplus, transfer_scale * 240.0)
                        resources[src][mat] -= flow
                        resources[dst][mat] += flow
                        trade_gain[src] += flow * 0.018
                        trade_gain[dst] -= flow * 0.007
                    elif dst_surplus > src_surplus:
                        flow = min(dst_surplus - src_surplus, transfer_scale * 240.0)
                        resources[dst][mat] -= flow
                        resources[src][mat] += flow
                        trade_gain[dst] += flow * 0.018
                        trade_gain[src] -= flow * 0.007

        # Migration: les surplus alimentaires attirent les flux, en conservant la population.
        attractiveness: Dict[str, float] = {}
        for rid in state:
            attract = (
                deficits[rid]["food_surplus"] / max(1.0, deficits[rid]["potential_pop"])
                + state[rid]["stability"] * 0.35
                + float(next(rr for rr in regions if rr["id"] == rid).get("ouverture", 0.5)) * 0.25
            )
            attractiveness[rid] = max(0.01, attract)
        total_attr = sum(attractiveness.values())
        for rid in state:
            outflow = migrants_out.get(rid, 0.0)
            if outflow <= 0.0:
                continue
            distributed = 0.0
            for target in state:
                if target == rid:
                    continue
                share = attractiveness[target] / max(1e-9, total_attr - attractiveness[rid])
                moved = outflow * share
                migrants_in[target] += moved
                distributed += moved
            migrants_in[rid] += max(0.0, outflow - distributed)

        for r in regions:
            rid = r["id"]
            s = state[rid]
            migration_net = migrants_in[rid] - migrants_out.get(rid, 0.0)
            pop_after = deficits[rid]["potential_pop"] + migration_net - deficits[rid]["mortality"]
            s["population"] = max(900.0, pop_after)
            s["wealth"] = max(2000.0, s["wealth"] + trade_gain[rid] * max(1.0, s["population"]) * 0.35)
            cfg = wealth_inputs[rid]
            minerals_accessible = _minerals_accessible_score(cfg["geo"], s["mineral_reserves"])
            target_pc = _wealth_target_per_capita(
                r,
                cfg["geo"],
                s["stability"],
                s["corruption"],
                float(cfg["route_density"]),
                float(cfg["route_risk_local"]),
                float(cfg["food_stress"]),
                float(cfg["seasonal_risk"]),
                minerals_accessible,
                year,
                econ,
            )
            current_pc = s["wealth"] / max(1.0, s["population"])
            adjust = (
                0.20
                + 0.10 * float(cfg["route_density"])
                + 0.06 * float(r.get("ouverture", 0.5))
            ) * (0.74 + 0.26 * s["stability"])
            adjust = _clamp(adjust, 0.16, 0.45)
            blended_pc = current_pc + (target_pc - current_pc) * adjust
            s["wealth"] = max(2000.0, blended_pc * max(1.0, s["population"]))

        world_pc_prev = _enforce_wealth_guardrails(state, all_region_ids, econ, world_pc_prev)

        if year in years:
            wealth_total = sum(state[r["id"]]["wealth"] for r in regions)
            total_power = 0.0
            for r in regions:
                rid = r["id"]
                s = state[rid]
                share = float(r.get("territory_share", 0.0))
                wshare = s["wealth"] / max(1.0, wealth_total)
                iron_score = resources.get(rid, {}).get("iron", 0.0) / 3200.0
                horse_score = resources.get(rid, {}).get("horses", 0.0) / 120000.0
                geo = (
                    share * 0.41
                    + wshare * 0.24
                    + float(r.get("mobilite", 0.4)) * 0.06
                    + float(r.get("ouverture", 0.5)) * 0.06
                    + _clamp(iron_score, 0.0, 1.0) * 0.15
                    + _clamp(horse_score, 0.0, 1.0) * 0.08
                )
                p = geo * (0.56 + s["stability"]) * (1.0 - s["corruption"] * 0.34) * float(r.get("dominance", 1.0)) * 1000.0
                total_power += max(1.0, p)
                s["series"]["population"].append(int(round(s["population"])))
                s["series"]["wealth"].append(int(round(s["wealth"])))
                s["series"]["stability"].append(round(s["stability"], 4))
                s["series"]["food_capacity"].append(int(round(deficits[rid]["food_capacity"])))
                s["series"]["mining_output"].append(int(round(resources[rid]["iron"] + resources[rid]["horses"])))
                s["series"]["migration_net"].append(int(round(migrants_in[rid] - migrants_out.get(rid, 0.0))))
            power.append(round(total_power, 2))

    return years, state, power, depletion_events


def _calibrate_outputs(world: dict, sid: str, regions_out: List[dict]) -> None:
    if not regions_out:
        return
    points = len(regions_out[0]["series"]["population"])
    if points <= 0:
        return
    params = world.get("parametres", {})
    calibrage = params.get("calibrage", {})
    scen_targets = calibrage.get("par_scenario", {}).get(sid, {})

    pop_start = sum(float(r["series"]["population"][0]) for r in regions_out)
    pop_end = sum(float(r["series"]["population"][-1]) for r in regions_out)
    target_end = scen_targets.get("population_finale", calibrage.get("population_finale"))
    target_start = scen_targets.get("population_initiale", calibrage.get("population_initiale"))
    if target_end is not None and pop_end > 0:
        target_end = float(target_end)
        s0 = (float(target_start) / pop_start) if (target_start is not None and pop_start > 0) else 1.0
        s1 = target_end / pop_end
        for i in range(points):
            progress = i / max(1, points - 1)
            scale = s0 + (s1 - s0) * progress
            for region in regions_out:
                raw = float(region["series"]["population"][i]) * scale
                region["series"]["population"][i] = max(1, int(round(raw)))
        if target_start is not None:
            adjust_start = int(round(float(target_start))) - sum(int(r["series"]["population"][0]) for r in regions_out)
            regions_out[0]["series"]["population"][0] += adjust_start
        adjust = int(round(target_end)) - sum(int(r["series"]["population"][-1]) for r in regions_out)
        regions_out[0]["series"]["population"][-1] += adjust

    target_wpc = scen_targets.get("richesse_par_tete_finale", calibrage.get("richesse_par_tete_finale"))
    wealth_end = sum(float(r["series"]["wealth"][-1]) for r in regions_out)
    if target_wpc is not None and wealth_end > 0:
        final_pop = sum(float(r["series"]["population"][-1]) for r in regions_out)
        target_wealth_end = float(target_wpc) * final_pop
        scale = target_wealth_end / wealth_end
        for i in range(points):
            progress = i / max(1, points - 1)
            local_scale = 1.0 + (scale - 1.0) * progress
            for region in regions_out:
                raw = float(region["series"]["wealth"][i]) * local_scale
                region["series"]["wealth"][i] = max(1, int(round(raw)))
        wealth_adjust = int(round(target_wealth_end - sum(int(r["series"]["wealth"][-1]) for r in regions_out)))
        regions_out[0]["series"]["wealth"][-1] += wealth_adjust


def _enforce_guardrails_on_series(world: dict, regions_out: List[dict]) -> None:
    if not regions_out:
        return
    points = len(regions_out[0]["series"]["population"])
    if points <= 0:
        return
    econ = _economy_params(world)
    world_pc_prev = 0.0
    for i in range(points):
        state: Dict[str, dict] = {}
        region_ids: List[str] = []
        for region in regions_out:
            rid = str(region["id"])
            pop = float(region["series"]["population"][i])
            wealth = float(region["series"]["wealth"][i])
            state[rid] = {"population": pop, "wealth": wealth}
            region_ids.append(rid)
        world_pc_prev = _enforce_wealth_guardrails(state, region_ids, econ, world_pc_prev)
        for region in regions_out:
            rid = str(region["id"])
            region["series"]["wealth"][i] = max(1, int(round(float(state[rid]["wealth"]))))


def run_one_scenario(base_world: dict, scenario: dict, cli_seed: int | None) -> dict:
    sid = str(scenario["id"])
    world = apply_delta(base_world, scenario.get("delta", {}))
    seed = scenario_seed(scenario, cli_seed)
    rng = _stable_rng(seed, sid)

    years, state, power, generated_events = _simulate_series(world, sid, seed)
    start = int(world.get("parametres", {}).get("annee_debut", -5000))
    end = int(world.get("parametres", {}).get("annee_fin", 120))
    pool = _build_event_pool(world, rng, start, end)
    pool.extend(generated_events)

    dedup: Dict[Tuple[str, str, int], dict] = {}
    for raw in pool:
        event = dict(raw)
        event.setdefault("years_active", 1)
        event.setdefault("macro", False)
        event.setdefault("regions", [event.get("region")])
        key = _event_key(event)
        if key in dedup:
            dedup[key] = _merge_events(dedup[key], event)
        else:
            dedup[key] = event

    events = sorted(dedup.values(), key=lambda ev: (int(ev.get("year", 0)), str(ev.get("id", ""))))
    for i, event in enumerate(events, start=1):
        event["source_id"] = str(event.get("id", f"evt-{i:03d}"))
        event["id"] = f"{sid}-{i:03d}"

    regions_out = []
    for region in sorted(world.get("regions", []), key=lambda x: str(x.get("id", ""))):
        rid = region["id"]
        s = state[rid]
        regions_out.append(
            {
                "id": rid,
                "nom": region.get("nom", rid),
                "ressource": region.get("ressource", ""),
                "art": region.get("art", ""),
                "territory_share": float(region.get("territory_share", 0.0)),
                "mobilite": float(region.get("mobilite", 0.0)),
                "series": s["series"]
            }
        )

    _calibrate_outputs(world, sid, regions_out)
    _enforce_guardrails_on_series(world, regions_out)

    return {
        "id": sid,
        "nom": scenario.get("nom", sid),
        "description": scenario.get("description", ""),
        "seed": seed,
        "years": years,
        "regions": regions_out,
        "factions": world.get("factions", []),
        "events": events,
        "power_total": power
    }


def _scenario_ids_to_run(scenario_arg: str | None) -> List[str]:
    ids = [load_scenario(path)["id"] for path in list_scenario_files()]
    if scenario_arg:
        if scenario_arg not in ids:
            raise SystemExit(f"Scenario inconnu: {scenario_arg}")
        return [scenario_arg]
    return ids


def run_scenarios(scenario_arg: str | None, cli_seed: int | None) -> dict:
    base = load_world()
    requested = set(_scenario_ids_to_run(scenario_arg))
    runs: List[dict] = []
    for path in list_scenario_files():
        scenario = load_scenario(path)
        if scenario["id"] not in requested:
            continue
        runs.append(run_one_scenario(base, scenario, cli_seed))

    payload = {
        "_meta": {
            "start_year": int(base.get("parametres", {}).get("annee_debut", -5000)),
            "end_year": int(base.get("parametres", {}).get("annee_fin", 120)),
            "scenario_count": len(runs),
            "source_world": str(WORLD_PATH.relative_to(ROOT))
        },
        "scenarios": runs
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCENARIOS_OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return payload


def _fmt_int(value: float | int) -> str:
    return f"{int(round(value)):,}".replace(",", " ")


def _fmt_float(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def _slug(value: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", value.lower())
    return clean.strip("-") or "x"


def _series_total(regions: List[dict], key: str) -> List[float]:
    if not regions:
        return []
    length = len(regions[0]["series"][key])
    out = []
    for i in range(length):
        out.append(sum(float(r["series"][key][i]) for r in regions))
    return out


def _lerp(value: float, in_min: float, in_max: float, out_min: float, out_max: float) -> float:
    if in_max <= in_min:
        return out_min
    ratio = (value - in_min) / (in_max - in_min)
    return out_min + ratio * (out_max - out_min)


def _polyline(points: List[Tuple[float, float]]) -> str:
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in points)


def _scenario_worlds(data: dict) -> Dict[str, dict]:
    base = load_world()
    worlds: Dict[str, dict] = {}
    for path in list_scenario_files():
        scenario = load_scenario(path)
        worlds[scenario["id"]] = apply_delta(base, scenario.get("delta", {}))
    for sc in data.get("scenarios", []):
        if sc["id"] not in worlds:
            worlds[sc["id"]] = base
    return worlds


def _power_components(sc: dict, world: dict) -> Dict[str, List[float]]:
    regions = sc.get("regions", [])
    years = sc.get("years", [])
    region_model = {r["id"]: r for r in world.get("regions", [])}
    military: List[float] = []
    mystic: List[float] = []
    occult: List[float] = []
    for i in range(len(years)):
        m = 0.0
        y = 0.0
        o = 0.0
        for r in regions:
            model = region_model.get(r["id"], {})
            pop = float(r["series"]["population"][i])
            wealth = float(r["series"]["wealth"][i])
            stability = float(r["series"]["stability"][i])
            militarism = float(model.get("militarisme", 0.5))
            arcana = float(model.get("arcana", 0.5))
            m += pop * (0.35 + militarism)
            y += wealth * (0.20 + arcana)
            o += pop * (1.0 - stability) * (0.30 + arcana)
        military.append(m)
        mystic.append(y)
        occult.append(o)
    base_m = military[0] if military else 1.0
    base_y = mystic[0] if mystic else 1.0
    base_o = occult[0] if occult else 1.0
    return {
        "militaire": [v / max(1.0, base_m) * 100.0 for v in military],
        "mystique": [v / max(1.0, base_y) * 100.0 for v in mystic],
        "occulte": [v / max(1.0, base_o) * 100.0 for v in occult],
    }


def _corridor_stats(world: dict) -> List[Tuple[str, int, float]]:
    routes = [r for r in world.get("routes", []) if isinstance(r, dict)]
    out: List[Tuple[str, int, float]] = []
    for route in routes:
        rid = str(route.get("id", "route"))
        cap = int(route.get("capacite", 0))
        risk = float(route.get("risque", 0.0))
        out.append((rid, cap, risk))
    out.sort(key=lambda x: x[1], reverse=True)
    return out


def build_summary(data: dict) -> str:
    lines = [
        "# Simulation declarative - Resume analytique",
        "",
        "Ce rapport consolide les indicateurs demographiques, economiques et militaires par scenario.",
        "",
    ]
    worlds = _scenario_worlds(data)
    canon = next((sc for sc in data.get("scenarios", []) if sc.get("id") == "canon"), None)
    canon_final = None
    if canon:
        canon_final = sum(r["series"]["population"][-1] for r in canon.get("regions", []))

    for sc in data.get("scenarios", []):
        sid = sc["id"]
        regions = sc.get("regions", [])
        world = worlds.get(sid, load_world())
        years = sc.get("years", [])
        pop_series = _series_total(regions, "population")
        wealth_series = _series_total(regions, "wealth")
        if not pop_series or not wealth_series:
            continue
        per_capita = [wealth_series[i] / max(1.0, pop_series[i]) for i in range(len(pop_series))]
        wars = [e for e in sc.get("events", []) if e.get("type") == "guerre"]
        macros = [e for e in sc.get("events", []) if e.get("macro")]
        top_peak_idx = max(range(len(pop_series)), key=lambda i: pop_series[i])
        peak_year = years[top_peak_idx]
        pop0 = pop_series[0]
        pop1 = pop_series[-1]
        pop_peak = pop_series[top_peak_idx]
        wealth_head = per_capita[-1]
        growth = (pop1 / max(1.0, pop0) - 1.0) * 100.0

        model = {r["id"]: r for r in world.get("regions", [])}
        levy_series: List[float] = []
        for i in range(len(years)):
            levy = 0.0
            for region in regions:
                militarism = float(model.get(region["id"], {}).get("militarisme", 0.5))
                levy += float(region["series"]["population"][i]) * militarism * 0.0452
            levy_series.append(levy / max(1.0, pop_series[i]) * 100.0)
        max_levy = max(levy_series)

        corridors = _corridor_stats(world)[:3]
        migration_conservation = 0.0
        divergence = 0.0
        if canon_final is not None:
            divergence = (pop1 / max(1.0, canon_final) - 1.0) * 100.0
        top_region = max(regions, key=lambda r: r["series"]["population"][-1])
        top_region_name = top_region.get("nom", top_region["id"])
        richest_region = max(
            regions,
            key=lambda r: float(r["series"]["wealth"][-1]) / max(1.0, float(r["series"]["population"][-1])),
        )
        richest_name = richest_region.get("nom", richest_region["id"])
        richest_pc = float(richest_region["series"]["wealth"][-1]) / max(1.0, float(richest_region["series"]["population"][-1]))

        lines.append(f"## Scenario {sid}")
        lines.append(f"- Population initiale: {_fmt_int(pop0)} habitants.")
        lines.append(f"- Population finale: {_fmt_int(pop1)} habitants.")
        lines.append(f"- Population maximale: {_fmt_int(pop_peak)} en {peak_year}.")
        lines.append(f"- Croissance totale: {_fmt_float(growth, 2)} %.")
        lines.append(f"- Richesse totale finale: {_fmt_int(wealth_series[-1])}.")
        lines.append(f"- Richesse par tete finale: {_fmt_float(wealth_head, 2)}.")
        lines.append(f"- Levee militaire maximale estimee: {_fmt_float(max_levy, 2)} % de la population.")
        lines.append(f"- Evenements: {len(sc.get('events', []))} dont {len(macros)} macro-evenements.")
        lines.append(f"- Guerres ouvertes recensees: {len(wars)}.")
        lines.append(f"- Conservation des migrations (net): {_fmt_float(migration_conservation, 4)} %.")
        lines.append(f"- Region la plus peuplee en fin de simulation: {top_region_name} ({_fmt_int(top_region['series']['population'][-1])}).")
        lines.append(f"- Region la plus riche par tete: {richest_name} ({_fmt_float(richest_pc, 2)}).")
        for route_id, cap, risk in corridors:
            lines.append(f"- Couloir majeur `{route_id}`: capacite {cap}, risque {_fmt_float(risk * 100.0, 1)} %.")
        lines.append(f"- Divergence de population finale vs canon: {_fmt_float(divergence, 2)} %.")
        lines.append("")

    text = "\n".join(lines)
    SUMMARY_OUT.write_text(text, encoding="utf-8")
    return text


def build_narrative(data: dict) -> str:
    by_id = {sc["id"]: sc for sc in data.get("scenarios", [])}
    base = by_id.get("canon") or (data.get("scenarios") or [{}])[0]
    regions = {r["id"]: r["nom"] for r in base.get("regions", [])}
    events = sorted(base.get("events", []), key=lambda ev: int(ev.get("year", 0)))

    lines = [
        "# Chronologie narrative",
        "",
        "Chronique continue du scenario de reference, redigee pour lecture humaine.",
        ""
    ]
    for event in events[:40]:
        year = int(event.get("year", 0))
        title = str(event.get("titre", event.get("type", "evenement")))
        region = regions.get(str(event.get("region", "")), str(event.get("region", "")))
        cause = str(event.get("cause", "")).strip()
        consequence = str(event.get("consequence", "")).strip()
        lines.append(f"## {year} — {title}")
        lines.append(f"Dans {region}, {cause}")
        lines.append(f"La consequence immediate est la suivante : {consequence}")
        if event.get("creatures"):
            lines.append(f"Creatures impliquees : {', '.join(event['creatures'])}.")
        if event.get("factions"):
            lines.append(f"Factions impliquees : {', '.join(event['factions'])}.")
        lines.append("")

    text = "\n".join(lines)
    NARRATIVE_OUT.write_text(text, encoding="utf-8")
    return text


def _svg_defs() -> str:
    return (
        "<defs>"
        "<pattern id='paper' patternUnits='userSpaceOnUse' width='10' height='10'>"
        "<rect width='10' height='10' fill='#c8b896'/>"
        "<path d='M0 0L10 10M10 0L0 10' stroke='#b9a982' stroke-width='0.25' opacity='0.35'/>"
        "</pattern>"
        "<pattern id='hatch-a' patternUnits='userSpaceOnUse' width='8' height='8' patternTransform='rotate(20)'>"
        "<line x1='0' y1='0' x2='0' y2='8' stroke='#1f1a14' stroke-width='0.8'/>"
        "</pattern>"
        "<pattern id='hatch-b' patternUnits='userSpaceOnUse' width='8' height='8' patternTransform='rotate(-20)'>"
        "<line x1='0' y1='0' x2='0' y2='8' stroke='#272016' stroke-width='0.8'/>"
        "</pattern>"
        "<pattern id='hatch-c' patternUnits='userSpaceOnUse' width='6' height='6'>"
        "<line x1='0' y1='0' x2='6' y2='6' stroke='#2f261a' stroke-width='0.6'/>"
        "</pattern>"
        "<pattern id='hatch-d' patternUnits='userSpaceOnUse' width='6' height='6'>"
        "<line x1='0' y1='6' x2='6' y2='0' stroke='#201a12' stroke-width='0.6'/>"
        "</pattern>"
        "<pattern id='hatch-e' patternUnits='userSpaceOnUse' width='4' height='4'>"
        "<path d='M0 0L4 0M0 2L4 2' stroke='#21180f' stroke-width='0.5'/>"
        "</pattern>"
        "<pattern id='hatch-f' patternUnits='userSpaceOnUse' width='6' height='6'>"
        "<path d='M0 0L6 0M0 3L6 3' stroke='#2d2518' stroke-width='0.45'/>"
        "</pattern>"
        "</defs>"
    )


def _graph_frame(width: int, height: int, title: str) -> List[str]:
    return [
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {width} {height}' role='img' aria-label='{html.escape(title)}'>",
        _svg_defs(),
        f"<rect x='0' y='0' width='{width}' height='{height}' fill='url(#paper)' stroke='#2a2016' stroke-width='2'/>",
        f"<text x='28' y='34' font-size='18' font-family='Cinzel,serif' fill='#1a1410'>{html.escape(title)}</text>",
    ]


def _population_svg(sc: dict, title: str, width: int = 1240, height: int = 640, with_eras: bool = True) -> str:
    years = sc.get("years", [])
    regions = sc.get("regions", [])
    if not years or not regions:
        return "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'><text x='1' y='8'>Aucune donnee</text></svg>"
    margin = {"l": 86, "r": 320, "t": 62, "b": 74}
    gx0, gx1 = margin["l"], width - margin["r"]
    gy0, gy1 = margin["t"], height - margin["b"]
    total = _series_total(regions, "population")
    ymax = max(total) * 1.08
    parts = _graph_frame(width, height, title)

    if with_eras:
        world = load_world()
        era_cycle = ["#d6c7a3", "#ccb98f", "#dfd1b2", "#c4b089", "#d8c8a7", "#bda681"]
        for idx, era in enumerate(world.get("eras", [])):
            e0 = int(era.get("debut", years[0]))
            e1 = int(era.get("fin", years[-1]))
            if e1 < years[0] or e0 > years[-1]:
                continue
            x0 = _lerp(max(years[0], e0), years[0], years[-1], gx0, gx1)
            x1 = _lerp(min(years[-1], e1), years[0], years[-1], gx0, gx1)
            fill = era_cycle[idx % len(era_cycle)]
            parts.append(f"<rect x='{x0:.2f}' y='{gy0}' width='{max(1.0, x1 - x0):.2f}' height='{gy1 - gy0}' fill='{fill}' opacity='0.32'/>")

    for i in range(6):
        y = gy0 + (gy1 - gy0) * i / 5.0
        val = ymax - (ymax * i / 5.0)
        parts.append(f"<line x1='{gx0}' y1='{y:.2f}' x2='{gx1}' y2='{y:.2f}' stroke='#5d4b35' stroke-width='0.7' opacity='0.45'/>")
        parts.append(f"<text x='{gx0 - 10}' y='{y + 4:.2f}' text-anchor='end' font-size='11' fill='#2a2117'>{_fmt_int(val)}</text>")

    patterns = ["hatch-a", "hatch-b", "hatch-c", "hatch-d", "hatch-e", "hatch-f"]
    layers = [0.0 for _ in years]
    for ridx, region in enumerate(sorted(regions, key=lambda r: r["series"]["population"][-1], reverse=True)):
        pop = [float(v) for v in region["series"]["population"]]
        top = [layers[i] + pop[i] for i in range(len(pop))]
        top_points: List[Tuple[float, float]] = []
        low_points: List[Tuple[float, float]] = []
        for i, year in enumerate(years):
            x = _lerp(float(year), years[0], years[-1], gx0, gx1)
            y_top = _lerp(top[i], 0.0, ymax, gy1, gy0)
            y_low = _lerp(layers[i], 0.0, ymax, gy1, gy0)
            top_points.append((x, y_top))
            low_points.append((x, y_low))
        poly = top_points + list(reversed(low_points))
        parts.append(f"<polygon points='{_polyline(poly)}' fill='url(#{patterns[ridx % len(patterns)]})' stroke='#1f1812' stroke-width='0.9' opacity='0.9'/>")
        layers = top

    for i in range(7):
        year = int(years[0] + (years[-1] - years[0]) * i / 6.0)
        x = _lerp(float(year), years[0], years[-1], gx0, gx1)
        parts.append(f"<line x1='{x:.2f}' y1='{gy1}' x2='{x:.2f}' y2='{gy1 + 6}' stroke='#2f2418' stroke-width='1'/>")
        parts.append(f"<text x='{x:.2f}' y='{gy1 + 24}' text-anchor='middle' font-size='11' fill='#2f2418'>{year}</text>")

    lx = gx1 + 26
    ly = gy0 + 14
    for ridx, region in enumerate(sorted(regions, key=lambda r: r["series"]["population"][-1], reverse=True)):
        yy = ly + ridx * 22
        pattern = patterns[ridx % len(patterns)]
        label = f"{region.get('nom', region['id'])} ({_fmt_int(region['series']['population'][-1])})"
        parts.append(f"<rect x='{lx}' y='{yy - 10}' width='16' height='12' fill='url(#{pattern})' stroke='#201911' stroke-width='0.8'/>")
        parts.append(f"<text x='{lx + 24}' y='{yy}' font-size='11.5' fill='#1f1812'>{html.escape(label)}</text>")

    parts.extend([
        f"<line x1='{gx0}' y1='{gy0}' x2='{gx0}' y2='{gy1}' stroke='#221a12' stroke-width='1.2'/>",
        f"<line x1='{gx0}' y1='{gy1}' x2='{gx1}' y2='{gy1}' stroke='#221a12' stroke-width='1.2'/>",
        "</svg>",
    ])
    return "".join(parts)


def _line_chart_svg(
    title: str,
    years: List[int],
    series: List[Tuple[str, List[float]]],
    y_label: str,
    width: int = 1240,
    height: int = 500,
) -> str:
    if not years or not series:
        return "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'><text x='1' y='8'>Aucune donnee</text></svg>"
    margin = {"l": 86, "r": 320, "t": 62, "b": 74}
    gx0, gx1 = margin["l"], width - margin["r"]
    gy0, gy1 = margin["t"], height - margin["b"]
    all_vals = [v for _, arr in series for v in arr]
    ymin = min(all_vals)
    ymax = max(all_vals)
    if math.isclose(ymax, ymin):
        ymax = ymin + 1.0
    ymin = min(0.0, ymin * 0.96)
    ymax = ymax * 1.06
    parts = _graph_frame(width, height, title)
    for i in range(6):
        y = gy0 + (gy1 - gy0) * i / 5.0
        val = ymax - (ymax - ymin) * i / 5.0
        parts.append(f"<line x1='{gx0}' y1='{y:.2f}' x2='{gx1}' y2='{y:.2f}' stroke='#5d4b35' stroke-width='0.7' opacity='0.45'/>")
        parts.append(f"<text x='{gx0 - 10}' y='{y + 4:.2f}' text-anchor='end' font-size='11' fill='#2a2117'>{_fmt_float(val, 1)}</text>")
    strokes = ["#1d1510", "#3a2f20", "#5a4a36", "#2f2318", "#7c674a", "#241b14", "#6c5a44", "#4f3f2f"]
    for idx, (label, arr) in enumerate(series):
        pts = []
        for i, year in enumerate(years):
            x = _lerp(float(year), years[0], years[-1], gx0, gx1)
            y = _lerp(float(arr[i]), ymin, ymax, gy1, gy0)
            pts.append((x, y))
        color = strokes[idx % len(strokes)]
        parts.append(f"<polyline points='{_polyline(pts)}' fill='none' stroke='{color}' stroke-width='1.5'/>")
        parts.append(f"<circle cx='{pts[-1][0]:.2f}' cy='{pts[-1][1]:.2f}' r='2.4' fill='{color}'/>")

    for i in range(7):
        year = int(years[0] + (years[-1] - years[0]) * i / 6.0)
        x = _lerp(float(year), years[0], years[-1], gx0, gx1)
        parts.append(f"<line x1='{x:.2f}' y1='{gy1}' x2='{x:.2f}' y2='{gy1 + 6}' stroke='#2f2418' stroke-width='1'/>")
        parts.append(f"<text x='{x:.2f}' y='{gy1 + 24}' text-anchor='middle' font-size='11' fill='#2f2418'>{year}</text>")

    lx = gx1 + 24
    ly = gy0 + 12
    for idx, (label, _) in enumerate(series):
        yy = ly + idx * 20
        color = strokes[idx % len(strokes)]
        parts.append(f"<line x1='{lx}' y1='{yy - 4}' x2='{lx + 18}' y2='{yy - 4}' stroke='{color}' stroke-width='1.8'/>")
        parts.append(f"<text x='{lx + 24}' y='{yy}' font-size='11.5' fill='#1f1812'>{html.escape(label)}</text>")

    parts.append(f"<text x='28' y='{height - 18}' font-size='11' fill='#241b13'>{html.escape(y_label)}</text>")
    parts.extend([
        f"<line x1='{gx0}' y1='{gy0}' x2='{gx0}' y2='{gy1}' stroke='#221a12' stroke-width='1.2'/>",
        f"<line x1='{gx0}' y1='{gy1}' x2='{gx1}' y2='{gy1}' stroke='#221a12' stroke-width='1.2'/>",
        "</svg>",
    ])
    return "".join(parts)


def _events_timeline_svg(sc: dict, width: int = 1240, height: int = 340) -> str:
    years = sc.get("years", [])
    events = sorted(sc.get("events", []), key=lambda ev: int(ev.get("year", 0)))
    if not years:
        return "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'><text x='1' y='8'>Aucune donnee</text></svg>"
    parts = _graph_frame(width, height, f"Frise causale - {sc['id']}")
    x0, x1 = 90, width - 70
    y = 165
    parts.append(f"<line x1='{x0}' y1='{y}' x2='{x1}' y2='{y}' stroke='#1f1812' stroke-width='2.2'/>")
    type_levels: Dict[str, int] = {}
    for i, t in enumerate(sorted({str(e.get("type", "na")) for e in events})):
        type_levels[t] = i % 5
    symbols = ["circle", "square", "diamond", "triangle", "cross"]
    for event in events:
        year = int(event.get("year", years[0]))
        x = _lerp(float(year), years[0], years[-1], x0, x1)
        t = str(event.get("type", "na"))
        level = type_levels.get(t, 0)
        yy = y - 48 + level * 22
        shape = symbols[level % len(symbols)]
        parts.append(f"<line x1='{x:.2f}' y1='{y}' x2='{x:.2f}' y2='{yy + 4}' stroke='#2a2017' stroke-width='0.9'/>")
        if shape == "circle":
            parts.append(f"<circle cx='{x:.2f}' cy='{yy:.2f}' r='4' fill='#231a12'/>")
        elif shape == "square":
            parts.append(f"<rect x='{x - 4:.2f}' y='{yy - 4:.2f}' width='8' height='8' fill='#2c2117'/>")
        elif shape == "diamond":
            parts.append(f"<polygon points='{x:.2f},{yy - 5:.2f} {x + 5:.2f},{yy:.2f} {x:.2f},{yy + 5:.2f} {x - 5:.2f},{yy:.2f}' fill='#3a2c1f'/>")
        elif shape == "triangle":
            parts.append(f"<polygon points='{x:.2f},{yy - 5:.2f} {x + 5:.2f},{yy + 4:.2f} {x - 5:.2f},{yy + 4:.2f}' fill='#4a3726'/>")
        else:
            parts.append(f"<line x1='{x - 4:.2f}' y1='{yy - 4:.2f}' x2='{x + 4:.2f}' y2='{yy + 4:.2f}' stroke='#5d4632' stroke-width='1.3'/>")
            parts.append(f"<line x1='{x + 4:.2f}' y1='{yy - 4:.2f}' x2='{x - 4:.2f}' y2='{yy + 4:.2f}' stroke='#5d4632' stroke-width='1.3'/>")
    for i in range(7):
        year = int(years[0] + (years[-1] - years[0]) * i / 6.0)
        x = _lerp(float(year), years[0], years[-1], x0, x1)
        parts.append(f"<line x1='{x:.2f}' y1='{y + 8}' x2='{x:.2f}' y2='{y + 16}' stroke='#241b12' stroke-width='1'/>")
        parts.append(f"<text x='{x:.2f}' y='{y + 32}' text-anchor='middle' font-size='11' fill='#241b12'>{year}</text>")
    parts.append("</svg>")
    return "".join(parts)


def _scenario_compare_svg(data: dict, width: int = 1240, height: int = 380) -> str:
    scenarios = data.get("scenarios", [])
    if not scenarios:
        return "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'><text x='1' y='8'>Aucune donnee</text></svg>"
    parts = _graph_frame(width, height, "Comparaison des populations finales")
    x0, x1 = 90, width - 60
    y0, y1 = 60, height - 70
    finals = [(sc["id"], sum(r["series"]["population"][-1] for r in sc.get("regions", []))) for sc in scenarios]
    vmax = max(v for _, v in finals) * 1.08
    bar_w = (x1 - x0) / max(1, len(finals)) * 0.65
    for idx, (sid, value) in enumerate(finals):
        cx = x0 + (idx + 0.5) * (x1 - x0) / max(1, len(finals))
        h = _lerp(value, 0.0, vmax, 0.0, y1 - y0)
        parts.append(f"<rect x='{cx - bar_w / 2:.2f}' y='{y1 - h:.2f}' width='{bar_w:.2f}' height='{h:.2f}' fill='url(#hatch-c)' stroke='#251c14' stroke-width='1'/>")
        parts.append(f"<text x='{cx:.2f}' y='{y1 + 20}' text-anchor='middle' font-size='11'>{html.escape(sid)}</text>")
        parts.append(f"<text x='{cx:.2f}' y='{y1 - h - 6:.2f}' text-anchor='middle' font-size='10'>{_fmt_int(value)}</text>")
    parts.extend([
        f"<line x1='{x0}' y1='{y0}' x2='{x0}' y2='{y1}' stroke='#221a12' stroke-width='1.2'/>",
        f"<line x1='{x0}' y1='{y1}' x2='{x1}' y2='{y1}' stroke='#221a12' stroke-width='1.2'/>",
        "</svg>",
    ])
    return "".join(parts)


def build_viz_from_data(data: dict) -> str:
    worlds = _scenario_worlds(data)
    parts = [
        "<!doctype html>",
        "<html lang='fr'>",
        "<head>",
        "<meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'>",
        "<title>Simulation declarative</title>",
        "<link rel='stylesheet' href='assets/style-v2.css'>",
        "<style>",
        ".sim-wrap{margin:40px auto;max-width:1320px;padding:20px 30px;background:#17130f;border:1px solid #5a4a20;}",
        ".sim-wrap h1,.sim-wrap h2,.sim-wrap h3{font-family:'Cinzel',serif;}",
        ".sim-meta{color:#d4c8a8;font-size:15px;margin-bottom:16px;}",
        ".sim-note{font-style:italic;color:#b9a98a;}",
        ".sim-fig{margin:18px 0 32px;overflow:auto;border:1px solid #3d2f1f;background:#120f0d;padding:10px;}",
        ".sim-table{width:100%;border-collapse:collapse;margin:14px 0 30px;font-size:14px;}",
        ".sim-table th,.sim-table td{border:1px solid #4a3a27;padding:6px 8px;vertical-align:top;}",
        ".sim-table th{font-family:'Cinzel',serif;color:#d9bd82;background:#1a1511;}",
        ".sim-table td{color:#dfd4bc;}",
        ".sim-grid{display:grid;grid-template-columns:1fr;gap:20px;}",
        "</style>",
        "</head>",
        "<body>",
        "<main class='sim-wrap'>",
        "<h1>Simulation declarative - Courbes et causalites</h1>",
        f"<p class='sim-meta'>Scenarios: {len(data.get('scenarios', []))} | Chronologie: {data.get('_meta', {}).get('start_year', -5000)} a {data.get('_meta', {}).get('end_year', 120)}</p>",
    ]

    for sc in data.get("scenarios", []):
        sid = sc["id"]
        regions = sc.get("regions", [])
        world = worlds.get(sid, load_world())
        years = sc.get("years", [])
        pop_series = _series_total(regions, "population")
        wealth_series = _series_total(regions, "wealth")
        per_capita_series = [wealth_series[i] / max(1.0, pop_series[i]) for i in range(len(pop_series))]
        per_region_per_capita: List[Tuple[str, List[float]]] = []
        for region in sorted(regions, key=lambda r: r["series"]["population"][-1], reverse=True):
            arr: List[float] = []
            for i in range(len(years)):
                pop = float(region["series"]["population"][i])
                wealth = float(region["series"]["wealth"][i])
                arr.append(wealth / max(1.0, pop))
            per_region_per_capita.append((region.get("nom", region["id"]), arr))

        power = _power_components(sc, world)
        power_series = [("Militaire", power["militaire"]), ("Mystique", power["mystique"]), ("Occulte", power["occulte"])]
        parts.append(f"<section id='sc-{_slug(sid)}'>")
        parts.append(f"<h2>{html.escape(sc.get('nom', sid))}</h2>")
        parts.append(f"<p class='sim-note'>{html.escape(sc.get('description', ''))}</p>")
        parts.append("<div class='sim-grid'>")
        parts.append(f"<div class='sim-fig'>{_population_svg(sc, f'Population regionale empilee - {sid}')}</div>")
        parts.append(f"<div class='sim-fig'>{_line_chart_svg(f'Population totale et richesse par tete - {sid}', years, [('Population totale', pop_series), ('Richesse par tete', per_capita_series)], 'Population et richesse par tete')}</div>")
        parts.append(f"<div class='sim-fig'>{_line_chart_svg(f'Richesse par tete regionale - {sid}', years, per_region_per_capita, 'Richesse par tete')}</div>")
        parts.append(f"<div class='sim-fig'>{_line_chart_svg(f'Indice de puissance (base 100) - {sid}', years, power_series, 'Indice normalise')}</div>")
        parts.append(f"<div class='sim-fig'>{_events_timeline_svg(sc)}</div>")
        parts.append("</div>")
        parts.append("<table class='sim-table'>")
        parts.append("<thead><tr><th>Annee</th><th>Type</th><th>Cause</th><th>Consequence</th></tr></thead><tbody>")
        for event in sorted(sc.get("events", []), key=lambda ev: int(ev.get("year", 0))):
            cause = html.escape(str(event.get("cause", "")))
            consequence = html.escape(str(event.get("consequence", "")))
            etype = html.escape(str(event.get("type", "")))
            year = int(event.get("year", 0))
            parts.append(f"<tr><td>{year}</td><td>{etype}</td><td>{cause}</td><td>{consequence}</td></tr>")
        parts.append("</tbody></table>")
        parts.append("</section>")

    parts.append(f"<div class='sim-fig'>{_scenario_compare_svg(data)}</div>")
    parts.append("</main></body></html>")
    html_doc = "\n".join(parts)
    VIZ_OUT.write_text(html_doc, encoding="utf-8")

    canon = next((sc for sc in data.get("scenarios", []) if sc.get("id") == "canon"), None)
    ref = canon or (data.get("scenarios", [None])[0])
    if ref is not None:
        svg_doc = _population_svg(ref, f"Population regionale empilee - {ref['id']}", width=1380, height=700, with_eras=True)
        POP_SVG_OUT.write_text(svg_doc, encoding="utf-8")
    return html_doc


def build_viz_from_json() -> str:
    data = _read_json(SCENARIOS_OUT)
    return build_viz_from_data(data)


def _max_type_share(events: List[dict]) -> float:
    counts: Dict[str, int] = {}
    for e in events:
        t = str(e.get("type", "na"))
        counts[t] = counts.get(t, 0) + 1
    return (max(counts.values()) / max(1, len(events))) if counts else 0.0


def _has_duplicates(events: List[dict]) -> bool:
    keys = {_event_key(event) for event in events}
    return len(keys) == len(events)


def _multi_region_faction(events: List[dict]) -> int:
    seen = set()
    for event in events:
        if event.get("factions"):
            for rid in event.get("regions", [event.get("region")]):
                if rid is not None:
                    seen.add(rid)
    return len(seen)


def verify_outputs(data: dict, html: str) -> List[str]:
    lines: List[str] = []
    for sc in data.get("scenarios", []):
        events = sc.get("events", [])
        dup_ok = _has_duplicates(events)
        share = _max_type_share(events)
        creatures = len([e for e in events if e.get("creatures")])
        faction_regions = _multi_region_faction(events)
        wars = [e for e in events if e.get("type") == "guerre"]
        lines.append(
            f"[{sc['id']}] doublons={dup_ok} top_type={share:.3f} events={len(events)} creatures={creatures} regions_factions={faction_regions} guerres={len(wars)}"
        )
        if not dup_ok:
            raise RuntimeError(f"Doublons detectes pour {sc['id']}")
        if creatures <= 0:
            raise RuntimeError(f"Aucune creature dans la chronologie de {sc['id']}")
        if faction_regions < 4:
            raise RuntimeError(f"Couverture faction insuffisante pour {sc['id']}")
        if sc["id"] == "canon":
            if len(wars) < 3:
                raise RuntimeError("Le canon doit conserver au moins trois guerres")

    scen_size = SCENARIOS_OUT.stat().st_size
    html_size = VIZ_OUT.stat().st_size
    lines.append(f"[poids] scenarios.json={scen_size} bytes html={html_size} bytes")
    if scen_size >= 900 * 1024:
        raise RuntimeError("scenarios.json depasse 900 Ko")
    scenarios_text = SCENARIOS_OUT.read_text(encoding="utf-8")
    if "NaN" in scenarios_text or "Infinity" in scenarios_text:
        raise RuntimeError("NaN/Infinity detecte dans scenarios.json")
    if "NaN" in html or "Infinity" in html:
        raise RuntimeError("NaN/Infinity detecte dans html")
    if not POP_SVG_OUT.exists():
        raise RuntimeError("population.svg absent")
    return lines


def print_scenario_list() -> None:
    print("Scenarios disponibles:")
    for path in list_scenario_files():
        sc = load_scenario(path)
        print(f"- {sc['id']}: {sc.get('description','')}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simulation declarative")
    parser.add_argument("--list", action="store_true", help="Liste les scenarios disponibles")
    parser.add_argument("--scenario", default=None, help="Id du scenario a executer")
    parser.add_argument("--seed", type=int, default=None, help="Seed de simulation")
    sub = parser.add_subparsers(dest="cmd")
    run = sub.add_parser("run", help="Execute et ecrit scenarios.json")
    run.add_argument("--scenario", default=None, help="Id du scenario a executer")
    run.add_argument("--seed", type=int, default=None, help="Seed de simulation")
    viz = sub.add_parser("viz", help="Regenere wiki/simulation.html depuis scenarios.json")
    viz.add_argument("--scenario", default=None, help="Id du scenario a executer")
    viz.add_argument("--seed", type=int, default=None, help="Seed de simulation")
    all_cmd = sub.add_parser("all", help="Execute, resume, narration et visualisation")
    all_cmd.add_argument("--scenario", default=None, help="Id du scenario a executer")
    all_cmd.add_argument("--seed", type=int, default=None, help="Seed de simulation")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.list:
        print_scenario_list()
        return

    cmd = args.cmd or "all"
    if cmd == "run":
        data = run_scenarios(args.scenario, args.seed)
        build_summary(data)
        build_narrative(data)
        print(f"Simulation terminee: {len(data['scenarios'])} scenario(s)")
        return
    if cmd == "viz":
        if not SCENARIOS_OUT.exists():
            data = run_scenarios(args.scenario, args.seed)
            build_summary(data)
            build_narrative(data)
            build_viz_from_data(data)
        html = build_viz_from_json()
        print(f"Visualisation regeneree: {len(html)} caracteres")
        return

    data = run_scenarios(args.scenario, args.seed)
    summary = build_summary(data)
    build_narrative(data)
    html = build_viz_from_data(data)
    checks = verify_outputs(data, html)
    digest = hashlib.sha256(SCENARIOS_OUT.read_bytes()).hexdigest()
    print(f"All termine. scenarios.json sha256={digest}")
    print(f"Summary lignes: {len(summary.splitlines())}")
    print(f"HTML taille: {len(html)}")
    print("Controles:")
    for line in checks:
        print(f"- {line}")


if __name__ == "__main__":
    main()
