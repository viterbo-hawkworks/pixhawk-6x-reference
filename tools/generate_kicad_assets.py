#!/usr/bin/env python3
"""Generate the Pixhawk 6X KiCad footprint and symbol libraries.

Standard library only. Run from anywhere:

    python tools/generate_kicad_assets.py

Reads the machine-readable interface data in ``reference/``:

  * ``pab_module_geometry.json`` - module PCB, mounting holes, X1/X2 placement
  * ``pab_x1_pinout.csv``        - PAB X1 (100-pin) signal names
  * ``pab_x2_pinout.csv``        - PAB X2 (50-pin) signal names

and writes (all deterministic, safe to re-run):

  kicad/Pixhawk6X.pretty/Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm.kicad_mod
  kicad/Pixhawk6X.pretty/Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm.kicad_mod
  kicad/Pixhawk6X.pretty/Pixhawk6X_Carrier_Module.kicad_mod      (X1 + X2 + holes)
  kicad/Pixhawk6X.pretty/Pixhawk6X_Carrier_Module_X1.kicad_mod   (X1 + holes, no X2)
  kicad/Pixhawk6X.pretty/Pixhawk6X_MountingHole_M2_Grounded.kicad_mod
  kicad/Pixhawk6X.pretty/Pixhawk6X_MountingHole_M3_NPTH.kicad_mod
  kicad/Pixhawk6X.kicad_sym
  kicad/fp-lib-table, kicad/sym-lib-table

Orientation contract
--------------------
Every footprint is drawn in **carrier top view, carrier component side up**,
in KiCad footprint coordinates (X right, Y down on screen):

  * module microSD card slot on the LEFT (-X)
  * X2 (50-pin) on the LEFT at x = -15.0 mm, X1 (100-pin) on the RIGHT at
    x = +10.9 mm, both on the module PCB centreline
  * pin 1 of both connectors at the BOTTOM-RIGHT (+X, +Y):
    odd pins run UP the +X column, even pins run UP the -X column

``reference/pab_module_geometry.json`` is written in Y-up carrier top-view
coordinates, so its Y values are negated here.  DS-010 / DS-012 print the
mirrored module BOTTOM view; see docs/pab-interface.md.  The pin-1 end/column
is derived from that mirror and has NOT been checked on physical hardware.

Land pattern (Hirose DF40 catalog, Jan 2025, p. 10 "Recommended PCB Pattern",
DF40HC no retention tab; DF40 Series Guideline ETAD-H1015-00 s.1.2.1):

  * 0.40 mm pitch, 0.20 mm pad width (along the pitch direction)
  * pad length 0.70 mm, pad centres in two columns 3.08 mm apart (+/-1.54 mm):
    outer span 3.78 mm, inner gap 2.38 mm
  * terminal-centre span B = 19.6 mm (100-pin) / 9.6 mm (50-pin)
  * for 2.5-4.0 mm stacking the hatched mated-terminal zone spans
    Y = 0.92 mm MAX between the columns: no other signals may be patterned
    there (the footprint pads and normal copper clearance cover this zone)
  * connector body 22.6 x 2.94 mm (100-pin) / 12.6 x 2.94 mm (50-pin),
    2.9 mm high, mated board-to-board spacing 3.0 mm
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KICAD = REPO / "kicad"
PRETTY = KICAD / "Pixhawk6X.pretty"
LIB_NAME = "Pixhawk6X"
NAMESPACE = uuid.UUID("0a6c1f4e-2b8d-5e39-9c47-7c1e6b0a6a01")

# --- Hirose DF40HC(3.0)-xxDS-0.4V land pattern (mm), see module docstring -------
PITCH = 0.4
PAD_W = 0.2          # along the pitch direction (Y in carrier orientation)
PAD_L = 0.7          # across the two pad columns (X in carrier orientation)
ROW_X = 1.54         # pad column centres at x = +/- 1.54 (3.08 mm apart)
LAND_SPAN_OUTER = 3.78
LAND_SPAN_INNER = 2.38
Y_KEEP_CLEAR_MAX = 0.92
BODY_W = 2.94        # housing width (3.38 mm across the lead tips)
BODY_H = 2.9         # receptacle height above the PCB (stacking height 3.0)
COURTYARD_MARGIN = 0.5
SILK_CLEAR = 0.25

CONNECTORS = {
    "X1": {
        "pins": 100,
        "rows": 50,
        "part": "DF40HC(3.0)-100DS-0.4V(58)",
        "part_base": "DF40HC(3.0)-100DS-0.4V",
        "body_len": 22.6,
        "span_b": 19.6,
        "fp_name": "Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm",
        "center_x": 10.9,
    },
    "X2": {
        "pins": 50,
        "rows": 25,
        "part": "DF40HC(3.0)-50DS-0.4V(51)",
        "part_base": "DF40HC(3.0)-50DS-0.4V",
        "body_len": 12.6,
        "span_b": 9.6,
        "fp_name": "Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm",
        "center_x": -15.0,
    },
}

ORIENTATION_NOTE = (
    "Carrier top view (carrier component side up): pin 1 bottom-right, odd pins up the +X column, "
    "even pins up the -X column. Derived by mirroring the DS-010/DS-012 module bottom view; "
    "not yet checked on physical hardware."
)


def f(v: float) -> str:
    """Compact fixed-point number for S-expressions (no trailing zeros, no -0)."""
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def uid(key: str) -> str:
    return str(uuid.uuid5(NAMESPACE, key))


def q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


# --------------------------------------------------------------------------
# Footprint primitives (KiCad 8 .kicad_mod, version 20240108)
# --------------------------------------------------------------------------

class Footprint:
    def __init__(self, name: str, descr: str, tags: str, attr: str, ref_prefix: str = "REF**",
                 ref_at: tuple[float, float] = (0, 0), value_at: tuple[float, float] | None = None):
        self.name = name
        self.descr = descr
        self.tags = tags
        self.attr = attr
        self.ref_prefix = ref_prefix
        self.ref_at = ref_at
        self.value_at = value_at if value_at is not None else (0, 0)
        self.items: list[str] = []

    def _stroke(self, width: float, kind: str = "solid") -> str:
        return f"(stroke (width {f(width)}) (type {kind}))"

    def line(self, layer: str, x1: float, y1: float, x2: float, y2: float, width: float = 0.12,
             kind: str = "solid") -> None:
        self.items.append(
            f"(fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) {self._stroke(width, kind)} "
            f"(layer {q(layer)}) (uuid {q(uid(self.name + ':line:' + str(len(self.items))))}))"
        )

    def rect(self, layer: str, x1: float, y1: float, x2: float, y2: float, width: float = 0.05,
             fill: str = "none", kind: str = "solid") -> None:
        self.items.append(
            f"(fp_rect (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) {self._stroke(width, kind)} "
            f"(fill {fill}) (layer {q(layer)}) (uuid {q(uid(self.name + ':rect:' + str(len(self.items))))}))"
        )

    def arc(self, layer: str, x1: float, y1: float, xm: float, ym: float, x2: float, y2: float,
            width: float = 0.1) -> None:
        self.items.append(
            f"(fp_arc (start {f(x1)} {f(y1)}) (mid {f(xm)} {f(ym)}) (end {f(x2)} {f(y2)}) "
            f"{self._stroke(width)} (layer {q(layer)}) (uuid {q(uid(self.name + ':arc:' + str(len(self.items))))}))"
        )

    def circle(self, layer: str, cx: float, cy: float, r: float, width: float = 0.1,
               fill: str = "none", kind: str = "solid") -> None:
        self.items.append(
            f"(fp_circle (center {f(cx)} {f(cy)}) (end {f(cx + r)} {f(cy)}) {self._stroke(width, kind)} "
            f"(fill {fill}) (layer {q(layer)}) (uuid {q(uid(self.name + ':circle:' + str(len(self.items))))}))"
        )

    def poly(self, layer: str, pts: list[tuple[float, float]], width: float = 0.12,
             fill: str = "solid") -> None:
        body = " ".join(f"(xy {f(x)} {f(y)})" for x, y in pts)
        self.items.append(
            f"(fp_poly (pts {body}) {self._stroke(width)} (fill {fill}) (layer {q(layer)}) "
            f"(uuid {q(uid(self.name + ':poly:' + str(len(self.items))))}))"
        )

    def text(self, layer: str, text: str, x: float, y: float, size: float = 1.0, rot: float = 0.0,
             thickness: float = 0.15) -> None:
        self.items.append(
            f"(fp_text user {q(text)} (at {f(x)} {f(y)} {f(rot)}) (layer {q(layer)}) "
            f"(uuid {q(uid(self.name + ':text:' + str(len(self.items))))}) "
            f"(effects (font (size {f(size)} {f(size)}) (thickness {f(thickness)}))))"
        )

    def pad_smd(self, number: str, x: float, y: float, w: float, h: float, rratio: float = 0.25) -> None:
        self.items.append(
            f"(pad {q(number)} smd roundrect (at {f(x)} {f(y)}) (size {f(w)} {f(h)}) "
            f"(layers \"F.Cu\" \"F.Mask\" \"F.Paste\") (roundrect_rratio {f(rratio)}) "
            f"(uuid {q(uid(self.name + ':pad:' + number))}))"
        )

    def pad_pth(self, number: str, x: float, y: float, dia: float, drill: float) -> None:
        self.items.append(
            f"(pad {q(number)} thru_hole circle (at {f(x)} {f(y)}) (size {f(dia)} {f(dia)}) "
            f"(drill {f(drill)}) (layers \"*.Cu\" \"*.Mask\") "
            f"(uuid {q(uid(self.name + ':pad:' + number))}))"
        )

    def pad_npth(self, x: float, y: float, dia: float) -> None:
        self.items.append(
            f"(pad \"\" np_thru_hole circle (at {f(x)} {f(y)}) (size {f(dia)} {f(dia)}) "
            f"(drill {f(dia)}) (layers \"*.Cu\" \"*.Mask\") "
            f"(uuid {q(uid(self.name + ':npth:' + str(len(self.items))))}))"
        )

    def render(self) -> str:
        out = [
            f"(footprint {q(self.name)}",
            "\t(version 20240108)",
            "\t(generator \"pixhawk6x-reference\")",
            "\t(generator_version \"1.0\")",
            "\t(layer \"F.Cu\")",
            f"\t(descr {q(self.descr)})",
            f"\t(tags {q(self.tags)})",
        ]

        def prop(name: str, value: str, x: float, y: float, layer: str, hide: bool = False,
                 size: float = 1.0, thickness: float = 0.15) -> None:
            hide_s = "\n\t\t(hide yes)" if hide else ""
            out.append(f"\t(property {q(name)} {q(value)}\n\t\t(at {f(x)} {f(y)} 0)\n\t\t(layer {q(layer)}){hide_s}"
                       f"\n\t\t(uuid {q(uid(self.name + ':prop:' + name))})"
                       f"\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {f(size)} {f(size)})\n\t\t\t\t(thickness {f(thickness)})\n\t\t\t)\n\t\t)\n\t)")

        prop("Reference", self.ref_prefix, self.ref_at[0], self.ref_at[1], "F.SilkS")
        prop("Value", self.name, self.value_at[0], self.value_at[1], "F.Fab")
        prop("Footprint", "", 0, 0, "F.Fab", hide=True, size=1.27)
        prop("Datasheet", "", 0, 0, "F.Fab", hide=True, size=1.27)
        prop("Description", self.descr, 0, 0, "F.Fab", hide=True, size=1.27)
        out.append(f"\t(attr {self.attr})")
        out.extend("\t" + it for it in self.items)
        out.append(")")
        return "\n".join(out) + "\n"


# --------------------------------------------------------------------------
# DF40HC receptacle land pattern (standalone, carrier orientation)
# --------------------------------------------------------------------------

def df40_pad_map(tag: str) -> dict[int, tuple[float, float]]:
    """Pad number -> (x, y) in carrier-orientation footprint coordinates (Y down)."""
    c = CONNECTORS[tag]
    y_top = c["span_b"] / 2.0
    pads: dict[int, tuple[float, float]] = {}
    for k in range(c["rows"]):
        y = y_top - PITCH * k
        pads[2 * k + 1] = (+ROW_X, y)
        pads[2 * k + 2] = (-ROW_X, y)
    return pads


def make_df40_footprint(tag: str) -> Footprint:
    c = CONNECTORS[tag]
    half_len = c["body_len"] / 2.0
    half_w = BODY_W / 2.0
    pad_end = c["span_b"] / 2.0 + PAD_W / 2.0          # outer end of the pad row
    crt_x = LAND_SPAN_OUTER / 2.0 + COURTYARD_MARGIN    # 2.39
    crt_y = half_len + COURTYARD_MARGIN                 # 11.8 / 6.8
    silk_x = LAND_SPAN_OUTER / 2.0 + SILK_CLEAR         # 2.14
    silk_end = pad_end + SILK_CLEAR                     # 10.35 / 5.35

    descr = (
        f"Hirose {c['part']} {c['pins']}-pin ({2 * c['rows']}x{c['rows']}) dual-row receptacle, "
        f"0.4 mm pitch, 3.0 mm stacking height - PAB {tag} on a Pixhawk 6X carrier. "
        f"Land pattern: 0.70 x 0.20 mm pads on 0.40 mm pitch, columns at x = +/-1.54 mm "
        f"(outer span 3.78 mm, inner gap 2.38 mm, terminal span B = {f(c['span_b'])} mm); "
        f"Hirose DF40 catalog Jan 2025 recommended PCB pattern. {ORIENTATION_NOTE} "
        f"Reference footprint - verify against a physical module before fabrication."
    )
    tags = f"hirose df40 df40hc {c['part']} {c['pins']}pin receptacle PAB {tag} Pixhawk 6X carrier"
    fp = Footprint(c["fp_name"], descr, tags, "smd", ref_prefix="REF**",
                   ref_at=(0.0, -(crt_y + 1.1)), value_at=(0.0, crt_y + 1.4))

    # pads
    for num, (x, y) in df40_pad_map(tag).items():
        fp.pad_smd(str(num), x, y, PAD_L, PAD_W)

    # F.Fab: housing outline with a pin-1 chamfer at the bottom-right corner
    ch = 0.3
    dx, dy = half_w, half_len
    fab = [(-dx, -dy), (dx, -dy), (dx, dy - ch), (dx - ch, dy), (-dx, dy), (-dx, -dy)]
    for (x1, y1), (x2, y2) in zip(fab, fab[1:]):
        fp.line("F.Fab", x1, y1, x2, y2, 0.1)
    # F.Fab: terminal row hint (centre lines of the two pad columns)
    # (kept as short end ticks only, so the body stays readable)
    fp.line("F.Fab", -ROW_X, -dy + 0.35, -ROW_X, -dy + 0.9, 0.08)
    fp.line("F.Fab", ROW_X, -dy + 0.35, ROW_X, -dy + 0.9, 0.08)

    # F.SilkS: U-shaped outline beside the pad rows + pin-1 triangle at bottom-right
    fp.line("F.SilkS", -silk_x, -silk_end, -silk_x, silk_end, 0.12)
    fp.line("F.SilkS", silk_x, -silk_end, silk_x, silk_end, 0.12)
    fp.line("F.SilkS", -silk_x, -silk_end, silk_x, -silk_end, 0.12)
    tri_y0 = silk_end + 0.25
    tri_y1 = silk_end + 0.8
    fp.poly("F.SilkS", [(ROW_X, tri_y0), (ROW_X + 0.4, tri_y1), (ROW_X - 0.4, tri_y1)])

    # F.CrtYd
    fp.rect("F.CrtYd", -crt_x, -crt_y, crt_x, crt_y, 0.05)
    fp.text("F.Fab", "${REFERENCE}", 0, 0, 1.0)
    return fp


# --------------------------------------------------------------------------
# Module footprints (composite: connectors + grounded mounting holes)
# --------------------------------------------------------------------------

def hole_ids() -> list[tuple[str, float, float]]:
    """Grounded M2 hole pad names and carrier top-view (Y down) positions.

    ``reference/pab_module_geometry.json`` positions are Y-up; negate Y.
    H1 top-left, H2 top-right, H3 bottom-left, H4 bottom-right.
    """
    g = load_geometry()
    holes = g["mounting_holes"]
    hx, hy = holes["pattern_x"] / 2.0, holes["pattern_y"] / 2.0
    return [("H1", -hx, -hy), ("H2", +hx, -hy), ("H3", -hx, +hy), ("H4", +hx, +hy)]


def load_geometry() -> dict:
    return json.loads((REPO / "reference" / "pab_module_geometry.json").read_text(encoding="utf-8"))


def rounded_rect_items(fp: Footprint, layer: str, cx: float, cy: float, w: float, h: float, r: float,
                       width: float = 0.1) -> None:
    """Rounded rectangle centred on (cx, cy) using lines + quarter arcs."""
    x0, x1 = cx - w / 2.0, cx + w / 2.0
    y0, y1 = cy - h / 2.0, cy + h / 2.0
    k = r * (1.0 - math.sqrt(0.5))  # arc mid-point offset for a 90-degree arc
    fp.line(layer, x0 + r, y0, x1 - r, y0, width)
    fp.line(layer, x1, y0 + r, x1, y1 - r, width)
    fp.line(layer, x1 - r, y1, x0 + r, y1, width)
    fp.line(layer, x0, y1 - r, x0, y0 + r, width)
    fp.arc(layer, x1 - r, y0, x1 - r + k, y0 + r - k, x1, y0 + r, width)      # top-right
    fp.arc(layer, x1, y1 - r, x1 - r + k, y1 - r + k, x1 - r, y1, width)      # bottom-right
    fp.arc(layer, x0 + r, y1, x0 + r - k, y1 - r + k, x0, y1 - r, width)      # bottom-left
    fp.arc(layer, x0, y0 + r, x0 + r - k, y0 + r - k, x0 + r, y0, width)      # top-left


def make_module_footprint(tag: str) -> Footprint:
    """tag = 'X1' (X1-only variant) or 'FULL' (X1 + X2)."""
    g = load_geometry()
    full = tag == "FULL"
    name = "Pixhawk6X_Carrier_Module" if full else "Pixhawk6X_Carrier_Module_X1"
    pcb = g["module_pcb"]
    env = g["case_envelope"]
    holes = g["mounting_holes"]
    W, H, R = pcb["width"], pcb["height"], pcb["corner_radius"]
    crt_x = env["width"] / 2.0 + 0.25     # 19.65
    crt_y = env["height"] / 2.0 + 0.25    # 16.15
    x1c = CONNECTORS["X1"]
    x2c = CONNECTORS["X2"]

    if full:
        descr = (
            "Pixhawk 6X carrier module footprint, full PAB (X1 + X2), carrier top view: module PCB "
            "36.00 x 29.00 mm R2.30 outline, 4x grounded M2 holes (H1-H4: 2.0 mm plated drill, 3.6 mm "
            "GND pad, 31.40 x 24.40 mm pattern), X1 100-pin receptacle land pattern on the right "
            "(centre +10.90, 0) and X2 50-pin receptacle land pattern on the left (centre -15.00, 0); "
            "pin 1 of both connectors bottom-right (odd pins +X column). Pads X1_1..X1_100 and "
            "X2_1..X2_50 use the connector pin numbers. Origin = module PCB centre. "
            f"{ORIENTATION_NOTE} Mates at 3.0 mm board-to-board spacing; dashed Dwgs.User box = "
            f"{f(env['width'])} x {f(env['height'])} mm case envelope. Reference footprint - verify on hardware."
        )
    else:
        descr = (
            "Pixhawk 6X carrier module footprint, X1-only variant (no X2 land pattern), carrier top "
            "view: module PCB 36.00 x 29.00 mm R2.30 outline, 4x grounded M2 holes (H1-H4: 2.0 mm "
            "plated drill, 3.6 mm GND pad, 31.40 x 24.40 mm pattern), X1 100-pin receptacle land "
            "pattern on the right (centre +10.90, 0); pad names X1_1..X1_100 use the connector pin "
            "numbers; pin 1 bottom-right (odd pins +X column). Origin = module PCB centre. Use only "
            "on carriers that omit PAB X2. "
            f"{ORIENTATION_NOTE} Mates at 3.0 mm board-to-board spacing; dashed Dwgs.User box = "
            f"{f(env['width'])} x {f(env['height'])} mm case envelope. Reference footprint - verify on hardware."
        )
    tags = ("pixhawk 6x pixhawk6x PAB carrier footprint DF40 DF40HC module X1"
            + (" X2" if full else " X1-only"))
    fp = Footprint(name, descr, tags, "smd", ref_prefix="REF**",
                   ref_at=(0.0, -(crt_y + 1.9)), value_at=(0.0, crt_y + 1.9))

    # ---- connector pads ---------------------------------------------------
    for conn_tag in (("X1", "X2") if full else ("X1",)):
        cx = CONNECTORS[conn_tag]["center_x"]
        for num, (lx, ly) in df40_pad_map(conn_tag).items():
            fp.pad_smd(f"{conn_tag}_{num}", cx + lx, ly, PAD_L, PAD_W)

    # ---- grounded mounting holes -----------------------------------------
    drill, pad_dia = holes["drill"], holes["pad_diameter"]
    for name_h, hx, hy in hole_ids():
        fp.pad_pth(name_h, hx, hy, pad_dia, drill)

    # ---- F.Fab: module PCB, connectors, holes -----------------------------
    rounded_rect_items(fp, "F.Fab", 0, 0, W, H, R, 0.1)
    for conn_tag in (("X1", "X2") if full else ("X1",)):
        c = CONNECTORS[conn_tag]
        cx = c["center_x"]
        hw, hl = BODY_W / 2.0, c["body_len"] / 2.0
        ch = 0.3
        # housing outline, pin-1 corner (bottom-right) chamfered
        pts = [(cx - hw, -hl), (cx + hw, -hl), (cx + hw, hl - ch), (cx + hw - ch, hl),
               (cx - hw, hl), (cx - hw, -hl)]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            fp.line("F.Fab", x1, y1, x2, y2, 0.1)
        # pad column ticks
        fp.line("F.Fab", cx - ROW_X, -hl + 0.35, cx - ROW_X, -hl + 0.9, 0.08)
        fp.line("F.Fab", cx + ROW_X, -hl + 0.35, cx + ROW_X, -hl + 0.9, 0.08)
    for _name_h, hx, hy in hole_ids():
        fp.circle("F.Fab", hx, hy, pad_dia / 2.0, 0.1)
        fp.circle("F.Fab", hx, hy, drill / 2.0, 0.08)

    # ---- F.SilkS: pin-1 markers, connector labels, board legend ----------
    def silk_marker(conn_tag: str) -> None:
        c = CONNECTORS[conn_tag]
        cx = c["center_x"]
        pad_end = c["span_b"] / 2.0 + PAD_W / 2.0
        y0, y1 = pad_end + 0.25, pad_end + 0.85
        px = cx + ROW_X
        fp.poly("F.SilkS", [(px, y0), (px + 0.4, y1), (px - 0.4, y1)])
        fp.text("F.SilkS", "1", px + 1.25, y1 - 0.1, 0.9)

    silk_marker("X1")
    if full:
        silk_marker("X2")
    # labels sit in the free strip right of X1 and in the gap between the connectors
    x1_pad_edge = CONNECTORS["X1"]["center_x"] + ROW_X + PAD_L / 2.0  # 12.79
    fp.text("F.SilkS", "X1", (x1_pad_edge + W / 2.0) / 2.0 + 0.3, 0.0, 1.1, 90.0)
    if full:
        fp.text("F.SilkS", "X2", -11.9, 0.0, 1.1, 90.0)
        fp.text("F.SilkS", "PIXHAWK 6X", -4.3, 0.0, 1.0, 0.0)
    else:
        fp.text("F.SilkS", "PIXHAWK 6X", -2.0, 0.0, 1.0, 0.0)

    # ---- F.CrtYd: case envelope + 0.25 mm --------------------------------
    fp.rect("F.CrtYd", -crt_x, -crt_y, crt_x, crt_y, 0.05)

    # ---- Dwgs.User: max case envelope (dashed) ---------------------------
    ex, ey = env["width"] / 2.0, env["height"] / 2.0
    for (x1, y1, x2, y2) in ((-ex, -ey, ex, -ey), (ex, -ey, ex, ey), (ex, ey, -ex, ey), (-ex, ey, -ex, -ey)):
        fp.line("Dwgs.User", x1, y1, x2, y2, 0.1, "dash")

    # ---- Cmts.User: provenance / placement notes -------------------------
    fp.text("Cmts.User",
            "Pixhawk 6X carrier module (reference footprint, not hardware-validated). Origin = module PCB centre, carrier top view.",
            -crt_x, crt_y + 2.6, 1.0)
    fp.text("Cmts.User",
            "X1 right (+10.90, 0), X2 left (-15.00, 0), pin 1 bottom-right on both; module microSD slot on the left. Pads: "
            + ("X1_1..X1_100, X2_1..X2_50" if full else "X1_1..X1_100")
            + "; grounded M2 holes H1-H4.",
            -crt_x, crt_y + 3.7, 1.0)
    fp.text("Cmts.User",
            f"Board-to-board spacing 3.0 mm. Dashed Dwgs.User box = {f(env['width'])} x {f(env['height'])} mm max case envelope; "
            "F.CrtYd adds 0.25 mm. Holes: 2.0 mm drill, 3.6 mm pad, 31.40 x 24.40 mm pattern.",
            -crt_x, crt_y + 4.8, 1.0)
    return fp


def make_mounting_hole_footprint() -> Footprint:
    g = load_geometry()
    holes = g["mounting_holes"]
    drill, pad_dia = holes["drill"], holes["pad_diameter"]
    name = "Pixhawk6X_MountingHole_M2_Grounded"
    descr = (
        "Grounded M2 mounting hole for the Pixhawk 6X module: 2.0 mm plated drill, 3.6 mm pad (connect to GND); "
        "one of four on a 31.40 x 24.40 mm pattern (2.30 mm in from the 36.00 x 29.00 mm module PCB edge). "
        "Use with the standalone X1/X2 DF40 footprints placed separately, or use Pixhawk6X_Carrier_Module. "
        "Reference footprint - verify M2 screw/standoff fit on hardware."
    )
    fp = Footprint(name, descr, "pixhawk 6x mounting hole M2 grounded standoff PTH", "smd",
                   ref_prefix="REF**", ref_at=(0.0, -(pad_dia / 2.0 + 1.1)),
                   value_at=(0.0, pad_dia / 2.0 + 1.4))
    fp.pad_pth("H1", 0.0, 0.0, pad_dia, drill)
    fp.circle("F.Fab", 0, 0, pad_dia / 2.0, 0.1)
    fp.circle("F.Fab", 0, 0, drill / 2.0, 0.08)
    fp.circle("F.SilkS", 0, 0, pad_dia / 2.0 + SILK_CLEAR, 0.12)
    fp.circle("F.CrtYd", 0, 0, pad_dia / 2.0 + 0.25, 0.05)
    fp.text("F.Fab", "${REFERENCE}", 0, 0, 1.0)
    return fp


def make_mounting_hole_m3_npth_footprint() -> Footprint:
    """3.0 mm NPTH through hole used at the four cardinal points of the Avionics-Plate-shaped carrier."""
    name = "Pixhawk6X_MountingHole_M3_NPTH"
    descr = (
        "Non-plated M3 mounting hole matching the Payload Standard Avionics Plate cardinal holes: 3.0 mm NPTH "
        "through hole (AVP-M-006: four holes at (+/-100, 0) and (0, +/-100) mm on the 210 x 210 mm rounded "
        "diamond). Mechanical only, no net. Reference footprint - verify screw/standoff fit on hardware."
    )
    fp = Footprint(name, descr, "pixhawk 6x avionics plate mounting hole M3 NPTH 3.0mm", "exclude_from_pos_files exclude_from_bom",
                   ref_prefix="REF**", ref_at=(0.0, -3.0), value_at=(0.0, 3.0))
    fp.pad_npth(0.0, 0.0, 3.0)
    fp.circle("F.Fab", 0, 0, 1.5, 0.1)
    fp.circle("F.CrtYd", 0, 0, 1.75, 0.05)
    return fp


# --------------------------------------------------------------------------
# Symbols
# --------------------------------------------------------------------------

class Symbol:
    def __init__(self, name: str, ref_prefix: str, footprint: str, description: str,
                 body_half_w: float, body_half_h: float):
        self.name = name
        self.ref_prefix = ref_prefix
        self.footprint = footprint
        self.description = description
        self.body_half_w = body_half_w
        self.body_half_h = body_half_h
        self.pins: list[str] = []
        self.pin_pos: dict[str, tuple[float, float, str]] = {}

    def pin(self, number: str, name: str, side: str, x: float, y: float, length: float = 5.08) -> None:
        angle = 0 if side == "left" else 180
        self.pin_pos[number] = (x, y, side)
        self.pins.append(
            f"    (pin passive line (at {f(x)} {f(y)} {angle}) (length {f(length)})\n"
            f"      (name {q(name)} (effects (font (size 1.27 1.27))))\n"
            f"      (number {q(number)} (effects (font (size 1.27 1.27))))\n"
            f"    )"
        )

    def render(self) -> str:
        ref_y = self.body_half_h + 2.54
        val_y = -(self.body_half_h + 2.54)
        return (
            f'  (symbol {q(self.name)}\n'
            f"    (pin_names (offset 0.508))\n"
            f"    (exclude_from_sim no)\n"
            f"    (in_bom yes)\n"
            f"    (on_board yes)\n"
            f"    (property \"Reference\" {q(self.ref_prefix)} (at 0 {f(ref_y)} 0) (effects (font (size 1.27 1.27))))\n"
            f"    (property \"Value\" {q(self.name)} (at 0 {f(val_y)} 0) (effects (font (size 1.27 1.27))))\n"
            f"    (property \"Footprint\" {q(self.footprint)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n"
            f"    (property \"Datasheet\" \"\" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n"
            f"    (property \"Description\" {q(self.description)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n"
            f"    (symbol {q(self.name + '_0_1')}\n"
            f"      (rectangle (start {f(-self.body_half_w)} {f(self.body_half_h)}) (end {f(self.body_half_w)} {f(-self.body_half_h)})\n"
            f"        (stroke (width 0.254) (type default)) (fill (type background)))\n"
            f"    )\n"
            f"    (symbol {q(self.name + '_1_1')}\n"
            + "\n".join(self.pins) + "\n"
            + "    )\n"
            + "  )"
        )


def load_pinout(tag: str) -> dict[int, tuple[str, str]]:
    fn = "pab_x1_pinout.csv" if tag == "X1" else "pab_x2_pinout.csv"
    rows: dict[int, tuple[str, str]] = {}
    with (REPO / "reference" / fn).open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows[int(row["pin"])] = (row["signal"].strip(), row["group"].strip())
    return rows


def row_ys(n_rows: int, gap_rows: list[int], pitch: float = 2.54) -> list[float]:
    """Return the y of each row (top to bottom) leaving ``gap_rows`` blank rows."""
    ys: list[float] = []
    for i in range(n_rows):
        ys.append(-(i + sum(1 for g in gap_rows if i >= g)) * pitch)
    total = n_rows + len(gap_rows)
    shift = (total - 1) * pitch / 2.0
    return [y + shift for y in ys]


def build_connector_symbol(tag: str) -> Symbol:
    """Standalone PAB connector symbol (pad numbers 1..N)."""
    c = CONNECTORS[tag]
    pins = load_pinout(tag)
    n_rows = c["rows"]
    ys = row_ys(n_rows, [])
    body_half_w, pin_x = 40.64, 45.72
    body_half_h = ys[0] + 2.54
    desc = (
        f"Pixhawk Autopilot Bus {tag}, {c['pins']}-pin carrier receptacle {c['part']} (Hirose DF40HC(3.0), 0.4 mm pitch, "
        f"3.0 mm stacking height). Pin numbers 1-{c['pins']} carry the DS-010 signal names; odd pins on the left, even pins "
        f"on the right. Carrier top view: pin 1 bottom-right, odd pins up the +X column. "
        f"Pair with the carrier-orientation footprint {LIB_NAME}:{c['fp_name']} placed at module PCB centre "
        f"{'+' if c['center_x'] > 0 else ''}{f(c['center_x'])} mm in X. Reference only - verify against a physical module."
    )
    name = f"{LIB_NAME}_{tag}"
    sym = Symbol(name, "J", f"{LIB_NAME}:{c['fp_name']}", desc, body_half_w, body_half_h)
    for i, y in enumerate(ys):
        odd, even = 2 * i + 1, 2 * i + 2
        sym.pin(str(odd), pins[odd][0], "left", -pin_x, y)
        sym.pin(str(even), pins[even][0], "right", +pin_x, y)
    return sym


def build_module_symbol(tag: str) -> Symbol:
    """Composite module symbol: tag = 'FULL' (X1+X2+4 holes) or 'X1' (X1+4 holes)."""
    full = tag == "FULL"
    name = "Pixhawk6X_Carrier_Module" if full else "Pixhawk6X_Carrier_Module_X1"
    fp_name = name
    x1 = load_pinout("X1")
    x2 = load_pinout("X2") if full else {}
    rows: list[tuple[str | None, str | None]] = []
    n_x1 = CONNECTORS["X1"]["rows"]
    for i in range(n_x1):
        rows.append((str(2 * i + 1), str(2 * i + 2)))
    if full:
        rows.append((None, None))
        for i in range(CONNECTORS["X2"]["rows"]):
            rows.append((str(2 * i + 1), str(2 * i + 2)))
    rows.append((None, None))
    rows.append(("H1", "H2"))
    rows.append(("H3", "H4"))

    pitch = 2.54
    n_rows = len(rows)
    body_half_w, pin_x, pin_len = 40.64, 45.72, 5.08
    y_top = (n_rows - 1) * pitch / 2.0
    body_half_h = y_top + 2.54

    if full:
        desc = (
            "Pixhawk 6X module on a PAB carrier, full interface: PAB X1 (100-pin) and X2 (50-pin) plus the four grounded "
            "M2 mounting holes. Pin numbers X1_1..X1_100 and X2_1..X2_50 match the pad names of footprint "
            f"{LIB_NAME}:{fp_name}; H1-H4 are the grounded holes (pin name GND). Pin names are the DS-010 signal names. "
            "Odd pins on the left, even pins on the right. Carrier top view: pin 1 bottom-right, odd pins up the +X column. "
            "Reference only - verify against a physical module."
        )
    else:
        desc = (
            "Pixhawk 6X module on an X1-only PAB carrier: PAB X1 (100-pin) plus the four grounded M2 mounting holes; no X2 "
            "land pattern. Pin numbers X1_1..X1_100 match the pad names of footprint "
            f"{LIB_NAME}:{fp_name}; H1-H4 are the grounded holes (pin name GND). Pin names are the DS-010 signal names. "
            "Odd pins on the left, even pins on the right. Carrier top view: pin 1 bottom-right, odd pins up the +X column. "
            "Reference only - verify against a physical module."
        )
    sym = Symbol(name, "U", f"{LIB_NAME}:{fp_name}", desc, body_half_w, body_half_h)

    for r, (left, right) in enumerate(rows):
        y = y_top - r * pitch
        for num, side in ((left, "left"), (right, "right")):
            if num is None:
                continue
            x = -pin_x if side == "left" else +pin_x
            if num.startswith("H"):
                sym.pin(num, "GND", side, x, y, pin_len)
            else:
                n = int(num)
                signal = x1[n][0] if r < n_x1 else x2[n][0]
                prefix = "X1" if r < n_x1 else "X2"
                sym.pin(f"{prefix}_{n}", signal, side, x, y, pin_len)
    return sym


def build_mounting_hole_symbol() -> Symbol:
    desc = (
        "Grounded M2 mounting hole for the Pixhawk 6X module (one of four, 31.40 x 24.40 mm pattern). "
        f"Pair with {LIB_NAME}:Pixhawk6X_MountingHole_M2_Grounded and connect pin H1 to GND."
    )
    sym = Symbol("Pixhawk6X_MountingHole", "H", f"{LIB_NAME}:Pixhawk6X_MountingHole_M2_Grounded",
                 desc, 2.54, 2.54)
    sym.pin("H1", "GND", "right", 7.62, 0.0, 5.08)
    return sym


def symbol_library() -> str:
    symbols = [
        build_connector_symbol("X1"),
        build_connector_symbol("X2"),
        build_module_symbol("FULL"),
        build_module_symbol("X1"),
        build_mounting_hole_symbol(),
    ]
    header = ('(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor") (generator_version "8.0")\n')
    return header + "\n".join(s.render() for s in symbols) + "\n)\n"


def write_lib_tables() -> None:
    (KICAD / "fp-lib-table").write_text(
        "(fp_lib_table\n"
        "  (version 7)\n"
        f"  (lib (name \"{LIB_NAME}\")(type \"KiCad\")(uri \"${{KIPRJMOD}}/Pixhawk6X.pretty\")(options \"\")"
        "(descr \"Pixhawk 6X PAB carrier footprints (reference, not hardware-validated)\"))\n"
        ")\n", encoding="utf-8", newline="\n")
    (KICAD / "sym-lib-table").write_text(
        "(sym_lib_table\n"
        "  (version 7)\n"
        f"  (lib (name \"{LIB_NAME}\")(type \"KiCad\")(uri \"${{KIPRJMOD}}/Pixhawk6X.kicad_sym\")(options \"\")"
        "(descr \"Pixhawk 6X PAB carrier symbols (reference, not hardware-validated)\"))\n"
        ")\n", encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=None, help="output kicad/ directory (default: <repo>/kicad)")
    args = ap.parse_args()
    global KICAD, PRETTY
    if args.out is not None:
        KICAD = args.out
        PRETTY = KICAD / "Pixhawk6X.pretty"
    PRETTY.mkdir(parents=True, exist_ok=True)

    fps = [
        make_df40_footprint("X1"),
        make_df40_footprint("X2"),
        make_module_footprint("FULL"),
        make_module_footprint("X1"),
        make_mounting_hole_footprint(),
        make_mounting_hole_m3_npth_footprint(),
    ]
    for fp in fps:
        path = PRETTY / f"{fp.name}.kicad_mod"
        path.write_text(fp.render(), encoding="utf-8", newline="\n")
        print("wrote", path.relative_to(REPO) if path.is_relative_to(REPO) else path)

    sym_path = KICAD / f"{LIB_NAME}.kicad_sym"
    sym_path.write_text(symbol_library(), encoding="utf-8", newline="\n")
    print("wrote", sym_path.relative_to(REPO) if sym_path.is_relative_to(REPO) else sym_path)
    write_lib_tables()
    print("wrote", (KICAD / "fp-lib-table").relative_to(REPO) if (KICAD / "fp-lib-table").is_relative_to(REPO) else KICAD / "fp-lib-table")
    print("wrote", (KICAD / "sym-lib-table").relative_to(REPO) if (KICAD / "sym-lib-table").is_relative_to(REPO) else KICAD / "sym-lib-table")


if __name__ == "__main__":
    main()
