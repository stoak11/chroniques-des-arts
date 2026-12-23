# Les Chroniques des Arts

A living fantasy codex — 15 years of worldbuilding structured as a digital edition.

## What's here

- **`00-foundations.md`** — The source document. ~190 KB of original cosmogony, magic systems, peoples, geography, and history. Everything else is generated from this.
- **`wiki-v2/`** — The interactive wiki: 60 folios (one-page encyclopaedia entries), bestiary entries, peoples, classes, cosmogony, chronology, and an atlas. HTML/CSS/JS, built by `wiki-v2/build_wiki.py`.
- **`edition/`** — The print edition: folio pages, character sheets, RPG rules, card layouts. HTML/CSS with custom fonts (Cinzel, EB Garamond, IM Fell English).
- **`tools/`** — The Python toolchain: 80+ scripts that build the wiki, generate maps, validate world consistency, render RPG materials, and manage the edition pipeline.
- **`data/`** — Structured data: ontology, lore JSON, game state, site configuration.
- **`generate_map.py`** / **`generate_map_v4.py`** — World map generator producing SVG terrain from procedural data.
- **`story_engine.py`** / **`story_engine_v2.py`** — Narrative engine that generates interconnected story events from the world state.
- **`plume/`** — A lightweight PWA (mobile-first) for reading the chronicles on the go.
- **`avant-frontieres/`** / **`avant-origines/`** — Earlier interactive map prototypes (HTML/JS).

## How it works

The codex is built from a single source document (`00-foundations.md`) through a pipeline of Python tools:

1. **Parse** — `tools/lecture.py` extracts structured data from the source markdown
2. **Build** — `wiki-v2/build_wiki.py` generates the wiki HTML from parsed data
3. **Map** — `generate_map_v4.py` produces the SVG world map
4. **Validate** — `tools/validate_world.py` checks world consistency
5. **Render** — `tools/render_book.py` assembles the print edition

## Stack

Python · SVG · HTML/CSS/JS · Custom fonts · No framework — just a build toolchain

## License

Apache 2.0
