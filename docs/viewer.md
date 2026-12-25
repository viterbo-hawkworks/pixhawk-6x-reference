# 3D viewer

Live viewer (GitHub Pages): **<https://viterbo-hawkworks.github.io/pixhawk-6x-reference/>**

Offline copy: [`../exports/pixhawk-6x-viewer.html`](../exports/pixhawk-6x-viewer.html) (same file as [`index.html`](index.html); embeds every GLB, the CSS and the JS, so it needs no network once downloaded).

![HAWK WORKS Pixhawk 6X reference viewer](images/viewer-hero.png)

*Exploded view: the Pixhawk 6X module lifted off the Standard Baseboard v2A bay.*

## What it shows

The viewer is a small configurator built on the shared FortneyMFG `hardware-viewer` (no fork — see [`rights.md`](rights.md)). It brings together:

- **Flight controller:** official Holybro **Pixhawk 6X module (REV8)** CAD — checkbox *Show Pixhawk 6X module* in the *Flight controller* section of the left column.
- **Baseboard / carrier under the 6X:** choose one in the *Baseboard / carrier* select:
  - **Standard Baseboard v2A (RC08)** (default) — official Holybro assembly CAD;
  - **Mini Baseboard** — official Holybro Mini Baseboard "3D simple" CAD;
  - **No baseboard (module only)**;
  - **KiCad plain X1 carrier (62 × 46 mm)** — the power/ground-only X1 reference board from this repo's [`kicad/carriers/pixhawk6x-plain-x1`](../kicad/carriers/pixhawk6x-plain-x1/);
  - **KiCad plain PAB carrier (62 × 46 mm)** — the full-PAB (X1 + X2) power/ground-only reference board from [`kicad/carriers/pixhawk6x-plain-pab`](../kicad/carriers/pixhawk6x-plain-pab/);
  - **KiCad Avionics-Plate carrier (210 × 210 mm)** — the Avionics-Plate-shaped reference board from [`kicad/carriers/pixhawk6x-plain-avionics-plate`](../kicad/carriers/pixhawk6x-plain-avionics-plate/): 45° rounded diamond with the Payload Standard wire cut-outs, four cardinal holes and the 6X footprint rotated −90° on the plate's access-hole pattern.
- **HAWK WORKS Payload Standard stack** — checkbox *Show Payload Standard stack (Bottom + Avionics Plate)* in the *HAWK WORKS stack* section adds the **Bottom Plate** and **Avionics Plate** (plus four sleeves, four press-fit standoffs and 21 M3 inserts) from [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard).

Quick presets: **6X + v2A**, **6X + Mini**, **6X only**, **v2A only**, **Stack + 6X**, **Plates only**, **KiCad X1**, **KiCad PAB**, **KiCad Avionics Plate**. Each preset sets the controls (including the baseboard/carrier select and the stack checkbox) and re-fits the view.

The three **KiCad reference carriers** ([`docs/kicad.md`](kicad.md)) are shown **under the 6X at the carrier plane** (PCB top at the official baseboard PCB height, 3.0 mm below the module PCB) — they are alternatives to the official baseboards, not additions. They are power/ground-only reference boards, **not complete PAB baseboards and not hardware-validated**. Uncheck *Show Pixhawk 6X module* (or use *Explode module*) to see the gold DF40 land patterns, grounded holes, 5 V trace and silkscreen on a carrier; the Avionics-Plate-shaped carrier is easiest to appreciate with the flight controller hidden or with the *KiCad Avionics Plate* preset.

![KiCad Avionics-Plate-shaped carrier with the Pixhawk 6X in the viewer](images/viewer-kicad-avionics.png)

*Preset **KiCad Avionics Plate**: the full-PAB KiCad carrier shaped as the Payload Standard Avionics Plate, with the 6X module seated on it.*

![KiCad plain X1 carrier with the module hidden](images/viewer-kicad-x1.png)

*Preset **KiCad X1** with the module hidden: X1 land pattern, four grounded M2 holes, 5 V trace, header/capacitor pads and M3 corner holes; the plain PAB carrier looks the same with the X2 land pattern added as well ([`viewer-kicad-pab.png`](images/viewer-kicad-pab.png)).*

All three configurator controls live in the left column under *Flight controller*, *PAB baseboards* and *HAWK WORKS stack*. Do **not** add them to `canvas_controls`: that option moves a control out of the sidebar into a canvas chip, which leaves its sidebar section empty.

Other controls: orbit/zoom, `3/4 Top`, `3/4 Bottom`, `Top`, `Front`, `Side`, `Fit`, `Reset`, `PNG`, `Full`; **Explode module** slider (lifts the 6X up to 34 mm off the baseboard); click any part for its inspector card with dimensions and links back to the docs.

![Payload Standard stack with the 6X on the Standard Baseboard v2A](images/viewer-stack.png)

*Preset **Stack + 6X**: Bottom Plate, sleeves/standoffs, Avionics Plate, then the baseboard and 6X (illustrative placement).*

### Models and node names

All GLBs share one **stack frame** (glTF Y up, metres): the official assembly's frame, where the module PCB centre is at X = +3.0 mm, Z = 0. Carrier / baseboard PCB top surfaces sit at Y = +2.0 mm (the official baseboard PCB top, 3.0 mm below the module PCB). The Payload Standard stack is placed with its Bottom Plate top at Y = −20.0 mm and Avionics Plate top at Y = −6.0 mm, which is the bottom of the baseboard.

| Manifest layer | GLB | Nodes | Notes |
|---|---|---|---|
| `fc_module` | `models/pixhawk6x_module_rev8.glb` | `pixhawk6x_module` → `module_case`, `module_pcb`, `module_pab_plugs`, `module_details` | Official Holybro REV8 module assembly: top/mid/base housings, corner screws, PCB, card sockets, small parts, underside PAB X1/X2 plugs (highlighted gold). 3.45 MB, 53,190 triangles |
| `v2a_case`, `v2a_pcb`, `v2a_ports` | `models/pab_baseboard_v2a_rc08.glb` | `pab_baseboard_v2a` → `baseboard_case`, `baseboard_pcb`, `baseboard_ports` | Official Standard Baseboard v2A RC08: top/bottom housings + front block, main PCB, combined ports/PCBA solid. **One loose thin flat piece that hangs ~20 mm below the board in the vendor CAD (the ribbon-like tab) is excluded** — solid index 1 of the baseboard component. 1.86 MB, 33,983 triangles |
| `mini_case`, `mini_pcb`, `mini_ports` | `models/pab_baseboard_mini.glb` | `pab_baseboard_mini` → `mini_case`, `mini_pcb`, `mini_ports` | Official Holybro Mini Baseboard simple CAD: top/bottom housing, PCB, Molex 6-pin power connector and the two DF40 PAB receptacles (gold). Rotated 180° about Y and shifted (+1.7 mm X, +0.16 mm Y) so the receptacles sit under the module's X1/X2 plugs with the 3.00 mm gap. 0.64 MB, 11,696 triangles |
| `kicad_x1_pcb`, `kicad_pab_pcb`, `kicad_avionics_plate_pcb` | `models/kicad_plain_carriers.glb` | `kicad_carrier_x1`, `kicad_carrier_pab`, `kicad_carrier_avionics_plate` (each → `…_pcb`, `…_copper`, `…_pads`, `…_holes`, `…_silk`) | First-party 3D models generated from the three KiCad boards in `kicad/carriers/` by `tools/generate_kicad_carrier_glb.py`: PCB body with real thickness and Edge.Cuts cut-outs, F.Cu tracks ("copper under mask"), gold pads (PTH rings with drills, NPTH dark), drills and F.SilkS graphics (text and zone pours are not meshed). X/Z bounds: X −25..37, Z −23..23 mm (62 × 46 mm boards, module centre at board (28, 23)); X −102..108, Z −105..105 mm (Avionics-Plate-shaped carrier: plate centre mapped as X = 3.0 − Y_plate, Z = −X_plate, the same placement as the recovered Avionics Plate); Y 0.40..2.07 mm (1.6 mm boards, top at +2.0) or −1.00..2.07 mm (3.0 mm PCB, top at +2.0). 0.92 MB, 12,709 triangles |
| `stack_bottom`, `stack_avionics`, `stack_hardware` | `models/payload_standard_stack.glb` | `payload_standard` → `bottom_plate`, `avionics_plate`, `sleeves`, `standoffs`, `m3_inserts` | HAWK WORKS Payload Standard model converted from `payload-standard/models/payload_standard.glb` (commit `33dd96d`): Bottom Plate, rounded-diamond Avionics Plate, four sleeves, four standoffs, 21 M3 inserts. 1.17 MB, 24,428 triangles |

The built `docs/index.html` / `exports/pixhawk-6x-viewer.html` is about 10.9 MB because all five models are embedded.

### Placement of the 6X on the Avionics Plate — illustrative

The viewer seats the baseboard directly on the Avionics Plate top face (z = 14 mm in the recovered Payload Standard) and centres the module PCB on the plate, rotated 90° so the module PCB's 31.40 × 24.40 mm hole pattern lines up with the plate's **4× Ø6.0 mm access holes at (±12.2, ±15.7) mm**. The baseboard footprint (40.2 × 92.3 mm) fits on the 210 × 210 mm rounded diamond with room to spare; its bottom rests on the plate.

This is an **illustrative arrangement, not a verified mount**. The standard's 4× Ø2.0 mm holes at (±21.5, −26) / (±21.5, +32) mm are described as convenience holes for holding a standard Holybro baseboard, but no standoff height, hole pattern match or bracket was confirmed against the official baseboard CAD. Record the real mounting method in [`open-questions.md`](open-questions.md) when decided.

### Not in the viewer yet

- **Payload Standard top plate** — described in `payload-standard` (same outline, ~3 mm acrylic, 100 × 70 mm oval above the FC, about 30 mm above the Bottom Plate) but no drawing or CAD has been recovered. When available: add a node to the stack GLB (or a new GLB), a layer with `"when": {"show_stack": true}`, an inspector card, and check its height against the 6X stack (the 6X module top is about 37.8 mm above the Bottom Plate top in this viewer, above the reference 30 mm).
- **Airframe frames** — the [HW-61X / HW-62X / HW-63X class repos](https://github.com/viterbo-hawkworks/hw-61x) (and other airframes) are stubs today. When frame or airframe CAD is available, add it as another baseboard-like select option (e.g. a `frame` control with `when` layers and presets) using the same pattern as the two baseboards.
- **Carrier/harness details** — baseboard circuitry, harnesses, batteries and payloads are not modelled. The three KiCad carrier models are simplified PCB-only renderings from [`kicad/carriers/`](../kicad/carriers/): no ground-pour meshes, no silkscreen text, no 3D DF40 receptacles/headers (only pads, tracks, drills, silk outlines and the board body).
- **KiCad carriers in the Payload Standard stack** — the KiCad carriers replace a baseboard directly under the 6X (PCB top at Y = +2.0 mm); the recovered Payload Standard stack keeps its own Avionics Plate (top at Y = −6.0 mm) and the controls do not lock the two together. The *KiCad Avionics Plate* preset keeps the stack off, so the shaped carrier is shown in place of the baseboard rather than stacked on the plate.

## How the models were made

| Path | Purpose |
|---|---|
| [`../tools/generate_viewer_models.py`](../tools/generate_viewer_models.py) | Generator for the four official-CAD / Payload Standard GLBs: reads the two official STEP files with XCAF (CadQuery/OCP), tessellates every solid, vertex-clusters solids over 3000 triangles at a 0.35 mm grid, applies the alignment transforms, groups parts into named nodes and writes indexed, flat-shaded GLBs |
| [`../models/pixhawk6x_module_rev8.glb`](../models/pixhawk6x_module_rev8.glb) | Module (from the official assembly, 125 solids) |
| [`../models/pab_baseboard_v2a_rc08.glb`](../models/pab_baseboard_v2a_rc08.glb) | Standard Baseboard v2A RC08 (5 of 6 solids; solid 1 excluded) |
| [`../models/pab_baseboard_mini.glb`](../models/pab_baseboard_mini.glb) | Mini Baseboard (6 components from `Pixhawk-Basemini-3D-simple.stp`) |
| [`../models/payload_standard_stack.glb`](../models/payload_standard_stack.glb) | Payload Standard stack (read from the payload-standard GLB and re-framed) |
| [`../tools/generate_kicad_carrier_glb.py`](../tools/generate_kicad_carrier_glb.py) | Builds [`../models/kicad_plain_carriers.glb`](../models/kicad_plain_carriers.glb) from the three generated KiCad carrier boards (text `.kicad_pcb` parsing, numpy + pygltflib; no pcbnew or vendor CAD required): PCB body with Edge.Cuts cut-outs, F.Cu tracks, pads, drills and F.SilkS graphics, mapped into the stack frame |
| [`../viewer.json`](../viewer.json) | Manifest: `brand` (wordmark, favicon, theme), `controls`, `presets`, `layers` with `when` conditions, `camera.auto_fit_controls`, `explode`, `inspector`, output paths |
| [`../docs/index.html`](index.html), [`../exports/pixhawk-6x-viewer.html`](../exports/pixhawk-6x-viewer.html) | Built single-file viewer |
| [`../assets/brand/`](../assets/brand/) | Full HAWK WORKS brand kit (banner, stacked lockups, V-Hawk mascot, viewer wordmark/favicon, Viterbo University signatures) used through the manifest `brand` override (wordmark, favicon, wordmark width, theme) |
| [`../.github/workflows/pages.yml`](../.github/workflows/pages.yml) | Calls the shared `FortneyManufacturingLLC/hardware-viewer/.github/workflows/pages.yml@main` reusable workflow, which builds `viewer.json` and deploys `docs/` |

**Sources** (official Holybro files are downloaded from <https://docs.holybro.com/autopilot/pixhawk-baseboards/download>; not committed):

- `pixhawk6x-REV8-basev2-A-rc08.stp` — SHA-256 `0610fa7762f88b5eb867647702c6a34bd2f6fe98ff04c158efb860ad077ac11c` (6X REV8 module + Standard Baseboard v2A RC08).
- `Pixhawk-Basemini-3D-simple.stp` — SHA-256 `974a8cd934da4c22b5d64bb4c74574fd79f2e93f3cada805195e8e35278c9631` (Mini Baseboard).
- `payload-standard/models/payload_standard.glb` — SHA-256 `201808246a6a5c251afd3f5dfb5a93b1e46fbcc207600d838c9a59d7f4ec30e4` at payload-standard commit `33dd96d`.

**Colours:** none of the Holybro STEP files carry usable colour data, so all colours are HAWK WORKS' own palette (metal greys, dark green PCBs, gold for the PAB link and Mini receptacles, neutral tones for small parts, carbon/steel-blue/brass/copper for the Payload Standard stack).

**What was simplified:** meshes are tessellated and clustered for web display; tiny fillets, silk-screen, copper and features below the clustering resolution are not represented. The Mini Baseboard comes from Holybro's "3D simple" model, which is coarser than the v2A assembly. The KiCad carrier GLB is a flat-colour, PCB-only model (no pours, silk text or component bodies). Treat the viewer as a visual/assembly reference, **not** as dimensional or fabrication data.

### Rebuild

```powershell
# 1. Official-CAD / Payload Standard GLBs (optional; needs cadquery + pygltflib and the downloaded Holybro STEP files)
python tools/generate_viewer_models.py --holybro-dir "C:\path\to\holybro" `
    --payload-glb ..\payload-standard\models\payload_standard.glb

# 1b. KiCad carrier GLB (needs KiCad 8's bundled Python for the boards, then system Python with numpy + pygltflib)
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\generate_kicad_carriers.py
python tools\generate_kicad_carrier_glb.py
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\check_kicad.py

# 2. Self-contained viewer (from a sibling hardware-viewer checkout; CI does this automatically)
python ..\..\hardware-viewer\tools\build_viewer.py viewer.json --check
python ..\..\hardware-viewer\tools\build_viewer.py viewer.json

# 3. Reference data and local links
python tools\check_reference.py
```

GitHub Pages is set to deploy from **GitHub Actions** (Settings → Pages → Source: GitHub Actions); every push to `main` runs the shared workflow.

## Branding and configurator support in the shared viewer

There is **no viewer fork in this repo**. The shared `FortneyManufacturingLLC/hardware-viewer` gained the features this page needs:

- **`brand` manifest object** (upstream commit `014feab`): `brand.wordmark` and `brand.favicon` point to SVG files relative to the manifest; omitted fields keep the FortneyMFG defaults. Later upstream work (2026-12-25, HAWK WORKS branding) also added `brand.wordmark_width` and `brand.theme` colours used in this manifest.
- **`camera.auto_fit_controls`** (upstream commits `df68af6`, `7da2655`): with no `camera.frames`, the viewer re-fits the visible geometry at load, on resize, after every control/preset change and when a preset view is chosen. That is what makes switching the 6X, baseboards and the Payload stack re-frame automatically. Default behaviour for existing FortneyMFG repos is unchanged when the option is absent.

This repo's `.github/workflows/pages.yml` is the ordinary three-line reuse pattern against upstream `@main`; the HAWK WORKS marks and theme live in this repo's brand assets and `viewer.json`.

### Viterbo HAWK WORKS branding

The masthead uses the white HAWK WORKS / VITERBO UNIVERSITY lockup with the official V-Hawk mascot (`assets/brand/hawkworks-wordmark-white.svg`, shown 260 px wide on desktop) and the V-Hawk favicon. `brand.theme` applies the Viterbo palette through upstream CSS custom properties:

| Key | Value | Where it shows |
|---|---|---|
| `primary` | `#1f2f5f` Viterbo Navy | Headings, primary buttons, active controls, links, spec values |
| `primary_dark` | `#141f42` | Primary hover states and toasts |
| `accent` | `#a51e36` Viterbo Red | Kicker, heading emphasis, status dot, stage mark, inspector top rule, selection marker |
| `masthead_top` / `masthead_bottom` | `#2a4079` / `#18264d` | Masthead gradient around Navy |
| `masthead_border` | `#74c4d6` Flood Blue | Thin rule below the masthead |
| `stage` | `#eef2f7` | Canvas backdrop |

Red is kept off the Navy masthead: the full-color V-Hawk carries its own red and white safety stroke, and red text appears only on white surfaces. The full palette, lockup rules, and trademark notes are in the [HAWK WORKS brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md#3d-viewers).

## What the viewer is not

- **Not affiliated with or endorsed by Holybro.** "Pixhawk" and "Holybro" only identify the hardware.
- **Not a licensed vendor CAD distribution.** Holybro's STEP files carry no license; the converted GLBs are used at the interim custodian's accepted risk and will be removed on request. See [`rights.md`](rights.md).
- **Not a substitute for the official files.** Download `PAB-BASE-V2.pdf` and the STEP files from Holybro for design work.
- **Not fabrication or fit-check data.** The RC08 baseboard assembly in the download may lag the currently shipping baseboard revision; check real hardware.

## Licensing of the viewer files

- Viewer code embedded in `docs/index.html` and `exports/pixhawk-6x-viewer.html`: **GPL-3.0-only**, unmodified from [`FortneyManufacturingLLC/hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer) (license text: [`../LICENSES/GPL-3.0-only.txt`](../LICENSES/GPL-3.0-only.txt)).
- `models/pixhawk6x_module_rev8.glb`, `models/pab_baseboard_v2a_rc08.glb`, `models/pab_baseboard_mini.glb`: converted from Holybro's official STEP files; not open-licensed to HAWK WORKS; used with the custodian's risk acceptance.
- `models/payload_standard_stack.glb`: converted from first-party `payload-standard` work.
- `models/kicad_plain_carriers.glb`: first-party HAWK WORKS work generated from this repo's own KiCad carrier boards (`kicad/carriers/`) by `tools/generate_kicad_carrier_glb.py`; contains no vendor CAD.
- `viewer.json`, generator scripts and docs: first-party HAWK WORKS work; no license chosen yet under the organization's pending-license policy.
- Brand assets in `assets/brand/`: Viterbo University and HAWK WORKS trademarks used to identify the program; not open-licensed. The V-Hawk mascot and VITERBO wordmark are taken unmodified from the 2021 Viterbo Brand Guidelines; see [Trademarks and permissions](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md#trademarks-and-permissions).
