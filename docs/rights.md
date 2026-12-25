# Viewer and asset rights review

**Checked:** 2026-12-25. **Updated:** 2026-12-25 after the interim custodian's decision to use Holybro's official CAD in the viewer and to drop the forked viewer in favour of the shared upstream viewer with a brand override.

This page records what was found about the rights to (a) use Holybro's official 3D CAD and schematics in a public viewer, (b) reuse the FortneyMFG hardware-viewer, and (c) publish our own models and diagrams. It is a practical engineering record, **not legal advice**.

## Short answer

| Material | What the sources say | Position taken | What this repo does |
|---|---|---|---|
| **Holybro official STEP CAD** (`pixhawk6x-REV8-basev2-A-rc08.stp`, `Pixhawk-FC-Module-REV8.stp`, …) | Public download, but **no license or copyright statement** on the download page, in the PDFs, or in the STEP headers. Holybro's website Terms of Service prohibit copying/exploiting site content "without express written permission". | **Risk accepted by the interim custodian** (Jon Fortney, owner of Fortney Manufacturing LLC and interim custodian of Viterbo HawkWorks). No permission obtained. Use it, and remove it if Holybro objects. | A GLB converted from `pixhawk6x-REV8-basev2-A-rc08.stp` is committed in `models/` and shown in the viewer. The STEP file itself is not committed. Links to Holybro's downloads remain. |
| **Holybro reference schematics** (`PAB-BASE-V2.pdf` RC14, `BASE-MINI-RC04.pdf`) | Same as above; PDFs contain no license grant. | Not needed in the viewer. | Summarized in [`carrier-design.md`](carrier-design.md) and linked, not copied. |
| **Pixhawk Standards PDFs** (DS-009, DS-010, DS-012, DS-019, DS-020) | © Pixhawk SIG / Dronecode, "All rights reserved" with narrow permissions (use in compliant products under an adopter agreement; no general redistribution/modification right). | Facts, dimensions and our own diagrams/tables are fine. | Summarized/transcribed as facts; official PDFs are linked, not committed. |
| **Pixhawk open hardware designs** (`pixhawk/Hardware`) | CC BY-SA 3.0 per the Pixhawk project, but the repository covers older FMU reference designs — it does **not** contain the Holybro 6X module/baseboard STEP files. | Not applicable to Holybro's 6X CAD. | Not used. |
| **FortneyMFG `hardware-viewer` code** | **GPL-3.0-only** (viewer code, builder, workflow). Public on GitHub. | **Yes — used directly, no fork.** The owner of FortneyMFG added a supported `brand` override upstream so other organizations can use the shared viewer with their own marks. | This repo has **no copy of the viewer code**. `.github/workflows/pages.yml` calls the shared reusable workflow, which builds with upstream `@main`. The built HTML embeds the unmodified GPL code; license text is in [`../LICENSES/GPL-3.0-only.txt`](../LICENSES/GPL-3.0-only.txt). |
| **FortneyMFG brand assets** (wordmark, icon, favicon) | **All rights reserved**. | Not used. | Not copied. HawkWorks has its own wordmark and favicon in `docs/assets/`, passed to the shared viewer through the manifest `brand` object. |
| **HawkWorks viewer wordmark / favicon** | New first-party marks made for this repo; no third-party brand assets. | Yes. | [`../docs/assets/`](assets/) — no license chosen yet (org policy). |
| **"Pixhawk", "Holybro" names** | Trademarks of their owners; "Pixhawk" is a registered trademark with usage restrictions. | Factual, nominative reference only; no logos; no implication of endorsement or certification. | Stated in the viewer, README and docs. |

## 1. Holybro CAD and reference schematics

**What the sources say**

- **Holybro documentation** at `docs.holybro.com` (whole-site text export `llms-full.txt`, fetched 2026-12-25): no occurrences of "license", "licence", "copyright", "all rights reserved", "redistribut", "creative commons" or "terms of". The 6X and baseboard download pages present the STEP files and schematics simply as **"Download" / "CAD File"** items, with no license text, no click-through agreement and no attribution requirement.
- **The files themselves:** `Pixhawk-FC-Module-REV8.stp`, `pixhawk6x-REV8-basev2-A-rc08.stp`, `Pixhawk-FC-Module-PCBA.stp`, `Pixhawk-Standard-Base-v2B.step`, `Pixhawk-Standard-Base-3D-simple.stp`, `base_v2a_mounting.stp`, `pixhawk-module.stp` — none contains "license", "licence", "copyright", "(c)", "creative commons", "CC-BY", "MIT" or even "Holybro". `PAB-BASE-V2.pdf` and `BASE-MINI-RC04.pdf` contain no license or copyright statement either (the schematic title block says "Holybro").
- **Holybro website Terms of Service** (<https://holybro.com/policies/terms-of-service>, accessed 2026-12-25), Section 2: *"You agree not to reproduce, duplicate, copy, sell, resell or exploit any portion of the Service, use of the Service, or access the Service or any contact on the website through which the Service is provided, without express written permission by us."* The Terms are written for the web store (governed by Hong Kong law) and do not carve out an open-hardware license for the documentation downloads.
- **No public Holybro repository with an open license for the 6X hardware files** was found. The CAD is distributed only as downloads from the documentation site.

**Conclusion:** public availability is not the same as an open license. There is **no clear permission to redistribute** Holybro's STEP files or schematics, or GLB conversions of them.

**Decision (2026-12-25):** after reading the review above, the interim custodian decided *"I doubt they care... ask for forgiveness if need be"* and directed that the official CAD be used for the viewer. The practical reasoning was that this is a non-commercial university drone-program reference that credits Holybro and links back to the official downloads, not a competing CAD redistribution.

**What this repo does, concretely**

- `models/pixhawk6x_basev2a.glb` is a **converted derivative** of Holybro's `pixhawk6x-REV8-basev2-A-rc08.stp` (full 6X REV8 module + Standard Baseboard v2A RC08). The original STEP (39.5 MB) is **not committed**; the GLB (5.35 MB) is.
- The viewer page, README, docs and generator all state that the geometry is Holybro's official CAD, that it is used without an explicit license, and that it will be removed on request.
- **If Holybro asks for removal** (or the HawkWorks/Viterbo handover decides it should go): delete `models/pixhawk6x_basev2a.glb`, the viewer build and the 3D viewer section; or restore a first-party simplified model generated from published dimensions. Commit the removal with the request attached. This is recorded in ADR 0003.
- **If you want to regularise it after the fact**, a short written request to Holybro (published contacts: `sale01@holybro.com`, `productservice@holybro.com`) is still worthwhile:

  > We maintain a public, non-commercial university drone-program reference repository for the Pixhawk 6X (Viterbo University HawkWorks). May we redistribute a GLB conversion of the official `pixhawk6x-REV8-basev2-A-rc08.stp` assembly model in our public GitHub repository, with attribution, for viewing in a 3D web viewer? If so, under what terms and which files?

  Record any written answer here and in [`provenance.md`](provenance.md).

## 2. Pixhawk Standards and trademarks

- DS-009, DS-010, DS-012 and DS-019 state: *"Copyright (c) 2020, Pixhawk Special Interests Group (SIG). All rights reserved."* Redistribution and use in products without modification are permitted only under conditions, including that the Pixhawk trademark is used only for compliant products with a signed adopter agreement, and that schematics/drawings based on the standard documentation are licensed only to adopters with a valid adopter agreement.
- **What this repo does:** reads and cites the standards, transcribes factual pin tables (signal names, connector part numbers, dimensions) and draws its own diagrams. It does **not** redistribute or adapt the PDFs, and it does not claim PAB compliance or trademark rights. "Pixhawk 6X" is used only to identify the hardware being referenced.
- **Pixhawk open hardware designs:** PX4's documentation states that Pixhawk project schematics and reference designs are licensed **CC BY-SA 3.0** (<https://github.com/pixhawk/Hardware>). That repository covers earlier FMU designs (up to FMUv5X), not the Holybro 6X module/baseboard STEP or the RC14 baseboard schematic. It is not a basis for redistributing Holybro's files.
- **No Pixhawk or Holybro logos** appear in this repo or the viewer. The viewer, README and docs carry a non-affiliation note.

## 3. Using the shared FortneyMFG viewer without a fork

The first version of this viewer was a local fork of the FortneyMFG `hardware-viewer` (GPL-3.0-only) with replaced branding. The custodian — who owns Fortney Manufacturing LLC, the upstream viewer's owner — preferred **not** to fork: the same person controls both organizations, and branding should be a supported parameter of the shared viewer rather than a reason to copy it.

**Upstream change (2026-12-25, FortneyManufacturingLLC/hardware-viewer commit `014feab`):** the viewer manifest now accepts an optional top-level `brand` object:

```json
"brand": {
  "wordmark": "docs/assets/hawkw-wordmark-white.svg",
  "favicon": "docs/assets/hawkw-favicon.svg"
}
```

The builder validates the SVG files (≤ 512 KB, relative to the manifest) and embeds them in place of the default FortneyMFG masthead and favicon. Omitted fields keep the FortneyMFG defaults, so existing FortneyMFG repos are unchanged. The schema (`schema/fortney-viewer.schema.json`), README ("Per-project branding"), `viewer/brand/README.md` and `TRADEMARKS.md` were updated to match, and the FortneyMFG brand assets stay all rights reserved.

**How this repo consumes it now**

- `viewer/` was **deleted** from this repo; there is no copied viewer code here.
- `.github/workflows/pages.yml` is the standard three-line reuse pattern:

  ```yaml
  jobs:
    viewer:
      uses: FortneyManufacturingLLC/hardware-viewer/.github/workflows/pages.yml@main
      with:
        viewer-config: viewer.json
        artifact-path: docs
  ```

- `viewer.json` uses the upstream schema id `fortney.hardware-viewer/v1` and supplies its own `brand` SVG paths plus all page text (`title`, `eyebrow`, `mark_html`, `note_html`).
- The built `docs/index.html` and `exports/pixhawk-6x-viewer.html` embed the upstream viewer code unmodified, under **GPL-3.0-only**. The license text is included at [`../LICENSES/GPL-3.0-only.txt`](../LICENSES/GPL-3.0-only.txt). Because the GPL source is the public upstream repository at a known commit, anyone receiving the HTML can obtain the corresponding source from upstream; this repo also pins the upstream behaviour it depends on (`brand` support, commit `014feab`).
- The HawkWorks wordmark and favicon in `docs/assets/` are this repo's own simple marks (a diamond echoing the 45° Avionics Plate). They do not copy FortneyMFG, Viterbo University or Holybro marks.

**Caveat:** the shared workflow tracks `@main` of the upstream viewer. If upstream ever removes or changes the `brand` override, this viewer's masthead would fall back to the FortneyMFG default until the workflow is pinned or adapted. Pin the reusable workflow to a tag/commit if that matters for handover.

## 4. Model provenance and risk record

- **Source:** `pixhawk6x-REV8-basev2-A-rc08.stp`, downloaded 2026-12-25 from [Holybro's baseboard download page](https://docs.holybro.com/autopilot/pixhawk-baseboards/download); SHA-256 `0610fa7762f88b5eb867647702c6a34bd2f6fe98ff04c158efb860ad077ac11c`.
- **Generator:** [`../tools/generate_official_viewer_model.py`](../tools/generate_official_viewer_model.py). It reads the STEP through XCAF, tessellates the 6 baseboard solids + 125 module solids, vertex-clusters solids over 3000 triangles at a 0.35 mm grid, groups them into viewer nodes and writes `models/pixhawk6x_basev2a.glb` (5.35 MB, 88,449 triangles). The output is committed; the STEP is not.
- **Colours:** the STEP carries no usable colour data, so all colours are HawkWorks' own palette (metal greys, dark green PCBs, gold highlight for the PAB plugs, neutral tones for small parts). They are not vendor colours.
- **Rights status:** the GLB is a derivative of unlicensed-but-public Holybro CAD, used under the custodian's accepted risk (see §1). It is **not** open-hardware-licensed material and must not be presented as such.
- **Removal plan:** see §1. The generator script and docs can stay (facts and tooling); only the GLB and its viewer layers need to be removed or replaced.
- **What remains first-party:** the HawkWorks wordmark/favicon, the generator script, the manifest text, the 2D placement diagram (`docs/images/pab_carrier_top_view.png`), the pinout CSVs and all documentation. These are first-party works with **no license chosen yet**, following the organization's policy.

## 5. Open follow-ups

- [ ] Decide whether to send Holybro a retroactive permission request (template in §1). If they grant terms, record them here; if they object, follow the removal plan.
- [ ] When the organization chooses licenses (with Viterbo and contributors), decide the license for the docs, diagrams, generator and the HawkWorks marks. The viewer code stays GPL-3.0-only (upstream).
- [ ] Consider pinning the reusable Pages workflow (`@<commit or tag>`) before handover instead of tracking `@main`.
- [ ] If other HawkWorks hardware repos start using the viewer, keep using the shared upstream workflow with a per-repo `brand` object rather than copying `viewer/`.
