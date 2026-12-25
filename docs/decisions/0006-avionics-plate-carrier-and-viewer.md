# 0006 — Avionics-Plate-shaped reference carrier; KiCad carriers in the README and 3D viewer

- **Date:** 2026-12-25
- **Status:** Accepted; extends [ADR 0005](0005-kicad-footprints-and-reference-carriers.md). Superseded in part by [ADR 0007](0007-breakout-carrier-cm5-plate-stack-replacement.md) (2026-12-25): the Avionics-Plate carrier is renamed/expanded to `pixhawk6x-avionics-plate` (4-layer FMU breakout), the viewer GLB becomes `models/kicad_carriers.glb`, and the recovered Avionics Plate is replaced when the KiCad carrier is shown with the stack on. The rest of this record is kept as written.
- **Deciders:** Jon Fortney (interim custodian, Viterbo HAWK WORKS)

## Context

ADR 0005 added the `Pixhawk6X` KiCad library and two compact plain carriers (`pixhawk6x-plain-x1`, `pixhawk6x-plain-pab`). Follow-up direction:

1. Put the KiCad work into the README and the 3D viewer, not only in a docs page.
2. Shape a reference carrier like the Payload Standard Avionics Plate: the rounded diamond, wire cut-outs, cardinal holes, and the 6X on the plate's access-hole pattern. That is more useful to `avionics-plate` than only 62 × 46 mm rectangles.

The Avionics Plate geometry in `payload-standard` `standard.md` §5: 45° rounded diamond, 210 × 210 mm bbox, R5 tips centred at (±100, 0) / (0, ±100); 3.0 mm reference thickness at z = 11..14 mm; 35 × 15 mm ellipse at plate (0, +80) mm; 50 × 20 mm R5 slot at plate (0, −55) mm; four Ø3.0 mm M3 holes at the cardinal points; four Ø6.0 mm access holes at (±12.2, ±15.7) mm; four Ø2.0 mm holes for a stock Holybro baseboard.

## Decision

1. **Add `kicad/carriers/pixhawk6x-plain-avionics-plate/`.**
   - Board shape matches the Payload Standard Avionics Plate: 45° rounded diamond, 210 × 210 mm bbox, R5 tips, straight sides as common tangents; both wire cut-outs as closed `Edge.Cuts` loops (ellipse 72 segments, slot 4 lines and 4 arcs); four 3.0 mm NPTH cardinal holes; 3.0 mm reference PCB thickness, two copper layers.
   - The full-PAB `Pixhawk6X_Carrier_Module` sits at the plate centre rotated −90° (pcbnew 270°), so module +X points to plate −Y toward the slot cut-out. Its four grounded M2 holes land at plate (±12.2, ±15.7) mm, matching the plate's Ø6 access holes. The Ø6 holes become the grounded holes; the stock-baseboard Ø2 holes are omitted.
   - Electrics stay power/ground-only: `J1` 2×02 2.54 mm header at plate (25, −18) mm (1, 2 = +5V; 3, 4 = GND), `C1` 10 µF 0805, `C2` 100 nF 0603, the 0.2 / 0.4 / 1.0 mm +5V routing, and F.Cu + B.Cu GND pours. Other pins are no-connect. Pours are rectangles clipped by KiCad to the diamond and cut-outs when the board is refilled.
   - Add `Pixhawk6X_MountingHole_M3_NPTH` (3.0 mm NPTH, excluded from BOM/pos) for the cardinal holes; the schematic uses `Mechanical:MountingHole` symbols with that footprint.
2. **Generate a first-party 3D model of all three carriers.** `tools/generate_kicad_carrier_glb.py` reads the three `.kicad_pcb` files (text S-expressions; no pcbnew, CAD kernel, or vendor CAD) and writes `models/kicad_plain_carriers.glb` (0.93 MB, 12,709 triangles) with group nodes `kicad_carrier_x1`, `kicad_carrier_pab`, and `kicad_carrier_avionics_plate`. It models the PCB body, cut-outs, F.Cu tracks, pads, drills, and F.SilkS graphics, with no text or zone meshes. Carriers use the viewer stack frame: module PCB centre at X = +3.0 mm, Z = 0; carrier top at Y = +2.0 mm. The Avionics-Plate-shaped carrier uses `X = 3.0 − Y_p`, `Z = −X_p`, so its silhouette matches the recovered plate.
3. **Viewer integration through `viewer.json` only.**
   - The `baseboard` select becomes Baseboard / carrier under the 6X with six options: Standard Baseboard v2A (RC08), Mini Baseboard, No baseboard, KiCad plain X1 carrier (62 × 46 mm), KiCad plain PAB carrier (62 × 46 mm), and KiCad Avionics-Plate carrier (210 × 210 mm). One control prevents overlapping a KiCad carrier with a stock baseboard.
   - Add layers `kicad_x1_pcb`, `kicad_pab_pcb`, `kicad_avionics_plate_pcb` bound to those select values; add presets KiCad X1, KiCad PAB, and KiCad Avionics Plate; add inspector cards for each carrier linking to [`kicad.md`](../kicad.md). Controls stay in the sidebar (not `canvas_controls`, per ADR 0004); `camera.auto_fit_controls` refits when switching carriers.
4. **README and docs:** add or update the KiCad section, viewer screenshots, repo map, licensing text for the carrier GLB, [`docs/kicad.md`](../kicad.md), [`docs/viewer.md`](../viewer.md), `kicad/README.md`, `kicad/carriers/README.md`, and CHANGELOG.
5. **Validation:** `tools/check_kicad.py` now checks the sixth footprint, the third carrier (ERC/DRC/parity, netlist, 210 × 210 mm outline, 3.0 mm thickness, rotated module footprint, grounded holes, all `Edge.Cuts` items, cut-out positions, clipped GND pour areas, cardinal NPTH holes), and the GLB. 120/120 checks pass in KiCad 8.0.4. Preview renders and viewer screenshots were refreshed.

## Consequences

- `avionics-plate` can start from a carrier that is mechanically the Payload Standard Avionics Plate, or reuse its outline, cut-out, and hole generation code.
- In the viewer, KiCad carriers sit at the carrier plane (PCB top Y = +2.0 mm), replacing a baseboard. The Payload Standard stack remains a separate reference. Selecting a KiCad carrier and enabling the stack together is not a verified assembly (the Avionics-Plate-shaped carrier would float about 5 mm above the stack plate); presets keep them separate and the footer note says so.
- The Avionics-Plate-shaped carrier uses the 6X's grounded M2 holes in place of Ø6 cut-outs. If `avionics-plate` keeps a separate mechanical plate for a stock baseboard, the Ø6/Ø2 pattern stays relevant (see [`open-questions.md`](../open-questions.md)).
- Footprint files still carry no 3D model. The carrier GLB adds about 0.93 MB (base64 in the page; built viewer grows to about 10.9 MB).
- Pin 1 orientation still derives from mirrored datasheet views and needs confirmation on a physical 6X.
- Adding a carrier or changing an outline means updating `tools/generate_kicad_carriers.py`, regenerating, running `tools/check_kicad.py` and `tools/generate_kicad_carrier_glb.py`, and rebuilding the viewer. No viewer code changes.
