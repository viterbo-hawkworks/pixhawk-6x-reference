# Viewer and asset rights review

**Checked:** 2026-12-25. **Updated:** 2026-12-25 after the interim custodian's decision to use Holybro's official CAD in the viewer, to use the shared upstream viewer with a brand override (no fork), and to add the Mini Baseboard and Payload Standard stack.

This page records what was found about the rights to (a) use Holybro's official 3D CAD and schematics in a public viewer, (b) reuse the FortneyMFG hardware-viewer, and (c) publish our own models and the Viterbo HAWK WORKS brand assets. It is a practical engineering record, **not legal advice**.

## Short answer

| Material | What the sources say | Position taken | What this repo does |
|---|---|---|---|
| **Holybro official STEP CAD** (`pixhawk6x-REV8-basev2-A-rc08.stp`, `Pixhawk-Basemini-3D-simple.stp`, `Pixhawk-FC-Module-REV8.stp`, …) | Public download, but **no license or copyright statement** on the download page, in the PDFs, or in the STEP headers. Holybro's website Terms of Service prohibit copying/exploiting site content "without express written permission". | **Risk accepted by the interim custodian** (Jon Fortney, owner of Fortney Manufacturing LLC and interim custodian of Viterbo HAWK WORKS). No permission obtained. Use it, and remove it if Holybro objects. | Three GLBs converted from two official STEP files are committed in `models/` and shown in the viewer: `pixhawk6x_module_rev8.glb` and `pab_baseboard_v2a_rc08.glb` (from `pixhawk6x-REV8-basev2-A-rc08.stp`) and `pab_baseboard_mini.glb` (from `Pixhawk-Basemini-3D-simple.stp`). The STEP files themselves are not committed. Links to Holybro's downloads remain. |
| **Holybro reference schematics** (`PAB-BASE-V2.pdf` RC14, `BASE-MINI-RC04.pdf`) | Same as above; PDFs contain no license grant. | Not needed in the viewer. | Summarized in [`carrier-design.md`](carrier-design.md) and linked, not copied. |
| **Pixhawk Standards PDFs** (DS-009, DS-010, DS-012, DS-019, DS-020) | © Pixhawk SIG / Dronecode, "All rights reserved" with narrow permissions (use in compliant products under an adopter agreement; no general redistribution/modification right). | Facts, dimensions and our own diagrams/tables are fine. | Summarized/transcribed as facts; official PDFs are linked, not committed. |
| **Pixhawk open hardware designs** (`pixhawk/Hardware`) | CC BY-SA 3.0 per the Pixhawk project, but the repository covers older FMU reference designs — it does **not** contain the Holybro 6X module/baseboard STEP files. | Not applicable to Holybro's 6X CAD. | Not used. |
| **FortneyMFG `hardware-viewer` code** | **GPL-3.0-only** (viewer code, builder, workflow). Public on GitHub. | **Yes — used directly, no fork.** The owner of FortneyMFG added supported `brand` and `camera.auto_fit_controls` features upstream so other organizations can use the shared viewer with their own marks and configurable scenes. | This repo has **no copy of the viewer code**. `.github/workflows/pages.yml` calls the shared reusable workflow, which builds with upstream `@main`. The built HTML embeds the unmodified GPL code; license text is in [`../LICENSES/GPL-3.0-only.txt`](../LICENSES/GPL-3.0-only.txt). |
| **FortneyMFG brand assets** (wordmark, icon, favicon) | **All rights reserved**. | Not used. | Not copied. This repo supplies its own brand assets in `assets/brand/` and theme in `viewer.json` through the manifest `brand` object. |
| **HAWK WORKS / Viterbo brand assets** (`assets/brand/`) | HAWK WORKS lockup, V-Hawk mascot, VITERBO wordmark and Viterbo University signatures are **Viterbo University and HAWK WORKS trademarks**, reconstructed for this interim record from the [2021 Viterbo Brand Guidelines](https://www.viterbo.edu/sites/default/files/2021-03/ViterboBrandGuidelines2021_0.pdf) and Jon Fortney's original HAWK WORKS logo work. | Used to identify the HAWK WORKS program; not open-licensed. Viterbo Marketing and Communications should review the use before handover. | Used through the manifest `brand` override. Third parties need permission from Viterbo University; the assets are excluded from any open license later chosen for the repo's own content. See the [HAWK WORKS brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md#trademarks-and-permissions). |
| **HAWK WORKS Payload Standard model** (`models/payload_standard_stack.glb`) | First-party HAWK WORKS work from [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) (`models/payload_standard.glb`, commit `33dd96d`), converted to the viewer frame. | Yes. | Included and credited; pending-license status as the rest of the org's own content. |
| **"Pixhawk", "Holybro" names** | Trademarks of their owners; "Pixhawk" is a registered trademark with usage restrictions. | Factual, nominative reference only; no vendor logos; no implication of endorsement or certification. | Stated in the viewer, README and docs. |

## 1. Holybro CAD and reference schematics

**What the sources say**

- **Holybro documentation** at `docs.holybro.com` (whole-site text export `llms-full.txt`, fetched 2026-12-25): no occurrences of "license", "licence", "copyright", "all rights reserved", "redistribut", "creative commons" or "terms of". The 6X and baseboard download pages present the STEP files and schematics simply as **"Download" / "CAD File"** items, with no license text, no click-through agreement and no attribution requirement.
- **The files themselves:** `Pixhawk-FC-Module-REV8.stp`, `pixhawk6x-REV8-basev2-A-rc08.stp`, `Pixhawk-Basemini-3D-simple.stp`, `Pixhawk-FC-Module-PCBA.stp`, `Pixhawk-Standard-Base-v2B.step`, `Pixhawk-Standard-Base-3D-simple.stp`, `base_v2a_mounting.stp`, `pixhawk-module.stp` — none contains "license", "licence", "copyright", "(c)", "creative commons", "CC-BY", "MIT" or even "Holybro". `PAB-BASE-V2.pdf` and `BASE-MINI-RC04.pdf` contain no license or copyright statement either (the schematic title block says "Holybro").
- **Holybro website Terms of Service** (<https://holybro.com/policies/terms-of-service>, accessed 2026-12-25), Section 2: *"You agree not to reproduce, duplicate, copy, sell, resell or exploit any portion of the Service, use of the Service, or access the Service or any contact on the website through which the Service is provided, without express written permission by us."* The Terms are written for the web store (governed by Hong Kong law) and do not carve out an open-hardware license for the documentation downloads.
- **No public Holybro repository with an open license for the 6X hardware files** was found. The CAD is distributed only as downloads from the documentation site.

**Conclusion:** public availability is not the same as an open license. There is **no clear permission to redistribute** Holybro's STEP files or schematics, or GLB conversions of them.

**Decision (2026-12-25):** after reading the review above, the interim custodian decided *"I doubt they care... ask for forgiveness if need be"* and directed that the official CAD be used for the viewer. The practical reasoning was that this is a non-commercial university drone-program reference that credits Holybro and links back to the official downloads, not a competing CAD redistribution. The same decision was later extended to the official Mini Baseboard model so the viewer can show multiple baseboards.

**What this repo does, concretely**

- `models/pixhawk6x_module_rev8.glb` and `models/pab_baseboard_v2a_rc08.glb` are **converted derivatives** of Holybro's `pixhawk6x-REV8-basev2-A-rc08.stp` (6X REV8 module + Standard Baseboard v2A RC08).
- `models/pab_baseboard_mini.glb` is a **converted derivative** of Holybro's `Pixhawk-Basemini-3D-simple.stp` (Mini Baseboard).
- One solid of the v2A baseboard (a loose thin flat piece hanging ~20 mm below the board in the vendor CAD — the "ribbon-like tab" visible in the first render) is **excluded** from the GLB; everything else is kept.
- The original STEP files (39.5 MB + 6.5 MB) are **not committed**; the three GLBs (about 5.9 MB total) are.
- The viewer page, README, docs and generator all state that these geometries are Holybro's official CAD, that they are used without an explicit license, and that they will be removed on request.
- **If Holybro asks for removal** (or the HAWK WORKS/Viterbo handover decides they should go): delete the three official-CAD GLBs (`models/pixhawk6x_module_rev8.glb`, `models/pab_baseboard_v2a_rc08.glb`, `models/pab_baseboard_mini.glb`), remove the `show_fc`/`baseboard` controls and related layers/presets from `viewer.json`, and rebuild the viewer (the Payload Standard stack can stay). Commit the removal with the request attached. This is recorded in ADR 0003 and ADR 0004.
- **If you want to regularise it after the fact**, a short written request to Holybro (published contacts: `sale01@holybro.com`, `productservice@holybro.com`) is still worthwhile:

  > We maintain a public, non-commercial university drone-program reference repository for the Pixhawk 6X (Viterbo University HAWK WORKS). May we redistribute GLB conversions of the official `pixhawk6x-REV8-basev2-A-rc08.stp` and `Pixhawk-Basemini-3D-simple.stp` models in our public GitHub repository, with attribution, for viewing in a 3D web viewer? If so, under what terms and which files?

  Record any written answer here and in [`provenance.md`](provenance.md).

## 2. Pixhawk Standards and trademarks

- DS-009, DS-010, DS-012 and DS-019 state: *"Copyright (c) 2020, Pixhawk Special Interests Group (SIG). All rights reserved."* Redistribution and use in products without modification are permitted only under conditions, including that the Pixhawk trademark is used only for compliant products with a signed adopter agreement, and that schematics/drawings based on the standard documentation are licensed only to adopters with a valid adopter agreement.
- **What this repo does:** reads and cites the standards, transcribes factual pin tables (signal names, connector part numbers, dimensions) and draws its own diagrams. It does **not** redistribute or adapt the PDFs, and it does not claim PAB compliance or trademark rights. "Pixhawk 6X" is used only to identify the hardware being referenced.
- **Pixhawk open hardware designs:** PX4's documentation states that Pixhawk project schematics and reference designs are licensed **CC BY-SA 3.0** (<https://github.com/pixhawk/Hardware>). That repository covers earlier FMU designs (up to FMUv5X), not the Holybro 6X module/baseboard STEP files. It is not a basis for redistributing Holybro's files.
- **No Pixhawk or Holybro logos** appear in this repo or the viewer. The viewer, README and docs carry a non-affiliation note.

## 3. Using the shared FortneyMFG viewer without a fork

The first version of this viewer was a local fork of the FortneyMFG `hardware-viewer` (GPL-3.0-only) with replaced branding. The custodian — who owns Fortney Manufacturing LLC, the upstream viewer's owner — preferred **not** to fork: the same person controls both organizations, and branding should be a supported parameter of the shared viewer rather than a reason to copy it.

**Upstream changes (2026-12-25, `FortneyManufacturingLLC/hardware-viewer`):**

- `014feab` — optional `brand` manifest object: `brand.wordmark` and `brand.favicon` SVG paths relative to the manifest, validated by the builder and embedded in place of the default FortneyMFG masthead/favicon. Omitted fields keep FortneyMFG defaults.
- Later commits the same day (HAWK WORKS branding work) — `brand.wordmark_width` and `brand.theme` colour overrides for the viewer shell (sidebar, buttons, masthead, stage), plus template/CSS support. See the upstream schema (`schema/fortney-viewer.schema.json`) and README.
- `df68af6` and `7da2655` — `camera.auto_fit_controls`: with no `camera.frames`, the viewer re-fits the visible geometry at load, on resize, after control/preset changes and when a preset view is chosen. Absent by default, so existing FortneyMFG repos are unchanged.

**How this repo consumes it**

- `viewer/` is **not present** in this repo; there is no copied viewer code here.
- `.github/workflows/pages.yml` is the standard three-line reuse pattern:

  ```yaml
  jobs:
    viewer:
      uses: FortneyManufacturingLLC/hardware-viewer/.github/workflows/pages.yml@main
      with:
        viewer-config: viewer.json
        artifact-path: docs
  ```

- `viewer.json` uses the upstream schema id `fortney.hardware-viewer/v1`, supplies `brand` (paths to `assets/brand/` wordmark and favicon, `wordmark_width`, `theme` colours), all page text, the `controls` / `presets` / `layers` configurator, `camera.auto_fit_controls: true` and the inspector cards.
- The built `docs/index.html` and `exports/pixhawk-6x-viewer.html` embed the upstream viewer code unmodified, under **GPL-3.0-only**. The license text is included at [`../LICENSES/GPL-3.0-only.txt`](../LICENSES/GPL-3.0-only.txt). Because the GPL source is the public upstream repository, anyone receiving the HTML can obtain the corresponding source from upstream; this repo depends on `brand`, theme and `auto_fit_controls` support at upstream `@main`.
- Brand assets in `assets/brand/` (HAWK WORKS wordmark/favicon, lockups, mascot, Viterbo University logos, banner) are **Viterbo University and HAWK WORKS trademarks** used to identify the program, not FortneyMFG marks. They are not open-licensed and third parties need Viterbo University's permission to reuse them. See the table above and the [brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md#trademarks-and-permissions).

**Caveat:** the shared workflow tracks `@main` of the upstream viewer. If upstream changes `brand`/`theme`/`auto_fit_controls`, this viewer's appearance or framing could change until the workflow is pinned or adapted. Pin the reusable workflow to a commit/tag before handover if stability matters.

## 4. Model provenance and risk record

**Official Holybro CAD (unlicensed, risk accepted):**

- **Sources:** `pixhawk6x-REV8-basev2-A-rc08.stp` (SHA-256 `0610fa7762f88b5eb867647702c6a34bd2f6fe98ff04c158efb860ad077ac11c`; 6X REV8 module + Standard Baseboard v2A RC08) and `Pixhawk-Basemini-3D-simple.stp` (SHA-256 `974a8cd934da4c22b5d64bb4c74574fd79f2e93f3cada805195e8e35278c9631`; Mini Baseboard), downloaded 2026-12-25 from [Holybro's baseboard download page](https://docs.holybro.com/autopilot/pixhawk-baseboards/download). The STEP files themselves are **not committed**.
- **Generator:** [`../tools/generate_viewer_models.py`](../tools/generate_viewer_models.py) (CadQuery/OCP XCAF + pygltflib). It tessellates each solid (0.15 mm / 0.45 rad), vertex-clusters solids over 3000 triangles at a 0.35 mm grid, assigns HAWK WORKS colours, aligns the Mini Baseboard (rotated 180° about Y, shifted +1.7 mm X / +0.16 mm Y to put its DF40 receptacles under the module plugs) and writes indexed, flat-shaded GLBs.
- **Outputs:** `models/pixhawk6x_module_rev8.glb` (3.45 MB, 53,190 triangles), `models/pab_baseboard_v2a_rc08.glb` (1.86 MB, 33,983 triangles; loose flat tab = baseboard solid 1 excluded), `models/pab_baseboard_mini.glb` (0.64 MB, 11,696 triangles). The vendor STEP files carry no usable colour data; all colours are HAWK WORKS' own (metal greys, dark green PCBs, gold for the PAB link, neutral small-part tones).
- **Rights status:** these GLBs are derivatives of unlicensed-but-public Holybro CAD, used under the custodian's accepted risk (see §1). They are **not** open-hardware-licensed material and must not be presented as such.
- **Removal plan:** see §1. The generator script and docs can stay (facts and tooling); the three GLBs and the FC/baseboard layers need to be removed or replaced.

**HAWK WORKS Payload Standard model (first-party):**

- `models/payload_standard_stack.glb` is converted from [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) `models/payload_standard.glb` (SHA-256 `201808246a6a5c251afd3f5dfb5a93b1e46fbcc207600d838c9a59d7f4ec30e4`, commit `33dd96d`), which is built from the recovered Fusion 360 geometry. The conversion rotates/translates it into the stack frame so the Avionics Plate top (z = 14 mm) meets the baseboard bottom and the module PCB footprint lines up with the plate's Ø6 access holes at (±12.2, ±15.7) mm. Placement on the plate is **illustrative**; the mounting method is TBC.

**What remains first-party:** the generator script, the manifest text, the 2D placement diagram (`docs/images/pab_carrier_top_view.png`), the pinout CSVs, the Payload Standard model, and all documentation. These are first-party works with **no license chosen yet**, following the organization's policy.

**Brand assets are separate:** the files in `assets/brand/` are Viterbo University and HAWK WORKS trademarks used to identify the program. They are not first-party open-licensable artwork and need Viterbo University's review and permission before handover or third-party reuse. See the table in the short answer and the [brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md#trademarks-and-permissions).

## 5. Open follow-ups

- [ ] Decide whether to send Holybro a retroactive permission request (template in §1). If they grant terms, record them here; if they object, follow the removal plan.
- [ ] When the organization chooses licenses (with Viterbo and contributors), decide the license for the docs, diagrams, generator, and the Payload Standard model. The viewer code stays GPL-3.0-only (upstream); the Viterbo University / HAWK WORKS brand assets are trademarks and need Viterbo's permission rather than an open license.
- [ ] Consider pinning the reusable Pages workflow (`@<commit or tag>`) before handover instead of tracking `@main`.
- [ ] If other HAWK WORKS hardware repos start using the viewer, keep using the shared upstream workflow with a per-repo `brand` object rather than copying `viewer/`.
- [ ] Confirm the final wording/permissions for the Viterbo University and HAWK WORKS brand assets in `assets/brand/` before public handover.
