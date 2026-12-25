#!/usr/bin/env python3
"""Layout + routing plan for the expanded Avionics-Plate-shaped Pixhawk 6X carrier.

Pure Python (no pcbnew import): imported by ``generate_kicad_carriers.py`` to build the
KiCad project and by ``check_kicad.py`` to re-check the plan invariants.  Everything here
is deterministic.

What this board is
------------------
A 4-layer reference carrier shaped as the Payload Standard Avionics Plate (210 x 210 mm
rounded diamond, R5 tips, two wire cut-outs, four 3.0 mm NPTH cardinal holes) carrying the
full-PAB ``Pixhawk6X_Carrier_Module`` footprint rotated -90 deg at the plate centre.
It breaks the FMU's own PAB pins straight out to stock-pinout JST-GH / JST-SH ports
(GPS1, GPS2, TELEM1-3, UART4 & I2C, I2C, SPI, FMU Debug, FMU PWM OUT, RC IN, CAN1, CAN2) plus
a servo VDD input header and two CAN transceivers with optional 120 ohm termination.

It is NOT a complete PAB baseboard: there is no IO MCU (so no I/O PWM / MAIN outputs, no
IO debug, no IO-side USB/RC), no Ethernet PHY/magnetics, no USB, no power module input or
power path / protection / current-limited 5 V switches, no baseboard ID EEPROM and no
3.3 V regulator.  ``FMU_VDD_3V3`` (X1 pins 84/86) is only routed as a light 3.3 V logic /
reference rail for GPS1, FMU Debug and the CAN transceivers' VIO pins - not as an accessory
supply.  Port pins are wired straight to the PAB pads: no ESD protection, series resistors,
level shifters, SBUS inverter or RC input conditioning.  Reference only, not
hardware-validated; verify pin-1 orientation and fit on a physical 6X first.

Routing architecture (4 layers)
-------------------------------
* F.Cu   - footprints, short fan-out stubs from pads to tap vias, GND pour.
* In1.Cu - one horizontal routing lane per signal net (plus +5V, FMU_VDD_3V3, VDD_SERVO).
* In2.Cu - vertical tap stubs from every tap via to the net's lane, plus vertical columns
           for the nets that need two lanes (the +5V bus from north to south, and the
           seven X1-odd-row nets that feed north-side connectors) and +5V column.
* B.Cu   - solid GND plane.

Every tap via is a through via (F.Cu pad stub -> In2 stub -> In1 lane -> ...); geometry is
checked by ``validate_plan()`` (stub-to-stub, via-to-stub, via-to-via, lane bands and F.Cu
polyline clearance).
"""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------
# Board reference constants (shared with generate_kicad_carriers.py)
# --------------------------------------------------------------------------
AV_ORIGIN = 110.0
AV_TIP = 105.0
AV_R = 5.0
AV_CARDINAL = [(100.0, 0.0), (0.0, 100.0), (-100.0, 0.0), (0.0, -100.0)]
AV_THICKNESS = 3.0

CLEARANCE = 0.20
VIA_DIA = 0.60
VIA_DRILL = 0.30

# --------------------------------------------------------------------------
# Footprint names
# --------------------------------------------------------------------------
FP_GH = {n: f"JST_GH_SM{n:02d}B-GHS-TB_1x{n:02d}-1MP_P1.25mm_Horizontal" for n in (3, 4, 6, 7, 10, 11)}
FP_SH10 = "JST_SH_SM10B-SRSS-TB_1x10-1MP_P1.00mm_Horizontal"
FP_DIP = "PinHeader_1x02_P2.54mm_Vertical"

# --------------------------------------------------------------------------
# Connectors (JST-GH / JST-SH horizontal)
# --------------------------------------------------------------------------
PORTS = [
    dict(ref="J2", name="GPS1", fp=FP_GH[10], lib="Connector_JST", pins=10, x=62.73, y=64.5, rot=0,
         value="SM10B-GHS-TB",
         nets={1: "+5V", 2: "GPS1_TX", 3: "GPS1_RX", 4: "I2C1_SCL", 5: "I2C1_SDA", 6: "SAFETY_SWITCH",
               7: "SAFETY_LED", 8: "FMU_VDD_3V3", 9: "BUZZER_N", 10: "GND"}),
    dict(ref="J3", name="GPS2", fp=FP_GH[6], lib="Connector_JST", pins=6, x=79.74, y=64.5, rot=0,
         value="SM06B-GHS-TB",
         nets={1: "+5V", 2: "GPS2_TX", 3: "GPS2_RX", 4: "I2C2_SCL", 5: "I2C2_SDA", 6: "GND"}),
    dict(ref="J4", name="TELEM1", fp=FP_GH[6], lib="Connector_JST", pins=6, x=94.25, y=64.5, rot=0,
         value="SM06B-GHS-TB",
         nets={1: "+5V", 2: "TELEM1_TX", 3: "TELEM1_RX", 4: "TELEM1_CTS", 5: "TELEM1_RTS", 6: "GND"}),
    dict(ref="J5", name="TELEM2", fp=FP_GH[6], lib="Connector_JST", pins=6, x=108.76, y=64.5, rot=0,
         value="SM06B-GHS-TB",
         nets={1: "+5V", 2: "TELEM2_TX", 3: "TELEM2_RX", 4: "TELEM2_CTS", 5: "TELEM2_RTS", 6: "GND"}),
    dict(ref="J6", name="TELEM3", fp=FP_GH[6], lib="Connector_JST", pins=6, x=123.27, y=64.5, rot=0,
         value="SM06B-GHS-TB",
         nets={1: "+5V", 2: "TELEM3_TX", 3: "TELEM3_RX", 4: "TELEM3_CTS", 5: "TELEM3_RTS", 6: "GND"}),
    dict(ref="J7", name="UART4 & I2C", fp=FP_GH[7], lib="Connector_JST", pins=7, x=137.78, y=64.5, rot=0,
         value="SM07B-GHS-TB",
         nets={1: "+5V", 2: "UART4_TX", 3: "UART4_RX", 4: "I2C3_SCL", 5: "I2C3_SDA", 6: "NFC_GPIO", 7: "GND"}),
    dict(ref="J9", name="SPI", fp=FP_GH[11], lib="Connector_JST", pins=11, x=156.03, y=64.5, rot=0,
         value="SM11B-GHS-TB",
         nets={1: "+5V", 2: "SPI_SCK", 3: "SPI_MISO", 4: "SPI_MOSI", 5: "SPI_CS1", 6: "SPI_CS2", 7: "SPI_SYNC",
               8: "SPI_DRDY1", 9: "SPI_DRDY2", 10: "SPI_nRESET", 11: "GND"}),
    dict(ref="J8", name="I2C", fp=FP_GH[4], lib="Connector_JST", pins=4, x=50.0, y=108.0, rot=270,
         value="SM04B-GHS-TB",
         nets={1: "+5V", 2: "I2C3_SCL", 3: "I2C3_SDA", 4: "GND"}),
    dict(ref="J10", name="FMU Debug", fp=FP_SH10, lib="Connector_JST", pins=10, x=165.0, y=108.0, rot=90,
         value="SM10B-SRSS-TB",
         nets={1: "FMU_VDD_3V3", 2: "USART3_TX", 3: "USART3_RX", 4: "SWDIO", 5: "SWCLK", 6: "SPI_SCK",
               7: "NFC_GPIO", 8: "PH11", 9: "FMU_nRST", 10: "GND"}),
    dict(ref="J11", name="FMU PWM OUT", fp=FP_GH[10], lib="Connector_JST", pins=10, x=62.0, y=149.0, rot=0,
         value="SM10B-GHS-TB",
         nets={1: "VDD_SERVO", 2: "FMU_CH1", 3: "FMU_CH2", 4: "FMU_CH3", 5: "FMU_CH4", 6: "FMU_CH5",
               7: "FMU_CH6", 8: "FMU_CH7", 9: "FMU_CH8", 10: "GND"}),
    dict(ref="J12", name="RC IN", fp=FP_GH[3], lib="Connector_JST", pins=3, x=76.0, y=149.0, rot=0,
         value="SM03B-GHS-TB",
         nets={1: "PPM", 2: "+5V", 3: "GND"}),
    dict(ref="J13", name="CAN1", fp=FP_GH[4], lib="Connector_JST", pins=4, x=92.0, y=149.0, rot=0,
         value="SM04B-GHS-TB",
         nets={1: "+5V", 2: "CAN1_H", 3: "CAN1_L", 4: "GND"}),
    dict(ref="J14", name="CAN2", fp=FP_GH[4], lib="Connector_JST", pins=4, x=127.0, y=149.0, rot=0,
         value="SM04B-GHS-TB",
         nets={1: "+5V", 2: "CAN2_H", 3: "CAN2_L", 4: "GND"}),
]
PORT_BY_REF = {p["ref"]: p for p in PORTS}


def port_pad(port, k):
    """Board (x, y) of connector pin k signal pad centre."""
    n = port["pins"]
    x0, y0, rot = port["x"], port["y"], port["rot"]
    pitch = 1.0 if port["fp"] == FP_SH10 else 1.25
    off = (k - 1 - (n - 1) / 2.0) * pitch
    if rot == 0:
        return (x0 + off, y0 - 1.85)
    if rot == 270:      # pads east of body, pin 1 at the top
        return (x0 + 1.85, y0 + off)
    if rot == 90:       # pads west of body, pin 1 at the bottom
        return (x0 - 2.0, y0 - off)
    raise ValueError(rot)


def port_tap(port, k):
    """Tap via position for connector pin k."""
    px, py = port_pad(port, k)
    if port["rot"] == 0 and port["y"] < 100:       # north row
        return (px, 64.75)
    if port["rot"] == 0:                           # south row
        return (px, 149.25)
    if port["rot"] == 270:                         # west flank, staircase east
        return (53.4 + 0.68 * (k - 1), py)
    if port["rot"] == 90:                          # east flank, staircase east
        return (165.3 + 0.68 * (k - 1), py)
    raise ValueError(port["ref"])


# --------------------------------------------------------------------------
# Support parts (placement, pads, F.Cu pad->tap stub, tap via)
# --------------------------------------------------------------------------
def _soic(x, y, nets):
    pads, taps, fcu = {}, {}, {}
    left = [(1, -1.905), (2, -0.635), (3, 0.635), (4, 1.905)]
    right = [(5, 1.905), (6, 0.635), (7, -0.635), (8, -1.905)]
    for n, dy in left:
        pads[str(n)] = (x - 2.475, y + dy)
    for n, dy in right:
        pads[str(n)] = (x + 2.475, y + dy)
    return pads


def _rc(x, y, pitch):
    return {"1": (x - pitch, y), "2": (x + pitch, y)}


PARTS = [
    # 5 V power input header (2x02 2.54 mm), C1 10 uF 0805, C2 100 nF 0603 (west wing)
    dict(ref="J1", lib_id="Connector_Generic:Conn_02x02_Odd_Even", fp_lib="Connector_PinHeader_2.54mm",
         fp="PinHeader_2x02_P2.54mm_Vertical", value="5V_IN", x=44.5, y=76.0, rot=0,
         descr="5 V power input header: pins 1,2 = +5V; pins 3,4 = GND",
         pads={"1": (44.5, 76.0), "2": (47.04, 76.0), "3": (44.5, 78.54), "4": (47.04, 78.54)},
         nets={"1": "+5V", "2": "+5V", "3": "GND", "4": "GND"},
         taps={"1": (50.0, 76.0)},   # +5V tap via (pad 2 joins pad 1 on F.Cu, 0.8 mm tie)
         fcu={"1": [((44.5, 76.0), (50.0, 76.0))]}, fcu_w={"1": 0.5}),
    dict(ref="C1", lib_id="Device:C", fp_lib="Capacitor_SMD", fp="C_0805_2012Metric", value="10uF",
         x=51.5, y=84.5, rot=0, descr="10 uF 0805 bulk capacitor on +5V",
         pads={"1": (50.55, 84.5), "2": (52.45, 84.5)}, nets={"1": "+5V", "2": "GND"},
         taps={}, fcu={"1": [((50.55, 84.5), (50.55, 87.5)), ((50.55, 87.5), (50.725, 87.725)), ((50.725, 87.725), (50.725, 89.5))]},
         fcu_w={"1": 0.35}),
    dict(ref="C2", lib_id="Device:C", fp_lib="Capacitor_SMD", fp="C_0603_1608Metric", value="100nF",
         x=51.5, y=89.5, rot=0, descr="100 nF 0603 decoupling capacitor on +5V",
         pads={"1": (50.725, 89.5), "2": (52.275, 89.5)}, nets={"1": "+5V", "2": "GND"},
         taps={"1": (50.725, 91.5)}, fcu={"1": [((50.725, 89.5), (50.725, 91.5))]}, fcu_w={"1": 0.35}),
    # buzzer low-side driver on GPS1 pin 9 (BUZZER-)
    dict(ref="D1", lib_id="Device:D_Schottky", fp_lib="Diode_SMD", fp="D_SOD-123", value="D_Schottky",
         x=62.0, y=56.8, rot=0, descr="Schottky flyback diode across the GPS1 buzzer output (K = +5V, A = BUZZER-)",
         pads={"1": (60.35, 56.8), "2": (63.65, 56.8)}, nets={"1": "+5V", "2": "BUZZER_N"},
         taps={"1": (60.23, 54.6), "2": (65.23, 56.8)},
         fcu={"1": [((60.35, 56.8), (60.23, 54.6))], "2": [((63.65, 56.8), (65.23, 56.8))]}, fcu_w={"1": 0.25, "2": 0.25}),
    dict(ref="Q1", lib_id="Transistor_FET:BSS138", fp_lib="Package_TO_SOT_SMD", fp="SOT-23", value="2N7002",
         x=69.0, y=56.8, rot=0, descr="2N7002 N-MOSFET low-side buzzer driver (G = BUZZER_DRV via R1, D = BUZZER-, S = GND)",
         pads={"1": (68.062, 55.85), "2": (68.062, 57.75), "3": (69.938, 56.8)},
         nets={"1": "BUZZER_GATE", "2": "GND", "3": "BUZZER_N"},
         taps={"1": (68.062, 54.3), "3": (71.8, 56.8)},
         fcu={"1": [((68.062, 55.85), (68.062, 54.3))], "3": [((69.938, 56.8), (71.8, 56.8))]}, fcu_w={"1": 0.25, "3": 0.25}),
    dict(ref="R1", lib_id="Device:R", fp_lib="Resistor_SMD", fp="R_0603_1608Metric", value="100R",
         x=75.0, y=54.6, rot=0, descr="100 ohm series gate resistor for the buzzer MOSFET",
         pads={"1": (74.175, 54.6), "2": (75.825, 54.6)}, nets={"1": "BUZZER_DRV", "2": "BUZZER_GATE"},
         taps={"1": (74.175, 53.2), "2": (77.24, 56.0)},
         fcu={"1": [((74.175, 54.6), (74.175, 53.2))], "2": [((75.825, 54.6), (77.24, 56.0))]}, fcu_w={"1": 0.25, "2": 0.25}),
    dict(ref="R2", lib_id="Device:R", fp_lib="Resistor_SMD", fp="R_0603_1608Metric", value="100k",
         x=74.8, y=58.8, rot=0, descr="100 kohm gate pull-down for the buzzer MOSFET",
         pads={"1": (73.975, 58.8), "2": (75.625, 58.8)}, nets={"1": "BUZZER_GATE", "2": "GND"},
         taps={"1": (72.55, 58.8)}, fcu={"1": [((73.975, 58.8), (72.55, 58.8))]}, fcu_w={"1": 0.25}),
    # CAN transceivers TJA1051T/3 + optional termination + decoupling (south-east, y = 149.0)
    dict(ref="U2", lib_id="Interface_CAN_LIN:TJA1051T-3", fp_lib="Package_SO", fp="SOIC-8_3.9x4.9mm_P1.27mm",
         value="TJA1051T/3", x=141.0, y=149.0, rot=0,
         descr="CAN1 transceiver TJA1051T/3 (VCC = +5V, VIO = FMU_VDD_3V3, S = GND, TXD/RXD = FMU CAN1)",
         pads={"1": (138.525, 147.095), "2": (138.525, 148.365), "3": (138.525, 149.635), "4": (138.525, 150.905),
               "5": (143.475, 150.905), "6": (143.475, 149.635), "7": (143.475, 148.365), "8": (143.475, 147.095)},
         nets={"1": "CAN1_TX", "2": "GND", "3": "+5V", "4": "CAN1_RX", "5": "FMU_VDD_3V3", "6": "CAN1_L", "7": "CAN1_H", "8": "GND"},
         taps={"1": (137.0, 147.095), "3": (136.34, 149.635), "4": (135.68, 150.905),
               "5": (146.27, 150.905), "6": (145.61, 149.635), "7": (144.95, 148.365)},
         fcu={"1": [((138.525, 147.095), (137.0, 147.095))], "3": [((138.525, 149.635), (136.34, 149.635))],
              "4": [((138.525, 150.905), (135.68, 150.905))], "5": [((143.475, 150.905), (146.27, 150.905))],
              "6": [((143.475, 149.635), (145.61, 149.635))], "7": [((143.475, 148.365), (144.95, 148.365))]},
         fcu_w={"1": 0.25, "3": 0.25, "4": 0.25, "5": 0.25, "6": 0.25, "7": 0.25}),
    dict(ref="U3", lib_id="Interface_CAN_LIN:TJA1051T-3", fp_lib="Package_SO", fp="SOIC-8_3.9x4.9mm_P1.27mm",
         value="TJA1051T/3", x=153.5, y=149.0, rot=0,
         descr="CAN2 transceiver TJA1051T/3 (VCC = +5V, VIO = FMU_VDD_3V3, S = GND, TXD/RXD = FMU CAN2)",
         pads={"1": (151.025, 147.095), "2": (151.025, 148.365), "3": (151.025, 149.635), "4": (151.025, 150.905),
               "5": (155.975, 150.905), "6": (155.975, 149.635), "7": (155.975, 148.365), "8": (155.975, 147.095)},
         nets={"1": "CAN2_TX", "2": "GND", "3": "+5V", "4": "CAN2_RX", "5": "FMU_VDD_3V3", "6": "CAN2_L", "7": "CAN2_H", "8": "GND"},
         taps={"1": (149.53, 147.095), "3": (148.87, 149.635), "4": (148.21, 150.905),
               "5": (158.82, 150.905), "6": (158.16, 149.635), "7": (157.5, 148.365)},
         fcu={"1": [((151.025, 147.095), (149.53, 147.095))], "3": [((151.025, 149.635), (148.87, 149.635))],
              "4": [((151.025, 150.905), (148.21, 150.905))], "7": [((155.975, 148.365), (157.5, 148.365))],
              "6": [((155.975, 149.635), (158.16, 149.635))], "5": [((155.975, 150.905), (158.82, 150.905))]},
         fcu_w={"1": 0.25, "3": 0.25, "4": 0.25, "5": 0.25, "6": 0.25, "7": 0.25}),
    dict(ref="R3", lib_id="Device:R", fp_lib="Resistor_SMD", fp="R_0603_1608Metric", value="120R",
         x=99.5, y=148.0, rot=0, descr="Optional 120 ohm CAN1 termination between CAN1_H and CAN1_L (fit only at a bus end)",
         pads={"1": (98.675, 148.0), "2": (100.325, 148.0)}, nets={"1": "CAN1_H", "2": "CAN1_L"},
         taps={"1": (97.8, 148.0), "2": (98.75, 146.4)},
         fcu={"1": [((98.675, 148.0), (97.8, 148.0))], "2": [((100.325, 148.0), (98.75, 146.4))]}, fcu_w={"1": 0.25, "2": 0.25}),
    dict(ref="R4", lib_id="Device:R", fp_lib="Resistor_SMD", fp="R_0603_1608Metric", value="120R",
         x=134.0, y=148.0, rot=0, descr="Optional 120 ohm CAN2 termination between CAN2_H and CAN2_L (fit only at a bus end)",
         pads={"1": (133.175, 148.0), "2": (134.825, 148.0)}, nets={"1": "CAN2_H", "2": "CAN2_L"},
         taps={"1": (133.175, 146.4), "2": (134.825, 146.4)},
         fcu={"1": [((133.175, 148.0), (133.175, 146.4))], "2": [((134.825, 148.0), (134.825, 146.4))]}, fcu_w={"1": 0.25, "2": 0.25}),
    dict(ref="C3", lib_id="Device:C", fp_lib="Capacitor_SMD", fp="C_0603_1608Metric", value="100nF",
         x=141.0, y=157.5, rot=0, descr="100 nF decoupling on U2 VCC (+5V)",
         pads={"1": (140.225, 157.5), "2": (141.775, 157.5)}, nets={"1": "+5V", "2": "GND"},
         taps={"1": (140.225, 159.3)}, fcu={"1": [((140.225, 157.5), (140.225, 159.3))]}, fcu_w={"1": 0.3}),
    dict(ref="C4", lib_id="Device:C", fp_lib="Capacitor_SMD", fp="C_0603_1608Metric", value="100nF",
         x=144.4, y=157.5, rot=0, descr="100 nF decoupling on U3 VCC (+5V)",
         pads={"1": (143.625, 157.5), "2": (145.175, 157.5)}, nets={"1": "+5V", "2": "GND"},
         taps={"1": (143.625, 159.3)}, fcu={"1": [((143.625, 157.5), (143.625, 159.3))]}, fcu_w={"1": 0.3}),
    dict(ref="C5", lib_id="Device:C", fp_lib="Capacitor_SMD", fp="C_0603_1608Metric", value="100nF",
         x=151.0, y=157.5, rot=0, descr="100 nF decoupling on U2 VIO (FMU_VDD_3V3)",
         pads={"1": (150.225, 157.5), "2": (151.775, 157.5)}, nets={"1": "FMU_VDD_3V3", "2": "GND"},
         taps={"1": (150.225, 159.3)}, fcu={"1": [((150.225, 157.5), (150.225, 159.3))]}, fcu_w={"1": 0.25}),
    dict(ref="C6", lib_id="Device:C", fp_lib="Capacitor_SMD", fp="C_0603_1608Metric", value="100nF",
         x=155.5, y=157.5, rot=0, descr="100 nF decoupling on U3 VIO (FMU_VDD_3V3)",
         pads={"1": (154.725, 157.5), "2": (156.275, 157.5)}, nets={"1": "FMU_VDD_3V3", "2": "GND"},
         taps={"1": (154.725, 159.3)}, fcu={"1": [((154.725, 157.5), (154.725, 159.3))]}, fcu_w={"1": 0.25}),
    dict(ref="J15", lib_id="Connector_Generic:Conn_01x02", fp_lib="Connector_PinHeader_2.54mm", fp=FP_DIP,
         value="SERVO_VDD", x=161.5, y=150.0, rot=0,
         descr="Servo rail supply input header: pin 1 = VDD_SERVO, pin 2 = GND (not sized for servo currents)",
         pads={"1": (161.5, 150.0), "2": (161.5, 152.54)}, nets={"1": "VDD_SERVO", "2": "GND"},
         taps={"1": (164.9, 150.0)}, fcu={"1": [((161.5, 150.0), (164.9, 150.0))]}, fcu_w={"1": 0.5}),
]
PART_BY_REF = {p["ref"]: p for p in PARTS}


# --------------------------------------------------------------------------
# PAB pin map for the breakout (pad -> net)
# --------------------------------------------------------------------------
U1_SIGNAL = {
    "BUZZER_DRV": "X1_4", "I2C3_SDA": "X1_8", "I2C3_SCL": "X1_10", "I2C2_SDA": "X1_12", "I2C2_SCL": "X1_14",
    "I2C1_SDA": "X1_16", "I2C1_SCL": "X1_18", "SAFETY_SWITCH": "X1_21", "SAFETY_LED": "X1_23",
    "TELEM1_RTS": "X1_22", "TELEM1_CTS": "X1_24", "GPS2_TX": "X1_28", "GPS2_RX": "X1_30",
    "GPS1_RX": "X1_34", "GPS1_TX": "X1_36", "PPM": "X1_39", "TELEM3_TX": "X1_40", "TELEM3_RX": "X1_42",
    "TELEM3_RTS": "X1_46", "TELEM3_CTS": "X1_48", "TELEM2_TX": "X1_52", "TELEM2_RX": "X1_54",
    "CAN2_TX": "X1_57", "CAN2_RX": "X1_59", "TELEM2_RTS": "X1_58", "TELEM2_CTS": "X1_60",
    "CAN1_TX": "X1_63", "CAN1_RX": "X1_65", "TELEM1_TX": "X1_64", "TELEM1_RX": "X1_66",
    "USART3_TX": "X1_69", "USART3_RX": "X1_71", "SWDIO": "X1_75", "SWCLK": "X1_77", "FMU_nRST": "X1_87",
    "UART4_RX": "X1_96", "UART4_TX": "X1_98",
    "FMU_CH8": "X1_1", "FMU_CH7": "X1_3", "FMU_CH6": "X1_5", "FMU_CH5": "X1_7", "FMU_CH4": "X1_11",
    "FMU_CH3": "X1_13", "FMU_CH2": "X1_15", "FMU_CH1": "X1_17",
    "NFC_GPIO": "X2_48", "PH11": "X2_50",
    "SPI_MISO": "X2_31", "SPI_MOSI": "X2_33", "SPI_SCK": "X2_35", "SPI_nRESET": "X2_39", "SPI_CS1": "X2_41",
    "SPI_CS2": "X2_43", "SPI_DRDY2": "X2_45", "SPI_DRDY1": "X2_47", "SPI_SYNC": "X2_49",
}
U1_POWER = {"+5V": ("X1_49", "X1_51", "X1_53", "X1_55"), "FMU_VDD_3V3": ("X1_84", "X1_86")}


def load_pinout(tag):
    fn = "pab_x1_pinout.csv" if tag == "X1" else "pab_x2_pinout.csv"
    rows = {}
    with (ROOT / "reference" / fn).open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows[int(row["pin"])] = (row["signal"].strip(), row["group"].strip())
    return rows


X1_PINOUT = load_pinout("X1")
X2_PINOUT = load_pinout("X2")


# --------------------------------------------------------------------------
# Lanes, columns, routing plan
# --------------------------------------------------------------------------
NORTH_LANE_ORDER = [
    "GPS1_TX", "GPS1_RX", "I2C1_SCL", "I2C1_SDA", "SAFETY_SWITCH", "SAFETY_LED", "BUZZER_N", "BUZZER_DRV",
    "BUZZER_GATE",
    "GPS2_TX", "GPS2_RX", "I2C2_SCL", "I2C2_SDA",
    "TELEM1_TX", "TELEM1_RX", "TELEM1_CTS", "TELEM1_RTS",
    "TELEM2_TX", "TELEM2_RX", "TELEM2_CTS", "TELEM2_RTS",
    "TELEM3_TX", "TELEM3_RX", "TELEM3_CTS", "TELEM3_RTS",
    "UART4_TX", "UART4_RX", "I2C3_SCL", "I2C3_SDA", "NFC_GPIO",
    "SPI_SCK", "SPI_MISO", "SPI_MOSI", "SPI_CS1", "SPI_CS2", "SPI_SYNC", "SPI_DRDY1", "SPI_DRDY2", "SPI_nRESET",
    "USART3_TX", "USART3_RX", "SWDIO", "SWCLK", "PH11", "FMU_nRST",
]
CROSS_NETS = ["SAFETY_SWITCH", "SAFETY_LED", "USART3_TX", "USART3_RX", "SWDIO", "SWCLK", "FMU_nRST"]
SOUTH_LANE_ORDER = (
    [f"FMU_CH{i}" for i in range(1, 9)]
    + ["PPM", "CAN1_TX", "CAN1_RX", "CAN2_TX", "CAN2_RX", "CAN1_H", "CAN1_L", "CAN2_H", "CAN2_L"]
    + CROSS_NETS
)
SOUTH_COLS_FIRST = True
COL_XS = [round(171.7 + 0.70 * k, 2) for k in range(7)]    # east-corridor X per CROSS_NETS
COL_FOR = dict(zip(CROSS_NETS, COL_XS))
P5_COL_X = 83.7

LANE_W = {"+5V": 1.0, "FMU_VDD_3V3": 0.4, "VDD_SERVO": 0.6}
STUB_W = {"+5V": 0.25, "FMU_VDD_3V3": 0.25, "VDD_SERVO": 0.4}
# Seven SPI nets leave the north row even though they are not on J10: their lanes run in a
# second "outer" band north of the connector row (clear of the buzzer parts, x >= 80).
OUTER_NETS = ["SPI_MISO", "SPI_MOSI", "SPI_CS1", "SPI_CS2", "SPI_SYNC", "SPI_DRDY1", "SPI_DRDY2"]
OUTER_Y0 = 57.30
OUTER_PITCH = 0.62
NORTH_P5_Y = 65.80
NORTH_3V3_Y = 66.85
NORTH_SIG_Y0 = 67.55
NORTH_SIG_PITCH = 0.64
SOUTH_P5_Y = 129.40
SOUTH_SIG_Y0 = 130.42
SOUTH_SIG_PITCH = 0.62
SOUTH_VSERVO_Y = 145.48
TAP_DTURN = 0.80
TAP_STAGGER = 0.60


def lane_width(net):
    return LANE_W.get(net, 0.2)


def stub_width(net):
    return STUB_W.get(net, 0.2)


INNER_NORTH_ORDER = [n for n in NORTH_LANE_ORDER if n not in OUTER_NETS]


def north_lane_y(net):
    if net in OUTER_NETS:
        return round(OUTER_Y0 + OUTER_PITCH * OUTER_NETS.index(net), 2)
    if net == "+5V":
        return NORTH_P5_Y
    if net == "FMU_VDD_3V3":
        return NORTH_3V3_Y
    return round(NORTH_SIG_Y0 + NORTH_SIG_PITCH * INNER_NORTH_ORDER.index(net), 2)


def south_lane_y(net):
    if net == "+5V":
        return SOUTH_P5_Y
    if net == "VDD_SERVO":
        return SOUTH_VSERVO_Y
    return round(SOUTH_SIG_Y0 + SOUTH_SIG_PITCH * SOUTH_LANE_ORDER.index(net), 2)


def build_nets():
    """net -> list of (ref, pin) nodes."""
    nets = defaultdict(list)
    for net, pad in U1_SIGNAL.items():
        nets[net].append(("U1", pad))
    for net, pads in U1_POWER.items():
        for pad in pads:
            nets[net].append(("U1", pad))
    for port in PORTS:
        for k, net in port["nets"].items():
            nets[net].append((port["ref"], str(k)))
    for part in PARTS:
        for pin, net in part["nets"].items():
            nets[net].append((part["ref"], pin))
    # PAB grounds: every X1/X2 GND pin + the four grounded module holes
    for tag, table in (("X1", X1_PINOUT), ("X2", X2_PINOUT)):
        for num, (sig, _grp) in table.items():
            if sig == "GND":
                nets["GND"].append(("U1", f"{tag}_{num}"))
    for h in ("H1", "H2", "H3", "H4"):
        nets["GND"].append(("U1", h))
    return {k: sorted(v) for k, v in nets.items()}


NETS = build_nets()


def pab_pad(pad):
    tag, n = pad.split("_")
    n = int(n)
    x = 100.2 + 0.2 * (n - 1 if n % 2 else n - 2) if tag == "X1" else 105.2 + 0.2 * (n - 1 if n % 2 else n - 2)
    if tag == "X1":
        y = 122.44 if n % 2 else 119.36
    else:
        y = 96.54 if n % 2 else 93.46
    return (round(x, 3), y)


def pab_row(pad):
    tag, n = pad.split("_")
    n = int(n)
    odd = n % 2 == 1
    if tag == "X1":
        return "X1N" if not odd else "X1S"
    return "X2N" if not odd else "X2S"


# --------------------------------------------------------------------------
# PAB fan-out: allocate tap Xs, compute F.Cu polylines
# --------------------------------------------------------------------------
# pseudo-pads: the two X1 power groups tap through one via each
PAB_PSEUDO = {
    "X1N": [(117.0, "FMU_VDD_3V3", ("X1_84", "X1_86"))],     # tie bar 116.6..117.0, fan out from pad 86
    "X1S": [(111.0, "+5V", ("X1_49", "X1_51", "X1_53", "X1_55"))],  # tie bar 109.8..111.0, fan out from pad 55
}


def _pab_fanout(pads, txs):
    """Return per-pad (D_turn, D_end) for the F.Cu fan-out of one PAB pad row.

    Traces leave the pads perpendicular to the row, then turn 45 degrees towards their tap
    X.  Within each consecutive run of traces that move in the same direction the OUTER
    trace turns first (closest to the pads) and each inner trace runs straight a little
    further before turning, so neighbouring 45-degree diagonals stay >= 0.58 mm apart
    horizontally (>= 0.2 mm clearance edge to edge).  Adjacent traces moving away from each
    other simply diverge; the allocation keeps the target order, so diagonals never cross.
    """
    n = len(pads)
    sign = []
    for i in range(n):
        d = txs[i] - pads[i][0]
        sign.append(-1 if d < -0.001 else (1 if d > 0.001 else 0))
    D_turn = [TAP_DTURN] * n
    i = 0
    while i < n:
        if sign[i] == 0:
            i += 1
            continue
        j = i
        while j + 1 < n and sign[j + 1] == sign[i]:
            j += 1
        run = list(range(i, j + 1))
        if sign[i] > 0:          # right movers: outer = rightmost
            run = run[::-1]
        D_turn[run[0]] = TAP_DTURN
        for a, b in zip(run, run[1:]):
            dx = abs(pads[b][0] - pads[a][0])
            D_turn[b] = D_turn[a] + max(0.0, TAP_STAGGER - dx)
        i = j + 1
    ends = [D_turn[k] + abs(txs[k] - pads[k][0]) for k in range(n)]
    return D_turn, ends


def _alloc_row(pads, blocks, extra, lo, hi, pitch=0.82, grid=0.02):
    n = len(pads)
    xs = []
    k = int(math.ceil((lo - 1e-9) / grid))
    while k * grid <= hi + 1e-9:
        x = round(k * grid, 3)
        if all(not (b[0] <= x <= b[1]) for b in blocks) and all(abs(x - e) >= 0.62 - 1e-9 for e in extra):
            xs.append(x)
        k += 1
    if len(xs) < n:
        return None
    cx = sum(p[0] for p in pads) / n
    ideal = [cx + pitch * (i - (n - 1) / 2.0) for i in range(n)]
    INF = 1e18
    dp = [[INF] * len(xs) for _ in range(n)]
    prev = [[-1] * len(xs) for _ in range(n)]
    for j, x in enumerate(xs):
        dp[0][j] = abs(x - ideal[0]) + 0.10 * (x - ideal[0]) ** 2
    for i in range(1, n):
        best, bj, ptr = INF, -1, 0
        for j, x in enumerate(xs):
            while ptr < len(xs) and xs[ptr] <= x - pitch + 1e-9:
                if dp[i - 1][ptr] < best:
                    best, bj = dp[i - 1][ptr], ptr
                ptr += 1
            if bj >= 0:
                dp[i][j] = best + abs(x - ideal[i]) + 0.10 * (x - ideal[i]) ** 2
                prev[i][j] = bj
    j = min(range(len(xs)), key=lambda j: dp[n - 1][j])
    if dp[n - 1][j] >= INF / 2:
        return None
    out = [None] * n
    for i in range(n - 1, -1, -1):
        out[i] = xs[j]
        j = prev[i][j]
    return out


def build_plan():
    """Compute the full routing plan.  Returns a dict; raises RuntimeError on failure."""
    # ---------------- fixed taps (connectors + parts) ---------------------
    fixed_n, fixed_s = [], []      # (x, y, name, net)
    for port in PORTS:
        for k, net in port["nets"].items():
            if net == "GND":
                continue
            t = port_tap(port, k)
            dom = "S" if (port["rot"] == 0 and port["y"] > 100) else "N"
            (fixed_n if dom == "N" else fixed_s).append((t[0], t[1], f"{port['ref']}.{k}", net))
    for part in PARTS:
        for pin, t in part["taps"].items():
            net = part["nets"][pin]
            if net == "FMU_VDD_3V3":           # long stub up to the north 3V3 lane
                fixed_n.append((t[0], t[1], f"{part['ref']}.{pin}", net))
                fixed_s.append((t[0], t[1], f"{part['ref']}.{pin}", net))
            elif t[1] < 100:
                fixed_n.append((t[0], t[1], f"{part['ref']}.{pin}", net))
            else:
                fixed_s.append((t[0], t[1], f"{part['ref']}.{pin}", net))

    def blocks(fixed, domain):
        out = []
        for x, y, name, net in fixed:
            r = 0.64 if stub_width(net) > 0.2 else 0.62
            out.append((x - r, x + r, name))
        return out

    bn = blocks(fixed_n, "N")
    bs = blocks(fixed_s, "S")
    for net, cx in COL_FOR.items():
        bn.append((cx - 0.64, cx + 0.64, "col"))
        bs.append((cx - 0.64, cx + 0.64, "col"))
    bn.append((P5_COL_X - 0.64, P5_COL_X + 0.64, "col+5V"))
    bs.append((P5_COL_X - 0.64, P5_COL_X + 0.64, "col+5V"))
    # through-hole module holes H1/H3 (y = 94.3): north stubs crossing that row stay 2.1 mm off centre
    for hx in (97.8, 122.2):
        bn.append((hx - 2.15, hx + 2.15, "H1/H3 pad"))

    rows = {"X1N": [], "X2N": [], "X2S": [], "X1S": []}
    for net, pad in U1_SIGNAL.items():
        rows[pab_row(pad)].append((pab_pad(pad)[0], net, pad))
    for row, items in PAB_PSEUDO.items():
        for px, net, pads in items:
            rows[row].append((px, net, pads))
    for row in rows:
        rows[row].sort(key=lambda r: r[0])

    def row_pads(row):
        return [(r[0], r[1]) for r in rows[row]]

    tx = {}
    # X2N (NFC_GPIO, PH11): the tap vias must stay 0.5 mm off the pads to keep the
    # fan-out clear of the 3V3 lane, so these two Xs are fixed.
    tx["X2N"] = [114.19, 115.01]
    tx["X2S"] = _alloc_row(row_pads("X2S"), bn, tx["X2N"], 100.0, 119.8)
    if tx["X2S"] is None:
        raise RuntimeError("X2S tap allocation failed")
    tx["X1N"] = _alloc_row(row_pads("X1N"), bn, tx["X2N"] + tx["X2S"], 84.3, 150.0)
    if tx["X1N"] is None:
        raise RuntimeError("X1N tap allocation failed")
    # X1S tap vias sit just south of the X1S pads; keep them >= 2.3 mm from the H2/H4 hole
    # centres (97.8 / 122.2, 125.7).  The allowed X window therefore depends on the tap row y,
    # which in turn depends on the allocation: iterate to a fixed point.
    exit_x1s = 122.44 + 0.35
    hole_r = 0.6
    for _try in range(8):
        bs2 = bs + [(hx - hole_r, hx + hole_r, "H2/H4") for hx in (97.8, 122.2)]
        tx_s = _alloc_row(row_pads("X1S"), bs2, [], 99.5, 121.9)
        if tx_s is None:
            break
        _dt, _ends = _pab_fanout(row_pads("X1S"), tx_s)
        _dvia = max(0.75, max(_ends) + 0.05)
        _tap_y = math.floor((exit_x1s + _dvia) * 20.0 + 1e-9) / 20.0
        dy = _tap_y - 125.7
        need_r = math.sqrt(max(0.0, 2.3 ** 2 - dy ** 2)) + 0.06 if dy < 2.3 else 0.0
        clear = all(abs(tx - hx) >= need_r for tx in tx_s for hx in (97.8, 122.2))
        if clear:
            tx["X1S"] = tx_s
            break
        hole_r = need_r
    if tx.get("X1S") is None:
        raise RuntimeError("X1S tap allocation failed")

    exit_edge = {"X1N": 119.36 - 0.35, "X2N": 93.46 - 0.35, "X2S": 96.54 + 0.35, "X1S": 122.44 + 0.35}
    sign = {"X1N": -1, "X2N": -1, "X2S": +1, "X1S": +1}
    fan = {}
    tap_y = {}
    for row in ("X1N", "X2N", "X2S", "X1S"):
        pads = row_pads(row)
        D_turn, ends = _pab_fanout(pads, tx[row])
        max_end = max(ends)
        d_via = max(0.75, max_end + 0.05)
        if sign[row] < 0:
            y_tap = math.ceil((exit_edge[row] - d_via) * 20.0 - 1e-9) / 20.0
        else:
            y_tap = math.floor((exit_edge[row] + d_via) * 20.0 + 1e-9) / 20.0
        tap_y[row] = round(y_tap, 3)
        fan[row] = (D_turn, ends)

    # ---------------- assemble taps per node ------------------------------
    # tap[(ref, pin)] = dict(xy=(x,y), row=key, pad_xy=(x,y) or None, fcu=[(pts, width)...])
    taps = {}
    fcu_by_net = defaultdict(list)       # net -> list of (pts_tuple, width)

    # connectors
    for port in PORTS:
        for k, net in port["nets"].items():
            if net == "GND":
                continue
            ref, pin = port["ref"], str(k)
            pad = port_pad(port, k)
            tp = port_tap(port, k)
            w = 0.35 if net == "+5V" else (0.3 if net == "FMU_VDD_3V3" else 0.25)
            taps[(ref, pin)] = dict(xy=tp, pad_xy=pad, fcu=[((pad, tp), w)])
            fcu_by_net[net].append(((pad, tp), w))

    # parts
    for part in PARTS:
        ref = part["ref"]
        if "tie" in part:
            net, pts, w = part["tie"]
            fcu_by_net[net].append((pts, w))
        for pin, net in part["nets"].items():
            if net == "GND":
                continue
            segs = []
            for pts in part["fcu"].get(pin, []):
                w = part["fcu_w"].get(pin, 0.25)
                segs.append((pts, w))
                fcu_by_net[net].append((pts, w))
            if pin in part["taps"]:
                taps[(ref, pin)] = dict(xy=part["taps"][pin], pad_xy=part["pads"][pin], fcu=segs)

    # PAB pads: fan-out polylines
    pab_taps = {}     # (ref, pin) -> (tapxy, [(pts,width)...]) ; power pseudo pads handled separately
    for row in ("X1N", "X2N", "X2S", "X1S"):
        D_turn, ends = fan[row]
        y_tap = tap_y[row]
        y_pad = {"X1N": 119.36, "X2N": 93.46, "X2S": 96.54, "X1S": 122.44}[row]
        sg = sign[row]
        pads = row_pads(row)
        for i, ((px, net), txx) in enumerate(zip(pads, tx[row])):
            dt = D_turn[i]
            # distances measured from pad centre along exit direction
            if abs(txx - px) < 0.001:
                rel = [(px, dt)]
            else:
                rel = [(px, dt), (txx, dt + abs(txx - px))]
            # extend straight to the tap row
            pts = [(px, y_pad + sg * d) for _x, d in [(px, dt * 0.0)]] if False else []
            pts = [(px, y_pad + sg * 0.0)]  # pad centre
            # first point is the pad centre; then the exit/elbow points
            pts = [(px, y_pad)]
            if abs(txx - px) < 0.001:
                pts.append((txx, y_tap))
            else:
                pts.append((px, y_pad + sg * dt))
                pts.append((txx, y_pad + sg * (dt + abs(txx - px))))
                pts.append((txx, y_tap))
            row_rec = rows[row][i]
            if isinstance(row_rec[2], tuple):
                # pseudo power pad: handled below (needs tie bar and special tap record)
                pab_taps[("pseudo", row, net)] = ((txx, y_tap), pts)
            else:
                pad_name = row_rec[2]
                pab_taps[("U1", pad_name)] = ((txx, y_tap), pts)
                taps[("U1", pad_name)] = dict(xy=(txx, y_tap), pad_xy=(px, y_pad), fcu=[(tuple(pts), 0.2)], pab_row=row)
                fcu_by_net[net].append((tuple(pts), 0.2))

    # pseudo power pads: tie bars + fan-out + taps for the real pads (used for net/parity only)
    pseudo = {}
    (tx_p, fp_p) = pab_taps[("pseudo", "X1N", "FMU_VDD_3V3")]
    pseudo["FMU_VDD_3V3"] = dict(xy=tx_p, fcu=[(tuple(fp_p), 0.2)],
                                 tie=("FMU_VDD_3V3", ((116.6, 119.36), (117.0, 119.36)), 0.2))
    fcu_by_net["FMU_VDD_3V3"].append((tuple(fp_p), 0.2))
    fcu_by_net["FMU_VDD_3V3"].append((((116.6, 119.36), (117.0, 119.36)), 0.2))
    (tx_p, fp_p) = pab_taps[("pseudo", "X1S", "+5V")]
    pseudo["+5V"] = dict(xy=tx_p, fcu=[(tuple(fp_p), 0.2)],
                         tie=("+5V", ((109.8, 122.44), (111.0, 122.44)), 0.2))
    fcu_by_net["+5V"].append((tuple(fp_p), 0.2))
    fcu_by_net["+5V"].append((((109.8, 122.44), (111.0, 122.44)), 0.2))

    # ---------------- lanes & lane membership ----------------------------
    # node -> list of (lane_domain, lane_y, lane_width) ; normally one entry
    # node -> (lane domain, lane y).  Split rules:
    #   * +5V: J12, J13, J14, U2, U3, C3, C4 are fed from the south +5V lane; the rest from the north lane.
    #   * FMU_VDD_3V3: one north lane; the south parts' taps run long In2 stubs up to it.
    #   * VDD_SERVO: south lane only.
    #   * CROSS_NETS: the X1S PAB pad joins the net's SOUTH lane, which runs to the net's east-corridor
    #     column and up to the NORTH lane that feeds the connector taps (J2 / J10).
    #   * other SOUTH_LANE_ORDER nets: everything on the south lane; all remaining nets: north lane.
    node_lane = {}
    for net, nodes in NETS.items():
        if net == "GND":
            continue
        for ref, pin in nodes:
            if ref == "U1" and (pin in U1_POWER["+5V"] or pin in U1_POWER["FMU_VDD_3V3"]):
                continue        # connected through the pseudo power tap
            is_pab = ref == "U1" and (pin.startswith("X1_") or pin.startswith("X2_"))
            if net == "+5V":
                south = ref in ("J12", "J13", "J14", "U2", "U3", "C3", "C4")
            elif net == "FMU_VDD_3V3":
                south = False
            elif net == "VDD_SERVO":
                south = True
            elif net in CROSS_NETS:
                south = is_pab and pab_row(pin) == "X1S"
            elif net in SOUTH_LANE_ORDER:
                south = True
            else:
                south = False
            node_lane[(ref, pin)] = ("S", south_lane_y(net)) if south else ("N", north_lane_y(net))
    node_lane[("pseudo", "+5V")] = ("S", south_lane_y("+5V"))
    node_lane[("pseudo", "FMU_VDD_3V3")] = ("N", north_lane_y("FMU_VDD_3V3"))

    # ---------------- stubs (In2), vias, lanes (In1), columns ------------
    stubs = []      # (net, x, y0, y1, width)
    vias = []       # (net, x, y, kind)
    lane_spans = defaultdict(lambda: [1e9, -1e9])   # (domain, net, lane_y) -> [xmin, xmax]

    def add_node(net, tp_xy, lane):
        dom, ly = lane
        vias.append((net, tp_xy[0], tp_xy[1], "tap"))
        if abs(tp_xy[1] - ly) > 1e-6:
            stubs.append((net, tp_xy[0], min(tp_xy[1], ly), max(tp_xy[1], ly), stub_width(net)))
        vias.append((net, tp_xy[0], ly, "junc"))
        sp = lane_spans[(dom, net, ly)]
        sp[0] = min(sp[0], tp_xy[0])
        sp[1] = max(sp[1], tp_xy[0])

    for net, nodes in NETS.items():
        if net == "GND":
            continue
        for ref, pin in nodes:
            if ref == "U1" and (pin in U1_POWER["+5V"] or pin in U1_POWER["FMU_VDD_3V3"]):
                continue
            if (ref, pin) not in taps:
                continue
            t = taps[(ref, pin)]
            add_node(net, t["xy"], node_lane[(ref, pin)])
    for net, ps in pseudo.items():
        add_node(net, ps["xy"], node_lane[("pseudo", net)])

    # columns
    columns = []    # (net, x, y0, y1, width)
    for net, cx in COL_FOR.items():
        ys = north_lane_y(net)
        yi = south_lane_y(net)
        columns.append((net, cx, min(ys, yi), max(ys, yi), lane_width(net)))
        vias.append((net, cx, ys, "col"))
        vias.append((net, cx, yi, "col"))
        for dom, ly in (("N", ys), ("S", yi)):
            sp = lane_spans[(dom, net, ly)]
            sp[0] = min(sp[0], cx)
            sp[1] = max(sp[1], cx)
    # +5V column joins the north and south +5V lanes
    columns.append(("+5V", P5_COL_X, NORTH_P5_Y, SOUTH_P5_Y, lane_width("+5V")))
    vias.append(("+5V", P5_COL_X, NORTH_P5_Y, "col"))
    vias.append(("+5V", P5_COL_X, SOUTH_P5_Y, "col"))
    for dom, ly in (("N", NORTH_P5_Y), ("S", SOUTH_P5_Y)):
        sp = lane_spans[(dom, "+5V", ly)]
        sp[0] = min(sp[0], P5_COL_X)
        sp[1] = max(sp[1], P5_COL_X)

    lanes = []      # (net, domain, y, x0, x1, width)
    for (dom, net, ly), (x0, x1) in lane_spans.items():
        lanes.append((net, dom, ly, round(x0, 3), round(x1, 3), lane_width(net)))

    # lanes order for the generator
    lanes.sort(key=lambda l: (0 if l[1] == "N" else 1, l[2]))

    return dict(
        taps=taps, pseudo=pseudo, fcu=fcu_by_net, stubs=stubs, vias=vias, lanes=lanes, columns=columns,
        node_lane=node_lane, pab_rows=rows, pab_tx=tx, pab_tap_y=tap_y, fixed_n=fixed_n, fixed_s=fixed_s,
    )


# --------------------------------------------------------------------------
# Validation (pure geometry)
# --------------------------------------------------------------------------
def _seg_dist(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 < 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _seg_seg_dist(a, b, c, d):
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    def on_seg(p, q, r):
        return min(p[0], r[0]) - 1e-9 <= q[0] <= max(p[0], r[0]) + 1e-9 and \
               min(p[1], r[1]) - 1e-9 <= q[1] <= max(p[1], r[1]) + 1e-9

    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    if (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0):
        return 0.0
    if abs(o1) < 1e-9 and on_seg(a, c, b):
        return 0.0
    if abs(o2) < 1e-9 and on_seg(a, d, b):
        return 0.0
    if abs(o3) < 1e-9 and on_seg(c, a, d):
        return 0.0
    if abs(o4) < 1e-9 and on_seg(c, b, d):
        return 0.0
    return min(_seg_dist(a, c, d), _seg_dist(b, c, d), _seg_dist(c, a, b), _seg_dist(d, a, b))


def pad_rects():
    """Approximate copper pad rectangles (x0, y0, x1, y1, net, name) for self-checks.

    SMD pads and PTH pads (H1-H4, J1, J15) are covered; connector MP pads are checked by
    KiCad DRC on the generated board instead.  H1-H4 are modelled as squares around the
    3.6 mm round pads (conservative).
    """
    out = []
    # U1 PAB pads
    for net, pad in U1_SIGNAL.items():
        for px, py in [pab_pad(pad)]:
            out.append((px - 0.1, py - 0.35, px + 0.1, py + 0.35, net, f"U1.{pad}"))
    for net, plist in (("+5V", ("X1_49", "X1_51", "X1_53", "X1_55")), ("FMU_VDD_3V3", ("X1_84", "X1_86"))):
        for pad in plist:
            px, py = pab_pad(pad)
            out.append((px - 0.1, py - 0.35, px + 0.1, py + 0.35, net, f"U1.{pad}"))
    for tag, table, prefix in (("X1", X1_PINOUT, "X1"), ("X2", X2_PINOUT, "X2")):
        for n, (sig, _g) in table.items():
            if sig == "GND":
                px, py = pab_pad(f"{prefix}_{n}")
                out.append((px - 0.1, py - 0.35, px + 0.1, py + 0.35, "GND", f"U1.{prefix}_{n}"))
    for hx, hy, hn in ((122.2, 94.3, "H1"), (122.2, 125.7, "H2"), (97.8, 94.3, "H3"), (97.8, 125.7, "H4")):
        out.append((hx - 1.8, hy - 1.8, hx + 1.8, hy + 1.8, "GND", f"U1.{hn}"))
    # connector signal pads
    for port in PORTS:
        for k, net in port["nets"].items():
            px, py = port_pad(port, k)
            if port["rot"] == 0:
                x0, y0, x1, y1 = px - 0.3, py - 0.85, px + 0.3, py + 0.85
            else:
                x0, y0, x1, y1 = px - 0.85, py - 0.3, px + 0.85, py + 0.3
            out.append((x0, y0, x1, y1, net, f"{port['ref']}.{k}"))
    # part pads
    for part in PARTS:
        for pin, (px, py) in part["pads"].items():
            net = part["nets"][pin]
            if part["ref"] in ("J1", "J15"):
                r = 0.85
                out.append((px - r, py - r, px + r, py + r, net, f"{part['ref']}.{pin}"))
            elif part["ref"] in ("U2", "U3"):
                out.append((px - 0.975, py - 0.3, px + 0.975, py + 0.3, net, f"{part['ref']}.{pin}"))
            elif part["ref"] == "Q1":
                if pin == "3":
                    out.append((px - 0.74, py - 0.3, px + 0.74, py + 0.3, net, f"{part['ref']}.{pin}"))
                else:
                    out.append((px - 0.74, py - 0.3, px + 0.74, py + 0.3, net, f"{part['ref']}.{pin}"))
            elif part["ref"] == "D1":
                out.append((px - 0.45, py - 0.6, px + 0.45, py + 0.6, net, f"{part['ref']}.{pin}"))
            elif part["ref"] == "C1":
                out.append((px - 0.5, py - 0.725, px + 0.5, py + 0.725, net, f"{part['ref']}.{pin}"))
            elif part["ref"].startswith("C"):
                out.append((px - 0.45, py - 0.475, px + 0.45, py + 0.475, net, f"{part['ref']}.{pin}"))
            elif part["ref"].startswith("R"):
                out.append((px - 0.4, py - 0.475, px + 0.4, py + 0.475, net, f"{part['ref']}.{pin}"))
    return out


def _pt_rect_dist(x, y, r):
    dx = max(r[0] - x, 0.0, x - r[2])
    dy = max(r[1] - y, 0.0, y - r[3])
    return math.hypot(dx, dy)


def _seg_rect_dist(a, b, r):
    # sample-free: segment vs axis-aligned rectangle distance
    if _pt_rect_dist(a[0], a[1], r) == 0.0 or _pt_rect_dist(b[0], b[1], r) == 0.0:
        return 0.0
    corners = [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
    best = min(_pt_rect_dist(a[0], a[1], r), _pt_rect_dist(b[0], b[1], r))
    for k in range(4):
        c1, c2 = corners[k], corners[(k + 1) % 4]
        best = min(best, _seg_seg_dist(a, b, c1, c2))
    if r[0] <= a[0] <= r[2] and r[0] <= b[0] <= r[2] and min(a[1], b[1]) <= r[3] and max(a[1], b[1]) >= r[1]:
        best = 0.0
    if r[1] <= a[1] <= r[3] and r[1] <= b[1] <= r[3] and min(a[0], b[0]) <= r[2] and max(a[0], b[0]) >= r[0]:
        best = 0.0
    return best


def validate_plan(plan):
    """Check routing-plan clearances.  Returns a list of human-readable problems."""
    fcu_w_by_net = {}
    problems = []
    # ---- stubs (In2 vertical) ----
    st = plan["stubs"]
    for i in range(len(st)):
        ni, xi, y0i, y1i, wi = st[i]
        for j in range(i + 1, len(st)):
            nj, xj, y0j, y1j, wj = st[j]
            if ni == nj:
                continue
            if min(y1i, y1j) - max(y0i, y0j) > 1e-6:          # y ranges overlap
                need = (wi + wj) / 2.0 + CLEARANCE
                if abs(xi - xj) < need - 1e-6:
                    problems.append(f"stub-stub {ni}@x={xi:.2f}(y{y0i:.1f}..{y1i:.1f},w{wi}) vs "
                                    f"{nj}@x={xj:.2f}(y{y0j:.1f}..{y1j:.1f},w{wj}) dx={abs(xi-xj):.3f} need {need:.3f}")
    # ---- columns are stubs too ----
    cols = [(n, x, y0, y1, w) for n, x, y0, y1, w in plan["columns"]]
    for ci, (nc, xc, y0c, y1c, wc) in enumerate(cols):
        for (ni, xi, y0i, y1i, wi) in st:
            if ni == nc:
                continue
            if min(y1c, y1i) - max(y0c, y0i) > 1e-6:
                need = (wc + wi) / 2.0 + CLEARANCE
                if abs(xc - xi) < need - 1e-6:
                    problems.append(f"column-stub {nc}@x={xc:.2f}(y{y0c:.1f}..{y1c:.1f},w{wc}) vs {ni}@x={xi:.2f} dx={abs(xc-xi):.3f} need {need:.3f}")
        for cj in range(ci + 1, len(cols)):
            nd, xd, y0d, y1d, wd = cols[cj]
            if nd == nc:
                continue
            if min(y1c, y1d) - max(y0c, y0d) > 1e-6:
                need = (wc + wd) / 2.0 + CLEARANCE
                if abs(xc - xd) < need - 1e-6:
                    problems.append(f"column-column {nc}@x={xc:.2f} vs {nd}@x={xd:.2f} dx={abs(xc-xd):.3f} need {need:.3f}")
    # ---- vias ----
    vs = plan["vias"]
    for i in range(len(vs)):
        ni, xi, yi, ki = vs[i]
        for j in range(i + 1, len(vs)):
            nj, xj, yj, kj = vs[j]
            if ni == nj:
                continue
            if math.hypot(xi - xj, yi - yj) < VIA_DIA + CLEARANCE + 0.004:
                problems.append(f"via-via {ni}({xi:.2f},{yi:.2f},{ki}) vs {nj}({xj:.2f},{yj:.2f},{kj}) d={math.hypot(xi-xj,yi-yj):.3f}")
    # via vs other-net In2 tracks (stubs + columns)
    allv = [(n, x, y0, y1, w, "stub") for n, x, y0, y1, w in st] + [(n, x, y0, y1, w, "col") for n, x, y0, y1, w in cols]
    for (nv, xv, yv, kv) in vs:
        for (nt, xt, y0, y1, w, kind) in allv:
            if nt == nv:
                continue
            if y0 - 0.05 <= yv <= y1 + 0.05 or abs(yv - y0) < 0.6 or abs(yv - y1) < 0.6:
                need = VIA_DIA / 2.0 + w / 2.0 + CLEARANCE
                if abs(xv - xt) < need - 1e-6:
                    problems.append(f"via-track {nv}({xv:.2f},{yv:.2f},{kv}) vs {nt} {kind}@x={xt:.2f} y{y0:.1f}..{y1:.1f} dx={abs(xv-xt):.3f} need {need:.3f}")
    # ---- lanes (In1): spacing, via conflicts ----
    ln = plan["lanes"]
    for i in range(len(ln)):
        ni, di, yi, x0i, x1i, wi = ln[i]
        for j in range(i + 1, len(ln)):
            nj, dj, yj, x0j, x1j, wj = ln[j]
            if max(x0i, x0j) - min(x1i, x1j) < -1e-6:
                need = (wi + wj) / 2.0 + CLEARANCE
                if abs(yi - yj) < need - 1e-6:
                    problems.append(f"lane-lane {ni}@{yi:.2f}(w{wi}) vs {nj}@{yj:.2f}(w{wj}) dy={abs(yi-yj):.3f} need {need:.3f}")
        for (nv, xv, yv, kv) in vs:
            if nv == ni:
                continue
            if x0i - 0.3 <= xv <= x1i + 0.3 and abs(yv - yi) < VIA_DIA / 2.0 + wi / 2.0 + CLEARANCE - 1e-6:
                problems.append(f"via-lane {nv}({xv:.2f},{yv:.2f},{kv}) vs lane {ni}@{yi:.2f} x{x0i:.1f}..{x1i:.1f} w{wi}")
    # ---- F.Cu polylines: different-net segment clearance ----
    fsegs = []
    for net, items in plan["fcu"].items():
        for pts, w in items:
            for a, b in zip(pts, pts[1:]):
                fsegs.append((net, a, b, w))
    for i in range(len(fsegs)):
        ni, ai, bi, wi = fsegs[i]
        for j in range(i + 1, len(fsegs)):
            nj, aj, bj, wj = fsegs[j]
            if ni == nj:
                continue
            # coarse bbox reject
            if max(ai[0], bi[0]) < min(aj[0], bj[0]) - 2 or min(ai[0], bi[0]) > max(aj[0], bj[0]) + 2:
                continue
            if max(ai[1], bi[1]) < min(aj[1], bj[1]) - 2 or min(ai[1], bi[1]) > max(aj[1], bj[1]) + 2:
                continue
            d = _seg_seg_dist(ai, bi, aj, bj)
            need = (wi + wj) / 2.0 + CLEARANCE
            if d < need - 0.005:
                problems.append(f"fcu-fcu {ni} {ai}->{bi} (w{wi}) vs {nj} {aj}->{bj} (w{wj}) d={d:.3f} need {need:.3f}")
    # ---- vias / F.Cu tracks / inner tracks vs pads of other nets ----
    pads = pad_rects()
    for (nv, xv, yv, kv) in vs:
        for r in pads:
            if r[4] == nv:
                continue
            d = _pt_rect_dist(xv, yv, r)
            if d < VIA_DIA / 2.0 + CLEARANCE - 0.005:
                problems.append(f"via-pad {nv}({xv:.2f},{yv:.2f},{kv}) vs {r[5]} rect({r[0]:.2f},{r[1]:.2f},{r[2]:.2f},{r[3]:.2f}) d={d:.3f}")
    for (ni, ai, bi, wi) in fsegs:
        for r in pads:
            if r[4] == ni:
                continue
            if max(ai[0], bi[0]) < r[0] - 1 or min(ai[0], bi[0]) > r[2] + 1:
                continue
            if max(ai[1], bi[1]) < r[1] - 1 or min(ai[1], bi[1]) > r[3] + 1:
                continue
            d = _seg_rect_dist(ai, bi, r)
            if d < wi / 2.0 + CLEARANCE - 0.005:
                problems.append(f"fcu-pad {ni} {ai}->{bi} (w{wi}) vs {r[5]} d={d:.3f}")
    # inner-layer tracks vs PTH pads (H1-H4, J1, J15): THT pads exist on every copper layer
    tht = [r for r in pads if (r[5].startswith("U1.H") or r[5].startswith("J1.") or r[5].startswith("J15."))]
    for (nt, xt, y0, y1, w, kind) in allv:
        for r in tht:
            if r[4] == nt:
                continue
            if r[2] < xt - w / 2 - 1 or r[0] > xt + w / 2 + 1:
                continue
            if r[3] < y0 - 1 or r[1] > y1 + 1:
                continue
            a, b = (xt, y0), (xt, y1)
            d = _seg_rect_dist(a, b, r)
            if d < w / 2.0 + CLEARANCE - 0.005:
                problems.append(f"in2-pad {nt} {kind}@x={xt:.2f} y{y0:.1f}..{y1:.1f} (w{w}) vs {r[5]} d={d:.3f}")
    for (ni, di, yi, x0i, x1i, wi) in ln:
        for r in tht:
            if r[4] == ni:
                continue
            if r[2] < x0i - 1 or r[0] > x1i + 1 or r[3] < yi - 1 or r[1] > yi + 1:
                continue
            a, b = (min(x0i, x1i), yi), (max(x0i, x1i), yi)
            d = _seg_rect_dist(a, b, r)
            if d < wi / 2.0 + CLEARANCE - 0.005:
                problems.append(f"lane-pad {ni}@y={yi:.2f} x{x0i:.1f}..{x1i:.1f} (w{wi}) vs {r[5]} d={d:.3f}")
    return problems


if __name__ == "__main__":
    import json
    plan = build_plan()
    print("nets:", len(NETS), "taps:", len(plan["taps"]), "stubs:", len(plan["stubs"]), "vias:", len(plan["vias"]),
          "lanes:", len(plan["lanes"]), "columns:", len(plan["columns"]), "fcu nets:", len(plan["fcu"]))
    print("PAB tap rows:", plan["pab_tap_y"])
    for row in ("X2N", "X2S", "X1N", "X1S"):
        for (px, net, pad), t in zip(plan["pab_rows"][row], plan["pab_tx"][row]):
            nm = pad if isinstance(pad, str) else "+".join(pad)
            print(f"  {row} {net:15s} {nm:12s} pad {px:7.2f} -> tap {t:7.2f} (d={t-px:+.2f})")
    prob = validate_plan(plan)
    print("PROBLEMS:", len(prob))
    for p in prob[:80]:
        print("  ", p)
