# Open questions

**Source note:** Open as of 2026-12-25. Nothing in this repo has been checked against HAWK WORKS hardware yet. Answer these from real hardware, the original team, or the recovered files — do not guess. When an answer is found, update the relevant page and add a dated note to [`provenance.md`](provenance.md).

## A. What HAWK WORKS actually has

1. **Which variant** is on HW-610 / HW-620 / HW-630 — Pixhawk 6X, 6X Pro, or 6X-RT?
2. **Which module revision** — Rev 3, Rev 4, Rev 8 or something else? (Check the label/board and, once powered, the `REV` the firmware reports.)
3. **Which baseboard** was fitted — Holybro Standard Baseboard v1, v2A or v2B, Mini Baseboard, or something custom? Which revision (e.g. PAB-BASE RC14)?
4. **Which firmware** — PX4 or ArduPilot, and which version/board target? Are parameter files or flight logs recoverable?
5. Are any of the original aircraft, modules, baseboards, carriers, carrier prototypes or parts still available to measure?
6. Did the unfinished `avionics-plate` KiCad carrier ever reach fabrication? Are there schematics, layout screenshots, BOMs or prototypes?
7. How was the carrier PCB meant to relate to the recovered mechanical **Avionics Plate** — replace it, stack on top of it, or sit under it? (See [`payload-standard`](https://github.com/viterbo-hawkworks/payload-standard) — the Avionics Plate is Part B of the Payload Standard.)

## B. What the new custom carrier should be

8. **Option A or B?** A custom PAB baseboard, or a carrier plate under a stock 6X + Holybro baseboard? (See [`carrier-design.md`](carrier-design.md#1-first-decide-what-carrier-means).)
9. **IO MCU or not?** Include the STM32F103 IO coprocessor (PX4IO firmware) for 8 MAIN PWM outputs and stock RC decoding, or build an FMU-only carrier with up to 12 FMU PWM channels and direct RC input? If FMU-only: does the chosen firmware actually support RC input on `FMU_PPM_INPUT` / USART6 and no IO MCU?
10. **Which ports are actually needed?** Serial ports (GPS1/GPS2, TELEM1–3, UART4), CAN1/CAN2/CAN3, Ethernet, external SPI, I2C, AD&IO, safety switch, buzzer, USB-C, microSD access?
11. **How many PWM outputs**, and should they use the standard `VDD_SERVO` rail (0–36 V) with 3.3 V/5 V signals?
12. **Power architecture:** one or two power modules? Stock 2.00 mm CLIK-Mate inputs or airframe-specific connectors? What are the actual 5 V loads per port (the stock 1.5 A / 1.5 A budget may not fit)?
13. **Mechanical architecture:** board outline, mounting to the airframe and/or Avionics Plate, standoff heights, connector access through the plate cut-outs (35 × 15 mm ellipse at (0, +80); 50 × 20 mm R5 slot at (0, −55)), serviceability.
14. **Fabrication target:** who builds it (JLCPCB/PCBWay/other), layer count, stack-up, impedance control capability, assembly constraints?

## C. ID, firmware and compliance work

15. **Baseboard ID:** request an EEPROM board ID from the Pixhawk SIG; who owns the request and the baseboard EEPROM contents?
16. **Firmware board definition:** what does PX4 (or ArduPilot) need to recognise a HAWK WORKS baseboard version — board config, hwtype, sensor EEPROM contents? Who maintains it?
17. Is PAB compliance / use of any Pixhawk trademark intended? DS-010 states the Pixhawk trademark may only be used for compliant products under a signed adopter agreement. A custom board can still be described factually as a "Pixhawk 6X-compatible carrier" if it meets the interface; get the wording right and do not imply certification.
18. Does the carrier need to pass any safety, airworthiness or competition rules?

## D. Verification gaps in this reference

19. **Pin-1 end and column orientation** of X1/X2 on the carrier top view is derived by mirroring DS-010/DS-012's bottom-view drawing; the X positions were checked against Holybro's official `pixhawk6x-REV8-basev2-A-rc08.stp`. Confirm pin 1 on a physical module before making a footprint.
20. **DF40 land pattern** (pad sizes, paste, keepout) has not been checked against the Hirose datasheet here; the Altium support files mentioned by DS-010 are not in the public standards repo.
21. **Standoff height / stack-up:** the DF40 mated spacing is 3.0 mm; the exact standoff height and whether washers are needed should be measured on a real module + baseboard.
22. **Exact PAB signal behaviour** for `nPOWER_IN_A/B/C`, `_nEN`, `_nOC`, `HW_VER_SENSE` drive timing and any pull-up requirements should be confirmed against the PAB-BASE RC14 schematic and, where possible, measured.
23. **Reference schematic revisions:** verify the current files on Holybro's download page (PAB-BASE RC14 at time of writing) and whether the Standard Baseboard v2 shipping today matches it.
24. **Source discrepancies** listed in [`pixhawk-6x.md`](pixhawk-6x.md#6-source-discrepancies-worth-knowing): sensor set, Ethernet PHY location, module height, operating temperature — check against the actual module.
25. **Viewer model / Holybro CAD:** the viewer uses GLBs converted from Holybro's official assembly CAD (6X REV8 module, Standard Baseboard v2A RC08, Mini Baseboard) at the custodian's accepted risk and without explicit permission, and uses the shared upstream viewer via a brand override (ADR 0003, ADR 0004; see [`rights.md`](rights.md)). The vendor CAD's loose flat tab under the v2A baseboard is excluded from the model. Remaining: send Holybro a retroactive permission request or leave as-is; if Holybro objects or Viterbo prefers, follow the removal plan (delete the three official-CAD GLBs and FC/baseboard layers, or restore a first-party model from history). Pin the reusable Pages workflow before handover, and decide licensing for the docs, generator, Payload Standard model and brand assets when the organization chooses licenses.
26. **Viewer reference integrations still to add:** (a) the **Payload Standard top plate** is described in `payload-standard` but no drawing/CAD is recovered yet — add it as a layer when available and check its height (the 6X stack reaches about 37.8 mm above the Bottom Plate top, above the reference 30 mm top-plate height); (b) **airframe frames** — link and bring in the relevant frame models for HW-610 / HW-620 / HW-630 (and other airframes) when those repos contain CAD, as additional selectable layers; (c) the **6X/baseboard placement on the Avionics Plate** is illustrative (module PCB footprint aligned with the plate's Ø6 access holes) — confirm the real mounting method, standoff heights and whether the plate's 4× Ø2.0 mm holes fit the official baseboard. The payload-standard viewer already shows the 6X + v2A baseboard for context; keep the two viewers consistent when either model changes.
