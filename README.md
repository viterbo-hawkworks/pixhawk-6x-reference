<div align="center">
  <img src="assets/brand/banner.png" alt="Pixhawk 6X Reference — HAWK WORKS engineering reference" width="100%">
</div>

# Pixhawk 6X Reference

**Status: REFERENCE COMPILED from public official sources on 2026-12-25. Not yet checked against HAWK WORKS hardware.** The exact Pixhawk 6X variant, module revision, baseboard and firmware used on HW-610 / HW-620 / HW-630 are **TBC**.

> **Part of HAWK WORKS.** This repository is part of Viterbo University's **HAWK WORKS** drone and avionics project stream. HAWK WORKS — *Holistic Alliances Whose Knowledge Will Offer Resources for Kickstarting Success* — is Viterbo's interdisciplinary innovation and capstone program; read [the program story](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/name-origin.md) and the [brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md).

This repository is the shared reference for designing a **custom carrier for the Pixhawk 6X**. It collects, in one place, what the Pixhawk standards and Holybro's official documentation say about:

- the **Pixhawk 6X module** (Holybro, FMUv6X): variants, revisions, sensors, ratings;
- the **Pixhawk Autopilot Bus (PAB)**: the 100-pin + 50-pin board-to-board interface a carrier has to provide, with full X1/X2 pinouts and mechanical placement;
- the **baseboard blocks** a PAB carrier needs: power inputs and power-path selector, current-limited 5 V switches, baseboard ID, the IO/RC MCU, Ethernet PHY, CAN, debug and port connectors;
- where to download **Holybro's official reference schematics and 3D CAD**, and the port pinouts of the stock Standard and Mini baseboards;
- reusable **KiCad footprints, schematic symbols and three reference plain carriers** — X1-only, full X1+X2, and an **Avionics-Plate-shaped** one (power/ground hookup only) generated from that interface data — see [`docs/kicad.md`](docs/kicad.md) and the [3D viewer](#3d-viewer).

It is a **reference, not a carrier design**. The unfinished HAWK WORKS carrier PCB is [`avionics-plate`](https://github.com/viterbo-hawkworks/avionics-plate); this repo is where the interface facts behind that design are gathered, along with the KiCad library and plain reference carriers it can start from. Nothing here is fabrication-ready or hardware-validated.

## 3D viewer

[![HAWK WORKS Pixhawk 6X carrier reference viewer](docs/images/viewer-hero.png)](https://viterbo-hawkworks.github.io/pixhawk-6x-reference/)

**[Open the live viewer →](https://viterbo-hawkworks.github.io/pixhawk-6x-reference/)** · self-contained offline copy: [`exports/pixhawk-6x-viewer.html`](exports/pixhawk-6x-viewer.html)

A configurable 3D reference built from the **official Holybro CAD**, the **HAWK WORKS Payload Standard** model and the **HAWK WORKS KiCad reference carriers**:

- **Flight controller on/off** — show the Pixhawk 6X module (REV8) on its own or hide it to inspect the board underneath.
- **Baseboard / carrier under the 6X** — switch between the official **Standard Baseboard v2A (RC08)** and **Mini Baseboard**, choose *No baseboard*, or seat the 6X on one of the HAWK WORKS **KiCad reference carriers**: the plain X1 carrier, the plain full-PAB carrier, or the **Avionics-Plate-shaped carrier**. Presets *KiCad X1*, *KiCad PAB* and *KiCad Avionics Plate* set these up (uncheck the flight controller to inspect a carrier on its own).
- **Payload Standard stack** — add the recovered **Bottom Plate + Avionics Plate** (with sleeves, standoffs and inserts from [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard)) under the 6X. The top plate is not recovered yet; airframe frames can be added the same way when their models exist.
- **Explode module** slider, quick presets (*6X + v2A*, *6X + Mini*, *6X only*, *v2A only*, *Stack + 6X*, *Plates only*, *KiCad X1*, *KiCad PAB*, *KiCad Avionics Plate*), and click-to-inspect cards for every part. Colours are HAWK WORKS' own (the Holybro STEP files carry none); the ribbon-like flat tab hanging below the baseboard in the vendor CAD is excluded. The KiCad carrier models are generated from this repo's own `kicad/carriers/` boards.

![KiCad Avionics-Plate-shaped carrier with the Pixhawk 6X in the 3D viewer](docs/images/viewer-kicad-avionics.png)

The viewer is themed in Viterbo Navy and Red with the V-Hawk mascot. Its code is the **unmodified shared FortneyMFG `hardware-viewer`**, built by its reusable GitHub Pages workflow — no fork — using per-project manifest `brand` overrides (wordmark, favicon, wordmark width, theme colours). The rights review (including the risk accepted on Holybro's unlicensed CAD and the removal plan) is in [`docs/rights.md`](docs/rights.md). Model, build and branding notes: [`docs/viewer.md`](docs/viewer.md).

## KiCad library and reference carriers

[`kicad/`](kicad/) holds a generated **KiCad 8** library and **three power/ground-only reference plain carriers** that downstream projects — first of all [`avionics-plate`](https://github.com/viterbo-hawkworks/avionics-plate) — can drop into a carrier design. The full guide (orientation contract, library reference, how to add it to a project, limits, validation) is [`docs/kicad.md`](docs/kicad.md); all three carriers also appear in the [3D viewer](#3d-viewer).

| Asset | What it contains |
|---|---|
| [`kicad/Pixhawk6X.pretty/`](kicad/Pixhawk6X.pretty/) | **6 footprints**, all in carrier top view (microSD left, X1 right at +10.90 mm, X2 left at −15.00 mm, pin 1 bottom-right): Hirose **DF40HC(3.0)** land patterns for **X1** (100-pin) and **X2** (50-pin) built from the Hirose recommended PCB pattern; the full-PAB composite **`Pixhawk6X_Carrier_Module`** (X1 + X2 pads, four grounded M2 holes, 36 × 29 mm PCB outline, 38.8 × 31.8 mm case envelope); the X1-only **`Pixhawk6X_Carrier_Module_X1`**; a grounded M2 hole footprint; and a 3.0 mm NPTH M3 hole for the Avionics Plate cardinal points |
| [`kicad/Pixhawk6X.kicad_sym`](kicad/Pixhawk6X.kicad_sym) | **5 symbols** — `Pixhawk6X_X1`, `Pixhawk6X_X2`, `Pixhawk6X_Carrier_Module`, `Pixhawk6X_Carrier_Module_X1`, `Pixhawk6X_MountingHole` — with the DS-010 signal names as pin names and matching default footprints |
| [`kicad/carriers/pixhawk6x-plain-x1/`](kicad/carriers/pixhawk6x-plain-x1/) | **Plain X1 carrier** — 62 × 46 mm, 2 layers, X1-only module footprint, 1×02 5 V header, 10 µF cap, GND pours. +5V 6 pins / GND 35 pins / 67 no-connect |
| [`kicad/carriers/pixhawk6x-plain-pab/`](kicad/carriers/pixhawk6x-plain-pab/) | **Plain full-PAB carrier** — 62 × 46 mm, 2 layers, X1 + X2 module footprint, 2×02 5 V header, 10 µF + 100 nF caps, GND pours on every X1/X2 GND pad. +5V 8 / GND 51 / 103 no-connect; X2 signals unrouted |
| [`kicad/carriers/pixhawk6x-plain-avionics-plate/`](kicad/carriers/pixhawk6x-plain-avionics-plate/) | **Avionics-Plate-shaped plain carrier** — a 210 × 210 mm rounded 45° diamond (R5 tips) matching the Payload Standard Avionics Plate outline, with its two wire cut-outs (35 × 15 ellipse at plate (0, +80) mm; 50 × 20 R5 slot at (0, −55) mm), four 3.0 mm M3 cardinal holes, a 3.0 mm reference PCB thickness, and the full-PAB 6X footprint at the plate centre **rotated −90°** so the module's grounded M2 holes sit on the plate's (±12.2, ±15.7) mm access-hole pattern. +5V 8 / GND 51 / 103 no-connect |

<a href="docs/images/kicad-plain-avionics-plate-pcb.png"><img src="docs/images/kicad-plain-avionics-plate-pcb.png" alt="KiCad Avionics-Plate-shaped plain carrier" width="460" align="right" hspace="16" vspace="4"></a>

**KiCad 8.0.4 validation:** all three carriers are **ERC-clean and DRC-clean** (`--severity-all --schematic-parity`: 0 violations, 0 unconnected items, 0 parity issues); `tools/check_kicad.py` passes **120/120 checks** (footprints, symbols, ERC, netlist, DRC, board structure, carrier GLB) — see [`reports/kicad-validation.json`](reports/kicad-validation.json).

**What they are not:** power/ground hookup and placement references only. They have **no** power path, protection, baseboard-ID EEPROM, USB, debug connector, IO MCU, Ethernet PHY, CAN transceivers, RC input, PWM connectors or signal routing, and they are **not hardware-validated** — confirm pin-1 orientation and standoff fit on a physical 6X before fabrication. The Avionics-Plate-shaped carrier's Ø6 access holes are replaced by the 6X's own grounded holes and the plate's stock-baseboard Ø2 holes are omitted; whether the `avionics-plate` PCB replaces the mechanical plate or stacks on it is still open.

More previews: [`kicad-plain-x1-pcb.png`](docs/images/kicad-plain-x1-pcb.png), [`kicad-plain-pab-pcb.png`](docs/images/kicad-plain-pab-pcb.png), [`kicad-plain-avionics-plate-sch.png`](docs/images/kicad-plain-avionics-plate-sch.png); PCB and schematic previews for every carrier are in [`docs/images/`](docs/images/).

Regenerate everything from `reference/` with `tools/generate_kicad_assets.py`, `tools/generate_kicad_carriers.py` (KiCad's bundled Python), `tools/check_kicad.py` and `tools/generate_kicad_carrier_glb.py` — see [`docs/kicad.md`](docs/kicad.md).

<br clear="right">

## Read this first: the 6X is two boards

The Pixhawk 6X is a **System-on-Module (SoM)** design. It is split into:

1. the **FMU module** (STM32H7/H7 series MCU, sensors, vibration isolation, USB-C, microSD, metal case), and
2. a **baseboard** that the module plugs into through two Hirose DF40 board-to-board connectors, **PAB X1 (100-pin, mandatory)** and **PAB X2 (50-pin, optional)**.

Most of what an aircraft needs is on the **baseboard**, not in the module: the 5 V power path, the current-limited 5 V peripheral supplies, the baseboard ID, CAN transceivers, the Ethernet PHY, the 8 "MAIN OUT" PWM channels and their STM32F103 IO processor, and RC input decoding.

So **"a custom carrier for the Pixhawk 6X" means designing a PAB baseboard** (or a purely mechanical plate under a stock 6X + baseboard). Start with [`docs/carrier-design.md`](docs/carrier-design.md); the electrical contract is in [`docs/pab-interface.md`](docs/pab-interface.md).

## Quick facts

| Item | Value | Source |
|---|---|---|
| Autopilot standard | Pixhawk Autopilot **FMUv6X** (DS-012), built on the **Pixhawk Autopilot Bus** (DS-010) | DS-010, DS-012 |
| Module PCB | **36.00 × 29.00 mm**, R2.30 corners, 4× Ø2.00 mm grounded mounting holes on a **31.40 × 24.40 mm** pattern (2.30 mm in from each edge) | DS-010 / DS-012 mechanical drawing; checked against Holybro 3D CAD |
| Module with case | **38.8 × 31.8 × 14.6 mm**, 23 g (Holybro current specification) | Holybro docs |
| Carrier-side receptacles | **X1:** Hirose `DF40HC(3.0)-100DS-0.4V(58)` · **X2:** Hirose `DF40HC(3.0)-50DS-0.4V(51)` | DS-010 |
| Module-side plugs | **X1:** `DF40C-100DP-0.4V(51)` · **X2:** `DF40C-50DP-0.4V(51)` | DS-010 |
| Mated board-to-board spacing | **3.00 mm** | DS-010 |
| Main power input | `VDD_5V_IN` on X1 pins **49, 51, 53, 55**; max input **6 V** | DS-010 pinout; Holybro docs |
| Normal supply ranges | POWER1/POWER2 **4.9–5.5 V**, USB **4.75–5.25 V**; servo rail `VDD_SERVO` **0–36 V** | Holybro / PX4 docs |
| Port 5 V budget | TELEM1 + GPS2: **1.5 A** limiter; all other ports combined: **1.5 A** limiter | Holybro docs |
| FMU PWM on PAB | `FMU_CH1`–`FMU_CH8` on X1, `FMU_CH9`–`FMU_CH12` on X2 (3.3 V logic) | DS-010 pinout |
| IO ("MAIN OUT") PWM | 8 × `IO_CH1`–`IO_CH8` from a **baseboard** STM32F103 IO MCU — *not* part of the 6X module | Holybro reference schematic |
| Baseboard ID | `HW_VER_SENSE` / `HW_VER_REV_DRIVE` (X1 pins 27 / 25); new baseboards must use the **EEPROM ID** scheme | DS-019 |

## What is in this repository

| Path | Contents |
|---|---|
| [`docs/pixhawk-6x.md`](docs/pixhawk-6x.md) | The 6X module: variants, revisions, sensors, ratings, serial-port map, source discrepancies |
| [`docs/pab-interface.md`](docs/pab-interface.md) | PAB connectors, mechanical placement (carrier top view), full X1/X2 pinouts, PCB layout rules, power and baseboard-ID rules |
| [`docs/carrier-design.md`](docs/carrier-design.md) | What a custom carrier involves: block list, IO MCU question, official reference files, checklist |
| [`docs/kicad.md`](docs/kicad.md) | KiCad footprints, symbols and reference plain carriers: orientation contract, library reference, usage in another project, limits, validation |
| [`kicad/`](kicad/) | KiCad 8 footprint library (`Pixhawk6X.pretty/`: X1, X2, composite module, X1-only composite, grounded M2 hole, 3.0 mm NPTH M3 hole), symbol library (`Pixhawk6X.kicad_sym`), and three ERC/DRC-clean reference plain carrier projects under [`kicad/carriers/`](kicad/carriers/) — `pixhawk6x-plain-x1`, `pixhawk6x-plain-pab` and the Avionics-Plate-shaped `pixhawk6x-plain-avionics-plate` (+5 V and GND only) |
| [`reports/kicad-validation.json`](reports/kicad-validation.json) | Latest KiCad validation result from `tools/check_kicad.py` (KiCad 8.0.4: 120/120 checks; ERC 0; DRC 0 violations / 0 unconnected / 0 parity issues for all three carriers; carrier GLB bounds) |
| [`docs/baseboard-pinouts.md`](docs/baseboard-pinouts.md) | Port pinouts of Holybro's stock Standard Baseboard v2 and Mini Baseboard, for port-level planning |
| [`docs/viewer.md`](docs/viewer.md) | 3D viewer guide: what the official-CAD model shows, node names, rebuild commands, branding and limitations |
| [`docs/rights.md`](docs/rights.md) | Rights review: Holybro CAD risk and removal plan, Pixhawk Standards, shared viewer + brand override, GPL-3.0-only |
| [`docs/open-questions.md`](docs/open-questions.md) | What must be confirmed before committing to a carrier design |
| [`docs/provenance.md`](docs/provenance.md) | Every source, its version/date, and how reliable it is |
| [`docs/decisions/`](docs/decisions/) | Why this repository exists (ADR 0001), the superseded first-party-model decision (ADR 0002), official CAD + shared viewer (ADR 0003), the multi-baseboard / payload-stack configuration (ADR 0004), the KiCad library + reference plain carriers (ADR 0005) and the Avionics-Plate-shaped carrier + KiCad carriers in the viewer (ADR 0006) |
| [`docs/images/pab_carrier_top_view.png`](docs/images/pab_carrier_top_view.png) | Carrier-top-view placement diagram of the module footprint and PAB connectors |
| [`docs/images/viewer-hero.png`](docs/images/viewer-hero.png), [`viewer-stack.png`](docs/images/viewer-stack.png), [`viewer-kicad-avionics.png`](docs/images/viewer-kicad-avionics.png), [`viewer-kicad-x1.png`](docs/images/viewer-kicad-x1.png), [`viewer-kicad-pab.png`](docs/images/viewer-kicad-pab.png) | Screenshots of the 3D viewer: module exploded off the v2A baseboard, Payload Standard stack, and the three KiCad reference carriers |
| [`docs/images/kicad-plain-x1-pcb.png`](docs/images/kicad-plain-x1-pcb.png), [`kicad-plain-pab-pcb.png`](docs/images/kicad-plain-pab-pcb.png), [`kicad-plain-avionics-plate-pcb.png`](docs/images/kicad-plain-avionics-plate-pcb.png) (+ `-sch.png` for each) | PCB and schematic previews of the three reference plain carriers |
| [`assets/brand/`](assets/brand/) | HAWK WORKS brand kit: banner, stacked lockups, V-Hawk mascot, viewer wordmark/favicon, Viterbo University signatures — supplied to the viewer through the manifest `brand` override |
| [`docs/index.html`](docs/index.html) | Built live viewer (single self-contained page served by GitHub Pages) |
| [`viewer.json`](viewer.json) | Viewer manifest: `brand` (theme/wordmark), configurable controls and presets, conditional layers, explode setting, inspector cards |
| [`models/pixhawk6x_module_rev8.glb`](models/pixhawk6x_module_rev8.glb) | Official-CAD GLB: Pixhawk 6X module REV8 (3.4 MB) |
| [`models/pab_baseboard_v2a_rc08.glb`](models/pab_baseboard_v2a_rc08.glb) | Official-CAD GLB: Standard Baseboard v2A RC08, loose flat tab excluded (1.9 MB) |
| [`models/pab_baseboard_mini.glb`](models/pab_baseboard_mini.glb) | Official-CAD GLB: Mini Baseboard, aligned to the module PAB plugs (0.6 MB) |
| [`models/payload_standard_stack.glb`](models/payload_standard_stack.glb) | HAWK WORKS Payload Standard stack (Bottom Plate, Avionics Plate, sleeves, standoffs, inserts) in the viewer frame, from [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) (1.2 MB) |
| [`models/kicad_plain_carriers.glb`](models/kicad_plain_carriers.glb) | First-party GLB generated from the three KiCad reference carriers (`kicad/carriers/`): nodes `kicad_carrier_x1`, `kicad_carrier_pab`, `kicad_carrier_avionics_plate` in the viewer stack frame (0.9 MB, 12,709 triangles) |
| [`exports/pixhawk-6x-viewer.html`](exports/pixhawk-6x-viewer.html) | Offline copy of the built viewer |
| [`reference/`](reference/) | Machine-readable X1/X2 pinout CSVs and module geometry JSON |
| [`tools/`](tools/) | 2D diagram generator, official-CAD viewer model generator, KiCad library/carrier generators, KiCad carrier GLB generator (`generate_kicad_carrier_glb.py`), consistency and KiCad checkers, preview renderer |
| [`LICENSES/GPL-3.0-only.txt`](LICENSES/GPL-3.0-only.txt) | License text for the GPL-3.0-only viewer code embedded in the built HTML |
| [`CHANGELOG.md`](CHANGELOG.md) | Version history |

## Official sources (download these)

These are the authoritative documents. They are **linked, not copied** into this repo.

- **Pixhawk Standards** — <https://github.com/pixhawk/Pixhawk-Standards>
  - DS-010 *Pixhawk Autopilot Bus Standard* v0.7.0 (PAB connectors, pinouts, mechanical, design examples)
  - DS-012 *Pixhawk Autopilot v6X Standard* v0.4.0 (FMUv6X)
  - DS-009 *Pixhawk Connector Standard* (JST-GH external ports, debug ports)
  - DS-019 *Pixhawk versions and revisions* (HW_VER/HW_REV resistor and EEPROM ID scheme)
- **Holybro Pixhawk 6X documentation** — <https://docs.holybro.com/autopilot/pixhawk-6x>
  - [Overview](https://docs.holybro.com/autopilot/pixhawk-6x/overview), [Technical Specification](https://docs.holybro.com/autopilot/pixhawk-6x/technical-specification), [Dimensions](https://docs.holybro.com/autopilot/pixhawk-6x/dimensions)
  - **[Download page](https://docs.holybro.com/autopilot/pixhawk-6x/download)** — module CAD files
- **Holybro baseboard reference & downloads** — <https://docs.holybro.com/autopilot/pixhawk-baseboards/download>
  - `PAB-BASE-V2.pdf` — PAB-BASE RC14 reference schematic, sheets 1–11 (the Standard Baseboard v2 full schematic)
  - `BASE-MINI-RC04.pdf` — Mini Baseboard reference schematic
  - `Pixhawk-FC-Module-REV8.stp`, `pixhawk6x-REV8-basev2-A-rc08.stp`, and other 3D STEP files
  - Port pinouts: [Baseboard v2 ports](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-baseboard-v2-ports), [Mini Baseboard ports](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-mini-baseboard-ports), [Baseboard changelog](https://docs.holybro.com/autopilot/pixhawk-baseboards/baseboard-changelog)
- **PX4 Guide** — [Holybro Pixhawk 6X](https://docs.px4.io/main/en/flight_controller/pixhawk6x.html), [Pixhawk Autopilot Bus & Carriers](https://docs.px4.io/main/en/flight_controller/pixhawk_autopilot_bus.html)

Full citations and access dates are in [`docs/provenance.md`](docs/provenance.md).

## Related HAWK WORKS repositories

- [`avionics-plate`](https://github.com/viterbo-hawkworks/avionics-plate) — the unfinished KiCad Pixhawk 6X carrier / avionics plate PCB (currently a recovery stub; design files not yet recovered)
- [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) — the recovered third-year payload standard, including the **Avionics Plate** (Part B): the geometry and open items the carrier has to fit on
- [`hw-61x`](https://github.com/viterbo-hawkworks/hw-61x), [`hw-62x`](https://github.com/viterbo-hawkworks/hw-62x), [`hw-63x`](https://github.com/viterbo-hawkworks/hw-63x) — class repos for the HW-610, HW-620 and HW-630 aircraft that used the Pixhawk 6X
- [HAWK WORKS Handbook](https://github.com/viterbo-hawkworks/hawkworks-handbook) — program context, naming, custody

## How to use this reference

1. Read [`docs/carrier-design.md`](docs/carrier-design.md) to understand what a carrier must contain and which decisions come first.
2. Treat [`docs/pab-interface.md`](docs/pab-interface.md), [`reference/pab_x1_pinout.csv`](reference/pab_x1_pinout.csv) and [`reference/pab_x2_pinout.csv`](reference/pab_x2_pinout.csv) as the pin-level contract.
3. For a carrier PCB, add the KiCad library in [`kicad/`](kicad/) (footprints + symbols) to your project and start from the reference plain carriers in [`kicad/carriers/`](kicad/carriers/) — including the **Avionics-Plate-shaped** carrier that follows the Payload Standard plate outline and hole pattern. Read [`docs/kicad.md`](docs/kicad.md) first for the orientation contract, pin-1 caveat and what the plain carriers deliberately leave out.
4. Download the official `PAB-BASE-V2.pdf` schematic and the 3D STEP files from the Holybro links above; the reference schematic is the worked example for almost every baseboard block.
5. Check [`docs/open-questions.md`](docs/open-questions.md) before choosing a variant, a connector footprint or firmware.
6. **Verify against a physical 6X module and the actual HAWK WORKS hardware before releasing any board** — including the KiCad footprints' pin-1 orientation and standoff fit. Nothing here has been bench-checked yet.

## Licensing and trademarks

- **This repo's own content** (docs, reference data, 2D diagrams, generator scripts, `viewer.json`, `models/payload_standard_stack.glb` derived from `payload-standard`): **no license has been chosen yet**, consistent with the rest of the Viterbo HAWK WORKS organization until Viterbo and contributors decide.
- **HAWK WORKS and Viterbo University marks** in `assets/brand/` (banner, lockups, V-Hawk mascot, viewer wordmark/favicon, Viterbo University signatures): Viterbo University and HAWK WORKS trademarks used to identify the program. They are **not** licensed under an open license and are reconstructed from the 2021 Viterbo Brand Guidelines for this interim record; Viterbo Marketing and Communications should review the branding before handover. See the [HAWK WORKS brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md).
- **KiCad library, reference carriers and their 3D model** (`kicad/`, `models/kicad_plain_carriers.glb`): generated by this repo's scripts from published facts (Hirose DF40 land-pattern dimensions, Pixhawk Standards pin names, DS-010/DS-012 module geometry and the Payload Standard Avionics Plate outline). This is this repo's own content, with **no license chosen yet**. No third-party KiCad library file is copied; the carriers use standard KiCad symbols/footprints (`Device:C`, `Connector_Generic:Conn_01x02` / `Conn_02x02_Odd_Even`, `Mechanical:MountingHole`, `MountingHole:MountingHole_3.2mm_M3`, `Connector_PinHeader_2.54mm:PinHeader_*`, `Capacitor_SMD:C_0805_2012Metric` / `C_0603_1608Metric`), which come from the user's own KiCad installation. The footprint files carry no 3D model and contain no Holybro CAD; `models/kicad_plain_carriers.glb` is generated from the repo's own KiCad boards.
- **Viewer code:** built with the shared [FortneyMFG `hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer) via its reusable Pages workflow; no viewer code is copied here. The GPL-3.0-only viewer code embedded in `docs/index.html` and `exports/pixhawk-6x-viewer.html` is unmodified upstream code, licensed **GPL-3.0-only** ([`LICENSES/GPL-3.0-only.txt`](LICENSES/GPL-3.0-only.txt)). The FortneyMFG brand assets are not used; this repo supplies the Viterbo HAWK WORKS marks and theme through the manifest `brand` override.
- **Official CAD in the viewer:** `models/pixhawk6x_module_rev8.glb`, `models/pab_baseboard_v2a_rc08.glb` and `models/pab_baseboard_mini.glb` are converted from Holybro's official STEP files (`pixhawk6x-REV8-basev2-A-rc08.stp` and `Pixhawk-Basemini-3D-simple.stp`). Holybro's downloads carry no license, so these are used **without explicit permission**, at the interim custodian's discretion, with removal on request — see [`docs/rights.md`](docs/rights.md) for the risk record and removal plan. The original STEP/schematic PDFs are not committed.
- **Third-party material:** the Pixhawk Standards, Holybro documents/CAD and trademarks belong to their respective owners. This repo summarizes publicly documented facts and links to the originals where they are not part of the viewer model. `Pixhawk` is a registered trademark of the Pixhawk SIG / Dronecode Foundation; `Holybro` is a trademark of Holybro. This repository and its viewer are not affiliated with or endorsed by Holybro, the Pixhawk SIG, Dronecode or Fortney Manufacturing LLC.

The full rights review is in [`docs/rights.md`](docs/rights.md).

---

<p align="center">
  <img src="assets/brand/viterbo-university-logo.png#gh-light-mode-only" width="140" alt="Viterbo University">
  <img src="assets/brand/viterbo-university-logo-white.png#gh-dark-mode-only" width="140" alt="Viterbo University">
</p>
<p align="center">
  <sub><strong>HAWK WORKS</strong> · Holistic Alliances Whose Knowledge Will Offer Resources for Kickstarting Success<br>
  Viterbo University · La Crosse, Wisconsin · <a href="https://www.viterbo.edu/academics/college-engineering-letters-sciences/school-stem/hawk-works">Program page</a> · <a href="https://github.com/viterbo-hawkworks/hawkworks-handbook">Handbook</a> · <a href="https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md">Brand guide</a></sub>
</p>
