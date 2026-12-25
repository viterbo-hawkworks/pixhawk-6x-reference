# 0005 — KiCad footprints, symbols, and reference plain carriers for the Pixhawk 6X

- **Date:** 2026-12-25
- **Status:** Accepted; extended by [ADR 0006](0006-avionics-plate-carrier-and-viewer.md)
- **Deciders:** Jon Fortney (interim custodian, Viterbo HAWK WORKS)

## Context

The repo had the 6X electrical and mechanical interface (PAB X1/X2 pinouts, module geometry, connector positions, DF40HC part numbers) but no KiCad assets. `avionics-plate` needs to start a 6X carrier PCB, and each new carrier would otherwise redraw the same parts: the 100-pin X1 and 50-pin X2 DF40HC(3.0) land patterns, module placement with four grounded M2 holes, symbols named after DS-010 signals, and a DRC-clean power/ground hookup.

DS-010 mentions an Altium footprint in a non-public support folder, and the installed KiCad 8 libraries did not include a DF40 footprint. The land pattern had to be built from Hirose's published data.

## Decision

1. **Generate a KiCad 8 library from `reference/`.** `tools/generate_kicad_assets.py` (standard library only) reads `reference/pab_module_geometry.json`, `reference/pab_x1_pinout.csv`, and `reference/pab_x2_pinout.csv` and writes:
   - `kicad/Pixhawk6X.pretty/`: `Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm`, `Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm`, composite `Pixhawk6X_Carrier_Module` and `Pixhawk6X_Carrier_Module_X1`, and `Pixhawk6X_MountingHole_M2_Grounded`.
   - `kicad/Pixhawk6X.kicad_sym`: `Pixhawk6X_X1`, `Pixhawk6X_X2`, `Pixhawk6X_Carrier_Module`, `Pixhawk6X_Carrier_Module_X1`, `Pixhawk6X_MountingHole`.
   - `kicad/fp-lib-table` and `kicad/sym-lib-table`.
2. **One orientation everywhere: carrier top view, KiCad Y-down.** Module PCB centre at the origin, microSD left, X1 right (+10.90, 0), X2 left (−15.00, 0), pin 1 bottom-right, odd pins running up the +X column. The Y axis of the Y-up `pab_module_geometry.json` is negated; the checker verifies the mapping. Standalone DF40 footprints use this carrier orientation (long axis Y) rather than KiCad's generic long-axis-X orientation, so rotation 0 is correct.
3. **Pad and pin numbering.** Standalone DF40 footprints use `1..100` / `1..50` and pair with `Pixhawk6X_X1` / `Pixhawk6X_X2`. Composite footprints use `X1_1..X1_100`, `X2_1..X2_50`, and grounded holes `H1..H4`, paired with matching composite symbols using DS-010 signal names. All symbol pins are passive. The composite symbol is wide enough for the longest DS-010 names.
4. **Land pattern from Hirose data, not copied files.** Pad geometry comes from the Hirose DF40 catalog (Jan. 2025, p. 10) and DF40 guideline ETAD-H1015-00 §1.2.1: 0.40 mm pitch, 0.20 × 0.70 mm pads, columns at ±1.54 mm, spans 19.6 / 9.6 mm, and 0.92 mm mated-terminal keep-clear for 2.5–4.0 mm stacking. Cross-checked against KiCad's official `Connector_Hirose_DF40` footprint; no KiCad library file is copied. Footprint descriptions cite the source and the hardware caveat.
5. **No 3D models or vendor CAD in the library.** Footprints carry no 3D model. Holybro STEP files stay un-redistributed; the viewer uses its converted GLBs under the existing rights record ([`rights.md`](../rights.md)).
6. **Two routed, DRC-clean reference plain carriers.** `tools/generate_kicad_carriers.py` (KiCad 8 `pcbnew`) builds:
   - `pixhawk6x-plain-x1`: X1-only composite footprint, `J1` 1×02 2.54 mm 5 V input, `C1` 10 µF 0805, +5V routed to a 1.0 mm bus, GND pours on F.Cu and B.Cu.
   - `pixhawk6x-plain-pab`: full-PAB composite footprint, `J1` 2×02 header (1, 2 = +5V; 3, 4 = GND), `C1` 10 µF, `C2` 100 nF, same +5V routing, GND pours on every X1 and X2 ground pad. X2 signal pads and remaining X1 pads are no-connect.
   Both are 62 × 46 mm, 2-layer, with four M3 NPTH corner holes, the module at board-local (28, 23) mm, `+5V` and `GND` nets, and silkscreen warnings that they are not complete PAB baseboards. PCB pad nets come from the exported schematic netlist so `kicad-cli pcb drc --schematic-parity` passes.
7. **Validation is checked in.** `tools/check_kicad.py` (KiCad's Python, `pcbnew`, `kicad-cli`) checks footprint geometry against the JSON/CSVs, symbol pins and default footprints, `sym upgrade`, ERC, netlist membership, DRC with schematic parity, and board structure, and writes `reports/kicad-validation.json`. At this ADR: 77/77 checks, ERC 0, DRC 0 violations / 0 unconnected / 0 parity issues for both carriers under KiCad 8.0.4. `tools/render_kicad_previews.py` renders the preview images.
8. **Docs and rights.** Added [`docs/kicad.md`](../kicad.md) (orientation contract, library reference, usage, rotation note, limits, validation). Updated README, `carrier-design.md`, `open-questions.md`, `provenance.md`, `rights.md`, and CHANGELOG. The generated files inherit the repo's "no license chosen yet" status; Hirose and Pixhawk data are cited facts.

## Consequences

- `avionics-plate` or another carrier project can add the `Pixhawk6X` library, place one composite footprint at rotation 0, and get the X1/X2 pad geometry, grounded holes, outline, courtyard, and case envelope without rebuilding the DF40 pattern.
- Pin 1 end and column are derived by mirroring bottom-view drawings, not verified on hardware. If a physical 6X shows the opposite, rotate both DF40 connector footprints or their pad numbering 180° in place in the generator and regenerate. X1/X2 X positions come from Holybro's assembly and do not change.
- Use the `_X1` composite footprint for X1-only carriers; the full footprint has 154 pads.
- The plain carriers are not fabricable PAB baseboards. They lack the power path, protection, ID EEPROM, USB, IO MCU, transceivers, connectors, and signal routing. They exist for footprint placement, power/ground hookup, and a clean DRC baseline. Carrier design and board-ID/firmware work stay with `avionics-plate`.
- Adding KiCad 9 later should only require re-running the generator and checker and confirming the checks pass.
