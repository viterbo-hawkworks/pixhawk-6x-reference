# The Pixhawk 6X module

**Source note:** Compiled on 2026-12-25 from the Pixhawk Standards (DS-010 v0.7.0, DS-012 v0.4.0, DS-019) and Holybro / PX4 documentation. Not yet checked against HAWK WORKS hardware. See [`provenance.md`](provenance.md).

## 1. What it is

The **Holybro Pixhawk 6X** is a Pixhawk-standard autopilot built to the **FMUv6X** standard (DS-012) on the **Pixhawk Autopilot Bus** (DS-010). It is modular: the **FMU module** (processor, sensors, USB-C, microSD, case) is a System-on-Module that plugs into a **baseboard** through PAB connectors X1 (100-pin) and X2 (50-pin).

On the stock aircraft the baseboard supplies the power path, the protected peripheral 5 V rails, the IO coprocessor (8 "MAIN" PWM channels and RC decoding), the Ethernet PHY, CAN transceivers, connectors and the baseboard ID. See [`carrier-design.md`](carrier-design.md) for the block list.

## 2. Variants — know which one you have

| Product | Standard | Processor | Notes |
|---|---|---|---|
| **Pixhawk 6X** | FMUv6X (DS-012) | STM32H753/H743 (Cortex-M7, 480 MHz, 2 MB flash, 1 MB RAM) | The subject of this repo. Current shipping revision is **Rev 8** |
| **Pixhawk 6X Pro** | FMUv6X (DS-012) | STM32H753 | Same PAB interface and baseboard options, but industrial IMU set (ADIS16470 + IIM-42652 + ICM-45686); taller module (38.8 × 31.8 × 30.1 mm, 50 g) |
| **Pixhawk 6X-RT** | FMUv6X-RT (DS-020) | NXP i.MX RT1176 (Cortex-M7 1 GHz + M4 400 MHz) | Different vendor/SoC, PAB-compatible, separate firmware target (`px4_fmu-v6xrt_default`). **Not** covered pin-for-pin by this repo |

**HAWK WORKS:** the third-year record only says "Pixhawk 6X" — the variant, revision and baseboard are **TBC**. Do not assume the baseboard pinouts in [`baseboard-pinouts.md`](baseboard-pinouts.md) or the firmware target apply until that is confirmed.

## 3. Current specification (Pixhawk 6X, Rev 8)

From Holybro's *Technical Specification* (accessed 2026-12-25):

| Area | Value |
|---|---|
| FMU processor | STM32H753/H743; 32-bit Arm Cortex-M7, 480 MHz, 2 MB flash, 1 MB RAM |
| IO processor | STM32F103 (on the **baseboard**), 32-bit Arm Cortex-M3, 72 MHz, 64 KB SRAM |
| On-board sensors (current, Rev 8) | 3× ICM-45686 accel/gyro; barometers ICP20100 and BMP388/580/581; magnetometer IST8310 (requires PX4 1.18.0+) or BMM150 |
| On-board sensors (previous, Rev 3/4) | BMI088/ICM-20649, ICM-42688-P and ICM-42670-P accel/gyro; 2× BMP388 barometers; BMM150 magnetometer |
| Max input voltage | 6 V |
| USB power input | 4.75–5.25 V |
| Servo rail input | 0–36 V |
| Current limiters | TELEM1 + GPS2 output: 1.5 A; all other ports combined: 1.5 A |
| Module dimensions / mass | 38.8 × 31.8 × 14.6 mm / 23 g |
| Standard Baseboard dimensions / mass | 52.4 × 103.4 × 16.7 mm / 51 g (Holybro specification table; confirm against the exact baseboard revision) |
| Mini Baseboard dimensions / mass | 43.4 × 72.8 × 14.2 mm / 26.5 g |
| Operating temperature | −25 to 85 °C (Holybro); −40 to 85 °C quoted in DS-012 / PX4 |

### Interfaces (as marketed for the complete 6X + baseboard)

- 16 PWM servo outputs total: 8 FMU PWM and 8 IO PWM; hardware-switchable 3.3 V / 5 V signal mode on the Standard Baseboard v2 (resistor or solder bridge).
- RC input: PPM and S.Bus input, dedicated S.Bus output, analog/PWM RSSI input, Spektrum/DSM input.
- 4 general-purpose serial ports (3 with full flow control; Telem1 has its own 1.5 A limiter; UART4/I2C has an NFC GPIO).
- 2 GPS ports (GPS1 full with safety switch; GPS2 basic).
- 1 I2C port, 1 SPI port (2 chip selects, 2 data-ready, SPI sync, SPI reset), 2 CAN buses, 1 Ethernet port (100 Mbps, transformerless applications called out), 2 power inputs with SMBus (POWER1/POWER2), AD & IO port (2 analog inputs, 1 PWM/capture input, 2 debug/GPIO lines), FMU debug and IO debug ports.

Pin-level details for the stock baseboards are in [`baseboard-pinouts.md`](baseboard-pinouts.md). The FMU-facing side is [`pab-interface.md`](pab-interface.md).

## 4. Module revisions and how the FMU reports them

DS-019 defines two separate things:

- **REV** — revision of the **FMU module**, sensed by the FMU itself.
- **VER** — version of the **baseboard**, sensed by the FMU from the baseboard's `HW_VER_SENSE` / `HW_VER_REV_DRIVE` circuit.

Each is read as a voltage divider. Values 0–10 use resistor pairs defined in DS-019; **value 7 means "read the real ID from EEPROM"**. DS-019 says the Pixhawk project is *no longer accepting resistor-based REV/VER pairs* and is moving all new hardware to EEPROM logic:

| FMUv6X REV (resistor-encoded) | Meaning |
|---:|---|
| 0x001 | CUAV v6x |
| 0x003 | Holybro FMUv6x rev 3 |
| 0x004 | Holybro FMUv6x rev 4 |
| 0x005 | ClearSky AVEGA (FMUv6X) |
| 0x006 | Holybro FMUv6x rev 6 |
| 0x007 | Read revision from EEPROM |
| 0x008 | Holybro FMUv6x rev 8 (current) |
| 0x010 | Auterion FMUv6x 0.6.0 (EEPROM) |

Baseboard VER 0x007 with a board ID in a baseboard EEPROM is the route for **new baseboards**, including a custom carrier. DS-019 lists existing EEPROM baseboard IDs (e.g. `0x100` Holybro Pixhawk Jetson Baseboard, `0x150` ZeroOne X6 Baseboard, `0x200` Amovlab ICF6 Baseboard) and describes how a manufacturer requests a new one. See [`pab-interface.md`](pab-interface.md#baseboard-id-and-version-sensing) for the carrier implications.

## 5. Serial port map (PX4, FMUv6X)

From the PX4 Holybro Pixhawk 6X page (the FMU's own UART names match the PAB X1/X2 signal names):

| UART | PX4 device | Stock port | Suggested PAB pins (see pinout) |
|---|---|---|---|
| USART1 | `/dev/ttyS0` | GPS1 | X1 34 (RX) / 36 (TX) |
| USART2 | `/dev/ttyS1` | TELEM3 | X1 40 (TX) / 42 (RX), 46 (RTS) / 48 (CTS) |
| USART3 | `/dev/ttyS2` | Debug console | X1 69 (TX) / 71 (RX) |
| UART4 | `/dev/ttyS3` | UART4 & I2C | X1 98 (TX) / 96 (RX) |
| UART5 | `/dev/ttyS4` | TELEM2 | X1 52 (TX) / 54 (RX), 58 (RTS) / 60 (CTS) |
| USART6 | `/dev/ttyS5` | PX4IO / RC | X1 70 (RX from IO) / 72 (TX to IO) |
| UART7 | `/dev/ttyS6` | TELEM1 | X1 64 (TX) / 66 (RX), 22 (RTS) / 24 (CTS) |
| UART8 | `/dev/ttyS7` | GPS2 | X1 28 (TX) / 30 (RX) |

The port names (GPS1, TELEM1, PX4IO) are conventions of the stock baseboards; a custom carrier can route these UARTs differently, but firmware defaults, cable harnesses and existing airframe documentation should be updated together. The 6X-RT uses a completely different UART mapping.

## 6. Source discrepancies worth knowing

The public sources do not agree everywhere. Where they differ, this repo prefers the **Pixhawk Standards**, then **Holybro's current product documentation and official schematics**, and records the conflict:

1. **Sensor set.** The PX4 Guide still lists the older three-IMU set (ICM-20649/BMI088, ICM-42688-P, ICM-42670-P, BMM150, 2× BMP388) and an IO processor of "STM32F100". Holybro's current specification lists Rev 8 sensors (3× ICM-45686, ICP20100 + BMP388/580/581, IST8310 or BMM150) and an STM32F103 IO processor. DS-019 identifies Rev 8 (`0x008`) as the current Holybro revision.
2. **Where the Ethernet PHY lives.** The product overview text says the 6X has "an integrated Microchip Ethernet PHY". Electrically, the FMU reaches the baseboard over **RMII on PAB X2**, and the LAN8742AI PHY and its termination are on the **baseboard** (Holybro PAB-BASE reference schematic, sheet 10, and DS-010 *Ethernet Transceiver* example). A custom carrier that wants Ethernet must provide the PHY.
3. **Module height.** Holybro's current table says 38.8 × 31.8 × 14.6 mm; some older pages/mirrors quote 16.8 mm. Use the official Holybro figure and check the physical module; the PAB **case envelope limit** is 38.8 × 31.8 mm regardless.
4. **Operating temperature.** Holybro's current table says −25 to 85 °C; DS-012 and PX4 say −40 to 85 °C.

## 7. Open questions

See [`open-questions.md`](open-questions.md). The short list for this page: which 6X variant, module revision, baseboard and firmware are actually in the HAWK WORKS fleet?
