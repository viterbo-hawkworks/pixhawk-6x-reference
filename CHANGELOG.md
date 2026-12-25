# Changelog

## 2026-12-25 — Fix left-column configurator controls

- Removed `canvas_controls` from `viewer.json`. Listing `show_fc` and `show_stack` there moved those checkboxes out of the sidebar into canvas chips and hid them in the left column, leaving the *Flight controller* and *HAWK WORKS stack* sections empty (the controls still worked only as chips). All three controls now render in the left column; the canvas chips are gone.
- Set the stack checkbox label to *Show Payload Standard stack (Bottom + Avionics Plate)* without a side-by-side help line (the viewer lays help text beside checkbox labels, squeezing them) so the section reads cleanly.
- Rebuilt `docs/index.html` and `exports/pixhawk-6x-viewer.html`; updated `docs/viewer.md` and ADR 0004 to record that the configurator controls must not be listed in `canvas_controls`.

## 2026-12-25 — Viterbo HAWK WORKS identity and themed viewer

- Adopted the Viterbo University **HAWK WORKS** identity across the repository:
  - README opens with a HAWK WORKS banner (V-Hawk mascot, Viterbo Navy, Flood Blue 55° accent), uses official **HAWK WORKS** styling and acronym, explains the program and name origin, and closes with the Viterbo University signature.
  - Added the `assets/brand/` kit: banner, color/white stacked lockups, V-Hawk mascot, viewer wordmark/favicon, Viterbo University signatures and a local brand README; retired the placeholder `docs/assets/hawkw-*.svg` marks.
  - `viewer.json` now passes the HAWK WORKS masthead lockup, V-Hawk favicon, `wordmark_width: 260` and the Viterbo Navy/Red `brand.theme` to the shared viewer. The masthead, headings, primary controls, kicker, stage mark and inspector accents follow Viterbo's palette.
  - Refreshed `docs/images/viewer-hero.png` (and `viewer-stack.png` with the new theme), rebuilt `docs/index.html` and `exports/pixhawk-6x-viewer.html`.
  - Updated `docs/viewer.md` with the branding table, `docs/rights.md` with Viterbo University / HAWK WORKS trademark notes, and README/docs to **HAWK WORKS** styling. The V-Hawk mascot and VITERBO wordmark are used unmodified from the 2021 Viterbo Brand Guidelines under the [HAWK WORKS brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md).

## 2026-12-25 — Configurable viewer: FC/baseboard options, Mini Baseboard, Payload Standard stack, ribbon-like tab removed

- **Ribbon-like tab removed.** The loose flat piece hanging ~20 mm below the Standard Baseboard v2A in Holybro's RC08 CAD (baseboard solid index 1) is now excluded by the generator; the other baseboard solids stay. Inspector/docs explain it.
- **Viewer split into four GLBs** in one stack frame, produced by the rewritten `tools/generate_viewer_models.py`: `pixhawk6x_module_rev8.glb` (module), `pab_baseboard_v2a_rc08.glb` (v2A RC08, minus the tab), `pab_baseboard_mini.glb` (official Mini Baseboard "3D simple" CAD, aligned to the module PAB plugs) and `payload_standard_stack.glb` (Bottom Plate, Avionics Plate, sleeves, standoffs, M3 inserts from `payload-standard`). `pixhawk6x_basev2a.glb` and `generate_official_viewer_model.py` are removed.
- **Configurator in `viewer.json`:** *Show Pixhawk 6X module* checkbox, *PAB baseboard* select (Standard v2A RC08 / Mini Baseboard / No baseboard), *Include Payload Standard stack* checkbox, canvas chips, six quick presets (`6X + v2A`, `6X + Mini`, `6X only`, `v2A only`, `Stack + 6X`, `Plates only`), conditional layers, and inspector cards for all 15 nodes.
- **Payload stack placement is illustrative:** baseboard on the Avionics Plate top, module PCB footprint aligned with the plate's Ø6 access holes at (±12.2, ±15.7) mm; mounting method TBC. The top plate (no recovered CAD yet) and airframe frames (future) are documented as the next layers to add.
- **Upstream shared viewer (no fork):** `camera.auto_fit_controls` added in `hardware-viewer` (`df68af6`, `7da2655`) so control/preset changes re-frame automatically; brand `theme` colours + `wordmark_width` completed upstream (`23ab760`). HAWK WORKS brand assets in `assets/brand/` and theme colours in `viewer.json` replace the earlier simple marks.
- **Docs:** added ADR [`0004`](docs/decisions/0004-configurable-viewer.md); updated [`docs/viewer.md`](docs/viewer.md) (with [`docs/images/viewer-stack.png`](docs/images/viewer-stack.png)), [`docs/rights.md`](docs/rights.md), [`docs/provenance.md`](docs/provenance.md), [`docs/open-questions.md`](docs/open-questions.md), README and the hero screenshot.

## 2026-12-25 — Official CAD in the viewer; shared upstream viewer with brand override

- **Upstream viewer (FortneyManufacturingLLC/hardware-viewer, commit `014feab`):** added optional per-project branding — top-level manifest `brand: { wordmark, favicon }` SVG paths relative to the manifest, validated by the builder, defaulting to the FortneyMFG marks. Schema, README ("Per-project branding"), `viewer/brand/README.md` and `TRADEMARKS.md` updated; existing FortneyMFG repos are unchanged. See the upstream commit.
- **Removed the local viewer fork.** `.github/workflows/pages.yml` now calls `FortneyManufacturingLLC/hardware-viewer/.github/workflows/pages.yml@main`; `viewer.json` is back on schema `fortney.hardware-viewer/v1` and passes HAWK WORKS marks from `docs/assets/` through `brand`. The built HTML embeds unmodified upstream viewer code; license text added at `LICENSES/GPL-3.0-only.txt`.
- **Official Holybro CAD in the viewer.** Added `tools/generate_official_viewer_model.py` and `models/pixhawk6x_basev2a.glb` (5.35 MB, 88,449 triangles) converted from Holybro's official `pixhawk6x-REV8-basev2-A-rc08.stp` (6X REV8 module + Standard Baseboard v2A RC08). Removed the three first-party demo/envelope GLBs and `tools/generate_viewer_models.py`.
- **Viewer layers rewritten** for the official model: module (case, PCB, gold-highlighted PAB plugs, internals) exploding 34 mm off the baseboard bay; baseboard housing, main PCB and ports/internal PCBA; inspector cards for the seven nodes. New hero screenshot (`docs/images/viewer-hero.png`).
- **Rights record updated** ([`docs/rights.md`](docs/rights.md)): Holybro's CAD is used **without explicit permission** at the interim custodian's accepted risk, with a removal plan and a retroactive permission-request template; the shared viewer + brand override keeps the repo free of forked code. ADR [`0003`](docs/decisions/0003-official-cad-and-shared-viewer.md) supersedes [`0002`](docs/decisions/0002-viewer-and-first-party-model.md).
- Updated README, [`docs/viewer.md`](docs/viewer.md), [`docs/provenance.md`](docs/provenance.md) and [`docs/open-questions.md`](docs/open-questions.md).

## 2026-12-25 — 3D viewer (first version; superseded by the entry above)

- Added a self-contained 3D viewer with a local HAWK WORKS-branded fork of the FortneyMFG `hardware-viewer` (GPL-3.0-only). *(Fork removed by the entry above.)*
- Added first-party simplified models generated from published dimensions into `models/`: 6X module envelope, demo carrier PCB with DF40 receptacles and standoffs, and a placement overlay. *(Replaced by the official-CAD model above; the removed files remain in git history at commit `5015cbd`.)*
- Added [`docs/rights.md`](docs/rights.md) with the initial rights findings on Holybro CAD/schematics, Pixhawk Standards, the GPL viewer and brand assets.
- Added [`docs/viewer.md`](docs/viewer.md), ADR [`0002`](docs/decisions/0002-viewer-and-first-party-model.md), the viewer hero screenshot and a GitHub Pages workflow.
- Updated README, provenance and open questions.

## 2026-12-25 — initial compilation

- Created `viterbo-hawkworks/pixhawk-6x-reference` (ADR [0001](docs/decisions/0001-create-reference-repo.md)).
- Compiled the Pixhawk 6X module overview, variants, Rev 8 vs Rev 3/4 sensors, ratings and PX4 serial-port map in [`docs/pixhawk-6x.md`](docs/pixhawk-6x.md).
- Transcribed the Pixhawk Autopilot Bus (PAB) connector parts, carrier-top-view mechanical placement, full X1 (100-pin) and X2 (50-pin) pinouts, power/board-ID rules and layout rules from DS-010 v0.7.0 / DS-012 v0.4.0 / DS-019 in [`docs/pab-interface.md`](docs/pab-interface.md).
- Added machine-readable pinouts in [`reference/pab_x1_pinout.csv`](reference/pab_x1_pinout.csv) and [`reference/pab_x2_pinout.csv`](reference/pab_x2_pinout.csv), and module geometry in [`reference/pab_module_geometry.json`](reference/pab_module_geometry.json).
- Generated the carrier-top-view placement diagram [`docs/images/pab_carrier_top_view.png`](docs/images/pab_carrier_top_view.png) (and `.svg`) with [`tools/make_geometry_diagram.py`](tools/make_geometry_diagram.py).
- Added [`docs/carrier-design.md`](docs/carrier-design.md): what a custom PAB carrier involves, the IO-MCU scope decision, official reference files and a design checklist.
- Added [`docs/baseboard-pinouts.md`](docs/baseboard-pinouts.md): Holybro Standard Baseboard v2 and Mini Baseboard port pinouts.
- Added [`docs/open-questions.md`](docs/open-questions.md) and [`docs/provenance.md`](docs/provenance.md), including SHA-256 checksums of the official files inspected (not redistributed).
- Added [`tools/check_reference.py`](tools/check_reference.py) for consistency checks between the CSVs, the Markdown tables and the geometry data.

**Not yet verified against HAWK WORKS hardware.** No KiCad symbols or footprints are included yet.
