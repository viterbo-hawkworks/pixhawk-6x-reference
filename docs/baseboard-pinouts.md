# Stock baseboard port pinouts

**Source note:** Transcribed on 2026-12-25 from Holybro's documentation: [Pixhawk Baseboard v2 Ports](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-baseboard-v2-ports), [Pixhawk Mini Baseboard Ports](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-mini-baseboard-ports) and the [Baseboard Changelog](https://docs.holybro.com/autopilot/pixhawk-baseboards/baseboard-changelog). Not verified against a physical baseboard. These are the **mating-side (external) port pinouts** — the FMU-side contract is in [`pab-interface.md`](pab-interface.md).

Useful because: a custom carrier that wants to keep plugging in the same GPS, telemetry radio, power module, RC receiver, CAN nodes or ESCs should reproduce these pinouts and signal levels at its own connectors.

**Conventions on this page:** all connectors are **JST-GH 1.25 mm** unless noted. `FMU PWM OUT` is also known as **AUX OUT**; `I/O PWM OUT` is also known as **MAIN OUT**. "Pin 1" location must be taken from the connectors' physical keying / Holybro's pinout drawing — do not infer it from this text.

## 1. Standard Baseboard v2 (v2A and v2B)

- **v2A and v2B have identical port pinouts.** The only difference is the orientation of the header pins.
- v2A/v2B replaced Baseboard v1: smaller footprint, new header housings, added PWM level shifter (3.3 V ↔ 5 V via resistor or solder bridge), aluminum CNC case, and several ports moved to the side. v1 is obsolete; its pinout is not reproduced here (see Holybro's [v1 ports page](https://docs.holybro.com/autopilot/pixhawk-baseboards/pixhawk-baseboard-v1-ports) and the changelog).

### Power and serial ports

| Port | Pins | Pinout |
|---|---|---|
| **POWER1 (main)**, **POWER2 (backup)** — 2.00 mm CLIK-Mate, 6-pin | 1–6 | 1: `VDD5V_BRICK1/2` (+5 V) · 2: `VDD5V_BRICK1/2` (+5 V) · 3: SCL (3.3 V) · 4: SDA (3.3 V) · 5: GND · 6: GND |
| **TELEM1** (UART7), **TELEM2** (UART5), **TELEM3** (USART2) — 6-pin | 1–6 | 1: +5 V VCC · 2: TX (out, 3.3 V) · 3: RX (in, 3.3 V) · 4: CTS (in) · 5: RTS (out) · 6: GND |
| **GPS1** — 10-pin | 1–10 | 1: +5 V VCC · 2: TX1 (out) · 3: RX1 (in) · 4: SCL1 · 5: SDA1 · 6: `SAFETY_SWITCH` · 7: `SAFETY_SWITCH_LED` · 8: `VDD_3V3` · 9: `BUZZER-` · 10: GND |
| **GPS2** — 6-pin | 1–6 | 1: +5 V VCC · 2: TX8 (out) · 3: RX8 (in) · 4: SCL2 · 5: SDA2 · 6: GND |
| **UART4 & I2C** — 7-pin | 1–7 | 1: +5 V VCC · 2: TX4 (out) · 3: RX4 (in) · 4: SCL3 · 5: SDA3 · 6: `NFC_GPIO` · 7: GND |
| **I2C** — 4-pin | 1–4 | 1: +5 V VCC · 2: SCL3 · 3: SDA3 · 4: GND |
| **USB** — 4-pin | 1–4 | 1: VBUS (+5 V) · 2: DM · 3: DP · 4: GND |
| **ETH** — 4-pin | 1–4 | 1: RXN · 2: RXP · 3: TXN · 4: TXP |

### CAN, SPI, AD&IO and RC

| Port | Pins | Pinout |
|---|---|---|
| **CAN1**, **CAN2** — 4-pin | 1–4 | 1: +5 V VCC · 2: CANH1/2 · 3: CANL1/2 · 4: GND |
| **SPI** (external SPI6) — 11-pin | 1–11 | 1: +5 V VCC · 2: `SPI6_SCK` · 3: `SPI6_MISO` · 4: `SPI6_MOSI` · 5: `SPI6_CS1` · 6: `SPI6_CS2` · 7: `SPIX_SYNC` · 8: `SPI6_DRDY1` · 9: `SPI6_DRDY2` · 10: `SPI6_nRESET` · 11: GND |
| **AD&IO** — 8-pin | 1–8 | 1: +5 V VCC · 2: `FMU_CAP1` · 3: `FMU_BOOTLOADER` · 4: `FMU_RST_REQ` · 5: `NARMED` · 6: `ADC1_3V3` · 7: `ADC1_6V6` · 8: GND |
| **AUX & RSSI** — 6-pin | 1–6 | 1: +5 V · 2: `FMU_CH7` (AUX7, 3.3 V) · 3: `FMU_CH8` (AUX8, 3.3 V) · 4: GND · 5: `SBUS_OUT/RSSI_IN` · 6: GND |
| **RC IN** — 3-pin (S / + / −) | S, +, − | S: SBUS/PPM in (3.3 V) · +: `VDD_5V_RC` (+5 V) · −: GND |
| **DSM RC** — **JST-ZH 1.5 mm**, 3-pin | 1–3 | 1: `VDD_3V3_SPEKTRUM` (+3.3 V) · 2: GND · 3: DSM/Spektrum in (3.3 V) |

### PWM outputs

| Output group | Connector | Pinout |
|---|---|---|
| **FMU PWM OUT (AUX OUT)** | 3-pin servo headers | S: `FMU_CH1`–`FMU_CH6` (3.3 V default) · +: `VDD_SERVO` (0–36 V) · −: GND. AUX7 and AUX8 are on the **AUX & RSSI** port above |
| **I/O PWM OUT (MAIN OUT)** | 3-pin servo headers | S: `IO_CH1`–`IO_CH8` (3.3 V default) · +: `VDD_SERVO` (0–36 V) · −: GND |

Holybro notes: the PWM signal output of MAIN and AUX can be changed to 5 V via a resistor change; the I/O PWM (MAIN) channels come from the baseboard's IO MCU, the FMU PWM (AUX) channels from the FMU.

### Debug ports

Both are **JST-SH 1.0 mm**, 10-pin.

| Pin | IO Debug | FMU Debug |
|---:|---|---|
| 1 | `IO_VDD_3V3` (+3.3 V) | `FMU_VDD_3V3` (+3.3 V) |
| 2 | `IO_USART1_TX` | `FMU_USART3_TX` |
| 3 | NC | `FMU_USART3_RX` |
| 4 | `IO_SWD_IO` | `FMU_SWD_IO` |
| 5 | `IO_SWD_CK` | `FMU_SWD_CK` |
| 6 | `IO_SWO` | `SPI6_SCK_EXTERNAL1` (shared with SWO) |
| 7 | `IO_SPARE_GPIO1` | `NFC_GPIO` |
| 8 | `IO_SPARE_GPIO2` | `PH11` |
| 9 | `IO_nRST` | `FMU_nRST` |
| 10 | GND | GND |

The PX4 Guide's FMU Debug pinout matches (pin 1 is `Vtref`; pins 2/3 console TX/RX; 4/5 SWDIO/SWCLK; 6 SWO; 7 NFC GPIO; 8 PH11; 9 nRST; 10 GND).

## 2. Mini Baseboard

Holybro's Mini Baseboard is compatible with Pixhawk 5X and 6X. Fewer ports fit on a 43.4 × 72.8 mm board; the PWM outputs move to two 10-pin JST-GH connectors.

| Port | Pins | Pinout |
|---|---|---|
| **Power** — 2.00 mm CLIK-Mate, 6-pin | 1–6 | 1: `VDD5V_BRICK1/2` (+5 V) · 2: `VDD5V_BRICK1/2` (+5 V) · 3: SCL1/2 · 4: SDA1/2 · 5: GND · 6: GND |
| **TELEM1** (UART7), **TELEM2** (UART5) — 6-pin | 1–6 | 1: +5 V VCC · 2: TX (out) · 3: RX (in) · 4: CTS (in) · 5: RTS (out) · 6: GND |
| **GPS1** — 10-pin | 1–10 | same as Standard v2 GPS1 |
| **GPS2** — 6-pin | 1–6 | same as Standard v2 GPS2 |
| **CAN1** — 4-pin | 1–4 | 1: +5 V VCC · 2: CANH1 · 3: CANL1 · 4: GND |
| **I2C** — 4-pin | 1–4 | 1: +5 V VCC · 2: SCL3 · 3: SDA3 · 4: GND |
| **ETH** — 4-pin | 1–4 | 1: RXN · 2: RXP · 3: TXN · 4: TXP |
| **DSM RC** — JST-ZH 1.5 mm, 3-pin | 1–3 | 1: `VDD_3V3_SPEKTRUM` · 2: GND · 3: DSM/Spektrum in |
| **SBUS RC** — 5-pin | 1–5 | 1: `VDD_5V_RC` (+5 V) · 2: SBUS/PPM in · 3: NC · 4: `SBUS_OUT/RSSI_IN` · 5: GND |
| **FMU PWM OUT (AUX OUT)** — 10-pin | 1–10 | 1: `VDD_Servo` · 2–9: `FMU_CH1`–`FMU_CH8` · 10: GND |
| **I/O PWM OUT (MAIN OUT)** — 10-pin | 1–10 | 1: `VDD_Servo` · 2–9: `IO_CH1`–`IO_CH8` · 10: GND |
| **IO Debug** — JST-SH 1.0 mm, 10-pin | 1–10 | same as Standard v2 IO Debug |
| **FMU Debug** — JST-SH 1.0 mm, 10-pin | 1–10 | same as Standard v2 FMU Debug |

Holybro's Mini Baseboard Ports page does not list TELEM3, CAN2, UART4 & I2C, SPI, AD&IO, AUX&RSSI or a separate USB connector; do not assume they are broken out on the Mini without checking the board and schematic.

## 3. Differences between v2A and v2B, and from v1

- **v2A vs v2B:** identical pinouts; only the header-pin orientation differs (see the two board photos on Holybro's v2 ports page).
- **v1 → v2:** SMALLER board; new header housing; PWM level shifter added; aluminum CNC case; UART4 & I2C, SPI, AD&IO, DSM RC and JST USB ports moved from the top to the side; AUX7, AUX8 and SBUS_OUT/RSSI_IN moved to the side on a JST-GH port. The full changelog is on Holybro's [Baseboard Changelog](https://docs.holybro.com/autopilot/pixhawk-baseboards/baseboard-changelog).

## 4. What this means for a custom carrier

- These connector pinouts are **Holybro's choices**, not PAB requirements. A custom carrier can use different connectors (Molex, larger JST, solder pads, board-to-board) as long as the **signal names, voltage domains and IO MCU/FMU routing** are preserved or deliberately changed and documented.
- If a custom carrier is meant to drop in for a stock baseboard, the port list and pinouts above are the compatibility target.
- Holybro's port names are conventions. On the PAB itself the same signals carry the FMU names (`USART1_*_GPS1`, `UART7_*_TELEM1`, `IO_CH*` only exists on the baseboard, and so on); see [`pab-interface.md`](pab-interface.md).
