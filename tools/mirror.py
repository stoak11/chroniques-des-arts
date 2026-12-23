#!/usr/bin/env python3
"""Miroir bidirectionnel HTML↔markdown pour blocs data-src avec sauvegarde et diff."""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MANIFEST_PATH = ROOT / ".build-manifest.json"


def sha1_text(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def load_manifest() -> dict:
    if not MANIFEST_PATH.exists():
        return {}
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def save_manifest(manifest: dict):
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def block_from_file(path: Path, data_src: str):
    if not path.exists():
        return None, None
    html = path.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")
    block = soup.find(attrs={"data-src": data_src})
    return soup, block


def block_hash(block: Tag | None) -> str | None:
    if block is None:
        return None
    return sha1_text(str(block))


def parse_src_ref(data_src: str):
    return data_src.split("#", 2)


def file_hash(rel_path: str) -> str:
    """sha1 du fichier HTML tel qu'il est sur disque.

    C'est l'empreinte que `build.py` écrit dans le manifeste (hash du fichier
    entier). `mirror.pull` DOIT stocker la même chose : après un pull, la
    correction est dans `data/`, donc le build peut réécrire la page sans la
    considérer comme « éditée à la main ».
    """
    path = ROOT / rel_path
    return sha1_text(path.read_bytes().decode("utf-8", errors="ignore"))


def normalize_markdown(text: str) -> str:
    """Normalise le markdown produit par la conversion HTML→MD.

    Le miroir doit être *fidèle* : une correction dans le HTML ne doit pas
    reformater la prose autour. D'où trois passes :
      1. espaces parasites avant la ponctuation ( « mot**, » → « mot**, » )
      2. espaces collés aux guillemets français
      3. emphase unifiée en `*` (html2text produit `_`)
    """
    text = text.replace("\r\n", "\n")

    # 1. pas d'espace avant , . ) — mais on PRÉSERVE le « : » et le « ; » français
    text = re.sub(r"[ \t]+([,.])", r"\1", text)
    text = re.sub(r"\(\s+", "(", text)
    text = re.sub(r"\s+\)", ")", text)
    # 2. guillemets français
    text = re.sub(r"\s+»", "»", text)
    text = re.sub(r"«\s+", "«", text)
    # 3. emphase : _texte_ → *texte*
    text = re.sub(r"(?<![\w_])_([^_\n]+)_(?![\w_])", r"*\1*", text)

    text = text.strip()
    return text + ("\n" if text else "")


def render_fallback(node, depth: int = 0) -> str:
    if isinstance(node, NavigableString):
        return str(node)
    if not isinstance(node, Tag):
        return ""

    name = node.name.lower()
    children = "".join(render_fallback(child, depth) for child in node.children).strip()

    if name in {"h1", "h2", "h3"}:
        level = int(name[1])
        return f'{"#" * level} {children}\n\n'
    if name == "p":
        return f"{children}\n\n"
    if name in {"strong", "b"}:
        return f"**{children}**"
    if name in {"em", "i"}:
        return f"*{children}*"
    if name == "code":
        return f"`{children}`"
    if name == "pre":
        return f"```\n{node.get_text()}\n```\n\n"
    if name == "a":
        href = node.get("href", "").strip()
        return f"[{children}]({href})" if href else children
    if name == "blockquote":
        lines = [f"> {line}".rstrip() for line in children.splitlines() if line.strip()]
        return "\n".join(lines) + "\n\n"
    if name == "br":
        return "  \n"
    if name in {"ul", "ol"}:
        lines = []
        for index, li in enumerate(node.find_all("li", recursive=False), start=1):
            item = "".join(render_fallback(child, depth + 1) for child in li.children).strip()
            prefix = "- " if name == "ul" else f"{index}. "
            lines.append(prefix + item)
        return "\n".join(lines) + "\n\n"
    if name == "table":
        rows = node.find_all("tr")
        table_rows = []
        for row in rows:
            cells = [cell.get_text(" ", strip=True) for cell in row.find_all(["th", "td"])]
            if cells:
                table_rows.append(cells)
        if not table_rows:
            return ""
        widths = [max(len(row[i]) for row in table_rows) for i in range(len(table_rows[0]))]
        out = []
        head = "| " + " | ".join(cell.ljust(widths[i]) for i, cell in enumerate(table_rows[0])) + " |"
        sep = "| " + " | ".join("-" * widths[i] for i in range(len(widths))) + " |"
        out.extend([head, sep])
        for row in table_rows[1:]:
            out.append("| " + " | ".join(row[i].ljust(widths[i]) for i in range(len(widths))) + " |")
        return "\n".join(out) + "\n\n"
    return "".join(render_fallback(child, depth) for child in node.children)


def html_to_markdown(html: str) -> str:
    try:
        from markdownify import markdownify as markdownify_impl

        return normalize_markdown(markdownify_impl(html, heading_style="ATX"))
    except Exception:
        pass

    try:
        import html2text

        conv = html2text.HTML2Text()
        conv.body_width = 0
        conv.unicode_snob = True
        conv.ignore_images = True
        return normalize_markdown(conv.handle(html))
    except Exception:
        pass

    soup = BeautifulSoup(html, "html.parser")
    rendered = "".join(render_fallback(child) for child in soup.contents)
    rendered = re.sub(r"\n{3,}", "\n\n", rendered)
    return normalize_markdown(rendered)


def changed_entries(manifest: dict, page_filter: str | None = None):
    target = str(Path(page_filter).as_posix()) if page_filter else None
    changes = []
    for rel_path, entry in sorted(manifest.items()):
        data_src = entry.get("data_src")
        if not data_src:
            continue
        if target and rel_path != target:
            continue
        abs_path = ROOT / rel_path
        if not abs_path.exists():
            continue
        # Comparaison au niveau du FICHIER (même empreinte que build.py).
        # Si la page a bougé d'un octet, on la signale ; `pull` ne réécrira
        # le markdown que si le bloc lui-même diffère (il refait la conversion
        # et compare aux données).
        current = file_hash(rel_path)
        if current and current != entry.get("hash_html"):
            _, block = block_from_file(abs_path, data_src)
            changes.append((rel_path, entry, block))
    return changes


def cmd_check(page_filter: str | None) -> int:
    manifest = load_manifest()
    changes = changed_entries(manifest, page_filter)
    if not changes:
        print("Aucune divergence détectée.")
        return 0

    for rel_path, entry, block in changes:
        if block is None:
            print(f"{rel_path} · {entry['data_src']} (bloc absent de la page — entrée de manifeste ignorée)")
            continue
        snippet = " ".join(block.get_text(" ", strip=True).split())[:120]
        print(f"{rel_path} · {entry['data_src']}")
        print(f"  extrait: {snippet}")
    return 1


def ensure_backup(source_files: set[str], dry_run: bool) -> Path | None:
    if dry_run or not source_files:
        return None
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_root = DATA_DIR / ".backup" / stamp
    for rel in source_files:
        src = DATA_DIR / rel
        dst = backup_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    return backup_root


def cmd_pull(page_filter: str | None, dry_run: bool) -> int:
    manifest = load_manifest()
    changes = changed_entries(manifest, page_filter)
    if not changes:
        print("Aucune modification HTML à remonter.")
        return 0

    parsed_sources = {}
    for _, entry, _ in changes:
        src_file, _, _ = parse_src_ref(entry["data_src"])
        parsed_sources.setdefault(src_file, json.loads((DATA_DIR / src_file).read_text(encoding="utf-8")))

    backup = ensure_backup(set(parsed_sources.keys()), dry_run)
    if backup:
        print(f"Sauvegarde créée: {backup.relative_to(ROOT)}")
    if dry_run:
        print("Mode simulation: aucune écriture sur disque.")

    for rel_path, entry, block in changes:
        data_src = entry["data_src"]
        src_file, src_id, src_field = parse_src_ref(data_src)
        source_data = parsed_sources[src_file]
        target = next((item for item in source_data if item.get("id") == src_id), None)
        if target is None:
            print(f"Introuvable dans {src_file}: id={src_id}")
            continue

        old_md = target.get(src_field, "")
        new_md = html_to_markdown("".join(str(child) for child in block.contents))
        if old_md.endswith("\n") and not new_md.endswith("\n"):
            new_md += "\n"
        if old_md == new_md:
            manifest[rel_path]["hash_html"] = file_hash(rel_path)
            manifest[rel_path]["hash_source"] = sha1_text(new_md)
            continue

        print(f"--- {data_src}")
        diff = difflib.unified_diff(
            old_md.splitlines(),
            new_md.splitlines(),
            fromfile=f"{src_file}:{src_id}:{src_field}:avant",
            tofile=f"{src_file}:{src_id}:{src_field}:apres",
            lineterm="",
        )
        for line in diff:
            print(line)

        if not dry_run:
            target[src_field] = new_md
            manifest[rel_path]["hash_html"] = file_hash(rel_path)
            manifest[rel_path]["hash_source"] = sha1_text(new_md)

    if not dry_run:
        for rel, data in parsed_sources.items():
            (DATA_DIR / rel).write_text(
                json.dumps(data, ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8",
            )
        save_manifest(manifest)
        print("Remontée terminée.")
    else:
        print("Simulation terminée.")
    return 0


def cmd_push() -> int:
    pull_code = cmd_pull(page_filter=None, dry_run=False)
    if pull_code not in (0, 1):
        return pull_code
    proc = subprocess.run([sys.executable, str(ROOT / "tools" / "build.py")], cwd=ROOT)
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Miroir check/pull/push entre wiki HTML et data JSON.")
    sub = parser.add_subparsers(dest="command", required=True)

    check_p = sub.add_parser("check", help="Détecte les blocs divergents.")
    check_p.add_argument("--page", help="Filtre sur un chemin relatif (ex: wiki/cosmogonie.html).")

    pull_p = sub.add_parser("pull", help="Remonte les modifications HTML vers data/.")
    pull_p.add_argument("--page", help="Filtre sur un chemin relatif (ex: wiki/cosmogonie.html).")
    pull_p.add_argument("--dry-run", action="store_true", help="N'écrit rien, affiche seulement le diff.")

    sub.add_parser("push", help="Exécute pull puis build.")

    args = parser.parse_args()
    if args.command == "check":
        return cmd_check(args.page)
    if args.command == "pull":
        return cmd_pull(args.page, args.dry_run)
    return cmd_push()


if __name__ == "__main__":
    raise SystemExit(main())
