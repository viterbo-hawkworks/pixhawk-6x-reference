# HawkWorks hardware viewer (fork)

This folder is a **modified copy of the FortneyMFG hardware-viewer** (viewer code `GPL-3.0-only`), rebranded for the Viterbo HawkWorks organization. It builds the single-file 3D viewer at [`../docs/index.html`](../docs/index.html) from [`../viewer.json`](../viewer.json).

| File | Origin / license |
|---|---|
| `app.js`, `app.css`, `template.html`, `build_viewer.py`, `LICENSE` | Copied from [`FortneyManufacturingLLC/hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer) at commit `b9ab67545dec26846c9c435db666ba8942b680e7`, **GPL-3.0-only**; modified for HawkWorks as listed in [`NOTICE`](NOTICE) |
| `brand/hawkw-wordmark-white.svg`, `brand/hawkw-favicon.svg` | New first-party HawkWorks marks made for this fork. The upstream FortneyMFG wordmark/icon/favicon assets (all rights reserved) are **not** used |

## What changed from upstream

- Masthead wordmark and favicon replaced with HawkWorks marks (`brand/`); defaults changed to HawkWorks / Viterbo University.
- Files flattened into `viewer/`; builder paths adjusted so the build runs from this repository alone.
- Manifest schema id renamed to `hawkworks.hardware-viewer/v1`; page-data global renamed `HAWKWORKS_VIEWER_DATA`; browser export renamed `window.HawkWorksViewer`; GLB generator and starter-KiCad strings changed to HawkWorks.
- No changes to the WebGL engine, controls, camera, inspector or CSS rules. All upstream copyright notices and the GPL-3.0-only license are kept.

This fork is not affiliated with or endorsed by Fortney Manufacturing LLC. The upstream project's own documentation and schema (CC-BY-SA-4.0) were not copied here.

## Build

From the repository root:

```powershell
python viewer/build_viewer.py viewer.json --check
python viewer/build_viewer.py viewer.json
```

The builder validates `viewer.json`, embeds the GLBs in `models/` and writes `docs/index.html` and `exports/pixhawk-6x-viewer.html` (both listed in `viewer.json` `build.outputs`). `.github/workflows/pages.yml` runs the same build and deploys `docs/` to GitHub Pages.

## License

Viewer code in this folder: **GPL-3.0-only** — see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). The 3D models in `models/`, the manifest content and the documentation are not relicensed by the GPL; see [`../docs/rights.md`](../docs/rights.md).
