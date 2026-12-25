#!/usr/bin/env python3
"""Generate the two reference "plain carrier" KiCad projects for the Pixhawk 6X.

Run with KiCad 8's bundled Python (needs ``pcbnew``)::

    & 'C:\\Program Files\\KiCad\\8.0\\bin\\python.exe' tools/generate_kicad_carriers.py

Writes (re-run after tools/generate_kicad_assets.py; boards are safe to regenerate - UUIDs
are rewritten deterministically, though KiCad's zone filler may jitter a few poured-zone
vertices between runs):

  kicad/carriers/pixhawk6x-plain-x1/   X1-only plain carrier (5 V + GND, routed)
  kicad/carriers/pixhawk6x-plain-pab/  X1+X2 PAB plain carrier (5 V + GND, routed)
  kicad/carriers/pixhawk6x-plain-avionics-plate/  full-PAB carrier shaped as the
      Payload Standard Avionics Plate (210 x 210 mm rounded diamond, wire cut-outs,
      4x M3 cardinal holes, 6X footprint rotated -90 deg so its grounded holes sit on
      the plate's (+/-12.2, +/-15.7) mm access-hole pattern, 3.0 mm reference thickness)

Each project has a ``.kicad_pro``, ``.kicad_sch``, ``.kicad_pcb``, ``fp-lib-table``
(links ../../Pixhawk6X.pretty) and ``sym-lib-table`` (links ../../Pixhawk6X.kicad_sym).

The first two boards are 62 x 46 mm, 2-layer, with the Pixhawk 6X module footprint at
board-local (28.0, 23.0) mm (carrier top view: module microSD slot left, X1 right,
X2 left, pin 1 bottom-right).  Four M3 NPTH corner holes sit at (4,4), (58,4),
(4,42), (58,42).  The only electrical nets are +5V and GND:

  * +5V (VDD_5V_IN, X1 pins 49/51/53/55) is routed from a 2.54 mm header through a
    0.4 mm neck to a 1.0 mm trace (DS-010 asks for >= 1 mm on the 5 V input path)
    and decoupled by C1 = 10 uF 0805 (plus C2 = 100 nF 0603 on plain-pab);
  * GND is a full-board top + bottom ground pour tied together by the PTH holes
    (H1-H4 module holes, J1 GND pins); every X1 GND pad (and every X2 GND pad on
    plain-pab) connects to the pour.

Everything else is deliberately NOT implemented: no power path, protection,
baseboard ID, USB, IO MCU or signal routing.  These are reference plain carriers
demonstrating the footprint placement and power/ground hookup - not complete PAB
baseboards, and not hardware-validated.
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
               in_bom: bool = True) -> None:
        def prop(name: str, val: str, at: tuple[float, float], hide: bool) -> str:
            hide_s = " hide" if hide else ""
            return (f'    (property "{name}" {q(val)} (at {at[0]:.2f} {at[1]:.2f} 0)\n'
                    f'      (effects (font (size 1.27 1.27)){hide_s})\n'
                    f'    )')
        lines = [
            f'  (symbol (lib_id {q(lib_id)}) (at {x:.2f} {y:.2f} 0) (unit 1)',
            f'    (exclude_from_sim no) (in_bom {"yes" if in_bom else "no"}) (on_board yes) (dnp no)',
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
                       description: str = "M3 non-plated mounting hole") -> None:
    """Place MH1..MH4 (Mechanical:MountingHole) so PCB/schematic parity is clean."""
    sch.embed_std("Mechanical", "MountingHole")
    lib_id = "Mechanical:MountingHole"
    for i, (x, y) in enumerate(coords, start=1):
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
            elif str(p.GetNumber()) != "":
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


def write_project_files(project_dir: Path, project: str, title: str, description: str) -> None:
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
    (project_dir / "sym-lib-table").write_text(
        "(sym_lib_table\n  (version 7)\n"
        f"  (lib (name \"{LIB}\")(type \"KiCad\")(uri \"${{KIPRJMOD}}/../../Pixhawk6X.kicad_sym\")(options \"\")"
        "(descr \"Pixhawk 6X PAB carrier symbols (reference, not hardware-validated)\"))\n)\n",
        encoding="utf-8", newline="\n")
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
# Full-PAB schematic shared by pixhawk6x-plain-pab and pixhawk6x-plain-avionics-plate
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
# Carrier 3: pixhawk6x-plain-avionics-plate (Avionics-Plate-shaped plain carrier)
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


def build_plain_avionics_plate() -> None:
    """Power-only carrier on the Payload Standard Avionics Plate outline (210 x 210 mm R5 diamond)."""
    project = "pixhawk6x-plain-avionics-plate"
    out = CARRIERS / project
    root_uuid = "b1a0c3d4-1111-4a1b-9c03-000000000003"

    sch = make_full_pab_schematic(
        project, "Pixhawk 6X Avionics-Plate-shaped plain carrier (reference)",
        [
            "Power-only plain carrier shaped as the Payload Standard Avionics Plate (rounded 45 deg diamond, 210 x 210 mm, R5 tips,",
            "two wire cut-outs, four M3 cardinal holes). U1 = Pixhawk6X_Carrier_Module, rotated -90 deg so its four grounded M2 holes",
            "land on the plate's (+/-12.2, +/-15.7) mm access-hole pattern. Reference PCB thickness 3.0 mm (stack-up TBC).",
        ],
        [
            "J1 pins 1, 2 = +5V -> VDD_5V_IN (X1 pins 49, 51, 53, 55); J1 pins 3, 4 = GND.",
            "GND = all X1 GND pins, all X2 GND pins, H1-H4, J1 pins 3/4, C1.2 and C2.2; poured on F.Cu and B.Cu.",
            "C1 = 10 uF 0805 and C2 = 100 nF 0603 on +5V. 5 V input: 4.9-5.5 V nominal, 6 V absolute maximum.",
            "Outline: 45 deg rounded diamond, 4x R5 tip arcs + 4 edges, bbox 210 x 210 mm (Payload Standard AVP-M-001/-002).",
            "Wire cut-outs: 35 x 15 mm ellipse at plate (0, +80) mm, 50 x 20 mm R5 slot at (0, -55) mm (AVP-M-004/-005).",
            "MH1-MH4: 4x 3.0 mm NPTH at plate (+/-100, 0) and (0, +/-100) mm (AVP-M-006). The plate's 4x O6 access holes",
            "(AVP-M-007) coincide with the 6X's own grounded M2 holes H1-H4 here; the 4x O2 stock-baseboard holes (AVP-M-008) are omitted.",
            "All other X1/X2 pins are no-connect: the X2 signal pads exist on the PCB but carry no nets and no routing.",
            "Reference only - NOT a complete PAB baseboard. Verify pin-1 orientation and fit on a physical 6X first.",
        ],
        root_uuid,
        [
            "Reference plain carrier: Avionics-Plate-shaped PCB, full PAB footprint, 5 V + GND only",
            "Not a complete PAB baseboard; not hardware-validated",
        ],
        [
            ("POWER INPUT (5 V, 6 V MAX)", 322.0, 94.0, 1.3, 0.18),
            ("J1: 1,2 = +5V   3,4 = GND", 322.0, 128.0, 1.05, 0.15),
            ("C1 10uF 0805", 357.0, 145.6, 1.05, 0.15),
            ("C2 100nF 0603", 357.0, 175.6, 1.05, 0.15),
            ("X2 pads carry no nets in this", 322.0, 192.0, 1.05, 0.15),
            ("power-only reference carrier.", 322.0, 195.6, 1.05, 0.15),
            ("PCB: 45 deg rounded diamond, 210 x 210 mm, R5 tips,", 322.0, 206.0, 1.05, 0.15),
            ("3.0 mm reference thickness, 2 wire cut-outs,", 322.0, 209.6, 1.05, 0.15),
            ("6X footprint rotated -90 deg on the plate frame.", 322.0, 213.2, 1.05, 0.15),
            ("MH1-MH4: 3.0 mm NPTH at the 4 cardinal points (non-plated, not in BOM)", 36.0, 250.0, 1.05, 0.15),
        ],
        mh_value="MountingHole_3.0mm", mh_footprint=f"{LIB}:Pixhawk6X_MountingHole_M3_NPTH",
        mh_description="3.0 mm NPTH mounting hole at an Avionics Plate cardinal point",
    )

    out.mkdir(parents=True, exist_ok=True)
    sch_path = out / f"{project}.kicad_sch"
    sch_path.write_text(sch.render(), encoding="utf-8", newline="\n")
    netlist = schematic_netlist(sch_path)

    # ---------------- PCB ----------------
    board = pcbnew.NewBoard(str(out / f"{project}.kicad_pcb"))
    board.SetCopperLayerCount(2)
    board.GetDesignSettings().SetBoardThickness(mm(AV_THICKNESS))
    add_avionics_plate_outline(board)
    set_title_block(board, "Pixhawk 6X Avionics-Plate-shaped plain carrier (reference)", REV, COMPANY,
                    ["Reference only - 5 V/GND power carrier shaped as the Payload Standard Avionics Plate",
                     "210 x 210 mm R5 diamond, 2 wire cut-outs, 3.0 mm PCB ref; J1: 1,2=+5V 3,4=GND; 6 V max"])
    ox, oy = AV_ORIGIN, AV_ORIGIN

    u1 = add_fp(board, PRETTY, "Pixhawk6X_Carrier_Module", LIB, "U1", "Pixhawk6X_Carrier_Module", ox, oy)
    # -90 deg: module +X (X1 side) points to board +Y = plate -Y (towards the slot cut-out);
    # the module's four grounded holes land on the plate's (+/-12.2, +/-15.7) mm pattern.
    u1.SetOrientationDegrees(270)
    j1 = add_fp(board, STD_FP / "Connector_PinHeader_2.54mm.pretty", "PinHeader_2x02_P2.54mm_Vertical",
                "Connector_PinHeader_2.54mm", "J1", "5V_IN", ox + 25.0, oy + 18.0)
    c1 = add_fp(board, STD_FP / "Capacitor_SMD.pretty", "C_0805_2012Metric", "Capacitor_SMD",
                "C1", "10uF", ox + 25.0, oy + 25.0)
    c2 = add_fp(board, STD_FP / "Capacitor_SMD.pretty", "C_0603_1608Metric", "Capacitor_SMD",
                "C2", "100nF", ox + 25.0, oy + 29.0)
    for i, (px, py) in enumerate(AV_CARDINAL, start=1):
        hx, hy = av_xy(px, py)
        add_fp(board, PRETTY, "Pixhawk6X_MountingHole_M3_NPTH", LIB, f"MH{i}", "MountingHole_3.0mm",
               hx, hy, ref_visible=False)

    assign_pad_nets(board, netlist, [u1, j1, c1, c2])
    gnd_net = board.FindNet("GND")
    v5_net = board.FindNet("+5V")

    x1_pads = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in u1.Pads()}
    p49, p51, p53, p55 = (x1_pads[f"X1_{n}"] for n in (49, 51, 53, 55))
    j1_pins = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in j1.Pads()}
    c1_pads = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in c1.Pads()}
    c2_pads = {str(p.GetNumber()): (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in c2.Pads()}
    # Tie bar along the rotated X1 odd column: pins 49..55 sit side by side along board X.
    add_track(board, v5_net, pcbnew.F_Cu, [p49, p55], 0.2, "tie")
    # 0.4 mm neck leaves pin 51 towards +Y (outside the DF40 body), turns right (+X) below the
    # X1 pad row and passes between that row (pad edges at y = 122.79) and U1 hole H2
    # (GND, pad top at y = 123.90; gap 0.41 / 0.30 mm), clears H2's pad at x = 124.0, then
    # widens to the 1.0 mm bus up to board x = 131.0 and across to J1 pins 1-2 at y = 128.0.
    neck_y = 123.4
    wide_x = 125.6         # 1.0 mm cap reaches x = 125.1, 1.1 mm clear of H2's pad
    bus_x = ox + 21.0      # 131.0: right of the 6X case envelope
    add_track(board, v5_net, pcbnew.F_Cu, [p51, (p51[0], neck_y), (wide_x, neck_y)], 0.4, "neck")
    add_track(board, v5_net, pcbnew.F_Cu, [(wide_x, neck_y), (bus_x, neck_y), (bus_x, j1_pins["1"][1]),
                                            j1_pins["1"], j1_pins["2"]], 1.0, "bus")
    add_track(board, v5_net, pcbnew.F_Cu, [(bus_x, j1_pins["1"][1]), (bus_x, c2_pads["1"][1])], 0.5, "capdrop")
    add_track(board, v5_net, pcbnew.F_Cu, [(bus_x, c1_pads["1"][1]), c1_pads["1"]], 0.5, "cap0")
    add_track(board, v5_net, pcbnew.F_Cu, [(bus_x, c2_pads["1"][1]), c2_pads["1"]], 0.5, "cap1")
    # Full-board GND pours: the zone rectangle extends past the outline; KiCad clips the fill
    # to the board outline and subtracts the wire cut-outs.
    add_zone(board, gnd_net, pcbnew.F_Cu, 0.0, 0.0, 220.0, 220.0)
    add_zone(board, gnd_net, pcbnew.B_Cu, 0.0, 0.0, 220.0, 220.0)

    # silkscreen notes (plate-frame coordinates via av_xy; clear of cut-outs, pads and courtyards)
    add_text(board, "PIXHAWK 6X AVIONICS-PLATE-SHAPED PLAIN CARRIER (REF)", *av_xy(0.0, -36.0), 1.35, 0.2)
    add_text(board, "POWER + GND ONLY - NOT A COMPLETE PAB BASEBOARD - NOT HARDWARE-VALIDATED", *av_xy(0.0, -40.6), 0.95, 0.14)
    add_text(board, "PAYLOAD STANDARD AVIONICS PLATE OUTLINE (REF)", *av_xy(0.0, 30.0), 1.2, 0.18)
    add_text(board, "ROUNDED DIAMOND 210 x 210 R5 - WIRE CUTOUTS KEPT - 6X ROTATED -90 DEG", *av_xy(0.0, 26.2), 0.9, 0.13)
    add_text(board, "J1: 1,2=+5V  3,4=GND", *av_xy(37.0, -14.0), 1.0, 0.15)
    add_text(board, "5V IN 6V MAX", *av_xy(37.0, -17.2), 1.0, 0.15)

    write_project_files(
        out, project, "Pixhawk 6X Avionics-Plate-shaped plain carrier (reference)",
        "# pixhawk6x-plain-avionics-plate - Avionics-Plate-shaped plain carrier (reference)\n\n"
        "Generated by `tools/generate_kicad_carriers.py` with KiCad 8's `pcbnew`; see\n"
        "[`docs/kicad.md`](../../../docs/kicad.md) for what this board is and is not.\n\n"
        "Power-only plain carrier on the Payload Standard Avionics Plate outline: 45 deg rounded\n"
        "diamond 210 x 210 mm with R5 tips, two wire cut-outs (35 x 15 mm ellipse at plate\n"
        "(0, +80) mm; 50 x 20 mm R5 slot at (0, -55) mm), four 3.0 mm NPTH M3 cardinal holes at\n"
        "(+/-100, 0) and (0, +/-100) mm, and the full-PAB `Pixhawk6X_Carrier_Module` footprint at\n"
        "the plate centre rotated -90 deg so its four grounded M2 holes sit on the plate's\n"
        "(+/-12.2, +/-15.7) mm access-hole pattern. 3.0 mm reference PCB thickness (stack-up\n"
        "TBC). 5 V input on J1 (pins 1,2 = +5V; pins 3,4 = GND), C1 10 uF 0805, C2 100 nF 0603,\n"
        "GND pours on F.Cu and B.Cu. All signal pins are no-connect. **Reference only - not a\n"
        "complete PAB baseboard; not hardware-validated.**\n")
    finalize_board(out, project, board, paper="A3")
    print("wrote", out.relative_to(ROOT))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=["plain-x1", "plain-pab", "plain-avionics-plate"], action="append",
                    help="build only the named carrier(s); default: all three")
    args = ap.parse_args()
    chosen = set(args.only) if args.only else {"plain-x1", "plain-pab", "plain-avionics-plate"}
    CARRIERS.mkdir(parents=True, exist_ok=True)
    if "plain-x1" in chosen:
        build_plain_x1()
    if "plain-pab" in chosen:
        build_plain_pab()
    if "plain-avionics-plate" in chosen:
        build_plain_avionics_plate()


if __name__ == "__main__":
    main()
