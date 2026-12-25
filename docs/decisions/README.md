# Decisions

Short records of why this repository is set up the way it is. Each decision is a small ADR: **Context**, **Decision**, **Consequences**. New decisions take the next number.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-create-reference-repo.md) | Create `pixhawk-6x-reference` under `viterbo-hawkworks` as a public carrier-design reference | Accepted (2026-12-25) |
| [0002](0002-viewer-and-first-party-model.md) | Add a HAWK WORKS-branded 3D viewer with first-party models; do not redistribute Holybro CAD | Superseded by 0003 (2026-12-25) |
| [0003](0003-official-cad-and-shared-viewer.md) | Use Holybro's official CAD for the viewer; use the shared upstream viewer with a brand override | Accepted (2026-12-25) |
| [0004](0004-configurable-viewer.md) | Configurable viewer: FC/baseboard options, Mini Baseboard, Payload Standard stack, ribbon-like tab excluded | Accepted (2026-12-25) |
| [0005](0005-kicad-footprints-and-reference-carriers.md) | KiCad footprints, symbols and reference plain carriers for the Pixhawk 6X | Accepted (2026-12-25) |
| [0006](0006-avionics-plate-carrier-and-viewer.md) | Avionics-Plate-shaped reference carrier; KiCad carriers in the README and 3D viewer | Accepted (2026-12-25); Avionics-Plate carrier superseded in part by 0007 |
| [0007](0007-breakout-carrier-cm5-plate-stack-replacement.md) | 6X FMU-breakout Avionics-Plate carrier, stack replacement in the viewer, CM5 Avionics Plate | Accepted (2026-12-25) |

Program-level decisions that apply to every HAWK WORKS repository (org home, public docs repos, no license yet, TBC over guesses) are in the [HAWK WORKS Handbook ADR 0001](https://github.com/viterbo-hawkworks/hawkworks-handbook/blob/main/docs/decisions/0001-organization-home-and-name.md).
