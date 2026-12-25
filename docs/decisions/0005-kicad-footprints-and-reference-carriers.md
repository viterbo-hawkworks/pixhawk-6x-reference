# 0005 — KiCad footprints, symbols and reference plain carriers for the Pixhawk 6X

- **Date:** 2026-12-25
- **Status:** Accepted
- **Deciders:** Jon Fortney (interim custodian, Viterbo HAWK WORKS)

## Context

The repository had compiled the electrical and mechanical interface of the Pixhawk 6X (PAB X1/X2 pinouts, module PCB/hole geometry, connector X positions, DF40HC receptacle part numbers) but contained **no KiCad assets**. ADR 0001 and [`carrier-design.md`](../carrier-design.md) §6 listed "No KiCad symbols or footprints" as the next concrete gap.

The downstream [`avionics-plate`](https://github.com/viterbo-hawkworks/avionics-plate) repository needs to start a 6X carrier PCB. Every carrier project would otherwise re-create the same pieces by hand:

- the 100-pin **Hirose DF40HC(3.0)-100DS-0.4V** (X1) and 50-pin **DF40HC(3.0)-50DS-0.4V** (X2) carrier-side land patterns (0.4 mm pitch, 0.20 × 0.70 mm pads at ±1.54 mm, terminal spans 19.6 / 9.6 mm);
- the **module footprint placement**: 36 × 29 mm PCB at the origin, X1 right at +10.90 mm, X2 left at −15.00 mm, pin 1 bottom-right, four grounded M2 holes at ±(15.70, 12.20) mm, 38.8 × 31.8 mm case envelope;
- **schematic symbols** whose pin names are the DS-010 signal names;
- a minimal **reference layout** showing the footprint in use with a DRC-clean power/ground hookup;
- a **regression check** tying all of this back to the single-source-of-truth files in `reference/`.

DS-010 mentions an Altium footprint in a "support files folder" that is not public, and KiCad's own libraries did not ship a DF40 footprint in the installed KiCad 8 set, so the land pattern had to be built from the Hirose data.

## Decision

1. **Generate a KiCad 8 library from the `reference/` data.** `tools/generate_kicad_assets.py` (standard library only) reads `reference/pab_module_geometry.json`, `reference/pab_x1_pinout.csv` and `reference/pab_x2_pinout.csv` and writes deterministic, re-runnable assets:
   - `kicad/Pixhawk6X.pretty/`: `Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm`, `Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm`, the composite `Pixhawk6X_Carrier_Module` (X1 + X2 + holes) and `Pixhawk6X_Carrier_Module_X1` (X1-only variant), and `Pixhawk6X_MountingHole_M2_Grounded`;
   - `kicad/Pixhawk6X.kicad_sym`: `Pixhawk6X_X1`, `Pixhawk6X_X2`, `Pixhawk6X_Carrier_Module`, `Pixhawk6X_Carrier_Module_X1`, `Pixhawk6X_MountingHole`;
   - `kicad/fp-lib-table` and `kicad/sym-lib-table`.
2. **One orientation contract for everything: carrier top view, KiCad Y-down.** Footprints put the module PCB centre at the origin, microSD slot left, X1 right (+10.90, 0), X2 left (−15.00, 0), pin 1 bottom-right, odd pins up the +X column. The Y axis of `pab_module_geometry.json` (Y-up) is negated; the checker verifies the mapping. The standalone DF40 footprints are drawn in this same carrier orientation (long axis Y, pin 1 bottom-right) rather than the long-axis-X orientation of KiCad's generic connector footprints, so placing them at rotation 0 is always correct.
3. **Pad/pin numbering.** Standalone DF40 footprints keep pad numbers `1..100` / `1..50`, paired with `Pixhawk6X_X1` / `Pixhawk6X_X2`. Composite footprints name the connector pads `X1_1..X1_100` and `X2_1..X2_50` plus grounded holes `H1..H4`, paired with composite symbols using the same pin numbers and the DS-010 signal names. All symbol pins are passive; the composite symbol is wide enough (81.28 mm body, 1.27 mm pin-name text) for the longest DS-010 names.
4. **Land pattern facts from Hirose, not copied code.** Pad geometry comes from the Hirose DF40 catalog (Jan. 2025) p. 10 *Recommended PCB Pattern* for DF40HC without retention tab and the DF40 Series Guideline ETAD-H1015-00 §1.2.1: 0.40 mm pitch, 0.20 × 0.70 mm pads, columns at ±1.54 mm, terminal span B = 19.6 / 9.6 mm, and the `Y = 0.92 mm MAX` mated-terminal keep-clear for 2.5–4.0 mm stacking. The layout was cross-checked against KiCad's official `Connector_Hirose_DF40` footprint, but no KiCad library file is copied; the footprint descriptions cite the source and the hardware-verification caveat.
5. **No 3D models and no vendor CAD in the KiCad assets.** Footprints carry no 3D model. The official Holybro STEP stays un-redistributed; the board viewer keeps using its converted GLBs under the existing rights record ([`rights.md`](../rights.md)).
6. **Two reference "plain carriers", routed and DRC-clean.** `tools/generate_kicad_carriers.py` (KiCad 8 bundled Python + `pcbnew`) builds two complete projects under `kicad/carriers/`:
   - `pixhawk6x-plain-x1`: X1-only composite footprint, `J1` 1×02 2.54 mm 5 V input, `C1` 10 µF 0805, +5V routed (0.4 mm neck to 1.0 mm bus) and GND pour on F.Cu + B.Cu;
   - `pixhawk6x-plain-pab`: full-PAB composite footprint, `J1` 2×02 header (1, 2 = +5V; 3, 4 = GND), `C1` 10 µF 0805, `C2` 100 nF 0603, the same +5V routing, GND pour connecting every X1 **and X2** GND pad; all X2 signal pads and the remaining X1 signal pads are no-connect.
   Both are 62 × 46 mm, 2-layer, with four M3 NPTH corner holes, the module footprint at board-local (28, 23) mm, net labels for `+5V` / `GND`, and explicit silkscreen warnings that they are **not complete PAB baseboards**. Each carrier's schematic is generated in KiCad 8 format, and the PCB pad nets are assigned from the exported schematic netlist so `kicad-cli pcb drc --schematic-parity` passes with no exceptions.
7. **Validation is part of the repo.** `tools/check_kicad.py` runs with KiCad's Python (`pcbnew` + `kicad-cli`) and writes `reports/kicad-validation.json`: footprint geometry against the JSON/CSVs, symbol pins/names/default footprints, `sym upgrade` parse smoke test, ERC (`--severity-all`), netlist membership, DRC (`--severity-all --schematic-parity`), and pcbnew structural checks. Current result: 77/77 checks pass, ERC 0 violations and DRC 0 violations / 0 unconnected / 0 parity issues for both carriers (KiCad 8.0.4). Preview images in `docs/images/kicad-*.png` are rendered from the committed boards by `tools/render_kicad_previews.py`.
8. **Documentation and rights.** New [`docs/kicad.md`](../kicad.md) (orientation contract, library reference, usage in another project, Payload Standard Avionics Plate rotation note, carrier limits, validation). README, [`carrier-design.md`](../carrier-design.md), [`open-questions.md`](../open-questions.md), [`provenance.md`](../provenance.md), [`rights.md`](../rights.md) and the CHANGELOG are updated. The KiCad files are this repository's own generated work and inherit the repo's "no license chosen yet" status; the Hirose and Pixhawk data are cited published facts.

## Consequences

- `avionics-plate` (or any other carrier project) can add the `Pixhawk6X` library via its `fp-lib-table` / `sym-lib-table`, place one composite footprint at rotation 0, and have the correct X1/X2 pad geometry, grounded holes, outline, courtyard and case envelope without re-deriving the DF40 land pattern.
- **The pin-1 end/column is still a mirrored-datasheet derivation, not hardware-verified.** The docs, footprint descriptions and checker flag this. If a physical 6X shows the opposite orientation, the fix is a 180° in-place rotation of the DF40 connector footprints/pad numbering in the generator, followed by regeneration; the X1/X2 X positions come from the official Holybro assembly and do not change.
- The composite footprint is a full-PAB 154-pad land pattern; an X1-only carrier must use the `_X1` variant (no hidden X2 pads).
- The plain carriers are intentionally **not** fabricable PAB baseboards: they lack the power path, protection, ID EEPROM, USB, IO MCU, transceivers, connectors and every signal route. Their purpose is footprint placement, power/ground hookup and a clean DRC baseline; the actual carrier work (and board-ID/firmware work) stays with `avionics-plate`.
- The checklist item "No KiCad symbols or footprints" in `carrier-design.md` §6 is resolved for the footprint/symbol library; remaining gaps are 3D models, signal/power architecture, hardware validation and the license decision.
- Adding a KiCad 9 environment later should only require re-running the generator/checker and confirming the same 77 checks pass after KiCad upgrades the file formats.
