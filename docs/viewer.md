# 3D viewer

The live viewer is published with GitHub Pages:

**<https://viterbo-hawkworks.github.io/pixhawk-6x-reference/>**

A self-contained offline copy is in [`../exports/pixhawk-6x-viewer.html`](../exports/pixhawk-6x-viewer.html) (same file as [`index.html`](index.html); both embed the GLBs and need no network once downloaded).

![HawkWorks Pixhawk 6X carrier reference viewer](images/viewer-hero.png)

*Exploded state with the placement overlay switched on.*

## What it shows

A simplified **first-party** 3D reference of the Holybro Pixhawk 6X module on a generic PAB carrier coupon. It is built for the carrier-design conversation, not for fabrication.

| Layer | Node names | What it is |
|---|---|---|
| **Pixhawk 6X module** (lifts with the Explode slider) | `module_case`, `module_pcb`, `module_microsd`, `pab_x1_plug`, `pab_x2_plug` | Module envelope 38.8 × 31.8 × 14.6 mm (Holybro spec) with a 36.00 × 29.00 mm, R2.30 PCB; microSD slot indicator on the left flank; underside PAB plugs at X1 (+10.90, 0) and X2 (−15.00, 0) |
| **Demo carrier PCB** — *not a real HawkWorks carrier* | `carrier_pcb` | 74 × 48 × 1.6 mm rounded coupon with four M3 corner holes; the module sits at its centre |
| **PAB receptacles** | `pab_x1_receptacle`, `pab_x2_receptacle` | Hirose DF40 receptacle bodies: X1 100-pin 22.6 × 3.38 mm, X2 50-pin 12.6 × 3.38 mm, 3.00 mm tall; gold contact rows; **red dot = pin 1** at the bottom-right (+X, −Y) corner in carrier top view |
| **Module standoffs** | `carrier_standoffs` | Four hexagonal brass standoffs on the 31.40 × 24.40 mm hole pattern reaching the 3.00 mm gap |
| **Placement overlay** (reference, off by default) | `overlay_pcb_outline`, `overlay_case_envelope`, `overlay_holes` | Cyan = 36.00 × 29.00 mm PCB outline (R2.30); amber = 38.8 × 31.8 mm case envelope; white rings = 4× Ø2.00 mm holes |

Controls: orbit/zoom, `3/4 Top`, `3/4 Bottom`, `Top`, `Front`, `Side`, `Fit`, `Reset`, `PNG`, `Full`; **Explode module** slider (lifts the 6X module up to 26 mm); **Layers** popover for per-part visibility and Solo; click any part for the inspector card (dimensions and links back to the docs).

The **first frame** is the assembled stack; drag **Explode module** to 100 % and switch on the overlay (Layers → *Placement overlay*) for the view above.

## What it deliberately does not show

- **No Holybro CAD.** No official STEP file is read by the generator and no official geometry is embedded. The shapes are simple prisms and rings authored from published dimensions. See [`rights.md`](rights.md) for why, and what to do if you want vendor-accurate CAD.
- **No baseboard circuitry.** The power path, current-limited 5 V switches, IO MCU (STM32F103), Ethernet PHY, CAN transceivers, EEPROM, connectors etc. live on a PAB baseboard but are not modelled or drawn here — see [`carrier-design.md`](carrier-design.md).
- **No real HawkWorks carrier.** The 74 × 48 mm carrier is a neutral coupon; the real carrier geometry (outline, mounting to the airframe and Avionics Plate) is a future design decision.
- **No claim of dimensional accuracy beyond the cited facts.** Case shape, PCB thickness, connector body form, standoff size, microSD slot shape and the top-cap step are visual simplifications. The model is not for mechanical fit checks or fabrication.

## How it is built

| Path | Purpose |
|---|---|
| [`../tools/generate_viewer_models.py`](../tools/generate_viewer_models.py) | CadQuery + pygltflib generator for the three GLBs (geometry is fully parametric in the script; placement constants come from `reference/pab_module_geometry.json`) |
| [`../models/pixhawk6x_module.glb`](../models/pixhawk6x_module.glb) | Module model, gLTF Y-up, metres |
| [`../models/pab_reference_carrier.glb`](../models/pab_reference_carrier.glb) | Demo carrier, receptacles and standoffs |
| [`../models/pab_placement_overlay.glb`](../models/pab_placement_overlay.glb) | Placement overlay rings |
| [`../viewer.json`](../viewer.json) | Viewer manifest: page text, layer groups, explode settings, inspector cards, output paths |
| [`../viewer/`](../viewer/README.md) | Modified GPL-3.0-only fork of the FortneyMFG hardware-viewer (HawkWorks masthead/favicon, flat layout, schema `hawkworks.hardware-viewer/v1`); see [`../viewer/NOTICE`](../viewer/NOTICE) |
| [`../docs/index.html`](index.html), [`../exports/pixhawk-6x-viewer.html`](../exports/pixhawk-6x-viewer.html) | Built single-file viewer (embedded GLBs, CSS and JS) |
| [`../.github/workflows/pages.yml`](../.github/workflows/pages.yml) | Builds the viewer on push and deploys `docs/` to GitHub Pages |

Rebuild locally (from the repository root):

```powershell
# 1. Regenerate the GLBs after changing geometry (needs cadquery + pygltflib)
python tools/generate_viewer_models.py

# 2. Validate and rebuild the self-contained HTML
python viewer/build_viewer.py viewer.json --check
python viewer/build_viewer.py viewer.json

# 3. Optional: re-check the reference data and links
python tools/check_reference.py
```

`viewer/build_viewer.py` reads relative paths from the repository root; GitHub Pages is set to deploy from **GitHub Actions** (Settings → Pages → Source: GitHub Actions), not from a branch folder.

## Viewer fork and licensing

The viewer code in `viewer/` is a modified copy of [`FortneyManufacturingLLC/hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer) (commit `b9ab675`, 2026-12-23) under **GPL-3.0-only**. The FortneyMFG wordmark/icon/favicon were **not** copied; new HawkWorks marks are in `viewer/brand/`. The GLBs, manifest and docs are first-party works and are **not** relicensed by the GPL. The full reasoning and source checks are in [`rights.md`](rights.md).

## Screenshot notes

`docs/images/viewer-hero.png` was captured from the local built page with headless Chrome (1440 × 900 CSS px, 1.25× scale) after moving the Explode slider to 100 % and enabling the placement overlay. The attached state and the canvas are rendered by the viewer itself; the image is not a vendor drawing.
