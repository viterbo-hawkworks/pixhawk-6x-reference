# ADR 0007 — 6X FMU-breakout Avionics-Plate carrier, stack replacement in the viewer, and CM5 Avionics Plate

- Status: Accepted (2026-12-25)
- Supersedes in part: ADR [0006](0006-avionics-plate-carrier-and-viewer.md) (the Avionics-Plate-shaped carrier is no longer power/ground-only; the recovered Avionics Plate is now replaced in the viewer when the KiCad carrier is selected with the stack on)

## Context

ADR 0006 added `pixhawk6x-plain-avionics-plate`, a power/ground-only board shaped as the Payload Standard Avionics Plate, shown in the viewer as an alternative baseboard at the carrier plane. Three gaps remained:

1. In the viewer the recovered Payload Standard Avionics Plate stayed visible under a KiCad Avionics-Plate carrier, so the two plates could appear together. The carrier should be able to take the recovered plate's place on the sleeves.
2. The Avionics-Plate-shaped carrier had no ports: it only routed +5 V and GND. A useful reference should at least carry the stock FMU ports (GPS, telemetry, SPI, debug, PWM, RC, CAN, buzzer) wired straight to the FMU's own PAB pins, without pretending to be a complete baseboard.
3. A second, unrelated airframe computer is in use: the Raspberry Pi Compute Module 5. Its interface carrier project, [`FortneyManufacturingLLC/CM4-CM5-Universal-Carrier`](https://github.com/FortneyManufacturingLLC/CM4-CM5-Universal-Carrier), is linked, and a CM5 socket-site carrier on the same Avionics Plate outline is wanted as a planning reference.

## Decision

1. **Replace `pixhawk6x-plain-avionics-plate` with `pixhawk6x-avionics-plate`** (same Payload Standard outline, cut-outs, cardinal holes, 3.0 mm reference thickness, full-PAB `Pixhawk6X_Carrier_Module` rotated −90° at the plate centre). It becomes a **4-layer FMU breakout carrier**:
   - 14 JST-GH/SH ports with stock v2A/Mini mating pinouts: GPS1 (10), GPS2 (6), TELEM1–3 (6 each), UART4 & I2C (7), I2C (4), SPI (11), FMU Debug (10, JST-SH), FMU PWM OUT (10, Mini pinout), RC IN (3, PPM), CAN1/CAN2 (4 each), plus a 2×02 servo VDD input header J15 and the 2×02 5 V input J1.
   - Support circuits: two TJA1051T/3 CAN transceivers with optional 120 Ω termination and 100 nF decoupling; a 2N7002 low-side buzzer driver with Schottky flyback diode for GPS1 pin 9 (`BUZZER−`); C1 10 µF + C2 100 nF on +5 V; FMU_VDD_3V3 routed as a light logic/reference rail only.
   - Routing is a deterministic, checked plan (`tools/avionics_plate_breakout.py`): F.Cu fan-out stubs + GND pour, In1.Cu one horizontal lane per net (an outer SPI band north of the connector row, the main north band, and the south band), In2.Cu vertical tap stubs plus eight columns (1.0 mm +5 V bus column; seven east-corridor columns for X1-odd-row nets that feed north-side ports), and a solid B.Cu GND plane.
   - It stays an honest **partial** baseboard: no IO MCU, Ethernet PHY, USB, power-module input, power path/protection, current-limited 5 V switches, baseboard ID EEPROM, 3.3 V regulator, ESD protection or level shifting; RC IN is PPM only; port `+5V` pins are unfused.
2. **Viewer stack replacement (manifest-only, no viewer fork).** The manifest uses upstream `layers[].translation` (metres) and `when` value arrays:
   - `fc_module` is split into `fc_module` (all other baseboards), `fc_module_kicad_ap` (KiCad Avionics-Plate carrier, stack off) and `fc_module_kicad_ap_stack` (KiCad Avionics-Plate carrier, stack on, `translation: [0, -0.008, 0]`);
   - `kicad_avionics_plate_pcb` (stack off) / `kicad_avionics_plate_stack_pcb` (stack on, same −8 mm translation): the carrier's PCB top moves from +2.0 mm to −6.0 mm, i.e. Y = −9..−6 mm, resting on the sleeves exactly where the recovered Avionics Plate sits;
   - `stack_avionics` is hidden when `baseboard == kicad_avionics_plate`, so the recovered plate and the KiCad plate are never shown together;
   - new preset **Stack + KiCad Plate**; `constraints` notes explain stack replacement, the carrier-plane state, and illustrative-only combinations (small carriers or the CM5 plate with the stack).
3. **CM5 Avionics Plate** (`kicad/carriers/cm5-avionics-plate/`), a **planning reference** on the same plate outline: 2-layer, 3.0 mm, two 100-pin DF40HC(3.0)-100DS sockets (`Pixhawk6X:Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm`) at plate (−17.0, −2.5) and (+17.0, −2.5) mm, four M2.5 NPTH holes on the CM5 33 × 48 mm pattern, 2×02 +5 V input header J3 with C1/C2, a 1.0 mm +5 V bus to J1 pins 77/79/81/83/85/87, GND pours on all 51 GND pins. Socket placement is derived from Raspberry Pi's official CM5 IO Board KiCad files (RP-008099-DD-1) and the CM5 datasheet; the pin names come from a new `reference/cm5_pinout.csv`; a new `kicad/CM5.kicad_sym` holds the two 100-pin schematic symbols. Viewer: new baseboard option, layer `kicad_cm5_plate_pcb`, preset **KiCad CM5 Plate** (6X hidden while selected), constraint note and inspector card.
4. **Viewer GLB renamed** `models/kicad_plain_carriers.glb` → `models/kicad_carriers.glb` with a fourth node `kicad_carrier_cm5_avionics`.
5. **Validation:** `tools/check_kicad.py` rewritten for the four carriers (plan invariants, netlist sets, footprint/pad placement, routing layer discipline, GLB bounds): 160/160 checks pass, all four carriers ERC 0 / DRC 0 / unconnected 0 / parity 0 with KiCad 8.0.4.

## Consequences

- The recovered Payload Standard Avionics Plate still exists in `payload_standard_stack.glb` and in `payload-standard`; the viewer shows it for every baseboard except the KiCad Avionics-Plate carrier. The `avionics-plate` repo and ADR 0006's "separate plates" framing are updated accordingly.
- The breakout carrier is the first KiCad board here with routed signals, vias and 4 layers. Its layout is generated from the plan module; changing ports means editing `tools/avionics_plate_breakout.py`, re-running the plan checks and regenerating, not hand-editing the board.
- The CM5 plate is deliberately not a CM5 carrier: it carries no 3.3 V/1.8 V rails, data interfaces, EEPROM or sequencing, and its socket/standoff mechanics are unverified on hardware. Treat its connector coordinates as derived planning data until checked against a physical CM5 and the full mechanical drawing.
- The two ports/rail decisions worth revisiting on hardware: (a) port `+5V` pins share the unfused `VDD_5V_IN` rail, (b) `FMU_VDD_3V3` is used as a light reference rail for GPS1, debug and CAN VIO. Both must be reviewed before any aircraft use.
- `CM5`, `Raspberry Pi` and related marks belong to Raspberry Pi Ltd; the plate is a HAWK WORKS reference design and is not affiliated with or endorsed by Raspberry Pi. No Raspberry Pi design file is redistributed — only factual coordinates and pin names are used.
