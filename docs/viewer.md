# 3D viewer

Live viewer (GitHub Pages): **<https://viterbo-hawkworks.github.io/pixhawk-6x-reference/>**

Offline copy: [`../exports/pixhawk-6x-viewer.html`](../exports/pixhawk-6x-viewer.html) (same file as [`index.html`](index.html); both embed the GLB and need no network once downloaded).

![HawkWorks Pixhawk 6X + PAB Baseboard viewer](images/viewer-hero.png)

*Module exploded off the baseboard bay with the official Holybro CAD.*

## What it shows

The **official Holybro CAD** of the complete assembly: the **Pixhawk 6X module (REV8)** seated on the **Pixhawk Standard Baseboard v2A (RC08)**. Source file: `pixhawk6x-REV8-basev2-A-rc08.stp` from [Holybro's baseboard download page](https://docs.holybro.com/autopilot/pixhawk-baseboards/download). The viewer is hosted under **Viterbo HawkWorks** branding using the upstream FortneyMFG hardware-viewer with a manifest `brand` override (no fork — see [`rights.md`](rights.md)).

| Layer / item | GLB nodes | What it is in the official CAD |
|---|---|---|
| **Pixhawk 6X module (REV8)** — *lifts with the Explode slider* | `pixhawk6x_module` → `module_case`, `module_pcb`, `module_pab_plugs`, `module_details` | Top, mid and base metal housings with four corner screws; the 36.00 × 29.00 mm module PCB; internal shields/boards, card sockets and small components; the underside PAB X1 (100-pin) and X2 (50-pin) DF40 plugs, highlighted **gold** |
| **Baseboard housing** | `baseboard_case` | Top shell (forms the recessed PAB bay and the port cut-outs), bottom shell and front block of the Standard Baseboard v2A RC08 |
| **Baseboard main PCB** | `baseboard_pcb` | The carrier PCB visible around the module bay |
| **Ports + internal PCBA** | `baseboard_ports` | Connector/PCBA assembly and side bracket — one combined high-detail solid in the STEP; includes the PAB receptacle area and the external port connectors |

Controls: orbit/zoom, `3/4 Top`, `3/4 Bottom`, `Top`, `Front`, `Side`, `Fit`, `Reset`, `PNG`, `Full`; **Explode module** slider (lifts the 6X up to 34 mm off the baseboard); **Layers** popover for per-part visibility and Solo; click any part for its inspector card with dimensions and links back to the docs.

For the view in the hero image: drag **Explode module** to 100 % and press **Fit**. The first frame is the assembled 6X on its baseboard.

## How the model was made

| Path | Purpose |
|---|---|
| [`../tools/generate_official_viewer_model.py`](../tools/generate_official_viewer_model.py) | Reads the official STEP with XCAF, tessellates each solid, vertex-clusters solids with more than 3000 triangles (0.35 mm grid), assigns node groups and HawkWorks colours, and writes an indexed flat-shaded GLB (Y up, metres) |
| [`../models/pixhawk6x_basev2a.glb`](../models/pixhawk6x_basev2a.glb) | The committed model: 5.35 MB, 88,449 triangles, 28 nodes (root → 2 groups → 7 named nodes → colour meshes) |
| [`../viewer.json`](../viewer.json) | Manifest: `brand` override, page text, groups, explode settings, inspector cards, output paths |
| [`../docs/index.html`](index.html), [`../exports/pixhawk-6x-viewer.html`](../exports/pixhawk-6x-viewer.html) | Built single-file viewer (7.3 MB; embeds GLB, CSS and JS) |
| [`../docs/assets/hawkw-wordmark-white.svg`](assets/hawkw-wordmark-white.svg), [`../docs/assets/hawkw-favicon.svg`](assets/hawkw-favicon.svg) | HawkWorks masthead wordmark and favicon used through the manifest `brand` override |
| [`../.github/workflows/pages.yml`](../.github/workflows/pages.yml) | Calls the shared `FortneyManufacturingLLC/hardware-viewer/.github/workflows/pages.yml@main` reusable workflow, which builds `viewer.json` and deploys `docs/` |

Model generation facts:

- **Source:** `pixhawk6x-REV8-basev2-A-rc08.stp`, SHA-256 `0610fa7762f88b5eb867647702c6a34bd2f6fe98ff04c158efb860ad077ac11c` (the revision published on Holybro's download page on 2026-12-25). The STEP file itself is **not committed** — only the converted GLB is.
- **Geometry:** 6 baseboard solids + 125 module solids = 131 solids; 246,458 raw tessellation triangles reduced to **88,449** triangles by vertex clustering the heavy solids (≤ 0.35 mm grid). No vendor colours are available in the STEP; colours are HawkWorks' own palette (metal greys for housings, dark green for PCBs, gold for the PAB plugs, a neutral mix for small parts).
- **Simplifications:** meshes are tessellated and clustered for web display; very small fillets, text, silk-screen, copper and internal structure below the clustering resolution are not represented. Treat the viewer as a visual/assembly reference, **not** as dimensional or fabrication data.

Rebuild the GLB (optional — only needed if you change the generator):

```powershell
# 1. Download pixhawk6x-REV8-basev2-A-rc08.stp from
#    https://docs.holybro.com/autopilot/pixhawk-baseboards/download
# 2. Install CadQuery + pygltflib, then:
python tools/generate_official_viewer_model.py --step "C:\path\to\pixhawk6x-REV8-basev2-A-rc08.stp"
```

Rebuild the self-contained HTML after editing `viewer.json` or the GLB:

```powershell
# from a sibling checkout of the shared viewer (or let GitHub Actions do it):
python ..\hardware-viewer\tools\build_viewer.py viewer.json --check
python ..\hardware-viewer\tools\build_viewer.py viewer.json
python tools\check_reference.py
```

GitHub Pages is set to deploy from **GitHub Actions** (Settings → Pages → Source: GitHub Actions); every push to `main` runs the shared workflow.

## Branding without a fork

The shared `FortneyManufacturingLLC/hardware-viewer` now supports a top-level manifest object:

```json
"brand": {
  "wordmark": "docs/assets/hawkw-wordmark-white.svg",
  "favicon": "docs/assets/hawkw-favicon.svg"
}
```

Paths are relative to `viewer.json`; both files must be SVG (≤ 512 KB). Omitted fields keep the FortneyMFG defaults. This repo supplies only its own two small SVG marks — it does not copy or modify the viewer code, and its `.github/workflows/pages.yml` is the same three-line reuse pattern as the FortneyMFG design repos. The upstream feature was added on 2026-12-25 in commit `014feab` (see the upstream README, "Per-project branding").

## What the viewer is not

- **Not affiliated with or endorsed by Holybro.** "Pixhawk" and "Holybro" are used only to identify the hardware.
- **Not a licensed vendor CAD distribution.** Holybro publishes the STEP without a license statement; this repo uses a converted GLB at the interim custodian's discretion and will remove it on request. See [`rights.md`](rights.md).
- **Not a substitute for the official files.** Download `PAB-BASE-V2.pdf` and the STEP files from Holybro for design work.
- **Not fabrication or fit-check data.** The RC08 baseboard assembly in this download may lag the currently shipping baseboard revision; check real hardware.

## Licensing of the viewer files

- Viewer code embedded in `docs/index.html` and `exports/pixhawk-6x-viewer.html`: **GPL-3.0-only**, unmodified from [`FortneyManufacturingLLC/hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer) (license text: [`../LICENSES/GPL-3.0-only.txt`](../LICENSES/GPL-3.0-only.txt)).
- `models/pixhawk6x_basev2a.glb`: converted from Holybro's official STEP; not licensed to HawkWorks under an open license; used with the custodian's risk acceptance.
- `viewer.json`, generator script, docs and HawkWorks marks: first-party; no license chosen yet under the organization's pending-license policy.
