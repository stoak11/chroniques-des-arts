# Les Chroniques des Arts · premier run de lecture

18 décembre 2026 · état de l’édition après publication · données de travail privées

## Ce que le port permet de voir

Le bassin du Comptoir compte 1 453 637 habitants en −1 et 1 779 719 à la fin de l’an 0. La ville proprement dite en compte 135 241, déjà inclus dans le bassin ; les sept bassins des Comptoirs en comptent ensemble 5 608 236. La direction de l’exil est un choix de scénario. L’intensité des déplacements est une hypothèse. Le réseau, les bassins de départ et les effectifs déterminent les trajets. Sur les 328 536 arrivées modélisées de l’an 0, 48 666 empruntent le dernier passage maritime depuis Port-Salé. Le reste passe par Bassin-Vieux. Sur l’ensemble de la guerre et de sa clôture, les flux d’exil totalisent 573 945 personnes. Sans cet exil, le bassin d’accueil compte 563 714 habitants de moins en l’an 0. Un flux cumulé et un écart de population ne sont pas le même chiffre.

Dans le modèle, la capacité locale en l’an 0 est de 981 615 rations annuelles, le stock final est nul. Les vivres sont distribués avant la migration ; il ne faut pas en déduire que toutes les personnes arrivées ont souffert de la faim. Dans le récit, c’est le sort de deux sacs que nous suivons. Tève et ses proches sont des inventions proposées. La nouvelle n’a pas remplacé l’ouverture du Livre I.

## Ce qui est posé, ce qui est calculé

* Axe arbitré : Symphonie tombe en −5000 et devient Silencium. Aethelar, −4900. Premières Guerres Tisserrandes de −15 à l’an 0, fin commémorée ; Secondes et trilogie en 120. Le modèle observe le monde en fin d’intervalle. Les repères −15 et 0 encadrent quinze ans ; on conserve un relevé aux deux bornes. Le dernier épisode des Premières clôt l’an zéro sur la frise de la campagne ; l’épisode d’accueil est déjà classé dans l’Entre-Deux-Guerres à la même date.
* `data/simulation/terres/canon.json` donne le scénario de travail, pas une certification des paramètres par Stan. Relief, sols, eau et réserves sont générés depuis la géographie du registre et `world.json`. Les anciens champs de guerres de `registre.json` ne pilotent pas le nouveau moteur. Aucun frein forestier. Dans les grandes forêts, l’habitat est compté dans la population, sans le classer en bourgs urbains. La salinisation de la Cascade a remplacé l’ancien bonus agricole arbitraire. L’eau monte avant, pendant et après. À la blessure simulée, la capacité du bassin passe de 238 942 à 125 414 ; cent ans plus tard, les centrales en amortissent la perte. Sa réparation est imposée par le Livre III. Le flux de sel exporté n’est pas encore un compte marchand distinct.
* 735 états de −6000 à 120, décennaux puis annuels depuis −15. 119 bassins, 22 centres, 367 gisements ou sources, 273 liaisons, 12 balafres. Diffusion de sept techniques, huit interventions d’Art dont l’Éloquence événementielle. Les passages de frontières sont des projections d’influence ; ils ne prouvent pas une bataille. Les aires des créatures sont des propositions géographiques, pas un modèle d’écologie.
* Les 146 notices de l’ancien atlas ne sont pas des inférences causales. `archives-atlas.json` reproduit dates, titres, lieux et destinations, vérifiés dans Chromium sur l’ancienne page et dans le tableau Sources. La frise révisée conserve 146 identités, dont 72 tuples inchangés. 37 dates, 11 titres, 38 lieux d’origine et 35 destinations diffèrent du relevé brut (catégories non exclusives). Les scènes de liaison et leurs dates ne font pas autorité. Les anciens index « cause = notice précédente » sont supprimés.
* Seuls les nouveaux franchissements de seuils portent une causalité testée. 156 présélections privées (12 dans chaque type, donc pas une statistique de fréquence), 18 cycles, 209 mesures revérifiées en comptant les phases. La lecture publique n’intègre aucune proposition d’office. Lot privé `1423718a5d46`, 12 scènes, d’après `data/recit/lot-1423718a5d46.json`. Garder le numéro de lot avec les retours. Le feuillet n’envoie aucune donnée. L’outil `tools/choix_recit.py` attend un JSON `{ "lot": "…", "votes": { "identifiant": { "vote": "…", "texte": "…", "note": "…" } } }`. La notice retenue doit être rédigée et la retouche accompagnée d’une note. Tester sur une copie ; seule une décision explicite de Stan autorise l’intégration. Ne pas confondre intégration au récit et arbitrage des règles du monde.

## Mesures de recette

| Test | Résultat |
|---|---:|
| Population an 0 / an 120 | 99 129 457 / 103 739 127 |
| Pic de croissance mondiale annualisé par intervalle | 0,1494 % |
| Part urbaine −6000 / an 0 / an 120 | 2,30 % / 5,82 % / 5,89 % |
| Plus grand centre urbain, tous états | 319 833 |
| Produit par tête, bassins habités | 549,54 à 1 332,04 unités |
| Corrélation de rang minimale avec la géologie, régions / bassins | 0,601 / 0,608 |
| Écart maximal entre voisins | 33,95 % |
| Retrait de l’Art lumineux, écart urbain local maximal à l’an 0 / population mondiale, écart maximal | 15,24 % / 3,99 % |
| États aux détenteurs différents du relevé précédent | 86 |
| Conservation | stocks, réserves, flux et personnes contrôlés à chaque pas |
| Contrôle du registre | 82 révisions, 63 décisions actives, aucun écart éditorial |
| Wiki | 60 pages de monde, 60 planches distinctes, 283 ancres ; aucun corps sous 98 % de l’ancien |
| Publication | 86 fichiers modifiés, 240 ressources HTTP 200, dont 142 pages ; 32 996 117 octets reçus, identiques au disque |

Les neuf tests de `tools/test_clea.py` et le contrôle global `tools/checkup.py` passent. Le banc historique de huit scénarios est isolé dans un temporaire : ses 11,6 millions ne sont pas la population de Terres. Le validateur historique signale encore dix entités non utilisées, sans lien cassé. À revoir avant d’adopter les propositions : durées de succession (un mandat tiré de 130 ans), circulation de la richesse en forêt, hypothèses de densité et poids des exils. La loi rang-taille des villes n’a pas été étalonnée sur une série historique. Aucune réécriture générale du roman, du livre imprimé ni de Plume.

## Rejeu privé et preuves

Dans `/home/debian/arpent-codex/` : `.venv/bin/python -B tools/cycles.py`, puis `.venv/bin/python tools/moteur_recit.py --scenario canon`. Deux calculs consécutifs ont produit les mêmes SHA-256 :

- `edition/terres/run.json` · 12 511 844 octets · `db56680db5fe5a6c52b01ca16154c6cafeb1902daf64ed8e15c9e4c00c54d1f0`
- `data/recit/propositions.json` · 177 573 octets · `06e3af8e7a3c163eacb0cbbb9141c6d24beb6a2f0beb936f23537a5115474ff9`
- `wiki/etat-atlas.json` · 7 910 918 octets · `5734b7419cffbd8a3c5ec0928b9ca463488f3ab75de1c7a6d96569cd50c46837`
- `wiki/chapitre-i.html` · 18 042 octets · `780264036f9f430b9b95c7c4dcf798a7ae49d68085eab057fa69ded322a6511e`
- `wiki/atlas-vivant.html` · 6 992 octets · `901b6d435f27618c22409cacc7a953508e8fc118ea9a453a4d7e7ff96c75b5c3`

`tools/build.py --out wiki-v2` deux fois : 0 écrit, 0 bloqué au second passage et après publication. `tools/publier_site.py --verifier-http https://wie-be80.stanislasbanaszuk.com/codex/` par liste blanche, sauvegarde ` /home/debian/work/wiki-20261218-014024-1797558024669985567`. `tools/test_lecture.py` rejoué en ligne, atlas, recherche, chapitre, six calques et place de la Cascade, 1440 et 390 px sans erreur de page ou ressource. Captures locales sous `/home/debian/work/clea-1812/controle/live/`. `tools/bilan_lecture.py /home/debian/work/clea-1812/avant/wiki --live` : contrôles de contenu, 3 votes simulés en copie et refus du lot périmé, fichiers protégés préservés.
