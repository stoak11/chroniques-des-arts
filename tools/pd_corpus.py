#!/usr/bin/env python3
"""pd_corpus.py — constitue un corpus de gravures du DOMAINE PUBLIC, haute résolution.

Pourquoi ce script existe :
nos images de `press/` sont des images web (1024×576) et certaines sont des artefacts
générés — on ne veut pas entraîner un LoRA de style sur des hallucinations. Le style
visé (gravure germanique et flamande du XVIe-XVIIe, celui dont dérivent les jeux de rôle
de fantasy des années 80) vient à l'origine de maîtres du domaine public, scannés en
haute résolution par les grands musées et publiés en open access. On entraîne sur les
sources propres plutôt que sur une copie moderne et protégée.

Source : Metropolitan Museum of Art — Open Access API (aucune clé, `isPublicDomain=true`).
Autres sources branchables de la même façon : Rijksmuseum (clé gratuite), National Gallery
of Art (open data), BnF Gallica (SRU), Internet Archive (livres du XVIe entiers).

Usage :
  python3 tools/pd_corpus.py harvest --out data/illustration/pd --target 120
  python3 tools/pd_corpus.py dataset --out data/illustration/pd     # zip + légendes pour fal
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
API = "https://collectionapi.metmuseum.org/public/collection/v1"
UA = {"User-Agent": "Codex-des-Chroniques/1.0 (corpus de style, domaine public)"}

# L'API publique du Met renvoie désormais 410 Gone (vérifié le 16/12/2026) : on collecte
# donc sur Wikimedia Commons, qui sert les mêmes maîtres du domaine public en haute
# résolution, avec l'auteur, la date et la licence dans les métadonnées du fichier.
COMMONS_API = "https://commons.wikimedia.org/w/api.php"

CATEGORIES = [
    "Category:Engravings by Albrecht Dürer",
    "Category:Woodcuts by Albrecht Dürer",
    "Category:Engravings by Lucas van Leyden",
    "Category:Engravings by Martin Schongauer",
    "Category:Woodcuts by Jost Amman",
    "Category:Etchings by Jacques Callot",
    "Category:Etchings by Rembrandt",
    "Category:Engravings by Heinrich Aldegrever",
    "Category:Etchings by Wenceslaus Hollar",
    "Category:Etchings by Stefano della Bella",
    "Category:Engravings by Israhel van Meckenem",
    "Category:Woodcuts by Hans Burgkmair",
]

# Les maîtres dont le trait est exactement la famille visuelle recherchée :
# burin germanique et flamand, taille d'épargne, eau-forte de guerre.
QUERIES = [
    "Albrecht Durer engraving",
    "Albrecht Durer woodcut",
    "Jost Amman woodcut",
    "Urs Graf woodcut",
    "Hans Holbein woodcut",
    "Jacques Callot etching",
    "Rembrandt etching landscape",
    "Lucas van Leyden engraving",
    "Martin Schongauer engraving",
    "Hans Burgkmair woodcut",
    "Heinrich Aldegrever engraving",
    "Wenceslaus Hollar etching",
    "Stefano della Bella etching",
    "Giovanni Battista Piranesi etching",
]

KEEP_MEDIUM = ("engraving", "woodcut", "etching", "burin", "chiaroscuro woodcut")


def get_json(url: str, tries: int = 3) -> dict | None:
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return None


def get_bytes(url: str, tries: int = 3) -> bytes | None:
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return None


def harvest(out: Path, target: int, min_side: int, max_side: int) -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    seen: set[int] = set()
    kept: list[dict] = []
    meta_path = out / "corpus.json"
    if meta_path.exists():
        kept = json.loads(meta_path.read_text(encoding="utf-8"))
        seen = {k["objectID"] for k in kept}
        print(f"reprise : {len(kept)} images déjà présentes")

    for q in QUERIES:
        if len(kept) >= target:
            break
        url = (f"{API}/search?hasImages=true&isPublicDomain=true&q="
               f"{urllib.parse.quote(q)}")
        data = get_json(url)
        ids = (data or {}).get("objectIDs") or []
        print(f"« {q} » : {len(ids)} résultats")
        for oid in ids[:40]:
            if len(kept) >= target or oid in seen:
                continue
            obj = get_json(f"{API}/objects/{oid}")
            if not obj:
                continue
            medium = (obj.get("medium") or "").lower()
            if not any(m in medium for m in KEEP_MEDIUM):
                continue
            img_url = obj.get("primaryImage") or ""
            if not img_url:
                continue
            raw = get_bytes(img_url)
            if not raw:
                continue
            try:
                im = Image.open(io.BytesIO(raw))
                im = ImageOps.exif_transpose(im).convert("L")
            except Exception:
                continue
            long_side = max(im.size)
            if long_side < min_side:
                continue
            if long_side > max_side:
                ratio = max_side / long_side
                im = im.resize((int(im.width * ratio), int(im.height * ratio)), Image.LANCZOS)
            name = f"pd{len(kept):03d}.png"
            im.save(out / name)
            kept.append({
                "objectID": oid,
                "fichier": name,
                "titre": obj.get("title"),
                "artiste": obj.get("artistDisplayName") or obj.get("culture") or "anonyme",
                "date": obj.get("objectDate"),
                "technique": obj.get("medium"),
                "musee": obj.get("repository"),
                "url": obj.get("objectURL"),
                "domaine_public": obj.get("isPublicDomain"),
                "taille": list(im.size),
            })
            seen.add(oid)
            print(f"  [{len(kept):>3}] {name} · {obj.get('artistDisplayName') or 'anonyme'} · "
                  f"{obj.get('objectDate')} · {im.size[0]}×{im.size[1]}")
            meta_path.write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding="utf-8")
            time.sleep(0.2)

    print(f"\ncorpus : {len(kept)} images dans {out}")
    return kept


def dataset(out: Path, trigger: str) -> int:
    """Prépare le zip d'entraînement (images rognées + légendes descriptives)."""
    meta = json.loads((out / "corpus.json").read_text(encoding="utf-8"))
    ds = out / "dataset"
    ds.mkdir(exist_ok=True)
    written = 0
    for item in meta:
        src = out / item["fichier"]
        if not src.exists():
            continue
        im = Image.open(src).convert("L")
        edge = max(4, int(min(im.size) * 0.02))
        im = im.crop((edge, edge, im.width - edge, im.height - edge))
        stem = src.stem
        im.save(ds / f"{stem}.png")
        # légende : le SUJET et la scène, jamais le style (règle BFL)
        caption = f"{trigger}, {item['titre'] or 'an engraving'}, " \
                  f"{item['technique'] or 'engraving'}, {item['date'] or ''}".replace("  ", " ").strip(" ,")
        (ds / f"{stem}.txt").write_text(caption, encoding="utf-8")
        written += 1
    zip_path = out / f"dataset-pd-{written}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(ds.iterdir()):
            if p.suffix in {".png", ".txt"}:
                z.write(p, p.name)
    h = hashlib.sha256(zip_path.read_bytes()).hexdigest()[:16]
    print(f"dataset : {written} images + légendes → {zip_path} "
          f"({zip_path.stat().st_size/1e6:.1f} Mo · sha256 {h}…)")
    return written


def commons_images(category: str, limit: int = 60) -> list[str]:
    """Liste les fichiers d'une catégorie Commons."""
    url = (f"{COMMONS_API}?action=query&list=categorymembers&cmtitle="
           f"{urllib.parse.quote(category)}&cmtype=file&cmlimit={limit}&format=json")
    d = get_json(url)
    return [m["title"] for m in (d or {}).get("query", {}).get("categorymembers", [])]


def commons_info(titles: list[str], width: int) -> dict[str, dict]:
    """Métadonnées + URL de miniature haute résolution pour une liste de fichiers."""
    out: dict[str, dict] = {}
    for i in range(0, len(titles), 20):
        chunk = titles[i:i + 20]
        url = (f"{COMMONS_API}?action=query&prop=imageinfo&iiprop=url|size|extmetadata"
               f"&iiurlwidth={width}&format=json&titles="
               + urllib.parse.quote("|".join(chunk)))
        d = get_json(url)
        for page in (d or {}).get("query", {}).get("pages", {}).values():
            info = (page.get("imageinfo") or [{}])[0]
            if info:
                out[page["title"]] = info
        time.sleep(0.2)
    return out


def harvest_commons(out: Path, target: int, min_side: int, width: int) -> list[dict]:
    """Corpus depuis Wikimedia Commons : gravures et bois du domaine public."""
    out.mkdir(parents=True, exist_ok=True)
    meta_path = out / "corpus.json"
    kept: list[dict] = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else []
    seen = {k["titre_commons"] for k in kept}
    print(f"reprise : {len(kept)} images déjà présentes")

    for cat in CATEGORIES:
        if len(kept) >= target:
            break
        titles = [t for t in commons_images(cat) if t not in seen]
        print(f"« {cat} » : {len(titles)} fichiers")
        infos = commons_info(titles, width)
        for title, info in infos.items():
            if len(kept) >= target:
                break
            meta = info.get("extmetadata") or {}
            licens = (meta.get("LicenseShortName", {}).get("value") or "")
            artist = (meta.get("Artist", {}).get("value") or "")
            artist = re.sub(r"<[^>]+>", "", artist).strip()[:80] or cat.replace("Category:", "").split(" by ")[-1]
            date = (meta.get("DateTimeOriginal", {}).get("value") or "")
            date = re.sub(r"<[^>]+>", "", date).strip()[:40]
            if not info.get("thumburl"):
                continue
            if max(info.get("width", 0), info.get("height", 0)) < min_side:
                continue
            raw = get_bytes(info["thumburl"])
            if not raw:
                continue
            try:
                im = Image.open(io.BytesIO(raw)).convert("L")
            except Exception:
                continue
            name = f"pd{len(kept):03d}.png"
            im.save(out / name)
            kept.append({
                "titre_commons": title,
                "fichier": name,
                "titre": re.sub(r"^File:", "", title).rsplit(".", 1)[0],
                "artiste": artist,
                "date": date,
                "technique": cat.replace("Category:", "").split(" by ")[0],
                "licence": licens,
                "source": info.get("descriptionurl"),
                "taille": list(im.size),
            })
            seen.add(title)
            print(f"  [{len(kept):>3}] {name} · {artist[:28]:<28} · {date[:18]:<18} · {im.size[0]}×{im.size[1]} · {licens[:24]}")
            meta_path.write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\ncorpus : {len(kept)} images dans {out}")
    return kept


def main() -> int:
    ap = argparse.ArgumentParser(description="Corpus de gravures du domaine public (Met Open Access).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("harvest")
    h.add_argument("--out", default=str(ROOT / "data/illustration/pd"))
    h.add_argument("--target", type=int, default=120)
    h.add_argument("--min-side", type=int, default=900)
    h.add_argument("--max-side", type=int, default=1600)
    d = sub.add_parser("dataset")
    d.add_argument("--out", default=str(ROOT / "data/illustration/pd"))
    d.add_argument("--trigger", default="GRV_CDX")
    c = sub.add_parser("harvest-commons", help="collecte sur Wikimedia Commons (domaine public)")
    c.add_argument("--out", default=str(ROOT / "data/illustration/pd"))
    c.add_argument("--target", type=int, default=110)
    c.add_argument("--min-side", type=int, default=900)
    c.add_argument("--width", type=int, default=1600)
    args = ap.parse_args()
    if args.cmd == "harvest":
        harvest(Path(args.out), args.target, args.min_side, args.max_side)
        return 0
    if args.cmd == "harvest-commons":
        harvest_commons(Path(args.out), args.target, args.min_side, args.width)
        return 0
    return 0 if dataset(Path(args.out), args.trigger) else 1


if __name__ == "__main__":
    raise SystemExit(main())
