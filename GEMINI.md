# Mount Angel Abbey Library (`phiarchitect/mountangel`)

Digital 3D architectural reconstruction of Alvar Aalto's **Mount Angel Abbey Library (1970)** from 47 original drawing sheets, pairing Python-driven **IngeTrazo** 3D models with an interactive web site (`docs/`), photo comparisons, printable visitor guides, and `photon-platform/studio` videos.

## Key Paths

- **`docsrc/` → `docs/`**: Canonical `photon-platform/publish` Sphinx site (`publish build --repo /home/phi/PROJECTS/phiarchitect/mountangel`) serving `https://phiarchitect.github.io/mount_angel/`. Home, Galleries, Log, Modules (AutoAPI), and About live as conventional RST in `docsrc/`, while the interactive WebGL2 3D model (`library-3d.html`, `library-3d.{js,css}`, `overlays/`) and printable `visitor-guide.html` live as static HTML/assets in `docsrc/_extra/` (`html_extra_path`).
- **`ingetrazo_3d/` & `src/`**: Parametric Python geometry builders generating the library's structural fan, sunken reading well, curved skylight, custom birch shelving, mushroom lamps, Artek furniture, and 52 surveyed campus trees.
- **`src/phiarchitect/mountangel/scriptorium/` & `drawings/`**: 47-sheet Architectural Scriptorium (`336` artifacts, `3,025` typed vectors, `294` WorkFacts, `128` bookcase centerlines), 2D redlining workbench with live `Level Layers ▾` overlays, `break_line` splits & `L-ANNO-FOC` axes (`scriptorium-viewer.html` + `scripts/serve_scriptorium.py`), and 3D Artifact Space (`scriptorium-3d.html`, `165` planes).
- **`build.py` & `scripts/`**: Blender 5.2 Cycles path-tracing, progressive sun-study rendering, and blueprint overlay extractors.
- **`references/` & `videos/`**: Drawing references and `photon-platform/studio` video packages (`videos/STUDIO.md`).

## Guardrails & Verification

- Use the `ingetrazo` MCP server (`query_model`, `run_python`, `screenshot`) for live 3D inspection without modifying upstream `phi-WORKS/ingetrazo`.
- Keep master `.mp4`/`.wav` video outputs as real git-ignored local files.
- Run `uv run --no-sync pytest` / `ruff check src scripts` before committing.
