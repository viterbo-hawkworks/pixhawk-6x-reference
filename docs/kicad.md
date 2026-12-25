# KiCad footprints, symbols and reference plain carriers

**Status: REFERENCE assets generated 2026-12-25 and checked with KiCad 8.0.4. Not yet checked against physical hardware.** The pin-1 end/column is derived by mirroring the DS-010/DS-012 bottom view (see [`pab-interface.md`](pab-interface.md#reading-the-datasheet-drawings-without-getting-mirrored)); the X1/X2 X positions come from the official Holybro assembly STEP.

This page covers the reusable KiCad library in [`kicad/`](../kicad/) and the three **reference plain carriers** built from it: two compact 62 × 46 mm boards (X1-only and full PAB) and one **shaped as the Payload Standard Avionics Plate**. They exist so downstream projects — first of all [`avionics-plate`](https://github.com/viterbo-hawkworks/avionics-plate) — can start from a correct 6X footprint/symbol instead of redrawing the DF40 land pattern. All three are also rendered in the [3D viewer](viewer.md) (*Baseboard / carrier under the 6X* select; presets *KiCad X1*, *KiCad PAB*, *KiCad Avionics Plate*).

- **Scope:** footprints, schematic symbols and three routed power-only plain carriers (X1-only, full X1+X2, and the Avionics-Plate-shaped full-PAB carrier).
- **Not in scope:** a complete PAB baseboard (no power path, protection, ID EEPROM, USB, IO MCU, Ethernet, signal breakout or firmware), footprint-embedded 3D models, or hardware validation.

## 1. What is in `kicad/`

| Path | Contents |
|---|---|
| [`kicad/Pixhawk6X.pretty/`](../kicad/Pixhawk6X.pretty/) | Footprint library `Pixhawk6X` — 6 footprints (below) |
| [`kicad/Pixhawk6X.kicad_sym`](../kicad/Pixhawk6X.kicad_sym) | Symbol library `Pixhawk6X` — 5 symbols (below) |
| [`kicad/fp-lib-table`](../kicad/fp-lib-table), [`kicad/sym-lib-table`](../kicad/sym-lib-table) | Library tables for using `kicad/` itself as a KiCad project |
| [`kicad/carriers/pixhawk6x-plain-x1/`](../kicad/carriers/pixhawk6x-plain-x1/) | Reference plain carrier: **X1-only**, 62 × 46 mm, 5 V + GND routed |
| [`kicad/carriers/pixhawk6x-plain-pab/`](../kicad/carriers/pixhawk6x-plain-pab/) | Reference plain carrier: **full PAB (X1 + X2)**, 62 × 46 mm, 5 V + GND routed, X2 signals unrouted |
| [`kicad/carriers/pixhawk6x-plain-avionics-plate/`](../kicad/carriers/pixhawk6x-plain-avionics-plate/) | Reference plain carrier: **Avionics-Plate-shaped**, 210 × 210 mm rounded diamond, wire cut-outs, M3 cardinal holes, 3.0 mm reference PCB, full PAB (X1 + X2) rotated −90°, 5 V + GND routed |
| [`tools/generate_kicad_assets.py`](../tools/generate_kicad_assets.py) | Generates the footprints, symbols and library tables from `reference/` |
| [`tools/generate_kicad_carriers.py`](../tools/generate_kicad_carriers.py) | Generates all three carrier projects (schematic, PCB, project files) with KiCad's `pcbnew` |
| [`tools/generate_kicad_carrier_glb.py`](../tools/generate_kicad_carrier_glb.py) | Builds `models/kicad_plain_carriers.glb` (the viewer's 3D models) from the three generated `.kicad_pcb` files |
| [`tools/check_kicad.py`](../tools/check_kicad.py) | Validation: footprints, symbols, ERC, netlist, DRC + schematic parity, board structure and the carrier GLB; writes [`reports/kicad-validation.json`](../reports/kicad-validation.json) |
| [`tools/render_kicad_previews.py`](../tools/render_kicad_previews.py) | Renders the preview images in [`docs/images/`](images/) |
| [`tools/kicad_sexp.py`](../tools/kicad_sexp.py) | Small S-expression reader/writer shared by the generators and checker |

Regenerate everything from the machine-readable data in [`reference/`](../reference/):

```powershell
python tools\generate_kicad_assets.py
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\generate_kicad_carriers.py
python tools\generate_kicad_carrier_glb.py     # models/kicad_plain_carriers.glb (needs numpy + pygltflib)
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\check_kicad.py
python tools\render_kicad_previews.py          # optional: needs pymupdf + pillow
python ..\..\hardware-viewer\tools\build_viewer.py viewer.json   # rebuild docs/index.html after the GLB changes
```

## 2. Orientation contract (read this first)

Everything is drawn in **carrier top view, carrier component side up**, with the module's **microSD card slot on the left**. This is the same frame as [`pab_carrier_top_view.png`](images/pab_carrier_top_view.png) and [`reference/pab_module_geometry.json`](../reference/pab_module_geometry.json).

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

**Y is negated between the two frames.** `pab_module_geometry.json` is written Y-up; KiCad footprint and board files use Y-down when the board is viewed from the top. So "pin 1 at −Y (bottom)" in the JSON is **+9.8 mm** in the footprint, and the geometry hole at (−15.7, **+12.2**) becomes `H3` at (−15.7, **−12.2**) in the KiCad frame. `check_kicad.py` verifies this mapping against the JSON on every run.

**Verification caveat.** DS-010 p. 11 and DS-012 p. 9 draw the module **bottom view**, so pin-1 end and odd/even column are derived by mirroring that figure. The X positions were checked against Holybro's official `pixhawk6x-REV8-basev2-A-rc08.stp`. **Confirm pin 1 on a physical 6X before releasing a board.** If it turns out mirrored, the fix is to rotate the two connector footprints (or their pad numbering) 180° in place about their centres — not to flip the module to the bottom side.

## 3. Footprints — `kicad/Pixhawk6X.pretty/`

| Footprint | Pads | What it is |
|---|---|---|
| `Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm` | 100 SMD (`1..100`) | **X1** carrier receptacle land pattern, long axis along Y, pin 1 bottom-right. Body A = 22.6 mm, terminal span B = 19.6 mm. |
| `Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm` | 50 SMD (`1..50`) | **X2** carrier receptacle land pattern, long axis along Y, pin 1 bottom-right. Body A = 12.6 mm, terminal span B = 9.6 mm. |
| `Pixhawk6X_Carrier_Module` | 154 SMD + 4 PTH | **Full-PAB composite**: module PCB outline, X1 pads `X1_1..X1_100`, X2 pads `X2_1..X2_50`, four grounded M2 holes `H1..H4`. Origin = module PCB centre. |
| `Pixhawk6X_Carrier_Module_X1` | 104 SMD + 4 PTH | **X1-only composite**: same as above without the X2 land pattern (for carriers that deliberately omit X2). |
| `Pixhawk6X_MountingHole_M2_Grounded` | 1 PTH (`H1`) | One grounded M2 hole (2.0 mm drill, 3.6 mm pad), for use alongside the standalone X1/X2 footprints. |
| `Pixhawk6X_MountingHole_M3_NPTH` | 1 NPTH | Non-plated **3.0 mm** hole matching the Payload Standard Avionics Plate cardinal holes (AVP-M-006); mechanical only (excluded from BOM/pos files), no net. Used by the Avionics-Plate-shaped carrier at plate (±100, 0) / (0, ±100) mm. |

**DF40HC land pattern** (Hirose DF40 catalog, Jan. 2025, p. 10 *Recommended PCB Pattern*, DF40HC without retention tab; DF40 Series Guideline ETAD-H1015-00 §1.2.1):

- 0.40 mm pitch; pad **0.70 × 0.20 mm**, roundrect `rratio 0.25`, on `F.Cu` / `F.Mask` / `F.Paste`.
- Two pad columns 3.08 mm apart — centre lines at **±1.54 mm**; pad outer span 3.78 mm, inner gap 2.38 mm.
- Pad centres run from **+B/2 to −B/2** along Y: B = 19.6 mm (100-pin) or 9.6 mm (50-pin). Odd pins at x = +1.54 mm, even pins at x = −1.54 mm.
- Housing (F.Fab): 22.6 × 2.94 mm (X1) or 12.6 × 2.94 mm (X2), 2.9 mm high on a 3.0 mm stack; the F.Fab outline is chamfered at the pin-1 corner.
- F.SilkS: U-shaped outline beside the pad rows plus a filled pin-1 triangle just below pad 1 (no silk over pads).
- F.CrtYd: 4.78 mm wide × (A + 1.0) mm long, i.e. the land pattern outer span 3.78 × A plus 0.5 mm.
- **Hirose keep-clear note:** for 2.5–4.0 mm stacking the guideline gives `Y = 0.92 mm MAX` between the hatched, mated-terminal zones of the two pad columns and says *"Patterning of different signals is unacceptable on the area indicated by hatching"*. In practice: do not route other nets through or alongside the connector pad field; use ordinary copper clearance plus the DF40 pad geometry.

The geometry was generated from the Hirose data and cross-checked against the layout of KiCad's official `Connector_Hirose_DF40` footprint (same 0.2 × 0.7 mm pads at ±1.54 mm and B spans). No KiCad library file is copied into this repo.

**Composite footprint extras:** module PCB 36.00 × 29.00 mm R2.30 drawn on `F.Fab`; grounded holes 2.0 mm drill / 3.6 mm pad on a 31.40 × 24.40 mm pattern (2.30 mm in from the PCB edges, i.e. concentric with the corner radii); silkscreen pin-1 triangles + `X1` / `X2` / `PIXHAWK 6X` labels; dashed `Dwgs.User` 38.80 × 31.80 mm case envelope; `Cmts.User` provenance notes. The composite footprint has **no 3D model** assigned.

## 4. Symbols — `kicad/Pixhawk6X.kicad_sym`

| Symbol | Pins | Pin numbers | Default footprint |
|---|---|---|---|
| `Pixhawk6X_X1` | 100 | `1..100`, odd pins left, even pins right | `Pixhawk6X:Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm` |
| `Pixhawk6X_X2` | 50 | `1..50`, odd pins left, even pins right | `Pixhawk6X:Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm` |
| `Pixhawk6X_Carrier_Module` | 158 | `X1_1..X1_100`, `X2_1..X2_50`, `H1..H4` (GND) | `Pixhawk6X:Pixhawk6X_Carrier_Module` |
| `Pixhawk6X_Carrier_Module_X1` | 104 | `X1_1..X1_100`, `H1..H4` (GND) | `Pixhawk6X:Pixhawk6X_Carrier_Module_X1` |
| `Pixhawk6X_MountingHole` | 1 | `H1` (GND) | `Pixhawk6X:Pixhawk6X_MountingHole_M2_Grounded` |

- Pin **names** are the DS-010 signal names from [`reference/pab_x1_pinout.csv`](../reference/pab_x1_pinout.csv) and [`pab_x2_pinout.csv`](../reference/pab_x2_pinout.csv), verbatim (duplicate `GND` names are intentional; X2's reserved pins keep their `SPARE09`..`SPARE15` names).
- Pin **numbers** match the pad names of the paired footprint, so the composite symbol must be used with the composite footprint (and `Pixhawk6X_Carrier_Module_X1` with `Pixhawk6X_Carrier_Module_X1`). The standalone `Pixhawk6X_X1` / `Pixhawk6X_X2` symbols pair with the standalone DF40 footprints plus (optionally) `Pixhawk6X_MountingHole`.
- All pins are **passive** (connector-like): there are no power-input pins, so ERC does not demand power flags; use net labels or power symbols as you like. `+5V` / `GND` in the carriers are plain nets.
- The composite symbols are wide (81.28 mm body, 5.08 mm pins) so the longest signal names (`I2C3_SDA_BASE_MS5611_BARBED_EXTERNAL1`, 36 characters) fit inside the body at 1.27 mm text. The full module symbol is 203 mm tall (79 rows); the X1-only one is 137 mm tall.

## 5. Using the library in a carrier project (e.g. `avionics-plate`)

1. **Bring in the libraries.** Either copy `kicad/Pixhawk6X.pretty` and `kicad/Pixhawk6X.kicad_sym` into the project, or add rows to the project's `fp-lib-table` / `sym-lib-table` pointing at a checkout of this repo, for example:

   ```
   (lib (name "Pixhawk6X")(type "KiCad")(uri "${KIPRJMOD}/../pixhawk-6x-reference/kicad/Pixhawk6X.pretty")(options "")(descr "Pixhawk 6X PAB carrier footprints (reference)"))
   (lib (name "Pixhawk6X")(type "KiCad")(uri "${KIPRJMOD}/../pixhawk-6x-reference/kicad/Pixhawk6X.kicad_sym")(options "")(descr "Pixhawk 6X PAB carrier symbols (reference)"))
   ```

   Copying is safer for a long-lived project: this repo's own content has **no license chosen yet** (see [`rights.md`](rights.md)), so record where a copy came from and check the license position before publishing.

2. **Place the footprint.** For a full PAB carrier put `Pixhawk6X:Pixhawk6X_Carrier_Module` with **rotation 0** at the module PCB centre: microSD left, X1 right, X2 left, pin 1 bottom-right. For an X1-only carrier use `Pixhawk6X:Pixhawk6X_Carrier_Module_X1`. If you prefer separate footprints, place `Pixhawk6X:Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm` at module centre **+ (10.90, 0)**, `Pixhawk6X:Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm` at **(−15.00, 0)** and four `Pixhawk6X_MountingHole_M2_Grounded` at **±(15.70, 12.20)**, all unrotated.

3. **Schematic ↔ PCB.** Use the matching symbol (`Pixhawk6X_Carrier_Module` or `_X1`), or the separate `Pixhawk6X_X1` / `Pixhawk6X_X2` symbols with the separate footprints. The four grounded holes are pins `H1..H4` (name `GND`) on the composite symbols; connect them to `GND`.

4. **Layout rules that go with the footprint** (from [`pab-interface.md`](pab-interface.md)):
   - Mated board-to-board spacing is **3.0 mm**; only low-profile parts can sit under the module, and DS-010 recommends planning the thermal path for the underside M7.
   - The four Ø2.0 mm holes have 3.6 mm pads meant to be tied to **GND** through metal M2 standoffs/screws (hardware sizes TBC).
   - `VDD_5V_IN` (X1 49/51/53/55) wants a **≥ 1 mm** path with ≥ 2 vias per layer change; keep impedance-controlled pairs (USB 90 Ω, Ethernet 100 Ω) out of plane splits and keep ground-fill copper at least 3× the pair gap away from USB/Ethernet differential pairs.
   - Do not route other signals in the DF40 mated-terminal zone (the Hirose `Y = 0.92 mm MAX` keep-clear).
   - Pads are 0.20 × 0.70 mm on 0.40 mm pitch with a 0.20 mm edge-to-edge gap: a 0.2 mm netclass clearance is at the limit; the plain carriers use 0.2 mm and pass KiCad 8 DRC, but any finer rule needs a fab capability check.

5. **Payload Standard Avionics Plate note — and the Avionics-Plate-shaped carrier.** In [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) §5, the Avionics Plate has 4 × Ø6.0 mm access holes at **(±12.2, ±15.7) mm** (`AVP-M-007`) "if a 6X sits on a baseboard above this plate", and 4 × Ø2.0 mm holes at (±21.5, −26.0) / (±21.5, +32.0) mm (`AVP-M-008`) for the stock Holybro baseboard. The Ø6 pattern is exactly the 6X module hole pattern (±15.7, ±12.2) **rotated 90°**. So a carrier or plate that wants the 6X mounting screws to line up with those access holes must rotate the module footprint by 90° relative to the plate frame (or choose the plate holes to suit the unrotated carrier). [`pixhawk6x-plain-avionics-plate`](../kicad/carriers/pixhawk6x-plain-avionics-plate/) does exactly that: its board outline, wire cut-outs, cardinal M3 holes and thickness follow the Payload Standard Avionics Plate, with the 6X footprint **rotated −90°** in the plate frame so its four grounded M2 holes land on the (±12.2, ±15.7) mm pattern (replacing the Ø6 access holes; the stock-baseboard Ø2 holes are omitted). Whether a future `avionics-plate` PCB replaces the mechanical plate or stacks on it is still open (see [`open-questions.md`](open-questions.md)).

6. **If hardware disagrees with the pin-1 orientation**, rotate both DF40 footprints (or only their pad-number assignment) by 180° in place; do not flip the composite footprint to the bottom layer. The generator is the place to make that change, so the library and both carriers stay in step.

## 6. Reference plain carriers

Three **power-and-ground-only** carrier projects, all generated by `tools/generate_kicad_carriers.py` from the `Pixhawk6X` library. Every carrier has an A3 schematic (full-PAB symbols U1, J1 2×02 5 V header, C1, C2, MH1–MH4) and a KiCad PCB; the schematic netlist drives the PCB pad nets.

| Project | Board shape / size | Module footprint | Power input | Caps | Nets and pin counts |
|---|---|---|---|---|---|
| `pixhawk6x-plain-x1` | 62 × 46 mm rectangle, 2 layers, 1.6 mm | `Pixhawk6X_Carrier_Module_X1` (X1 only), at (28, 23) mm, rotation 0 | `J1` 1×02 2.54 mm header: 1 = +5V, 2 = GND | `C1` 10 µF 0805 | `+5V` (6), `GND` (35), 67 single-pin no-connect nets |
| `pixhawk6x-plain-pab` | 62 × 46 mm rectangle, 2 layers, 1.6 mm | `Pixhawk6X_Carrier_Module` (X1 + X2), at (28, 23) mm, rotation 0 | `J1` 2×02 2.54 mm header: 1, 2 = +5V; 3, 4 = GND | `C1` 10 µF 0805, `C2` 100 nF 0603 | `+5V` (8), `GND` (51), 103 single-pin no-connect nets |
| **`pixhawk6x-plain-avionics-plate`** | **210 × 210 mm rounded 45° diamond (R5 tips), 2 layers, 3.0 mm reference PCB** | `Pixhawk6X_Carrier_Module` (X1 + X2), at plate centre (board 110, 110) mm, **rotation −90°** | `J1` 2×02 2.54 mm header: 1, 2 = +5V; 3, 4 = GND | `C1` 10 µF 0805, `C2` 100 nF 0603 | `+5V` (8), `GND` (51), 103 single-pin no-connect nets |

### Compact carriers (`pixhawk6x-plain-x1`, `pixhawk6x-plain-pab`)

Both are **62 × 46 mm, 2-layer, 1.6 mm** boards with the module footprint at board-local **(28.0, 23.0) mm**, four M3 NPTH corner holes at (4, 4), (58, 4), (4, 42), (58, 42), and **only two nets**: `+5V` and `GND`.

- `+5V` feeds `VDD_5V_IN` on X1 pins 49/51/53/55: a 0.2 mm tie bar links those four pads, a 0.4 mm neck leaves pin 51 to the right, then a **1.0 mm** trace runs to the header `+5V` pins and a 0.5 mm branch feeds the capacitor `+5V` pads. On `plain-pab` the two header `+5V` pins are tied with 1.0 mm.
- `GND` is a full-board pour on **F.Cu and B.Cu** (inset 0.5 mm from the board edge, solid pad connections). It connects every X1 GND pad (and every X2 GND pad on `plain-pab`), the four grounded holes `H1–H4` and the header/capacitor GND pins; the PTH holes also stitch the two pours together.
- No vias are needed. The board silkscreen states what it is: `PLAIN CARRIER (REF)` and `NOT A COMPLETE PAB BASEBOARD`.

![X1-only plain carrier PCB](images/kicad-plain-x1-pcb.png)

![Full-PAB plain carrier PCB](images/kicad-plain-pab-pcb.png)

### Avionics-Plate-shaped carrier (`pixhawk6x-plain-avionics-plate`)

This board **is shaped as the Payload Standard Avionics Plate** ([`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) §5) so it can replace a stock baseboard directly on the Avionics Plate stack:

| Feature | Value | Payload Standard reference |
|---|---|---|
| Outline | 45° rounded diamond, bbox **210 × 210 mm**, R5 tip arcs centred at plate (±100, 0) / (0, ±100) mm, tips reaching ±105 mm on the axes; straight sides are the outer common tangents (x ± y = 107.071 mm) | AVP-M-001 |
| Thickness | **3.0 mm** reference PCB (`(general (thickness 3.0))`; 2 copper layers) — stack-up TBC for fabrication | AVP-M-002 (reference 3.00 mm plate at z = 11..14 mm) |
| Wire cut-out 1 | **35 × 15 mm ellipse** at plate (0, +80) mm (board (110, 30) mm), closed Edge.Cuts loop of 72 segments | AVP-M-004 |
| Wire cut-out 2 | **50 × 20 mm, R5 rounded-rectangle slot** at plate (0, −55) mm (board (110, 165) mm), 4 lines + 4 arcs | AVP-M-005 |
| Mounting holes `MH1–MH4` | 4 × **Ø3.0 mm NPTH** at plate (+100, 0), (0, +100), (−100, 0), (0, −100) mm (`Pixhawk6X_MountingHole_M3_NPTH`) | AVP-M-006 |
| Module footprint | `Pixhawk6X_Carrier_Module` at the plate centre, **rotated −90°**: module +X (X1 side) points to plate −Y, toward the slot cut-out. The four grounded M2 holes `H1–H4` land at plate **H1 (+12.2, +15.7)**, **H2 (+12.2, −15.7)**, **H3 (−12.2, +15.7)**, **H4 (−12.2, −15.7)** mm | replaces the Ø6 access holes of AVP-M-007 |
| Stock-baseboard holes | Omitted — the 4 × Ø2.0 mm holes at (±21.5, −26.0) / (±21.5, +32.0) mm are only for bolting a stock Holybro baseboard onto a plate | AVP-M-008 (not applicable) |
| Power | `J1` 2×02 header at plate (25, −18) mm (pins 1, 2 = +5V; 3, 4 = GND), `C1` 10 µF 0805 at (25, −25) mm, `C2` 100 nF 0603 at (25, −29) mm, GND pours on F.Cu and B.Cu clipped to the outline and wire cut-outs | — |

`+5V` leaves the side-by-side X1 pads 49–55 (rotated onto one row at board y = 122.44 mm): a 0.2 mm tie bar across pins 49..55, a 0.4 mm neck down from pin 51, a 0.4 mm run passing between the X1 pad row and the grounded hole H2 (clearances 0.41 / 0.30 mm), then a **1.0 mm** bus (x = 125.6 → 131.0 mm, then to `J1` pins 1–2 at y = 128.0 mm) and 0.5 mm capacitor branches. The zones are plain rectangles larger than the board; KiCad's zone filler clips them to the board outline and subtracts the two cut-outs when the board is loaded with its project file (that is why the fill step reloads the saved board — the committed pours follow the diamond exactly and leave the cut-outs empty).

Plate-frame coordinates (X across, Y depth, Y up) map to the KiCad board (Y down) as `X_k = 110 + X_p`, `Y_k = 110 − Y_p`; the viewer model maps them to the stack frame as `X = 3.0 − Y_p`, `Z = −X_p`, the same placement as the recovered Avionics Plate in `models/payload_standard_stack.glb`.

![Avionics-Plate-shaped plain carrier PCB](images/kicad-plain-avionics-plate-pcb.png)

Schematic previews: [`kicad-plain-x1-sch.png`](images/kicad-plain-x1-sch.png), [`kicad-plain-pab-sch.png`](images/kicad-plain-pab-sch.png), [`kicad-plain-avionics-plate-sch.png`](images/kicad-plain-avionics-plate-sch.png). The 3D viewer shows the carriers under the 6X via the *Baseboard / carrier* select (presets *KiCad X1*, *KiCad PAB*, *KiCad Avionics Plate*) — see [`viewer.md`](viewer.md).

**What the carriers are not.** They are **power-and-ground hookup references, not working PAB baseboards**. They have no power-path selector or input protection (the 5 V input must already be a clean 4.9–5.5 V rail; 6 V is the module's absolute maximum), no current-limited 5 V switches, no baseboard ID EEPROM or ID resistor, no USB, no debug connector, no IO MCU, no Ethernet PHY, CAN transceivers, RC input or PWM connectors, and no signal routing or breakout at all. On `plain-pab` and `plain-avionics-plate` the X2 pads exist on the PCB but carry only no-connect nets (GND excepted). The only purposes are to show the footprint placement, the pin-1 orientation, the grounded-hole hookup, the Avionics Plate outline option and a DRC-clean starting layout. **Do not fabricate as a complete carrier without adding the rest of the PAB baseboard blocks** ([`carrier-design.md`](carrier-design.md)).

**Bill of materials (all three carriers):**

| Ref | Value | Footprint (KiCad standard library unless noted) | Notes |
|---|---|---|---|
| `U1` | 6X module socket footprint | `Pixhawk6X:Pixhawk6X_Carrier_Module` (full PAB) or `Pixhawk6X:Pixhawk6X_Carrier_Module_X1` (`plain-x1`) | Not a purchased part: the Pixhawk 6X module mounts above it on two Hirose DF40HC(3.0) receptacles (X1, and X2 on the full-PAB carriers) and M2 standoffs through `H1–H4`. Mate at 3.0 mm. The carrier-side receptacle part numbers are `DF40HC(3.0)-100DS-0.4V(58)` and `DF40HC(3.0)-50DS-0.4V(51)`; ordering/suffix details TBC. |
| `J1` | `5V_IN` | `Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical` (`plain-x1`) or `PinHeader_2x02_P2.54mm_Vertical` (`plain-pab`, `plain-avionics-plate`) | 5 V input, 6 V absolute maximum; pinout is on the silkscreen |
| `C1` | 10 µF | `Capacitor_SMD:C_0805_2012Metric` | Bulk capacitor on +5V (16 V+ X5R/X7R; no specific part number chosen) |
| `C2` | 100 nF | `Capacitor_SMD:C_0603_1608Metric` | Full-PAB carriers only |
| `MH1–MH4` | MountingHole | `MountingHole:MountingHole_3.2mm_M3` (`plain-x1`, `plain-pab`: M3 corner holes) or `Pixhawk6X:Pixhawk6X_MountingHole_M3_NPTH` (`plain-avionics-plate`: 3.0 mm cardinal holes) | NPTH mechanical holes, excluded from BOM |

## 7. Validation

`tools/check_kicad.py` (KiCad 8 bundled Python, needs `pcbnew` and `kicad-cli`) is the source of truth; its latest result is [`reports/kicad-validation.json`](../reports/kicad-validation.json).

| Check | Result (KiCad 8.0.4) |
|---|---|
| **Total: all 120 checks in `tools/check_kicad.py`** | **120 of 120 passed** |
| Footprints load; DF40 pad size/pitch/columns/span/pin-1 orientation; composite offsets vs geometry JSON; grounded holes; courtyards; case envelope; six expected footprint files | passed |
| Symbol library pins/names/default footprints vs CSVs; `kicad-cli sym upgrade` accepts `Pixhawk6X.kicad_sym` | passed |
| `pixhawk6x-plain-x1`: ERC `--severity-all` | **0 violations** |
| `pixhawk6x-plain-x1`: DRC `--severity-all --schematic-parity` | **0 violations, 0 unconnected items, 0 parity issues** |
| `pixhawk6x-plain-x1`: netlist / structure | `+5V` 6 pins, `GND` 35 pins, 67 single-pin nets; U1 at (28, 23), 62 × 46 mm, 1.6 mm |
| `pixhawk6x-plain-pab`: ERC / DRC | **0 violations** / **0 violations, 0 unconnected, 0 parity** |
| `pixhawk6x-plain-pab`: netlist / structure | `+5V` 8 pins, `GND` 51 pins, 103 single-pin nets; U1 at (28, 23), 62 × 46 mm, 1.6 mm |
| `pixhawk6x-plain-avionics-plate`: ERC `--severity-all` | **0 violations** |
| `pixhawk6x-plain-avionics-plate`: DRC `--severity-all --schematic-parity` | **0 violations, 0 unconnected items, 0 parity issues** |
| `pixhawk6x-plain-avionics-plate`: netlist / structure | `+5V` 8 pins, `GND` 51 pins, 103 single-pin nets; 210 × 210 mm, 3.0 mm thick, U1 at (110, 110) rotation 270° (−90°); grounded holes at plate (±12.2, ±15.7); Edge.Cuts = 8 outer items + 72 ellipse segments + 8 slot items; ellipse 35 × 15 at plate (0, +80); slot 50 × 20 at plate (0, −55); 4× 3.0 mm NPTH cardinal holes; GND pours clipped to the outline (F.Cu 21,362 mm², B.Cu 21,470 mm²) |
| Board structure (pcbnew, all carriers): pad nets equal to netlist, 1.0 mm `+5V` trace (widths 0.2 / 0.4 / 0.5 / 1.0 mm), filled GND pours on F.Cu and B.Cu | passed |
| `models/kicad_plain_carriers.glb`: valid glTF 2, unique node names, triangles with matching POSITION/NORMAL counts, stack-frame bounds for `kicad_carrier_x1` / `kicad_carrier_pab` (X −25..37, Y 0.40..2.07, Z −23..23 mm) and `kicad_carrier_avionics_plate` (X −102..108, Y −1.0..2.07, Z −105..105 mm) | passed (12,709 triangles, 930,540 bytes) |

Notes:

- The checker exports the schematic netlist with `kicad-cli` and checks that every PCB pad net matches it, including the single-pin `unconnected-(U1-<pin>-Pad<pad>)` nets KiCad creates for no-connect pins. That is why `--schematic-parity` is clean without exceptions; the generator assigns pad nets from the same exported netlist.
- Mounting holes appear in both schematic and PCB (as `Mechanical:MountingHole` symbols with the matching footprint) so footprint parity passes; they are non-plated, excluded from the BOM, and have no net.
- The boards were generated and verified with **KiCad 8.0.4**. KiCad 9 was not available here; the files use KiCad 8 formats and will be upgraded on first save in newer versions.
- The `.kicad_prl` local-settings files created by KiCad/Python runs are git-ignored. `reports/` and the preview images are generated. Regenerating the `.kicad_pcb` files can jitter a few poured-zone vertices in the last decimals; re-run `check_kicad.py` after any regeneration.

## 8. Not included yet / next steps

- **No 3D model inside the footprint files.** The footprints assign no 3D model and contain no Holybro geometry; instead `tools/generate_kicad_carrier_glb.py` builds `models/kicad_plain_carriers.glb` from the three generated KiCad boards for the 3D viewer (board body + cut-outs, F.Cu tracks, pads, drills, F.SilkS graphics; ground pours and silkscreen text are not meshed). A first-party STEP of the module envelope/receptacles could be added later if a KiCad 3D preview is wanted.
- **No signal breakout or functional baseboard blocks.** Those remain design work for `avionics-plate` (and [`carrier-design.md`](carrier-design.md) lists the blocks).
- **No hardware validation.** Pin-1 orientation, standoff/screw fit (M2, and M3 at the four cardinal holes), the 3.0 mm stack, the 3.0 mm Avionics-Plate-shaped PCB thickness, solder paste/pad finish and the DF40 land pattern all need checking against a physical module, the recovered plate and the chosen fab's DFM rules before ordering.
- **`avionics-plate` has not adopted the library yet.** Its README points here; that repo is still a recovery stub and should add the library tables/paths and decide whether the PCB replaces or stacks on the mechanical plate.
- **No license decision.** The `kicad/` content and `models/kicad_plain_carriers.glb` are this repo's own generated work and share the repo's "no license chosen yet" status. They derive only from published facts (DS-010 pin names, Hirose land-pattern dimensions, DS-010/DS-012 module geometry, Payload Standard Avionics Plate outline) and this repo's own boards.

See ADR [`0005`](decisions/0005-kicad-footprints-and-reference-carriers.md) (library + plain carriers) and [`0006`](decisions/0006-avionics-plate-carrier-and-viewer.md) (Avionics-Plate-shaped carrier and KiCad carriers in the 3D viewer).
