#!/usr/bin/env python3
"""liant_bestiaire.py — redonne un corps aux dix fiches de bestiaire les plus courtes.

Constat mesuré le 18/12 : dix pages de bêtes tournaient autour de quarante mots, et
plusieurs partageaient **la même phrase de liaison** (« Les shamans agissent sur
les sensations du corps. Les effets propres à cette espèce restent inconnus. ») —
c'est la signature d'une prose de gabarit, celle que Stan repère tout de suite.

Chaque fiche reçoit ici : une scène d'ouverture, ce que le canon affirme déjà
(dragons, wyvernes, griffons, hippogriffes : section « Créatures non-humaines » de
00-foundations.md), et **rien d'inventé** — ce qui manque est marqué
`<!-- À DÉCIDER : … -->` au lieu d'être glissé en douce.

Usage : .venv/bin/python tools/liant_bestiaire.py [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LORE = ROOT / "data" / "lore.json"

FICHES = {
    "wyvernes": """## Les volières de l'Empire

L'apprenti qui descend pour la première fois dans une volière impériale ne comprend pas d'abord ce qu'il voit : au fond de la carrière creusée dans la colline, une centaine de bêtes attendent, chacune attachée à son anneau, et pas une ne bouge. On les a dressées à ça.

Les wyvernes sont **domptées et élevées** par l'Empire, et c'est là leur particularité : elles se reproduisent en captivité. Aucune autre créature volante du monde ne le fait à cette échelle.

### Ce qu'on en tire

- La **cavalerie aérienne d'élite** impériale en est équipée. Un escadron de wyvernes coûte à peu près ce que coûte une province, en fourrage, en viande et en vétérinaires.
- Elles sont **moins intelligentes que les dragons**. Ce sont des bêtes de guerre : elles comprennent l'ordre, pas l'intention.
- Elles sont **bien plus nombreuses**, parce qu'elles sont élevées.

### Ce qu'il ne faut pas confondre

Une wyverne a **deux pattes arrière et deux ailes à la place des membres avant**. Jamais quatre pattes. Un garçon de volière qui dessinerait quatre pattes à une wyverne se ferait corriger par le maître de vol, et la correction porte : c'est la marque de l'espèce.

<!-- À DÉCIDER : prix d'une wyverne de guerre à la sortie de volière, et durée de vie en service. -->
""",
    "griffons": """## Les hauteurs

Sur les cols, les bergers les voient d'abord comme une ombre qui monte : les griffons nichent dans les **pics**, au-dessus des derniers pâturages, dans des falaises où aucun sentier ne mène. Le gibier qui s'y risque ne redescend pas.

### Un dressage, pas un élevage

Les griffons sont **domptables mais difficiles**. Il n'existe **pas d'élevage massif** : on prend la bête, on la garde, on la dresse, et cela tient du cas individuel. Les rares lignées qui s'y prêtent se transmettent entre mains de la même famille, comme un cheval de sang.

Pour la coalition, ce sont **les montures des troupes d'élite** — un petit nombre de cavaliers que l'on ne remplace pas d'une saison à l'autre.

### Ce que demande la bête

Un griffon ne se contente pas d'un râtelier. Il faut le nourrir de viande fraîche, le sortir de jour, et le laisser chasser à la saison. Ceux qui essaient d'économiser là-dessus se retrouvent avec une monture qui prend son dû dans les écuries du voisin.

<!-- À DÉCIDER : qui, chez les montagnards, possède les derniers couples reproducteurs. -->
""",
    "hippogriffes": """## Les forêts anciennes

Personne ne les apprivoise vraiment : on les rencontre. Les hippogriffes vivent dans les **très grandes forêts**, celles que les Naturels n'ont jamais coupées, et ils restent liés aux **courants téluriques** qui traversent ces forêts.

### Plus rares que les griffons

Leur aire ne descend presque jamais des canopées anciennes. On les aperçoit au-dessus des clairières, à l'heure où la lumière tombe, et l'on comprend surtout qu'on n'est pas sur son territoire.

### Ce qu'en disent les Naturels

Les Naturels ne les montent qu'exceptionnellement. Le reste du temps, l'hippogriffe fait partie de la forêt : sa présence signale une profondeur intacte, comme la mousse sur un mur du nord.

<!-- À DÉCIDER : ce qu'un Naturaliste doit offrir, ou renoncer à faire, pour obtenir d'un hippogriffe qu'il serve de monture. -->
""",
    "chevaux-des-steppes": """## Dans les tribus

Les chevaux des Nomades servent de **montures**, et la tribu les choisit comme elle se choisit elle-même : à l'endurance. Un cheval qui tient l'eau rare, le gel et trente lieues par jour vaut mieux qu'un animal rapide sur la courte distance.

### La marque de l'Art du Sang

Le sang et les potions **modifient profondément** les animaux que les tribus destinent à la guerre. Le changement est visible et il ne se défait pas.

<!-- À DÉCIDER : ce que devient physiquement un cheval de guerre passé par l'Art du Sang (encolure, sabots, endurance, durée). -->

### Le reste de l'élevage

La jument ordinaire nourrit et porte : c'est la bête des campements, des charrettes et des enfants qui apprennent à monter. Les tribus en connaissent les lignées mieux que leurs propres cousins.
""",
    "chiens-de-guerre": """## Dans les tribus

Deux chiens suffisent à monter la garde d'un camp, et les Nomades le savent : ils les couchent entre les tentes, au vent, à l'endroit exact où un rôdeur passerait.

Les chiens figurent parmi les **bêtes rapides** que les shamans transforment pour accompagner la tribu à la guerre.

### Ce que la bête devient

Ce sont **des bêtes, pas des intelligents** : leur vocabulaire tient en **une trentaine de mots**, comme un chien très entraîné. Ils restent **sauvages, instinctifs** — et **partie de la tribu**, au même titre qu'un cousin difficile.

Les garder est une affaire de meute : un chien de guerre isolé ne tient pas trois nuits.

<!-- À DÉCIDER : nombre de mots gagnés par un chien passé par l'Art du Sang, et ce que cela change à qui donne les ordres. -->
""",
    "centaures": """## Les cavaliers des chèvres

Un centaure au repos ressemble à un habitant ; à la charge, c'est autre chose. Les centaures **chevauchent les massives chèvres de guerre** pendant les charges, ce que personne d'autre ne fait, parce que personne d'autre n'a de torse assez long pour se tenir debout sur une bête qui baisse la tête pour encorner.

### Un héritage commun

Les centaures appartiennent aux **hommes-bêtes**, nés de générations de métissage sous l'effet de l'Art du Sang : tant de magie, de mélange de sangs et d'alliances entre les tribus et les bêtes que des hybrides sont nés, puis ont fait lignée.

Ils ne sont pas des créatures de passage : ils **vivent au sein des tribus** comme les satyres et les hommes-boucs, avec leur place dans les rangs, leurs querelles et leurs dettes.

<!-- À DÉCIDER : à quel moment un centaure est considéré adulte, et ce que la tribu exige de lui pour l'être. -->
""",
    "satyres": """## Les joueurs de la steppe

Le soir, quand les feux sont allumés, on entend d'abord la flûte, puis les rires : les satyres vivent au sein des tribus au même titre que les centaures et les hommes-boucs, et l'on ne demande pas leur avis pour savoir s'ils font partie du campement.

### Un héritage commun

Comme les autres hommes-bêtes, ils viennent de générations de **métissage sous l'effet de l'Art du Sang**. Leur différence ne tient pas à un rang, mais à ce qu'ils savent faire : désarmer une dispute par une chanson, retenir un troupeau en marchant devant lui.

### Ce qu'on leur laisse

Les tribus leur laissent le terrain des fêtes et des mariages, et s'en trouvent bien. Ce qui se dit dans une chanson de satyre circule plus vite qu'un courrier.

<!-- À DÉCIDER : les satyres ont-ils des charges rituelles propres, comme les shamanes, ou seulement une place reconnue ? -->
""",
    "hommes-boucs": """## Les grimpeurs

Le troupeau monte là où l'herbe cesse, et l'homme-bouc monte avec lui : c'est dans les hauteurs que les tribus lui confient les bêtes, parce qu'il tient sur une pente que les autres descendent à quatre pattes.

### Un héritage commun

Les hommes-boucs appartiennent aux **hommes-bêtes**. Les générations de **métissage sous l'effet de l'Art du Sang** ont donné naissance à ces êtres instinctifs et endurants, dont le vocabulaire reste limité mais suffisant pour le troupeau : un berger des hauteurs n'a pas besoin de plus de mots que sa bête pour la ramener.

À ne pas confondre avec les **chèvres de guerre**, qui sont des montures : l'homme-bouc est un vivant, avec une place dans la tribu.

<!-- À DÉCIDER : les hommes-boucs participent-ils aux raids, ou restent-ils attachés aux troupeaux ? -->
""",
    "chèvres-de-guerre": """## L'encornade

Quand une charge de chèvres de guerre part, on ne la voit pas d'abord : on la sent dans le sol. Les bêtes sont **massives** et chargent **dans les rangs ennemis**, encornant à hauteur de genou, ce qui suffit à défaire une ligne qui tenait.

### Qui les monte

Elles sont **chevauchées par les centaures** — une association qui ne s'explique pas autrement que par la longue habitude du troupeau. Sur un terrain qui monte, aucune autre monture ne suit.

### À l'élevage

Les troupeaux nomades fournissent ces bêtes, et la tribu qui en a vend le surplus plutôt que de le perdre. Les jeunes sont mis devant pour apprendre : c'est ainsi que certaines sentinelles ont juré qu'elles entendaient deux troupeaux et n'en voyaient qu'un.

<!-- À DÉCIDER : à quel âge une chèvre de guerre entre en charge, et ce qu'on fait des bêtes devenues trop lourdes. -->
""",
    "ratopieds-ou-taupes-géantes": """## Sous les montagnes du Nord

Dans les galeries des clans runiques, on les entend avant de les voir : un grattement régulier, patient, qui vient de la paroi. Plusieurs sortes de taupes géantes vivent dans les **mines de fer** du nord. On les nomme aussi **ratopieds**.

### Les compagnons des mineurs

Les clans les emploient comme **bêtes de somme** et les **chevauchent** dans les longs axes souterrains, là où le plafond ne permet pas d'aller debout. Une bête dressée connaît son couloir mieux que le porteur de lampe, et elle ne s'arrête pas au chant qui effraie les nouveaux.

### Un usage de pays

> Les taupes ne sortent pas de la mine. On ne leur demande pas de porter sur la route — elles tournent et elles creusent.

C'est cohérent avec la vie souterraine des clans : ils ont sous la main ce que d'autres peuples vont chercher en surface, et les taupes en font partie comme les lampes et l'échelle des galeries.

<!-- À DÉCIDER : nombre et noms des variétés de taupes géantes, et celle que les clans gardent pour le trait de guerre. -->
""",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    data = json.loads(LORE.read_text(encoding="utf-8"))
    by_id = {x["id"]: x for x in data}
    inconnus = [k for k in FICHES if k not in by_id]
    if inconnus:
        raise SystemExit(f"identifiants absents de lore.json : {inconnus}")

    for rid, body in FICHES.items():
        ancien = len(by_id[rid]["body"].split())
        nouveau = len(body.split())
        print(f"  {rid:32} {ancien:4} → {nouveau:4} mots")
    a_ecrire = [r for r in FICHES if "À DÉCIDER" in FICHES[r]]
    print(f"{len(FICHES)} fiches réécrites · {len(a_ecrire)} portent une question ouverte")

    if args.dry_run:
        print("(dry-run : rien n'a été écrit)")
        return 0
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    sauve = ROOT / "data" / ".backup" / stamp
    sauve.mkdir(parents=True, exist_ok=True)
    shutil.copy2(LORE, sauve / "lore.json")
    for rid, body in FICHES.items():
        by_id[rid]["body"] = body.strip() + "\n"
    LORE.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"sauvegarde : {sauve.relative_to(ROOT)}/lore.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
