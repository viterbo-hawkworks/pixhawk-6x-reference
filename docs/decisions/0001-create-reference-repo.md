# 0001 — Create `pixhawk-6x-reference` under `viterbo-hawkworks` as a public carrier-design reference

- **Date:** 2026-12-25
- **Status:** Accepted
- **Deciders:** Jon Fortney (HAWK WORKS alumnus, interim org custodian)

## Context

The third-year HW-6XX project moved HW-610 / HW-620 / HW-630 to the **Pixhawk 6X** and started an unfinished KiCad **Pixhawk 6X carrier / avionics plate** PCB (`avionics-plate`, still a recovery stub). A new custom carrier design is wanted.

Before a carrier can be designed, the Pixhawk 6X's carrier interface has to be understood: the 6X is a System-on-Module on the Pixhawk Autopilot Bus (PAB), with a 100-pin and a 50-pin Hirose DF40 board-to-board connection to a baseboard. That information is spread across the Pixhawk Standards PDFs, Holybro documentation, a vendor reference schematic and a vendor 3D assembly.

The existing Fortney Manufacturing reference repositories (for example `UM982-Evaluation-Board`, `CRSF-ELRS-Receiver-Bay`, `CM4-CM5-Universal-Carrier`) were suggested as the pattern to follow. The request was to create the Pixhawk 6X equivalent under the new `viterbo-hawkworks` organization if possible, and otherwise under `FortneyManufacturingLLC` using its tooling.

The Viterbo HAWK WORKS organization is live, the signed-in GitHub account is an organization admin, and public repository creation is enabled — so hosting under `viterbo-hawkworks` is possible. Program-level rules come from the [HAWK WORKS Handbook ADR 0001](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/decisions/0001-organization-home-and-name.md): small, single-purpose public repositories; self-contained; no license chosen yet; write **TBC** instead of guessing.

## Decision

1. Create the public repository **`viterbo-hawkworks/pixhawk-6x-reference`**. Keep it inside the HAWK WORKS organization rather than under FortneyMFG, so it stays within the Viterbo handover scope and does not depend on FortneyMFG branding, licensing or tooling.
2. **Scope it as a reference, not a design.** The repo collects the 6X module facts, the PAB connector/pinout/mechanical contract, the baseboard block list, stock baseboard port pinouts, official-source links and open questions. The carrier PCB itself stays in `avionics-plate`; the recovered payload/avionics-plate geometry stays in `payload-standard`.
3. **Cite, transcribe and link — do not redistribute.** Facts are transcribed from the Pixhawk Standards and Holybro documentation. Official PDFs, schematics and STEP files are linked (with file names, revisions and SHA-256 hashes in `docs/provenance.md`), not committed.
4. **No license chosen yet**, consistent with org ADR 0001. Third-party rights are noted in the README.
5. **Keep key data machine-readable** (`reference/*.csv`, `reference/pab_module_geometry.json`) with a small standard-library consistency checker (`tools/check_reference.py`) and a generated carrier-top-view diagram (`tools/make_geometry_diagram.py`), so the prose, tables and data cannot drift silently.
6. **Mark uncertainty.** Variants, module revisions, baseboard, firmware and all unverified mechanical items are recorded as **TBC** or as open questions rather than assumed. The exact HAWK WORKS hardware has not been inspected.

## Consequences

- The reference is public and reusable by HAWK WORKS students and by anyone designing a PAB carrier; it can be linked from the handbook and the carrier repo.
- Because the repo is in `viterbo-hawkworks`, it must remain self-contained and free of FortneyMFG-only assets and mixed-license boilerplate.
- The repo is **not fabricable on its own**: no KiCad symbols/footprints or board files live here yet. Building a verified carrier footprint is a separate decision.
- Official files and Holybro documentation can change; the recorded checksums and access dates make drift detectable, and [`../provenance.md`](../provenance.md) must be updated when sources are re-read or hardware is measured.
- The repo adds one more small repository to the organization to keep linked from the handbook's "Where is everything" page.
