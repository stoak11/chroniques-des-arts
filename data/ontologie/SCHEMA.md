# Registre de continuité

## Retours d’auteur · privés

`tools/memoire.py auteur <termes>` interroge `auteur.json`. Avant une proposition, y lire les retours comparables. Lier chaque retour au texte effectivement lu (titre, version et empreinte), à la source (session, date, auteur) et aux extraits qui justifient chaque relation. Ajouter une révision au même id pour corriger une transcription ; donner un nouvel id à une autre lecture. Distinguer préférence de format, diagnostic sur cette version et vote explicite sur le texte (« non tranché » par défaut). Une piste de travail de l’assistant n’est pas une citation de Stan. Ne pas généraliser un reproche local.

Si une réponse tranche aussi un fait de l’univers, le traiter séparément dans le registre du monde avec sa portée et sa source. Sinon le registre du monde ne bouge pas. Ni publication ni import automatique de votes. Une reprise littéraire reste une épreuve privée liée à la version lue jusqu’à accord de Stan.

## Univers

Entrée : `cd /home/debian/arpent-codex && .venv/bin/python tools/memoire.py reprise`. Lire REPRISE.md, PROJECT.md et VISION-CHRONIQUES.md. Interroger `tools/memoire.py naturels gouvernance` ou `tools/memoire.py canon jardins`. Les termes sont cumulatifs ; refaire une recherche plus large et lire les sections intégrales si nécessaire. `canon` ne parcourt que les décisions structurées. La recherche libre inclut fondations et notes de roman, y compris pistes, scènes et commentaires non validés. Le manuscrit prévaut sur l’index ; en cas de conflit consulter la décision de Stan. Les textes publics et anciens scénarios ne sont pas des preuves.

Registre JSON privé, version 1. Append-only : id thématique stable, revision incrémentée, statut canon/retiré/à vérifier. Sujet, relation et objet sont des clés de recherche, l’extrait fait foi pour les exceptions. Conserver la même graphie des nœuds. Source : extrait unique d’une ligne de 00-foundations.md, localisé à chaque lecture. Message = numéro historique si attesté, sinon null. Pointer la session propre à chaque entrée future si différente de la session par défaut du registre. Époque fictionnelle inconnue = null ; date_saisie est la date de consignation, pas celle de la fiction. Ne pas transformer hypothèses ou calculs en canon. Une carte Plume validée doit conserver id et révision dans la provenance.

À chaque décision, relire avant patch, mettre à jour les sources et le registre, puis `.venv/bin/python tools/memoire.py audit` et `.venv/bin/python tools/test_memoire.py`. Audit compare les passages normalisés, pas leur sens ni le site servi. Si ancre perdue ou ambiguë, réconcilier et ajouter une révision plutôt que masquer l’écart. Mettre à jour REPRISE.md avant le changement de chat. Ne pas publier ni recalculer Terres implicitement.
