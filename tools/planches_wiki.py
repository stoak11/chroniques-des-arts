#!/usr/bin/env python3
"""planches_wiki.py — une gravure par page du codex, de la consigne au fichier.

Le style est ici, une fois pour toutes ; les sujets sont dans
`data/illustrations/prompts.json` (un par page). Le modèle ne reçoit jamais le
mot « illustration » ni un nom de couleur — deux erreurs qui font sortir une
image lisse ou colorée au milieu d'un lot de gravures.

Cycle :
  prompt <id>                 affiche la consigne complète à envoyer au modèle
  installer <id> <url|fichier> range la planche en webp et la déclare
  etat                        couverture : pages illustrées, mots-clés manquants
  verifier                    une image par page, aucune image partagée

Rangement : `wiki/assets/illus/<url-de-la-page-sans-extension>.webp` — le nom
vient de la page, jamais d'un numéro, sinon la même planche finit sur treize
pages (c'est arrivé).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PROMPTS = DATA / "illustrations" / "prompts.json"
DECLARE = DATA / "illustrations" / "pages.json"
ILLUS = ROOT / "wiki" / "assets" / "illus"

STYLE = ("Black and white ink and charcoal engraving, early fantasy woodcut plate, "
         "dense cross-hatching, dry point linework, irregular black masses, aged paper, "
         "one single scene, no lettering, no numerals, no text, no colour, no halo, "
         "no cross, asymmetric composition, no vertical beam of light.")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def pages_by_lore() -> dict:
    return {p["lore_id"]: p for p in read_json(DATA / "pages.json")
            if p["generated_by"] == "data"}


def full_prompt(lore_id: str) -> str:
    sujets = read_json(PROMPTS)["sujets"]
    return f"{sujets[lore_id]}. {STYLE}"


def cmd_prompt(lore_id: str) -> int:
    print(full_prompt(lore_id))
    return 0


def to_webp(source: str, dest: Path) -> None:
    """Télécharge (ou copie) puis range en webp, largeur 1000 px."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".src")
    if source.startswith("http"):
        with urlopen(source, timeout=120) as answer, tmp.open("wb") as out:
            shutil.copyfileobj(answer, out)
    else:
        shutil.copy2(source, tmp)
    try:
        from PIL import Image
        with Image.open(tmp) as image:
            image = image.convert("L")
            if image.width > 1000:
                image = image.resize((1000, round(image.height * 1000 / image.width)))
            image.save(dest, "WEBP", quality=84, method=6)
    except ImportError:
        dest.write_bytes(tmp.read_bytes())
    finally:
        tmp.unlink(missing_ok=True)


def cmd_installer(lore_id: str, source: str) -> int:
    pages = pages_by_lore()
    if lore_id not in pages:
        raise SystemExit(f"identifiant inconnu dans pages.json : {lore_id}")
    slug = Path(pages[lore_id]["url"]).stem
    dest = ILLUS / f"{slug}.webp"
    to_webp(source, dest)
    payload = read_json(DECLARE) if DECLARE.exists() else {"by_lore_id": {}, "by_url": {}}
    payload.setdefault("by_lore_id", {})
    payload.setdefault("by_url", {})
    sujets = read_json(PROMPTS)["sujets"]
    payload["by_lore_id"][lore_id] = {
        "id": slug,
        "src": f"assets/illus/{slug}.webp",
        "alt": sujets[lore_id].split(",")[0][:110],
        "caption": f"Planche · {pages[lore_id]['title']}",
    }
    write_json(DECLARE, payload)
    poids = dest.stat().st_size // 1024
    print(f"{lore_id} → {dest.relative_to(ROOT)} ({poids} Ko)")
    return 0


def cmd_etat() -> int:
    sujets = read_json(PROMPTS)["sujets"]
    pages = pages_by_lore()
    declare = read_json(DECLARE).get("by_lore_id", {}) if DECLARE.exists() else {}
    manquants = [s for s in sujets if s not in pages]
    faits = [k for k in declare if k in pages]
    print(f"pages : {len(pages)} · sujets : {len(sujets)} · planches déclarées : {len(faits)}")
    if manquants:
        print("sujets sans page :", ", ".join(manquants))
    reste = [p for p in pages if p not in declare]
    print(f"reste à faire : {len(reste)}")
    for lore_id in reste:
        print(f"  - {lore_id}  ({pages[lore_id]['title']})")
    return 0


def cmd_verifier() -> int:
    declare = read_json(DECLARE)
    pages = pages_by_lore()
    souci = []
    vues: dict[str, str] = {}
    for lore_id, spec in declare.get("by_lore_id", {}).items():
        fichier = ROOT / "wiki" / spec["src"]
        if lore_id not in pages:
            souci.append(f"{lore_id} déclaré mais sans page")
        if not fichier.exists():
            souci.append(f"{spec['src']} manquant sur disque")
        if spec["src"] in vues:
            souci.append(f"{spec['src']} partagé entre {vues[spec['src']]} et {lore_id}")
        vues[spec["src"]] = lore_id
    fontes = list(ILLUS.glob("*")) if ILLUS.exists() else []
    orphelins = [f.name for f in fontes if f"assets/illus/{f.name}" not in vues]
    print(f"planches déclarées : {len(declare.get('by_lore_id', {}))} · fichiers : {len(fontes)}")
    print(f"planches sans page déclarée : {len(orphelins)}")
    for nom in orphelins[:10]:
        print(f"  - {nom}")
    if souci:
        print("❌ " + "\n❌ ".join(souci))
        return 1
    print("✅ une planche par page, aucune partagée, toutes présentes")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Planches du wiki : consignes, rangement, contrôle.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prompt")
    p.add_argument("lore_id")
    i = sub.add_parser("installer")
    i.add_argument("lore_id")
    i.add_argument("source")
    sub.add_parser("etat")
    sub.add_parser("verifier")
    args = ap.parse_args()
    if args.cmd == "prompt":
        return cmd_prompt(args.lore_id)
    if args.cmd == "installer":
        return cmd_installer(args.lore_id, args.source)
    if args.cmd == "etat":
        return cmd_etat()
    return cmd_verifier()


if __name__ == "__main__":
    raise SystemExit(main())
