# 0003 — Use Holybro's official CAD for the viewer; use the shared upstream viewer with a brand override

- **Date:** 2026-12-25
- **Status:** Accepted — supersedes [ADR 0002](0002-viewer-and-first-party-model.md)
- **Deciders:** Jon Fortney (owner, Fortney Manufacturing LLC; interim custodian, Viterbo HAWK WORKS)

## Context

[ADR 0002](0002-viewer-and-first-party-model.md) chose two conservative things to get a 3D viewer shipped: a first-party simplified envelope model (because Holybro's STEP/schematics carry no license and Holybro's site terms prohibit copying without permission), and a local GPL-3.0-only fork of the FortneyMFG `hardware-viewer` with new HAWK WORKS branding (because upstream hard-coded the FortneyMFG masthead/favicon and reserved its brand assets).

After seeing the result, the custodian made two decisions:

1. **Use Holybro's official CAD anyway.** *"I doubt they care... ask for forgiveness if need be lol."* This is a non-commercial university drone-program reference that credits Holybro and links to the official downloads. The legal position from the rights review has not changed — there is still no permission — but the custodian accepts the risk.
2. **Don't fork the viewer.** The custodian owns both Fortney Manufacturing LLC and the HAWK WORKS interim custodianship, so the honest fix is to let the shared viewer take per-project branding instead of copying it.

To support (2), the shared [`FortneyManufacturingLLC/hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer) was updated on 2026-12-25 (commit `014feab`): an optional top-level manifest object `brand: { wordmark, favicon }` with SVG paths relative to the manifest now replaces the default FortneyMFG masthead and favicon. Omitted fields keep the FortneyMFG defaults; the builder validates the SVGs; the schema, README, brand README and `TRADEMARKS.md` were updated. The FortneyMFG brand assets remain all rights reserved and are not copied.

## Decision

1. **Official CAD in the viewer.** `tools/generate_official_viewer_model.py` *(replaced by `tools/generate_viewer_models.py` in ADR 0004)* converted Holybro's official `pixhawk6x-REV8-basev2-A-rc08.stp` (6X REV8 module + Standard Baseboard v2A RC08) into `models/pixhawk6x_basev2a.glb` (tessellated, vertex-clustered to ~88k triangles, indexed; 5.35 MB). The STEP file itself is **not committed**. The first-party GLBs and `tools/generate_viewer_models.py` introduced by ADR 0002 are removed; they remain in git history.
2. **Risk accepted and documented.** `docs/rights.md` records that the CAD has no license, that the custodian accepted the risk, that the GLB is a derivative of Holybro's file, that it is not licensed material, and the removal plan if Holybro objects. The viewer and docs say "not affiliated or endorsed" and "no explicit license".
3. **No fork of the viewer.** Delete `viewer/` from this repo. `.github/workflows/pages.yml` calls the shared reusable workflow at `FortneyManufacturingLLC/hardware-viewer/.github/workflows/pages.yml@main`. `viewer.json` uses schema `fortney.hardware-viewer/v1` and sets `brand.wordmark` / `brand.favicon` to new HAWK WORKS SVGs in `assets/brand/` (originally `docs/assets/`; replaced the same day by the Viterbo HAWK WORKS brand kit, `wordmark_width` and `brand.theme`, see ADR 0004 and the [brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md)).
4. **GPL compliance for the built page.** The committed `docs/index.html` and `exports/pixhawk-6x-viewer.html` embed the unmodified GPL-3.0-only viewer code from upstream. Add `LICENSES/GPL-3.0-only.txt` and state in the docs that the viewer code is GPL-3.0-only and available at upstream.
5. **Colour and simplification disclosure.** The STEP has no usable colours, so the colours are HAWK WORKS' own; meshes are clustered for the web. The viewer is labelled a visual/assembly reference, not fabrication data.

## Consequences

- The viewer shows the real Pixhawk 6X REV8 module on the real Standard Baseboard v2A RC08, with the module exploding off the PAB bay and layer toggles for housing, PCB and ports. Far more useful and convincing than the first-party envelope.
- The page grew from 0.74 MB to 7.3 MB (embedded 5.35 MB GLB), similar in scale to the UM982 viewer. Initial load is heavier; it is still a single self-contained file.
- **Legal risk is now real but accepted:** Holybro could object to the GLB being hosted. If that happens, delete the GLB and the viewer model layers (or restore a first-party model from history) and record the request. The generator, docs and non-CAD content can stay.
- This repo now depends on upstream `hardware-viewer@main` supporting `brand`. That is fine while the same owner controls both, but it is a handover consideration: pin the reusable workflow to a commit/tag before handing the org to Viterbo, and do not expect the upstream "FortneyMFG" defaults to change for other repos.
- The organization no longer carries a GPL subtree of its own; the only GPL files here are `LICENSES/GPL-3.0-only.txt` (license text) and the embedded viewer code in the built HTML.
- No first-party fallback model remains in `main`; if one is wanted again, `tools/generate_viewer_models.py` and the three first-party GLBs can be restored from commit `5015cbd`.
