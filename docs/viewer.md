# 3D viewer

Live: <https://viterbo-hawkworks.github.io/pixhawk-6x-reference/>

Offline: [`../exports/pixhawk-6x-viewer.html`](../exports/pixhawk-6x-viewer.html) (one file; no network needed).

![Pixhawk 6X reference viewer](images/viewer-hero.png)

## What it shows

The viewer is built on the shared FortneyMFG `hardware-viewer` and configured entirely from [`../viewer.json`](../viewer.json). It has three controls in the left column:

- **Flight controller:** shows or hides the official Holybro Pixhawk 6X module (REV8).
- **Baseboard / carrier:** Standard Baseboard v2A (RC08), Mini Baseboard, no baseboard, or one of the KiCad reference carriers from [`../kicad/carriers/`](../kicad/carriers/):
  - plain X1 carrier, 62 × 46 mm
  - plain full-PAB carrier, 62 × 46 mm
  - Avionics-Plate-shaped 6X FMU breakout carrier, 210 × 210 mm
  - CM5 Avionics Plate, 210 × 210 mm (no 6X; the 6X module layers are hidden while it is selected)
- **Payload Standard stack:** adds the Bottom Plate, Avionics Plate, four sleeves, four press-fit standoffs, and 21 M3 inserts from [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard).

Presets: 6X + v2A, 6X + Mini, 6X only, v2A only, Stack + 6X, Plates only, KiCad X1, KiCad PAB, KiCad Avionics Plate, Stack + KiCad Plate, KiCad CM5 Plate. Each preset sets the controls and refits the view.

Other controls: orbit and zoom; `3/4 Top`, `3/4 Bottom`, `Top`, `Front`, `Side`, `Fit`, `Reset`, `PNG`, `Full`; **Explode module** slider (up to 34 mm); click any part for its inspector card. The sidebar status card shows the active compatibility notes (`constraints` in the manifest): stack replacement, the CM5 plate having no 6X, and illustrative-only combinations.

The KiCad carriers normally sit at the carrier plane under the 6X (PCB top 3.0 mm below the module PCB). They are alternatives to the Holybro baseboards, not additions.

**Stack replacement.** With the KiCad Avionics-Plate carrier selected and the Payload Standard stack ticked, the layers `fc_module_kicad_ap_stack` and `kicad_avionics_plate_stack_pcb` replace the unshifted ones with a manifest `translation` of `[0, -0.008, 0]` (metres, i.e. −8 mm): the carrier's PCB moves from Y = −1..+2 mm down to Y = −9..−6 mm, resting on the sleeves exactly where the recovered Avionics Plate sits, and the 6X moves down with it so it still sits 3.0 mm above the carrier. The recovered `stack_avionics` layer is hidden in that state (`when.baseboard` excludes `kicad_avionics_plate`), so the two plates are never shown together. The Bottom Plate, sleeves, standoffs and inserts stay unchanged. The 6X layer is split the same way: `fc_module` (all baseboards except the KiCad Avionics-Plate carrier), `fc_module_kicad_ap` (KiCad Avionics-Plate carrier, stack off) and `fc_module_kicad_ap_stack` (KiCad Avionics-Plate carrier, stack on).

All three controls must stay in the sidebar. Do not add them to `canvas_controls`; that moves a control onto the canvas and leaves its sidebar section empty.

![KiCad Avionics-Plate carrier with the 6X](images/viewer-kicad-avionics.png)

*KiCad Avionics Plate preset: the FMU-breakout carrier shaped as the Payload Standard Avionics Plate, with the 6X seated on it at the carrier plane.*

![KiCad Avionics Plate replacing the recovered Avionics Plate on the Payload Standard stack](images/viewer-stack-kicad-plate.png)

*Stack + KiCad Plate preset: the KiCad Avionics-Plate carrier replaces the recovered Avionics Plate and sits on the sleeves 8 mm below the carrier plane, with the 6X on top.*

![KiCad CM5 Avionics Plate](images/viewer-kicad-cm5.png)

*KiCad CM5 Plate preset: Raspberry Pi CM5 socket site (J1/J2), 4× M2.5 holes, +5 V bus and GND pours on the same plate outline; no 6X.*

![KiCad plain X1 carrier with the module hidden](images/viewer-kicad-x1.png)

*KiCad X1 preset with the module hidden. The PAB carrier looks similar with the X2 land pattern added ([`viewer-kicad-pab.png`](images/viewer-kicad-pab.png)).*

![Payload Standard stack with the 6X on the Standard Baseboard v2A](images/viewer-stack.png)

*Stack + 6X preset: Bottom Plate, sleeves and standoffs, Avionics Plate, then the baseboard and 6X. Placement is illustrative.*

### Models and node names

All GLBs share one stack frame (glTF, Y up, metres). The module PCB centre is at X = +3.0 mm, Z = 0. Baseboard and carrier PCB tops are at Y = +2.0 mm. The Payload Standard stack sits with the Bottom Plate top at Y = −20.0 mm and the Avionics Plate top at Y = −6.0 mm, against the bottom of the baseboard.

| Manifest layer | GLB | Nodes | Notes |
|---|---|---|---|
| `fc_module`, `fc_module_kicad_ap`, `fc_module_kicad_ap_stack` | `pixhawk6x_module_rev8.glb` | `pixhawk6x_module` → `module_case`, `module_pcb`, `module_pab_plugs`, `module_details` | Holybro REV8 module: housings, screws, PCB, card sockets, small parts, underside PAB plugs (gold). 3.45 MB, 53,190 triangles. The three layers share one node: shown at the carrier plane for every baseboard except the KiCad Avionics-Plate carrier, unshifted for that carrier with the stack off, and translated −8 mm with the stack on |
| `v2a_case`, `v2a_pcb`, `v2a_ports` | `pab_baseboard_v2a_rc08.glb` | `pab_baseboard_v2a` → `baseboard_case`, `baseboard_pcb`, `baseboard_ports` | Standard Baseboard v2A RC08: housings, PCB, ports/PCBA. Solid 1 of the vendor CAD, a loose thin tab that hangs below the board, is excluded. 1.86 MB, 33,983 triangles |
| `mini_case`, `mini_pcb`, `mini_ports` | `pab_baseboard_mini.glb` | `pab_baseboard_mini` → `mini_case`, `mini_pcb`, `mini_ports` | Holybro Mini Baseboard simple CAD: housing, PCB, 6-pin power connector, two DF40 receptacles. Rotated 180° about Y and shifted (+1.7 mm X, +0.16 mm Y) to sit under the module plugs with a 3.00 mm gap. 0.64 MB, 11,696 triangles |
| `kicad_x1_pcb`, `kicad_pab_pcb`, `kicad_avionics_plate_pcb`, `kicad_avionics_plate_stack_pcb`, `kicad_cm5_plate_pcb` | `kicad_carriers.glb` | `kicad_carrier_x1`, `kicad_carrier_pab`, `kicad_carrier_avionics_plate`, `kicad_carrier_cm5_avionics`, each with `_pcb`, `_copper`, `_pads`, `_holes`, `_silk` | Generated from the KiCad boards: PCB body and cut-outs, F.Cu tracks, pads, drills, F.SilkS outlines. No pours, inner-layer tracks, silk text, or component bodies. 1.95 MB, 26,779 triangles. The stack-placement layer is the same `kicad_carrier_avionics_plate` node translated −8 mm |
| `stack_bottom`, `stack_avionics`, `stack_hardware` | `payload_standard_stack.glb` | `payload_standard` → `bottom_plate`, `avionics_plate`, `sleeves`, `standoffs`, `m3_inserts` | Payload Standard stack from `payload-standard/models/payload_standard.glb` at commit `33dd96d`. 1.17 MB, 24,428 triangles. `stack_avionics` is hidden when `baseboard` is `kicad_avionics_plate` (the KiCad carrier replaces it) |

### Placement on the Avionics Plate

The baseboard rests on the Avionics Plate top face (z = 14 mm in the Payload Standard) with the module PCB centred on the plate and rotated 90° so its 31.40 × 24.40 mm hole pattern lines up with the plate's four Ø6.0 mm access holes at (±12.2, ±15.7) mm. The 40.2 × 92.3 mm baseboard footprint fits on the 210 × 210 mm diamond.

This is not a verified mount. The standard's four Ø2.0 mm holes at (±21.5, −26) and (±21.5, +32) mm are convenience holes for a standard Holybro baseboard, but no standoff height, hole match, or bracket has been checked against the CAD. Record the real mounting method in [`open-questions.md`](open-questions.md).

### Not in the viewer yet

- **Payload Standard top plate:** no drawing or CAD yet. The 6X module top currently sits about 37.8 mm above the Bottom Plate, versus about 30 mm for the reference top plate.
- **Airframe frames:** the HW-61X / HW-62X / HW-63X class repos are stubs. When frame CAD exists, add it as another carrier-like select option with matching layers and presets.
- **Carrier and harness detail:** baseboard circuitry, harnesses, batteries, and payloads are not modelled. The KiCad carriers are PCB-only renderings: no pours, silk text, or connectors.
- **KiCad carriers with the Payload stack:** the KiCad Avionics-Plate carrier replaces the recovered Avionics Plate when the stack is on (Stack + KiCad Plate preset). The small X1/PAB carriers and the CM5 plate at the carrier plane above the stack are illustrative only; the status card says so.
- **CM5 module on the CM5 plate:** no CM5 module housing is modelled in the viewer — only the carrier board. The 6X is hidden while the CM5 plate is selected.

## How the models were made

| Path | Purpose |
|---|---|
| [`../tools/generate_viewer_models.py`](../tools/generate_viewer_models.py) | Builds the four Holybro and Payload Standard GLBs from two official STEP files and `payload-standard/models/payload_standard.glb`: tessellation, vertex clustering at 0.35 mm, node groups, indexed flat-shaded output |
| [`../tools/generate_kicad_carrier_glb.py`](../tools/generate_kicad_carrier_glb.py) | Builds `kicad_carriers.glb` from the four KiCad boards: PCB body, F.Cu tracks, pads, drills, silkscreen |
| [`../viewer.json`](../viewer.json) | Manifest: brand, controls, presets, conditional layers, `camera.auto_fit_controls`, explode, inspector, outputs |
| [`../assets/brand/`](../assets/brand/) | HAWK WORKS brand kit embedded through the manifest `brand` override |
| [`../.github/workflows/pages.yml`](../.github/workflows/pages.yml) | Calls the shared `FortneyManufacturingLLC/hardware-viewer/.github/workflows/pages.yml@main` workflow to build `viewer.json` and deploy `docs/` |

Sources (not committed; downloaded from [Holybro](https://docs.holybro.com/autopilot/pixhawk-baseboards/download)):

- `pixhawk6x-REV8-basev2-A-rc08.stp` (SHA-256 `0610fa7762f88b5eb867647702c6a34bd2f6fe98ff04c158efb860ad077ac11c`): 6X REV8 module and Standard Baseboard v2A RC08.
- `Pixhawk-Basemini-3D-simple.stp` (SHA-256 `974a8cd934da4c22b5d64bb4c74574fd79f2e93f3cada805195e8e35278c9631`): Mini Baseboard.
- `payload-standard/models/payload_standard.glb` (SHA-256 `201808246a6a5c251afd3f5dfb5a93b1e46fbcc207600d838c9a59d7f4ec30e4` at commit `33dd96d`).

The Holybro STEP files carry no usable colours, so the viewer uses HAWK WORKS colours. Meshes are tessellated and clustered for the web; small fillets, silkscreen, copper, and features below the clustering grid are omitted. The Mini Baseboard uses Holybro's coarser "3D simple" model. Use the viewer for assembly context, not dimensions or fabrication.

### Rebuild

```powershell
# Official-CAD and Payload Standard GLBs (needs cadquery + pygltflib and the downloaded Holybro STEP files)
python tools/generate_viewer_models.py --holybro-dir "C:\path\to\holybro" `
    --payload-glb ..\payload-standard\models\payload_standard.glb

# KiCad carrier boards, validation, and carrier GLB (KiCad 8's Python for the boards and checks)
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\generate_kicad_carriers.py
python tools\generate_kicad_carrier_glb.py
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\check_kicad.py

# Viewer (from a sibling hardware-viewer checkout; CI also builds it)
python ..\..\hardware-viewer\tools\build_viewer.py viewer.json --check
python ..\..\hardware-viewer\tools\build_viewer.py viewer.json

# Reference data and local links
python tools\check_reference.py
```

GitHub Pages deploys from GitHub Actions on every push to `main`.

## Viewer brand and shared features

This repo has no viewer fork. `viewer.json` uses three features from the shared [`FortneyManufacturingLLC/hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer):

- `brand.wordmark`, `brand.favicon`, `brand.wordmark_width`, and `brand.theme` (upstream commits `014feab` and `23ab760`): V-Hawk masthead lockup, favicon, 260 px wordmark width, and the Viterbo Navy/Red theme. Palette and usage rules are in the [HAWK WORKS brand guide](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md#3d-viewers).
- `camera.auto_fit_controls` (`df68af6`, `7da2655`): with no `camera.frames`, the view refits at load, on resize, and after control or preset changes.

## Licensing of the viewer files

- Viewer code in `docs/index.html` and `exports/pixhawk-6x-viewer.html`: GPL-3.0-only, unmodified from [`FortneyManufacturingLLC/hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer). License text: [`../LICENSES/GPL-3.0-only.txt`](../LICENSES/GPL-3.0-only.txt).
- Holybro CAD GLBs (`pixhawk6x_module_rev8.glb`, `pab_baseboard_v2a_rc08.glb`, `pab_baseboard_mini.glb`): converted from unlicensed Holybro STEP files, used at the interim custodian's risk, removed on request. See [`rights.md`](rights.md).
- `payload_standard_stack.glb` and `kicad_carriers.glb`: converted from this organization's own work (the CM5 plate model is generated from this repo's KiCad board, which uses coordinates derived from Raspberry Pi's published CM5 IO Board KiCad files as a factual reference; no Raspberry Pi design file is redistributed).
- `viewer.json`, generator scripts, and docs: no license chosen yet.
- Brand assets in `assets/brand/`: Viterbo University and HAWK WORKS trademarks, not open licensed. See [Trademarks and permissions](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/brand.md#trademarks-and-permissions).
