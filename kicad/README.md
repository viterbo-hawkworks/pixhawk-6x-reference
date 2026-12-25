# Pixhawk 6X KiCad library and reference carriers

**Reference assets, generated from the data in `../reference/` and checked with KiCad 8.0.4. Not hardware-validated.** Full guide, orientation contract, port pinouts and caveats: [`../docs/kicad.md`](../docs/kicad.md). All four carriers are also shown in the [3D viewer](../docs/viewer.md) (*Baseboard / carrier* → KiCad options; presets *KiCad X1*, *KiCad PAB*, *KiCad Avionics Plate*, *Stack + KiCad Plate*, *KiCad CM5 Plate*).

## Libraries

| Library | Contents |
|---|---|
| `Pixhawk6X.pretty/` — footprint library `Pixhawk6X` | `Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm` (X1 / CM5, 100 pads), `Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm` (X2, 50 pads), `Pixhawk6X_Carrier_Module` (X1 + X2 + 4 grounded M2 holes), `Pixhawk6X_Carrier_Module_X1` (X1 + 4 holes, no X2), `Pixhawk6X_MountingHole_M2_Grounded` (grounded M2 hole), `Pixhawk6X_MountingHole_M3_NPTH` (3.0 mm NPTH hole for the Avionics Plate cardinal points) |
| `Pixhawk6X.kicad_sym` — symbol library `Pixhawk6X` | `Pixhawk6X_X1`, `Pixhawk6X_X2`, `Pixhawk6X_Carrier_Module`, `Pixhawk6X_Carrier_Module_X1`, `Pixhawk6X_MountingHole` |
| `CM5.kicad_sym` — symbol library `CM5` | `CM5_Socket_A`, `CM5_Socket_B` — 100-pin Raspberry Pi CM5 socket symbols (pads 1–100 = CM5 pins 1–100 / 101–200), pin names from `../reference/cm5_pinout.csv` |

All 6X footprints are in **carrier top view**: module PCB centre at the origin, microSD slot left, **X1 right (+10.90, 0)**, **X2 left (−15.00, 0)**, **pin 1 bottom-right**, odd pins up the +X column. In the composite footprints the pads are named `X1_1..X1_100`, `X2_1..X2_50` and `H1..H4`; the composite symbols use the same pin numbers and carry the DS-010 signal names.

Using the library from another KiCad project (for example `avionics-plate`), add to its `fp-lib-table` / `sym-lib-table`:

```
(lib (name "Pixhawk6X")(type "KiCad")(uri "${KIPRJMOD}/../pixhawk-6x-reference/kicad/Pixhawk6X.pretty")(options "")(descr "Pixhawk 6X PAB carrier footprints (reference)"))
(lib (name "Pixhawk6X")(type "KiCad")(uri "${KIPRJMOD}/../pixhawk-6x-reference/kicad/Pixhawk6X.kicad_sym")(options "")(descr "Pixhawk 6X PAB carrier symbols (reference)"))
```

or copy `Pixhawk6X.pretty/`, `Pixhawk6X.kicad_sym` (and `CM5.kicad_sym` for a CM5 carrier) into the project (record the source and commit; no license has been chosen yet).

The `fp-lib-table` and `sym-lib-table` files in this folder let you open `kicad/` itself as a KiCad project, for example to run `kicad-cli sym export svg`.

## Reference carriers

| Folder | What it is |
|---|---|
| [`carriers/pixhawk6x-plain-x1/`](carriers/pixhawk6x-plain-x1/) | 62 × 46 mm, 2-layer, X1-only module footprint + 5 V input header (`J1` 1×02) + `C1` 10 µF + full-board GND pour. Routed for +5V/GND only. ERC/DRC clean. |
| [`carriers/pixhawk6x-plain-pab/`](carriers/pixhawk6x-plain-pab/) | 62 × 46 mm, 2-layer, full-PAB module footprint (X1 + X2) + 5 V input header (`J1` 2×02) + `C1` 10 µF + `C2` 100 nF + full-board GND pour. Routed for +5V/GND only; signals no-connect. ERC/DRC clean. |
| [`carriers/pixhawk6x-avionics-plate/`](carriers/pixhawk6x-avionics-plate/) | **Avionics-Plate-shaped 6X FMU breakout carrier**: 210 × 210 mm rounded 45° diamond (R5 tips), wire cut-outs, four 3.0 mm M3 cardinal holes, 3.0 mm PCB, full-PAB footprint at the plate centre rotated −90°, **4 layers** (F.Cu fan-out + pour, In1 lanes, In2 stubs/columns, B.Cu plane). 14 JST-GH/SH ports (GPS1, GPS2, TELEM1–3, UART4 & I2C, I2C, SPI, FMU Debug, FMU PWM OUT, RC IN, CAN1/2), TJA1051T/3 CAN transceivers + optional 120 Ω termination, buzzer driver, 5 V input and servo VDD input. ERC/DRC clean. |
| [`carriers/cm5-avionics-plate/`](carriers/cm5-avionics-plate/) | **CM5 Avionics Plate** (planning reference): same plate outline/cut-outs/cardinal holes, 2-layer 3.0 mm board with a Raspberry Pi CM5 socket site at the plate centre — two 100-pin DF40HC(3.0)-100DS sockets (J1 = CM5 pins 1–100, J2 = 101–200), four M2.5 NPTH holes on the 33 × 48 mm CM5 pattern, 2×02 +5 V input header J3 with C1/C2, 1.0 mm +5V bus to J1 pins 77/79/81/83/85/87, GND pours on all 51 GND pins. ERC/DRC clean. |

**These are reference carriers, not complete baseboards or finished products.** The plain X1/PAB carriers are power/ground-only. The 6X breakout carrier has **no IO MCU, Ethernet PHY, USB, power path/protection, current-limited 5 V switches, baseboard ID EEPROM, 3.3 V regulator, ESD protection or level shifting**, and its port `+5V` pins are unfused. The CM5 plate has **no 3.3 V/1.8 V rails, data interfaces, ID EEPROM or sequencing**. Do not fabricate without adding the rest of the carrier blocks ([`../docs/carrier-design.md`](../docs/carrier-design.md)) and checking first articles.

## Regenerate, render and check

```powershell
python tools\generate_kicad_assets.py
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\generate_kicad_carriers.py
python tools\generate_kicad_carrier_glb.py     # models/kicad_carriers.glb for the viewer
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\check_kicad.py
python tools\render_kicad_previews.py          # optional: needs pymupdf + pillow
python ..\..\hardware-viewer\tools\build_viewer.py viewer.json
```

(paths relative to the repository root). Do not hand-edit the generated `.kicad_mod`, `.kicad_sym`, `.kicad_sch` or `.kicad_pcb` files; change the generators instead. `reports/kicad-validation.json` holds the latest check result (160/160 checks).

## Rights

These files and `models/kicad_carriers.glb` are this repository's own generated work and currently carry **no license** (the repository has not chosen one yet). The DF40 land pattern, module dimensions, Payload Standard Avionics Plate outline, PAB port pinouts and CM5 pinout/mechanical data are published facts from Hirose, Pixhawk Standards, Holybro documentation, `payload-standard`, the Raspberry Pi CM5 datasheet and Raspberry Pi's CM5 IO Board KiCad files, cited in `../docs/provenance.md`; no third-party KiCad library file is copied. See [`../docs/rights.md`](../docs/rights.md).
