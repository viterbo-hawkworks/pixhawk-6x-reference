# Viewer, asset, and KiCad rights review

**Checked:** 2026-12-25. Covers Holybro's 3D CAD and schematics, the shared FortneyMFG hardware viewer, the generated KiCad library and carriers, and the HAWK WORKS brand assets. This is an engineering record, not legal advice.

## Summary

| Material | Position | What the repo does |
|---|---|---|
| **Holybro official STEP CAD** (`pixhawk6x-REV8-basev2-A-rc08.stp`, `Pixhawk-Basemini-3D-simple.stp`, etc.) | Public download with no license or copyright statement. Website terms prohibit copying site content without written permission. Risk accepted by the interim custodian; remove on request. | Three converted GLBs in `models/` (6X module, v2A RC08 baseboard, Mini Baseboard). STEP files are not committed; links to Holybro's downloads remain. |
| **Holybro reference schematics** (`PAB-BASE-V2.pdf`, `BASE-MINI-RC04.pdf`) | Same as above; PDFs contain no license grant. | Summarized as facts and linked, not copied. |
| **Pixhawk Standards PDFs** (DS-009, DS-010, DS-012, DS-019, DS-020) | © Pixhawk SIG / Dronecode, all rights reserved, with narrow permissions. | Facts, dimensions, and original tables/diagrams only; PDFs linked, not committed. No PAB compliance or trademark claim. |
| **Pixhawk open hardware designs** (`pixhawk/Hardware`) | CC BY-SA 3.0, but covers older FMU designs, not Holybro's 6X files. | Not used. |
| **Hirose DF40 catalog and guideline** | Copyrighted; no open-content license. | Pad sizes, pitch, spans, and keep-clear dimensions transcribed as facts; PDFs not committed. |
| **KiCad 8 standard libraries** | CC-BY-SA 4.0 with a design-use exception. | Referenced by library ID from the user's KiCad installation; not copied into `kicad/Pixhawk6X.*`. Standard symbols are embedded in the generated schematics as KiCad normally saves them. |
| **Generated KiCad library, carriers, and carrier GLB** (`kicad/`, `models/kicad_carriers.glb`) | Repo's own generated work; no license chosen yet. | Published as reference assets with "not hardware-validated" warnings. No Holybro CAD, Raspberry Pi design file or third-party KiCad library file is copied in. |
| **FortneyMFG `hardware-viewer` code** | GPL-3.0-only. | Used through the shared workflow, no fork. Built HTML embeds the unmodified code; license text is in [`../LICENSES/GPL-3.0-only.txt`](../LICENSES/GPL-3.0-only.txt). |
| **FortneyMFG brand assets** | All rights reserved. | Not used. |
| **HAWK WORKS / Viterbo brand assets** (`assets/brand/`) | Viterbo University and HAWK WORKS trademarks. | Used to identify the program. Not open licensed; Viterbo Marketing and Communications should review before handover. |
| **Payload Standard model** (`models/payload_standard_stack.glb`) | Converted from first-party `payload-standard` work. | Included and credited; no license chosen yet. |
| **"Pixhawk", "Holybro" names** | Trademarks of their owners; "Pixhawk" is registered. | Factual reference only; no logos or endorsement claim. |

## 1. Holybro CAD and reference schematics

**What the sources say**

- Holybro's documentation pages present the STEP files and schematics as downloads with no license text, click-through agreement, or attribution requirement. None of the downloaded STEP files or schematic PDFs contains a license or copyright statement.
- Holybro's [terms of service](https://holybro.com/policies/terms-of-service) (accessed 2026-12-25), section 2, prohibit reproducing or copying site content without written permission. They are written for the web store and do not grant an open-hardware license for the downloads.
- No public Holybro repository with an open license for the 6X hardware files was found.

**Conclusion:** public availability is not an open license. There is no clear permission to redistribute Holybro's STEP files, schematics, or GLB conversions.

**Decision (2026-12-25):** the interim custodian accepted the risk and directed that the official CAD be used in the viewer, on the basis that this is a non-commercial university reference that credits Holybro and links to the official downloads. The decision was later extended to the Mini Baseboard.

**What the repo does**

- `models/pixhawk6x_module_rev8.glb` and `models/pab_baseboard_v2a_rc08.glb` are converted from `pixhawk6x-REV8-basev2-A-rc08.stp` (6X REV8 module and Standard Baseboard v2A RC08).
- `models/pab_baseboard_mini.glb` is converted from `Pixhawk-Basemini-3D-simple.stp`.
- One loose thin piece hanging about 20 mm below the v2A board in the vendor CAD (the "ribbon-like tab") is excluded from the GLB.
- The original STEP files are not committed; the three GLBs are. The viewer, README, and docs state they are Holybro CAD, used without an explicit license, and will be removed on request.

**Removal plan:** delete the three Holybro GLBs, remove the `show_fc` and `baseboard` controls and related layers and presets from `viewer.json`, and rebuild the viewer. The Payload Standard stack can stay. Commit the removal with the request attached. Recorded in ADR 0003 and ADR 0004.

**Optional permission request:** a written request to Holybro (`sale01@holybro.com`, `productservice@holybro.com`) would regularize the use:

> We maintain a public, non-commercial university reference repository for the Pixhawk 6X (Viterbo University HAWK WORKS). May we redistribute GLB conversions of the official `pixhawk6x-REV8-basev2-A-rc08.stp` and `Pixhawk-Basemini-3D-simple.stp` models in our public GitHub repository, with attribution, for viewing in a 3D web viewer? If so, under what terms and which files?

Record any written answer here and in [`provenance.md`](provenance.md).

## 2. Pixhawk Standards and trademarks

- DS-009, DS-010, DS-012, and DS-019 are © Pixhawk SIG. Redistribution and use in products without modification are permitted only under conditions, including a signed adopter agreement for use of the Pixhawk trademark on compliant products.
- The repo reads and cites the standards, transcribes factual pin tables and dimensions, and draws its own diagrams. It does not redistribute or adapt the PDFs and does not claim PAB compliance or trademark rights.
- PX4's older open hardware designs are CC BY-SA 3.0, but they do not include the Holybro 6X STEP files and are not a basis for redistributing them.
- No Pixhawk or Holybro logos appear in the repo or viewer. The README, docs, and viewer carry a non-affiliation note.

## 3. Shared viewer without a fork

The first version of this viewer was a local fork of the FortneyMFG `hardware-viewer` (GPL-3.0-only) with replaced branding. The custodian, who owns Fortney Manufacturing LLC, preferred to keep one shared viewer and add branding support upstream rather than maintain a copy.

Upstream changes in `FortneyManufacturingLLC/hardware-viewer` (2026-12-25):

- `014feab`: optional `brand.wordmark` and `brand.favicon` SVG paths, validated by the builder and embedded in place of the default masthead and favicon.
- `23ab760`: `brand.wordmark_width` and `brand.theme` colour overrides for the viewer shell, plus template/CSS support.
- `df68af6`, `7da2655`: `camera.auto_fit_controls`. With no `camera.frames`, the view refits on load, resize, control or preset changes.

How this repo uses it:

- No `viewer/` directory. `.github/workflows/pages.yml` calls the shared `FortneyManufacturingLLC/hardware-viewer/.github/workflows/pages.yml@main` workflow with `viewer-config: viewer.json` and `artifact-path: docs`.
- `viewer.json` uses schema `fortney.hardware-viewer/v1` and supplies `brand` (paths to `assets/brand/` wordmark and favicon, `wordmark_width`, `theme`), page text, controls, presets, layers, `camera.auto_fit_controls: true`, and inspector cards.
- `docs/index.html` and `exports/pixhawk-6x-viewer.html` embed unmodified upstream viewer code under GPL-3.0-only. The license text is at [`../LICENSES/GPL-3.0-only.txt`](../LICENSES/GPL-3.0-only.txt). The source is the public upstream repository.
- Brand assets in `assets/brand/` are Viterbo University and HAWK WORKS trademarks, not FortneyMFG marks. Third parties need Viterbo University's permission to reuse them; see the [brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md#trademarks-and-permissions).

The shared workflow tracks upstream `@main`. Pin it to a commit or tag before handover if appearance stability matters.

## 4. Model provenance and risk record

**Holybro CAD (unlicensed, risk accepted)**

- Sources, downloaded 2026-12-25 from [Holybro's baseboard download page](https://docs.holybro.com/autopilot/pixhawk-baseboards/download):
  - `pixhawk6x-REV8-basev2-A-rc08.stp`, SHA-256 `0610fa7762f88b5eb867647702c6a34bd2f6fe98ff04c158efb860ad077ac11c`
  - `Pixhawk-Basemini-3D-simple.stp`, SHA-256 `974a8cd934da4c22b5d64bb4c74574fd79f2e93f3cada805195e8e35278c9631`
- Generator: [`../tools/generate_viewer_models.py`](../tools/generate_viewer_models.py) (CadQuery/OCP XCAF and pygltflib). It tessellates solids at 0.15 mm / 0.45 rad, clusters solids over 3000 triangles at a 0.35 mm grid, assigns HAWK WORKS colours, aligns the Mini Baseboard (180° about Y, +1.7 mm X, +0.16 mm Y), and writes indexed flat-shaded GLBs.
- Outputs: `pixhawk6x_module_rev8.glb` (3.45 MB, 53,190 triangles), `pab_baseboard_v2a_rc08.glb` (1.86 MB, 33,983 triangles), `pab_baseboard_mini.glb` (0.64 MB, 11,696 triangles). The STEP files carry no usable colours; all colours are HAWK WORKS' own.
- These GLBs are derivatives of unlicensed Holybro CAD. They are not open-hardware-licensed and must not be presented as such. Removal plan in section 1.

**Payload Standard model (first-party)**

`models/payload_standard_stack.glb` is converted from [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) `models/payload_standard.glb` (SHA-256 `201808246a6a5c251afd3f5dfb5a93b1e46fbcc207600d838c9a59d7f4ec30e4`, commit `33dd96d`). The conversion positions the Avionics Plate top at the baseboard bottom and aligns the module footprint with the plate's Ø6 access holes. Placement is illustrative; the mounting method is TBC.

**First-party vs. brand assets:** the generator scripts, manifest, placement diagram, pinout CSVs, Payload Standard model, and documentation are first-party work with no license chosen yet. The files in `assets/brand/` are Viterbo University and HAWK WORKS trademarks, not first-party open-licensable artwork; see the brand guide.

## 5. KiCad library and reference carriers

- `kicad/Pixhawk6X.pretty/` (6 footprints), `kicad/Pixhawk6X.kicad_sym` (5 symbols) and `kicad/CM5.kicad_sym` (2 socket symbols) are generated by `tools/generate_kicad_assets.py` and `tools/generate_kicad_carriers.py` from the repo's PAB/CM5 pinout CSVs, DS-010/DS-012 module geometry, the published Hirose DF40 recommended-pattern dimensions and CM5 signal names from the public CM5 datasheet. No third-party KiCad library file is copied into these libraries, and the footprints contain no vendor CAD and no 3D model.
- `kicad/carriers/` (`pixhawk6x-plain-x1`, `pixhawk6x-plain-pab`, `pixhawk6x-avionics-plate`, `cm5-avionics-plate`) is generated by `tools/generate_kicad_carriers.py` (layout/routing plan for the 6X breakout carrier in `tools/avionics_plate_breakout.py`). The projects embed standard KiCad symbols and footprints from the installed KiCad 8 libraries as KiCad normally saves them (including `Connector_JST` JST-GH/SH footprints, `Interface_CAN_LIN:TJA1051T-3` and `Transistor_FET:BSS138` symbols). Both Avionics-Plate carriers' outlines, cut-outs and cardinal holes come from the first-party Payload Standard geometry (`AVP-M-001` to `AVP-M-006`).
- The **CM5 Avionics Plate** socket positions, M2.5 hole pattern and module outline are factual coordinates derived from Raspberry Pi Ltd's public CM5 datasheet and CM5 IO Board KiCad files (`RP-008099-DD-1`). No Raspberry Pi design file, footprint file or 3D model is copied into this repo; the sockets use this repo's own DF40 land pattern and the pinout CSV is a transcription of published pin names. `Raspberry Pi` and `CM5` are trademarks of Raspberry Pi Ltd; this repo is not affiliated with or endorsed by Raspberry Pi.
- `models/kicad_carriers.glb` is generated by `tools/generate_kicad_carrier_glb.py` from the four carrier boards. It is a first-party PCB-only model with no vendor CAD.
- Hirose, Pixhawk, Holybro, JST, Amphenol and Raspberry Pi names are used nominatively. Nothing here is endorsed by those companies or the Pixhawk SIG.
- Preview images under `docs/images/kicad-*.png` render the generated boards and schematics; `reports/kicad-validation.json` is generated by `tools/check_kicad.py`.
- These files are this repo's own content under the "no license chosen yet" position. Downstream HAWK WORKS repos such as `avionics-plate` may copy or link them; public reuse outside the program waits on the license decision.

## 6. Open follow-ups

- [ ] Decide whether to send Holybro a retroactive permission request (section 1). Record any terms here; if Holybro objects, follow the removal plan.
- [ ] When the organization chooses licenses, settle terms for the docs, diagrams, generators, KiCad library and carriers, and Payload Standard model. The viewer code stays GPL-3.0-only. The Viterbo and HAWK WORKS brand assets need Viterbo's permission, not an open license.
- [ ] Consider pinning the reusable Pages workflow to a commit or tag before handover instead of `@main`.
- [ ] Keep using the shared workflow with a per-repo `brand` object for other HAWK WORKS viewer repos; do not copy `viewer/`.
- [ ] Confirm the use of Viterbo University and HAWK WORKS brand assets with Viterbo before public handover.
