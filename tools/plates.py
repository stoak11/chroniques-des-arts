#!/usr/bin/env python3
"""plates.py — produit les planches du livre avec le LoRA de style, nommées par emplacement.

Pourquoi ce script plutôt que `lora.py gen` : le livre référence ses illustrations par
**identifiant d'emplacement** (`classe-sorcier`, `creature-wyverne`…). Les planches doivent donc
porter ce nom, sinon il faut renommer à la main à chaque lot. Ici, l'identifiant est la clé :
on lit `data/rpg/planches-prompts.json`, on génère, on écrit `edition/rpg/planches/<id>.png`,
et on journalise tout dans le manifeste (prompt, seed, poids du LoRA, hash des poids, hash
de la sortie, coût) — le tuple complet qui rend une planche rejouable.

Le style vient du LoRA : les prompts décrivent le **sujet**, jamais le style.

Usage :
  python3 tools/plates.py --prompts data/rpg/planches-prompts.json [--only id1,id2] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LORA_JSON = ROOT / "data/illustration/lora/lora.json"
MANIFEST = ROOT / "data/illustration/lora/manifest.jsonl"
LEDGER = ROOT / "data/illustration/lora/ledger.json"
OUT = ROOT / "edition/rpg/planches"
TRIGGER = "GRV_CDX"
PRICE_PER_MP = 0.035


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def charge(amount: float, label: str, max_usd: float) -> None:
    d = json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {"engage_usd": 0.0, "operations": []}
    if d["engage_usd"] + amount > max_usd + 1e-9:
        raise SystemExit(f"refus : {label} porterait l'engagement à {d['engage_usd'] + amount:.2f} $ > {max_usd:.2f} $")
    d["engage_usd"] = round(d["engage_usd"] + amount, 6)
    d["operations"].append({"date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "label": label, "usd": round(amount, 6)})
    LEDGER.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Planches du livre via le LoRA de style.")
    ap.add_argument("--prompts", default=str(ROOT / "data/rpg/planches-prompts.json"))
    ap.add_argument("--only", default="", help="liste d'identifiants séparés par des virgules")
    ap.add_argument("--scale", type=float, default=None)
    ap.add_argument("--seed0", type=int, default=2000)
    ap.add_argument("--max-usd", type=float, default=10.0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = json.loads(Path(args.prompts).read_text(encoding="utf-8"))
    planches = cfg["planches"]
    if args.only:
        wanted = {s.strip() for s in args.only.split(",") if s.strip()}
        planches = [p for p in planches if p["id"] in wanted]
    scale = args.scale if args.scale is not None else cfg.get("scale", 1.2)
    width, height = cfg.get("width", 1024), cfg.get("height", 1536)
    mp = width * height / 1e6

    lora = json.loads(LORA_JSON.read_text(encoding="utf-8"))
    lora_url = lora["diffusers_lora_file"]["url"]
    weights = ROOT / "data/illustration/lora/weights/pytorch_lora_weights.safetensors"
    lora_hash = sha256_file(weights)[:16] if weights.exists() else "inconnu"

    print(f"{len(planches)} planches · {width}×{height} ({mp:.2f} MP) · poids LoRA {scale} · "
          f"coût estimé {len(planches) * mp * PRICE_PER_MP:.2f} $")
    print(f"LoRA : {lora_url[:60]}… (poids local {lora_hash})")
    if args.dry_run:
        for i, p in enumerate(planches, 1):
            print(f"  {i:02d} {p['id']:<34} seed={args.seed0 + i} · {p['prompt'][:60]}…")
        print("(répétition à blanc : aucun appel, aucune dépense)")
        return 0

    try:
        import fal_client
    except ImportError:
        raise SystemExit("fal-client absent du venv")
    if not os.environ.get("FAL_KEY"):
        raise SystemExit("FAL_KEY absente de l'environnement")

    OUT.mkdir(parents=True, exist_ok=True)
    for i, p in enumerate(planches, 1):
        seed = args.seed0 + i
        prompt = f"{TRIGGER}, {p['prompt']}"
        charge(mp * PRICE_PER_MP, f"planche {p['id']}", args.max_usd)
        res = fal_client.submit("fal-ai/flux-lora", arguments={
            "prompt": prompt,
            "seed": seed,
            "image_size": {"width": width, "height": height},
            "num_inference_steps": 28,
            "guidance_scale": 3.5,
            "loras": [{"path": lora_url, "scale": scale}],
        }).get()
        dst = OUT / f"{p['id']}.png"
        urllib.request.urlretrieve(res["images"][0]["url"], dst)
        line = {
            "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "id": p["id"], "fichier": str(dst.relative_to(ROOT)), "endpoint": "fal-ai/flux-lora",
            "prompt": prompt, "seed": seed, "lora_scale": scale, "lora_sha256": lora_hash,
            "steps": 28, "guidance": 3.5, "width": width, "height": height,
            "sha256": sha256_file(dst),
        }
        with MANIFEST.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, ensure_ascii=False) + "\n")
        print(f"  {i:02d} {p['id']:<34} → {dst.name} (seed {seed})")
    print("terminé")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
