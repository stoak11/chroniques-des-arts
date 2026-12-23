#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path
import importlib.util


ROOT = Path("/home/debian/work/roman")
PLAN_PATH = ROOT / "data/roman/livre-1/plan-chapitres.md"
SCENARIOS_PATH = ROOT / "data/sim/scenarios.json"
TIMELINE_PATH = ROOT / "timeline.json"
STORY_ENGINE_V2_PATH = ROOT / "story_engine_v2.py"


def load_events():
    events = set()
    sources = []

    if SCENARIOS_PATH.exists():
        with SCENARIOS_PATH.open(encoding="utf-8") as fh:
            data = json.load(fh)
        stack = [data]
        while stack:
            cur = stack.pop()
            if isinstance(cur, dict):
                y = cur.get("year")
                t = cur.get("title")
                if isinstance(y, int) and isinstance(t, str):
                    events.add((y, t.strip()))
                stack.extend(cur.values())
            elif isinstance(cur, list):
                stack.extend(cur)
        sources.append(str(SCENARIOS_PATH))

    if TIMELINE_PATH.exists():
        with TIMELINE_PATH.open(encoding="utf-8") as fh:
            data = json.load(fh)
        for era in data.get("timeline", []):
            for ev in era.get("events", []):
                y = ev.get("year", era.get("year"))
                t = ev.get("title")
                if isinstance(y, int) and isinstance(t, str):
                    events.add((y, t.strip()))
        sources.append(str(TIMELINE_PATH))

    if STORY_ENGINE_V2_PATH.exists():
        spec = importlib.util.spec_from_file_location("story_engine_v2_local", STORY_ENGINE_V2_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for ev in getattr(module, "BASE_EVENTS", []):
            y = ev.get("year")
            t = ev.get("title")
            if isinstance(y, int) and isinstance(t, str):
                events.add((y, t.strip()))
        sources.append(str(STORY_ENGINE_V2_PATH))

    return events, sources


def extract_refs(plan_text):
    refs = []
    pattern = re.compile(r"`\s*(-?\d+)\s*·\s*([^`]+?)\s*`")
    for year_str, title in pattern.findall(plan_text):
        refs.append((int(year_str), title.strip()))
    return refs


def main():
    if not PLAN_PATH.exists():
        print(f"ERREUR: plan introuvable: {PLAN_PATH}")
        return 2

    plan_text = PLAN_PATH.read_text(encoding="utf-8")
    refs = extract_refs(plan_text)
    events, sources = load_events()

    if not sources:
        print("ERREUR: aucune source d'evenements disponible.")
        return 2

    missing = sorted(set(refs) - events)
    print(f"Sources canoniques chargees: {len(sources)}")
    for src in sources:
        print(f"- {src}")
    print(f"References trouvees dans le plan: {len(refs)}")
    print(f"References uniques: {len(set(refs))}")
    print(f"Evenements canoniques indexes: {len(events)}")

    if missing:
        print("References orphelines detectees:")
        for year, title in missing:
            print(f"- {year} · {title}")
        return 1

    print("0 reference orpheline.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
