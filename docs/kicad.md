# KiCad footprints, symbols and reference plain carriers

**Status: REFERENCE assets generated 2026-12-25 and checked with KiCad 8.0.4. Not yet checked against physical hardware.** The pin-1 end/column is derived by mirroring the DS-010/DS-012 bottom view (see [`pab-interface.md`](pab-interface.md#reading-the-datasheet-drawings-without-getting-mirrored)); the X1/X2 X positions come from the official Holybro assembly STEP.

This page covers the reusable KiCad library in [`kicad/`](../kicad/) and the two **reference plain carriers** built from it. They exist so downstream projects — first of all [`avionics-plate`](https://github.com/viterbo-hawkworks/avionics-plate) — can start from a correct 6X footprint/symbol instead of redrawing the DF40 land pattern.

- **Scope:** footprints, schematic symbols and two routed power-only plain carriers (X1-only and X1+X2).
- **Not in scope:** a complete PAB baseboard (no power path, protection, ID EEPROM, USB, IO MCU, Ethernet, signal breakout or firmware), 3D models, or hardware validation.

## 1. What is in `kicad/`

| Path | Contents |
|---|---|
| [`kicad/Pixhawk6X.pretty/`](../kicad/Pixhawk6X.pretty/) | Footprint library `Pixhawk6X` — 5 footprints (below) |
| [`kicad/Pixhawk6X.kicad_sym`](../kicad/Pixhawk6X.kicad_sym) | Symbol library `Pixhawk6X` — 5 symbols (below) |
| [`kicad/fp-lib-table`](../kicad/fp-lib-table), [`kicad/sym-lib-table`](../kicad/sym-lib-table) | Library tables for using `kicad/` itself as a KiCad project |
| [`kicad/carriers/pixhawk6x-plain-x1/`](../kicad/carriers/pixhawk6x-plain-x1/) | Reference plain carrier: **X1-only**, 5 V + GND routed |
| [`kicad/carriers/pixhawk6x-plain-pab/`](../kicad/carriers/pixhawk6x-plain-pab/) | Reference plain carrier: **full PAB (X1 + X2)**, 5 V + GND routed, X2 signals unrouted |
| [`tools/generate_kicad_assets.py`](../tools/generate_kicad_assets.py) | Generates the footprints, symbols and library tables from `reference/` |
| [`tools/generate_kicad_carriers.py`](../tools/generate_kicad_carriers.py) | Generates both carrier projects (schematic, PCB, project files) with KiCad's `pcbnew` |
| [`tools/check_kicad.py`](../tools/check_kicad.py) | Validation: footprints, symbols, ERC, netlist, DRC + schematic parity; writes [`reports/kicad-validation.json`](../reports/kicad-validation.json) |
| [`tools/render_kicad_previews.py`](../tools/render_kicad_previews.py) | Renders the preview images in [`docs/images/`](images/) |
| [`tools/kicad_sexp.py`](../tools/kicad_sexp.py) | Small S-expression reader/writer shared by the generator and checker |

Regenerate everything from the machine-readable data in [`reference/`](../reference/):

```powershell
python tools\generate_kicad_assets.py
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\generate_kicad_carriers.py
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\check_kicad.py
python tools\render_kicad_previews.py   # optional: needs pymupdf + pillow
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

5. **Payload Standard Avionics Plate note.** In [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) §5, the Avionics Plate has 4 × Ø6.0 mm access holes at **(±12.2, ±15.7) mm** (`AVP-M-007`) "if a 6X sits on a baseboard above this plate", and 4 × Ø2.0 mm holes at (±21.5, −26.0) / (±21.5, +32.0) mm (`AVP-M-008`) for the stock Holybro baseboard. The Ø6 pattern is exactly the 6X module hole pattern (±15.7, ±12.2) **rotated 90°**. So a carrier or plate that wants the 6X mounting screws to line up with those access holes must rotate the module footprint by 90° relative to the plate frame (or choose the plate holes to suit the unrotated carrier). Whether a future `avionics-plate` PCB replaces the mechanical plate or stacks on it is still open (see [`open-questions.md`](open-questions.md)).

6. **If hardware disagrees with the pin-1 orientation**, rotate both DF40 footprints (or only their pad-number assignment) by 180° in place; do not flip the composite footprint to the bottom layer. The generator is the place to make that change, so the library and both carriers stay in step.

## 6. Reference plain carriers

Both are **62 × 46 mm, 2-layer, 1.6 mm** KiCad 8 projects with the module footprint at board-local **(28.0, 23.0) mm**, four M3 NPTH corner holes at (4, 4), (58, 4), (4, 42), (58, 42), and **only two nets**: `+5V` and `GND`.

| Project | Module footprint | Power input | Caps | Nets and pin counts |
|---|---|---|---|---|
| `pixhawk6x-plain-x1` | `Pixhawk6X_Carrier_Module_X1` (X1 only) | `J1` 1×02 2.54 mm header: 1 = +5V, 2 = GND | `C1` 10 µF 0805 | `+5V` (6), `GND` (35), 67 single-pin no-connect nets |
| `pixhawk6x-plain-pab` | `Pixhawk6X_Carrier_Module` (X1 + X2) | `J1` 2×02 2.54 mm header: 1, 2 = +5V; 3, 4 = GND | `C1` 10 µF 0805, `C2` 100 nF 0603 | `+5V` (8), `GND` (51), 103 single-pin no-connect nets |

**Electrical design (identical in both):**

- `+5V` feeds `VDD_5V_IN` on X1 pins 49/51/53/55: a 0.2 mm tie bar links those four pads, a 0.4 mm neck leaves pin 51 to the right, then a **1.0 mm** trace runs to the header `+5V` pins and a 0.5 mm branch feeds the capacitor `+5V` pads. On `plain-pab` the two header `+5V` pins are tied with 1.0 mm.
- `GND` is a full-board pour on **F.Cu and B.Cu** (inset 0.5 mm from the board edge, solid pad connections). It connects every X1 GND pad (and every X2 GND pad on `plain-pab`), the four grounded holes `H1–H4` and the header/capacitor GND pins; the PTH holes also stitch the two pours together.
- No vias are needed. The board silkscreen states what it is: `PLAIN CARRIER (REF)` and `NOT A COMPLETE PAB BASEBOARD`.

**X1-only plain carrier** — [`kicad/carriers/pixhawk6x-plain-x1/`](../kicad/carriers/pixhawk6x-plain-x1/)

![X1-only plain carrier PCB](images/kicad-plain-x1-pcb.png)

**Full-PAB plain carrier** — [`kicad/carriers/pixhawk6x-plain-pab/`](../kicad/carriers/pixhawk6x-plain-pab/)

![Full-PAB plain carrier PCB](images/kicad-plain-pab-pcb.png)

Full-PAB schematic preview (A3 sheet; the X1-only sheet is A4): [`kicad-plain-pab-sch.png`](images/kicad-plain-pab-sch.png), [`kicad-plain-x1-sch.png`](images/kicad-plain-x1-sch.png).

**What the carriers are not.** They are **power-and-ground hookup references, not working PAB baseboards**. They have no power-path selector or input protection (the 5 V input must already be a clean 4.9–5.5 V rail; 6 V is the module's absolute maximum), no current-limited 5 V switches, no baseboard ID EEPROM or ID resistor, no USB, no debug connector, no IO MCU, no Ethernet PHY, CAN transceivers, RC input or PWM connectors, and no signal routing or breakout at all. On `plain-pab` the X2 pads exist on the PCB but carry only no-connect nets (GND excepted). The only purpose is to show the footprint placement, the pin-1 orientation, the grounded-hole hookup and a DRC-clean starting layout. **Do not fabricate as a complete carrier without adding the rest of the PAB baseboard blocks** ([`carrier-design.md`](carrier-design.md)).

**Bill of materials (both carriers):**

| Ref | Value | Footprint (KiCad standard library unless noted) | Notes |
|---|---|---|---|
| `U1` | 6X module socket footprint | `Pixhawk6X:Pixhawk6X_Carrier_Module` / `_X1` | Not a purchased part: the Pixhawk 6X module mounts above it on two Hirose DF40HC(3.0) receptacles (X1, and X2 on `plain-pab`) and M2 standoffs through `H1–H4`. Mate at 3.0 mm. The carrier-side receptacle part numbers are `DF40HC(3.0)-100DS-0.4V(58)` and `DF40HC(3.0)-50DS-0.4V(51)`; ordering/suffix details TBC. |
| `J1` | `5V_IN` | `Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical` (`plain-x1`) or `PinHeader_2x02_P2.54mm_Vertical` (`plain-pab`) | 5 V input, 6 V absolute maximum; pinout is on the silkscreen |
| `C1` | 10 µF | `Capacitor_SMD:C_0805_2012Metric` | Bulk capacitor on +5V (16 V+ X5R/X7R; no specific part number chosen) |
| `C2` | 100 nF | `Capacitor_SMD:C_0603_1608Metric` | `plain-pab` only |
| `MH1–MH4` | MountingHole | `MountingHole:MountingHole_3.2mm_M3` | M3 NPTH corner holes, excluded from BOM |

## 7. Validation

`tools/check_kicad.py` (KiCad 8 bundled Python, needs `pcbnew` and `kicad-cli`) is the source of truth; its latest result is [`reports/kicad-validation.json`](../reports/kicad-validation.json).

| Check | Result (KiCad 8.0.4) |
|---|---|
| **Total: all 77 checks in `tools/check_kicad.py`** | **77 of 77 passed** |
| Footprints load; DF40 pad size/pitch/columns/span/pin-1 orientation; composite offsets vs geometry JSON; grounded holes; courtyards; case envelope | passed |
| Symbol library pins/names/default footprints vs CSVs; `kicad-cli sym upgrade` accepts `Pixhawk6X.kicad_sym` | passed |
| `pixhawk6x-plain-x1`: ERC `--severity-all` | **0 violations** |
| `pixhawk6x-plain-x1`: DRC `--severity-all --schematic-parity` | **0 violations, 0 unconnected items, 0 parity issues** |
| `pixhawk6x-plain-x1`: netlist | `+5V` 6 pins, `GND` 35 pins, 67 single-pin `unconnected-(U1-…)` nets |
| `pixhawk6x-plain-pab`: ERC `--severity-all` | **0 violations** |
| `pixhawk6x-plain-pab`: DRC `--severity-all --schematic-parity` | **0 violations, 0 unconnected items, 0 parity issues** |
| `pixhawk6x-plain-pab`: netlist | `+5V` 8 pins, `GND` 51 pins, 103 single-pin `unconnected-(U1-…)` nets |
| Board structure (pcbnew): U1 at (28, 23) mm, 62 × 46 mm outline, pad nets equal to netlist, 1.0 mm `+5V` trace, filled GND pours on F.Cu and B.Cu | passed for both |

Notes:

- The checker exports the schematic netlist with `kicad-cli` and assigns every PCB pad net from it, so the board and schematic are guaranteed to agree, including the single-pin `unconnected-(U1-<pin>-Pad<pad>)` nets KiCad creates for no-connect pins. That is why `--schematic-parity` is clean without exceptions.
- `M3` mounting holes appear in both schematic and PCB (as `Mechanical:MountingHole` symbols) so footprint parity passes; they are non-plated, excluded from the BOM, and have no net.
- The boards were generated and verified with **KiCad 8.0.4**. KiCad 9 was not available here; the files use KiCad 8 formats and will be upgraded on first save in newer versions.
- The `.kicad_prl` local-settings files created by KiCad/Python runs are git-ignored. `reports/` and the preview images are generated.

## 8. Not included yet / next steps

- **No 3D models.** No footprint has a 3D model assigned. The official Holybro 6X STEP is not redistributed here (see [`rights.md`](rights.md)); a simple first-party STEP of the module envelope/receptacles could be added later if a KiCad 3D preview is wanted.
- **No signal breakout or functional baseboard blocks.** Those remain design work for `avionics-plate` (and [`carrier-design.md`](carrier-design.md) lists the blocks).
- **No hardware validation.** Pin-1 orientation, standoff/screw fit (M2), the 3.0 mm stack, solder paste/pad finish, and the DF40 land pattern all need checking against a physical module and the chosen fab's DFM rules before ordering.
- **No license decision.** The `kicad/` content is this repo's own generated work and shares the repo's "no license chosen yet" status. It derives only from published facts (DS-010 pin names, Hirose land-pattern dimensions, DS-010/DS-012 module geometry).
- **`avionics-plate` has not adopted the library yet.** Its README points here; that repo is still a recovery stub and should add the library tables/paths once it has a KiCad project to put them in.

See ADR [`0005`](decisions/0005-kicad-footprints-and-reference-carriers.md) for the decision record.
