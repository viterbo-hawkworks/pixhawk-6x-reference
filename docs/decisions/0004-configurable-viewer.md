# 0004 — Configurable viewer: FC/baseboard options, Mini Baseboard, Payload Standard stack, ribbon-like tab excluded

- **Date:** 2026-12-25
- **Status:** Accepted — extends [ADR 0003](0003-official-cad-and-shared-viewer.md)
- **Deciders:** Jon Fortney (interim custodian, Viterbo HAWK WORKS)

## Context

The first official-CAD viewer (ADR 0003) showed one fixed assembly: the Holybro 6X REV8 module on the Standard Baseboard v2A RC08. Review feedback asked for four things:

1. **What is the ribbon-like thing hanging below the baseboard?** — It is a loose, thin flat piece in Holybro's RC08 CAD (baseboard solid index 1: 1.1 × 23.3 × 18.6 mm, hanging about 20 mm below the board at one end). It is not part of the viewer's design and looked like a random ribbon cable.
2. **Options to turn the flight controller vs the baseboard on/off, and multiple baseboards** — the fixed single-model scene gave no way to inspect the baseboard alone or compare baseboards.
3. **Add the HAWK WORKS Avionics Plate and Payload Standard Bottom Plate** (and the Payload Standard top plate when it is recovered), linked from the repo.
4. **Eventually bring in the relevant drone frames** for other reference aircraft once those repos contain models.

Upstream `hardware-viewer` already supports configurable controls/`when` layers; it needed a small addition (`camera.auto_fit_controls`) so switching whole boards/stacks in and out re-frames the camera, and the branding/theme work was completed upstream in the same session.

## Decision

1. **Exclude the ribbon-like flat tab from the v2A viewer model.** `tools/generate_viewer_models.py` skips baseboard solid index 1; the other five solids (front block, ports/PCBA, top shell, bottom shell, main PCB) are kept. The viewer inspector and docs mention the exclusion. The official STEP is unchanged.
2. **Split the viewer into four GLBs in one stack frame** (the official assembly frame, Y up, metres; module PCB centre at X = +3.0 mm, Z = 0):
   - `models/pixhawk6x_module_rev8.glb` — the 6X REV8 module (125 solids from the official assembly);
   - `models/pab_baseboard_v2a_rc08.glb` — Standard Baseboard v2A RC08;
   - `models/pab_baseboard_mini.glb` — official Holybro Mini Baseboard "3D simple" model, rotated 180° about Y and shifted +1.7 mm X / +0.16 mm Y so its two DF40 receptacles line up under the module plugs with the 3.0 mm gap;
   - `models/payload_standard_stack.glb` — the HAWK WORKS Payload Standard model from [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) (`models/payload_standard.glb`, commit `33dd96d`), rotated/translated so the Avionics Plate top meets the baseboard bottom and the module PCB footprint lines up with the plate's Ø6 access holes at (±12.2, ±15.7) mm.
3. **Configurator in `viewer.json`:** controls `show_fc` (checkbox), `baseboard` (`v2a` / `mini` / `none`), `show_stack` (checkbox); six presets (`6X + v2A`, `6X + Mini`, `6X only`, `v2A only`, `Stack + 6X`, `Plates only`); conditional `layers`; inspector cards for all 15 named nodes; all three controls stay in the left sidebar — they are intentionally **not** listed in `canvas_controls`, because that option hides the matching control from the sidebar and moves it to a canvas chip, which left the *Flight controller* and *HAWK WORKS stack* sections empty in the first build; `camera.auto_fit_controls: true`.
4. **Payload stack placement is illustrative.** The baseboard sits on the Avionics Plate top (z = 14 mm in the recovered standard) with the 6X module PCB centred and rotated so its corner-hole pattern matches the plate's Ø6 access holes. No mounting method, standoff height or fit of the plate's 4× Ø2.0 mm holes to the official baseboard has been verified. Documented in the viewer note, inspector card, [`viewer.md`](../viewer.md) and [`open-questions.md`](../open-questions.md).
5. **Top plate and airframe frames are future layers, not placeholders.** The top plate has no recovered drawing/CAD yet (adding fake geometry would misrepresent the record), so the viewer says it is not present and the docs describe how to add it. Airframe models will be linked/brought in when the frame/airframe repos contain CAD, reusing the same select + `when`-layer pattern.
6. **Upstream viewer support (no fork),** `FortneyManufacturingLLC/hardware-viewer`: `camera.auto_fit_controls` added (`df68af6`, initial/resize handling in `7da2655`); brand theme colours and `wordmark_width` completed and documented (`23ab760`), building on the `brand` override (`014feab`). `viewer.json` uses those options; the repo still carries no viewer code.
7. **Rights record extended** in [`rights.md`](../rights.md): the official-CAD risk now covers two Holybro STEP files / three GLBs; `models/payload_standard_stack.glb` is first-party; the brand assets in `assets/brand/` are project branding and carry no reuse license yet.

## Consequences

- The odd hanging tab is gone from the viewer.
- Reviewers can switch FC on/off, compare v2A vs Mini (or no baseboard), and bring the recovered Payload Standard plates in and out; the camera re-frames automatically after control and preset changes.
- The built HTML grows to about 9.7 MB (four embedded GLBs); the default view is still the small 6X + v2A assembly, with the Payload stack off by default.
- The Mini Baseboard model is Holybro's coarser "3D simple" CAD; its housing is simplified and has no separate external port connectors beyond the power plug and PAB receptacles.
- Removing the official CAD later (if Holybro objects) now means deleting the three official-CAD GLBs and the `show_fc`/`baseboard` layers/presets; the Payload Standard GLB, generator, docs and diagram can stay.
- The stack placement question is now visible to reviewers as "illustrative"; it joins the open questions to verify against the physical plates and baseboard.
- Adding the top plate or an airframe later is a model + manifest-layer addition, not a code change.
