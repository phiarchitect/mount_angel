# Mount Angel Abbey Library (`phiarchitect/mountangel`)

Digital 3D architectural reconstruction of Alvar Aalto's **Mount Angel Abbey Library (1970)** from 47 original drawing sheets, pairing Python-driven **IngeTrazo** 3D models with an interactive web site (`docs/`), photo comparisons, printable visitor guides, and `photon-platform/studio` videos.

## Key Paths

- **`ingetrazo_3d/` & `src/`**: Parametric Python geometry builders generating the library's structural fan, sunken reading well, curved skylight, custom birch shelving, mushroom lamps, and Artek furniture.
- **`build.py` & `scripts/`**: Site/render build pipeline and blueprint overlay extractors.
- **`docs/`**: Static web publication (`https://phiarchitect.github.io/mount_angel/`), 3D viewer (`library-3d.html`), photo comparisons, blueprint atlas, and print visitor guide.
- **`references/` & `videos/`**: Drawing references and `photon-platform/studio` video packages (`videos/STUDIO.md`).

## Guardrails & Verification

- Use the `ingetrazo` MCP server (`query_model`, `run_python`, `screenshot`) for live 3D inspection without modifying upstream `phi-WORKS/ingetrazo`.
- Keep master `.mp4`/`.wav` video outputs as real git-ignored local files.
- Run `uv run --no-sync pytest` / `ruff check src scripts` before committing.
