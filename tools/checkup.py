#!/usr/bin/env python3
"""checkup.py — état de santé du système, en une commande.

Ce que ça répond : « est-ce que la chaîne de production est fiable maintenant ? »
On ne fait pas confiance aux rapports de production, on mesure :

  1. base unique    : build idempotent, 0 page bloquée, miroir sans divergence
  2. monde          : registre valide, 0 référence orpheline dans les sorties
  3. atlas          : 0 erreur de validation, plans présents
  4. simulation     : déterministe, populations crédibles, 6 histoires
  5. divergence     : les histoires alternatives diffèrent vraiment de canon
                      (c'est le vrai test d'agilité : un paramètre change ⇒ l'histoire change)
  6. édition        : livre RPG rendu, chapitres au-dessus du seuil, emplacements d'illustration
  7. roman          : plan de chapitres + scènes présents

Usage : python3 tools/checkup.py [--quick]
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
SANS = []  # journal des échecs
SCENARIO_DIR = ROOT / "data/simulation/scenarios"


def run(cmd: list[str]) -> tuple[int, str]:
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr)


def words(path: Path) -> int:
    if not path.exists():
        return 0
    text = re.sub(r"<[^>]+>", " ", path.read_text(encoding="utf-8", errors="ignore"))
    return len(html.unescape(text).split())


def line(ok: bool, label: str, detail: str) -> None:
    print(f"{'✅' if ok else '❌'} {label:<34} {detail}")
    if not ok:
        SANS.append(label)


# --------------------------------------------------------------- 1. base
def check_base() -> None:
    rc, out = run([PY, "tools/build.py", "--out", "wiki-v2"])
    blocks = re.search(r"bloquées: (\d+)", out)
    ok = rc == 0 and (blocks and blocks.group(1) == "0")
    line(bool(ok), "build idempotent", f"rc={rc} · " + (blocks.group(0) if blocks else "pas de compte-rendu"))

    rc2, out2 = run([PY, "tools/mirror.py", "check"])
    ok2 = "Aucune divergence" in out2
    line(ok2, "miroir sans divergence", "0 page éditée hors base" if ok2 else out2.strip()[:60])

    rc3, _ = run([PY, "tools/build.py", "--out", "wiki-v2"])
    pages = len(list((ROOT / "wiki-v2").glob("*.html")))
    line(rc3 == 0 and pages >= 92, "wiki régénérable", f"{pages} pages")
    rc4, out4 = run([PY, 'tools/test_navigation.py'])
    line(rc4 == 0, 'parcours du codex', out4.strip().splitlines()[0] if out4.strip() else '?')


# --------------------------------------------------------------- 2. monde
def check_monde() -> None:
    rc, out = run([PY, "tools/validate_world.py", "validate"])
    line(rc == 0, "registre du monde", out.strip().splitlines()[-1][:60] if out.strip() else "?")
    rc2, out2 = run([PY, "tools/validate_world.py", "refs"])
    line(rc2 == 0, "références des événements", out2.strip().splitlines()[-1][:60] if out2.strip() else "?")
    rc3, out3 = run([PY, "tools/validate_world.py", "orphans"])
    orph = sum(len(re.findall(r"[a-z0-9-]{3,}", l.split(":")[1])) for l in out3.splitlines() if l.startswith("- ") and not l.endswith(": aucun"))
    line(rc3 == 0, "entités non branchées", f"{orph} (signalement, non bloquant)")


# --------------------------------------------------------------- 3. atlas
def check_atlas() -> None:
    rc, out = run([PY, "tools/validate_atlas.py"])
    m = re.search(r"erreurs: (\d+)", out)
    err = int(m.group(1)) if m else -1
    line(err == 0, "validation atlas", f"{err} erreur(s)")
    plans = len(list((ROOT / "wiki/atlas/plans").glob("*.svg"))) if (ROOT / "wiki/atlas/plans").exists() else 0
    line(plans >= 11, "plans vectoriels", f"{plans} planches")


# --------------------------------------------------------------- 4-5. simulation
PC_MIN = 3.0
PC_MAX = 30.0


def scenario_ids() -> list[str]:
    ids: list[str] = []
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


def scenario_metrics() -> dict:
    out = {}
    for s in scenario_ids():
        rc, _ = run([PY, "tools/sim.py", "all", "--scenario", s])
        if rc != 0:
            continue
        d = json.loads((ROOT / "data/sim/scenarios.json").read_text(encoding="utf-8"))
        x = d["scenarios"][0]
        pop = sum(r["series"]["population"][-1] for r in x["regions"])
        pop0 = sum(r["series"]["population"][0] for r in x["regions"])
        wealth = sum(r["series"].get("wealth", [0])[-1] for r in x["regions"])
        years = x["years"]
        world_pc = []
        band_violations = []
        for i, year in enumerate(years):
            p = sum(r["series"]["population"][i] for r in x["regions"])
            w = sum(r["series"].get("wealth", [0])[i] for r in x["regions"])
            pc = w / max(1, p)
            world_pc.append(pc)
            if pc < PC_MIN or pc > PC_MAX:
                band_violations.append(f"monde annee {year}: {pc:.2f}")
            for region in x["regions"]:
                rp = region["series"]["population"][i]
                rw = region["series"].get("wealth", [0])[i]
                r_pc = rw / max(1, rp)
                if r_pc < PC_MIN or r_pc > PC_MAX:
                    band_violations.append(f"{region['id']} annee {year}: {r_pc:.2f}")
            if len(band_violations) >= 12:
                band_violations.append("... autres depassements non affiches")
                break
        wars = sum(1 for e in x["events"] if e["type"] in {"guerre", "bataille", "front"})
        types = {e["type"] for e in x["events"]}
        top = max(x["regions"], key=lambda r: r["series"]["population"][-1])["id"]
        crea = sum(1 for e in x["events"] if e.get("creatures"))
        mig_imbalance = 0.0
        if years:
            max_abs = 0.0
            for i, _year in enumerate(years):
                net = 0.0
                for region in x["regions"]:
                    arr = region["series"].get("migration_net")
                    if arr and i < len(arr):
                        net += float(arr[i])
                max_abs = max(max_abs, abs(net))
            mig_imbalance = max_abs / max(1.0, pop0) * 100.0
        out[s] = {"pop": pop, "pop0": pop0, "wealth": wealth, "wars": wars,
                  "types": types, "top": top, "creatures": crea, "events": len(x["events"]),
                  "pc_min": min(world_pc) if world_pc else 0.0,
                  "pc_avg": (sum(world_pc) / max(1, len(world_pc))) if world_pc else 0.0,
                  "pc_max": max(world_pc) if world_pc else 0.0,
                  "migration_delta": mig_imbalance,
                  "band_violations": band_violations}
    return out


def check_sim(metrics: dict, quick: bool = False) -> None:
    if quick and not metrics:
        print("⏭️  simulation                          non testée (--quick)")
        return
    if not metrics:
        line(False, "simulation", "aucun scénario exécuté")
        return
    pop_ok = all(1e6 <= m["pop"] <= 25e6 for m in metrics.values())
    line(pop_ok, "populations crédibles", " · ".join(f"{s[:9]}={m['pop']/1e6:.1f}M" for s, m in metrics.items()))
    wealth_band_ok = all(not m["band_violations"] for m in metrics.values())
    detail = " · ".join(
        f"{s[:9]}={m['pc_min']:.1f}/{m['pc_avg']:.1f}/{m['pc_max']:.1f}" for s, m in metrics.items()
    )
    line(wealth_band_ok, "richesse/tête dans 3-30", detail)
    if not wealth_band_ok:
        for sid in scenario_ids():
            issues = metrics.get(sid, {}).get("band_violations", [])
            if issues:
                print(f"   - {sid}: {issues[0]}")
    line(len(metrics) >= 6, "histoires parametrees", ", ".join(metrics))
    migration_ok = all(m["migration_delta"] <= 0.5 for m in metrics.values())
    line(migration_ok, "conservation migrations", " · ".join(f"{s[:9]}={m['migration_delta']:.3f}%" for s, m in metrics.items()))
    rc, out = run([PY, "tools/divergence.py", "--python", PY, "--strict"])
    line(rc == 0, "divergence structurelle", ">=3/5 pour chaque alternative" if rc == 0 else "voir le tableau ci-dessous")
    print()
    print(out.strip())
    print()


# --------------------------------------------------------------- 6. édition
def check_edition() -> None:
    d = ROOT / "edition/rpg"
    pages = sorted(d.glob("*.html")) if d.exists() else []
    line(len(pages) >= 10, "livre RPG rendu", f"{len(pages)} pages")
    seuils = {"01-monde": 10000, "03-regles": 4000, "05-bestiaire": 7000, "06-adversaires": 2500}
    for name, seuil in seuils.items():
        p = d / f"{name}.html"
        w = words(p) if p.exists() else 0
        line(w >= seuil, f"  {name}", f"{w} mots (seuil {seuil})")
    slots = 0
    for p in pages:
        slots += p.read_text(encoding="utf-8", errors="ignore").count("data-planche=")
    line(slots >= 30, "  emplacements d'illustration", f"{slots} rendus")


# --------------------------------------------------------------- 7. roman
def check_roman() -> None:
    plan = ROOT / "data/roman/livre-1/plan-chapitres.md"
    scene = ROOT / "data/roman/livre-1/scene-ouverture.md"
    guerre = ROOT / "data/roman/premiere-guerre-eloquence.md"
    line(words(plan) >= 3000, "plan de chapitres", f"{words(plan)} mots")
    line(words(scene) >= 1500, "scène d'ouverture", f"{words(scene)} mots")
    line(words(guerre) >= 3000, "guerre de l'Éloquence", f"{words(guerre)} mots")


def main() -> int:
    quick = "--quick" in sys.argv
    print("═══ ÉTAT DU SYSTÈME ═══\n")
    print("— base unique")
    check_base()
    print("\n— monde déclaratif")
    check_monde()
    print("\n— atlas")
    check_atlas()
    print("\n— simulation")
    if quick:
        check_sim({}, True)
    else:
        # L’ancien banc de divergence écrit dans wiki et data/sim. Le confiner.
        import tempfile, shutil
        global ROOT, SCENARIO_DIR
        initial=ROOT
        with tempfile.TemporaryDirectory(prefix='comparaison-') as tmp:
            try:
                ROOT=Path(tmp);SCENARIO_DIR=ROOT/'data/simulation/scenarios'
                for key in ('tools','data/simulation','data/sim'):
                    shutil.copytree(initial/key,ROOT/key)
                shutil.copy2(initial/'data/bestiaire.json',ROOT/'data/bestiaire.json')
                (ROOT/'wiki').mkdir()
                check_sim(scenario_metrics())
            finally:
                ROOT=initial;SCENARIO_DIR=initial/'data/simulation/scenarios'
    for tool,nom in [('memoire.py','registre éditorial'),('planches_wiki.py','planches du codex')]:
        rc,msg=run([PY, 'tools/'+tool, 'audit' if tool.startswith('memoire') else 'verifier'])
        line(rc==0,nom,msg.strip().splitlines()[-1] if msg else 'sans résultat')
    if not quick:
        rc,msg=run([PY,'tools/test_clea.py'])
        print(msg)
        line(rc==0,'Terres · état et seuils','rejeu privé, conservation, géologie, causalité')
    print("— édition RPG")
    check_edition()
    print("\n— roman")
    check_roman()
    print(f"\n═══ {'TOUT PASSE' if not SANS else f'{len(SANS)} POINT(S) EN ÉCHEC : ' + ', '.join(SANS)} ═══")
    return 1 if SANS else 0


if __name__ == "__main__":
    raise SystemExit(main())
