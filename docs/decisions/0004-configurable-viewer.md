# 0004 — Configurable viewer: FC/baseboard options, Mini Baseboard, Payload Standard stack, ribbon-like tab excluded

- **Date:** 2026-12-25
- **Status:** Accepted; extends [ADR 0003](0003-official-cad-and-shared-viewer.md)
- **Deciders:** Jon Fortney (interim custodian, Viterbo HAWK WORKS)

## Context

The viewer from ADR 0003 showed one fixed assembly: the Holybro 6X REV8 module on the Standard Baseboard v2A RC08. Review asked for four changes:

1. Remove or explain the ribbon-like piece hanging below the baseboard. It is a loose thin solid in Holybro's RC08 CAD (baseboard solid 1, 1.1 × 23.3 × 18.6 mm), not part of this design.
2. Let reviewers toggle the flight controller and baseboard independently and choose among baseboards.
3. Add the Payload Standard Bottom Plate and Avionics Plate, with the top plate when it is recovered.
4. Add airframe frames when those repos contain models.

The upstream viewer already supported controls and conditional layers. It needed `camera.auto_fit_controls` to reframe when whole boards or stacks are toggled; brand theme support was added upstream at the same time.

## Decision

1. **Drop the hanging tab from the viewer model.** `tools/generate_viewer_models.py` skips baseboard solid index 1 and keeps the other five solids. The inspector and docs say so; the official STEP is unchanged.
2. **Split the viewer into four GLBs in one stack frame** (official assembly frame, Y up, metres; module PCB centre at X = +3.0 mm, Z = 0):
   - `models/pixhawk6x_module_rev8.glb`: 6X REV8 module, 125 solids.
   - `models/pab_baseboard_v2a_rc08.glb`: Standard Baseboard v2A RC08.
   - `models/pab_baseboard_mini.glb`: Holybro Mini Baseboard "3D simple" model, rotated 180° about Y and shifted +1.7 mm X / +0.16 mm Y so the DF40 receptacles sit under the module plugs with the 3.0 mm gap.
   - `models/payload_standard_stack.glb`: Payload Standard model from `payload-standard` (`models/payload_standard.glb`, commit `33dd96d`), positioned so the Avionics Plate top meets the baseboard bottom and the module footprint aligns with the plate's Ø6 access holes at (±12.2, ±15.7) mm.
3. **Viewer controls:** `show_fc`, `baseboard` (`v2a` / `mini` / `none`), and `show_stack`; six presets (`6X + v2A`, `6X + Mini`, `6X only`, `v2A only`, `Stack + 6X`, `Plates only`); conditional layers; inspector cards for all 15 named nodes; `camera.auto_fit_controls: true`. Keep all three controls in the sidebar. Do not list them in `canvas_controls`: that moves a control to the canvas and leaves its sidebar section empty, which left the Flight controller and HAWK WORKS stack sections blank in the first build.
4. **Payload stack placement is illustrative.** The baseboard sits on the Avionics Plate top (z = 14 mm in the standard), with the module PCB centred and rotated to match the plate's Ø6 access holes. No mounting method, standoff height, or fit of the plate's four Ø2.0 mm holes to the baseboard has been checked. Recorded in the viewer note, inspector, [`viewer.md`](../viewer.md), and [`open-questions.md`](../open-questions.md).
5. **Top plate and airframe frames are future layers, not placeholders.** No top plate drawing or CAD exists yet, and fake geometry would misrepresent the record. Airframe models will be added when the class repos have CAD, using the same select and conditional-layer pattern.
6. **Upstream viewer support, no fork:** `camera.auto_fit_controls` (`df68af6`, `7da2655`), plus `brand.wordmark_width` and `brand.theme` (`23ab760`) on the existing `brand` override (`014feab`). This repo still carries no viewer code.
7. **Rights record extended:** the Holybro risk covers two STEP files and three GLBs; `models/payload_standard_stack.glb` is first-party; brand assets in `assets/brand/` are project trademarks with no reuse license.

## Consequences

- The hanging tab is gone from the viewer.
- Reviewers can toggle the flight controller, compare v2A, Mini, or no baseboard, and add the Payload Standard plates; the camera refits after control and preset changes.
- The built page grows to about 9.7 MB with four GLBs; the default view remains the 6X on v2A with the Payload stack off.
- The Mini Baseboard uses Holybro's coarser "3D simple" CAD; its housing is simplified and has no separate external connectors beyond the power plug and PAB receptacles.
- Removing the Holybro CAD later means deleting the three Holybro GLBs and the `show_fc` / `baseboard` layers and presets. The Payload Standard GLB, generators, docs, and diagrams can stay.
- Adding the top plate or an airframe later is a model and manifest change, not a code change.
