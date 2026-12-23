#!/usr/bin/env python3
"""Mesure de divergence structurelle des histoires alternatives."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
SIM_PATH = ROOT / "tools" / "sim.py"
OUT_PATH = ROOT / "data" / "sim" / "scenarios.json"
SCENARIO_DIR = ROOT / "data" / "simulation" / "scenarios"
PC_MIN = 3.0
PC_MAX = 30.0


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _run(cmd: List[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout + proc.stderr)


def _run_scenario(py_bin: str, sid: str) -> dict:
    rc, out = _run([py_bin, str(SIM_PATH), "all", "--scenario", sid])
    if rc != 0:
        raise RuntimeError(f"Echec simulation {sid}: {out.strip()[:180]}")
    payload = json.loads(OUT_PATH.read_text(encoding="utf-8"))
    scenarios = payload.get("scenarios", [])
    if len(scenarios) != 1:
        raise RuntimeError(f"Sortie inattendue pour {sid}: {len(scenarios)} scenario(s)")
    return scenarios[0]


def _scenario_ids() -> List[str]:
    ids: List[str] = []
    for path in sorted(SCENARIO_DIR.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        sid = payload.get("id")
        if sid:
            ids.append(str(sid))
    if "canon" in ids:
        return ["canon"] + [sid for sid in ids if sid != "canon"]
    return ids


def _base_world() -> dict:
    return _read_json(ROOT / "data" / "simulation" / "world.json")


def _scenario_delta(sid: str) -> dict:
    for path in sorted(SCENARIO_DIR.glob("*.json")):
        payload = _read_json(path)
        if str(payload.get("id")) == sid:
            return payload.get("delta", {})
    return {}


def _deep_merge(base: dict, patch: dict) -> dict:
    merged = dict(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _id_map(items: list) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for item in items:
        if isinstance(item, dict) and "id" in item:
            out[str(item["id"])] = dict(item)
    return out


def _list_from_map(mapping: Dict[str, dict]) -> list:
    return [mapping[key] for key in sorted(mapping)]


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
    if not any(k in ops for k in {"ajouter", "modifier", "supprimer"}):
        mod_items = ops

    if isinstance(add_items, list):
        for entry in add_items:
            if isinstance(entry, dict) and "id" in entry:
                mapping[str(entry["id"])] = dict(entry)
    if isinstance(mod_items, dict):
        for item_id, patch in mod_items.items():
            sid = str(item_id)
            if sid in mapping and isinstance(patch, dict):
                mapping[sid] = _deep_merge(mapping[sid], patch)
    if isinstance(del_items, list):
        for item_id in del_items:
            mapping.pop(str(item_id), None)
    return _list_from_map(mapping)


def _apply_delta(world: dict, delta: dict) -> dict:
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
    return out


def _mineral_weight(mineral_id: str) -> float:
    weights = {"fer": 1.0, "sel": 0.82, "soufre": 1.18}
    return float(weights.get(mineral_id, 0.75))


def _minerals_accessible(geo: dict) -> float:
    minerals = [m for m in geo.get("mineraux", []) if isinstance(m, dict)]
    if not minerals:
        return 0.0
    num = 0.0
    den = 0.0
    for item in minerals:
        abundance = max(0.0, min(1.0, float(item.get("abondance", 0.0))))
        access = max(0.0, min(1.0, float(item.get("accessibilite", 0.0))))
        w = _mineral_weight(str(item.get("id", "")))
        num += math.sqrt(abundance * access) * w
        den += w
    return num / max(1e-9, den)


def _rank(values: List[float]) -> List[float]:
    indexed = sorted(enumerate(values), key=lambda x: x[1])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(indexed):
        j = i
        while j + 1 < len(indexed) and math.isclose(indexed[j + 1][1], indexed[i][1], abs_tol=1e-12):
            j += 1
        avg_rank = (i + j + 2) / 2.0
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_rank
        i = j + 1
    return ranks


def _pearson(a: List[float], b: List[float]) -> float:
    if len(a) != len(b) or len(a) < 2:
        return 0.0
    ma = sum(a) / len(a)
    mb = sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    da = math.sqrt(sum((x - ma) ** 2 for x in a))
    db = math.sqrt(sum((y - mb) ** 2 for y in b))
    if da <= 1e-12 or db <= 1e-12:
        return 0.0
    return num / (da * db)


def _spearman(a: List[float], b: List[float]) -> float:
    return _pearson(_rank(a), _rank(b))


def _type_distribution(events: List[dict]) -> Dict[str, float]:
    selected = [e for e in events if not str(e.get("source_id", "")).startswith("auto-")]
    if not selected:
        selected = list(events)
    counts = Counter(str(e.get("type", "na")) for e in selected)
    total = max(1, sum(counts.values()))
    return {k: counts[k] / total for k in counts}


def _tv_distance(a: Dict[str, float], b: Dict[str, float]) -> float:
    keys = set(a) | set(b)
    # Distance de variation totale: 0 (identique) -> 1 (disjoint).
    return 0.5 * sum(abs(a.get(k, 0.0) - b.get(k, 0.0)) for k in keys)


def _scenario_metrics(sc: dict) -> dict:
    regions = sc.get("regions", [])
    events = sc.get("events", [])
    pop = sum(int(r["series"]["population"][-1]) for r in regions)
    wealth = sum(int(r["series"]["wealth"][-1]) for r in regions)
    wars = sum(1 for e in events if str(e.get("type")) in {"guerre", "bataille", "front"})
    dominant = max(regions, key=lambda r: r["series"]["population"][-1])["id"] if regions else "na"
    pop_series = [sum(int(r["series"]["population"][i]) for r in regions) for i in range(len(sc.get("years", [])))]
    wealth_series = [sum(int(r["series"]["wealth"][i]) for r in regions) for i in range(len(sc.get("years", [])))]
    pc_series = [wealth_series[i] / max(1, pop_series[i]) for i in range(len(pop_series))]
    mig_imbalance = 0.0
    if pop_series:
        max_abs = 0.0
        for idx, _ in enumerate(sc.get("years", [])):
            net = 0.0
            for region in regions:
                arr = region["series"].get("migration_net")
                if arr and idx < len(arr):
                    net += float(arr[idx])
            max_abs = max(max_abs, abs(net))
        mig_imbalance = max_abs / max(1.0, float(pop_series[0])) * 100.0
    return {
        "pop": pop,
        "wealth": wealth,
        "wars": wars,
        "dominant": dominant,
        "types": _type_distribution(events),
        "events": len(events),
        "pc_min": min(pc_series) if pc_series else 0.0,
        "pc_avg": (sum(pc_series) / max(1, len(pc_series))) if pc_series else 0.0,
        "pc_max": max(pc_series) if pc_series else 0.0,
        "years": list(sc.get("years", [])),
        "migration_delta": mig_imbalance,
    }


def _canonical_geology_report(canon_raw: dict) -> dict:
    world = _apply_delta(_base_world(), _scenario_delta("canon"))
    model = {str(r.get("id")): r for r in world.get("regions", []) if isinstance(r, dict)}
    events = [e for e in canon_raw.get("events", []) if isinstance(e, dict)]
    causal_types = {
        "guerre",
        "extermination",
        "rancon",
        "blocus",
        "terreur",
        "attaque",
        "catastrophe",
        "destruction",
        "epuisement-minier",
        "eruption",
        "raid-nomade",
        "revolte",
        "greve",
        "schisme",
        "alliance",
        "marche",
        "reforme",
        "concile",
        "invention",
    }
    rows = []
    signals: List[float] = []
    realized: List[float] = []
    rounded_counter: Counter[float] = Counter()
    for region in canon_raw.get("regions", []):
        rid = str(region.get("id", ""))
        pop = float(region["series"]["population"][-1])
        wealth = float(region["series"]["wealth"][-1])
        pc = wealth / max(1.0, pop)
        rounded_counter[round(pc, 2)] += 1
        geo = model.get(rid, {}).get("geologie", {})
        fert = max(0.0, min(1.0, float(geo.get("fertilite", 0.0))))
        minerals = _minerals_accessible(geo)
        signal = fert + minerals
        expected_pc = PC_MIN + (PC_MAX - PC_MIN) * (math.log1p(2.9 * max(0.0, min(1.0, signal / 2.0))) / math.log1p(2.9))
        delta_ratio = (pc - expected_pc) / max(1e-9, expected_pc)
        region_events = [e for e in events if rid in [str(x) for x in e.get("regions", [e.get("region", "")])]]
        causal = [e for e in region_events if str(e.get("type", "")) in causal_types]
        explanation = "aucun evenement causal"
        if causal:
            picked = max(causal, key=lambda e: (float(e.get("amplitude", 0.0)), int(e.get("year", 0))))
            explanation = f"{picked.get('type', 'na')} ({picked.get('year', 0)})"
        rows.append(
            {
                "region": rid,
                "fertilite": fert,
                "mineraux_accessibles": minerals,
                "richesse_pc": pc,
                "expected_pc": expected_pc,
                "ecart_ratio": delta_ratio,
                "has_causal_event": bool(causal),
                "explanation": explanation,
            }
        )
        signals.append(signal)
        realized.append(pc)
    duplicates = sum(v - 1 for v in rounded_counter.values() if v > 1)
    outliers_without_event = [
        row["region"] for row in rows if abs(row["ecart_ratio"]) > 0.40 and not row["has_causal_event"]
    ]
    return {
        "rows": sorted(rows, key=lambda x: x["region"]),
        "spearman": _spearman(signals, realized),
        "duplicate_pairs": duplicates,
        "outliers_without_event": outliers_without_event,
    }


def evaluate(py_bin: str) -> tuple[dict, list, bool, dict, dict]:
    scenario_ids = _scenario_ids()
    if "canon" not in scenario_ids:
        raise RuntimeError("Le scenario canon est introuvable.")
    canon_a = _run_scenario(py_bin, "canon")
    canon_b = _run_scenario(py_bin, "canon")
    deterministic = json.dumps(canon_a, sort_keys=True, separators=(",", ":")) == json.dumps(
        canon_b, sort_keys=True, separators=(",", ":")
    )
    raw = {"canon": canon_a}
    for sid in scenario_ids:
        if sid == "canon":
            continue
        raw[sid] = _run_scenario(py_bin, sid)
    metrics = {sid: _scenario_metrics(raw[sid]) for sid in scenario_ids}
    canon = metrics["canon"]
    rows = []
    for sid in scenario_ids:
        m = metrics[sid]
        if sid == "canon":
            rows.append({"scenario": sid, **m, "score": 0, "flags": []})
            continue
        flags = []
        if abs(m["pop"] - canon["pop"]) / max(1, canon["pop"]) > 0.10:
            flags.append("pop")
        if abs(m["wealth"] - canon["wealth"]) / max(1, canon["wealth"]) > 0.12:
            flags.append("richesse")
        if abs(m["wars"] - canon["wars"]) / max(1, canon["wars"]) > 0.10:
            flags.append("guerres")
        if m["dominant"] != canon["dominant"]:
            flags.append("region")
        if _tv_distance(m["types"], canon["types"]) > 0.07:
            flags.append("types")
        rows.append({"scenario": sid, **m, "score": len(flags), "flags": flags})

    guardrail_failures: dict[str, list[str]] = {}
    for sid in scenario_ids:
        m = metrics[sid]
        failures: list[str] = []
        years = m["years"]
        for idx, year in enumerate(years):
            # Recomposition via population et richesse de chaque region.
            total_pop = 0.0
            total_wealth = 0.0
            for region in raw[sid].get("regions", []):
                pop_v = float(region["series"]["population"][idx])
                wealth_v = float(region["series"]["wealth"][idx])
                if not math.isfinite(pop_v) or not math.isfinite(wealth_v):
                    failures.append(f"region {region['id']} annee {year}: valeur non numerique")
                    continue
                total_pop += pop_v
                total_wealth += wealth_v
                region_pc = wealth_v / max(1.0, pop_v)
                if not math.isfinite(region_pc):
                    failures.append(f"region {region['id']} annee {year}: richesse/tete non numerique")
                    continue
                if region_pc < PC_MIN or region_pc > PC_MAX:
                    failures.append(f"region {region['id']} annee {year}: {region_pc:.2f}")
            world_pc = total_wealth / max(1.0, total_pop)
            if not math.isfinite(world_pc):
                failures.append(f"monde annee {year}: richesse/tete non numerique")
                continue
            if world_pc < PC_MIN or world_pc > PC_MAX:
                failures.append(f"monde annee {year}: {world_pc:.2f}")
            if len(failures) >= 25:
                failures.append("... autres depassements non affiches")
                break
        guardrail_failures[sid] = failures
    geology = _canonical_geology_report(raw["canon"])
    return metrics, rows, deterministic, guardrail_failures, geology


def print_report(rows: list, geology: dict) -> None:
    print(
        f"{'scenario':<20}{'pop':>11}{'richesse':>12}{'pc min/moy/max':>21}"
        f"{'region_dom.':>14}{'guerres':>9}{'score':>12}"
    )
    for row in rows:
        pop_m = row["pop"] / 1_000_000
        wealth_m = row["wealth"] / 1_000_000
        pc_triplet = f"{row['pc_min']:.1f}/{row['pc_avg']:.1f}/{row['pc_max']:.1f}"
        flags = ",".join(row.get("flags", []))
        if row["scenario"] == "canon":
            print(
                f"{row['scenario']:<20}{pop_m:>10.1f}M{wealth_m:>11.0f}M{pc_triplet:>21}"
                f"{row['dominant']:>14}{row['wars']:>9}{'-':>12}"
            )
            continue
        print(
            f"{row['scenario']:<20}{pop_m:>10.1f}M{wealth_m:>11.0f}M{pc_triplet:>21}"
            f"{row['dominant']:>14}{row['wars']:>9}{row['score']:>4}/5 {flags}"
        )
    print("")
    print(
        "canon: "
        f"spearman(fertilite+mineraux_accessibles, richesse/tete)={geology['spearman']:.3f} | "
        f"doublons au centieme={geology['duplicate_pairs']} | "
        f"ecarts>40% sans cause={len(geology['outliers_without_event'])}"
    )


def check_constraints(metrics: dict, rows: list, deterministic: bool, guardrails: dict, geology: dict) -> list[str]:
    failures: list[str] = []
    alt_rows = [r for r in rows if r["scenario"] != "canon"]
    weak = [r["scenario"] for r in alt_rows if r["score"] < 3]
    if weak:
        failures.append(f"Scenarios sous le seuil 3/5: {', '.join(weak)}")

    war_counts = {m["wars"] for m in metrics.values()}
    if len(war_counts) < 2:
        failures.append("Nombre de guerres identique pour tous les scenarios")
    if not deterministic:
        failures.append("Simulation non deterministe sur deux runs canon consecutifs")
    if geology["spearman"] < 0.5:
        failures.append(f"Correlation de rang insuffisante sur canon ({geology['spearman']:.3f} < 0.500)")
    if geology["duplicate_pairs"] > 0:
        failures.append(f"Doublons de richesse/tete au centieme sur canon: {geology['duplicate_pairs']}")
    if geology["outliers_without_event"]:
        failures.append(
            "Regions avec ecart >40% sans evenement causal: "
            + ", ".join(geology["outliers_without_event"])
        )

    for sid, m in metrics.items():
        if not (1_000_000 <= m["pop"] <= 25_000_000):
            failures.append(f"Population hors garde-fou ({sid}={m['pop']})")
        if m["pc_min"] < PC_MIN or m["pc_max"] > PC_MAX:
            failures.append(
                f"Richesse par tete hors bande ({sid}: min={m['pc_min']:.2f} max={m['pc_max']:.2f})"
            )
        if m["migration_delta"] > 0.5:
            failures.append(f"Conservation migrations hors seuil ({sid}: {m['migration_delta']:.3f}%)")
    for sid, items in guardrails.items():
        if items:
            failures.append(f"Depassements richesse/tete {sid}: {items[0]}")
    return failures


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Mesure de divergence structurelle des scenarios")
    parser.add_argument("--python", default=sys.executable, help="Binaire Python a utiliser")
    parser.add_argument("--strict", action="store_true", help="Retourne un code non-zero si les criteres ne passent pas")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    metrics, rows, deterministic, guardrails, geology = evaluate(args.python)
    print_report(rows, geology)
    failures = check_constraints(metrics, rows, deterministic, guardrails, geology)
    if failures:
        print("\nEchecs:")
        for item in failures:
            print(f"- {item}")
        print("\nDetail des depassements richesse/tete:")
        for sid in _scenario_ids():
            if guardrails.get(sid):
                print(f"- {sid}")
                for msg in guardrails[sid][:8]:
                    print(f"  - {msg}")
    else:
        print("\nTous les criteres de divergence sont verts.")
    return 1 if (args.strict and failures) else 0


if __name__ == "__main__":
    raise SystemExit(main())
