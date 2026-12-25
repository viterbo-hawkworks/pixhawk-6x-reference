# Changelog

## 2026-12-25 — Official CAD in the viewer; shared upstream viewer with brand override

- **Upstream viewer (FortneyManufacturingLLC/hardware-viewer, commit `014feab`):** added optional per-project branding — top-level manifest `brand: { wordmark, favicon }` SVG paths relative to the manifest, validated by the builder, defaulting to the FortneyMFG marks. Schema, README ("Per-project branding"), `viewer/brand/README.md` and `TRADEMARKS.md` updated; existing FortneyMFG repos are unchanged. See the upstream commit.
- **Removed the local viewer fork.** `.github/workflows/pages.yml` now calls `FortneyManufacturingLLC/hardware-viewer/.github/workflows/pages.yml@main`; `viewer.json` is back on schema `fortney.hardware-viewer/v1` and passes HawkWorks marks from `docs/assets/` through `brand`. The built HTML embeds unmodified upstream viewer code; license text added at `LICENSES/GPL-3.0-only.txt`.
- **Official Holybro CAD in the viewer.** Added `tools/generate_official_viewer_model.py` and `models/pixhawk6x_basev2a.glb` (5.35 MB, 88,449 triangles) converted from Holybro's official `pixhawk6x-REV8-basev2-A-rc08.stp` (6X REV8 module + Standard Baseboard v2A RC08). Removed the three first-party demo/envelope GLBs and `tools/generate_viewer_models.py`.
- **Viewer layers rewritten** for the official model: module (case, PCB, gold-highlighted PAB plugs, internals) exploding 34 mm off the baseboard bay; baseboard housing, main PCB and ports/internal PCBA; inspector cards for the seven nodes. New hero screenshot (`docs/images/viewer-hero.png`).
- **Rights record updated** ([`docs/rights.md`](docs/rights.md)): Holybro's CAD is used **without explicit permission** at the interim custodian's accepted risk, with a removal plan and a retroactive permission-request template; the shared viewer + brand override keeps the repo free of forked code. ADR [`0003`](docs/decisions/0003-official-cad-and-shared-viewer.md) supersedes [`0002`](docs/decisions/0002-viewer-and-first-party-model.md).
- Updated README, [`docs/viewer.md`](docs/viewer.md), [`docs/provenance.md`](docs/provenance.md) and [`docs/open-questions.md`](docs/open-questions.md).

## 2026-12-25 — 3D viewer (first version; superseded by the entry above)

- Added a self-contained 3D viewer with a local HawkWorks-branded fork of the FortneyMFG `hardware-viewer` (GPL-3.0-only). *(Fork removed by the entry above.)*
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

**Not yet verified against HawkWorks hardware.** No KiCad symbols or footprints are included yet.
