#!/usr/bin/env python3
"""Nettoie les corps de data/lore.json des artefacts de présentation.

Constat du 17/12 : le miroir HTML→markdown a remonté dans `data/lore.json` des
lignes qui appartiennent au gabarit de page et non au monde : fil d'Ariane
(« [Codex](index.html) ✧ Monde »), planche de portrait, titre `#`, citation
d'ouverture, bouton « Jouer : … », sommaire d'ancres, mention « Art perdu ».

Conséquence : le générateur ajoutait ces éléments **et** les retrouvait dans le
corps — doublons visibles, ancres mortes, et impossibilité de changer le gabarit
sans toucher au contenu.

Ce script retire ces lignes-là, une par une, et rien d'autre. Il sauvegarde le
fichier, refuse de vider une page et affiche ce qu'il a retiré.

Usage :
  .venv/bin/python tools/nettoyer_lore.py --dry-run
  .venv/bin/python tools/nettoyer_lore.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LORE = ROOT / "data" / "lore.json"

RE_CRUMB = re.compile(r"^\[Codex\]\(index\.html\)[^\n]*$")
RE_PORTRAIT = re.compile(r"^!\[Planche illustrée\]\([^)]*\)\s*$")
RE_TITLE = re.compile(r"^#\s+")
RE_QUOTE = re.compile(r"^>\s*✦")
RE_PLAY = re.compile(r"^\[Jouer : .*$")
RE_TOC = re.compile(r"^\[[^\]]+\]\(#s\d\)(\[[^\]]+\]\(#s\d\))*\s*$")
RE_LOST = re.compile(r"^Art perdu · non jouable\s*$")
RE_QUOTE_TEXT = re.compile(r"«\s*(.+?)\s*»\s*$")


def clean(body: str) -> tuple[str, list[str], str | None]:
    """Retire les lignes de gabarit du bloc d'ouverture. Renvoie (corps, retirées, citation)."""
    lines = body.splitlines()
    kept: list[str] = []
    removed: list[str] = []
    quote: str | None = None
    in_header = True
    blank_run = 0

    for line in lines:
        if in_header and line.startswith("## "):
            in_header = False

        drop = False
        if in_header:
            stripped = line.strip()
            if RE_CRUMB.match(line) or RE_PORTRAIT.match(line) or RE_QUOTE.match(line) \
                    or RE_PLAY.match(line) or RE_TOC.match(line) or RE_LOST.match(line):
                removed.append(line)
                if RE_QUOTE.match(line) and quote is None:
                    m = RE_QUOTE_TEXT.search(line)
                    if m:
                        quote = m.group(1).strip()
                continue
            if RE_TITLE.match(line):
                removed.append(line)
                continue
        if in_header and not line.strip():
            blank_run += 1
            if blank_run > 1 and not kept:
                continue
        else:
            blank_run = 0
        kept.append(line)
        if line.strip():
            blank_run = 0

    text = "\n".join(kept).strip() + "\n"
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text, removed, quote


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    data = json.loads(LORE.read_text(encoding="utf-8"))
    before = {x["id"]: len(x["body"].split()) for x in data}
    total_removed = 0
    report = []
    skipped = []
    for item in data:
        new, removed, quote = clean(item["body"])
        if not removed:
            continue
        if len(new.split()) < 40:
            skipped.append((item["id"], len(item["body"].split()), len(new.split())))
            continue

        total_removed += len(removed)
        report.append((item["id"], len(removed), before[item["id"]], len(new.split()), removed[:3]))
        if not args.dry_run:
            item["body"] = new
            if quote and not item.get("quote"):
                item["quote"] = quote

    for rid, n, w0, w1, sample in report:
        print(f"  {rid:42} -{n:2} lignes  {w0:5} → {w1:5} mots  | {sample[0][:48] if sample else ''}")
    print(f"\n{len(report)} page(s) nettoyée(s) · {total_removed} lignes de gabarit retirées")
    if skipped:
        print(f"{len(skipped)} page(s) laissée(s) telle(s) quelle(s) (corps trop court — à écrire, pas à nettoyer) :")
        for sid, w0, w1 in skipped:
            print(f"  {sid} ({w0} → {w1} mots)")


    if args.dry_run:
        print("(dry-run : rien n'a été écrit)")
        return 0

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "data" / ".backup" / stamp
    backup.mkdir(parents=True, exist_ok=True)
    shutil.copy2(LORE, backup / "lore.json")
    LORE.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"sauvegarde : {backup.relative_to(ROOT)}/lore.json")
    print(f"écrit : {LORE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
