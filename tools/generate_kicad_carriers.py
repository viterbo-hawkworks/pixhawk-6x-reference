#!/usr/bin/env python3
"""Generate the four reference carrier KiCad projects (Pixhawk 6X and Raspberry Pi CM5).

Run with KiCad 8's bundled Python (needs ``pcbnew``)::

    & 'C:\\Program Files\\KiCad\\8.0\\bin\\python.exe' tools/generate_kicad_carriers.py

Writes (re-run after tools/generate_kicad_assets.py; boards are safe to regenerate - UUIDs
are rewritten deterministically, though KiCad's zone filler may jitter a few poured-zone
vertices between runs):

  kicad/carriers/pixhawk6x-plain-x1/       X1-only plain carrier (62 x 46 mm, 5 V + GND)
  kicad/carriers/pixhawk6x-plain-pab/      X1+X2 PAB plain carrier (62 x 46 mm, 5 V + GND)
  kicad/carriers/pixhawk6x-avionics-plate/ 6X FMU breakout carrier shaped as the Payload
      Standard Avionics Plate (210 x 210 mm rounded diamond, wire cut-outs, 4x M3 cardinal
      holes, 6X footprint rotated -90 deg, 3.0 mm, 4 layers): 14 JST-GH/SH ports, CAN
      transceivers, buzzer driver, 5 V / servo VDD inputs.  Layout + routing plan and its
      clearance checks live in tools/avionics_plate_breakout.py.
  kicad/carriers/cm5-avionics-plate/       planning reference: Raspberry Pi CM5 socket site
      on the same plate outline (2x 100-pin DF40 sockets, 4x M2.5 holes, +5 V + GND, 2 layers)
  kicad/CM5.kicad_sym                      CM5_Socket_A / CM5_Socket_B schematic symbols

Each project has a ``.kicad_pro``, ``.kicad_sch``, ``.kicad_pcb``, ``fp-lib-table``
(links ../../Pixhawk6X.pretty) and ``sym-lib-table`` (links ../../Pixhawk6X.kicad_sym; the
CM5 project also links ../../CM5.kicad_sym).

The two plain boards are 62 x 46 mm, 2-layer, with the Pixhawk 6X module footprint at
board-local (28.0, 23.0) mm (carrier top view: module microSD slot left, X1 right,
X2 left, pin 1 bottom-right).  Four M3 NPTH corner holes sit at (4,4), (58,4),
(4,42), (58,42).  The only electrical nets are +5V and GND:

  * +5V (VDD_5V_IN, X1 pins 49/51/53/55) is routed from a 2.54 mm header through a
    0.4 mm neck to a 1.0 mm trace (DS-010 asks for >= 1 mm on the 5 V input path)
    and decoupled by C1 = 10 uF 0805 (plus C2 = 100 nF 0603 on plain-pab);
  * GND is a full-board top + bottom ground pour tied together by the PTH holes
    (H1-H4 module holes, J1 GND pins); every X1 GND pad (and every X2 GND pad on
    plain-pab) connects to the pour.

The Avionics-Plate breakout carrier and the CM5 plate are NOT complete baseboards /
carriers: no IO MCU, Ethernet PHY, USB, power path/protection, current-limited 5 V
switches, ID EEPROM, 3.3 V regulator, ESD protection or level shifting, and no hardware
validation.  See docs/kicad.md and tools/avionics_plate_breakout.py for details.
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import math
import os
import re
import sys
import uuid
from pathlib import Path

import pcbnew

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
KICAD = ROOT / "kicad"
PRETTY = KICAD / "Pixhawk6X.pretty"
CARRIERS = KICAD / "carriers"
sys.path.insert(0, str(TOOLS))

import kicad_sexp  # noqa: E402

KICAD8_SHARE = Path(r"C:\Program Files\KiCad\8.0\share\kicad")
STD_FP = Path(os.environ.get("KICAD8_FOOTPRINT_DIR", str(KICAD8_SHARE / "footprints")))
STD_SYM = Path(os.environ.get("KICAD8_SYMBOL_DIR", str(KICAD8_SHARE / "symbols")))

LIB = "Pixhawk6X"
BOARD_W, BOARD_H = 62.0, 46.0
MODULE_X, MODULE_Y = 28.0, 23.0
M3_HOLES = [(4.0, 4.0), (58.0, 4.0), (4.0, 42.0), (58.0, 42.0)]
NAMESPACE = uuid.UUID("7d3a9c55-4a10-5b6e-8f2a-2d9c4e7b1a02")


# --------------------------------------------------------------------------
# Reference data
# --------------------------------------------------------------------------

def load_pinout(tag: str) -> dict[int, tuple[str, str]]:
    fn = "pab_x1_pinout.csv" if tag == "X1" else "pab_x2_pinout.csv"
    rows: dict[int, tuple[str, str]] = {}
    with (ROOT / "reference" / fn).open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows[int(row["pin"])] = (row["signal"].strip(), row["group"].strip())
    return rows


X1_PINOUT = load_pinout("X1")
X2_PINOUT = load_pinout("X2")
V5_PINS = [49, 51, 53, 55]  # VDD_5V_IN on X1
X1_GND = sorted(p for p, (sig, _g) in X1_PINOUT.items() if sig == "GND")
X2_GND = sorted(p for p, (sig, _g) in X2_PINOUT.items() if sig == "GND")


def uid(key: str) -> str:
    return str(uuid.uuid5(NAMESPACE, key))


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def vec(x: float, y: float):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


# --------------------------------------------------------------------------
# Schematic writer (KiCad 8 .kicad_sch)
# --------------------------------------------------------------------------

class Schematic:
    def __init__(self, project: str, root_uuid: str, paper: str, title: str, rev: str,
                 company: str, comments: list[str]):
        self.project = project
        self.root_uuid = root_uuid
        self.paper = paper
        self.title = title
        self.rev = rev
        self.company = company
        self.comments = comments
        self.libs: dict[str, list] = {}
        self.items: list[str] = []

    # ---- library symbols ------------------------------------------------
    def embed(self, node: list, lib_id: str) -> None:
        node = copy.deepcopy(node)
        node[1] = kicad_sexp.Q(lib_id)
        self.libs[lib_id] = node

    def embed_pixhawk(self, name: str) -> None:
        text = (KICAD / f"{LIB}.kicad_sym").read_text(encoding="utf-8")
        root = kicad_sexp.parse(text)
        for sym in kicad_sexp.children(root, "symbol"):
            if str(sym[1]) == name:
                self.embed(sym, f"{LIB}:{name}")
                return
        raise KeyError(f"symbol {name} not found in {LIB}.kicad_sym")

    def embed_std(self, lib: str, name: str) -> None:
        text = (STD_SYM / f"{lib}.kicad_sym").read_text(encoding="utf-8")
        root = kicad_sexp.parse(text)
        for sym in kicad_sexp.children(root, "symbol"):
            if str(sym[1]) == name:
                self.embed(sym, f"{lib}:{name}")
                return
        raise KeyError(f"symbol {name} not found in {lib}.kicad_sym")

    def pins(self, lib_id: str) -> dict[str, tuple[float, float, int]]:
        """Embedded symbol pin positions: number -> (x, y, angle) in symbol coords (Y up)."""
        out: dict[str, tuple[float, float, int]] = {}
        for sub in kicad_sexp.children(self.libs[lib_id], "symbol"):
            for pin in kicad_sexp.children(sub, "pin"):
                at = kicad_sexp.child(pin, "at")
                num = kicad_sexp.child(pin, "number")
                out[str(num[1])] = (float(at[1]), float(at[2]), int(at[3]))
        return out

    # ---- items ------------------------------------------------------------
    def symbol(self, lib_id: str, x: float, y: float, ref: str, value: str, footprint: str,
               description: str, pins: list[str], ref_at: tuple[float, float],
               val_at: tuple[float, float], hide_ref: bool = False, hide_value: bool = False,
               in_bom: bool = True, on_board: bool = True) -> None:
        def prop(name: str, val: str, at: tuple[float, float], hide: bool) -> str:
            hide_s = " hide" if hide else ""
            return (f'    (property "{name}" {q(val)} (at {at[0]:.2f} {at[1]:.2f} 0)\n'
                    f'      (effects (font (size 1.27 1.27)){hide_s})\n'
                    f'    )')
        lines = [
            f'  (symbol (lib_id {q(lib_id)}) (at {x:.2f} {y:.2f} 0) (unit 1)',
            f'    (exclude_from_sim no) (in_bom {"yes" if in_bom else "no"}) (on_board {"yes" if on_board else "no"}) (dnp no)',
            f'    (uuid {uid("sym:" + ref)})',
            prop("Reference", ref, ref_at, hide_ref),
            prop("Value", value, val_at, hide_value),
            prop("Footprint", footprint, (x, y), True),
            prop("Datasheet", "", (x, y), True),
            prop("Description", description, (x, y), True),
        ]
        for p in pins:
            lines.append(f'    (pin {q(p)} (uuid {uid("pin:" + ref + ":" + p)}))')
        lines += [
            '    (instances',
            f'      (project {q(self.project)}',
            f'        (path "/{self.root_uuid}"',
            f'          (reference {q(ref)}) (unit 1)',
            '        )',
            '      )',
            '    )',
            '  )',
        ]
        self.items.append("\n".join(lines))

    def wire(self, x1: float, y1: float, x2: float, y2: float, key: str) -> None:
        self.items.append(
            f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))\n'
            f'    (stroke (width 0) (type default)) (uuid {uid("wire:" + key)})\n'
            f'  )'
        )

    def label(self, text: str, x: float, y: float, justify: str, key: str) -> None:
        """Global net label (nets are named GND / +5V on both schematic and PCB)."""
        self.items.append(
            f'  (global_label {q(text)} (shape passive) (at {x:.2f} {y:.2f} 0) (fields_autoplaced yes)\n'
            f'    (effects (font (size 1.27 1.27)) (justify {justify} bottom))\n'
            f'    (uuid {uid("glabel:" + key)})\n'
            f'    (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x:.2f} {y:.2f} 0)\n'
            f'      (effects (font (size 1.27 1.27)) hide)\n'
            f'    )\n'
            f'  )'
        )

    def no_connect(self, x: float, y: float, key: str) -> None:
        self.items.append(f'  (no_connect (at {x:.2f} {y:.2f}) (uuid {uid("nc:" + key)}))')

    def text(self, text: str, x: float, y: float, size: float = 1.27, thickness: float = 0.18,
             bold: bool = False) -> None:
        bold_s = " bold" if bold else ""
        self.items.append(
            f'  (text {q(text)}\n'
            f'    (exclude_from_sim no) (at {x:.2f} {y:.2f} 0)\n'
            f'    (effects (font (size {size:.2f} {size:.2f}) (thickness {thickness:.2f}){bold_s}) (justify left bottom))\n'
            f'    (uuid {uid("text:" + text[:40] + f":{x:.1f}:{y:.1f}")})\n'
            f'  )'
        )

    def render(self) -> str:
        comments = "\n".join(f"    (comment {i + 1} {q(c)})" for i, c in enumerate(self.comments))
        libs = "\n".join(kicad_sexp.dump(node, 2) for node in self.libs.values())
        return (
            "(kicad_sch (version 20230819) (generator eeschema)\n"
            f"  (uuid {self.root_uuid})\n"
            f'  (paper "{self.paper}")\n'
            "  (title_block\n"
            f"    (title {q(self.title)})\n"
            f"    (rev {q(self.rev)})\n"
            f"    (company {q(self.company)})\n"
            f"{comments}\n"
            "  )\n"
            "  (lib_symbols\n"
            f"{libs}\n"
            "  )\n"
            + "\n".join(self.items)
            + "\n  (sheet_instances\n    (path \"/\" (page \"1\"))\n  )\n)\n"
        )


def add_mounting_holes(sch: Schematic, coords: list[tuple[float, float]],
                       value: str = "MountingHole_3.2mm_M3",
                       footprint: str = "MountingHole:MountingHole_3.2mm_M3",
                       description: str = "M3 non-plated mounting hole", start: int = 1) -> None:
    """Place MH<start>.. (Mechanical:MountingHole) so PCB/schematic parity is clean."""
    sch.embed_std("Mechanical", "MountingHole")
    lib_id = "Mechanical:MountingHole"
    for i, (x, y) in enumerate(coords, start=start):
        sch.symbol(lib_id, x, y, f"MH{i}", value, footprint, description,
                   [], ref_at=(x, y - 6.0), val_at=(x, y + 4.5), in_bom=False, hide_value=True)


def stub_and_label(sch: Schematic, lib_id: str, sx: float, sy: float, pin: str, net: str,
                   key: str, length: float = 5.08) -> None:
    """Draw a short wire stub out of a symbol pin and put a net label on its end."""
    px, py, angle = sch.pins(lib_id)[pin]
    x, y = sx + px, sy - py
    if angle == 0:        # left-side pin, points right into the body -> stub goes left
        dx, dy, just = -1.0, 0.0, "right"
    elif angle == 180:    # right-side pin -> stub goes right
        dx, dy, just = 1.0, 0.0, "left"
    elif angle == 270:    # top-side pin -> stub goes up
        dx, dy, just = 0.0, -1.0, "left"
    else:                 # 90: bottom-side pin -> stub goes down
        dx, dy, just = 0.0, 1.0, "left"
    ex, ey = x + dx * length, y + dy * length
    sch.wire(x, y, ex, ey, key)
    sch.label(net, ex, ey, just, key)


# --------------------------------------------------------------------------
# PCB helpers (pcbnew)
# --------------------------------------------------------------------------

def get_net(board, name: str):
    net = board.FindNet(name)
    if net is None:
        net = pcbnew.NETINFO_ITEM(board, name)
        board.Add(net)
        net = board.FindNet(name)
    return net


def add_outline(board, w: float, h: float, width: float = 0.1) -> None:
    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(vec(0, 0))
    edge.SetEnd(vec(w, h))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(mm(width))
    board.Add(edge)


def add_edge_line(board, x1: float, y1: float, x2: float, y2: float, width: float = 0.1) -> None:
    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_SEGMENT)
    edge.SetStart(vec(x1, y1))
    edge.SetEnd(vec(x2, y2))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(mm(width))
    board.Add(edge)


def add_edge_arc(board, sx: float, sy: float, mx: float, my: float, ex: float, ey: float,
                 width: float = 0.1) -> None:
    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_ARC)
    edge.SetArcGeometry(vec(sx, sy), vec(mx, my), vec(ex, ey))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(mm(width))
    board.Add(edge)


def add_edge_loop(board, pts: list[tuple[float, float]], width: float = 0.1) -> None:
    """Closed Edge.Cuts loop of straight segments through pts (a board cut-out)."""
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        add_edge_line(board, x1, y1, x2, y2, width)


def add_text(board, text: str, x: float, y: float, size: float, thickness: float = 0.15,
             layer=None, angle: float = 0.0):
    txt = pcbnew.PCB_TEXT(board)
    txt.SetText(text)
    txt.SetPosition(vec(x, y))
    txt.SetTextAngleDegrees(angle)
    txt.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    txt.SetTextThickness(mm(thickness))
    txt.SetLayer(pcbnew.F_SilkS if layer is None else layer)
    board.Add(txt)
    return txt


def add_fp(board, lib_dir: Path, name: str, lib_nick: str, ref: str, value: str, x: float, y: float,
           ref_visible: bool = True, value_visible: bool = False):
    fp = pcbnew.FootprintLoad(str(lib_dir), name)
    if fp is None:
        raise RuntimeError(f"footprint not found: {lib_dir} :: {name}")
    fp.SetReference(ref)
    fp.SetValue(value)
    board.Add(fp)
    fp.SetFPID(pcbnew.LIB_ID(lib_nick, name))
    fp.SetPosition(vec(x, y))
    fp.Reference().SetVisible(ref_visible)
    fp.Value().SetVisible(value_visible)
    return fp


def add_track(board, net, layer, pts: list[tuple[float, float]], width: float, key: str) -> None:
    for i, ((x1, y1), (x2, y2)) in enumerate(zip(pts, pts[1:])):
        tr = pcbnew.PCB_TRACK(board)
        tr.SetStart(vec(x1, y1))
        tr.SetEnd(vec(x2, y2))
        tr.SetWidth(mm(width))
        tr.SetLayer(layer)
        tr.SetNet(net)
        board.Add(tr)


def add_zone_poly(board, net, layer, pts: list[tuple[float, float]], clearance: float = 0.2,
                  min_thickness: float = 0.25) -> None:
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(net)
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in pts:
        outline.Append(mm(x), mm(y))
    zone.SetLocalClearance(mm(clearance))
    zone.SetMinThickness(mm(min_thickness))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    zone.SetAssignedPriority(0)
    board.Add(zone)


def add_zone(board, net, layer, x0: float, y0: float, x1: float, y1: float, clearance: float = 0.2,
             min_thickness: float = 0.25) -> None:
    add_zone_poly(board, net, layer, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], clearance, min_thickness)


def set_title_block(board, title: str, rev: str, company: str, comments: list[str]) -> None:
    tb = board.GetTitleBlock()
    tb.SetTitle(title)
    tb.SetRevision(rev)
    tb.SetCompany(company)
    for i, c in enumerate(comments):
        tb.SetComment(i + 1, c)


def gnd_pour(board, net) -> None:
    """Full-board GND pour on both layers (inset 0.5 mm from the board edge)."""
    add_zone(board, net, pcbnew.F_Cu, 0.5, 0.5, BOARD_W - 0.5, BOARD_H - 0.5)
    add_zone(board, net, pcbnew.B_Cu, 0.5, 0.5, BOARD_W - 0.5, BOARD_H - 0.5)


def route_5v(board, net5, x1_5v: list[tuple[float, float]], header_xy: tuple[float, float],
             extra_5v: list[tuple[float, float]]) -> None:
    """Route VDD_5V_IN (X1 49/51/53/55) to the header +5V pin and the cap pads.

    x1_5v: ordered pad centres of X1 pins 55, 53, 51, 49 (bottom to top, y ascending).
    """
    (x55, y55), (x53, y53), (x51, y51), (x49, y49) = x1_5v
    xcol = x55
    # 0.2 mm tie bar along the X1 odd column through pins 49..55
    add_track(board, net5, pcbnew.F_Cu, [(xcol, y55), (xcol, y49)], 0.2, "tie")
    # 0.4 mm neck from pin 51 out to the right, then a 1.0 mm power trace
    neck_end = xcol + 1.96          # 42.40
    bus_x = 48.80
    add_track(board, net5, pcbnew.F_Cu, [(x51, y51), (neck_end, y51)], 0.4, "neck")
    add_track(board, net5, pcbnew.F_Cu, [(neck_end, y51), (bus_x, y51)], 1.0, "bus")
    add_track(board, net5, pcbnew.F_Cu, [(bus_x, y51), (bus_x, header_xy[1])], 1.0, "riser")
    add_track(board, net5, pcbnew.F_Cu, [(bus_x, header_xy[1]), header_xy], 1.0, "header")
    # 0.5 mm branches to the capacitor +5V pads
    for i, (cx, cy) in enumerate(extra_5v):
        add_track(board, net5, pcbnew.F_Cu, [(bus_x, y51), (bus_x, cy), (cx, cy)], 0.5, f"cap{i}")


# --------------------------------------------------------------------------
# Common schematic notes / title block texts
# --------------------------------------------------------------------------

COMPANY = "Viterbo University HAWK WORKS"
REV = "0.1-reference"


def schematic_netlist(sch_path: Path) -> dict[tuple[str, str], str]:
    """Export the schematic netlist with kicad-cli and return (ref, pin) -> net name.

    The PCB generator assigns pad nets from this map, so the board is guaranteed to
    match the schematic (including the single-pin ``unconnected-(...)`` nets KiCad
    creates for no-connect pins).
    """
    import subprocess
    import tempfile
    cli = Path(sys.executable).parent / "kicad-cli.exe"
    with tempfile.TemporaryDirectory(prefix="p6x-net-") as td:
        out = Path(td) / "net.kicad_sexpr"
        subprocess.run([str(cli), "sch", "export", "netlist", "--format", "kicadsexpr",
                        "--output", str(out), str(sch_path)], check=True, capture_output=True, text=True)
        root = kicad_sexp.parse(out.read_text(encoding="utf-8"))
    mapping: dict[tuple[str, str], str] = {}
    nets = kicad_sexp.child(root, "nets")
    for net in kicad_sexp.children(nets, "net"):
        name = str(kicad_sexp.child(net, "name")[1])
        for node in kicad_sexp.children(net, "node"):
            ref = str(kicad_sexp.child(node, "ref")[1])
            pin = str(kicad_sexp.child(node, "pin")[1])
            mapping[(ref, pin)] = name
    return mapping


def assign_pad_nets(board, netlist: dict[tuple[str, str], str], footprints: list) -> None:
    """Set every footprint pad's net from the schematic netlist (ref, pad number)."""
    for fp in footprints:
        ref = fp.GetReference()
        for p in fp.Pads():
            key = (ref, str(p.GetNumber()))
            if key in netlist:
                p.SetNet(get_net(board, netlist[key]))
            elif str(p.GetNumber()) in ("", "MP"):
                pass          # NPTH holes and connector mechanical (MP) pads stay netless
            else:
                raise RuntimeError(f"netlist has no net for {ref} pad {p.GetNumber()}")


def finalize_board(out: Path, project: str, board, paper: str | None = None) -> None:
    """Save, reload with the project file present, refill zones and save again.

    The first save writes the .kicad_pcb; reloading it after .kicad_pro exists makes
    the zone filler honour the project DRC constraints (hole clearance around the
    NPTH mounting holes), so the committed board is DRC-clean without refilling.
    ``paper`` optionally overrides the sheet size text (pcbnew's Python bindings do
    not expose PAGE_INFO, so the large Avionics-Plate board uses "A3").
    """
    pcb_path = out / f"{project}.kicad_pcb"
    pcbnew.SaveBoard(str(pcb_path), board)
    b2 = pcbnew.LoadBoard(str(pcb_path))
    pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
    pcbnew.SaveBoard(str(pcb_path), b2)
    # pcbnew assigns random KIIDs to tracks, zones, texts and footprint instances on
    # every run; rewrite them in file order to deterministic UUIDs so regenerating
    # produces minimal diffs (zone-fill vertices can still jitter by a few microns).
    counter = iter(range(1, 100000))
    text = pcb_path.read_text(encoding="utf-8")
    text = re.sub(r'\(uuid "[0-9a-fA-F-]{36}"\)',
                  lambda _m: f'(uuid "{uid(f"board:{project}:{next(counter)}")}")', text)
    if paper:
        text = text.replace('(paper "A4")', f'(paper "{paper}")', 1)
    pcb_path.write_text(text, encoding="utf-8", newline="\n")


def write_project_files(project_dir: Path, project: str, title: str, description: str,
                        extra_sym_libs: list[tuple[str, str, str]] | None = None) -> None:
    project_dir.mkdir(parents=True, exist_ok=True)
    pro = {
        "board": {
            "design_settings": {
                "defaults": {},
                "rules": {
                    "max_error": 0.005,
                    "min_clearance": 0.0,
                    "min_connection": 0.0,
                    "min_copper_edge_clearance": 0.0,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_resolved_spokes": 2,
                    "min_silk_clearance": 0.0,
                    "min_text_height": 0.6,
                    "min_text_thickness": 0.08,
                    "min_through_hole_diameter": 0.2,
                    "min_track_width": 0.0,
                    "min_via_annular_width": 0.1,
                    "min_via_diameter": 0.5,
                    "use_height_for_length_calcs": True,
                },
            },
            "layer_pairs": [],
            "layer_presets": [],
            "viewports": [],
        },
        "boards": [],
        "cvpcb": {"equivalence_files": []},
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": f"{project}.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [{
                "bus_width": 12,
                "clearance": 0.2,
                "diff_pair_gap": 0.25,
                "diff_pair_via_gap": 0.25,
                "diff_pair_width": 0.2,
                "line_style": 0,
                "microvia_diameter": 0.3,
                "microvia_drill": 0.1,
                "name": "Default",
                "pcb_color": "rgba(0, 0, 0, 0.000)",
                "schematic_color": "rgba(0, 0, 0, 0.000)",
                "track_width": 0.2,
                "via_diameter": 0.6,
                "via_drill": 0.3,
                "wire_width": 6,
            }],
            "meta": {"version": 3},
            "net_colors": None,
            "netclass_assignments": None,
            "netclass_patterns": [],
        },
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [],
        "text_variables": {},
    }
    (project_dir / f"{project}.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8", newline="\n")
    (project_dir / "fp-lib-table").write_text(
        "(fp_lib_table\n  (version 7)\n"
        f"  (lib (name \"{LIB}\")(type \"KiCad\")(uri \"${{KIPRJMOD}}/../../Pixhawk6X.pretty\")(options \"\")"
        "(descr \"Pixhawk 6X PAB carrier footprints (reference, not hardware-validated)\"))\n)\n",
        encoding="utf-8", newline="\n")
    sym_libs = (f"  (lib (name \"{LIB}\")(type \"KiCad\")(uri \"${{KIPRJMOD}}/../../Pixhawk6X.kicad_sym\")(options \"\")"
                "(descr \"Pixhawk 6X PAB carrier symbols (reference, not hardware-validated)\"))\n")
    for nick, uri, descr in (extra_sym_libs or []):
        sym_libs += f"  (lib (name \"{nick}\")(type \"KiCad\")(uri \"{uri}\")(options \"\")(descr \"{descr}\"))\n"
    (project_dir / "sym-lib-table").write_text(
        "(sym_lib_table\n  (version 7)\n" + sym_libs + ")\n", encoding="utf-8", newline="\n")
    (project_dir / "README.md").write_text(description, encoding="utf-8", newline="\n")


def make_schematic(project: str, paper: str, title: str, subtitle_lines: list[str], notes: list[str],
                   root_uuid: str, comments: list[str]) -> Schematic:
    sch = Schematic(project, root_uuid, paper, title, REV, COMPANY, comments)
    sch.text(title.upper(), 20.0, 20.0, 2.5, 0.35, bold=True)
    y = 27.0
    for line in subtitle_lines:
        sch.text(line, 20.0, y, 1.3, 0.18)
        y += 3.9
    y += 2.0
    for line in notes:
        sch.text(line, 20.0, y, 1.2, 0.15)
        y += 3.6
    return sch


# --------------------------------------------------------------------------
# Carrier 1: pixhawk6x-plain-x1
# --------------------------------------------------------------------------

def build_plain_x1() -> None:
    project = "pixhawk6x-plain-x1"
    out = CARRIERS / project
    root_uuid = "b1a0c3d4-1111-4a1b-9c01-000000000001"

    # ---------------- schematic ----------------
    sch = make_schematic(
        project, "A4", "Pixhawk 6X X1-only plain carrier (reference)",
        [
            "Minimum power carrier using PAB X1 only. U1 = Pixhawk6X_Carrier_Module_X1: module PCB outline,",
            "4x grounded M2 holes (H1-H4) and the X1 100-pin Hirose DF40HC(3.0)-100DS-0.4V land pattern.",
        ],
        [
            "J1 pin 1 = +5V -> VDD_5V_IN (X1 pins 49, 51, 53, 55); J1 pin 2 = GND.",
            "5 V input: 4.9-5.5 V nominal, 6 V absolute maximum. No power path, protection, ID EEPROM, USB or IO MCU.",
            "C1 = 10 uF 0805 bulk capacitor on +5V (optional, fit close to X1 pins 49-55).",
            "All other X1 pins are marked no-connect here and left as bare pads on the PCB.",
            "Footprints are carrier top view: X1 right, pin 1 bottom-right, odd pins up the +X column (microSD left).",
            "Reference only - NOT a complete PAB baseboard. Verify pin-1 orientation and fit on a physical 6X first.",
        ],
        root_uuid,
        [
            "Reference plain carrier: X1 + 4 grounded M2 holes + 5 V input",
            "Not a complete PAB baseboard; not hardware-validated",
        ],
    )
    sch.embed_pixhawk("Pixhawk6X_Carrier_Module_X1")
    sch.embed_std("Device", "C")
    sch.embed_std("Connector_Generic", "Conn_01x02")

    # symbol origins sit on the 1.27 mm schematic connection grid
    ux, uy = 175.26, 100.33
    u1_lib = f"{LIB}:Pixhawk6X_Carrier_Module_X1"
    u1_pins = sch.pins(u1_lib)
    conn5 = {f"X1_{p}" for p in V5_PINS}
    gnd = {f"X1_{p}" for p in X1_GND} | {"H1", "H2", "H3", "H4"}
    for pnum, (px, py, angle) in sorted(u1_pins.items(), key=lambda kv: (kv[1][1], kv[1][0]), reverse=True):
        x, y = ux + px, uy - py
        if pnum in conn5:
            ex = x + (-5.08 if angle == 0 else 5.08)
            sch.wire(x, y, ex, y, f"u1-{pnum}")
            sch.label("+5V", ex, y, "right" if angle == 0 else "left", f"u1-{pnum}")
        elif pnum in gnd:
            ex = x + (-5.08 if angle == 0 else 5.08)
            sch.wire(x, y, ex, y, f"u1-{pnum}")
            sch.label("GND", ex, y, "right" if angle == 0 else "left", f"u1-{pnum}")
        else:
            sch.no_connect(x, y, f"u1-{pnum}")
    all_pins = [f"X1_{n}" for n in range(1, 101)] + ["H1", "H2", "H3", "H4"]
    sch.symbol(u1_lib, ux, uy, "U1", "Pixhawk6X_Carrier_Module_X1",
               f"{LIB}:Pixhawk6X_Carrier_Module_X1",
               "Pixhawk 6X module on an X1-only PAB carrier footprint (module PCB, 4 grounded M2 holes, X1)",
               all_pins, ref_at=(ux, uy - 72.0), val_at=(ux - 26.0, uy + 70.3))

    # J1 1x02 2.54 mm power header
    jx, jy = 62.23, 100.33
    j_lib = "Connector_Generic:Conn_01x02"
    stub_and_label(sch, j_lib, jx, jy, "1", "+5V", "j1-1")
    stub_and_label(sch, j_lib, jx, jy, "2", "GND", "j1-2")
    sch.symbol(j_lib, jx, jy, "J1", "5V_IN",
               "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
               "5 V power input header: pin 1 = +5V, pin 2 = GND", ["1", "2"],
               ref_at=(jx - 1.0, jy - 5.0), val_at=(jx - 1.0, jy + 5.0))

    # C1 10 uF 0805
    cx, cy = 69.85, 132.08
    c_lib = "Device:C"
    stub_and_label(sch, c_lib, cx, cy, "1", "+5V", "c1-1")
    stub_and_label(sch, c_lib, cx, cy, "2", "GND", "c1-2")
    sch.symbol(c_lib, cx, cy, "C1", "10uF", "Capacitor_SMD:C_0805_2012Metric",
               "10 uF 0805 bulk capacitor on +5V", ["1", "2"],
               ref_at=(cx + 2.6, cy - 2.5), val_at=(cx + 2.6, cy + 2.5))
    sch.text("J1: 1 = +5V, 2 = GND", 48.0, 110.0, 1.1, 0.15)
    sch.text("C1 10uF 0805", 78.0, 132.5, 1.1, 0.15)
    sch.text("MH1-MH4: M3 corner mounting holes (non-plated, not in BOM; on PCB only as mechanical holes)", 36.0, 175.0, 1.05, 0.15)
    add_mounting_holes(sch, [(40.0, 162.0), (60.0, 162.0), (80.0, 162.0), (100.0, 162.0)])

    out.mkdir(parents=True, exist_ok=True)
    sch_path = out / f"{project}.kicad_sch"
    sch_path.write_text(sch.render(), encoding="utf-8", newline="\n")
    netlist = schematic_netlist(sch_path)

    # ---------------- PCB ----------------
    board = pcbnew.NewBoard(str(out / f"{project}.kicad_pcb"))
    board.SetCopperLayerCount(2)
    add_outline(board, BOARD_W, BOARD_H)
    set_title_block(board, "Pixhawk 6X X1-only plain carrier (reference)", REV, COMPANY,
                    ["Reference only - not a complete PAB baseboard", "5V in on J1: 1=+5V, 2=GND; 6V max"])

    u1 = add_fp(board, PRETTY, "Pixhawk6X_Carrier_Module_X1", LIB, "U1",
                "Pixhawk6X_Carrier_Module_X1", MODULE_X, MODULE_Y)
    j1 = add_fp(board, STD_FP / "Connector_PinHeader_2.54mm.pretty", "PinHeader_1x02_P2.54mm_Vertical",
                "Connector_PinHeader_2.54mm", "J1", "5V_IN", 54.0, 21.0)
    c1 = add_fp(board, STD_FP / "Capacitor_SMD.pretty", "C_0805_2012Metric", "Capacitor_SMD",
                "C1", "10uF", 50.5, 30.0)
    for i, (hx, hy) in enumerate(M3_HOLES, start=1):
        add_fp(board, STD_FP / "MountingHole.pretty", "MountingHole_3.2mm_M3", "MountingHole",
               f"MH{i}", "MountingHole_3.2mm_M3", hx, hy, ref_visible=False)

    assign_pad_nets(board, netlist, [u1, j1, c1])
    gnd_net = board.FindNet("GND")
    v5_net = board.FindNet("+5V")

    # routing: +5V
    x1_pads = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in u1.Pads()}
    x1_5v = [x1_pads[f"X1_{n}"] for n in (55, 53, 51, 49)]
    j1_pins = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in j1.Pads()}
    c1_pads = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in c1.Pads()}
    route_5v(board, v5_net, x1_5v, j1_pins["1"], [c1_pads["1"]])
    gnd_pour(board, gnd_net)

    # silkscreen notes (outside the module courtyard / case envelope)
    add_text(board, "PIXHAWK 6X X1-ONLY PLAIN CARRIER (REF)", 28.0, 42.3, 1.0, 0.16)
    add_text(board, "REFERENCE ONLY - NOT A COMPLETE PAB BASEBOARD", 28.0, 44.3, 0.8, 0.13)
    add_text(board, "J1: 1=+5V  2=GND", 54.0, 36.5, 0.8, 0.13)
    add_text(board, "5V IN 6V MAX", 54.0, 37.9, 0.8, 0.13)

    write_project_files(
        out, project, "Pixhawk 6X X1-only plain carrier (reference)",
        "# pixhawk6x-plain-x1 - X1-only plain carrier (reference)\n\n"
        "Generated by `tools/generate_kicad_carriers.py` with KiCad 8's `pcbnew`; see\n"
        "[`docs/kicad.md`](../../../docs/kicad.md) for what this board is and is not.\n\n"
        "Minimum power carrier: Pixhawk 6X module footprint with X1 only (module PCB outline,\n"
        "four grounded M2 holes, X1 100-pin DF40HC(3.0)-100DS land pattern), 5 V input on J1\n"
        "(1 = +5V, 2 = GND), C1 10 uF 0805, full-board GND pour. All other X1 pins are\n"
        "no-connect. **Reference only - not a complete PAB baseboard; not hardware-validated.**\n")
    finalize_board(out, project, board)
    print("wrote", out.relative_to(ROOT))


# --------------------------------------------------------------------------
# Full-PAB schematic helper (used by pixhawk6x-plain-pab)
# --------------------------------------------------------------------------

def make_full_pab_schematic(project: str, title: str, subtitle_lines: list[str], notes: list[str],
                            root_uuid: str, comments: list[str],
                            extra_texts: list[tuple[str, float, float, float, float]],
                            mh_value: str = "MountingHole_3.2mm_M3",
                            mh_footprint: str = "MountingHole:MountingHole_3.2mm_M3",
                            mh_description: str = "M3 non-plated mounting hole") -> Schematic:
    """A3 schematic: U1 composite module symbol, J1 2x02 5 V header, C1/C2, MH1-MH4."""
    sch = make_schematic(project, "A3", title, subtitle_lines, notes, root_uuid, comments)
    sch.embed_pixhawk("Pixhawk6X_Carrier_Module")
    sch.embed_std("Device", "C")
    sch.embed_std("Connector_Generic", "Conn_02x02_Odd_Even")

    # symbol origins sit on the 1.27 mm schematic connection grid
    ux, uy = 250.19, 149.86
    u1_lib = f"{LIB}:Pixhawk6X_Carrier_Module"
    u1_pins = sch.pins(u1_lib)
    conn5 = {f"X1_{p}" for p in V5_PINS}
    gnd = {f"X1_{p}" for p in X1_GND} | {f"X2_{p}" for p in X2_GND} | {"H1", "H2", "H3", "H4"}
    for pnum, (px, py, angle) in sorted(u1_pins.items(), key=lambda kv: (kv[1][1], kv[1][0]), reverse=True):
        x, y = ux + px, uy - py
        if pnum in conn5 or pnum in gnd:
            net = "+5V" if pnum in conn5 else "GND"
            ex = x + (-5.08 if angle == 0 else 5.08)
            sch.wire(x, y, ex, y, f"u1-{pnum}")
            sch.label(net, ex, y, "right" if angle == 0 else "left", f"u1-{pnum}")
        else:
            sch.no_connect(x, y, f"u1-{pnum}")
    all_pins = ([f"X1_{n}" for n in range(1, 101)] + [f"X2_{n}" for n in range(1, 51)]
                + ["H1", "H2", "H3", "H4"])
    sch.symbol(u1_lib, ux, uy, "U1", "Pixhawk6X_Carrier_Module",
               f"{LIB}:Pixhawk6X_Carrier_Module",
               "Pixhawk 6X module on a full-PAB carrier footprint (module PCB, 4 grounded M2 holes, X1 + X2)",
               all_pins, ref_at=(ux, uy - 106.0), val_at=(ux, uy + 106.0))

    # J1 2x02 2.54 mm power header
    jx, jy = 345.44, 111.76
    j_lib = "Connector_Generic:Conn_02x02_Odd_Even"
    stub_and_label(sch, j_lib, jx, jy, "1", "+5V", "j1-1")
    stub_and_label(sch, j_lib, jx, jy, "2", "+5V", "j1-2")
    stub_and_label(sch, j_lib, jx, jy, "3", "GND", "j1-3")
    stub_and_label(sch, j_lib, jx, jy, "4", "GND", "j1-4")
    sch.symbol(j_lib, jx, jy, "J1", "5V_IN",
               "Connector_PinHeader_2.54mm:PinHeader_2x02_P2.54mm_Vertical",
               "5 V power input header: pins 1,2 = +5V; pins 3,4 = GND", ["1", "2", "3", "4"],
               ref_at=(jx + 1.27, jy - 6.0), val_at=(jx + 1.27, jy + 6.5))

    c_lib = "Device:C"
    c1x, c1y = 345.44, 144.78
    stub_and_label(sch, c_lib, c1x, c1y, "1", "+5V", "c1-1")
    stub_and_label(sch, c_lib, c1x, c1y, "2", "GND", "c1-2")
    sch.symbol(c_lib, c1x, c1y, "C1", "10uF", "Capacitor_SMD:C_0805_2012Metric",
               "10 uF 0805 bulk capacitor on +5V", ["1", "2"],
               ref_at=(c1x + 2.6, c1y - 2.5), val_at=(c1x + 2.6, c1y + 2.5))
    c2x, c2y = 345.44, 175.26
    stub_and_label(sch, c_lib, c2x, c2y, "1", "+5V", "c2-1")
    stub_and_label(sch, c_lib, c2x, c2y, "2", "GND", "c2-2")
    sch.symbol(c_lib, c2x, c2y, "C2", "100nF", "Capacitor_SMD:C_0603_1608Metric",
               "100 nF 0603 decoupling capacitor on +5V", ["1", "2"],
               ref_at=(c2x + 2.6, c2y - 2.5), val_at=(c2x + 2.6, c2y + 2.5))

    for txt, tx, ty, tsize, tth in extra_texts:
        sch.text(txt, tx, ty, tsize, tth)
    add_mounting_holes(sch, [(40.0, 237.0), (60.0, 237.0), (80.0, 237.0), (100.0, 237.0)],
                       value=mh_value, footprint=mh_footprint, description=mh_description)
    return sch


# --------------------------------------------------------------------------
# Carrier 2: pixhawk6x-plain-pab
# --------------------------------------------------------------------------

def build_plain_pab() -> None:
    project = "pixhawk6x-plain-pab"
    out = CARRIERS / project
    root_uuid = "b1a0c3d4-1111-4a1b-9c02-000000000002"

    sch = make_full_pab_schematic(
        project, "Pixhawk 6X full-PAB plain carrier (reference)",
        [
            "Full PAB footprint, power-only plain carrier. U1 = Pixhawk6X_Carrier_Module: module PCB outline,",
            "4x grounded M2 holes (H1-H4), X1 100-pin and X2 50-pin Hirose DF40HC(3.0) receptacle land patterns.",
        ],
        [
            "J1 pins 1, 2 = +5V -> VDD_5V_IN (X1 pins 49, 51, 53, 55); J1 pins 3, 4 = GND.",
            "GND = all X1 GND pins, all X2 GND pins, H1-H4, J1 pins 3/4, C1.2 and C2.2.",
            "C1 = 10 uF 0805 and C2 = 100 nF 0603 on +5V. 5 V input: 4.9-5.5 V nominal, 6 V absolute maximum.",
            "All other X1 and X2 pins are marked no-connect here; the X2 signal pads exist on the PCB but carry no nets",
            "and no routing. No power path, protection, ID EEPROM, USB, Ethernet PHY, IO MCU or signal breakout.",
            "Footprints are carrier top view: X1 right, X2 left, pin 1 bottom-right on both (microSD left).",
            "Reference only - NOT a complete PAB baseboard. Verify pin-1 orientation and fit on a physical 6X first.",
        ],
        root_uuid,
        [
            "Reference plain carrier: full PAB footprint (X1 + X2) + 4 grounded M2 holes + 5 V input",
            "Power and ground only; not a complete PAB baseboard; not hardware-validated",
        ],
        [
            ("POWER INPUT (5 V, 6 V MAX)", 322.0, 94.0, 1.3, 0.18),
            ("J1: 1,2 = +5V   3,4 = GND", 322.0, 128.0, 1.05, 0.15),
            ("C1 10uF 0805", 357.0, 145.6, 1.05, 0.15),
            ("C2 100nF 0603", 357.0, 175.6, 1.05, 0.15),
            ("X2 pads carry no nets in this", 322.0, 200.0, 1.05, 0.15),
            ("power-only reference carrier.", 322.0, 203.6, 1.05, 0.15),
            ("MH1-MH4: M3 corner mounting holes (non-plated, not in BOM; on PCB only as mechanical holes)", 36.0, 250.0, 1.05, 0.15),
        ],
    )

    out.mkdir(parents=True, exist_ok=True)
    sch_path = out / f"{project}.kicad_sch"
    sch_path.write_text(sch.render(), encoding="utf-8", newline="\n")
    netlist = schematic_netlist(sch_path)

    # ---------------- PCB ----------------
    board = pcbnew.NewBoard(str(out / f"{project}.kicad_pcb"))
    board.SetCopperLayerCount(2)
    add_outline(board, BOARD_W, BOARD_H)
    set_title_block(board, "Pixhawk 6X full-PAB plain carrier (reference)", REV, COMPANY,
                    ["Reference only - power/ground only, X2 signals unrouted", "J1: 1,2=+5V; 3,4=GND; 6V max"])

    u1 = add_fp(board, PRETTY, "Pixhawk6X_Carrier_Module", LIB, "U1",
                "Pixhawk6X_Carrier_Module", MODULE_X, MODULE_Y)
    j1 = add_fp(board, STD_FP / "Connector_PinHeader_2.54mm.pretty", "PinHeader_2x02_P2.54mm_Vertical",
                "Connector_PinHeader_2.54mm", "J1", "5V_IN", 53.23, 21.0)
    c1 = add_fp(board, STD_FP / "Capacitor_SMD.pretty", "C_0805_2012Metric", "Capacitor_SMD",
                "C1", "10uF", 50.5, 30.0)
    c2 = add_fp(board, STD_FP / "Capacitor_SMD.pretty", "C_0603_1608Metric", "Capacitor_SMD",
                "C2", "100nF", 50.5, 34.0)
    for i, (hx, hy) in enumerate(M3_HOLES, start=1):
        add_fp(board, STD_FP / "MountingHole.pretty", "MountingHole_3.2mm_M3", "MountingHole",
               f"MH{i}", "MountingHole_3.2mm_M3", hx, hy, ref_visible=False)

    assign_pad_nets(board, netlist, [u1, j1, c1, c2])
    gnd_net = board.FindNet("GND")
    v5_net = board.FindNet("+5V")

    x1_pads = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in u1.Pads()}
    x1_5v = [x1_pads[f"X1_{n}"] for n in (55, 53, 51, 49)]
    j1_pins = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in j1.Pads()}
    c1_pads = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in c1.Pads()}
    c2_pads = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in c2.Pads()}
    route_5v(board, v5_net, x1_5v, j1_pins["1"], [c1_pads["1"], c2_pads["1"]])
    # tie the two +5V pins of the 2x02 header together (1.0 mm)
    add_track(board, v5_net, pcbnew.F_Cu, [j1_pins["1"], j1_pins["2"]], 1.0, "hdr5v")
    gnd_pour(board, gnd_net)

    add_text(board, "PIXHAWK 6X FULL-PAB PLAIN CARRIER (REF)", 28.0, 42.1, 1.0, 0.16)
    add_text(board, "POWER ONLY - X2 SIGNALS UNROUTED - NOT A COMPLETE PAB BASEBOARD", 28.0, 44.3, 0.75, 0.12)
    add_text(board, "1,2=+5V  3,4=GND", 54.2, 37.0, 0.8, 0.13)
    add_text(board, "5V IN 6V MAX", 54.2, 38.4, 0.8, 0.13)

    write_project_files(
        out, project, "Pixhawk 6X full-PAB plain carrier (reference)",
        "# pixhawk6x-plain-pab - full-PAB plain carrier (reference)\n\n"
        "Generated by `tools/generate_kicad_carriers.py` with KiCad 8's `pcbnew`; see\n"
        "[`docs/kicad.md`](../../../docs/kicad.md) for what this board is and is not.\n\n"
        "Power-only plain carrier with the full PAB footprint: module PCB outline, four\n"
        "grounded M2 holes, X1 100-pin and X2 50-pin DF40HC(3.0) land patterns. 5 V input on\n"
        "J1 (pins 1,2 = +5V; pins 3,4 = GND), C1 10 uF 0805, C2 100 nF 0603, full-board GND\n"
        "pour connecting every X1 and X2 GND pad. All X2 signal pads and the remaining X1\n"
        "signal pads are no-connect. **Reference only - not a complete PAB baseboard; not\n"
        "hardware-validated.**\n")
    finalize_board(out, project, board)
    print("wrote", out.relative_to(ROOT))


# --------------------------------------------------------------------------
# Carrier 3: pixhawk6x-avionics-plate (Avionics-Plate-shaped FMU breakout carrier)
# --------------------------------------------------------------------------

AV_ORIGIN = 110.0   # board coords (mm) of the plate centre; keeps the 210 x 210 mm plate at 5..215 mm
AV_TIP = 105.0      # plate-frame tip distance from centre (bbox 210 x 210 mm, AVP-M-001)
AV_R = 5.0          # tip radius (AVP-M-001)
# Cardinal M3 holes in plate-frame coordinates (X across, Y depth; Y up), AVP-M-006.
AV_CARDINAL = [(100.0, 0.0), (0.0, 100.0), (-100.0, 0.0), (0.0, -100.0)]
# Wire cut-outs in plate-frame coordinates, from payload-standard standard.md AVP-M-004 / AVP-M-005.
AV_ELLIPSE = {"centre": (0.0, 80.0), "a": 17.5, "b": 7.5}            # 35 x 15 mm ellipse at (0, +80)
AV_SLOT = {"centre": (0.0, -55.0), "w": 50.0, "h": 20.0, "r": 5.0}   # 50 x 20 mm R5 slot at (0, -55)
AV_THICKNESS = 3.0  # reference plate thickness (AVP-M-002); PCB stack-up TBC


def av_xy(px: float, py: float) -> tuple[float, float]:
    """Plate frame (X across, Y depth; Y up) -> KiCad board coordinates (Y down, origin 110, 110)."""
    return (AV_ORIGIN + px, AV_ORIGIN - py)


def add_avionics_plate_outline(board) -> None:
    """Edge.Cuts: Payload Standard Avionics Plate rounded diamond + two wire cut-outs.

    Outer loop: 45-degree rounded diamond, bbox 210 x 210 mm, R5 tip arcs centred at
    plate (+/-100, 0) / (0, +/-100), tips at (+/-105, 0) / (0, +/-105).  The straight
    edges are the outer common tangents (x +/- y = 100 + 5*sqrt(2) = 107.071 mm).
    Cut-outs are closed Edge.Cuts loops (an ellipse approximated by 72 segments and a
    rounded rectangle made of 4 lines + 4 arcs), so KiCad treats them as board cut-outs.
    """
    o = AV_ORIGIN
    k = AV_R / math.sqrt(2.0)          # 3.5355 mm tangent offset
    t = AV_TIP - AV_R + k              # 103.5355 mm tangent-point coordinate (plate frame)

    def b(x: float, y: float) -> tuple[float, float]:
        return (o + x, o - y)

    outline = [
        ("arc", (t, k), (AV_TIP, 0.0), (t, -k)),          # right tip
        ("line", (t, -k), (k, -t)),
        ("arc", (k, -t), (0.0, -AV_TIP), (-k, -t)),       # bottom tip
        ("line", (-k, -t), (-t, -k)),
        ("arc", (-t, -k), (-AV_TIP, 0.0), (-t, k)),       # left tip
        ("line", (-t, k), (-k, t)),
        ("arc", (-k, t), (0.0, AV_TIP), (k, t)),          # top tip
        ("line", (k, t), (t, k)),
    ]
    for item in outline:
        if item[0] == "line":
            (x1, y1), (x2, y2) = b(*item[1]), b(*item[2])
            add_edge_line(board, x1, y1, x2, y2)
        else:
            p1, pm, p2 = b(*item[1]), b(*item[2]), b(*item[3])
            add_edge_arc(board, *p1, *pm, *p2)

    # wire cut-out 1: 35 x 15 mm ellipse at plate (0, +80) mm, 72-segment closed loop
    cx, cy = b(*AV_ELLIPSE["centre"])
    n = 72
    pts = [(cx + AV_ELLIPSE["a"] * math.cos(2.0 * math.pi * i / n),
            cy + AV_ELLIPSE["b"] * math.sin(2.0 * math.pi * i / n)) for i in range(n)]
    add_edge_loop(board, pts)

    # wire cut-out 2: 50 x 20 mm R5 rounded-rectangle slot at plate (0, -55) mm
    scx, scy = b(*AV_SLOT["centre"])
    hw, hh, r = AV_SLOT["w"] / 2.0, AV_SLOT["h"] / 2.0, AV_SLOT["r"]
    q = r / math.sqrt(2.0)
    add_edge_line(board, scx - hw + r, scy - hh, scx + hw - r, scy - hh)
    add_edge_arc(board, scx + hw - r, scy - hh, scx + hw - r + q, scy - hh + r - q, scx + hw, scy - hh + r)
    add_edge_line(board, scx + hw, scy - hh + r, scx + hw, scy + hh - r)
    add_edge_arc(board, scx + hw, scy + hh - r, scx + hw - r + q, scy + hh - r + q, scx + hw - r, scy + hh)
    add_edge_line(board, scx + hw - r, scy + hh, scx - hw + r, scy + hh)
    add_edge_arc(board, scx - hw + r, scy + hh, scx - hw + r - q, scy + hh - r + q, scx - hw, scy + hh - r)
    add_edge_line(board, scx - hw, scy + hh - r, scx - hw, scy - hh + r)
    add_edge_arc(board, scx - hw, scy - hh + r, scx - hw + r - q, scy - hh + r - q, scx - hw + r, scy - hh)


AV_TITLE = "Pixhawk 6X Avionics-Plate carrier - FMU breakout (reference)"
AV_COMMENTS = [
    "Reference only - FMU breakout on the Payload Standard Avionics Plate outline",
    "Not a complete PAB baseboard; not hardware-validated",
]


def _silk_center(board, text: str, cx: float, y: float, size: float, thickness: float = 0.13) -> None:
    """Left-bottom silk text roughly centred on cx."""
    width = sum(0.92 if ch.isupper() or ch.isdigit() else 0.62 for ch in text) * size
    add_text(board, text, cx - width / 2.0, y, size, thickness)


def build_avionics_plate_schematic(project: str, root_uuid: str):
    """A3 schematic: U1 + all ports/parts with global net labels (every pin labelled)."""
    import avionics_plate_breakout as B
    net_of = {node: net for net, nodes in B.NETS.items() for node in nodes}
    sch = make_schematic(
        project, "A3", AV_TITLE,
        [
            "FMU breakout on the Payload Standard Avionics Plate outline: 210 x 210 mm rounded 45 deg diamond, R5 tips, two wire cut-outs,",
            "four 3.0 mm M3 cardinal holes, 3.0 mm reference PCB. U1 = Pixhawk6X_Carrier_Module rotated -90 deg at the plate centre.",
            "Reference only - not a complete PAB baseboard, not hardware-validated. See the notes on this sheet and docs/kicad.md.",
        ],
        [], root_uuid, AV_COMMENTS,
    )
    # ---- embedded standard symbols ---------------------------------------
    sch.embed_pixhawk("Pixhawk6X_Carrier_Module")
    for lib, name in (
        ("Device", "C"), ("Device", "R"), ("Device", "D_Schottky"),
        ("Connector_Generic", "Conn_01x02"), ("Connector_Generic", "Conn_01x03"), ("Connector_Generic", "Conn_01x04"),
        ("Connector_Generic", "Conn_01x06"), ("Connector_Generic", "Conn_01x07"), ("Connector_Generic", "Conn_01x10"),
        ("Connector_Generic", "Conn_01x11"), ("Connector_Generic", "Conn_02x02_Odd_Even"),
        ("Interface_CAN_LIN", "TJA1051T-3"), ("Transistor_FET", "BSS138"),
        ("power", "PWR_FLAG"), ("Mechanical", "MountingHole"),
    ):
        sch.embed_std(lib, name)

    # ---- U1: every connected pin gets a wire + global net label -----------
    ux, uy = 250.19, 149.86
    u1_lib = f"{LIB}:Pixhawk6X_Carrier_Module"
    u1_pins = sch.pins(u1_lib)
    for pnum, (px, py, angle) in sorted(u1_pins.items(), key=lambda kv: (kv[1][1], kv[1][0]), reverse=True):
        x, y = ux + px, uy - py
        net = net_of.get(("U1", pnum))
        if net:
            ex = x + (-5.08 if angle == 0 else 5.08)
            sch.wire(x, y, ex, y, f"u1-{pnum}")
            sch.label(net, ex, y, "right" if angle == 0 else "left", f"u1-{pnum}")
        else:
            sch.no_connect(x, y, f"u1-{pnum}")
    all_pins = ([f"X1_{n}" for n in range(1, 101)] + [f"X2_{n}" for n in range(1, 51)]
                + ["H1", "H2", "H3", "H4"])
    sch.symbol(u1_lib, ux, uy, "U1", "Pixhawk6X_Carrier_Module", f"{LIB}:Pixhawk6X_Carrier_Module",
               "Pixhawk 6X module on a full-PAB carrier footprint (module PCB, 4 grounded M2 holes, X1 + X2)",
               all_pins, ref_at=(ux, uy - 106.0), val_at=(ux, uy + 106.0))

    # ---- ports in two columns on the left ---------------------------------
    cols = [("A", 48.26, ["J2", "J3", "J4", "J5", "J6", "J8", "J12"]),
            ("B", 120.65, ["J7", "J9", "J10", "J11", "J13", "J14"])]
    for _key, xc, refs in cols:
        y_top = 45.72
        for ref in refs:
            port = B.PORT_BY_REF[ref]
            n = port["pins"]
            lib_id = f"Connector_Generic:Conn_01x{n:02d}"
            y_sym = y_top + (n - 1) * 1.27
            for k in range(1, n + 1):
                stub_and_label(sch, lib_id, xc, y_sym, str(k), port["nets"][k], f"{ref}-{k}")
            sch.symbol(lib_id, xc, y_sym, ref, port["value"], f"{port['lib']}:{port['fp']}",
                       f"{port['name']} port: JST {port['value']} {n}-pin ({port['fp']})",
                       [str(k) for k in range(1, n + 1)],
                       ref_at=(xc - 1.27, y_top - 4.2), val_at=(xc - 1.27, y_top - 2.0), hide_ref=True)
            sch.text(f"{ref}  {port['name']}", xc - 9.2, y_top - 2.2, 1.2, 0.16, bold=True)
            y_top = y_sym + (n - 1) * 1.27 + 7.62

    # ---- support parts (right side + bottom left CAN groups) --------------
    # (ref, lib_id, x, y, ref_at, val_at, hide_ref, hide_val, pins)
    part_sch = [
        ("J1", "Connector_Generic:Conn_02x02_Odd_Even", 340.36, 53.34, (341.63, 48.26), (341.63, 60.96), False, False, ["1", "2", "3", "4"]),
        ("C1", "Device:C", 340.36, 76.20, (343.70, 74.93), (343.70, 77.47), False, False, ["1", "2"]),
        ("C2", "Device:C", 340.36, 96.52, (343.70, 95.25), (343.70, 97.79), False, False, ["1", "2"]),
        ("J15", "Connector_Generic:Conn_01x02", 392.43, 55.88, (394.97, 51.05), (394.97, 57.42), False, False, ["1", "2"]),
        ("D1", "Device:D_Schottky", 345.44, 129.54, (345.44, 125.98), (345.44, 132.84), False, False, ["1", "2"]),
        ("Q1", "Transistor_FET:BSS138", 345.44, 152.40, (349.25, 148.59), (349.25, 151.13), False, False, ["1", "2", "3"]),
        ("R1", "Device:R", 372.11, 148.59, (374.65, 147.32), (374.65, 149.86), False, False, ["1", "2"]),
        ("R2", "Device:R", 394.97, 148.59, (397.51, 147.32), (397.51, 149.86), False, False, ["1", "2"]),
        ("U2", "Interface_CAN_LIN:TJA1051T-3", 62.23, 228.60, (62.23, 216.41), (62.23, 240.28), False, False,
         ["1", "2", "3", "4", "5", "6", "7", "8"]),
        ("U3", "Interface_CAN_LIN:TJA1051T-3", 62.23, 266.70, (62.23, 254.51), (62.23, 278.38), False, False,
         ["1", "2", "3", "4", "5", "6", "7", "8"]),
        ("R3", "Device:R", 104.14, 205.74, (106.68, 204.47), (106.68, 207.01), False, False, ["1", "2"]),
        ("C3", "Device:C", 104.14, 228.60, (107.48, 227.33), (107.48, 229.87), False, False, ["1", "2"]),
        ("C5", "Device:C", 104.14, 251.46, (107.48, 250.19), (107.48, 252.73), False, False, ["1", "2"]),
        ("R4", "Device:R", 127.00, 205.74, (129.54, 204.47), (129.54, 207.01), False, False, ["1", "2"]),
        ("C4", "Device:C", 127.00, 228.60, (130.34, 227.33), (130.34, 229.87), False, False, ["1", "2"]),
        ("C6", "Device:C", 127.00, 251.46, (130.34, 250.19), (130.34, 252.73), False, False, ["1", "2"]),
    ]
    for ref, lib_id, x, y, ref_at, val_at, hide_ref, hide_val, pins in part_sch:
        if ref in B.PART_BY_REF:
            part = B.PART_BY_REF[ref]
            fp = f"{part['fp_lib']}:{part['fp']}"
            value = part["value"]
            desc = part["descr"]
        else:
            port = B.PORT_BY_REF[ref]
            fp = f"{port['lib']}:{port['fp']}"
            value = port["value"]
            desc = f"{port['name']} port: JST {port['value']}"
        for p in pins:
            net = net_of.get((ref, p))
            if net:
                stub_and_label(sch, lib_id, x, y, p, net, f"{ref}-{p}")
        sch.symbol(lib_id, x, y, ref, value, fp, desc, pins, ref_at=ref_at, val_at=val_at,
                   hide_ref=hide_ref, hide_value=hide_val)

    # ---- PWR_FLAGs (drive the power_in pins of the CAN transceivers) ------
    for i, (fx, fy, net) in enumerate(((392.43, 86.36, "+5V"), (392.43, 101.60, "GND"), (392.43, 116.84, "FMU_VDD_3V3")), start=1):
        ref = f"#FLG{i:02d}"
        stub_and_label(sch, "power:PWR_FLAG", fx, fy, "1", net, f"flg-{i}")
        sch.symbol("power:PWR_FLAG", fx, fy, ref, "PWR_FLAG", "", f"Power flag: marks {net} as driven for ERC",
                   ["1"], ref_at=(fx, fy - 2.54), val_at=(fx, fy + 7.62), hide_ref=True, in_bom=False, on_board=False)

    # ---- mounting holes + notes -------------------------------------------
    add_mounting_holes(sch, [(26.67, 190.50), (41.91, 190.50), (57.15, 190.50), (72.39, 190.50)],
                       value="MountingHole_3.0mm", footprint=f"{LIB}:Pixhawk6X_MountingHole_M3_NPTH",
                       description="3.0 mm NPTH mounting hole at an Avionics Plate cardinal point")
    notes = [
        ("WHAT THIS BOARD IS", 1.25, 0.18, True),
        ("Payload Standard Avionics Plate outline (AVP-M-001..006) with the 6X footprint rotated -90 deg at the plate", 1.0, 0.14, False),
        ("centre. 4 copper layers: F.Cu footprints + fan-out stubs + GND pour; In1.Cu horizontal lane per net; In2.Cu", 1.0, 0.14, False),
        ("vertical tap stubs + columns (+5V bus, 7 X1-odd-row nets via the east corridor); B.Cu solid GND plane.", 1.0, 0.14, False),
        ("", 1.0, 0.14, False),
        ("PORTS (stock v2A / Mini mating pinouts - docs/baseboard-pinouts.md)", 1.25, 0.18, True),
        ("J2 GPS1 10p GH  -  J3 GPS2 6p GH  -  J4/J5/J6 TELEM1/2/3 6p GH  -  J7 UART4&I2C 7p GH  -  J8 I2C 4p GH", 1.0, 0.14, False),
        ("J9 SPI 11p GH  -  J10 FMU Debug 10p SH  -  J11 FMU PWM OUT 10p GH (Mini pinout)  -  J12 RC IN 3p GH", 1.0, 0.14, False),
        ("J13/J14 CAN1/CAN2 4p GH via U2/U3 TJA1051T/3 (R3/R4 120R optional termination); J15 servo VDD input header.", 1.0, 0.14, False),
        ("Q1/R1/R2/D1 low-side buzzer driver on GPS1 pin 9 (BUZZER-); J1 + C1/C2 5 V input; C3-C6 transceiver decoupling.", 1.0, 0.14, False),
        ("", 1.0, 0.14, False),
        ("NOT IMPLEMENTED / LIMITS", 1.25, 0.18, True),
        ("No IO MCU (no I/O PWM/MAIN, IO debug or IO USB), no Ethernet PHY, no USB, no power-module input, no power", 1.0, 0.14, False),
        ("path, protection, current-limited 5 V switches or baseboard ID EEPROM, no 3.3 V regulator. FMU_VDD_3V3 is a", 1.0, 0.14, False),
        ("light logic / reference rail only. No ESD, series resistors, level shifters or SBUS inverter; RC IN is PPM", 1.0, 0.14, False),
        ("on FMU_PPM_INPUT only. VDD_SERVO (J15 to J11 pin 1) is not sized for servo currents. Fit R3/R4 only at a", 1.0, 0.14, False),
        ("CAN bus end. Pin 1 locations follow the connector footprints - verify on real parts before building.", 1.0, 0.14, False),
        ("MH1-MH4 are 3.0 mm NPTH holes at the four plate cardinal points (not in BOM).", 1.0, 0.14, False),
    ]
    ty = 173.0
    for text, size, th, bold in notes:
        if text:
            sch.text(text, 331.5, ty, size, th, bold=bold)
        ty += 3.6 if size < 1.2 else 3.9
    return sch


def build_avionics_plate() -> None:
    """FMU breakout carrier on the Payload Standard Avionics Plate outline."""
    import avionics_plate_breakout as B
    project = "pixhawk6x-avionics-plate"
    out = CARRIERS / project
    root_uuid = "b1a0c3d4-1111-4a1b-9c03-000000000003"
    plan = B.build_plan()
    problems = B.validate_plan(plan)
    if problems:
        raise RuntimeError("avionics plate routing plan has problems: " + "; ".join(problems[:5]))

    sch = build_avionics_plate_schematic(project, root_uuid)
    out.mkdir(parents=True, exist_ok=True)
    sch_path = out / f"{project}.kicad_sch"
    sch_path.write_text(sch.render(), encoding="utf-8", newline="\n")
    netlist = schematic_netlist(sch_path)

    # ---------------- PCB ----------------
    board = pcbnew.NewBoard(str(out / f"{project}.kicad_pcb"))
    board.SetCopperLayerCount(4)
    board.GetDesignSettings().SetBoardThickness(mm(B.AV_THICKNESS))
    add_avionics_plate_outline(board)
    set_title_block(board, AV_TITLE, REV, COMPANY, [
        "Reference only - FMU breakout on the Payload Standard Avionics Plate outline",
        "Not a complete PAB baseboard; not hardware-validated. See docs/kicad.md",
    ])
    u1 = add_fp(board, PRETTY, "Pixhawk6X_Carrier_Module", LIB, "U1", "Pixhawk6X_Carrier_Module", B.AV_ORIGIN, B.AV_ORIGIN)
    u1.SetOrientationDegrees(270)
    footprints = [u1]

    def check_pads(fp, expected: dict, label: str) -> None:
        pads = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in fp.Pads()}
        for num, (ex, ey) in expected.items():
            ax, ay = pads.get(num, (1e9, 1e9))
            if abs(ax - ex) > 0.002 or abs(ay - ey) > 0.002:
                raise RuntimeError(f"{label} pad {num}: footprint at ({ax:.3f}, {ay:.3f}) vs plan ({ex}, {ey})")

    # U1 pads against the plan's PAB pad coordinates
    u1_pads = {}
    for net, pad in B.U1_SIGNAL.items():
        u1_pads[pad] = B.pab_pad(pad)
    for pad in ("X1_49", "X1_51", "X1_53", "X1_55", "X1_84", "X1_86"):
        u1_pads[pad] = B.pab_pad(pad)
    for plate_x, plate_y, hn in ((12.2, 15.7, "H1"), (12.2, -15.7, "H2"), (-12.2, 15.7, "H3"), (-12.2, -15.7, "H4")):
        u1_pads[hn] = (B.AV_ORIGIN + plate_x, B.AV_ORIGIN - plate_y)
    check_pads(u1, u1_pads, "U1")

    for port in B.PORTS:
        fp = add_fp(board, STD_FP / "Connector_JST.pretty", port["fp"], "Connector_JST", port["ref"], port["value"],
                    port["x"], port["y"])
        if port["rot"]:
            fp.SetOrientationDegrees(port["rot"])
        exp = {}
        for k in range(1, port["pins"] + 1):
            exp[str(k)] = B.port_pad(port, k)
        check_pads(fp, exp, port["ref"])
        footprints.append(fp)

    for part in B.PARTS:
        fp = add_fp(board, STD_FP / f"{part['fp_lib']}.pretty", part["fp"], part["fp_lib"], part["ref"], part["value"],
                    part["x"], part["y"])
        if part.get("rot"):
            fp.SetOrientationDegrees(part["rot"])
        check_pads(fp, part["pads"], part["ref"])
        footprints.append(fp)

    for i, (px, py) in enumerate(B.AV_CARDINAL, start=1):
        hx, hy = (B.AV_ORIGIN + px, B.AV_ORIGIN - py)
        footprints.append(add_fp(board, PRETTY, "Pixhawk6X_MountingHole_M3_NPTH", LIB, f"MH{i}", "MountingHole_3.0mm",
                                 hx, hy, ref_visible=False))

    assign_pad_nets(board, netlist, footprints)
    gnd_net = board.FindNet("GND")

    # ---------------- routing from the plan ----------------
    def via(net_name: str, x: float, y: float) -> None:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(vec(x, y))
        v.SetWidth(mm(B.VIA_DIA))
        v.SetDrill(mm(B.VIA_DRILL))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(get_net(board, net_name))
        board.Add(v)

    seen_vias = set()
    for net_name, x, y, _kind in plan["vias"]:
        key = (net_name, round(x, 3), round(y, 3))
        if key in seen_vias:
            continue
        seen_vias.add(key)
        via(net_name, x, y)
    for net_name, x, y0, y1, w in plan["stubs"]:
        add_track(board, get_net(board, net_name), pcbnew.In2_Cu, [(x, y0), (x, y1)], w, "stub")
    for net_name, x, y0, y1, w in plan["columns"]:
        add_track(board, get_net(board, net_name), pcbnew.In2_Cu, [(x, y0), (x, y1)], w, "col")
    for net_name, _dom, y, x0, x1, w in plan["lanes"]:
        add_track(board, get_net(board, net_name), pcbnew.In1_Cu, [(x0, y), (x1, y)], w, "lane")
    for net_name, items in plan["fcu"].items():
        nn = get_net(board, net_name)
        for pts, w in items:
            clean = [pts[0]]
            for q in pts[1:]:
                if abs(q[0] - clean[-1][0]) > 1e-9 or abs(q[1] - clean[-1][1]) > 1e-9:
                    clean.append(q)
            if len(clean) >= 2:
                add_track(board, nn, pcbnew.F_Cu, clean, w, "fcu")

    # GND: F.Cu pour (SMD pads) + B.Cu solid plane, joined by the PTH H1-H4 / J1 / J15 pads
    add_zone(board, gnd_net, pcbnew.F_Cu, 0.0, 0.0, 220.0, 220.0)
    add_zone(board, gnd_net, pcbnew.B_Cu, 0.0, 0.0, 220.0, 220.0)

    # ---------------- silkscreen notes and port names ----------------
    # (PCB_TEXT is centre-justified: centre the title lines on the diamond's vertical axis)
    add_text(board, "PIXHAWK 6X AVIONICS-PLATE CARRIER (REFERENCE)", 110.0, 184.6, 1.25, 0.18)
    add_text(board, "FMU BREAKOUT - 4 LAYERS - NOT A COMPLETE PAB BASEBOARD - NOT HARDWARE-VALIDATED", 110.0, 187.2, 0.72, 0.12)
    add_text(board, "PAYLOAD STANDARD PLATE OUTLINE - 6X ROTATED -90 DEG - SEE docs/kicad.md", 110.0, 189.6, 0.72, 0.12)
    for ref in ("J2", "J3", "J4", "J5", "J6", "J7", "J9"):
        port = B.PORT_BY_REF[ref]
        _silk_center(board, f"{ref} {port['name']}", port["x"], 70.9, 0.95, 0.15)
    for ref in ("J11", "J12", "J13", "J14"):
        port = B.PORT_BY_REF[ref]
        _silk_center(board, f"{ref} {port['name']}", port["x"], 154.4, 0.9, 0.14)
    add_text(board, "J8 I2C (GH 4P)", 37.0, 114.5, 0.9, 0.14)
    add_text(board, "J10 FMU DEBUG (SH 10P)", 183.0, 108.0, 0.9, 0.14)
    add_text(board, "CAN1 XCVR", 137.0, 153.2, 0.85, 0.13)
    add_text(board, "CAN2 XCVR", 150.0, 153.2, 0.85, 0.13)
    add_text(board, "J15 SERVO VDD IN  (1=VDD_SERVO 2=GND)", 154.6, 154.9, 0.8, 0.12)
    add_text(board, "J1 5V IN (1,2=+5V 3,4=GND)", 38.2, 84.4, 0.8, 0.12)
    add_text(board, "BUZZER DRIVER", 68.5, 52.2, 0.85, 0.13)

    write_project_files(
        out, project, AV_TITLE,
        "# pixhawk6x-avionics-plate - Avionics-Plate-shaped FMU breakout carrier (reference)\n\n"
        "Generated by `tools/generate_kicad_carriers.py` (layout and routing plan from\n"
        "`tools/avionics_plate_breakout.py`) with KiCad 8's `pcbnew`; see\n"
        "[`docs/kicad.md`](../../../docs/kicad.md) for what this board is and is not.\n\n"
        "A 4-layer reference carrier shaped as the Payload Standard Avionics Plate (210 x 210 mm\n"
        "rounded 45 deg diamond, R5 tips, two wire cut-outs, four 3.0 mm NPTH M3 cardinal holes,\n"
        "3.0 mm reference PCB) with the full-PAB `Pixhawk6X_Carrier_Module` footprint rotated -90 deg\n"
        "at the plate centre. It breaks the FMU's own PAB pins out to stock-pinout JST-GH / JST-SH\n"
        "ports: GPS1, GPS2, TELEM1-3, UART4 & I2C, I2C, SPI, FMU Debug, FMU PWM OUT (Mini pinout),\n"
        "RC IN (PPM), CAN1/CAN2 (TJA1051T/3 transceivers with optional 120 ohm termination), a servo\n"
        "VDD input header, 5 V input, and a low-side buzzer driver. **Reference only - not a complete\n"
        "PAB baseboard (no IO MCU, Ethernet PHY, USB, power path/protection/ID EEPROM, 3.3 V regulator,\n"
        "ESD protection or level shifting) and not hardware-validated.**\n")
    finalize_board(out, project, board, paper="A3")
    print("wrote", out.relative_to(ROOT))


# --------------------------------------------------------------------------
# Carrier 4: cm5-avionics-plate (Raspberry Pi CM5 carrier on the Avionics Plate outline)
# --------------------------------------------------------------------------

CM5_TITLE = "CM5 Avionics-Plate carrier - power + socket reference (planning)"
CM5_COMMENTS = [
    "Planning reference: Raspberry Pi CM5 socket site on the Payload Standard Avionics Plate outline",
    "Power (+5V / GND) only - not a complete CM5 carrier; not hardware-validated",
]
CM5_SOCKET_FP = "Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm"      # library: Pixhawk6X (this repo)
CM5_SOCKET_POS = {"A": (93.0, 112.5), "B": (127.0, 112.5)}       # board coords; plate (-17, -2.5) / (+17, -2.5)
CM5_SOCKET_ROT = 180.0
# 4x M2.5 mounting holes: module pattern 33 x 48 mm inset 3.5 mm from the 40 x 55 mm module edges
CM5_HOLES = [(126.5, 86.0), (93.5, 86.0), (126.5, 134.0), (93.5, 134.0)]   # board coords = plate (+16.5,+24), (-16.5,+24), (+16.5,-24), (-16.5,-24)
CM5_J3 = (52.0, 148.0)          # 5 V power input header (2x02 2.54 mm)
CM5_C1 = (48.5, 136.0)          # 10 uF 0805, rotated 180 so pin 1 (right pad) faces the +5V bus
CM5_C2 = (48.5, 131.0)          # 100 nF 0603, rotated 180
CM5_P5_TAP = (91.46, 119.9)     # J1 pad 87 (+5V, CM5 pin 87)


def load_cm5_pins() -> dict[int, tuple[str, str, str]]:
    """CM5 pin number -> (connector A/B, signal, description) from reference/cm5_pinout.csv."""
    rows = {}
    with (ROOT / "reference" / "cm5_pinout.csv").open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows[int(row["pin"])] = (row["connector"].strip(), row["signal"].strip(), row["description"].strip())
    return rows


def cm5_socket_symbol(name: str, conn: str, pins: dict[int, tuple[str, str, str]]):
    """Build a 100-pin schematic symbol node (odd pads left, even pads right, 50 rows)."""
    from generate_kicad_assets import Symbol as LibSymbol, row_ys
    ys = row_ys(50, [], 2.54)
    body_half_w, pin_x = 38.10, 43.18
    body_half_h = ys[0] + 2.54
    off = 0 if conn == "A" else 100
    desc = (f"Raspberry Pi CM5 100-pin board-to-board socket ({conn}): footprint pads 1..100 match CM5 pins "
            f"{off + 1}..{off + 100}; odd pads on the left, even pads on the right. Pair with {LIB}:{CM5_SOCKET_FP}. "
            f"Planning reference only - verify against the official CM5 mechanical drawing / IO board files.")
    sym = LibSymbol(name, "J", f"{LIB}:{CM5_SOCKET_FP}", desc, body_half_w, body_half_h)
    for i, y in enumerate(ys):
        odd, even = 2 * i + 1, 2 * i + 2
        nm_o = pins[off + odd][1] or "~"
        nm_e = pins[off + even][1] or "~"
        sym.pin(str(odd), nm_o, "left", -pin_x, y)
        sym.pin(str(even), nm_e, "right", +pin_x, y)
    return sym


def build_cm5_schematic(project: str, root_uuid: str):
    pins = load_cm5_pins()
    sch = make_schematic(
        project, "A3", CM5_TITLE,
        [
            "Planning reference carrier for the Raspberry Pi Compute Module 5 (CM5) on the Payload Standard Avionics Plate outline:",
            "210 x 210 mm rounded 45 deg diamond, R5 tips, two wire cut-outs, four 3.0 mm NPTH M3 cardinal holes, 3.0 mm reference PCB.",
            "CM5 socket site at the plate centre: 2x 100-pin DF40HC(3.0)-100DS-0.4V sockets (J1 pins 1-100, J2 pins 101-200), 4x M2.5 NPTH",
            "holes on the 33 x 48 mm module pattern (inset 3.5 mm from the 40 x 55 mm module edge), +5V on J1 pins 77/79/81/83/85/87, all GND pins.",
            "POWER + SOCKET PLACEMENT ONLY - not a complete CM5 carrier, not hardware-validated. See the notes on this sheet and docs/kicad.md.",
        ],
        [], root_uuid, CM5_COMMENTS,
    )
    sch.embed_std("Connector_Generic", "Conn_02x02_Odd_Even")
    sch.embed_std("Device", "C")
    sch.embed_std("Mechanical", "MountingHole")

    for conn, ref, sx, sy in (("A", "J1", 120.65, 109.22), ("B", "J2", 250.19, 109.22)):
        name = f"CM5_Socket_{conn}"
        lib_id = f"CM5:{name}"
        sym = cm5_socket_symbol(name, conn, pins)
        sch.embed(kicad_sexp.parse(sym.render()), lib_id)
        off = 0 if conn == "A" else 100
        sp = sch.pins(lib_id)
        for pad_num in range(1, 101):
            cm5pin = off + pad_num
            sig = pins[cm5pin][1]
            px, py, _ang = sp[str(pad_num)]
            x, y = sx + px, sy - py
            if sig == "GND":
                stub_and_label(sch, lib_id, sx, sy, str(pad_num), "GND", f"{ref}-{pad_num}")
            elif sig == "5V_IN":
                stub_and_label(sch, lib_id, sx, sy, str(pad_num), "+5V", f"{ref}-{pad_num}")
            else:
                sch.no_connect(x, y, f"{ref}-{pad_num}")
        desc = (f"CM5 100-pin socket {conn} (pads 1..100 = CM5 pins {off + 1}..{off + 100}); "
                f"footprint {LIB}:{CM5_SOCKET_FP} rotated 180 deg on the carrier")
        sch.symbol(lib_id, sx, sy, ref, f"CM5_SOCKET_{conn}", f"{LIB}:{CM5_SOCKET_FP}", desc,
                   [str(k) for k in range(1, 101)], ref_at=(sx, sy - 68.0), val_at=(sx, sy + 68.0))

    # 5 V input header 2x02 + bulk/decoupling caps
    jx, jy = 340.36, 66.04
    j_lib = "Connector_Generic:Conn_02x02_Odd_Even"
    stub_and_label(sch, j_lib, jx, jy, "1", "+5V", "j3-1")
    stub_and_label(sch, j_lib, jx, jy, "2", "+5V", "j3-2")
    stub_and_label(sch, j_lib, jx, jy, "3", "GND", "j3-3")
    stub_and_label(sch, j_lib, jx, jy, "4", "GND", "j3-4")
    sch.symbol(j_lib, jx, jy, "J3", "5V_IN", "Connector_PinHeader_2.54mm:PinHeader_2x02_P2.54mm_Vertical",
               "CM5 +5V power input header: pins 1,2 = +5V; pins 3,4 = GND", ["1", "2", "3", "4"],
               ref_at=(jx + 1.27, jy - 6.0), val_at=(jx + 1.27, jy + 6.5))
    c_lib = "Device:C"
    c1x, c1y = 340.36, 92.71
    stub_and_label(sch, c_lib, c1x, c1y, "1", "+5V", "c1-1")
    stub_and_label(sch, c_lib, c1x, c1y, "2", "GND", "c1-2")
    sch.symbol(c_lib, c1x, c1y, "C1", "10uF", "Capacitor_SMD:C_0805_2012Metric",
               "10 uF 0805 bulk capacitor on the CM5 +5V input", ["1", "2"],
               ref_at=(c1x + 2.6, c1y - 2.5), val_at=(c1x + 2.6, c1y + 2.5))
    c2x, c2y = 340.36, 111.76
    stub_and_label(sch, c_lib, c2x, c2y, "1", "+5V", "c2-1")
    stub_and_label(sch, c_lib, c2x, c2y, "2", "GND", "c2-2")
    sch.symbol(c_lib, c2x, c2y, "C2", "100nF", "Capacitor_SMD:C_0603_1608Metric",
               "100 nF 0603 decoupling capacitor on the CM5 +5V input", ["1", "2"],
               ref_at=(c2x + 2.6, c2y - 2.5), val_at=(c2x + 2.6, c2y + 2.5))

    add_mounting_holes(sch, [(26.67, 250.19), (44.45, 250.19), (62.23, 250.19), (80.01, 250.19)],
                       value="MountingHole_2.7mm_M2.5", footprint="MountingHole:MountingHole_2.7mm_M2.5",
                       description="M2.5 non-plated mounting hole (2.7 mm) for the CM5 module", start=1)
    add_mounting_holes(sch, [(26.67, 266.70), (44.45, 266.70), (62.23, 266.70), (80.01, 266.70)],
                       value="MountingHole_3.0mm", footprint=f"{LIB}:Pixhawk6X_MountingHole_M3_NPTH",
                       description="3.0 mm NPTH mounting hole at an Avionics Plate cardinal point", start=5)
    notes = [
        ("WHAT THIS BOARD IS (PLANNING REFERENCE)", 1.25, 0.18, True),
        ("Payload Standard Avionics Plate outline (AVP-M-001..006) with a Raspberry Pi CM5 socket site at the plate centre.", 1.0, 0.14, False),
        ("CM5 module outline (reference): 40 x 55 mm; 4x M2.5 mounting holes on a 33 x 48 mm pattern, inset 3.5 mm.", 1.0, 0.14, False),
        ("J1 / J2: two 100-pin 0.4 mm board-to-board sockets (DF40HC(3.0)-100DS-0.4V, 3.0 mm stack, Amphenol 10164227", 1.0, 0.14, False),
        ("class) at plate (-17.0, -2.5) mm and (+17.0, -2.5) mm (34 mm apart, 3 mm from the module's 40 mm edges).", 1.0, 0.14, False),
        ("J1 = CM5 pins 1-100 (top connector), J2 = CM5 pins 101-200 (bottom connector); odd pads left, even right.", 1.0, 0.14, False),
        ("+5V (4.75-5.25 V) enters on J3 (pins 1,2 = +5V; 3,4 = GND) and feeds J1 pins 77/79/81/83/85/87 through a 1.0 mm bus;", 1.0, 0.14, False),
        ("C1 10 uF 0805 and C2 100 nF 0603 decouple the input. All 51 GND pins, J3 GND and the caps return to GND pours.", 1.0, 0.14, False),
        ("F.Cu tracks + pour, B.Cu solid GND plane (tied through the J3 ground pins). 3.0 mm reference PCB thickness.", 1.0, 0.14, False),
        ("", 1.0, 0.14, False),
        ("NOT IMPLEMENTED / LIMITS", 1.25, 0.18, True),
        ("No 3.3 V / 1.8 V rails, no GPIO, Ethernet, USB, HDMI, PCIe, SD, camera/display, fan or control signals; no CM5 ID", 1.0, 0.14, False),
        ("EEPROM, no power sequencing/enable (PMIC_Enable, nRPIBOOT, WL_nDisable, etc.), no power protection and no ESD", 1.0, 0.14, False),
        ("protection. GPIO_VREF / CM5_3.3V are not connected. Only the +5V and GND pins of the two sockets are used.", 1.0, 0.14, False),
        ("Socket positions come from the Raspberry Pi CM5 IO Board KiCad composite footprint (RP-008099-DD-1) and the CM5", 1.0, 0.14, False),
        ("datasheet; the socket footprint is this repo's own DF40HC(3.0)-100DS land pattern (no MP pads). Verify the full", 1.0, 0.14, False),
        ("mechanical drawing, stacking height (1.5 mm / 4.0 mm), standoffs and pin 1 against the official CM5 design files", 1.0, 0.14, False),
        ("before using this for anything real. Upstream reference: FortneyManufacturingLLC/CM4-CM5-Universal-Carrier.", 1.0, 0.14, False),
    ]
    ty = 140.0
    for text, size, th, bold in notes:
        if text:
            sch.text(text, 331.5, ty, size, th, bold=bold)
        ty += 3.6 if size < 1.2 else 3.9
    return sch


def build_cm5_avionics_plate() -> None:
    """Planning reference: CM5 socket site + 5 V feed on the Payload Standard Avionics Plate outline."""
    project = "cm5-avionics-plate"
    out = CARRIERS / project
    root_uuid = "b1a0c3d4-1111-4a1b-9c04-000000000004"
    pins = load_cm5_pins()
    sym_nodes = [cm5_socket_symbol(f"CM5_Socket_{conn}", conn, pins).render() for conn in ("A", "B")]
    (KICAD / "CM5.kicad_sym").write_text(
        "(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n"
        + "\n".join(sym_nodes) + "\n)\n", encoding="utf-8", newline="\n")
    sch = build_cm5_schematic(project, root_uuid)
    out.mkdir(parents=True, exist_ok=True)
    sch_path = out / f"{project}.kicad_sch"
    sch_path.write_text(sch.render(), encoding="utf-8", newline="\n")
    netlist = schematic_netlist(sch_path)

    board = pcbnew.NewBoard(str(out / f"{project}.kicad_pcb"))
    board.SetCopperLayerCount(2)
    board.GetDesignSettings().SetBoardThickness(mm(AV_THICKNESS))
    add_avionics_plate_outline(board)
    set_title_block(board, CM5_TITLE, "0.1-planning", COMPANY, [
        "Planning reference only - CM5 socket site + 5V/GND on the Payload Standard Avionics Plate outline",
        "Not a complete CM5 carrier; not hardware-validated. See docs/kicad.md",
    ])
    j1 = add_fp(board, PRETTY, CM5_SOCKET_FP, LIB, "J1", "CM5_SOCKET_A", *CM5_SOCKET_POS["A"], ref_visible=False)
    j1.SetOrientationDegrees(CM5_SOCKET_ROT)
    j2 = add_fp(board, PRETTY, CM5_SOCKET_FP, LIB, "J2", "CM5_SOCKET_B", *CM5_SOCKET_POS["B"], ref_visible=False)
    j2.SetOrientationDegrees(CM5_SOCKET_ROT)
    j3 = add_fp(board, STD_FP / "Connector_PinHeader_2.54mm.pretty", "PinHeader_2x02_P2.54mm_Vertical",
                "Connector_PinHeader_2.54mm", "J3", "5V_IN", *CM5_J3)
    c1 = add_fp(board, STD_FP / "Capacitor_SMD.pretty", "C_0805_2012Metric", "Capacitor_SMD", "C1", "10uF", *CM5_C1)
    c1.SetOrientationDegrees(180)
    c2 = add_fp(board, STD_FP / "Capacitor_SMD.pretty", "C_0603_1608Metric", "Capacitor_SMD", "C2", "100nF", *CM5_C2)
    c2.SetOrientationDegrees(180)
    footprints = [j1, j2, j3, c1, c2]
    for i, (hx, hy) in enumerate(CM5_HOLES, start=1):
        footprints.append(add_fp(board, STD_FP / "MountingHole.pretty", "MountingHole_2.7mm_M2.5", "MountingHole",
                                 f"MH{i}", "MountingHole_2.7mm_M2.5", hx, hy, ref_visible=False))
    for i, (px, py) in enumerate(AV_CARDINAL, start=5):
        footprints.append(add_fp(board, PRETTY, "Pixhawk6X_MountingHole_M3_NPTH", LIB, f"MH{i}", "MountingHole_3.0mm",
                                 AV_ORIGIN + px, AV_ORIGIN - py, ref_visible=False))
    assign_pad_nets(board, netlist, footprints)
    gnd_net = board.FindNet("GND")
    v5_net = board.FindNet("+5V")

    # sanity: socket pads must match the official CM5 IO board composite footprint geometry
    for ref, fp, cx, cy in (("J1", j1, *CM5_SOCKET_POS["A"]), ("J2", j2, *CM5_SOCKET_POS["B"])):
        pm = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in fp.Pads()}
        for k in range(1, 101):
            i = (k - 1) // 2
            ex = cx - 1.54 if k % 2 == 1 else cx + 1.54
            ey = cy - 9.8 + 0.4 * i
            ax, ay = pm[str(k)]
            if abs(ax - ex) > 0.002 or abs(ay - ey) > 0.002:
                raise RuntimeError(f"{ref} pad {k} at ({ax:.3f},{ay:.3f}) expected ({ex:.3f},{ey:.3f})")

    # +5V routing on F.Cu: tie bar over J1 pads 77..87, 0.2 mm neck out of pad 87, 1.0 mm bus to J3,
    # 0.4->0.5 mm branches to C1/C2, 0.8 mm tie across J3 pins 1-2.
    tap_x, tap_y = CM5_P5_TAP
    add_track(board, v5_net, pcbnew.F_Cu, [(tap_x, tap_y - 2.0), (tap_x, tap_y)], 0.2, "p5tie")
    add_track(board, v5_net, pcbnew.F_Cu, [(tap_x, tap_y), (88.0, tap_y)], 0.2, "p5neck")
    add_track(board, v5_net, pcbnew.F_Cu, [(88.0, tap_y), (56.0, tap_y)], 1.0, "p5bus")
    add_track(board, v5_net, pcbnew.F_Cu, [(56.0, tap_y), (52.0, tap_y + 4.0)], 1.0, "p5diag")
    add_track(board, v5_net, pcbnew.F_Cu, [(52.0, tap_y + 4.0), (52.0, CM5_J3[1])], 1.0, "p5riser")
    add_track(board, v5_net, pcbnew.F_Cu, [(CM5_J3[0], CM5_J3[1]), (CM5_J3[0] + 2.54, CM5_J3[1])], 0.8, "j3tie")
    c1p = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in c1.Pads()}
    c2p = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in c2.Pads()}
    add_track(board, v5_net, pcbnew.F_Cu, [(52.0, c1p["1"][1]), c1p["1"]], 0.5, "c1br")
    add_track(board, v5_net, pcbnew.F_Cu, [(52.0, c2p["1"][1]), c2p["1"]], 0.5, "c2br")

    add_zone(board, gnd_net, pcbnew.F_Cu, 0.0, 0.0, 220.0, 220.0)
    add_zone(board, gnd_net, pcbnew.B_Cu, 0.0, 0.0, 220.0, 220.0)

    # silkscreen: CM5 module outline (40 x 55 mm at the plate centre), socket labels, title lines
    o = AV_ORIGIN
    outline = [(o - 20.0, o - 27.5), (o + 20.0, o - 27.5), (o + 20.0, o + 27.5), (o - 20.0, o + 27.5)]
    for i in range(4):
        silk_seg = pcbnew.PCB_SHAPE(board)
        silk_seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        silk_seg.SetStart(vec(*outline[i]))
        silk_seg.SetEnd(vec(*outline[(i + 1) % 4]))
        silk_seg.SetLayer(pcbnew.F_SilkS)
        silk_seg.SetWidth(mm(0.15))
        board.Add(silk_seg)
    add_text(board, "CM5 MODULE OUTLINE 40 x 55 mm (REFERENCE)", 110.0, 80.6, 0.85, 0.13)
    add_text(board, "J1 CM5 SOCKET A (PINS 1-100)", 93.0, 140.6, 0.8, 0.12)
    add_text(board, "J2 CM5 SOCKET B (PINS 101-200)", 127.0, 140.6, 0.8, 0.12)
    add_text(board, "CM5 AVIONICS-PLATE CARRIER (REFERENCE - PLANNING)", 110.0, 184.6, 1.25, 0.18)
    add_text(board, "CM5 SITE AT PLATE CENTRE - +5V / GND ONLY - NOT A COMPLETE CM5 CARRIER - NOT HARDWARE-VALIDATED", 110.0, 187.2, 0.66, 0.12)
    add_text(board, "PAYLOAD STANDARD PLATE OUTLINE - SOCKETS J1/J2 DF40HC(3.0)-100DS - SEE docs/kicad.md", 110.0, 189.6, 0.72, 0.12)
    add_text(board, "J3 5V IN (1,2=+5V 3,4=GND)", 63.0, 157.8, 0.85, 0.13)

    write_project_files(
        out, project, CM5_TITLE,
        "# cm5-avionics-plate - CM5 carrier on the Avionics Plate outline (planning reference)\n\n"
        "Generated by `tools/generate_kicad_carriers.py` with KiCad 8's `pcbnew`; see\n"
        "[`docs/kicad.md`](../../../docs/kicad.md) for what this board is and is not.\n\n"
        "PLANNING REFERENCE ONLY. A Raspberry Pi Compute Module 5 socket site on the Payload Standard\n"
        "Avionics Plate outline (210 x 210 mm rounded 45 deg diamond, R5 tips, two wire cut-outs, four\n"
        "3.0 mm NPTH M3 cardinal holes, 3.0 mm reference PCB): two 100-pin 0.4 mm board-to-board sockets\n"
        "(`Pixhawk6X:" + CM5_SOCKET_FP + "`) at plate (-17.0, -2.5) and (+17.0, -2.5) mm\n"
        "(J1 = CM5 pins 1-100, J2 = pins 101-200), four M2.5 NPTH holes on the CM5's 33 x 48 mm module\n"
        "pattern, a 2x02 +5 V input header J3 with C1 10 uF / C2 100 nF, a 1.0 mm +5V bus to J1 pins\n"
        "77/79/81/83/85/87, and F.Cu/B.Cu GND pours (51 GND socket pins). Everything else is unconnected:\n"
        "no 3.3 V / 1.8 V rails, GPIO, Ethernet, USB, HDMI, PCIe, SD, camera/display, ID EEPROM, power\n"
        "sequencing or protection. Socket placement follows the Raspberry Pi CM5 IO Board KiCad files\n"
        "(RP-008099-DD-1) and the CM5 datasheet; not hardware-validated.\n",
        extra_sym_libs=[("CM5", "${KIPRJMOD}/../../CM5.kicad_sym", "Raspberry Pi CM5 socket symbols (planning reference)")])
    finalize_board(out, project, board, paper="A3")
    print("wrote", out.relative_to(ROOT))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=["plain-x1", "plain-pab", "avionics-plate", "cm5-avionics"], action="append",
                    help="build only the named carrier(s); default: all four")
    args = ap.parse_args()
    chosen = set(args.only) if args.only else {"plain-x1", "plain-pab", "avionics-plate", "cm5-avionics"}
    CARRIERS.mkdir(parents=True, exist_ok=True)
    if "plain-x1" in chosen:
        build_plain_x1()
    if "plain-pab" in chosen:
        build_plain_pab()
    if "avionics-plate" in chosen:
        build_avionics_plate()
    if "cm5-avionics" in chosen:
        build_cm5_avionics_plate()


if __name__ == "__main__":
    main()
