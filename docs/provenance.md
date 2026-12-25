# Provenance

This page records where each part of this repository came from and how far it can be trusted.

## Summary

**Compiled:** 2026-12-25. **Hardware verification:** none yet — no Pixhawk 6X module, baseboard, or HAWK WORKS aircraft was inspected or measured while writing this.

| Date | Source | Version / date of source | What was taken | Reliability |
|---|---|---|---|---|
| 2026-12-25 | **DS-010 *Pixhawk Autopilot Bus Standard***, `pixhawk/Pixhawk-Standards` (commit `a97a915`, 2026-03-16) | v0.7.0 ("Updated PAB Pinout to RC03") | PAB X1/X2 connector parts, A/B dimensions, full X1/X2 pinouts, mechanical drawing (module PCB, hole pattern, case limit), PCB layout guidelines, baseboard design examples, I2C pull-up note | Primary standard; **transcribed by reading the PDF text and drawings**, not yet hardware-verified |
| 2026-12-25 | **DS-012 *Pixhawk Autopilot v6X Standard***, same repo | v0.4.0 (2022-12-08) | FMUv6X architecture, mechanical design section (same module PCB/hole drawing as DS-010), sensor sets, MCU pin map | Primary standard; older than the current Rev 8 hardware, so sensor details superseded for current units by DS-019 + Holybro |
| 2026-12-25 | **DS-009 *Pixhawk Connector Standard***, same repo | v0.1.0 in revision table (PDF as published) | JST-GH connector series, external port signal definitions and levels, debug port (JST SM10B), analog power notes | Primary standard; stock-baseboard port pinouts cross-checked against Holybro's current port pages |
| 2026-12-25 | **DS-019 *Pixhawk versions and revisions*** (`DS-019 Pixhawk versions and revisions.md`), same repo | no version in file | HW_VER / HW_REV sensing, R1/R2 table, EEPROM logic, FMUv6X revision IDs, board-ID request process | Primary standard; authoritative for ID scheme; process details may change |
| 2026-12-25 | **Holybro Pixhawk 6X docs**: [overview](https://docs.holybro.com/autopilot/pixhawk-6x/overview), [technical specification](https://docs.holybro.com/autopilot/pixhawk-6x/technical-specification), [dimensions (Rev 8 current)](https://docs.holybro.com/autopilot/pixhawk-6x/dimensions/rev-8-current), [download](https://docs.holybro.com/autopilot/pixhawk-6x/download) | live pages / files accessed 2026-12-25 | Current 6X specs (processors, Rev 8 sensors, ratings, dimensions/mass), module CAD download links | Vendor current documentation; marketing-level for some interface statements; used before PX4 where they differ |
| 2026-12-25 | **Holybro baseboard docs**: [v2 ports](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-baseboard-v2-ports), [Mini ports](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-mini-baseboard-ports), [changelog](https://docs.holybro.com/autopilot/pixhawk-baseboards/baseboard-changelog), [baseboard download](https://docs.holybro.com/autopilot/pixhawk-baseboards/download) | live pages accessed 2026-12-25 | Port pinouts transcribed into [`baseboard-pinouts.md`](baseboard-pinouts.md); v1→v2 changes; links to reference schematics and 3D CAD | Vendor documentation; port tables transcribed by hand and **not yet checked against a physical board** |
| 2026-12-25 | **Holybro official files** downloaded from the baseboard download page and inspected locally (STEP/PDF files are not committed): `PAB-BASE-V2.pdf`, `BASE-MINI-RC04.pdf`, `Pixhawk-FC-Module-REV8.stp`, `pixhawk6x-REV8-basev2-A-rc08.stp`, `Pixhawk-Basemini-3D-simple.stp`, `Pixhawk-Standard-Base-v2B.step`, `base_v2a_mounting.stp`, `Pixhawk-Standard-Base-3D-simple.stp`, `pixhawk-module.stp` | `PAB-BASE-V2.pdf` = schematic **PAB-BASE RC14**, sheets dated 2025-02-11, 11 sheets. `BASE-MINI-RC04.pdf` = **FMUV5X-BASE-MINI RC04** (2022-04). `Pixhawk-FC-Module-REV8.stp` file date 2024-07-26. `pixhawk6x-REV8-basev2-A-rc08.stp` is the 6X REV8 module + Standard Baseboard v2A RC08 assembly | Block inventory and sheet titles of the reference design; confirmation that the IO MCU is a baseboard STM32F103; Ethernet PHY LAN8742AI on sheet 10 "Ethernet 100Base-TX"; baseboard EEPROM on I2C3 `0x51` (sheet 11); official reference schematic exists for v2 (RC14) and Mini (RC04); **carrier-top-view connector positions** (X1 at +10.9 mm, X2 −15.0 mm from module PCB centre) checked against the 3D assembly | Primary vendor reference design; sheet-level details summarized here have not been independently re-derived circuit-by-circuit. The PDF schematics and STEP files are **not committed**; since 2026-12-25 GLBs converted from `pixhawk6x-REV8-basev2-A-rc08.stp` and `Pixhawk-Basemini-3D-simple.stp` are published in the viewer (see 3D model provenance and [`rights.md`](rights.md)) |
| 2026-12-25 | **PX4 Guide**: [Holybro Pixhawk 6X](https://docs.px4.io/main/en/flight_controller/pixhawk6x.html), [6X Pro](https://docs.px4.io/main/en/flight_controller/pixhawk6x_pro.html), [6X-RT](https://docs.px4.io/main/en/flight_controller/pixhawk6x-rt.html), [PAB & carriers](https://docs.px4.io/main/en/flight_controller/pixhawk_autopilot_bus.html) (raw Markdown from `PX4/PX4-user_guide`) | main branch, accessed 2026-12-25 | Product relationships, serial-port mapping, voltage ratings, debug-port pinout, firmware targets | Community-maintained documentation; partly stale for the 6X (see discrepancies below) |
| 2026-12-25 | **FortneyMFG hardware-viewer** (<https://github.com/FortneyManufacturingLLC/hardware-viewer>) | commits `014feab` (brand override), `df68af6` + `7da2655` (`camera.auto_fit_controls`), `23ab760` (brand theme colours + `wordmark_width`, docs/schema) — all 2026-12-25 | Shared viewer used through the upstream reusable Pages workflow with manifest `brand` (wordmark, favicon, wordmark_width, theme) and `camera.auto_fit_controls`; the features were added upstream rather than forking. No viewer source is copied into this repo | Upstream GPL-3.0-only code, unmodified; FortneyMFG brand assets not used |
| 2026-12-25 | **HAWK WORKS `payload-standard`** (<https://github.com/viterbo-hawkworks/payload-standard>) | commit `33dd96d` (2026-12-25), `models/payload_standard.glb` SHA-256 `201808246a6a5c251afd3f5dfb5a93b1e46fbcc207600d838c9a59d7f4ec30e4` | Bottom Plate, Avionics Plate, sleeves, standoffs and M3 inserts read from the payload-standard GLB and re-framed into the viewer stack (`models/payload_standard_stack.glb`) | First-party HAWK WORKS work built from the recovered Fusion 360 export; placement on the stack is illustrative |
| 2026-12-25 | **Rights review sources**: Holybro [Terms of Service](https://holybro.com/policies/terms-of-service), `docs.holybro.com` full-text export (`llms-full.txt`), metadata of the downloaded STEP/PDF files, [Pixhawk Standards licence text](https://github.com/pixhawk/Pixhawk-Standards), [pixhawk/Hardware README](https://github.com/pixhawk/Hardware), upstream hardware-viewer NOTICE/TRADEMARKS/README | accessed 2026-12-25 | Findings recorded in [`rights.md`](rights.md): no open license found for Holybro CAD/schematics; Pixhawk Standards all rights reserved; Pixhawk open hardware (CC BY-SA 3.0) does not cover the 6X STEP files; viewer code GPL-3.0-only; FortneyMFG marks all rights reserved. After this review the custodian accepted the risk of using the official CAD (REV8 module + v2A and Mini baseboards) in the viewer and adopted the shared viewer with a brand override | Source texts read directly; a practical engineering review, **not legal advice** |
| 2026-12-25 | **Hirose DF40 catalog** `[DF40] Series Catalog` (Jan. 2025, 25 pp.) and **DF40 Series Guideline** `ETAD-H1015-00` (18 pp.), Hirose Electric; product page <https://www.hirose.com/en/product/series/DF40>. Files saved locally while researching the land pattern (not committed) | Catalog created 2025-01-16; guideline without version date in the file | *Recommended PCB Pattern* for DF40HC without retention tab (p. 10) and §1.2.1 of the guideline: 0.40 mm pitch, 0.20 × 0.70 mm pads, two columns at ±1.54 mm (outer span 3.78, inner gap 2.38 mm), terminal span B = 19.6 mm (100-pin) / 9.6 mm (50-pin), `Y = 0.92 mm MAX` mated-terminal keep-clear for 2.5–4.0 mm stacking; housing/dimension table (A = 22.6 / 12.6 mm) | Manufacturer datasheet facts; used for the KiCad DF40HC footprints in `kicad/Pixhawk6X.pretty/`; not yet checked on a physical board or against a fabricator's DFM |
| 2026-12-25 | **KiCad 8.0.4** (`kicad-cli` + bundled Python `pcbnew`), plus the installed standard KiCad symbol/footprint libraries | KiCad 8.0.4, Python 3.11.5 | Generated and validated the `kicad/` assets: `tools/generate_kicad_carriers.py` (pcbnew + kicad-cli netlist export) and `tools/check_kicad.py` (ERC, DRC with `--schematic-parity`, structural checks). The carrier schematics embed standard symbols (`Device:C`, `Connector_Generic:Conn_01x02` / `Conn_02x02_Odd_Even`, `Mechanical:MountingHole`); the carrier boards use standard footprints (`MountingHole:MountingHole_3.2mm_M3`, `Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical` / `PinHeader_2x02_P2.54mm_Vertical`, `Capacitor_SMD:C_0805_2012Metric` / `C_0603_1608Metric`). KiCad's official `Connector_Hirose_DF40` footprint layout was consulted as a cross-check only; no KiCad library file was copied into the `Pixhawk6X` library | Tool + standard library; the KiCad libraries are CC-BY-SA 4.0 with a design-use exception; the generated `kicad/` library is this repo's own content |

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
| `Pixhawk-Basemini-3D-simple.stp` | `974a8cd934da4c22b5d64bb4c74574fd79f2e93f3cada805195e8e35278c9631` |
| `Pixhawk-Standard-Base-v2B.step` | `c8d254c62c2e3341152486d1e74f16c19a289763579f96cbb0ddf8f4d374ebde` |
| `[DF40] Series Catalog` (Hirose, Jan. 2025; local file `catalog_avnet.pdf`) | `9c39f394ef30cec1613e24d6b91fcc89c9b8d5a34a548490353689944b19ca63` |
| `DF40 Series Guideline ETAD-H1015-00` (Hirose; local file `spec_100ds.pdf`) | `b4c563bc7d4d15af15cd2514679d50b52ba56f0c2d348478ce6ada0ae8485311` |

GitHub and Holybro can update files behind a URL; if a checksum no longer matches, treat the source as a new revision and re-read the affected sections.

## What is original work in this repo

- The [carrier-top-view diagram](images/pab_carrier_top_view.png) and its generator (`tools/make_geometry_diagram.py`) are original to this repo. The dimensions come from the DS-010/DS-012 drawings; the carrier-top-view orientation was derived from the official assembly STEP as described in [`pab-interface.md`](pab-interface.md#reading-the-datasheet-drawings-without-getting-mirrored).
- The pinout CSVs under `reference/` are transcriptions of the DS-010 tables (signal names kept verbatim) with an added grouping column.
- The prose, summaries, checklists and open questions are original.
- `viewer.json`, the model generator (`tools/generate_viewer_models.py`), the 2D diagram and the viewer docs are original.
- `models/payload_standard_stack.glb` is converted from first-party HAWK WORKS work in [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) (commit `33dd96d`).
- The brand assets in `assets/brand/` (HAWK WORKS wordmark/favicon/lockups/mascot, Viterbo University logos, banner) are supplied project branding; the HAWK WORKS and Viterbo University names and marks belong to their owners. No FortneyMFG brand assets were copied.
- The GPL-3.0-only viewer code embedded in `docs/index.html` and `exports/pixhawk-6x-viewer.html` is unmodified upstream FortneyMFG hardware-viewer code obtained by the shared workflow; the license text is in `LICENSES/GPL-3.0-only.txt`.
- The KiCad library (`kicad/Pixhawk6X.pretty/`, `kicad/Pixhawk6X.kicad_sym`) and the two plain carrier projects in `kicad/carriers/` are generated by `tools/generate_kicad_assets.py` and `tools/generate_kicad_carriers.py` from this repo's pinout CSVs, [`pab_module_geometry.json`](../reference/pab_module_geometry.json) and the published Hirose DF40 land-pattern dimensions. No third-party KiCad footprint or symbol file is copied into the `Pixhawk6X` library; the KiCad standard symbols/footprints used by the carrier projects live in the user's KiCad installation. `reports/kicad-validation.json` and `docs/images/kicad-*.png` are generated by `tools/check_kicad.py` and `tools/render_kicad_previews.py`.
- `models/pixhawk6x_module_rev8.glb`, `models/pab_baseboard_v2a_rc08.glb` and `models/pab_baseboard_mini.glb` are **not** original work: they are converted from Holybro's official STEP files (see below and [`rights.md`](rights.md)).

No Pixhawk Standards PDFs, Holybro schematic PDFs, Holybro STEP files or Holybro images are committed. The vendor-derived files are the three official-CAD GLBs listed above, published in the viewer under the custodian's accepted risk.

## 3D model provenance

**Official Holybro CAD (used without an explicit license; risk accepted — [`rights.md`](rights.md))**

- **Sources (not committed):**
  - `pixhawk6x-REV8-basev2-A-rc08.stp` — SHA-256 `0610fa7762f88b5eb867647702c6a34bd2f6fe98ff04c158efb860ad077ac11c`; 6X REV8 module + Standard Baseboard v2A RC08.
  - `Pixhawk-Basemini-3D-simple.stp` — SHA-256 `974a8cd934da4c22b5d64bb4c74574fd79f2e93f3cada805195e8e35278c9631`; Mini Baseboard "3D simple" model.
  - Both downloaded 2026-12-25 from <https://docs.holybro.com/autopilot/pixhawk-baseboards/download>.
- **Conversion:** `tools/generate_viewer_models.py` (CadQuery/OCP XCAF + pygltflib) reads the official assembly's two top-level components (6 baseboard solids + 125 module solids) and the Mini Baseboard's named components, tessellates at 0.15 mm / 0.45 rad, vertex-clusters solids over 3000 triangles at a 0.35 mm grid, assigns HAWK WORKS colours and writes indexed, flat-shaded GLBs in the shared stack frame (official assembly frame, Y up, metres; module PCB centre at X = +3.0 mm, Z = 0).
  - **Module:** `models/pixhawk6x_module_rev8.glb` — 3.45 MB, 53,190 triangles; nodes `pixhawk6x_module` → `module_case`, `module_pcb`, `module_pab_plugs`, `module_details`.
  - **Standard Baseboard v2A RC08:** `models/pab_baseboard_v2a_rc08.glb` — 1.86 MB, 33,983 triangles; nodes `pab_baseboard_v2a` → `baseboard_case`, `baseboard_pcb`, `baseboard_ports`. **Baseboard solid index 1** (a loose thin flat piece, 1.1 × 23.3 × 18.6 mm, hanging about 20 mm below the board — the "ribbon-like tab") is **excluded** from the GLB.
  - **Mini Baseboard:** `models/pab_baseboard_mini.glb` — 0.64 MB, 11,696 triangles; nodes `pab_baseboard_mini` → `mini_case`, `mini_pcb`, `mini_ports`. Rotated 180° about Y and shifted +1.7 mm X / +0.16 mm Y so its DF40 receptacles sit under the module plugs (X1 100-pin at X = +13.9 mm, X2 50-pin at X = −12.0 mm) with the 3.0 mm gap.
- **Colours:** neither STEP file contains usable colour data; all colours are HAWK WORKS' own palette (metal greys, dark green PCBs, gold for the PAB link and Mini receptacles, neutral small-part tones). They are not Holybro colours.
- **Rights:** the Holybro STEP files have no license statement. The three GLBs are derivatives used **without explicit permission**, at the interim custodian's discretion, and are not licensed open-hardware material. Removal plan and permission-request template are in [`rights.md`](rights.md).

**HAWK WORKS Payload Standard (first-party)**

- `models/payload_standard_stack.glb` — 1.17 MB, 24,428 triangles; nodes `payload_standard` → `bottom_plate`, `avionics_plate`, `sleeves`, `standoffs`, `m3_inserts`.
- Read from `payload-standard/models/payload_standard.glb` (SHA-256 `201808246a6a5c251afd3f5dfb5a93b1e46fbcc207600d838c9a59d7f4ec30e4`, payload-standard commit `33dd96d`) and transformed into the stack frame: `(gx, gy, gz) m → (gz + 3.0, gy − 20.0, −gx) mm`. The Avionics Plate top (z = 14 mm in the payload frame) lands at stack Y = −6.0 mm, the bottom of the baseboard; the module PCB footprint lines up with the plate's Ø6 access holes at (±12.2, ±15.7) mm. This placement is **illustrative**; mounting method TBC.
- The Payload Standard model was built by `payload-standard/tools/generate_viewer_model.py` from the recovered Fusion 360 geometry (`payload-standard/cad/`), not by this repo's generator.

**Viewer build outputs:** `docs/index.html` and `exports/pixhawk-6x-viewer.html` — about 9.7 MB (four embedded GLBs + viewer CSS/JS).

**Superseded first-party model:** the first version of the viewer used simplified first-party geometry and a local viewer fork; both were removed from `main` on 2026-12-25 (ADR 0002 superseded by ADR 0003) and remain in git history at commit `5015cbd`.

## Known unresolved / unverified items

- No physical 6X module, baseboard, or aircraft has been inspected.
- Pin-1 end and odd/even column orientation on the carrier top view are **derived by mirroring** the datasheet bottom view; they are not independently hardware-verified. The KiCad footprints, symbols and plain carriers inherit this caveat (pin 1 bottom-right, odd pins up the +X column).
- DF40 land patterns are now taken from the Hirose DF40 catalog and guideline and implemented in `kicad/Pixhawk6X.pretty/` (validated only in KiCad 8.0.4: ERC/DRC and structural checks). They have not been checked against a fabricator's DFM, a solder-paste stencil or a physical solder joint, and no carrier board has been fabricated.
- Loose ends in the public sources:
  - PX4's 6X page still shows an older sensor set and an "STM32F100" IO processor, and says the 6X has an "integrated Microchip Ethernet PHY"; Holybro's current spec lists Rev 8 sensors / STM32F103, and the official schematic puts the LAN8742AI PHY on the baseboard.
  - DS-010 mentions an Altium footprint in a "support files folder" that is not in the public Pixhawk-Standards repository.
  - DS-010's own R1/R2 example values (schematic p. 13: R1 = 442 kΩ, R2 = 24.9 kΩ) are DS-019 config 1, which DS-019 already assigns to "v5x base without px4io". **Do not copy the DS-010 example divider values for new hardware** — use the EEPROM-ID route and request a board ID.
  - Baseboard v2 dimensions in Holybro's table (52.4 × 103.4 × 16.7 mm) should be confirmed against the exact board revision or a physical sample.

## Corrections

If you find something wrong, open an issue or pull request with the correction and how you know. Correct, don't erase: keep the old statement and add the correction with a date.
