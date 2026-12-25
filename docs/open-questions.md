# Open questions

**Source note:** Open as of 2026-12-25. Nothing in this repo has been checked against HAWK WORKS hardware. Answer these from real hardware, the original team, or recovered files; do not guess. When an answer is found, update the relevant page and add a dated note to [`provenance.md`](provenance.md).

## A. What HAWK WORKS actually has

1. Which 6X variant is on HW-610 / HW-620 / HW-630: Pixhawk 6X, 6X Pro, or 6X-RT?
2. Which module revision: Rev 3, Rev 4, Rev 8, or something else? Check the label and the `REV` the firmware reports.
3. Which baseboard was fitted: Holybro Standard Baseboard v1, v2A, v2B, Mini, or custom? Which revision, such as PAB-BASE RC14?
4. Which firmware: PX4 or ArduPilot, version and board target? Are parameter files or flight logs recoverable?
5. Do any original aircraft, modules, baseboards, carriers, prototypes, or parts survive to measure?
6. Did the unfinished `avionics-plate` KiCad carrier reach fabrication? Are there schematics, layouts, BOMs, or prototypes?
7. Was the carrier PCB meant to replace the mechanical Avionics Plate, stack on it, or sit under it? (The Avionics Plate is Part B of the [Payload Standard](https://github.com/viterbo-hawkworks/payload-standard).)

## B. What the new custom carrier should be

8. A custom PAB baseboard, or a carrier plate under a stock 6X and Holybro baseboard? See [`carrier-design.md`](carrier-design.md#1-first-decide-what-carrier-means).
9. Include the STM32F103 IO coprocessor (PX4IO firmware) for eight MAIN PWM outputs and stock RC decoding, or build an FMU-only carrier with up to 12 FMU PWM channels and direct RC input? If FMU-only, does the chosen firmware support RC input on `FMU_PPM_INPUT` / USART6 with no IO MCU?
10. Which ports are needed: GPS1/GPS2, TELEM1–3, UART4, CAN1–3, Ethernet, external SPI, I2C, AD&IO, safety switch, buzzer, USB-C, microSD access?
11. How many PWM outputs? Standard `VDD_SERVO` rail (0–36 V) with 3.3 V / 5 V signals?
12. Power: one or two power modules? Stock 2.00 mm CLIK-Mate inputs or airframe-specific connectors? Actual 5 V load per port; the stock 1.5 A + 1.5 A budget may not fit.
13. Mechanical: board outline, mounting to airframe and/or Avionics Plate, standoff heights, connector access through the plate cut-outs (35 × 15 mm ellipse at (0, +80); 50 × 20 mm R5 slot at (0, −55)), serviceability.
14. Fabrication target: who builds it, layer count, stack-up, impedance control, assembly constraints.

## C. ID, firmware, and compliance

15. Baseboard ID: request an EEPROM board ID from the Pixhawk SIG. Who owns the request and the EEPROM contents?
16. Firmware board definition: what do PX4 or ArduPilot need to recognize a HAWK WORKS baseboard version (board config, hwtype, sensor EEPROM)? Who maintains it?
17. Is PAB compliance or Pixhawk trademark use intended? DS-010 permits the Pixhawk trademark only for compliant products under a signed adopter agreement. "Pixhawk 6X-compatible carrier" is factual if the interface matches; do not imply certification.
18. Does the carrier need to pass any safety, airworthiness, or competition rules?

## D. Verification gaps

19. Pin-1 end and column orientation of X1/X2 is derived by mirroring the DS-010 / DS-012 bottom view; X positions were checked against `pixhawk6x-REV8-basev2-A-rc08.stp`. Confirm pin 1 on a physical module. If mirrored, rotate the two DF40 footprints 180° in place in the generator; see [`kicad.md`](kicad.md).
20. DF40 land pattern comes from the Hirose DF40 catalog (Jan. 2025, p. 10) and guideline ETAD-H1015-00 §1.2.1: 0.20 × 0.70 mm pads, 0.40 mm pitch, columns at ±1.54 mm, 0.92 mm mated-terminal keep-clear for 2.5–4.0 mm stacking. Still unverified on hardware and against fabricator DFM: solder joint on 0.20 mm pads, stencil, pad finish, exact copper keepout. DS-010's Altium support files are not public.
21. Standoff height and stack-up: the DF40 mated gap is 3.0 mm. Measure the exact standoff height and whether washers are needed on a real module and baseboard. The plain carriers expose four grounded M2 holes; M2 standoffs and screws are not selected.
22. Confirm exact PAB behavior for `nPOWER_IN_A/B/C`, `_nEN`, `_nOC`, and `HW_VER_SENSE` drive timing and pull-ups against PAB-BASE RC14, and measure where possible.
23. Verify the current Holybro download revisions (PAB-BASE RC14 at the time of writing) and whether the Standard Baseboard v2 shipping today matches them.
24. Check the source discrepancies in [`pixhawk-6x.md`](pixhawk-6x.md) (sensor set, Ethernet PHY location, module height, operating temperature) against the actual module.
25. Viewer CAD risk: the GLBs are converted from Holybro CAD and used without explicit permission at the custodian's accepted risk. Send a retroactive permission request or leave as is; if Holybro objects or Viterbo prefers, follow the removal plan in [`rights.md`](rights.md). Pin the Pages workflow before handover and settle licenses for the docs, generators, Payload Standard model, and brand assets.
26. Viewer additions: (a) add the Payload Standard top plate when a drawing exists; the 6X stack currently reaches about 37.8 mm above the Bottom Plate, versus about 30 mm for the top plate. (b) Add airframe frames when the HW-61X / HW-62X / HW-63X repos contain CAD. (c) Confirm the real mounting method and standoff heights for the 6X on the Avionics Plate and whether the plate's four Ø2.0 mm holes fit the stock baseboard. Keep both viewers consistent.
27. KiCad library and carriers on hardware: nothing has been fabricated. On a first article, confirm DF40HC(3.0) receptacles mate at 3.0 mm, pin 1 alignment, M2 standoff and screw fit through `H1`–`H4`, M3 screw fit through the 3.0 mm cardinal holes, solderability of the 0.20 mm pads, whether a 3.0 mm × 210 × 210 mm PCB suits the fab, the cut-outs and outline against the real plate, and the 62 × 46 mm outlines against any mounting.
28. Avionics Plate integration: does the `avionics-plate` PCB replace the mechanical plate, stack on it, or sit under it (question 7)? Confirm the outline and cut-outs against the STEP, decide whether `avionics-plate` builds on the plate-shaped reference carrier or keeps a separate mechanical plate, and whether to keep the 3.0 mm thickness.
29. KiCad version coverage: the library and carriers were generated and checked only with KiCad 8.0.4. Re-run `tools/check_kicad.py` under KiCad 9+ when available and commit any format upgrade or generator fixes.
30. 3D models for the footprints: none assigned. The viewer uses the PCB-only `models/kicad_carriers.glb`. Decide whether to add simple first-party STEP models for KiCad's 3D preview; Holybro's STEP stays un-redistributed under the existing rights record.
31. Library license: `kicad/`, `reference/cm5_pinout.csv` and `models/kicad_carriers.glb` have no license yet. When the organization chooses licenses, decide whether downstream repos should copy or reference the library and record provenance there.
32. 6X breakout carrier hardware checks: confirm JST-GH/SH connector pin-1 locations against real mating cables/boards, X1/X2 pin-1 orientation on a physical 6X, the 4-layer stack-up and 0.2 mm track/clearance at the chosen fab, TJA1051T/3 + 120 Ω termination behaviour on a bus, and the low-side buzzer driver polarity/current. The port `+5V` pins are unfused from `VDD_5V_IN`, and `FMU_VDD_3V3` is used as a light reference rail — review both (add current-limited 5 V switches / a 3.3 V regulator) before aircraft use.
33. Breakout carrier completeness: decide with `avionics-plate` which missing blocks to add next (IO MCU for MAIN PWM and RC decoding, power-module input + power path/protection, baseboard ID EEPROM, USB, Ethernet PHY, ESD protection, SBUS inverter for RC IN, IO debug). The current board is an FMU-only breakout.
34. Stack replacement in the viewer: with the KiCad Avionics-Plate carrier selected and the stack on, the plate and 6X are shown 8 mm lower on the sleeves and the recovered Avionics Plate is hidden. Confirm the real mounting method on the plate/cardinal holes (M3 screws through `MH1–MH4` into the same standoffs?) and whether the 3.0 mm PCB really replaces the 3.0 mm aluminium/Payload Standard plate rather than stacking on it.
35. CM5 Avionics Plate: verify the socket placement (plate (∓17.0, −2.5) mm, 34 mm apart, pin 1 at the plate +Y end of the −X column), the 4× M2.5 NPTH pattern (33 × 48 mm), the module outline (40 × 55 mm) and the selected stacking height (1.5 mm vs 4.0 mm Amphenol 10164227) against a physical CM5 and the full mechanical drawing. Decide whether a CM5 carrier should use the CM4-CM5 universal carrier interface sheet (`FortneyManufacturingLLC/CM4-CM5-Universal-Carrier`) for its next revision, and which rails/interfaces (3.3 V/1.8 V, GPIO, Ethernet, USB, HDMI, PCIe, SD, camera/display, ID EEPROM, sequencing) to add. The DF40 socket footprint currently has no MP/mechanical pads.
