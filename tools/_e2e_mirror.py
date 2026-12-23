"""Test de bout en bout du miroir sur l'arbre réel (wiki-v2)."""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(".")
PY = "./.venv/bin/python"


def run(cmd):
    r = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr)


def build():
    rc, out = run(f"{PY} tools/build.py --out wiki-v2")
    line = " · ".join(l for l in out.splitlines() if any(k in l for k in ("écrits", "inchang", "bloquées")))
    return rc, line, out


# 0. restaure data/lore.json depuis la sauvegarde la plus récente (état propre)
backups = sorted((ROOT / "data" / ".backup").glob("*/lore.json"))
if backups:
    (ROOT / "data" / "lore.json").write_bytes(backups[-1].read_bytes())
    print("0. lore.json restauré depuis", backups[-1].parent.name)

# 1. manifeste neuf (état de référence)
mf = ROOT / ".build-manifest.json"
if mf.exists():
    mf.unlink()
    print("1. manifeste précédent supprimé")

rc, line, _ = build()
print("2. build référence :", line, "| rc", rc)
rc, line, _ = build()
print("3. build idempotent:", line, "| rc", rc)

# 4. édition manuelle dans un folio
target = ROOT / "wiki-v2" / "folio-0.html"
s = target.read_text()
m = re.search(r'(data-src="[^"]*"[^>]*>.*?<p>)(.*?)(</p>)', s, re.S)
assert m, "bloc data-src introuvable"
target.write_text(s[: m.end(2)] + " TEST2" + s[m.end(2) :])
print("4. marqueur posé dans wiki-v2/folio-0.html")

rc, out = run(f"{PY} tools/mirror.py check")
print("5. mirror check rc", rc, ":", out.strip().splitlines()[0] if out.strip() else "(vide)")

rc, line, out = build()
print("6. build après édition :", line, "| rc", rc, "(rc=3 attendu)")

rc, out = run(f"{PY} tools/mirror.py pull --page wiki-v2/folio-0.html")
print("7. pull rc", rc, ":", [l for l in out.splitlines() if l.startswith(("Sauvegarde", "Remontée"))])

lore = json.loads((ROOT / "data" / "lore.json").read_text())
hit = [p["id"] for p in lore if "TEST2" in p.get("body", "")]
print("8. data/lore.json contient le marqueur :", hit)

rc, line, _ = build()
print("9. build après pull :", line, "| rc", rc)
print("10. marqueur dans le HTML régénéré :", "TEST2" in (ROOT / "wiki-v2" / "folio-0.html").read_text())
