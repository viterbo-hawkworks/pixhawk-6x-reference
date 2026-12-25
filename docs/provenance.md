# Provenance

This page records where each part of this repository came from and how far it can be trusted.

## Summary

**Compiled:** 2026-12-25. **Hardware verification:** none yet — no Pixhawk 6X module, baseboard, or HawkWorks aircraft was inspected or measured while writing this.

| Date | Source | Version / date of source | What was taken | Reliability |
|---|---|---|---|---|
| 2026-12-25 | **DS-010 *Pixhawk Autopilot Bus Standard***, `pixhawk/Pixhawk-Standards` (commit `a97a915`, 2026-03-16) | v0.7.0 ("Updated PAB Pinout to RC03") | PAB X1/X2 connector parts, A/B dimensions, full X1/X2 pinouts, mechanical drawing (module PCB, hole pattern, case limit), PCB layout guidelines, baseboard design examples, I2C pull-up note | Primary standard; **transcribed by reading the PDF text and drawings**, not yet hardware-verified |
| 2026-12-25 | **DS-012 *Pixhawk Autopilot v6X Standard***, same repo | v0.4.0 (2022-12-08) | FMUv6X architecture, mechanical design section (same module PCB/hole drawing as DS-010), sensor sets, MCU pin map | Primary standard; older than the current Rev 8 hardware, so sensor details superseded for current units by DS-019 + Holybro |
| 2026-12-25 | **DS-009 *Pixhawk Connector Standard***, same repo | v0.1.0 in revision table (PDF as published) | JST-GH connector series, external port signal definitions and levels, debug port (JST SM10B), analog power notes | Primary standard; stock-baseboard port pinouts cross-checked against Holybro's current port pages |
| 2026-12-25 | **DS-019 *Pixhawk versions and revisions*** (`DS-019 Pixhawk versions and revisions.md`), same repo | no version in file | HW_VER / HW_REV sensing, R1/R2 table, EEPROM logic, FMUv6X revision IDs, board-ID request process | Primary standard; authoritative for ID scheme; process details may change |
| 2026-12-25 | **Holybro Pixhawk 6X docs**: [overview](https://docs.holybro.com/autopilot/pixhawk-6x/overview), [technical specification](https://docs.holybro.com/autopilot/pixhawk-6x/technical-specification), [dimensions (Rev 8 current)](https://docs.holybro.com/autopilot/pixhawk-6x/dimensions/rev-8-current), [download](https://docs.holybro.com/autopilot/pixhawk-6x/download) | live pages / files accessed 2026-12-25 | Current 6X specs (processors, Rev 8 sensors, ratings, dimensions/mass), module CAD download links | Vendor current documentation; marketing-level for some interface statements; used before PX4 where they differ |
| 2026-12-25 | **Holybro baseboard docs**: [v2 ports](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-baseboard-v2-ports), [Mini ports](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-mini-baseboard-ports), [changelog](https://docs.holybro.com/autopilot/pixhawk-baseboards/baseboard-changelog), [baseboard download](https://docs.holybro.com/autopilot/pixhawk-baseboards/download) | live pages accessed 2026-12-25 | Port pinouts transcribed into [`baseboard-pinouts.md`](baseboard-pinouts.md); v1→v2 changes; links to reference schematics and 3D CAD | Vendor documentation; port tables transcribed by hand and **not yet checked against a physical board** |
| 2026-12-25 | **Holybro official files** downloaded from the baseboard download page and inspected locally (not committed here): `PAB-BASE-V2.pdf`, `BASE-MINI-RC04.pdf`, `Pixhawk-FC-Module-REV8.stp`, `pixhawk6x-REV8-basev2-A-rc08.stp`, `Pixhawk-Standard-Base-v2B.step`, `base_v2a_mounting.stp`, `Pixhawk-Standard-Base-3D-simple.stp`, `pixhawk-module.stp` | `PAB-BASE-V2.pdf` = schematic **PAB-BASE RC14**, sheets dated 2025-02-11, 11 sheets. `BASE-MINI-RC04.pdf` = **FMUV5X-BASE-MINI RC04** (2022-04). `Pixhawk-FC-Module-REV8.stp` file date 2024-07-26. `pixhawk6x-REV8-basev2-A-rc08.stp` is the module + v2A baseboard assembly | Block inventory and sheet titles of the reference design; confirmation that the IO MCU is a baseboard STM32F103; Ethernet PHY LAN8742AI on sheet 10 "Ethernet 100Base-TX"; baseboard EEPROM on I2C3 `0x51` (sheet 11); official reference schematic exists for v2 (RC14) and Mini (RC04); **carrier-top-view connector positions** (X1 at +10.9 mm, X2 at −15.0 mm from module PCB centre) read from the 3D assembly | Primary vendor reference design; inspected locally to write this repo; **not redistributed** — use the official download link. Sheet-level details summarized here have not been independently re-derived circuit-by-circuit |
| 2026-12-25 | **PX4 Guide**: [Holybro Pixhawk 6X](https://docs.px4.io/main/en/flight_controller/pixhawk6x.html), [6X Pro](https://docs.px4.io/main/en/flight_controller/pixhawk6x_pro.html), [6X-RT](https://docs.px4.io/main/en/flight_controller/pixhawk6x-rt.html), [PAB & carriers](https://docs.px4.io/main/en/flight_controller/pixhawk_autopilot_bus.html) (raw Markdown from `PX4/PX4-user_guide`) | main branch, accessed 2026-12-25 | Product relationships, serial-port mapping, voltage ratings, debug-port pinout, firmware targets | Community-maintained documentation; partly stale for the 6X (see discrepancies below) |
| 2026-12-25 | **FortneyMFG hardware-viewer** (<https://github.com/FortneyManufacturingLLC/hardware-viewer>) | commit `b9ab67545dec26846c9c435db666ba8942b680e7`, 2026-12-23 | Viewer engine, CSS, template and builder copied into `viewer/` and rebranded for HawkWorks (`viewer/NOTICE`) | Original upstream source; GPL-3.0-only; FortneyMFG brand assets not copied |
| 2026-12-25 | **Rights review sources**: Holybro [Terms of Service](https://holybro.com/policies/terms-of-service), `docs.holybro.com` full-text export (`llms-full.txt`), metadata of the downloaded STEP/PDF files, [Pixhawk Standards licence text](https://github.com/pixhawk/Pixhawk-Standards) and [pixhawk/Hardware README](https://github.com/pixhawk/Hardware) | accessed 2026-12-25 | Findings recorded in [`rights.md`](rights.md): no open license found for Holybro CAD/schematics; Pixhawk Standards all rights reserved; Pixhawk open hardware (CC BY-SA 3.0) does not cover the 6X STEP files; viewer code GPL-3.0-only | Source texts read directly; a practical engineering review, **not legal advice** |

## Checksums of the inspected official files

These pin the exact revisions read while writing this repo. They are **not** checked in; hashes are SHA-256.

| File | SHA-256 |
|---|---|
| `DS-010 Pixhawk Autopilot Bus Standard.pdf` (v0.7.0) | `8fc3883e1aeade93efd15de1d2f9c3e75d3609eee9bd2ed279621ede4eb538cf` |
| `DS-012 Pixhawk Autopilot v6X Standard.pdf` | `a434add2e261b9c1de04218abcfd6606f48566c372cd596d9daba98c16791387` |
| `DS-009 Pixhawk Connector Standard.pdf` | `dbc6b94e0367ef0700f3ae2ed5958fd00e8938435a12c7cf528a772ec1a5bbdb` |
| `PAB-BASE-V2.pdf` (PAB-BASE RC14) | `a204f9a0d0d4ac7a9b19cde3b91a0c6d550b14f5b60e5ca785937dea7a6eee5a` |
| `BASE-MINI-RC04.pdf` | `153fba0ea9b76a3b3f0de4e5c502cc05c4258c9220f40e992e004d41b8cf6429` |
| `Pixhawk-FC-Module-REV8.stp` | `35e0f9a073a2d3540bbb7e1ec4e42b3191b83aef495cf7f7b0bc2ff97c15954a` |
| `pixhawk6x-REV8-basev2-A-rc08.stp` | `0610fa7762f88b5eb867647702c6a34bd2f6fe98ff04c158efb860ad077ac11c` |
| `Pixhawk-Standard-Base-v2B.step` | `c8d254c62c2e3341152486d1e74f16c19a289763579f96cbb0ddf8f4d374ebde` |

GitHub and Holybro can update files behind a URL; if a checksum no longer matches, treat the source as a new revision and re-read the affected sections.

## What is original work in this repo

- The [carrier-top-view diagram](images/pab_carrier_top_view.png) and its generator (`tools/make_geometry_diagram.py`) are original to this repo. The dimensions come from the DS-010/DS-012 drawings; the carrier-top-view orientation was derived from the official assembly STEP as described in [`pab-interface.md`](pab-interface.md#reading-the-datasheet-drawings-without-getting-mirrored).
- The pinout CSVs under `reference/` are transcriptions of the DS-010 tables (signal names kept verbatim) with an added grouping column.
- The prose, summaries, checklists and open questions are original.
- The 3D viewer models (`models/*.glb`) are **first-party simplified geometry** generated by `tools/generate_viewer_models.py` from the published dimensions listed above. They are not derived from Holybro's STEP files (see [`rights.md`](rights.md)).
- The HawkWorks viewer wordmark and favicon (`viewer/brand/`) are original first-party marks made for this fork.
- `viewer/app.js`, `viewer/app.css`, `viewer/template.html`, `viewer/build_viewer.py` and `viewer/LICENSE` are a modified copy of FortneyMFG's GPL-3.0-only hardware-viewer; see `viewer/NOTICE` for the source commit and changes.

No Pixhawk Standards PDFs, Holybro schematics, Holybro CAD files or Holybro images are redistributed in this repository.

## 3D model provenance

- The viewer's 3D geometry is generated from `reference/pab_module_geometry.json` plus the module-height figure (14.6 mm) and module-plug lengths (21.52 / 11.52 mm) from DS-010. It does **not** consume the Holybro STEP files.
- The official assembly STEP `pixhawk6x-REV8-basev2-A-rc08.stp` was used earlier only to verify connector X positions as factual measurements (+10.9 mm / −15.0 mm from the module PCB centre). No geometry, meshes, textures or drawings were taken from it.
- The 38.8 × 31.8 mm case envelope and 36.00 × 29.00 mm PCB come from DS-010 / DS-012; the 14.6 mm module height comes from Holybro's current specification table.
- Model shapes (rounded slabs, hexagonal standoffs, connector bodies with two gold contact strips, microSD slot indicator, generic 74 × 48 mm demo carrier) are visual simplifications, not certified mechanical CAD.

## Known unresolved / unverified items

- No physical 6X module, baseboard, or aircraft has been inspected.
- Pin-1 end and odd/even column orientation on the carrier top view are **derived by mirroring** the datasheet bottom view; they are not independently hardware-verified.
- DF40 land patterns have not been checked against the Hirose datasheet.
- Loose ends in the public sources:
  - PX4's 6X page still shows an older sensor set and an "STM32F100" IO processor, and says the 6X has an "integrated Microchip Ethernet PHY"; Holybro's current spec lists Rev 8 sensors / STM32F103, and the official schematic puts the LAN8742AI PHY on the baseboard.
  - DS-010 mentions an Altium footprint in a "support files folder" that is not in the public Pixhawk-Standards repository.
  - DS-010's own R1/R2 example values (schematic p. 13: R1 = 442 kΩ, R2 = 24.9 kΩ) are DS-019 config 1, which DS-019 already assigns to "v5x base without px4io". **Do not copy the DS-010 example divider values for new hardware** — use the EEPROM-ID route and request a board ID.
  - Baseboard v2 dimensions in Holybro's table (52.4 × 103.4 × 16.7 mm) should be confirmed against the exact board revision or a physical sample.

## Corrections

If you find something wrong, open an issue or pull request with the correction and how you know. Correct, don't erase: keep the old statement and add the correction with a date.
