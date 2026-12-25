# 0002 — Add a HAWK WORKS-branded 3D viewer with first-party models; do not redistribute Holybro CAD

- **Date:** 2026-12-25
- **Status:** Superseded by [ADR 0003](0003-official-cad-and-shared-viewer.md) (2026-12-25) — kept for history
- **Deciders:** Jon Fortney (HAWK WORKS alumnus, interim org custodian)

## Context

A 3D viewer "like our other references" (the FortneyMFG UM982-Evaluation-Board and CRSF-ELRS-Receiver-Bay viewers) was requested for this repo, with the question of whether we have the rights to do it.

Findings from the rights review in [`../rights.md`](../rights.md):

1. **Holybro's official STEP CAD and reference schematics have no open license.** The files are offered as downloads, carry no license or copyright metadata, and Holybro's website Terms of Service prohibit copying site content without written permission. They cannot be redistributed or converted to public GLBs without permission.
2. **The Pixhawk Standards PDFs are all rights reserved** with narrow permissions; factual dimensions and our own diagrams/models are fine, but the PDFs and their drawings are not redistributable.
3. **The FortneyMFG `hardware-viewer` code is GPL-3.0-only** and can be reused under the GPL if copyright notices and license are kept, changes are marked and source is provided. Its **FortneyMFG wordmark/favicon are all rights reserved** and forks without permission must replace the branding.
4. **First-party simplified geometry** built from published dimensions avoids the Holybro permission problem and matches the pattern already used for the FortneyMFG receiver-body models (first-party approximations, no vendor CAD).

## Decision

1. **Build the viewer from first-party models only.** `tools/generate_viewer_models.py` *(removed by ADR 0003; in git history)* generated a simplified Pixhawk 6X module envelope, PAB X1/X2 receptacles, a generic demo carrier PCB and a placement overlay from published dimensions. No Holybro STEP/PDF is read by the generator, committed, or converted to GLB.
2. **Fork the viewer into this repository as `viewer/`** under **GPL-3.0-only**, with the upstream copyright headers, the GPL license text and a `NOTICE` recording the source commit and exact modifications. Replace the masthead and favicon with new HAWK WORKS marks; do not use FortneyMFG brand assets. Rename the schema id to `hawkworks.hardware-viewer/v1` so the manifest is not mistaken for an upstream FortneyMFG manifest.
3. **Isolate the GPL component.** GPL-3.0-only applies to the viewer code in `viewer/` (and the viewer code embedded in the generated HTML). The GLB models, manifest content and docs remain first-party works under the organization's pending-license policy; they are not relicensed by the GPL. This is recorded in `viewer/NOTICE`, [`../rights.md`](../rights.md) and the README.
4. **Publish via GitHub Pages** (Actions build from the in-repo viewer code, no dependency on FortneyMFG's reusable workflow) and keep a committed offline copy at `exports/pixhawk-6x-viewer.html`.
5. **Label the model honestly.** Page text, inspector cards and docs state that the model is a simplified first-party envelope, not Holybro CAD, not fabrication-ready, and that the carrier is a generic demo coupon.
6. **If vendor-accurate CAD is wanted later**, ask Holybro for written permission first; a draft request is in [`../rights.md`](../rights.md).

## Consequences

- The repo now has one GPL-3.0-only subtree (`viewer/`) inside an otherwise unlicensed organization repo. That is deliberate and documented; if the org later prefers, `viewer/` can move to a shared HAWK WORKS viewer repository without changing the models or manifest.
- Contributors must not drop Holybro STEP/GLB/schematic files into this repo without a recorded written permission.
- The live viewer adds a public Pages deployment to the handover checklist (Pages source = GitHub Actions; no custom domain, consistent with handbook ADR 0001).
- The first-party model is visibly simpler than vendor CAD. That is the trade-off for a clean rights position; the value of the viewer is the carrier-interface explanation (X1/X2 placement, 3 mm gap, pin 1, mounting pattern).
- Rebuilding the viewer requires Python locally for `viewer/build_viewer.py` (standard library) and `cadquery` + `pygltflib` only if the GLBs are regenerated.
