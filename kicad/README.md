# Pixhawk 6X KiCad library and reference plain carriers

**Reference assets, generated from the data in `../reference/` and checked with KiCad 8.0.4. Not hardware-validated.** Full guide, orientation contract and caveats: [`../docs/kicad.md`](../docs/kicad.md). All three carriers are also shown in the [3D viewer](../docs/viewer.md) (*Baseboard / carrier under the 6X* → KiCad options; presets *KiCad X1*, *KiCad PAB*, *KiCad Avionics Plate*).

## Libraries

| Library | Contents |
|---|---|
| `Pixhawk6X.pretty/` — footprint library `Pixhawk6X` | `Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm` (X1, 100 pads), `Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm` (X2, 50 pads), `Pixhawk6X_Carrier_Module` (X1 + X2 + 4 grounded M2 holes), `Pixhawk6X_Carrier_Module_X1` (X1 + 4 holes, no X2), `Pixhawk6X_MountingHole_M2_Grounded` (grounded M2 hole), `Pixhawk6X_MountingHole_M3_NPTH` (3.0 mm NPTH hole for the Avionics Plate cardinal points) |
| `Pixhawk6X.kicad_sym` — symbol library `Pixhawk6X` | `Pixhawk6X_X1`, `Pixhawk6X_X2`, `Pixhawk6X_Carrier_Module`, `Pixhawk6X_Carrier_Module_X1`, `Pixhawk6X_MountingHole` |

All footprints are in **carrier top view**: module PCB centre at the origin, microSD slot left, **X1 right (+10.90, 0)**, **X2 left (−15.00, 0)**, **pin 1 bottom-right**, odd pins up the +X column. In the composite footprints the pads are named `X1_1..X1_100`, `X2_1..X2_50` and `H1..H4`; the composite symbols use the same pin numbers and carry the DS-010 signal names.

Using the library from another KiCad project (for example `avionics-plate`), add to its `fp-lib-table` / `sym-lib-table`:

```
(lib (name "Pixhawk6X")(type "KiCad")(uri "${KIPRJMOD}/../pixhawk-6x-reference/kicad/Pixhawk6X.pretty")(options "")(descr "Pixhawk 6X PAB carrier footprints (reference)"))
(lib (name "Pixhawk6X")(type "KiCad")(uri "${KIPRJMOD}/../pixhawk-6x-reference/kicad/Pixhawk6X.kicad_sym")(options "")(descr "Pixhawk 6X PAB carrier symbols (reference)"))
```

or copy `Pixhawk6X.pretty/` and `Pixhawk6X.kicad_sym` into the project (record the source and commit; no license has been chosen yet).

The `fp-lib-table` and `sym-lib-table` files in this folder let you open `kicad/` itself as a KiCad project, for example to run `kicad-cli sym export svg`.

## Reference plain carriers

| Folder | What it is |
|---|---|
| [`carriers/pixhawk6x-plain-x1/`](carriers/pixhawk6x-plain-x1/) | 62 × 46 mm, 2-layer, X1-only module footprint + 5 V input header (`J1` 1×02) + `C1` 10 µF + full-board GND pour. Routed, ERC/DRC clean. |
| [`carriers/pixhawk6x-plain-pab/`](carriers/pixhawk6x-plain-pab/) | 62 × 46 mm, 2-layer, full-PAB module footprint (X1 + X2) + 5 V input header (`J1` 2×02) + `C1` 10 µF + `C2` 100 nF + full-board GND pour. Routed for +5V/GND only; X2 signals are no-connect. ERC/DRC clean. |
| [`carriers/pixhawk6x-plain-avionics-plate/`](carriers/pixhawk6x-plain-avionics-plate/) | **Avionics-Plate-shaped**, 210 × 210 mm rounded 45° diamond (R5 tips) with the Payload Standard wire cut-outs (35 × 15 ellipse, 50 × 20 R5 slot) and four 3.0 mm M3 cardinal holes; 3.0 mm reference thickness, 2 layers, full-PAB module footprint at the plate centre **rotated −90°** so its four grounded M2 holes sit on the plate's (±12.2, ±15.7) mm access-hole pattern; +5V/GND only. ERC/DRC clean. |

All three are **power-only reference carriers, not complete PAB baseboards**: no power path, protection, ID EEPROM, USB, IO MCU, transceivers or signal breakout. Do not fabricate without adding the rest of the carrier blocks ([`../docs/carrier-design.md`](../docs/carrier-design.md)).

## Regenerate, render and check

```powershell
python tools\generate_kicad_assets.py
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\generate_kicad_carriers.py
python tools\generate_kicad_carrier_glb.py     # models/kicad_plain_carriers.glb for the viewer
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\check_kicad.py
python tools\render_kicad_previews.py          # optional: needs pymupdf + pillow
python ..\..\hardware-viewer\tools\build_viewer.py viewer.json
```

(paths relative to the repository root). Do not hand-edit the generated `.kicad_mod`, `.kicad_sym`, `.kicad_sch` or `.kicad_pcb` files; change the generators instead. `reports/kicad-validation.json` holds the latest check result.

## Rights

These files and `models/kicad_plain_carriers.glb` are this repository's own generated work and currently carry **no license** (the repository has not chosen one yet). The DF40 land pattern, module dimensions and Payload Standard Avionics Plate outline are published facts from Hirose, Pixhawk Standards and `payload-standard` documents, cited in `../docs/provenance.md`; no third-party KiCad library file is copied. See [`../docs/rights.md`](../docs/rights.md).
