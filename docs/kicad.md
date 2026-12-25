# KiCad footprints, symbols and reference carriers

**Status: REFERENCE assets generated 2026-12-25 and checked with KiCad 8.0.4. Not yet checked against physical hardware.** The pin-1 end/column of the PAB connectors is derived by mirroring the DS-010/DS-012 bottom view (see [`pab-interface.md`](pab-interface.md#reading-the-datasheet-drawings-without-getting-mirrored)); the X1/X2 X positions come from the official Holybro assembly STEP.

This page covers the KiCad library in [`kicad/`](../kicad/) and four reference carriers built from it: two 62 × 46 mm plain carriers (X1-only and full PAB), the **Avionics-Plate-shaped 6X FMU breakout carrier** (`pixhawk6x-avionics-plate`), and a **CM5 Avionics Plate** planning reference (`cm5-avionics-plate`). All four appear in the [3D viewer](viewer.md) under the *Baseboard / carrier* select (presets *KiCad X1*, *KiCad PAB*, *KiCad Avionics Plate*, *Stack + KiCad Plate*, *KiCad CM5 Plate*).

- **In scope:** footprints, schematic symbols, the two plain power/ground carriers, the 6X FMU-breakout carrier (stock-pinout ports on the Avionics Plate outline), and the CM5 socket-site power reference on the same plate outline.
- **Out of scope:** a complete PAB baseboard (no IO MCU, Ethernet PHY, USB, power path/protection, baseboard ID EEPROM, or firmware), a complete CM5 carrier (no 3.3 V/1.8 V rails or data interfaces), footprint-embedded 3D models, and hardware validation.

## 1. What is in `kicad/`

| Path | Contents |
|---|---|
| [`kicad/Pixhawk6X.pretty/`](../kicad/Pixhawk6X.pretty/) | Footprint library `Pixhawk6X` — 6 footprints: two Hirose DF40HC(3.0) land patterns, two composite 6X module footprints, grounded M2 hole, 3.0 mm NPTH M3 hole (below) |
| [`kicad/Pixhawk6X.kicad_sym`](../kicad/Pixhawk6X.kicad_sym) | Symbol library `Pixhawk6X` — 5 symbols: `Pixhawk6X_X1`, `Pixhawk6X_X2`, `Pixhawk6X_Carrier_Module`, `Pixhawk6X_Carrier_Module_X1`, `Pixhawk6X_MountingHole` |
| [`kicad/CM5.kicad_sym`](../kicad/CM5.kicad_sym) | Symbol library `CM5` — `CM5_Socket_A` / `CM5_Socket_B` (100-pin CM5 socket symbols, generated from [`reference/cm5_pinout.csv`](../reference/cm5_pinout.csv)) |
| [`kicad/fp-lib-table`](../kicad/fp-lib-table), [`kicad/sym-lib-table`](../kicad/sym-lib-table) | Library tables for using `kicad/` itself as a KiCad project |
| [`kicad/carriers/pixhawk6x-plain-x1/`](../kicad/carriers/pixhawk6x-plain-x1/) | Plain carrier: **X1-only**, 62 × 46 mm, 2 layers, +5 V + GND routed |
| [`kicad/carriers/pixhawk6x-plain-pab/`](../kicad/carriers/pixhawk6x-plain-pab/) | Plain carrier: **full PAB (X1 + X2)**, 62 × 46 mm, 2 layers, +5 V + GND routed, X2 signals unrouted |
| [`kicad/carriers/pixhawk6x-avionics-plate/`](../kicad/carriers/pixhawk6x-avionics-plate/) | **Avionics-Plate-shaped 6X FMU breakout carrier**: 210 × 210 mm rounded diamond, wire cut-outs, M3 cardinal holes, 3.0 mm PCB, full PAB rotated −90°, 4 layers, 14 ports + CAN transceivers + buzzer driver |
| [`kicad/carriers/cm5-avionics-plate/`](../kicad/carriers/cm5-avionics-plate/) | **CM5 Avionics Plate** (planning reference): same plate outline, Raspberry Pi CM5 socket site (2× 100-pin DF40, 4× M2.5 holes), +5 V + GND only, 2 layers |
| [`tools/generate_kicad_assets.py`](../tools/generate_kicad_assets.py) | Generates the `Pixhawk6X` footprints, symbols and library tables from `reference/` |
| [`tools/avionics_plate_breakout.py`](../tools/avionics_plate_breakout.py) | Pure-Python placement + routing plan for the 6X breakout carrier (ports, support parts, nets, fan-out, lanes, columns, vias) with its own geometric clearance checks |
| [`tools/generate_kicad_carriers.py`](../tools/generate_kicad_carriers.py) | Generates all four carrier projects (schematic, PCB, project files) with KiCad's `pcbnew` |
| [`tools/generate_kicad_carrier_glb.py`](../tools/generate_kicad_carrier_glb.py) | Builds `models/kicad_carriers.glb` (the viewer's 3D models) from the four generated `.kicad_pcb` files |
| [`tools/check_kicad.py`](../tools/check_kicad.py) | Validation: footprints, symbols, ERC, netlist, DRC + schematic parity, board structure/routing and the carrier GLB; writes [`reports/kicad-validation.json`](../reports/kicad-validation.json) |
| [`tools/render_kicad_previews.py`](../tools/render_kicad_previews.py) | Renders the preview images in [`docs/images/`](images/) |
| [`tools/kicad_sexp.py`](../tools/kicad_sexp.py) | Small S-expression reader/writer shared by the generators and checker |

Regenerate everything from the machine-readable data in [`reference/`](../reference/):

```powershell
python tools\generate_kicad_assets.py
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\generate_kicad_carriers.py
python tools\generate_kicad_carrier_glb.py     # models/kicad_carriers.glb (needs numpy + pygltflib)
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\check_kicad.py
python tools\render_kicad_previews.py          # optional: needs pymupdf + pillow
python ..\..\hardware-viewer\tools\build_viewer.py viewer.json   # rebuild docs/index.html after the GLB changes
```

`tools/generate_kicad_carriers.py --only plain-x1|plain-pab|avionics-plate|cm5-avionics` builds a single carrier. Regenerating the plain X1/PAB boards reorders their footprints; the committed files are the generated output.

## 2. Orientation contract (read this first)

Everything for the Pixhawk 6X is drawn in **carrier top view, carrier component side up**, with the module's **microSD card slot on the left** — the same frame as [`pab_carrier_top_view.png`](images/pab_carrier_top_view.png) and [`reference/pab_module_geometry.json`](../reference/pab_module_geometry.json).

| Feature | Carrier top view | In the KiCad footprint frame |
|---|---|---|
| Module PCB | 36.00 × 29.00 mm, R2.30 corners | origin = module PCB centre; F.Fab rounded rectangle |
| **X1** (100-pin, mandatory) | **right**, centre (+10.90, 0) mm | pads `X1_1..X1_100` at x = 10.90 ± 1.54 mm |
| **X2** (50-pin, optional) | **left**, centre (−15.00, 0) mm | pads `X2_1..X2_50` at x = −15.00 ± 1.54 mm |
| **Pin 1** (both connectors) | **bottom-right** | **+X, +Y** (KiCad footprint Y points down) |
| Odd pins (1, 3, …) | right-hand (+X) column, running **up** | x = centre + 1.54 mm, y = +B/2 − 0.2·(n−1) |
| Even pins (2, 4, …) | left-hand (−X) column, running **up** | x = centre − 1.54 mm, y = +B/2 − 0.2·(n−2) |
| Grounded M2 holes | (±15.70, ±12.20) mm, 31.40 × 24.40 mm pattern | `H1` (−15.7, −12.2), `H2` (+15.7, −12.2), `H3` (−15.7, +12.2), `H4` (+15.7, +12.2) |
| Case envelope (max) | 38.80 × 31.80 mm, centred | dashed `Dwgs.User` box; `F.CrtYd` adds 0.25 mm |

**Y is negated between the two frames.** `pab_module_geometry.json` is written Y-up; KiCad files use Y-down from the top. So "pin 1 at −Y (bottom)" in the JSON is **+9.8 mm** in the footprint, and the geometry hole at (−15.7, **+12.2**) becomes `H3` at (−15.7, **−12.2**). `check_kicad.py` verifies this mapping against the JSON on every run.

**Verification caveat.** DS-010 p. 11 and DS-012 p. 9 draw the module **bottom view**, so pin-1 end and odd/even column are derived by mirroring that figure. The X positions were checked against Holybro's official `pixhawk6x-REV8-basev2-A-rc08.stp`. **Confirm pin 1 on a physical 6X before releasing a board.** If it is mirrored, rotate the two connector footprints (or their pad numbering) 180° in place about their centres — not flip the module to the bottom side.

## 3. Footprints — `kicad/Pixhawk6X.pretty/`

| Footprint | Pads | What it is |
|---|---|---|
| `Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm` | 100 SMD (`1..100`) | 100-pin DF40HC(3.0) carrier receptacle land pattern, long axis along Y, pin 1 bottom-right. Body A = 22.6 mm, terminal span B = 19.6 mm. Used for the PAB X1 and for both CM5 sockets. |
| `Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm` | 50 SMD (`1..50`) | 50-pin DF40HC(3.0) land pattern, long axis along Y, pin 1 bottom-right. Body A = 12.6 mm, terminal span B = 9.6 mm. |
| `Pixhawk6X_Carrier_Module` | 154 SMD + 4 PTH | **Full-PAB composite**: module PCB outline, X1 pads `X1_1..X1_100`, X2 pads `X2_1..X2_50`, four grounded M2 holes `H1..H4`. Origin = module PCB centre. |
| `Pixhawk6X_Carrier_Module_X1` | 104 SMD + 4 PTH | **X1-only composite**: same without the X2 land pattern. |
| `Pixhawk6X_MountingHole_M2_Grounded` | 1 PTH (`H1`) | One grounded M2 hole (2.0 mm drill, 3.6 mm pad) for use alongside the standalone X1/X2 footprints. |
| `Pixhawk6X_MountingHole_M3_NPTH` | 1 NPTH | Non-plated **3.0 mm** hole matching the Payload Standard Avionics Plate cardinal holes (AVP-M-006); mechanical only, no net. Used by the 6X Avionics-Plate carrier and the CM5 plate (as `MH5–MH8`). |

**DF40HC land pattern** (Hirose DF40 catalog, Jan. 2025, p. 10 *Recommended PCB Pattern*; DF40 Series Guideline ETAD-H1015-00 §1.2.1): 0.40 mm pitch; pad **0.70 × 0.20 mm** roundrect `rratio 0.25` on F.Cu/F.Mask/F.Paste; two columns 3.08 mm apart at **±1.54 mm** (outer span 3.78 mm, inner gap 2.38 mm); pad centres from +B/2 to −B/2 along Y; odd pins at x = +1.54 mm. Housing F.Fab 22.6 × 2.94 mm (X1) or 12.6 × 2.94 mm (X2), 2.9 mm high on a 3.0 mm stack. F.SilkS U-shaped outline + filled pin-1 triangle (no silk over pads). F.CrtYd = land outer span + 0.5 mm. **Hirose keep-clear:** for 2.5–4.0 mm stacking the guideline gives `Y = 0.92 mm MAX` between the mated-terminal zones of the two pad columns; do not route other nets through or alongside the connector pad field. No KiCad library file is copied into this repo.

**Composite footprint extras:** module PCB 36.00 × 29.00 mm R2.30 on F.Fab; grounded holes 2.0 mm drill / 3.6 mm pad on the 31.40 × 24.40 mm pattern; silkscreen pin-1 triangles + `X1` / `X2` / `PIXHAWK 6X` labels; dashed `Dwgs.User` 38.80 × 31.80 mm case envelope; `Cmts.User` provenance notes. No 3D model is assigned.

## 4. Symbols

`kicad/Pixhawk6X.kicad_sym`:

| Symbol | Pins | Pin numbers | Default footprint |
|---|---|---|---|
| `Pixhawk6X_X1` | 100 | `1..100`, odd left, even right | `Pixhawk6X:Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm` |
| `Pixhawk6X_X2` | 50 | `1..50`, odd left, even right | `Pixhawk6X:Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm` |
| `Pixhawk6X_Carrier_Module` | 158 | `X1_1..X1_100`, `X2_1..X2_50`, `H1..H4` (GND) | `Pixhawk6X:Pixhawk6X_Carrier_Module` |
| `Pixhawk6X_Carrier_Module_X1` | 104 | `X1_1..X1_100`, `H1..H4` (GND) | `Pixhawk6X:Pixhawk6X_Carrier_Module_X1` |
| `Pixhawk6X_MountingHole` | 1 | `H1` (GND) | `Pixhawk6X:Pixhawk6X_MountingHole_M2_Grounded` |

- Pin **names** are the DS-010 signal names from [`reference/pab_x1_pinout.csv`](../reference/pab_x1_pinout.csv) and [`pab_x2_pinout.csv`](../reference/pab_x2_pinout.csv) verbatim (duplicate `GND` names are intentional). Pin **numbers** match the paired footprint's pad names.
- All pins are **passive** (connector-like): no power-input pins, so ERC does not demand power flags; `+5V` / `GND` are plain nets. (The breakout carrier embeds the standard `Interface_CAN_LIN:TJA1051T-3` symbol, which has `power_in` pins, so its schematic carries `power:PWR_FLAG` symbols on `+5V`, `GND` and `FMU_VDD_3V3`.)
- The composite symbols are wide (81.28 mm body, 5.08 mm pins) so the longest DS-010 signal names fit at 1.27 mm text. The full module symbol is 203 mm tall (79 rows); the X1-only symbol is 137 mm tall.

`kicad/CM5.kicad_sym` (generated by `generate_kicad_carriers.py` from `reference/cm5_pinout.csv`): `CM5_Socket_A` and `CM5_Socket_B`, each 100 pins (odd pads left, even pads right, 50 rows), pin names = CM5 signal names (`GND`, `5V_IN`, `GPIO4`, …), default footprint `Pixhawk6X:Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm`. Pads `1..100` of `CM5_Socket_A` map to CM5 pins `1..100`; pads `1..100` of `CM5_Socket_B` map to CM5 pins `101..200`.

## 5. Using the library in a carrier project (e.g. `avionics-plate`)

1. **Bring in the libraries.** Copy `kicad/Pixhawk6X.pretty` and `kicad/Pixhawk6X.kicad_sym` into the project, or point the project's `fp-lib-table` / `sym-lib-table` at a checkout of this repo, e.g. `(uri "${KIPRJMOD}/../pixhawk-6x-reference/kicad/Pixhawk6X.pretty")`. This repo's own content has **no license chosen yet** (see [`rights.md`](rights.md)); record where a copy came from.
2. **Place the footprint.** Full PAB carrier: `Pixhawk6X:Pixhawk6X_Carrier_Module` with **rotation 0** at the module PCB centre (microSD left, X1 right, X2 left, pin 1 bottom-right). X1-only: `Pixhawk6X:Pixhawk6X_Carrier_Module_X1`. Separate footprints: `Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm` at module centre +(10.90, 0), `…50DS…` at (−15.00, 0), four `Pixhawk6X_MountingHole_M2_Grounded` at ±(15.70, 12.20), all unrotated.
3. **Schematic ↔ PCB.** Use the matching symbol, or `Pixhawk6X_X1` / `Pixhawk6X_X2` with the separate footprints. The grounded holes are `H1..H4` (`GND` on the composite symbols); connect them to `GND`.
4. **Layout rules** ([`pab-interface.md`](pab-interface.md)): 3.0 mm mated spacing (only low-profile parts under the module; plan the thermal path); Ø2.0 mm grounded holes with 3.6 mm pads tied to GND through metal M2 standoffs/screws; `VDD_5V_IN` (X1 49/51/53/55) wants a ≥ 1 mm path with ≥ 2 vias per layer change; keep impedance-controlled pairs out of plane splits; no other signals in the DF40 mated-terminal zone; pads have a 0.20 mm edge gap — a 0.2 mm clearance is at the limit.
5. **Avionics Plate hole pattern.** The [Payload Standard](https://github.com/viterbo-hawkworks/payload-standard) Avionics Plate has four Ø6.0 mm access holes at (±12.2, ±15.7) mm (`AVP-M-007`) and four Ø2.0 mm holes at (±21.5, −26.0) / (±21.5, +32.0) mm for a stock baseboard (`AVP-M-008`). The Ø6 pattern is the 6X module hole pattern (±15.7, ±12.2) rotated 90°. Both Avionics-Plate carriers here rotate the 6X footprint −90° in the plate frame so its grounded M2 holes land on the Ø6 pattern; the Ø6 access holes are replaced and the Ø2 holes are omitted. Whether the `avionics-plate` PCB replaces the mechanical plate or stacks on it is open ([`open-questions.md`](open-questions.md)).
6. **If hardware disagrees with the pin-1 orientation**, rotate both DF40 footprints (or only their pad-number assignment) 180° in place in the generator; do not flip the composite footprint to the bottom layer.

## 6. Reference carriers

Four generated KiCad 8 projects under `kicad/carriers/`. Every carrier has an A3 schematic and a PCB; the schematic netlist drives the PCB pad nets. The two 6X boards use the `Pixhawk6X` library; the CM5 plate additionally uses `kicad/CM5.kicad_sym` and the shared `Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm` footprint in `Pixhawk6X.pretty`.

| Project | Board shape / size / layers | Module / site | Power | Routed nets |
|---|---|---|---|---|
| `pixhawk6x-plain-x1` | 62 × 46 mm rectangle, 2 layers, 1.6 mm | `Pixhawk6X_Carrier_Module_X1` at (28, 23) mm, rot 0 | `J1` 1×02 2.54 mm (1 = +5V, 2 = GND), `C1` 10 µF 0805 | `+5V` (6 pins), `GND` (35), 67 no-connect |
| `pixhawk6x-plain-pab` | 62 × 46 mm rectangle, 2 layers, 1.6 mm | `Pixhawk6X_Carrier_Module` at (28, 23) mm, rot 0 | `J1` 2×02 (1,2 = +5V; 3,4 = GND), `C1` 10 µF, `C2` 100 nF | `+5V` (8), `GND` (51), 103 no-connect |
| **`pixhawk6x-avionics-plate`** | **210 × 210 mm rounded 45° diamond (R5), 4 layers, 3.0 mm** | `Pixhawk6X_Carrier_Module` at plate centre, **rot −90°**; JST-GH/SH ports | `J1` 2×02 5 V in + `C1` 10 µF / `C2` 100 nF; `J15` servo VDD in | 62 signal nets + `+5V` (24 pins), `GND` (75 pins), `FMU_VDD_3V3` (8 pins), `VDD_SERVO` (2 pins) |
| **`cm5-avionics-plate`** | **210 × 210 mm rounded 45° diamond (R5), 2 layers, 3.0 mm** | 2× 100-pin DF40 sockets at plate (∓17.0, −2.5) mm, 4× M2.5 holes | `J3` 2×02 5 V in + `C1` 10 µF / `C2` 100 nF | `+5V` (10 pins), `GND` (55), 143 no-connect |

### 6.1 Compact carriers (`pixhawk6x-plain-x1`, `pixhawk6x-plain-pab`)

Both are **62 × 46 mm, 2-layer, 1.6 mm** boards with the module footprint at board-local **(28.0, 23.0) mm**, four M3 NPTH corner holes at (4, 4), (58, 4), (4, 42), (58, 42), and **only `+5V` and `GND`**. `+5V` feeds `VDD_5V_IN` through a 0.2 mm tie bar across X1 pins 49–55, a 0.4 mm neck, a **1.0 mm** trace to the header, and 0.5 mm capacitor branches. `GND` is a full-board pour on F.Cu and B.Cu connecting every X1 (and, on `plain-pab`, X2) GND pad, `H1–H4` and the header/cap grounds. No vias are needed. All other pins are no-connect and unrouted.

![X1-only plain carrier PCB](images/kicad-plain-x1-pcb.png)

![Full-PAB plain carrier PCB](images/kicad-plain-pab-pcb.png)

### 6.2 6X Avionics-Plate FMU breakout carrier (`pixhawk6x-avionics-plate`)

A **4-layer reference carrier shaped as the Payload Standard Avionics Plate** ([`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) §5) that breaks the Pixhawk 6X's own PAB pins out to stock-pinout ports. Layout and routing are computed by [`tools/avionics_plate_breakout.py`](../tools/avionics_plate_breakout.py) and checked geometrically before the board is generated.

**Plate geometry and module site**

| Feature | Value | Payload Standard ref |
|---|---|---|
| Outline | 45° rounded diamond, bbox **210 × 210 mm**, R5 tip arcs at plate (±100, 0) / (0, ±100) mm, tips at ±105 mm; straight sides are the outer tangents (x ± y = 107.071 mm) | AVP-M-001 |
| Thickness / stack-up | **3.0 mm** reference PCB; 4 copper layers: F.Cu (footprints, fan-out stubs, GND pour), In1.Cu (horizontal lanes), In2.Cu (vertical stubs + columns), B.Cu (solid GND plane) | AVP-M-002 (reference plate 3.00 mm) |
| Wire cut-out 1 | **35 × 15 mm ellipse** at plate (0, +80) mm (board centre (110, 30)), 72-segment Edge.Cuts loop | AVP-M-004 |
| Wire cut-out 2 | **50 × 20 mm R5 rounded slot** at plate (0, −55) mm (board centre (110, 165)), 4 lines + 4 arcs | AVP-M-005 |
| Cardinal holes `MH1–MH4` | 4 × **Ø3.0 mm NPTH** (`Pixhawk6X_MountingHole_M3_NPTH`) at plate (+100, 0), (0, +100), (−100, 0), (0, −100) mm | AVP-M-006 |
| Module footprint `U1` | `Pixhawk6X_Carrier_Module` at plate centre (board (110, 110) mm), **rotated −90°** (module +X points to plate −Y). Grounded holes: **H1 (+12.2, +15.7)**, **H2 (+12.2, −15.7)**, **H3 (−12.2, +15.7)**, **H4 (−12.2, −15.7)** mm | replaces the Ø6 access holes (AVP-M-007); Ø2 stock-baseboard holes omitted (AVP-M-008) |

**Ports** (JST-GH 1.25 mm unless noted; pinouts follow the stock v2A/Mini mating side in [`baseboard-pinouts.md`](baseboard-pinouts.md), wired straight to the FMU's PAB pins — no IO MCU, no level shifting, no ESD/series protection):

| Ref | Port | Connector | Pins | Pinout as wired |
|---|---|---|---|---|
| `J2` | GPS1 | JST-GH 10-pin `SM10B-GHS-TB` | 10 | 1 +5V · 2 GPS1_TX (X1 36) · 3 GPS1_RX (X1 34) · 4 I2C1_SCL (X1 18) · 5 I2C1_SDA (X1 16) · 6 SAFETY_SWITCH (X1 21) · 7 SAFETY_LED (X1 23) · 8 FMU_VDD_3V3 (X1 84/86) · 9 BUZZER− (Q1 drain) · 10 GND |
| `J3` | GPS2 | JST-GH 6-pin `SM06B-GHS-TB` | 6 | 1 +5V · 2 GPS2_TX (X1 28) · 3 GPS2_RX (X1 30) · 4 I2C2_SCL (X1 14) · 5 I2C2_SDA (X1 12) · 6 GND |
| `J4` | TELEM1 | JST-GH 6-pin | 6 | 1 +5V · 2 TX (X1 64) · 3 RX (X1 66) · 4 CTS (X1 24) · 5 RTS (X1 22) · 6 GND |
| `J5` | TELEM2 | JST-GH 6-pin | 6 | 1 +5V · 2 TX (X1 52) · 3 RX (X1 54) · 4 CTS (X1 60) · 5 RTS (X1 58) · 6 GND |
| `J6` | TELEM3 | JST-GH 6-pin | 6 | 1 +5V · 2 TX (X1 40) · 3 RX (X1 42) · 4 CTS (X1 48) · 5 RTS (X1 46) · 6 GND |
| `J7` | UART4 & I2C | JST-GH 7-pin `SM07B-GHS-TB` | 7 | 1 +5V · 2 UART4_TX (X1 98) · 3 UART4_RX (X1 96) · 4 I2C3_SCL (X1 10) · 5 I2C3_SDA (X1 8) · 6 NFC_GPIO (X2 48) · 7 GND |
| `J8` | I2C (west flank) | JST-GH 4-pin `SM04B-GHS-TB` | 4 | 1 +5V · 2 I2C3_SCL · 3 I2C3_SDA · 4 GND |
| `J9` | SPI (external SPI6) | JST-GH 11-pin `SM11B-GHS-TB` | 11 | 1 +5V · 2 SCK (X2 35) · 3 MISO (X2 31) · 4 MOSI (X2 33) · 5 CS1 (X2 41) · 6 CS2 (X2 43) · 7 SYNC (X2 49) · 8 DRDY1 (X2 47) · 9 DRDY2 (X2 45) · 10 nRESET (X2 39) · 11 GND |
| `J10` | FMU Debug (east flank) | JST-SH 1.0 mm 10-pin `SM10B-SRSS-TB` | 10 | 1 FMU_VDD_3V3 · 2 USART3_TX (X1 69) · 3 USART3_RX (X1 71) · 4 SWDIO (X1 75) · 5 SWCLK (X1 77) · 6 SPI_SCK (X2 35) · 7 NFC_GPIO (X2 48) · 8 PH11 (X2 50) · 9 FMU_nRST (X1 87) · 10 GND |
| `J11` | FMU PWM OUT (AUX, Mini 10-pin pinout) | JST-GH 10-pin | 10 | 1 VDD_SERVO · 2–9 FMU_CH1–FMU_CH8 (X1 17, 15, 13, 11, 7, 5, 3, 1) · 10 GND |
| `J12` | RC IN | JST-GH 3-pin `SM03B-GHS-TB` | 3 | 1 PPM (FMU_PPM_INPUT, X1 39) · 2 +5V · 3 GND |
| `J13` | CAN1 (via `U2` TJA1051T/3) | JST-GH 4-pin | 4 | 1 +5V · 2 CAN1_H · 3 CAN1_L · 4 GND |
| `J14` | CAN2 (via `U3` TJA1051T/3) | JST-GH 4-pin | 4 | 1 +5V · 2 CAN2_H · 3 CAN2_L · 4 GND |
| `J15` | Servo rail supply input | 2.54 mm 1×02 pin header | 2 | 1 VDD_SERVO · 2 GND (not sized for servo currents) |

**Support circuits**

- **5 V input:** `J1` 2×02 2.54 mm header (pins 1,2 = +5V; 3,4 = GND), `C1` 10 µF 0805 and `C2` 100 nF 0603 in the west wing. `+5V` reaches every connector pin 1 (and `J12.2`), the X1 `VDD_5V_IN` pads 49/51/53/55 through a 0.2 mm tie bar, `D1` and the CAN transceivers' VCC pins. The main trunk is a **1.0 mm** lane on In1 plus a **1.0 mm** column on In2 from the north to the south lane; pad stubs are narrower (0.2–0.5 mm).
- **3.3 V rail:** `FMU_VDD_3V3` (X1 pins 84/86) is routed on its own 0.4 mm lane to `J2.8`, `J10.1`, the `TJA1051T/3` VIO pins `U2.5`/`U3.5` and 100 nF decoupling `C5`/`C6`. It is a **light logic/reference rail only** — there is no 3.3 V regulator.
- **Buzzer driver:** `Q1` 2N7002 (SOT-23, BSS138-class symbol) low-side switch with `R1` 100 Ω series gate resistor from `BUZZER_1` (X1 4), `R2` 100 kΩ gate pull-down, and `D1` Schottky flyback diode (SOD-123) between GPS1 pin 9 (`BUZZER−`) and +5V. For passive/inductive buzzers wired between +5V and `BUZZER−`.
- **CAN1 / CAN2:** `U2`, `U3` TJA1051T/3 (SOIC-8; VCC = +5V, VIO = FMU_VDD_3V3, S = GND, TXD/RXD = FMU CAN1_TX/RX on X1 63/65 and CAN2_TX/RX on X1 57/59), `R3`, `R4` 120 Ω termination across H/L (**fit only at a bus end**), `C3`/`C4` 100 nF on VCC and `C5`/`C6` on VIO.

**Routing architecture** (deterministic, validated by `validate_plan()`)

- **In1.Cu** carries one horizontal lane per net: seven SPI lanes in an "outer" band north of the connector row (y = 57.3–61.0 mm), `+5V` at y = 65.8 mm (1.0 mm wide), `FMU_VDD_3V3` at y = 66.85 mm, 38 signal lanes at 0.64 mm pitch (y = 67.55–91.23 mm), and on the south side `+5V` at y = 129.4 mm, 24 signal lanes at 0.62 mm pitch (y = 130.42–144.68 mm) and `VDD_SERVO` at y = 145.48 mm.
- **In2.Cu** carries one vertical stub from every tap via to its lane plus eight columns: the 1.0 mm `+5V` column at x = 83.7 mm joining the north and south `+5V` lanes, and seven 0.2 mm columns in the east corridor (x = 171.7–175.9 mm) for the X1-odd-row nets that feed north-side ports (`SAFETY_SWITCH`, `SAFETY_LED`, `USART3_TX/RX`, `SWDIO`, `SWCLK`, `FMU_nRST`): X1 pad → south lane → column → north lane → connector tap.
- **F.Cu** holds only fan-out stubs, the two power tie bars and the GND pour. PAB pads fan out on F.Cu with 45° jogs: X1 even row 25 nets (plus the X1 84/86 3V3 pair) to tap vias at y = 101.10 mm, X1 odd row 20 pads (13 south-going + 7 column nets + the X1 49–55 +5V tie) to tap vias at y = 126.50 mm, X2 odd row 9 SPI nets at y = 103.95 mm, X2 even row `NFC_GPIO`/`PH11` at y = 92.05 mm. Traces that move in the same direction stagger their 45° turns outward-first so diagonals stay ≥ 0.2 mm apart; tap X positions are allocated so every different-net tap is ≥ 0.62 mm from its neighbours (same-row via pitch 0.82 mm) and clear of the module's through-hole grounded holes H1–H4.
- **B.Cu** is a solid GND plane. F.Cu pour + B.Cu plane are tied through the PTH pads of `H1–H4`, `J1` and `J15`.
- Totals: 283 F.Cu segments, 73 In1 lanes, 170 In2 stubs/columns, 340 through vias (0.6/0.3 mm). Track widths 0.2–1.0 mm (signals 0.2; `+5V` stub 0.25, connector stub 0.35, trunk 1.0).

**Not implemented (deliberately):** IO MCU (no I/O PWM/MAIN outputs, no IO debug, no IO USB), Ethernet PHY/magnetics, USB, power-module input, power path, input protection, current-limited 5 V switches, baseboard ID EEPROM, 3.3 V regulator, ESD protection, series resistors or level shifting, SBUS inverter/RC conditioning (RC IN is PPM on `FMU_PPM_INPUT` only), IO-side SBUS/RSSI/AD&IO ports. All unused X1/X2 pins are no-connect single-pin nets. `VDD_SERVO` is a separate net from `J15` to `J11.1` only. Port 5 V pins are fed straight from the same `+5V` rail as `VDD_5V_IN` — the stock baseboard's current-limited 5 V switches are not built. **Reference only — not a complete PAB baseboard; not hardware-validated.**

**Bill of materials (6X breakout carrier; KiCad standard footprints unless noted):**

| Ref | Value | Footprint | Notes |
|---|---|---|---|
| `U1` | 6X module socket footprint | `Pixhawk6X:Pixhawk6X_Carrier_Module` | Not a purchased part: the 6X mounts above it on DF40HC(3.0) receptacles + M2 standoffs through H1–H4 |
| `J2–J9`, `J11–J14` | JST-GH horizontal headers | `Connector_JST:JST_GH_SMxxB-GHS-TB_1xNN-1MP_P1.25mm_Horizontal` | GPS1 10, GPS2 6, TELEM1–3 6 each, UART4&I2C 7, I2C 4, SPI 11, PWM OUT 10, RC IN 3, CAN1/2 4 |
| `J10` | JST-SH 10-pin | `Connector_JST:JST_SH_SM10B-SRSS-TB_1x10-1MP_P1.00mm_Horizontal` | FMU Debug |
| `J1`, `J15` | 2×02 and 1×02 2.54 mm headers | `Connector_PinHeader_2.54mm:PinHeader_2x02_P2.54mm_Vertical`, `PinHeader_1x02_P2.54mm_Vertical` | 5 V input; servo VDD input |
| `U2`, `U3` | TJA1051T/3 | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` | CAN1/CAN2 transceivers |
| `Q1` | 2N7002 | `Package_TO_SOT_SMD:SOT-23` | Buzzer low-side switch (BSS138-class symbol) |
| `D1` | Schottky (SOD-123) | `Diode_SMD:D_SOD-123` | Buzzer flyback (K = +5V, A = BUZZER−) |
| `R1` / `R2` | 100 Ω / 100 kΩ | `Resistor_SMD:R_0603_1608Metric` | Gate series resistor / pull-down |
| `R3`, `R4` | 120 Ω | `Resistor_SMD:R_0603_1608Metric` | Optional CAN termination — fit only at a bus end |
| `C1` | 10 µF | `Capacitor_SMD:C_0805_2012Metric` | Bulk on +5V |
| `C2–C6` | 100 nF | `Capacitor_SMD:C_0603_1608Metric` | C2 on +5V input; C3/C4 U2/U3 VCC; C5/C6 U2/U3 VIO |
| `MH1–MH4` | MountingHole_3.0mm | `Pixhawk6X:Pixhawk6X_MountingHole_M3_NPTH` | 3.0 mm NPTH cardinal holes, excluded from BOM |

![6X Avionics-Plate FMU breakout carrier PCB](images/kicad-avionics-plate-pcb.png)

Schematic: [`kicad-avionics-plate-sch.png`](images/kicad-avionics-plate-sch.png). In the viewer the carrier sits at the carrier plane under the 6X (*KiCad Avionics Plate* preset), or with the Payload Standard stack toggled on it replaces the recovered Avionics Plate and drops 8 mm onto the sleeves (*Stack + KiCad Plate* preset).

### 6.3 CM5 Avionics Plate (`cm5-avionics-plate`, planning reference)

A second Avionics-Plate-shaped board for a **Raspberry Pi Compute Module 5**: same Payload Standard outline, cut-outs, 3.0 mm thickness and four 3.0 mm M3 cardinal holes (`MH5–MH8`), with a CM5 socket site at the plate centre. It is deliberately a **power + socket placement reference only**.

| Feature | Value | Source |
|---|---|---|
| Outline / cut-outs / cardinal holes | Identical to the 6X carrier (210 × 210 mm R5 rounded diamond, 35 × 15 ellipse at plate (0, +80), 50 × 20 R5 slot at (0, −55), 4× Ø3.0 mm NPTH at plate (±100, 0) / (0, ±100)) | Payload Standard AVP-M-001…006 |
| CM5 module outline (reference) | **40 × 55 mm** at the plate centre (board x 90–130, y 82.5–137.5 mm); 55 mm axis along plate Y | CM5 datasheet §4.1.1 and CM5 IO board composite footprint |
| Sockets `J1`, `J2` | Two 100-pin 0.4 mm board-to-board sockets (`Pixhawk6X:Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm`, rotated 180°) at plate **(−17.0, −2.5)** and **(+17.0, −2.5)** mm (34 mm apart, 3 mm from the 40 mm module edges; pin 1 at the plate +Y end of the −X column). `J1` = CM5 pins 1–100, `J2` = CM5 pins 101–200 | Derived from the Raspberry Pi CM5 IO Board KiCad composite footprint (`CM5IO:Raspberry-Pi-5-Compute-Module`, RP-008099-DD-1) and the CM5 datasheet |
| Mounting holes `MH1–MH4` | 4× **Ø2.7 mm NPTH** (`MountingHole:MountingHole_2.7mm_M2.5`) at plate **(±16.5, ±24.0)** mm = CM5's 33 × 48 mm M2.5 hole pattern (inset 3.5 mm from the 40 × 55 mm module edges) | CM5 datasheet §4.1.1 |
| Power | `J3` 2×02 2.54 mm header at (52, 148) mm (1,2 = +5V; 3,4 = GND), `C1` 10 µF 0805 and `C2` 100 nF 0603. 1.0 mm +5V bus from `J3` to a 0.2 mm tie bar over `J1` pads **77, 79, 81, 83, 85, 87** (CM5 +5V input pins); 0.8 mm `J3` tie and 0.5 mm capacitor branches | CM5 datasheet pinout |
| Ground | All **51 GND pins** of `J1`/`J2`, `J3` pins 3/4 and `C1.2`/`C2.2` on F.Cu + B.Cu GND pours clipped to the outline and cut-outs | — |

**Not implemented:** no 3.3 V / 1.8 V rails, GPIO, Ethernet, USB, HDMI, PCIe, SD, camera/display, fan or control signals; no CM5 ID EEPROM, power sequencing (`PMIC_Enable`, `nRPIBOOT`, `WL_nDisable`, …), power protection or ESD protection; `GPIO_VREF` / `CM5_3.3V` are not connected. The DF40 socket footprint has no mechanical (MP) pads. The socket placement follows Raspberry Pi's official CM5 IO Board files; the full CM5 mechanical drawing, stacking height (1.5 mm with Amphenol 10164227-1001A1RLF or 4.0 mm with `-1004A1RLF`), standoff height and pin-1 marking have **not** been checked on hardware. **Planning reference — not a complete CM5 carrier and not hardware-validated.**

Related upstream project: [`FortneyManufacturingLLC/CM4-CM5-Universal-Carrier`](https://github.com/FortneyManufacturingLLC/CM4-CM5-Universal-Carrier) (CM4/CM5 universal carrier planning repo) and the [CM5 datasheet](https://datasheets.raspberrypi.com/cm5/cm5-datasheet.pdf). Pin names come from [`reference/cm5_pinout.csv`](../reference/cm5_pinout.csv) (transcribed from the datasheet pinout tables).

![CM5 Avionics Plate PCB](images/kicad-cm5-avionics-pcb.png)

Schematic: [`kicad-cm5-avionics-sch.png`](images/kicad-cm5-avionics-sch.png). Viewer preset: *KiCad CM5 Plate* (the 6X module is hidden for this carrier).

## 7. Validation

`tools/check_kicad.py` (KiCad 8 bundled Python, needs `pcbnew` and `kicad-cli`) is the source of truth; its latest result is [`reports/kicad-validation.json`](../reports/kicad-validation.json).

| Check | Result (KiCad 8.0.4) |
|---|---|
| **Total: all 160 checks in `tools/check_kicad.py`** | **160 of 160 passed** |
| Footprints load; DF40 pad size/pitch/columns/span/pin-1 orientation; composite offsets vs geometry JSON; grounded holes; courtyards; case envelope; six expected footprint files | passed |
| `Pixhawk6X.kicad_sym` pins/names/default footprints vs CSVs; `kicad-cli sym upgrade` accepts the library; `kicad/CM5.kicad_sym` has `CM5_Socket_A/B`; `reference/cm5_pinout.csv` has 200 pins | passed |
| `pixhawk6x-plain-x1`: ERC `--severity-all` / DRC `--severity-all --schematic-parity` | **0 violations** / **0 violations, 0 unconnected, 0 parity** |
| `pixhawk6x-plain-pab`: ERC / DRC | **0 violations** / **0 violations, 0 unconnected, 0 parity** |
| `pixhawk6x-avionics-plate`: ERC / DRC | **0 violations** / **0 violations, 0 unconnected, 0 parity** |
| `pixhawk6x-avionics-plate`: plan + netlist | routing plan passes `validate_plan()` (0 problems); netlist = plan's 66 nets (`+5V` 24 pins, `GND` 75 pins, `FMU_VDD_3V3` 8 pins, `VDD_SERVO` 2 pins, 62 signal nets) + single-pin no-connect nets for unused U1 pads |
| `pixhawk6x-avionics-plate`: structure / routing | 210 × 210 mm, 3.0 mm, 4 copper layers; U1 at (110, 110) rot −90°, grounded holes at plate (±12.2, ±15.7); 14 JST ports + 16 support parts at the planned positions and rotations; 340 through vias, 73 In1 lanes, 170 In2 stubs/columns, 283 F.Cu segments matching the plan; all non-GND nets have copper; F.Cu 20,186 mm² / B.Cu 21,198 mm² GND pours clipped to the outline and cut-outs |
| `cm5-avionics-plate`: ERC / DRC | **0 violations** / **0 violations, 0 unconnected, 0 parity** |
| `cm5-avionics-plate`: netlist / structure | `+5V` 10 pins, `GND` 55 pins, 143 single-pin no-connect nets; 210 × 210 mm, 3.0 mm, 2 layers; J1/J2 pads match the official CM5 IO board composite footprint geometry (pad 1 at (91.46, 102.7) / (125.46, 102.7)); J1 +5V pads 77–87 at x = 91.46, y = 117.9–119.9; MH1–MH4 M2.5 Ø2.7 NPTH on the 33 × 48 mm pattern; MH5–MH8 cardinal Ø3.0 NPTH; F.Cu +5V tracks only (widths 0.2 / 0.5 / 0.8 / 1.0 mm); F.Cu 21,263 mm² / B.Cu 21,438 mm² GND pours |
| `models/kicad_carriers.glb`: valid glTF 2, unique node names, triangles with matching POSITION/NORMAL counts, stack-frame bounds for `kicad_carrier_x1` / `kicad_carrier_pab` (X −25..37, Y 0.40..2.07, Z −23..23 mm), `kicad_carrier_avionics_plate` and `kicad_carrier_cm5_avionics` (X −102..108, Y −1.0..2.07, Z −105..105 mm) | passed (26,779 triangles, 1,948,560 bytes) |

Notes:

- The checker exports the schematic netlist with `kicad-cli` and checks that every PCB pad net matches it; the generators assign pad nets from the same exported netlist. Connector `MP` pads are left netless.
- For the 6X breakout carrier the checker also re-runs `validate_plan()` from `tools/avionics_plate_breakout.py` (pure geometry: stub/via/track/lane/pad clearances and F.Cu polyline spacing) and compares every via, lane, stub and column on the board with the plan.
- Mounting holes appear in both schematic and PCB as `Mechanical:MountingHole` symbols with matching footprints (parity clean); they are non-plated, excluded from the BOM, and have no net.
- The boards were generated and verified with **KiCad 8.0.4**. KiCad 9 was not available; files use KiCad 8 formats. Regenerating `.kicad_pcb` files can jitter poured-zone vertices in the last decimals; re-run `check_kicad.py` after any regeneration.

## 8. Limits and next steps

- **No 3D models inside the footprints.** `tools/generate_kicad_carrier_glb.py` builds `models/kicad_carriers.glb` from the four boards for the 3D viewer (board body + cut-outs, F.Cu tracks, pads, drills, F.SilkS graphics; inner-layer tracks, pours and silkscreen text are not meshed).
- **No hardware validation.** Pin-1 orientation (PAB and CM5), DF40 solderability at 0.20 mm pads, M2/M2.5/M3 standoff and screw fit, the 3.0 mm stack, the 3.0 mm plate PCB thickness, the cut-outs against the real plate, JST connector pin-1 locations, CAN transceiver and buzzer behaviour and the breakout's signal integrity all need checking on first articles.
- **Breakout carrier is not a complete PAB baseboard.** Adding the IO MCU, power path/protection, current-limited switches, ID EEPROM or ESD protection remains design work ([`carrier-design.md`](carrier-design.md)). Its `+5V` port pins are unfused and unswitched.
- **CM5 plate is a planning reference.** Socket positions follow the official CM5 IO board files, but the rest of a CM5 carrier (rails, GPIO, high-speed interfaces, EEPROM, sequencing) is not built; confirm the mechanical drawing and stacking height before ordering standoffs.
- **`avionics-plate` has not adopted the library yet.** Its README/design-intent point here; that repo is still a recovery stub.
- **No license decision.** The `kicad/` content, `reference/cm5_pinout.csv` and `models/kicad_carriers.glb` share the repo's "no license chosen yet" status (see [`rights.md`](rights.md)).

See ADRs [`0005`](decisions/0005-kicad-footprints-and-reference-carriers.md) (library + plain carriers), [`0006`](decisions/0006-avionics-plate-carrier-and-viewer.md) (Avionics-Plate-shaped carrier and viewer integration) and [`0007`](decisions/0007-breakout-carrier-cm5-plate-stack-replacement.md) (6X breakout carrier, stack replacement, CM5 plate).
