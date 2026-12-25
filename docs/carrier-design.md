# Designing a custom carrier for the Pixhawk 6X

**Source note:** Synthesized on 2026-12-25 from DS-010 v0.7.0 (design examples), DS-019, the official Holybro PAB-BASE RC14 reference schematic and Holybro / PX4 documentation. Design decisions for HAWK WORKS are **not made yet**; this page lays out the choices and their consequences. See [`provenance.md`](provenance.md).

## 1. First decide what "carrier" means

The word can mean two different boards:

| Option | What you build | What it gives you |
|---|---|---|
| **A — PAB baseboard (full custom carrier)** | A carrier PCB with the X1 (and optionally X2) DF40 receptacles, plus your own power path, protection, PHY, transceivers, connectors, ID EEPROM etc. | Full control of size, connectors, current limits and mechanical fit. Most design work, and the board must satisfy PAB + firmware board-ID expectations. |
| **B — Mechanical plate under a stock 6X + baseboard** | No PAB design at all: buy the Holybro 6X with a Standard v2A/v2B or Mini baseboard and mount it on your plate | Fastest and lowest risk. Limited to the stock baseboard footprint, connector layout and dimensions (52.4 × 103.4 mm standard; 43.4 × 72.8 mm mini). |

A hybrid is also possible: a custom baseboard stack that keeps a stock 6X module (PAB-compliant) but integrates an existing mechanical plate, payload interface or companion computer. This is what the recovered third-year **Avionics Plate** concept points at, but whether the unfinished `avionics-plate` KiCad board was option A or B is **TBC**.

## 2. What a PAB baseboard must contain

The module only carries the FMU, sensors, USB-C and microSD. Everything below lives on the stock baseboard and must be provided (or deliberately omitted) on a custom carrier.

| Block | PAB signals involved | Stock 6X + baseboard | Needed on a custom PAB carrier? |
|---|---|---|---|
| **PAB X1 receptacle** | 100-pin Hirose DF40 | Yes | **Always** |
| **PAB X2 receptacle** | 50-pin Hirose DF40 | Yes | Only for Ethernet, external SPI6, CAN3, `FMU_CH9`–`FMU_CH12` |
| **Power inputs and power path** | `VDD_5V_IN` (X1 49/51/53/55), `nPOWER_IN_A/B/C` | 2× 6-pin 2.00 mm CLIK-Mate power-module inputs + USB-C; power mux priority POWER1 > POWER2 > USB (`VDD_5V_BRICK1` > `BRICK2` > `VBUS`); OV 5.85 V, UV 3.8 V in the reference notes | **Always** — some 5 V source and power path |
| **Protected 5 V outputs** | `VDD_5V_PERIPH_nEN/nOC`, `VDD_5V_HIPOWER_nEN/nOC`, `VDD_3V3_SPEKTRUM_POWER_EN` | Two BQ24315DSGR current-limited switches (1.5 A each), fault flags back to FMU | **Yes** — the FMU's port-power control expects them; size the limiters to your actual port load |
| **Baseboard ID** | `HW_VER_SENSE`, `HW_VER_REV_DRIVE`, I2C3 | Resistor divider / sensor EEPROM at I2C3 `0x51`; VER read from EEPROM on new hardware | **Yes** — plus a Pixhawk SIG board ID and firmware support (lead time!) |
| **IO MCU ("IO processor")** | X1 `USART6_RX_FROM_IO__RC_INPUT` / `USART6_TX_TO_IO__NC`, `IO_*` nets on the baseboard | STM32F103C8T7 running the PX4IO firmware; decodes PPM/SBUS/DSM RC, drives 8 `MAIN OUT` PWM, IO safety switch and LEDs; 10-pin IO debug port | **Decision** — omit only if you accept losing MAIN OUT + stock RC decoding. See §3 |
| **FMU debug** | X1 69/71 (USART3), 75/77 (SWD), 87 (nRST) | 10-pin JST-SH `SM10B` debug port with ESD protection and a diode to prevent back-feeding | **Yes** — strongly recommended for bring-up and recovery |
| **Ethernet PHY + termination + connector** | X2 RMII, MDIO/MDC, `ETH_PHY_nINT`, `ETH_POWER_EN` | LAN8742AI 100Base-TX PHY, termination, ESD, 4-pin JST-GH ETH port (or RJ45); transformerless applications called out | Only if you need Ethernet (e.g. companion computer) |
| **CAN transceivers** | `CAN1_TX/RX`, `CAN2_TX/RX` (X1), `CAN3_TX/RX` (X2) | CAN1/CAN2 on stock board; TJA1051TK/3 or MCP2562FD-H/MF recommended by DS-010 | Yes for CAN1/CAN2 if used; CAN3 optional |
| **External I2C / barometer / EEPROM** | I2C1, I2C2, I2C3 on X1 | I2C3 to external connector + on-board barometer/EEPROM; I2C1/I2C2 to GPS/power ports | As needed; remember 1.5 kΩ pull-ups are already on the module |
| **RC input circuits** | `FMU_PPM_INPUT` (X1 39); RC nets to the IO MCU | ESD-protected PPM/SBUS/DSM inputs into the IO MCU; S.Bus inverter; RSSI; 5 V RC and 3.3 V Spektrum supplies | Depends on §3 |
| **PWM outputs and servo rail** | FMU_CH1–8 (X1), FMU_CH9–12 (X2); IO_CH1–8 from IO MCU | 16 PWM outputs total: 6 FMU AUX + 8 IO MAIN on 3-pin servo headers, plus FMU_CH7/CH8 and SBUS_OUT/RSSI on a 6-pin AUX & RSSI port; `VDD_SERVO` 0–36 V rail; PWM 3.3 V default, 5 V selectable on v2 | As needed; a hexacopter needs at least 6 outputs |
| **USB-C connector** | X1 `USB_D_P/D_N` (76/78), `VBUS_SENSE` (80) | USB-C receptacle with ESD and CC resistors on the baseboard; USB 2.0 (480 Mbit per DS-010 table) | **Yes** — otherwise no USB programming/console; a USB-C breakout or at least test pads |
| **Sensors / audio / AD&IO / GPS ports** | USART1/2/5/7/8, `FMU_CAP1`, `ADC1_3V3/6V6`, `BUZZER_1`, `nARMED`, safety switch | Standard per DS-009 | As needed for the aircraft |

Sources: Holybro PAB-BASE RC14 sheets 2–11 (titles: *PAB and PPB*, *IO MCU STM32F103*, *connectors*, *CAN and SPI bus*, *RC and ADIO*, *Power MUX*, *Power*, PWM outputs, *Ethernet 100Base-TX*, *Sensors and EXT I2C*); DS-010 pp. 13–19 examples; DS-009.

## 3. The IO MCU question

On the stock baseboards the FMU is not the chip that reads your RC receiver. The baseboard carries a separate **STM32F103 IO coprocessor** (schematics call it the "IO MCU"; PX4 calls the firmware **PX4IO**). Holybro's schematic notes are blunt:

- "IO MCU are used all the time, RC decoding is done on it. RC don't wire to FMU."
- The Mini Baseboard schematic has the same note.

Consequences for a custom carrier:

- **Include the IO MCU** (copy the PAB-BASE RC14 sheet 3 + RC/PWM sheets): you get the 8 `MAIN OUT` IO PWM channels, PPM/SBUS/DSM RC decoding, IO safety switch, the IO debug port and the standard PX4 6X experience. Cost: an extra MCU that must be **programmed with the PX4IO firmware** in production, its crystal, level shifting and connectors.
- **Omit the IO MCU (FMU-only carrier):** smaller and simpler, and the FMU still gives you `FMU_CH1`–`FMU_CH12` (up to 12 PWM outputs from the FMU itself, X2 needed for CH9–12). RC input would have to go directly to the FMU (`FMU_PPM_INPUT` X1 pin 39, or `USART6_RX_FROM_IO__RC_INPUT` X1 pin 70 for serial RC). **Firmware support and behaviour for a no-IO 6X baseboard have not been confirmed** — treat this as an open research item, not a given.

Everything else on the carrier can be scaled to the mission; the IO MCU is the biggest scope fork.

## 4. Official reference designs — download these first

The Holybro download pages host the real reference schematics and 3D CAD. This repo does not redistribute them; get them from the canonical pages:

- **Baseboard download page:** <https://docs.holybro.com/autopilot/pixhawk-baseboards/download>
  - `PAB-BASE-V2.pdf` — schematic titled **PAB-BASE, RC14**, 11 sheets, sheets dated 2025-02-11 (the Standard Baseboard v2 schematic). This is effectively the worked reference design for a 6X PAB baseboard.
  - `BASE-MINI-RC04.pdf` — Mini Baseboard schematic (11 sheets).
  - `Pixhawk-FC-Module-REV8.stp`, `Pixhawk-FC-Module-PCBA.stp`, `pixhawk6x-REV8-basev2-A-rc08.stp`, baseboard / mounting STEP files.
- **6X download page:** <https://docs.holybro.com/autopilot/pixhawk-6x/download> — module CAD files.
- **Pixhawk Standards:** <https://github.com/pixhawk/Pixhawk-Standards> — DS-009, DS-010, DS-012, DS-019 (and DS-020 if a 6X-RT is ever considered).

The PAB-BASE RC14 revision record on its first sheet shows how much the reference board changed over time (PWM level shifters were added and changed as recently as RC14, 2025-02-11). Note which revision you are reading.

## 5. Design checklist for the custom carrier

**Requirements**

- [ ] Which 6X variant and revision (6X vs 6X Pro; Rev 8 vs older)? Which firmware (PX4 or ArduPilot, version)?
- [ ] Option A (custom PAB baseboard) or Option B (stock baseboard on a plate)?
- [ ] If A: include the IO MCU? Which ports and connectors does the airframe actually need? Ethernet? CAN? How many PWM outputs?
- [ ] Power sources and redundancy: one or two power modules? Which connector (stock 2.00 mm CLIK-Mate or an airframe-specific one)? What is the actual 5 V load per port?
- [ ] Mechanical envelope: how does it fit the Avionics Plate / airframe? Connector access through the plate cut-outs? Mounting holes and standoff stack?
- [ ] Which baseboard ID route (EEPROM ID allocation request) and who owns the firmware board definition?

**Schematic**

- [ ] PAB X1 (100-pin DF40) and, if needed, X2 (50-pin DF40) wired with the exact DS-010 signal names. The `Pixhawk6X` symbols in [`kicad/`](../kicad/) already carry those names, paired with the carrier-top-view footprints ([`kicad.md`](kicad.md)).
- [ ] Power path to `VDD_5V_IN` with priority, OV/UV behaviour and `nPOWER_IN_A/B/C` status as intended.
- [ ] Current-limited peripheral rails with fault feedback (`_nEN` / `_nOC`).
- [ ] Baseboard ID divider/EEPROM + `HW_VER_SENSE`/`HW_VER_REV_DRIVE`; I2C pull-ups left to the module.
- [ ] FMU debug port (10-pin JST-SH) and IO debug port if the IO MCU is fitted.
- [ ] ESD/protection at every external connector; series resistors near connectors.
- [ ] Ethernet PHY + termination + connector (if used); CAN transceivers; RC and PWM protection.
- [ ] USB-C connector with ESD and CC resistors.
- [ ] Test points on `VDD_5V_IN`, `FMU_VDD_3V3`, `HW_VER_SENSE`, debug UART/SWD and power-good/fault signals.

**PCB**

- [ ] Follow the DS-010 layout rules in [`pab-interface.md`](pab-interface.md#8-pcb-layout-rules-from-ds-010): 50/90/100 Ω impedance, RMII lengths, ≥ 1 mm power trace with ≥ 2 vias, no plane splits.
- [ ] DF40 footprint and pin-1 orientation verified against a physical module (see the mirroring warning in [`pab-interface.md`](pab-interface.md#reading-the-datasheet-drawings-without-getting-mirrored)). Start from the generated `Pixhawk6X` footprints in [`kicad/`](../kicad/), which follow the Hirose land pattern, then check pin 1 on a real 6X.
- [ ] Module outline, 4× Ø2.0 mm grounded holes, 3.0 mm board-to-board spacing, standoff heights and M2 hardware verified.
- [ ] Thermal relief under the module for the bottom-side M7.
- [ ] Mechanical check against the Avionics Plate STEP / recovered geometry.

**Before fabricating**

- [ ] First article: buy a real 6X module (and a stock baseboard for comparison), measure connector position, pin-1 end, standoff height and case clearance.
- [ ] Confirm the baseboard ID is recognised by the chosen firmware; document the board definition and firmware build.
- [ ] Independent review of the schematic against DS-010 and PAB-BASE; ERC/DRC clean; peer review with HAWK WORKS alumni.

## 6. What this reference repo does not contain yet

- **KiCad footprints, symbols and plain carriers exist — as reference only.** [`kicad/`](../kicad/) provides the `Pixhawk6X` footprint library (X1/X2 DF40HC(3.0) receptacles, composite module footprints with the PCB outline and four grounded holes, grounded M2 and 3.0 mm NPTH mounting-hole footprints) and symbol library, plus three **power-only reference plain carriers** that are ERC/DRC clean in KiCad 8.0.4: `pixhawk6x-plain-x1` and `pixhawk6x-plain-pab` (62 × 46 mm) and **`pixhawk6x-plain-avionics-plate`** — a 210 × 210 mm rounded-diamond board shaped as the Payload Standard Avionics Plate (wire cut-outs, four 3.0 mm cardinal holes, 3.0 mm reference thickness, full-PAB 6X footprint rotated −90° so its grounded holes sit on the plate's (±12.2, ±15.7) mm access-hole pattern). All three are generated from the `reference/` data plus the Payload Standard plate geometry, rendered in the [3D viewer](viewer.md), and checked by `tools/check_kicad.py` (120/120 checks), but have **not** been verified on hardware: pin-1 orientation comes from mirroring the DS-010/DS-012 bottom view, and standoff/screw fit, the 3.0 mm PCB thickness and fabrication still need a physical, plate and DFM check. See [`kicad.md`](kicad.md). The plain carriers are not complete baseboards — they have no power path, protection, ID EEPROM, USB, IO MCU, transceivers, connectors or signal routing.
- **No 3D model inside the KiCad footprints.** Holybro's official STEP files cover the module and a mated v2A assembly; use those links above for mechanical CAD. The footprint library assigns no 3D model and contains no Holybro geometry; the viewer's `models/kicad_plain_carriers.glb` is generated from the repo's own carrier boards.
- **No firmware or board-ID work.** PX4 board files for a custom HAWK WORKS baseboard are a separate task.
- **No HAWK WORKS-specific requirements.** Those belong with the carrier project in [`avionics-plate`](https://github.com/viterbo-hawkworks/avionics-plate) and the recovered standard in [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) (the Avionics Plate is Part B of the Payload Standard). In particular, whether an `avionics-plate` PCB replaces the mechanical plate or stacks on it — and how the 6X footprint rotation lines up with the plate's Ø6 access holes at (±12.2, ±15.7) mm — is still open (see [`kicad.md`](kicad.md#5-using-the-library-in-a-carrier-project-eg-avionics-plate)).
