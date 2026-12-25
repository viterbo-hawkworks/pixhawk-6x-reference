# Changelog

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
