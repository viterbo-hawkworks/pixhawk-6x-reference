<div align="center">
  <img src="assets/brand/banner.png" alt="Pixhawk 6X Reference — HAWK WORKS engineering reference" width="100%">
</div>

# Pixhawk 6X Reference

**Status:** reference compiled from public sources on 2026-12-25. Not checked against HAWK WORKS hardware. The exact 6X variant, module revision, baseboard, and firmware used on HW-610 / HW-620 / HW-630 are **TBC**.

Part of Viterbo University's HAWK WORKS drone and avionics project stream. [Program story](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/name-origin.md) · [Brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md)

This repo collects what the Pixhawk standards and Holybro's documentation say about the **Pixhawk 6X module**, the **Pixhawk Autopilot Bus (PAB X1/X2)**, the baseboard blocks a carrier needs, and the stock baseboard pinouts. It also holds a generated KiCad 8 library and four reference carriers for downstream projects such as [`avionics-plate`](https://github.com/viterbo-hawkworks/avionics-plate): two plain 62 × 46 mm boards, a 210 × 210 mm Avionics-Plate-shaped **6X FMU breakout carrier**, and a **CM5 Avionics Plate** planning reference for a Raspberry Pi Compute Module 5. It is reference material, not a finished carrier design; nothing here is fabrication-ready or hardware-validated.

## 3D viewer

[![Pixhawk 6X reference viewer](docs/images/viewer-hero.png)](https://viterbo-hawkworks.github.io/pixhawk-6x-reference/)

[Open the viewer](https://viterbo-hawkworks.github.io/pixhawk-6x-reference/) · [Offline copy](exports/pixhawk-6x-viewer.html) · [Viewer notes](docs/viewer.md)

The viewer shows the Holybro Pixhawk 6X module on either stock baseboard or one of the KiCad reference carriers, with an optional Payload Standard stack from [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard). With the **KiCad Avionics Plate** carrier selected, ticking the stack makes the breakout board **replace the recovered Avionics Plate** and drop 8 mm onto the sleeves, with the 6X on top. A separate **KiCad CM5 Plate** preset shows a Raspberry Pi CM5 socket site on the same plate outline (no 6X). Controls for the flight controller, baseboard or carrier, and stack sit in the left column. Placement on the Avionics Plate is illustrative, not a fit check.

![KiCad Avionics-Plate-shaped carrier with the Pixhawk 6X](docs/images/viewer-kicad-avionics.png)

![KiCad Avionics Plate dropped onto the Payload Standard stack in place of the recovered Avionics Plate](docs/images/viewer-stack-kicad-plate.png)

![KiCad CM5 Avionics Plate](docs/images/viewer-kicad-cm5.png)

## KiCad library and reference carriers

[`kicad/`](kicad/) holds a generated KiCad 8 library and four reference carriers. The full guide, including port pinouts, the orientation contract and limits, is [`docs/kicad.md`](docs/kicad.md).

| Asset | Contents |
|---|---|
| [`kicad/Pixhawk6X.pretty/`](kicad/Pixhawk6X.pretty/) | Six footprints in carrier top view: Hirose DF40HC(3.0) land patterns for X1/CM5 (100-pin) and X2 (50-pin); composite `Pixhawk6X_Carrier_Module` (X1, X2, four grounded M2 holes, 36 × 29 mm PCB outline, 38.8 × 31.8 mm case envelope); X1-only `Pixhawk6X_Carrier_Module_X1`; grounded M2 hole; 3.0 mm NPTH M3 hole |
| [`kicad/Pixhawk6X.kicad_sym`](kicad/Pixhawk6X.kicad_sym), [`kicad/CM5.kicad_sym`](kicad/CM5.kicad_sym) | Five Pixhawk symbols (`Pixhawk6X_X1`, `Pixhawk6X_X2`, `Pixhawk6X_Carrier_Module`, `Pixhawk6X_Carrier_Module_X1`, `Pixhawk6X_MountingHole`) and two 100-pin CM5 socket symbols |
| [`kicad/carriers/pixhawk6x-plain-x1/`](kicad/carriers/pixhawk6x-plain-x1/) | Plain X1-only carrier, 62 × 46 mm, 2 layers. 5 V header, 10 µF cap, GND pours |
| [`kicad/carriers/pixhawk6x-plain-pab/`](kicad/carriers/pixhawk6x-plain-pab/) | Plain full-PAB carrier, 62 × 46 mm, 2 layers. 5 V header, 10 µF + 100 nF caps, GND pours on every X1/X2 ground pad; signals unrouted |
| [`kicad/carriers/pixhawk6x-avionics-plate/`](kicad/carriers/pixhawk6x-avionics-plate/) | **Avionics-Plate-shaped 6X FMU breakout carrier**, 210 × 210 mm, 4 layers, 3.0 mm. Full-PAB footprint rotated −90°; JST-GH/SH ports for GPS1, GPS2, TELEM1–3, UART4 & I2C, I2C, SPI, FMU Debug, FMU PWM OUT, RC IN (PPM), CAN1/2 (TJA1051T/3 + optional 120 Ω), servo VDD input, 5 V input, buzzer driver |
| [`kicad/carriers/cm5-avionics-plate/`](kicad/carriers/cm5-avionics-plate/) | **CM5 Avionics Plate** (planning reference), 210 × 210 mm, 2 layers, 3.0 mm. Raspberry Pi CM5 socket site (2× 100-pin DF40, 4× M2.5 holes), +5 V / GND only |

KiCad 8.0.4: all four carriers pass ERC and DRC with 0 violations, 0 unconnected items, and 0 schematic parity issues. `tools/check_kicad.py` passes 160/160 checks; results are in [`reports/kicad-validation.json`](reports/kicad-validation.json).

The plain carriers are power/ground hookups only. The **6X breakout carrier** wires the FMU's own PAB pins straight to stock-pinout ports and adds CAN transceivers and a buzzer driver, but it is still **not a complete PAB baseboard**: no IO MCU (so no I/O PWM/MAIN, IO debug or IO USB), no Ethernet PHY, USB, power path/protection, current-limited 5 V switches, baseboard ID EEPROM, 3.3 V regulator, ESD protection or level shifting; its `+5V` port pins are unfused and RC IN is PPM only. The **CM5 plate** is a socket-placement and +5 V feed reference only (no 3.3 V/1.8 V rails, data interfaces, ID EEPROM or sequencing). None of these has been built or checked on hardware: confirm pin-1 orientation, standoff fit and everything electrical on first articles. Both Avionics-Plate carriers replace the plate's Ø6 access holes with the module's own holes and omit the stock-baseboard Ø2 holes; whether the `avionics-plate` PCB replaces the mechanical plate or stacks on it is still open.

The CM5 socket placement follows Raspberry Pi's official [CM5 IO Board KiCad files](https://pip-assets.raspberrypi.com/categories/1098-design-files/documents/RP-008099-DD-1-CM5%20IO%20Board,%20revision%202,%20KiCAD%20files..zip) and the [CM5 datasheet](https://datasheets.raspberrypi.com/cm5/cm5-datasheet.pdf); the related upstream HAWK WORKS interface project is [`FortneyManufacturingLLC/CM4-CM5-Universal-Carrier`](https://github.com/FortneyManufacturingLLC/CM4-CM5-Universal-Carrier).

Regenerate the KiCad assets, carriers, validation report, previews, and carrier GLB with `tools/generate_kicad_assets.py`, `tools/generate_kicad_carriers.py`, `tools/check_kicad.py`, `tools/render_kicad_previews.py`, and `tools/generate_kicad_carrier_glb.py`. See [`docs/kicad.md`](docs/kicad.md).

## The 6X is two boards

The Pixhawk 6X is a System-on-Module design: an FMU module (STM32H7 MCU, sensors, USB-C, microSD, metal case) that plugs into a baseboard through two Hirose DF40 connectors, PAB X1 (100-pin, required) and PAB X2 (50-pin, optional).

Most aircraft connections live on the baseboard: the 5 V power path, current-limited 5 V peripheral supplies, baseboard ID, CAN transceivers, Ethernet PHY, the eight MAIN OUT PWM channels and their STM32F103 IO processor, and RC input decoding. A custom Pixhawk 6X carrier is therefore a PAB baseboard, or a mechanical plate under a stock 6X and baseboard. Start with [`docs/carrier-design.md`](docs/carrier-design.md); the electrical contract is in [`docs/pab-interface.md`](docs/pab-interface.md).

## Quick facts

| Item | Value | Source |
|---|---|---|
| Autopilot standard | Pixhawk Autopilot **FMUv6X** (DS-012), built on the **Pixhawk Autopilot Bus** (DS-010) | DS-010, DS-012 |
| Module PCB | **36.00 × 29.00 mm**, R2.30 corners, 4× Ø2.00 mm grounded mounting holes on a **31.40 × 24.40 mm** pattern (2.30 mm in from each edge) | DS-010 / DS-012; checked against Holybro 3D CAD |
| Module with case | **38.8 × 31.8 × 14.6 mm**, 23 g | Holybro docs |
| Carrier-side receptacles | **X1:** Hirose `DF40HC(3.0)-100DS-0.4V(58)` · **X2:** Hirose `DF40HC(3.0)-50DS-0.4V(51)` | DS-010 |
| Module-side plugs | **X1:** `DF40C-100DP-0.4V(51)` · **X2:** `DF40C-50DP-0.4V(51)` | DS-010 |
| Mated board-to-board spacing | **3.00 mm** | DS-010 |
| Main power input | `VDD_5V_IN` on X1 pins **49, 51, 53, 55**; max input **6 V** | DS-010; Holybro docs |
| Normal supply ranges | POWER1/POWER2 **4.9–5.5 V**, USB **4.75–5.25 V**; servo rail `VDD_SERVO` **0–36 V** | Holybro / PX4 docs |
| Port 5 V budget | TELEM1 + GPS2: **1.5 A** limiter; all other ports combined: **1.5 A** limiter | Holybro docs |
| FMU PWM on PAB | `FMU_CH1`–`FMU_CH8` on X1, `FMU_CH9`–`FMU_CH12` on X2 (3.3 V logic) | DS-010 |
| IO (MAIN OUT) PWM | 8 × `IO_CH1`–`IO_CH8` from a baseboard STM32F103 IO MCU; not part of the 6X module | Holybro reference schematic |
| Baseboard ID | `HW_VER_SENSE` / `HW_VER_REV_DRIVE` (X1 pins 27 / 25); new baseboards use the EEPROM ID scheme | DS-019 |

## Repository map

| Path | Contents |
|---|---|
| [`docs/pixhawk-6x.md`](docs/pixhawk-6x.md) | 6X module: variants, revisions, sensors, ratings, serial ports, source discrepancies |
| [`docs/pab-interface.md`](docs/pab-interface.md) | PAB connectors, mechanical placement, X1/X2 pinouts, PCB layout rules, power and baseboard-ID rules |
| [`docs/carrier-design.md`](docs/carrier-design.md) | Carrier block list, IO MCU question, reference files, checklist |
| [`docs/baseboard-pinouts.md`](docs/baseboard-pinouts.md) | Port pinouts of the stock Standard Baseboard v2 and Mini Baseboard |
| [`docs/kicad.md`](docs/kicad.md) | KiCad library and carriers: orientation contract, port pinouts, breakout routing, CM5 plate, limits, validation |
| [`kicad/`](kicad/) | KiCad 8 footprints, symbols (`Pixhawk6X`, `CM5`), and four reference carrier projects |
| [`docs/viewer.md`](docs/viewer.md) | Viewer layers, node names, rebuild steps, limits |
| [`docs/rights.md`](docs/rights.md) | CAD and licensing review, including the Holybro CAD removal plan |
| [`docs/open-questions.md`](docs/open-questions.md) | What to confirm before committing to a carrier design |
| [`docs/provenance.md`](docs/provenance.md) | Sources, versions, access dates, reliability |
| [`docs/decisions/`](docs/decisions/) | ADRs 0001–0007: repo scope, viewer history, official CAD, configurator, KiCad library, Avionics-Plate carrier, breakout carrier + CM5 plate + stack replacement |
| [`docs/images/`](docs/images/) | Carrier placement diagram, viewer screenshots, KiCad PCB and schematic previews |
| [`reports/kicad-validation.json`](reports/kicad-validation.json) | Latest KiCad validation report |
| [`assets/brand/`](assets/brand/) | HAWK WORKS brand kit used by the README and viewer |
| [`docs/index.html`](docs/index.html), [`exports/pixhawk-6x-viewer.html`](exports/pixhawk-6x-viewer.html) | Built viewer (about 12.3 MB; all five GLBs embedded) |
| [`viewer.json`](viewer.json) | Viewer manifest: brand, controls, presets, constraints, conditional layers (incl. stack replacement), explode, inspector |
| [`models/`](models/) | Viewer GLBs: `pixhawk6x_module_rev8`, `pab_baseboard_v2a_rc08`, `pab_baseboard_mini`, `payload_standard_stack`, `kicad_carriers` |
| [`reference/`](reference/) | X1/X2 pinout CSVs, CM5 pinout CSV (`cm5_pinout.csv`), and module geometry JSON |
| [`tools/`](tools/) | Generators, KiCad and reference checkers, preview renderer |
| [`LICENSES/GPL-3.0-only.txt`](LICENSES/GPL-3.0-only.txt) | GPL-3.0-only text for the embedded viewer code |
| [`CHANGELOG.md`](CHANGELOG.md) | Version history |

## Official sources (download these)

These are the authoritative documents. They are linked, not copied.

- **Pixhawk Standards** — <https://github.com/pixhawk/Pixhawk-Standards>
  - DS-010 *Pixhawk Autopilot Bus Standard* v0.7.0
  - DS-012 *Pixhawk Autopilot v6X Standard* v0.4.0
  - DS-009 *Pixhawk Connector Standard*
  - DS-019 *Pixhawk versions and revisions*
- **Holybro Pixhawk 6X documentation** — <https://docs.holybro.com/autopilot/pixhawk-6x>
  - [Overview](https://docs.holybro.com/autopilot/pixhawk-6x/overview), [Technical Specification](https://docs.holybro.com/autopilot/pixhawk-6x/technical-specification), [Dimensions](https://docs.holybro.com/autopilot/pixhawk-6x/dimensions)
  - [Download page](https://docs.holybro.com/autopilot/pixhawk-6x/download) for module CAD files
- **Holybro baseboard reference and downloads** — <https://docs.holybro.com/autopilot/pixhawk-baseboards/download>
  - `PAB-BASE-V2.pdf`: PAB-BASE RC14 reference schematic, sheets 1–11
  - `BASE-MINI-RC04.pdf`: Mini Baseboard reference schematic
  - `Pixhawk-FC-Module-REV8.stp`, `pixhawk6x-REV8-basev2-A-rc08.stp`, `Pixhawk-Basemini-3D-simple.stp`, and other STEP files
  - Port pinouts: [Baseboard v2](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-baseboard-v2-ports), [Mini Baseboard](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-mini-baseboard-ports), [Baseboard changelog](https://docs.holybro.com/autopilot/pixhawk-baseboards/baseboard-changelog)
- **PX4 Guide** — [Holybro Pixhawk 6X](https://docs.px4.io/main/en/flight_controller/pixhawk6x.html), [Pixhawk Autopilot Bus & Carriers](https://docs.px4.io/main/en/flight_controller/pixhawk_autopilot_bus.html)
- **Raspberry Pi CM5** — [CM5 datasheet](https://datasheets.raspberrypi.com/cm5/cm5-datasheet.pdf) (mechanical data, pinout) and the official [CM5 IO Board KiCad files](https://pip-assets.raspberrypi.com/categories/1098-design-files/documents/RP-008099-DD-1-CM5%20IO%20Board,%20revision%202,%20KiCAD%20files..zip) (socket placement reference for the CM5 plate)

Full citations and access dates: [`docs/provenance.md`](docs/provenance.md).

## Using this reference

1. Read [`docs/carrier-design.md`](docs/carrier-design.md) for the carrier blocks and open decisions.
2. Use [`docs/pab-interface.md`](docs/pab-interface.md), [`reference/pab_x1_pinout.csv`](reference/pab_x1_pinout.csv), and [`reference/pab_x2_pinout.csv`](reference/pab_x2_pinout.csv) as the pin-level contract.
3. For a carrier PCB, read [`docs/kicad.md`](docs/kicad.md), add the library in [`kicad/`](kicad/), and start from one of the plain carriers.
4. Check [`docs/open-questions.md`](docs/open-questions.md), and verify pin-1 orientation, standoff fit, and everything electrical on real hardware before releasing a board.

## Related HAWK WORKS repositories

- [`avionics-plate`](https://github.com/viterbo-hawkworks/avionics-plate): unfinished KiCad Pixhawk 6X carrier / avionics plate PCB (recovery stub)
- [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard): Payload Standard, including the Avionics Plate geometry the carrier has to fit
- [`FortneyManufacturingLLC/CM4-CM5-Universal-Carrier`](https://github.com/FortneyManufacturingLLC/CM4-CM5-Universal-Carrier): CM4/CM5 universal carrier interface notes (upstream reference for the CM5 Avionics Plate)
- [`hw-61x`](https://github.com/viterbo-hawkworks/hw-61x), [`hw-62x`](https://github.com/viterbo-hawkworks/hw-62x), [`hw-63x`](https://github.com/viterbo-hawkworks/hw-63x): class repos for the HW-610, HW-620, and HW-630 aircraft
- [`hawkworks-handbook`](https://github.com/viterbo-hawkworks/hawkworks-handbook): program context, naming, custody

## Licensing and trademarks

- Repo content (docs, reference data, diagrams, generator scripts, `viewer.json`, KiCad library and carriers, and `models/kicad_carriers.glb`) has no license yet; that decision waits on Viterbo and contributors. The KiCad files were generated here from published Hirose land-pattern dimensions, Pixhawk Standards pin names, DS-010/DS-012 geometry, the Payload Standard plate geometry and the public CM5 pinout/mechanical data. They use symbols and footprints from the user's own KiCad installation; no third-party library, Holybro CAD or Raspberry Pi design file is copied into `kicad/`. The CM5 socket coordinates were derived from Raspberry Pi's published CM5 IO Board KiCad files as a factual reference.
- HAWK WORKS and Viterbo University marks in `assets/brand/` are Viterbo University trademarks, not open licensed. See the [brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md).
- Viewer code embedded in `docs/index.html` and `exports/pixhawk-6x-viewer.html` is unmodified GPL-3.0-only code from [`FortneyManufacturingLLC/hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer). License text: [`LICENSES/GPL-3.0-only.txt`](LICENSES/GPL-3.0-only.txt).
- `models/pixhawk6x_module_rev8.glb`, `models/pab_baseboard_v2a_rc08.glb`, and `models/pab_baseboard_mini.glb` are converted from Holybro STEP files. Holybro publishes them without a license, so they are used at the interim custodian's discretion and will be removed on request. The original STEP and schematic files are not committed. See [`docs/rights.md`](docs/rights.md).
- The Pixhawk Standards, Holybro documentation and CAD, and their trademarks belong to their respective owners. `Pixhawk` is a registered trademark of the Pixhawk SIG / Dronecode Foundation; `Holybro` is a trademark of Holybro. This repository and its viewer are not affiliated with or endorsed by Holybro, the Pixhawk SIG, Dronecode, or Fortney Manufacturing LLC.

---

<p align="center">
  <img src="assets/brand/viterbo-university-logo.png#gh-light-mode-only" width="140" alt="Viterbo University">
  <img src="assets/brand/viterbo-university-logo-white.png#gh-dark-mode-only" width="140" alt="Viterbo University">
</p>
<p align="center">
  <sub><strong>HAWK WORKS</strong> · Holistic Alliances Whose Knowledge Will Offer Resources for Kickstarting Success<br>
  Viterbo University · La Crosse, Wisconsin · <a href="https://www.viterbo.edu/academics/college-engineering-letters-sciences/school-stem/hawk-works">Program page</a> · <a href="https://github.com/viterbo-hawkworks/hawkworks-handbook">Handbook</a> · <a href="https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md">Brand guide</a></sub>
</p>
