#!/usr/bin/env python3
"""lora.py — chaîne LoRA de style pour les planches du Codex (fal.ai).

Pourquoi : un prompt ne peut pas verrouiller un style. Un LoRA entraîné sur les
gravures maison le fait, et l'entraînement coûte quelques dollars (voir
docs/RECHERCHE-GENERATION-IMAGES.md). Ce script est la seule porte d'entrée :

  dataset   construit le jeu d'entraînement (images rognées + captions + zip) — GRATUIT
  train     entraîne le LoRA de style sur fal                               — payant
  gen       génère une planche avec le LoRA (seed fixe, format d'impression) — payant
  qc        contrôle qualité du lot produit                                 — GRATUIT
  budget    affiche l'engagement de dépense courant

Garde-fou budgétaire : tout appel payant passe par `--max-usd` (défaut 10,00 $).
Le script refuse de dépasser en comparant au journal `data/illustration/lora/ledger.json`.
Chaque planche produite est journalisée dans `manifest.jsonl` (prompt, seed, scale,
steps, endpoint, hash du LoRA, hash de sortie, coût) : c'est ce fichier qui permet de
rejouer ou de remplacer UNE planche sans tout refaire.

Prérequis : `pip install fal-client` et la variable d'environnement FAL_KEY.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ILLUS = ROOT / "data" / "illustration"
LORA_DIR = ILLUS / "lora"
DATASET = ILLUS / "dataset"
LEDGER = LORA_DIR / "ledger.json"
MANIFEST = LORA_DIR / "manifest.jsonl"
TRIGGER = "GRV_CDX"

# Tarifs vérifiés en décembre 2026 (docs/RECHERCHE-GENERATION-IMAGES.md)
PRICE = {
    "train_fast": 0.002,      # $ / step  — fal-ai/flux-lora-fast-training
    "train_flux2": 0.0064,    # $ / step  — fal-ai/flux-2-trainer
    "gen_per_mp": 0.035,      # $ / mégapixel — fal-ai/flux-lora
    "gen_per_mp_klein": 0.012,
}
ENDPOINTS = {
    "train_fast": "fal-ai/flux-lora-fast-training",
    "train_flux2": "fal-ai/flux-2-trainer",
    "gen": "fal-ai/flux-lora",
    "gen_klein": "blackforestlabs/flux-3/klein/base/text-to-image/lora",
}


# ------------------------------------------------------------------ ledger
def load_ledger() -> dict:
    if LEDGER.exists():
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    return {"engage_usd": 0.0, "operations": []}


def save_ledger(d: dict) -> None:
    LORA_DIR.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def charge(amount: float, label: str, max_usd: float) -> None:
    """Enregistre une dépense en refusant de franchir le plafond."""
    d = load_ledger()
    if d["engage_usd"] + amount > max_usd + 1e-9:
        raise SystemExit(
            f"refus: {label} coûterait {amount:.4f} $ et porterait l'engagement à "
            f"{d['engage_usd'] + amount:.4f} $ > plafond {max_usd:.2f} $. "
            "Relancer avec --max-usd plus haut si c'est volontaire."
        )
    d["engage_usd"] = round(d["engage_usd"] + amount, 6)
    d["operations"].append(
        {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "label": label, "usd": round(amount, 6)}
    )
    save_ledger(d)
    print(f"  ↳ dépense {amount:.4f} $ ({label}) · engagement total {d['engage_usd']:.4f} $ / {max_usd:.2f} $")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def require_fal():
    try:
        import fal_client  # noqa: F401
    except ImportError:
        raise SystemExit("fal-client absent : ./.venv/bin/python -m pip install fal-client")
    if not os.environ.get("FAL_KEY"):
        raise SystemExit(
            "FAL_KEY absente. Créer une clé sur https://fal.ai/dashboard/keys puis :\n"
            "  echo 'export FAL_KEY=...' >> ~/.bashrc && export FAL_KEY=..."
        )


# ------------------------------------------------------------------ dataset
CAPTIONS = {
    "grv00": "a busy market town with a stone bridge, a fortress on the hill and many small figures",
    "grv01": "a hooded pilgrim standing on a shore beside fishing boats, and a second view of a cliff chapel",
    "grv02": "two men at a table, one reading a book while the other points, and a king receiving a kneeling envoy",
    "grv03": "a harbour with square-rigged ships and a domed temple, and a vaulted hall with a seated court",
    "grv04": "a great cathedral with flying buttresses, seen from below, with a winged beast in the sky",
    "grv05": "a robed figure standing in a shaft of light at the centre of a domed hall",
    "grv06": "an arcaded workshop interior with craftsmen at benches and a domed ceiling",
    "grv07": "a coastal landscape with a sailing ship, tents on the shore and mountains behind",
    "grv08": "a camp of tents with riders and horses on a road through the mountains",
    "grv09": "a bearded craftsman at his workbench, and a domed monument on a hill",
    "grv10": "a procession of robed figures before a colonnade with a great eagle overhead",
    "grv11": "a hillside town with a domed cathedral and a bird flying above it",
    "grv12": "a crowded city street with tall houses and a clock tower",
    "grv13": "a ceremonial avenue leading to a domed temple, with birds and banners",
    "grv14": "a monumental colonnade with a radiant figure at the centre",
    "grv15": "a tall tower on a rock above a mountain valley, with travellers passing below",
    "grv16": "a great round tower rising among tall stone houses, with a spiral stair",
    "grv17": "a tower on a rocky spire beside a circular monument, sun and clouds behind",
    "grv18": "a rocky spire crowned by a tower, with a dark cave opening below",
    "grv19": "a domed cathedral with a tall spire standing alone on a plain",
    "grv20": "a view through a stone arch toward a distant domed cathedral",
    "grv21": "a domed cathedral seen across water, with birds in flight",
    "grv22": "a dark hall interior with figures and a cathedral silhouette in the distance",
    "grv23": "a tower and colonnade in a mountain valley with a procession",
    "grv24": "a domed building framed by a great arch, two riders in the courtyard",
    "grv25": "a monument standing on a circular platform with a radiating ring of stones",
    "grv26": "a lit crystal held aloft in a tower at night, dark city around",
    "grv27": "a winged dragon carrying a rider, flying beside a tower",
    "grv28": "a rider on a winged dragon on a rooftop, rain falling",
    "grv29": "a rider on a winged beast flying past a bell tower",
    "grv30": "close view of a rider seated on a dragon's neck",
    "grv31": "a riverside city with a cathedral, boats and distant hills",
    "grv32": "a winged figure standing on a balcony above a city street",
    "grv33": "a winged figure on a bell tower in the rain, houses below",
    "grv34": "a castle of dark towers with riders and a bridge before it",
    "grv35": "a fortified castle with banners and siege engines in the courtyard",
    "grv36": "two views: a winged beast standing, and a man facing it",
    "grv37": "a rider on a winged beast gliding over open country",
    "grv38": "a rider seated on a winged beast on a hilltop",
    "grv39": "a figure on a balcony looking out over a castle and valley",
    "grv40": "a winged dragon facing a standing man, castle beyond",
    "grv41": "a rider on a winged dragon before a castle gate",
    "grv42": "a rider on a dragon on a rocky ledge",
    "grv43": "small winged riders flying in clouds, lightly sketched",
    "grv44": "a dragon head-on against a radiating sun and starry sky",
    "grv45": "a winged figure on a roof above a crowd",
    "grv46": "a rider on a winged beast in flight",
    "grv47": "the interior of a great vaulted hall filled with a crowd",
    "grv48": "refugees carrying bundles along a road, a ruined city behind them",
    "grv49": "four scenes: men at a table, a robed figure in a doorway, a rider in camp, a scholar reading by candlelight",
    "grv50": "a rider on a winged beast flying through rain",
    "grv51": "a winged beast in flight above clouds",
    "grv52": "a rider on a winged beast on a wall under storm clouds",
    "grv53": "a landscape with columns of smoke and a figure carrying a banner",
    "grv54": "a rider on a winged beast gliding low over a plain",
    "grv55": "four scenes: a castle, clasped hands, a man with a measuring instrument, two figures with a telescope",
    "grv56": "four scenes: men at a table, a shipwreck, a figure at a window, a hooded figure in a doorway",
    "grv57": "a round arcaded building with towers beside a river",
}


def cmd_dataset(top: int, edge: int) -> int:
    from PIL import Image

    out = LORA_DIR / "dataset"
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(DATASET.glob("*.png"))
    if top:
        files = files[:top]
    written = 0
    for f in files:
        key = f.stem
        caption = CAPTIONS.get(key)
        if not caption:
            print(f"  ! {key} : pas de légende, ignoré")
            continue
        im = Image.open(f).convert("L")
        if edge:
            im = im.crop((edge, edge, im.width - edge, im.height - edge))
        im.save(out / f"{key}.png")
        (out / f"{key}.txt").write_text(f"{TRIGGER}, {caption}", encoding="utf-8")
        written += 1

    zip_path = LORA_DIR / f"dataset-{written}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.iterdir()):
            if p.suffix in {".png", ".txt"}:
                z.write(p, p.name)
    size_mb = zip_path.stat().st_size / 1e6
    print(f"dataset : {written} images + légendes → {out}")
    print(f"zip     : {zip_path} ({size_mb:.1f} Mo)")
    print(f"sha256  : {sha256(zip_path)[:16]}…")
    return written


# ------------------------------------------------------------------ train
def cmd_train(kind: str, steps: int, max_usd: float, dry: bool) -> int:
    zip_path = max((LORA_DIR).glob("dataset-*.zip"), key=lambda p: p.stat().st_size, default=None)
    if zip_path is None:
        raise SystemExit("aucun dataset : lancer d'abord `lora.py dataset`")
    rate = PRICE["train_fast" if kind == "fast" else "train_flux2"]
    cost = steps * rate
    endpoint = ENDPOINTS["train_fast" if kind == "fast" else "train_flux2"]
    print(f"entraînement {kind} : {steps} steps × {rate} $ = {cost:.2f} $ sur {endpoint}")
    print(f"dataset : {zip_path.name} · trigger : {TRIGGER} · is_style : true")
    if dry:
        print("(répétition à blanc : aucun appel réseau, aucune dépense)")
        return 0
    require_fal()
    import fal_client

    charge(cost, f"train {kind} {steps} steps", max_usd)
    url = fal_client.upload_file(str(zip_path))
    handle = fal_client.submit(
        endpoint,
        arguments={
            "images_data_url": url,
            "trigger_word": TRIGGER,
            "is_style": True,       # désactive l'auto-captioning : nos .txt décrivent le sujet, jamais le style
            "steps": steps,
            "create_masks": False,
        },
    )
    result = handle.get()
    out = LORA_DIR / "lora.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("LoRA entraîné →", out)
    print(json.dumps(result, ensure_ascii=False)[:400])
    return 0


# ------------------------------------------------------------------ gen
def cmd_gen(planches: Path, prompt_file: Path, lora: str, scale: float, seed0: int,
            width: int, height: int, steps: int, guidance: float, max_usd: float, dry: bool) -> int:
    prompts = [l.strip() for l in prompt_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    mp = width * height / 1e6
    cost = len(prompts) * mp * PRICE["gen_per_mp"]
    print(f"{len(prompts)} planches à {width}×{height} ({mp:.2f} MP) ≈ {cost:.2f} $ (à {PRICE['gen_per_mp']} $/MP)")
    if dry:
        for i, p in enumerate(prompts, 1):
            print(f"  {i:02d} seed={seed0 + i} scale={scale} · {p[:80]}")
        print("(répétition à blanc : aucun appel réseau, aucune dépense)")
        return 0
    require_fal()
    import fal_client

    planches.mkdir(parents=True, exist_ok=True)
    LORA_DIR.mkdir(parents=True, exist_ok=True)
    for i, p in enumerate(prompts, 1):
        seed = seed0 + i
        charge(mp * PRICE["gen_per_mp"], f"planche {i}", max_usd)
        handle = fal_client.submit(
            ENDPOINTS["gen"],
            arguments={
                "prompt": p,
                "seed": seed,
                "image_size": {"width": width, "height": height},
                "num_inference_steps": steps,
                "guidance_scale": guidance,
                "loras": [{"path": lora, "scale": scale}],
            },
        )
        res = handle.get()
        url = res["images"][0]["url"]
        import urllib.request

        dst = planches / f"planche-{i:02d}.png"
        urllib.request.urlretrieve(url, dst)
        line = {
            "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "fichier": dst.name, "endpoint": ENDPOINTS["gen"], "prompt": p, "seed": seed,
            "lora": lora, "lora_scale": scale, "steps": steps, "guidance": guidance,
            "width": width, "height": height, "sha256": sha256(dst),
        }
        with MANIFEST.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, ensure_ascii=False) + "\n")
        print(f"  planche {i:02d} → {dst} (seed {seed})")
    return 0


# ------------------------------------------------------------------ qc
def cmd_qc() -> int:
    import subprocess

    py = sys.executable
    pl = LORA_DIR.parent.parent / "edition" / "rpg" / "planches"
    target = pl if pl.exists() else (LORA_DIR / "planches")
    return subprocess.call([py, str(ROOT / "tools" / "qc_lot.py"), "--dir", str(target),
                            "--refs", str(ROOT / "press"), "--format", "a5"])


def main() -> int:
    ap = argparse.ArgumentParser(description="Chaîne LoRA de style (fal.ai) pour les planches du Codex.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("dataset", help="construit le jeu d'entraînement (gratuit)")
    d.add_argument("--top", type=int, default=0, help="ne garder que N images (0 = toutes)")
    d.add_argument("--edge", type=int, default=8, help="pixels rognés sur chaque bord (bordures de scan)")

    t = sub.add_parser("train", help="entraîne le LoRA de style")
    t.add_argument("--kind", choices=["fast", "flux2"], default="fast")
    t.add_argument("--steps", type=int, default=1000)
    t.add_argument("--max-usd", type=float, default=10.0)
    t.add_argument("--dry-run", action="store_true")

    g = sub.add_parser("gen", help="génère des planches avec le LoRA")
    g.add_argument("--out", required=True)
    g.add_argument("--prompts", required=True)
    g.add_argument("--lora", required=True, help="URL ou chemin du .safetensors")
    g.add_argument("--scale", type=float, default=1.2,
                   help="poids du LoRA. Mesuré le 16/12/2026 sur fal-ai/flux-lora, même seed et "
                        "même prompt : à 0,9 le style ne mord PAS (rendu couleur lisse) ; à 1,2 la "
                        "gravure est franche et l'anatomie tient ; à 2,0 le trait est plus dur mais "
                        "les mains se cassent. Défaut : 1,2.")
    g.add_argument("--seed", type=int, default=1000)
    g.add_argument("--width", type=int, default=1448)
    g.add_argument("--height", type=int, default=2048)
    g.add_argument("--steps", type=int, default=28)
    g.add_argument("--guidance", type=float, default=3.5)
    g.add_argument("--max-usd", type=float, default=10.0)
    g.add_argument("--dry-run", action="store_true")

    sub.add_parser("qc", help="contrôle qualité du lot produit")
    b = sub.add_parser("budget", help="engagement de dépense courant")

    args = ap.parse_args()
    if args.cmd == "dataset":
        return 0 if cmd_dataset(args.top, args.edge) else 1
    if args.cmd == "train":
        return cmd_train(args.kind, args.steps, args.max_usd, args.dry_run)
    if args.cmd == "gen":
        return cmd_gen(Path(args.out), Path(args.prompts), args.lora, args.scale, args.seed,
                       args.width, args.height, args.steps, args.guidance, args.max_usd, args.dry_run)
    if args.cmd == "qc":
        return cmd_qc()
    if args.cmd == "budget":
        d = load_ledger()
        print(f"engagement : {d['engage_usd']:.4f} $")
        for op in d["operations"][-10:]:
            print(f"  {op['date']} · {op['label']} · {op['usd']:.4f} $")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
