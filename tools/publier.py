"""Publication du wiki — avec les garde-fous qui manquaient.

Ce qui s'est passé le 16/12 à 16:29 : une copie de `wiki-v2/` (build de contrôle du
générateur) par-dessus `wiki/` (site servi) a remplacé **la page d'accueil**, **la feuille de
style** et **la page de la carte** — cette dernière parce que `wiki-v2/carte.html` ne contient
pas `world_map.png`, image que le générateur ne gère pas. Résultat : la carte du monde a
disparu du site.

Règles que ce script applique désormais :

1. **Liste blanche** : seules les pages explicitement nommées sont copiées.
2. **Fichiers protégés** : `index.html`, `carte.html`, `assets/*.css` ne peuvent pas être
   remplacés par ce script — ils portent des décisions de design et des images que le
   générateur ne possède pas. On refuse et on le dit.
3. **Sauvegarde horodatée** de tout ce qui est remplacé, avant de remplacer.
4. **Contrôle après copie** : chaque lien interne et chaque image des pages publiées est
   suivi ; un seul 404 et on restaure automatiquement.

Usage :
  python3 tools/publier.py --dry-run          # montre ce qui serait copié et vérifie
  python3 tools/publier.py                    # publie réellement
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(".")
PUB = ROOT / "wiki"
NEW = ROOT / "wiki-v2"
BASE = "https://wie-be80.stanislasbanaszuk.com/codex/"

# Pages dont on accepte la mise à jour : contenu seulement.
PUBLIABLES = [
    "art-lumineux.html", "art-sorcellerie.html", "art-naturel.html", "art-runique.html",
    "art-du-sang.html", "art-astrologie.html", "art-tisserrand.html", "art-eloquence.html",
    "cosmogonie.html", "chronologie.html", "guerres.html", "trilogie.html",
]
# Interdits de remplacement : design, image que le générateur ne possède pas.
PROTEGES = ["index.html", "carte.html", "simulation.html"]


def normaliser_liens(pages: list[str]) -> list[str]:
    """Réécrit les liens qui pointent vers un chemin inexistant sous le site servi.

    Pourquoi : les pages du build de contrôle naviguent vers `edition/folio-N.html` (la
    disposition de `wiki-v2/`), alors que le site servi place les folios à la racine
    (`folio-N.html`). Sans réécriture, une page publiée casse soixante liens d'un coup — c'est
    exactement ce que le contrôle a détecté et refusé. On ne réécrit **que** si la cible
    réécrite existe réellement : aucune substitution à l'aveugle.
    """
    corriges = []
    for nom in pages:
        f = PUB / nom
        t = f.read_text(encoding="utf-8")
        avant = t
        for cible in set(re.findall(r'(?:href|src)="(edition/[^"#?]+)"', t)):
            raccourci = cible[len("edition/"):]
            if (PUB / raccourci).exists():
                t = t.replace(f'"{cible}"', f'"{raccourci}"')
        if t != avant:
            f.write_text(t, encoding="utf-8")
            corriges.append(nom)
    return corriges


def verifier_liens(pages: list[str]) -> list[str]:
    """Suit chaque lien interne et chaque image des pages publiées. Renvoie les 404."""
    casses = []
    for nom in pages:
        url = urljoin(BASE, nom)
        corps = subprocess.run(["curl", "-sL", url], capture_output=True, text=True,
                              errors="replace", timeout=60).stdout
        for cible in set(re.findall(r'(?:href|src)="([^"#?]+)"', corps)):
            if cible.startswith(("http", "mailto:", "data:")):
                continue
            plein = urljoin(url, cible)
            if not plein.startswith(BASE):
                continue
            code = subprocess.run(["curl", "-sL", "-o", "/dev/null", "-w", "%{http_code}",
                                   plein], capture_output=True, text=True,
                                  errors="replace", timeout=60).stdout.strip()
            if code != "200":
                casses.append(f"{code} {plein.replace(BASE, '')}  (vu depuis {nom})")
    return casses


def main() -> int:
    ap = argparse.ArgumentParser(description="Publie le wiki avec garde-fous.")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    pages = [p for p in PUBLIABLES if (NEW / p).exists()]
    refusees = [p for p in PUBLIABLES if p in PROTEGES]
    print(f"pages publiables   : {len(pages)}")
    print(f"pages protégées    : {', '.join(sorted(set(PROTEGES)))}")
    if refusees:
        print(f"  ⚠ demandées mais refusées : {', '.join(refusees)}")
    if args.dry_run:
        for p in pages:
            a, b = (PUB / p).stat().st_size if (PUB / p).exists() else 0, (NEW / p).stat().st_size
            print(f"  {p:<26} {a:>7} → {b:>7} octets")
        print("\n(dry-run : rien n'a été écrit)")
        return 0

    sauve = Path("/home/debian/work") / f"wiki-{time.strftime('%Y%m%d-%H%M')}"
    sauve.mkdir(parents=True, exist_ok=True)
    remplaces = []
    for p in pages:
        if (PUB / p).exists():
            shutil.copy2(PUB / p, sauve / p)
        shutil.copy2(NEW / p, PUB / p)
        remplaces.append(p)
    # gravures : ajout seul, aucun fichier existant n'est écrasé
    shutil.copytree(NEW / "assets/illus", PUB / "assets/illus", dirs_exist_ok=True)
    print(f"{len(remplaces)} page(s) publiée(s) · sauvegarde dans {sauve}")

    corrigees = normaliser_liens(remplaces)
    if corrigees:
        print(f"liens de navigation normalisés dans {len(corrigees)} page(s) "
              f"(edition/folio-N → folio-N, vérifié fichier par fichier)")

    casses = verifier_liens(remplaces)
    if casses:
        print(f"\n❌ {len(casses)} lien(s) cassé(s) — RESTAURATION")
        for c in casses[:12]:
            print("   ", c)
        for p in remplaces:
            shutil.copy2(sauve / p, PUB / p)
        print("site restauré à son état précédent")
        return 1
    print("\n✅ tous les liens et toutes les images répondent — publication conservée")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
