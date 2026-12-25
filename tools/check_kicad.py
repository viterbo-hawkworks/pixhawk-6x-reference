#!/usr/bin/env python3
"""Validate the Pixhawk 6X KiCad library and the two reference plain carriers.

Run with KiCad 8's bundled Python (needs ``pcbnew`` and ``kicad-cli``)::

    & 'C:\\Program Files\\KiCad\\8.0\\bin\\python.exe' tools/check_kicad.py

Checks
------
* Every ``kicad/Pixhawk6X.pretty`` footprint loads through ``pcbnew``.
* The two Hirose DF40HC(3.0) receptacle footprints have the exact Hirose
  recommended land pattern (0.70 x 0.20 mm pads, 0.40 mm pitch, columns at
  x = +/-1.54 mm, terminal span 19.6 / 9.6 mm), in carrier top view: pin 1 at the
  bottom (+Y), odd pins up the +X column, even pins up the -X column.
* The composite module footprints place X1 at (+10.90, 0) and X2 at (-15.00, 0)
  relative to the module PCB centre, the four grounded M2 holes at the geometry
  positions negated from Y-up to KiCad's Y-down frame, and the courtyard at the
  38.8 x 31.8 mm case envelope + 0.25 mm.  Pad positions are cross-checked against
  reference/pab_module_geometry.json and the pad counts against the pinout CSVs.
* ``kicad/Pixhawk6X.kicad_sym`` has X1, X2, the two composite module symbols and the
  mounting-hole symbol, with pin numbers/names matching the CSVs and matching
  default footprints; ``kicad-cli sym upgrade`` accepts the library.
* For each carrier (kicad/carriers/pixhawk6x-plain-x1, pixhawk6x-plain-pab):
  - ``kicad-cli sch erc --severity-all --exit-code-violations`` reports 0 violations;
  - exported netlist has exactly +5V and GND with the expected members and only
    single-pin ``unconnected-(U1-...)`` nets for the no-connect pins;
  - ``kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations``
    reports 0 violations, 0 unconnected items and 0 schematic-parity issues;
  - pcbnew confirms U1 at (28, 23) mm, the 62 x 46 mm outline, every pad net equal
    to the netlist, 1.0 mm +5V track segments, and filled GND pours on F.Cu/B.Cu.

Writes reports/kicad-validation.json. Exit code 0 = every check passed.
"""
from __future__ import annotations

import csv
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import pcbnew

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
KICAD = REPO / "kicad"
PRETTY = KICAD / "Pixhawk6X.pretty"
CARRIERS = KICAD / "carriers"
REPORT = REPO / "reports" / "kicad-validation.json"
CLI = Path(sys.executable).parent / "kicad-cli.exe"
sys.path.insert(0, str(TOOLS))

import kicad_sexp  # noqa: E402

PITCH, PAD_W, PAD_L, ROW_X = 0.4, 0.2, 0.7, 1.54
V5_PINS = [49, 51, 53, 55]
FP_X1 = "Hirose_DF40HC(3.0)-100DS-0.4V_2x50_P0.4mm"
FP_X2 = "Hirose_DF40HC(3.0)-50DS-0.4V_2x25_P0.4mm"
FP_MODULE = "Pixhawk6X_Carrier_Module"
FP_MODULE_X1 = "Pixhawk6X_Carrier_Module_X1"
FP_HOLE = "Pixhawk6X_MountingHole_M2_Grounded"
FP_HOLE_M3 = "Pixhawk6X_MountingHole_M3_NPTH"
AV_ORIGIN = 110.0          # Avionics-Plate-shaped carrier: plate centre in board coordinates (mm)
# MH1..MH4 board coords (order of the generator's AV_CARDINAL list: plate (100,0), (0,100), (-100,0), (0,-100))
AV_CARDINAL = [(210.0, 110.0), (110.0, 10.0), (10.0, 110.0), (110.0, 210.0)]


class Checker:
    def __init__(self) -> None:
        self.checks: list[dict] = []
        self.failures: list[str] = []

    def check(self, ok: bool, msg: str) -> bool:
        self.checks.append({"ok": bool(ok), "message": msg})
        if not ok:
            self.failures.append(msg)
            print("FAIL", msg)
        return bool(ok)

    def close(self, a: float, b: float, tol: float = 1e-6) -> bool:
        return abs(a - b) <= tol


def load_csv(tag: str) -> dict[int, str]:
    fn = "pab_x1_pinout.csv" if tag == "X1" else "pab_x2_pinout.csv"
    out: dict[int, str] = {}
    with (REPO / "reference" / fn).open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            out[int(row["pin"])] = row["signal"].strip()
    return out


X1_SIG = load_csv("X1")
X2_SIG = load_csv("X2")
X1_GND = sorted(p for p, s in X1_SIG.items() if s == "GND")
X2_GND = sorted(p for p, s in X2_SIG.items() if s == "GND")
GEOM = json.loads((REPO / "reference" / "pab_module_geometry.json").read_text(encoding="utf-8"))


def mm(v_nm: int) -> float:
    return v_nm / 1e6


def pad_map(fp) -> dict[str, list]:
    out: dict[str, list] = {}
    for p in fp.Pads():
        out.setdefault(str(p.GetNumber()), []).append(p)
    return out


def fp_graphics_node(fp_name: str) -> list:
    return kicad_sexp.parse((PRETTY / f"{fp_name}.kicad_mod").read_text(encoding="utf-8"))


def crtyd_extents(fp: dict) -> tuple[float, float, float, float] | None:
    root = fp_graphics_node(fp["name"])
    for rect in kicad_sexp.children(root, "fp_rect"):
        layer = kicad_sexp.child(rect, "layer")
        if layer and str(layer[1]) == "F.CrtYd":
            s, e = kicad_sexp.child(rect, "start"), kicad_sexp.child(rect, "end")
            x0, y0, x1, y1 = sorted((float(s[1]), float(e[1])))[0], sorted((float(s[2]), float(e[2])))[0], \
                sorted((float(s[1]), float(e[1])))[1], sorted((float(s[2]), float(e[2])))[1]
            return x0, y0, x1, y1
    return None


def check_df40(c: Checker, tag: str, fp_name: str, pins: int, span_b: float, body_len: float,
               sig: dict[int, str]) -> dict[str, tuple[float, float]]:
    fp = pcbnew.FootprintLoad(str(PRETTY), fp_name)
    if not c.check(fp is not None, f"{fp_name}: loads via pcbnew.FootprintLoad"):
        return {}
    pads = pad_map(fp)
    c.check(len(pads) == pins and all(len(v) == 1 for v in pads.values())
            and sorted(pads, key=int) == [str(n) for n in range(1, pins + 1)],
            f"{fp_name}: {pins} single pads numbered 1..{pins}")
    rows = pins // 2
    positions: dict[str, tuple[float, float]] = {}
    ok_all = True
    for k in range(rows):
        y = span_b / 2.0 - PITCH * k
        for num, x in ((2 * k + 1, +ROW_X), (2 * k + 2, -ROW_X)):
            p = pads.get(str(num), [None])[0]
            if p is None:
                ok_all = False
                continue
            px, py = mm(p.GetPosition().x), mm(p.GetPosition().y)
            positions[str(num)] = (px, py)
            good = (c.close(px, x) and c.close(py, y)
                    and c.close(mm(p.GetSize().x), PAD_L) and c.close(mm(p.GetSize().y), PAD_W)
                    and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
                    and p.GetShape() == pcbnew.PAD_SHAPE_ROUNDRECT
                    and p.IsOnLayer(pcbnew.F_Cu) and p.IsOnLayer(pcbnew.F_Mask) and p.IsOnLayer(pcbnew.F_Paste))
            ok_all = ok_all and good
    c.check(ok_all, f"{fp_name}: all pads 0.70 x 0.20 mm on 0.40 mm pitch, columns x = +/-1.54 mm, "
                    f"terminal span {span_b} mm, F.Cu/F.Mask/F.Paste, pin 1 bottom-right (+X, +Y)")
    c.check(positions.get("1") is not None and c.close(positions["1"][1], span_b / 2.0)
            and positions["1"][0] > 0 and positions["2"][0] < 0
            and positions[f"{2 * rows - 1}"][1] < 0,
            f"{fp_name}: carrier top view orientation - pin 1 at bottom (+Y, right column), odd pins run up +X, even pins up -X")
    crt = crtyd_extents({"name": fp_name})
    want_crt = (-(3.78 / 2 + 0.5), -(body_len / 2 + 0.5), 3.78 / 2 + 0.5, body_len / 2 + 0.5)
    c.check(crt is not None and all(c.close(a, b, 1e-4) for a, b in zip(crt, want_crt)),
            f"{fp_name}: F.CrtYd is 4.78 x {body_len + 1.0:.1f} mm (+/-2.39, +/-{body_len / 2 + 0.5:.1f})")
    text = (PRETTY / f"{fp_name}.kicad_mod").read_text(encoding="utf-8")
    c.check("Hirose DF40 catalog" in text and "verify" in text.lower(),
            f"{fp_name}: description cites the Hirose land pattern and the verification caveat")
    return positions


def check_footprints(c: Checker) -> dict:
    x1 = check_df40(c, "X1", FP_X1, 100, 19.6, 22.6, X1_SIG)
    x2 = check_df40(c, "X2", FP_X2, 50, 9.6, 12.6, X2_SIG)

    # --- composite / module footprints ---
    holes = GEOM["mounting_holes"]
    hx, hy = holes["pattern_x"] / 2.0, holes["pattern_y"] / 2.0
    # geometry JSON is Y-up; KiCad footprint frame is Y-down. H1..H4 = TL, TR, BL, BR on screen.
    want_holes = {"H1": (-hx, -hy), "H2": (+hx, -hy), "H3": (-hx, +hy), "H4": (+hx, +hy)}
    env = GEOM["case_envelope"]
    pcb = GEOM["module_pcb"]
    cx1 = GEOM["connectors"]["X1"]["centre"][0]
    cx2 = GEOM["connectors"]["X2"]["centre"][0]
    want_crt = (-(env["width"] / 2 + 0.25), -(env["height"] / 2 + 0.25),
                env["width"] / 2 + 0.25, env["height"] / 2 + 0.25)

    summary = {"X1": FP_X1, "X2": FP_X2, "holes": {k: list(v) for k, v in want_holes.items()},
               "module_pcb_mm": [pcb["width"], pcb["height"]],
               "case_envelope_mm": [env["width"], env["height"]]}
    for fp_name, full in ((FP_MODULE, True), (FP_MODULE_X1, False)):
        fp = pcbnew.FootprintLoad(str(PRETTY), fp_name)
        if not c.check(fp is not None, f"{fp_name}: loads via pcbnew.FootprintLoad"):
            continue
        pads = pad_map(fp)
        names = [f"X1_{n}" for n in range(1, 101)]
        if full:
            names += [f"X2_{n}" for n in range(1, 51)]
        hole_names = ["H1", "H2", "H3", "H4"]
        c.check(sorted(pads) == sorted(names + hole_names) and all(len(v) == 1 for v in pads.values()),
                f"{fp_name}: pads = {'X1_1..X1_100, X2_1..X2_50' if full else 'X1_1..X1_100'} + H1..H4 "
                f"({len(pads)} pads)")
        # connector pads = standalone footprint pads shifted by the connector centre
        ok1 = ok2 = True
        for n in range(1, 101):
            px, py = mm(pads[f"X1_{n}"][0].GetPosition().x), mm(pads[f"X1_{n}"][0].GetPosition().y)
            lx, ly = x1[str(n)]
            ok1 = ok1 and c.close(px, cx1 + lx, 1e-4) and c.close(py, ly, 1e-4)
        if full:
            for n in range(1, 51):
                px, py = mm(pads[f"X2_{n}"][0].GetPosition().x), mm(pads[f"X2_{n}"][0].GetPosition().y)
                lx, ly = x2[str(n)]
                ok2 = ok2 and c.close(px, cx2 + lx, 1e-4) and c.close(py, ly, 1e-4)
        c.check(ok1, f"{fp_name}: X1 pads are the X1 land pattern shifted by ({cx1:+.2f}, 0) mm from the module PCB centre")
        if full:
            c.check(ok2, f"{fp_name}: X2 pads are the X2 land pattern shifted by ({cx2:+.2f}, 0) mm from the module PCB centre")
        okh = True
        for hn, (ex, ey) in want_holes.items():
            p = pads[hn][0]
            px, py = mm(p.GetPosition().x), mm(p.GetPosition().y)
            okh = okh and (c.close(px, ex, 1e-4) and c.close(py, ey, 1e-4)
                           and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                           and c.close(mm(p.GetSize().x), holes["pad_diameter"], 1e-4)
                           and c.close(mm(p.GetSize().y), holes["pad_diameter"], 1e-4)
                           and c.close(mm(p.GetDrillSize().x), holes["drill"], 1e-4))
        c.check(okh, f"{fp_name}: H1..H4 PTH grounded holes {holes['drill']} mm drill / {holes['pad_diameter']} mm pad "
                     f"at (+/-{hx}, +/-{hy}) mm (geometry JSON Y negated; holes inside the {pcb['width']} x {pcb['height']} mm PCB)")
        crt = crtyd_extents({"name": fp_name})
        c.check(crt is not None and all(c.close(a, b, 1e-4) for a, b in zip(crt, want_crt)),
                f"{fp_name}: F.CrtYd = {env['width']} x {env['height']} mm case envelope + 0.25 mm "
                f"({want_crt[0]}..{want_crt[2]} x {want_crt[1]}..{want_crt[3]} mm)")
        # Dwgs.User dashed case envelope
        root = fp_graphics_node(fp_name)
        ex, ey = env["width"] / 2.0, env["height"] / 2.0
        dwgs = []
        for line in kicad_sexp.children(root, "fp_line"):
            layer = kicad_sexp.child(line, "layer")
            if layer and str(layer[1]) == "Dwgs.User":
                s, e = kicad_sexp.child(line, "start"), kicad_sexp.child(line, "end")
                dwgs.append((float(s[1]), float(s[2]), float(e[1]), float(e[2])))
        want_edges = {frozenset({(-ex, -ey), (ex, -ey)}), frozenset({(ex, -ey), (ex, ey)}),
                      frozenset({(ex, ey), (-ex, ey)}), frozenset({(-ex, ey), (-ex, -ey)})}
        got_edges = {frozenset({(a, b), (c_, d)}) for a, b, c_, d in dwgs}
        c.check(got_edges == want_edges, f"{fp_name}: dashed Dwgs.User box marks the {env['width']} x {env['height']} mm case envelope")
        summary[fp_name] = {"pads": len(pads), "full_pab": full, "x1_centre_mm": cx1, "x2_centre_mm": cx2 if full else None}

    # --- standalone grounded mounting hole ---
    fpm = pcbnew.FootprintLoad(str(PRETTY), FP_HOLE)
    if c.check(fpm is not None, f"{FP_HOLE}: loads via pcbnew.FootprintLoad"):
        pm = pad_map(fpm)
        p = pm.get("H1", [None])[0]
        c.check(p is not None and len(list(fpm.Pads())) == 1 and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                and c.close(mm(p.GetDrillSize().x), holes["drill"], 1e-4)
                and c.close(mm(p.GetSize().x), holes["pad_diameter"], 1e-4),
                f"{FP_HOLE}: single PTH pad H1, {holes['drill']} mm drill / {holes['pad_diameter']} mm pad")
        summary["mounting_hole"] = {"pad": "H1", "drill_mm": holes["drill"], "pad_mm": holes["pad_diameter"]}

    # --- M3 non-plated hole used at the four cardinal points of the Avionics-Plate-shaped carrier ---
    fpm3 = pcbnew.FootprintLoad(str(PRETTY), FP_HOLE_M3)
    if c.check(fpm3 is not None, f"{FP_HOLE_M3}: loads via pcbnew.FootprintLoad"):
        pm3 = pad_map(fpm3)
        p = pm3.get("", [None])[0]
        c.check(p is not None and len(list(fpm3.Pads())) == 1 and p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
                and c.close(mm(p.GetDrillSize().x), 3.0, 1e-4) and c.close(mm(p.GetSize().x), 3.0, 1e-4),
                f"{FP_HOLE_M3}: single NPTH pad, 3.0 mm drill / 3.0 mm (Avionics Plate AVP-M-006 cardinal holes)")
        summary["mounting_hole_m3_npth"] = {"drill_mm": 3.0, "pad_mm": 3.0}
    expected_fps = (FP_X1, FP_X2, FP_MODULE, FP_MODULE_X1, FP_HOLE, FP_HOLE_M3)
    c.check(sorted(p.name for p in PRETTY.glob("*.kicad_mod")) == sorted(f"{n}.kicad_mod" for n in expected_fps),
            "Pixhawk6X.pretty contains exactly the six expected footprints")
    summary["files"] = sorted(p.name for p in PRETTY.glob("*.kicad_mod"))
    return summary


def symbol_info(sym: list) -> tuple[dict[str, tuple[str, str]], str]:
    pins: dict[str, tuple[str, str]] = {}
    footprint = ""
    for prop in kicad_sexp.children(sym, "property"):
        if str(prop[1]) == "Footprint":
            footprint = str(prop[2])
    for sub in kicad_sexp.children(sym, "symbol"):
        for pin in kicad_sexp.children(sub, "pin"):
            name = kicad_sexp.child(pin, "name")
            num = kicad_sexp.child(pin, "number")
            pins[str(num[1])] = (str(name[1]), str(pin[1]))
    return pins, footprint


def check_symbols(c: Checker) -> dict:
    path = KICAD / "Pixhawk6X.kicad_sym"
    root = kicad_sexp.parse(path.read_text(encoding="utf-8"))
    syms = {str(s[1]): s for s in kicad_sexp.children(root, "symbol")}
    expected = ["Pixhawk6X_X1", "Pixhawk6X_X2", "Pixhawk6X_Carrier_Module", "Pixhawk6X_Carrier_Module_X1",
                "Pixhawk6X_MountingHole"]
    c.check(sorted(syms) == sorted(expected), f"Pixhawk6X.kicad_sym defines exactly {', '.join(expected)}")

    info = {}
    for name, sig, pins_n, fp in (("Pixhawk6X_X1", X1_SIG, 100, FP_X1), ("Pixhawk6X_X2", X2_SIG, 50, FP_X2)):
        pins, footprint = symbol_info(syms[name])
        ok = sorted(pins, key=int) == [str(n) for n in range(1, pins_n + 1)]
        ok = ok and all(pins[str(n)][0] == sig[n] for n in range(1, pins_n + 1))
        ok = ok and all(v[1] == "passive" for v in pins.values())
        ok = ok and footprint == f"Pixhawk6X:{fp}"
        c.check(ok, f"{name}: {pins_n} passive pins numbered 1..{pins_n} named from the DS-010 CSV; default footprint Pixhawk6X:{fp}")
        info[name] = {"pins": len(pins), "footprint": footprint}

    for name, full in (("Pixhawk6X_Carrier_Module", True), ("Pixhawk6X_Carrier_Module_X1", False)):
        pins, footprint = symbol_info(syms[name])
        want = {f"X1_{n}": X1_SIG[n] for n in range(1, 101)}
        if full:
            want.update({f"X2_{n}": X2_SIG[n] for n in range(1, 51)})
        want.update({h: "GND" for h in ("H1", "H2", "H3", "H4")})
        ok = (set(pins) == set(want) and all(pins[k][0] == v for k, v in want.items())
              and all(v[1] == "passive" for v in pins.values())
              and footprint == f"Pixhawk6X:{'Pixhawk6X_Carrier_Module' if full else 'Pixhawk6X_Carrier_Module_X1'}")
        c.check(ok, f"{name}: {len(pins)} passive pins "
                    f"({'X1_1..X1_100, X2_1..X2_50, H1..H4' if full else 'X1_1..X1_100, H1..H4'}) "
                    f"with DS-010 signal names; default footprint {footprint}")
        info[name] = {"pins": len(pins), "footprint": footprint}

    pins, footprint = symbol_info(syms["Pixhawk6X_MountingHole"])
    c.check(list(pins) == ["H1"] and pins["H1"][0] == "GND" and pins["H1"][1] == "passive"
            and footprint == f"Pixhawk6X:{FP_HOLE}",
            "Pixhawk6X_MountingHole: passive pin H1 (GND); default footprint Pixhawk6X:" + FP_HOLE)
    info["Pixhawk6X_MountingHole"] = {"pins": 1, "footprint": footprint}

    # KiCad parser smoke test on the library
    with tempfile.TemporaryDirectory(prefix="p6x-sym-") as td:
        out = Path(td) / "Pixhawk6X.kicad_sym"
        r = subprocess.run([str(CLI), "sym", "upgrade", "--force", str(path), "-o", str(out)],
                           capture_output=True, text=True)
        c.check(r.returncode == 0 and out.is_file() and out.stat().st_size > 0,
                "kicad-cli sym upgrade accepts Pixhawk6X.kicad_sym")
    return info


def run_cli(args: list[str]) -> tuple[int, str, str]:
    r = subprocess.run([str(CLI)] + args, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def parse_netlist(text: str) -> dict[str, list[tuple[str, str]]]:
    root = kicad_sexp.parse(text)
    nets: dict[str, list[tuple[str, str]]] = {}
    for net in kicad_sexp.children(kicad_sexp.child(root, "nets"), "net"):
        name = str(kicad_sexp.child(net, "name")[1])
        nodes = []
        for node in kicad_sexp.children(net, "node"):
            nodes.append((str(kicad_sexp.child(node, "ref")[1]), str(kicad_sexp.child(node, "pin")[1])))
        nets[name] = sorted(nodes)
    return nets


def check_carrier(c: Checker, project: str, full: bool, variant: str = "small") -> dict:
    """variant 'small' = 62 x 46 mm plain carriers; 'avionics' = Avionics-Plate-shaped carrier."""
    avionics = variant == "avionics"
    d = CARRIERS / project
    sch_path = d / f"{project}.kicad_sch"
    pcb_path = d / f"{project}.kicad_pcb"
    for fn in (f"{project}.kicad_pro", f"{project}.kicad_sch", f"{project}.kicad_pcb", "fp-lib-table",
               "sym-lib-table", "README.md"):
        c.check((d / fn).is_file(), f"{project}: {fn} exists")

    # ---- ERC / netlist / DRC via kicad-cli --------------------------------
    with tempfile.TemporaryDirectory(prefix=f"p6x-{project}-") as td:
        t = Path(td)
        rc, _, err = run_cli(["sch", "erc", "--format", "json", "--severity-all", "--exit-code-violations",
                              "--output", str(t / "erc.json"), str(sch_path)])
        erc = json.loads((t / "erc.json").read_text(encoding="utf-8"))
        erc_v = [v for sh in erc.get("sheets", []) for v in sh.get("violations", [])]
        c.check(rc == 0 and not erc_v, f"{project}: schematic ERC --severity-all reports 0 violations (got {len(erc_v)})")

        rc, _, err = run_cli(["sch", "export", "netlist", "--format", "kicadsexpr", "--output",
                              str(t / "net.kicad_sexpr"), str(sch_path)])
        c.check(rc == 0, f"{project}: kicad-cli exports the schematic netlist")
        nets = parse_netlist((t / "net.kicad_sexpr").read_text(encoding="utf-8"))

        rc, _, err = run_cli(["pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity",
                              "--exit-code-violations", "--output", str(t / "drc.json"), str(pcb_path)])
        drc = json.loads((t / "drc.json").read_text(encoding="utf-8"))
        viol = drc.get("violations", [])
        unconn = drc.get("unconnected_items", [])
        parity = drc.get("schematic_parity", [])
        c.check(rc == 0 and not viol and not unconn and not parity,
                f"{project}: PCB DRC --severity-all --schematic-parity reports 0 violations, "
                f"0 unconnected items, 0 parity issues (got {len(viol)}/{len(unconn)}/{len(parity)})")

    # ---- expected net members ---------------------------------------------
    want_v5 = {("U1", f"X1_{p}") for p in V5_PINS}
    want_gnd = {("U1", f"X1_{p}") for p in X1_GND} | {("U1", h) for h in ("H1", "H2", "H3", "H4")}
    if full:
        want_v5 |= {("J1", "1"), ("J1", "2"), ("C1", "1"), ("C2", "1")}
        want_gnd |= {("U1", f"X2_{p}") for p in X2_GND} | {("J1", "3"), ("J1", "4"), ("C1", "2"), ("C2", "2")}
    else:
        want_v5 |= {("J1", "1"), ("C1", "1")}
        want_gnd |= {("J1", "2"), ("C1", "2")}
    c.check(set(nets.get("+5V", [])) == want_v5,
            f"{project}: netlist +5V = {len(want_v5)} pins (X1 49/51/53/55 + header + caps)")
    c.check(set(nets.get("GND", [])) == want_gnd,
            f"{project}: netlist GND = {len(want_gnd)} pins ({'all X1+X2 GND pins, ' if full else 'all X1 GND pins, '}H1-H4, header GND, caps)")

    u1_pins = [f"X1_{n}" for n in range(1, 101)] + ([f"X2_{n}" for n in range(1, 51)] if full else []) \
        + ["H1", "H2", "H3", "H4"]
    connected_u1 = {p for _r, p in want_v5 | want_gnd}
    nc_pins = [p for p in u1_pins if p not in connected_u1]
    other_nets = {k: v for k, v in nets.items() if k not in ("+5V", "GND")}
    single_ok = (len(other_nets) == len(nc_pins) and all(len(v) == 1 and v[0][0] == "U1" for v in other_nets.values())
                 and {v[0][1] for v in other_nets.values()} == set(nc_pins)
                 and all(k.startswith("unconnected-(U1-") for k in other_nets))
    c.check(single_ok, f"{project}: every other pin is a single-pin no-connect net "
                       f"({len(other_nets)} nets: X1 67 + {'X2 36' if full else 'no X2'} no-connect pins)")

    # ---- pcbnew structural checks -----------------------------------------
    board = pcbnew.LoadBoard(str(pcb_path))
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    want_fps = {"U1", "J1", "C1", "MH1", "MH2", "MH3", "MH4"} | ({"C2"} if full else set())
    c.check(set(fps) == want_fps, f"{project}: board footprints = {', '.join(sorted(want_fps))}")
    u1 = fps.get("U1")
    u1_name = FP_MODULE if full else FP_MODULE_X1
    u1_xy = (AV_ORIGIN, AV_ORIGIN) if avionics else (28.0, 23.0)
    u1_rot = 270.0 if avionics else 0.0
    ok = (u1 is not None and str(u1.GetFPID().GetLibNickname()) == "Pixhawk6X"
          and str(u1.GetFPID().GetLibItemName()) == u1_name and not u1.IsFlipped()
          and c.close(mm(u1.GetPosition().x), u1_xy[0], 1e-4) and c.close(mm(u1.GetPosition().y), u1_xy[1], 1e-4)
          and c.close((u1.GetOrientationDegrees() - u1_rot) % 360.0, 0.0, 1e-6))
    c.check(ok, f"{project}: U1 = Pixhawk6X:{u1_name} on the top side at board ({u1_xy[0]:.1f}, {u1_xy[1]:.1f}) mm, "
                f"rotation {u1_rot:.0f} deg")

    bb = board.GetBoardEdgesBoundingBox()
    want_w, want_h = (210.0, 210.0) if avionics else (62.0, 46.0)
    # the bounding box includes half the 0.1 mm Edge.Cuts stroke on each side
    c.check(c.close(mm(bb.GetWidth()), want_w, 0.11) and c.close(mm(bb.GetHeight()), want_h, 0.11),
            f"{project}: board outline is {want_w:.0f} x {want_h:.0f} mm (Edge.Cuts bbox {mm(bb.GetWidth()):.2f} x {mm(bb.GetHeight()):.2f} mm "
            f"including the 0.1 mm line width)")
    thickness = board.GetDesignSettings().GetBoardThickness() / 1e6
    want_thickness = 3.0 if avionics else 1.6
    c.check(c.close(thickness, want_thickness, 1e-4), f"{project}: board thickness {thickness:.2f} mm "
                                                       f"({'reference Avionics Plate thickness' if avionics else 'KiCad default'})")

    # mounting-hole footprints
    mh_name = FP_HOLE_M3 if avionics else "MountingHole_3.2mm_M3"
    mh_ok = True
    for i in range(1, 5):
        fp = fps.get(f"MH{i}")
        mh_ok = mh_ok and fp is not None and str(fp.GetFPID().GetLibItemName()) == mh_name
        if fp is not None:
            if avionics:
                ex, ey = AV_CARDINAL[i - 1]
                pads = list(fp.Pads())
                mh_ok = mh_ok and len(pads) == 1 and pads[0].GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
                mh_ok = mh_ok and c.close(mm(fp.GetPosition().x), ex, 1e-4) and c.close(mm(fp.GetPosition().y), ey, 1e-4)
                mh_ok = mh_ok and c.close(mm(pads[0].GetDrillSize().x), 3.0, 1e-4)
            else:
                mh_ok = mh_ok and c.close(mm(fp.GetPosition().x), (4.0, 58.0, 4.0, 58.0)[i - 1], 1e-4) \
                    and c.close(mm(fp.GetPosition().y), (4.0, 4.0, 42.0, 42.0)[i - 1], 1e-4)
    if avionics:
        c.check(mh_ok, f"{project}: MH1-MH4 = {mh_name} NPTH 3.0 mm at plate (+100,0), (0,+100), (-100,0), (0,-100) mm "
                       f"(board (210,110), (110,10), (10,110), (110,210))")
    else:
        c.check(mh_ok, f"{project}: MH1-MH4 = {mh_name} M3 corner holes at (4,4), (58,4), (4,42), (58,42) mm")

    if avionics:
        # --- module grounded holes sit on the plate's (+/-12.2, +/-15.7) mm access-hole pattern ---
        plate_holes = {}
        for hn in ("H1", "H2", "H3", "H4"):
            p = u1.FindPadByNumber(hn)
            px, py = mm(p.GetPosition().x) - AV_ORIGIN, AV_ORIGIN - mm(p.GetPosition().y)
            plate_holes[hn] = (round(px, 3), round(py, 3))
        want_set = {(12.2, 15.7), (12.2, -15.7), (-12.2, 15.7), (-12.2, -15.7)}
        c.check(set(plate_holes.values()) == want_set and plate_holes["H1"] == (12.2, 15.7)
                and plate_holes["H4"] == (-12.2, -15.7),
                f"{project}: with U1 rotated -90 deg, grounded holes H1-H4 land at plate {plate_holes} "
                f"(= the (+/-12.2, +/-15.7) mm pattern of AVP-M-007)")

        # --- Edge.Cuts: 4 tip arcs + 4 edges outline, ellipse loop (72 segments), slot loop (4 lines + 4 arcs) ---
        shapes = [sh for sh in board.GetDrawings() if sh.GetLayer() == pcbnew.Edge_Cuts]
        ellipse_n = slot_n = outer_n = 0
        ellipse_pts: list[tuple[float, float]] = []
        slot_pts: list[tuple[float, float]] = []
        for sh in shapes:
            pts = [(mm(sh.GetStart().x), mm(sh.GetStart().y)), (mm(sh.GetEnd().x), mm(sh.GetEnd().y))]
            if sh.GetShape() == pcbnew.SHAPE_T_ARC:
                pts.append((mm(sh.GetArcMid().x), mm(sh.GetArcMid().y)))
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            if min(xs) >= 85.0 and max(xs) <= 135.0 and min(ys) >= 155.0 and max(ys) <= 175.0:
                slot_n += 1
                slot_pts += pts
            elif min(xs) >= 92.0 and max(xs) <= 128.0 and min(ys) >= 22.0 and max(ys) <= 38.0:
                ellipse_n += 1
                ellipse_pts += pts
            elif min(xs) >= 4.5 and max(xs) <= 215.5 and min(ys) >= 4.5 and max(ys) <= 215.5:
                outer_n += 1
        exs, eys = [p[0] for p in ellipse_pts], [p[1] for p in ellipse_pts]
        sxs, sys_ = [p[0] for p in slot_pts], [p[1] for p in slot_pts]
        c.check(outer_n == 8 and ellipse_n == 72 and slot_n == 8,
                f"{project}: Edge.Cuts = {outer_n} outer items (4 lines + 4 R5 tip arcs), {ellipse_n} ellipse segments, "
                f"{slot_n} slot items (4 lines + 4 R5 arcs)")
        c.check(ellipse_n == 72 and c.close(max(exs) - min(exs), 35.0, 0.01) and c.close(max(eys) - min(eys), 15.0, 0.01)
                and c.close((max(exs) + min(exs)) / 2.0, AV_ORIGIN, 0.01) and c.close((max(eys) + min(eys)) / 2.0, AV_ORIGIN - 80.0, 0.01),
                f"{project}: wire cut-out 1 = 35 x 15 mm ellipse at plate (0, +80) mm (board centre (110, 30))")
        c.check(slot_n == 8 and c.close(max(sxs) - min(sxs), 50.0, 0.01) and c.close(max(sys_) - min(sys_), 20.0, 0.01)
                and c.close((max(sxs) + min(sxs)) / 2.0, AV_ORIGIN, 0.01) and c.close((max(sys_) + min(sys_)) / 2.0, AV_ORIGIN + 55.0, 0.01),
                f"{project}: wire cut-out 2 = 50 x 20 mm R5 slot at plate (0, -55) mm (board centre (110, 165))")

    # every pad net equals the schematic netlist
    net_of = {node: name for name, nodes in nets.items() for node in nodes}
    pad_ok = True
    bad = []
    for ref, fp in fps.items():
        for p in fp.Pads():
            num = str(p.GetNumber())
            if num == "":
                # NPTH mounting holes: no net allowed
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH and p.GetNetname() != "":
                    pad_ok = False
                    bad.append(f"{ref}:NPTH")
                continue
            want = net_of.get((ref, num), "")
            if p.GetNetname() != want:
                pad_ok = False
                bad.append(f"{ref}.{num}: board {p.GetNetname()!r} vs schematic {want!r}")
    c.check(pad_ok, f"{project}: every numbered pad net on the PCB matches the schematic netlist" +
            ("" if pad_ok else f" (first: {bad[:3]})"))

    tracks = list(board.GetTracks())
    v5_tracks = [t for t in tracks if t.GetNetname() == "+5V"]
    widths = sorted({round(mm(t.GetWidth()), 3) for t in v5_tracks})
    min_width = min((mm(t.GetWidth()) for t in tracks), default=0.0)
    c.check(len(v5_tracks) > 0 and max(widths) == 1.0 and min_width >= 0.199,
            f"{project}: +5V routed with 1.0 mm power trace (track widths {widths} mm; board minimum {min_width:.2f} mm >= 0.20 mm)")
    c.check(all(t.GetNetname() in ("+5V",) for t in tracks),
            f"{project}: only +5V has routed tracks; GND is poured ({len(tracks)} track segments)")

    zones = list(board.Zones())
    zinfo = {}
    for z in zones:
        layer_name = "B.Cu" if z.IsOnLayer(pcbnew.B_Cu) else "F.Cu"
        zinfo[layer_name] = {"net": z.GetNetname(), "filled_area_mm2": round(z.GetFilledArea() / 1e12, 1)}
    okz = (len(zones) == 2 and all(z.GetNetname() == "GND" and z.GetFilledArea() > 1e12 for z in zones)
           and set(zinfo) == {"F.Cu", "B.Cu"})
    if avionics:
        # 210 x 210 mm rounded diamond ~ 22,900 mm2 minus the two wire cut-outs (~1,390 mm2);
        # the pour must be clipped to the outline + cut-outs, not fill the 220 x 220 mm zone rectangle.
        okz = okz and all(19000.0 < v["filled_area_mm2"] < 22300.0 for v in zinfo.values())
    zsummary = ", ".join("%s %.1f mm2" % (k, v["filled_area_mm2"]) for k, v in zinfo.items())
    c.check(okz, f"{project}: filled GND pours on F.Cu and B.Cu ({zsummary}"
                 + ("; clipped to the rounded-diamond outline and wire cut-outs" if avionics else "") + ")")

    # expected GND / +5V pads on the board
    gnd_pads = sorted(f"{ref}.{str(p.GetNumber())}" for ref, fp in fps.items() for p in fp.Pads()
                      if p.GetNetname() == "GND")
    v5_pads = sorted(f"{ref}.{str(p.GetNumber())}" for ref, fp in fps.items() for p in fp.Pads()
                     if p.GetNetname() == "+5V")
    c.check(len(gnd_pads) == len(want_gnd) and len(v5_pads) == len(want_v5),
            f"{project}: {len(gnd_pads)} pads on GND, {len(v5_pads)} pads on +5V "
            f"(matches the {len(want_gnd)} / {len(want_v5)} schematic nodes)")

    x1_5v_pads = []
    for n in V5_PINS:
        p = u1.FindPadByNumber(f"X1_{n}")
        x1_5v_pads.append((round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3)))
    if avionics:
        want_5v_pads = [(109.8, 122.44), (110.2, 122.44), (110.6, 122.44), (111.0, 122.44)]
        c.check(x1_5v_pads == want_5v_pads,
                f"{project}: rotated X1 VDD_5V_IN pads 49/51/53/55 at board {x1_5v_pads} "
                f"(side by side along X at y = 110 + 12.44 mm; X1 at the slot-cut-out side of the module)")
    else:
        c.check(x1_5v_pads == [(40.44, 23.2), (40.44, 22.8), (40.44, 22.4), (40.44, 22.0)],
                f"{project}: X1 VDD_5V_IN pads 49/51/53/55 at board {x1_5v_pads} (X1 right of the module centre)")

    board_info = {
        "size_mm": [round(mm(bb.GetWidth()) - 0.1, 3), round(mm(bb.GetHeight()) - 0.1, 3)],
        "thickness_mm": round(thickness, 3),
        "u1": {"footprint": u1_name, "at_mm": [u1_xy[0], u1_xy[1]], "rotation_deg": u1_rot},
        "footprints": sorted(fps),
        "gnd_pads": len(gnd_pads),
        "v5_pads": len(v5_pads),
        "v5_track_widths_mm": widths,
        "track_segments": len(tracks),
        "zones": zinfo,
    }
    if avionics:
        board_info["plate_holes_mm"] = {k: list(v) for k, v in plate_holes.items()}
        board_info["edge_cuts"] = {"outer_items": outer_n, "ellipse_segments": ellipse_n, "slot_items": slot_n}
    return {
        "erc_violations": 0 if erc_v == [] else len(erc_v),
        "drc": {"violations": len(viol), "unconnected_items": len(unconn), "schematic_parity": len(parity)},
        "nets": {"+5V": len(want_v5), "GND": len(want_gnd), "single_pin_unconnected": len(other_nets)},
        "board": board_info,
    }


def _erc_netlist_drc(c: Checker, project: str, sch_path: Path, pcb_path: Path):
    """Run kicad-cli ERC, netlist export and DRC (--schematic-parity); record the three checks."""
    with tempfile.TemporaryDirectory(prefix=f"p6x-{project}-") as td:
        t = Path(td)
        rc, _, err = run_cli(["sch", "erc", "--format", "json", "--severity-all", "--exit-code-violations",
                              "--output", str(t / "erc.json"), str(sch_path)])
        erc = json.loads((t / "erc.json").read_text(encoding="utf-8"))
        erc_v = [v for sh in erc.get("sheets", []) for v in sh.get("violations", [])]
        c.check(rc == 0 and not erc_v, f"{project}: schematic ERC --severity-all reports 0 violations (got {len(erc_v)})")

        rc, _, err = run_cli(["sch", "export", "netlist", "--format", "kicadsexpr", "--output",
                              str(t / "net.kicad_sexpr"), str(sch_path)])
        c.check(rc == 0, f"{project}: kicad-cli exports the schematic netlist")
        nets = parse_netlist((t / "net.kicad_sexpr").read_text(encoding="utf-8")) if rc == 0 else {}

        rc, _, err = run_cli(["pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity",
                              "--exit-code-violations", "--output", str(t / "drc.json"), str(pcb_path)])
        drc = json.loads((t / "drc.json").read_text(encoding="utf-8"))
        viol = drc.get("violations", [])
        unconn = drc.get("unconnected_items", [])
        parity = drc.get("schematic_parity", [])
        c.check(rc == 0 and not viol and not unconn and not parity,
                f"{project}: PCB DRC --severity-all --schematic-parity reports 0 violations, "
                f"0 unconnected items, 0 parity issues (got {len(viol)}/{len(unconn)}/{len(parity)})")
    return erc_v, nets, viol, unconn, parity


def _pad_net_parity(c: Checker, project: str, board, nets: dict) -> bool:
    net_of = {node: name for name, nodes in nets.items() for node in nodes}
    ok, bad = True, []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            num = str(p.GetNumber())
            if num == "":
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH and p.GetNetname() != "":
                    ok = False
                    bad.append(f"{ref}:NPTH")
                continue
            want = net_of.get((ref, num), "")
            if p.GetNetname() != want:
                ok = False
                bad.append(f"{ref}.{num}: board {p.GetNetname()!r} vs schematic {want!r}")
    c.check(ok, f"{project}: every numbered pad net on the PCB matches the schematic netlist" +
            ("" if ok else f" (first: {bad[:3]})"))
    return ok


def _edge_cut_summary(board):
    shapes = [sh for sh in board.GetDrawings() if sh.GetLayer() == pcbnew.Edge_Cuts]
    ellipse_n = slot_n = outer_n = 0
    ellipse_pts: list[tuple[float, float]] = []
    slot_pts: list[tuple[float, float]] = []
    for sh in shapes:
        pts = [(mm(sh.GetStart().x), mm(sh.GetStart().y)), (mm(sh.GetEnd().x), mm(sh.GetEnd().y))]
        if sh.GetShape() == pcbnew.SHAPE_T_ARC:
            pts.append((mm(sh.GetArcMid().x), mm(sh.GetArcMid().y)))
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        if min(xs) >= 85.0 and max(xs) <= 135.0 and min(ys) >= 155.0 and max(ys) <= 175.0:
            slot_n += 1
            slot_pts += pts
        elif min(xs) >= 92.0 and max(xs) <= 128.0 and min(ys) >= 22.0 and max(ys) <= 38.0:
            ellipse_n += 1
            ellipse_pts += pts
        elif min(xs) >= 4.5 and max(xs) <= 215.5 and min(ys) >= 4.5 and max(ys) <= 215.5:
            outer_n += 1
    exs, eys = [p[0] for p in ellipse_pts], [p[1] for p in ellipse_pts]
    sxs, sys_ = [p[0] for p in slot_pts], [p[1] for p in slot_pts]
    return outer_n, ellipse_n, slot_n, exs, eys, sxs, sys_


def _check_plate_outline(c: Checker, project: str, board) -> dict:
    """Common Payload Standard Avionics Plate checks: bbox, thickness, Edge.Cuts, wire cut-outs."""
    bb = board.GetBoardEdgesBoundingBox()
    c.check(c.close(mm(bb.GetWidth()), 210.0, 0.11) and c.close(mm(bb.GetHeight()), 210.0, 0.11),
            f"{project}: board outline is 210 x 210 mm (Edge.Cuts bbox {mm(bb.GetWidth()):.2f} x {mm(bb.GetHeight()):.2f} mm "
            f"including the 0.1 mm line width)")
    thickness = board.GetDesignSettings().GetBoardThickness() / 1e6
    c.check(c.close(thickness, 3.0, 1e-4), f"{project}: board thickness {thickness:.2f} mm (reference Avionics Plate thickness)")
    outer_n, ellipse_n, slot_n, exs, eys, sxs, sys_ = _edge_cut_summary(board)
    c.check(outer_n == 8 and ellipse_n == 72 and slot_n == 8,
            f"{project}: Edge.Cuts = {outer_n} outer items (4 lines + 4 R5 tip arcs), {ellipse_n} ellipse segments, "
            f"{slot_n} slot items (4 lines + 4 R5 arcs)")
    c.check(ellipse_n == 72 and c.close(max(exs) - min(exs), 35.0, 0.01) and c.close(max(eys) - min(eys), 15.0, 0.01)
            and c.close((max(exs) + min(exs)) / 2.0, AV_ORIGIN, 0.01) and c.close((max(eys) + min(eys)) / 2.0, AV_ORIGIN - 80.0, 0.01),
            f"{project}: wire cut-out 1 = 35 x 15 mm ellipse at plate (0, +80) mm (board centre (110, 30))")
    c.check(slot_n == 8 and c.close(max(sxs) - min(sxs), 50.0, 0.01) and c.close(max(sys_) - min(sys_), 20.0, 0.01)
            and c.close((max(sxs) + min(sxs)) / 2.0, AV_ORIGIN, 0.01) and c.close((max(sys_) + min(sys_)) / 2.0, AV_ORIGIN + 55.0, 0.01),
            f"{project}: wire cut-out 2 = 50 x 20 mm R5 slot at plate (0, -55) mm (board centre (110, 165))")
    return {"edge_cuts": {"outer_items": outer_n, "ellipse_segments": ellipse_n, "slot_items": slot_n}}


def _check_cardinal_holes(c: Checker, project: str, fps: dict, refs: list[str]) -> bool:
    ok = True
    for ref, (ex, ey) in zip(refs, AV_CARDINAL):
        fp = fps.get(ref)
        ok = ok and fp is not None and str(fp.GetFPID().GetLibItemName()) == FP_HOLE_M3
        if fp is not None:
            pads = list(fp.Pads())
            ok = ok and len(pads) == 1 and pads[0].GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
            ok = ok and c.close(mm(fp.GetPosition().x), ex, 1e-4) and c.close(mm(fp.GetPosition().y), ey, 1e-4)
            ok = ok and c.close(mm(pads[0].GetDrillSize().x), 3.0, 1e-4)
    c.check(ok, f"{project}: {refs[0]}-{refs[-1]} = {FP_HOLE_M3} NPTH 3.0 mm at plate (+100,0), (0,+100), (-100,0), (0,-100) mm")
    return ok


def check_avionics_plate(c: Checker) -> dict:
    """pixhawk6x-avionics-plate: 4-layer FMU breakout on the Avionics Plate outline."""
    import avionics_plate_breakout as B
    project = "pixhawk6x-avionics-plate"
    d = CARRIERS / project
    sch_path = d / f"{project}.kicad_sch"
    pcb_path = d / f"{project}.kicad_pcb"
    for fn in (f"{project}.kicad_pro", f"{project}.kicad_sch", f"{project}.kicad_pcb", "fp-lib-table",
               "sym-lib-table", "README.md"):
        c.check((d / fn).is_file(), f"{project}: {fn} exists")

    plan = B.build_plan()
    plan_problems = B.validate_plan(plan)
    c.check(not plan_problems, f"{project}: routing plan (tools/avionics_plate_breakout.py) passes its geometric "
                               f"clearance checks ({len(plan['vias'])} vias, {len(plan['stubs'])} In2 stubs, "
                               f"{len(plan['lanes'])} In1 lanes, {len(plan['columns'])} columns)")

    erc_v, nets, viol, unconn, parity = _erc_netlist_drc(c, project, sch_path, pcb_path)

    # ---- netlist = the plan's NETS + single-pin no-connect nets for unused U1 pads ----
    want = {name: set(nodes) for name, nodes in B.NETS.items()}
    sig_nets = [k for k in nets if not k.startswith("unconnected-(")]
    nets_ok = set(sig_nets) == set(want) and all(set(nets[k]) == want[k] for k in want)
    if not nets_ok:
        diff = [k for k in want if set(nets.get(k, [])) != want[k]]
        c.check(False, f"{project}: netlist nets match the plan (first mismatch: {diff[:3]})")
    else:
        c.check(True, f"{project}: netlist has the plan's {len(want)} nets (including +5V {len(want['+5V'])} pins, "
                      f"GND {len(want['GND'])} pins, FMU_VDD_3V3 {len(want['FMU_VDD_3V3'])} pins, "
                      f"VDD_SERVO {len(want['VDD_SERVO'])} pins, {len(want) - 4} signal nets)")
    used_u1 = {(ref, pin) for nodes in want.values() for ref, pin in nodes if ref == "U1"}
    all_u1 = {("U1", f"X1_{n}") for n in range(1, 101)} | {("U1", f"X2_{n}") for n in range(1, 51)} | {("U1", h) for h in ("H1", "H2", "H3", "H4")}
    nc = {k: v for k, v in nets.items() if k.startswith("unconnected-(")}
    nc_ok = (len(nc) == len(all_u1 - used_u1)
             and all(len(v) == 1 and v[0] in (all_u1 - used_u1) for v in nc.values()))
    c.check(nc_ok, f"{project}: remaining {len(nc)} single-pin no-connect nets are the unused U1 pads "
                   f"({len(used_u1)} of {len(all_u1)} U1 pads are used)")

    # ---- pcbnew structure ----
    board = pcbnew.LoadBoard(str(pcb_path))
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    want_fps = {"U1", "MH1", "MH2", "MH3", "MH4"} | {p["ref"] for p in B.PORTS} | {p["ref"] for p in B.PARTS}
    c.check(set(fps) == want_fps, f"{project}: board footprints = {len(want_fps)} ({', '.join(sorted(want_fps))})")
    layers = board.GetCopperLayerCount()
    c.check(layers == 4, f"{project}: 4 copper layers (F.Cu, In1.Cu, In2.Cu, B.Cu)")
    outline_info = _check_plate_outline(c, project, board)
    _check_cardinal_holes(c, project, fps, ["MH1", "MH2", "MH3", "MH4"])

    # U1 placement and grounded holes
    u1 = fps.get("U1")
    ok_u1 = (u1 is not None and str(u1.GetFPID().GetLibItemName()) == FP_MODULE and not u1.IsFlipped()
             and c.close(mm(u1.GetPosition().x), AV_ORIGIN, 1e-4) and c.close(mm(u1.GetPosition().y), AV_ORIGIN, 1e-4)
             and c.close((u1.GetOrientationDegrees() - 270.0) % 360.0, 0.0, 1e-6))
    c.check(ok_u1, f"{project}: U1 = Pixhawk6X:{FP_MODULE} at board (110, 110) mm, rotation -90 deg")
    plate_holes = {}
    for hn in ("H1", "H2", "H3", "H4"):
        p = u1.FindPadByNumber(hn)
        plate_holes[hn] = (round(mm(p.GetPosition().x) - AV_ORIGIN, 3), round(AV_ORIGIN - mm(p.GetPosition().y), 3))
    c.check(set(plate_holes.values()) == {(12.2, 15.7), (12.2, -15.7), (-12.2, 15.7), (-12.2, -15.7)}
            and plate_holes["H1"] == (12.2, 15.7) and plate_holes["H4"] == (-12.2, -15.7),
            f"{project}: grounded holes H1-H4 land at plate {plate_holes} (AVP-M-007 access-hole pattern)")

    # footprints: ports + parts at the plan's positions / rotations / footprints
    bad_fp = []
    for port in B.PORTS:
        fp = fps.get(port["ref"])
        good = (fp is not None and str(fp.GetFPID().GetLibNickname()) == "Connector_JST"
                and str(fp.GetFPID().GetLibItemName()) == port["fp"]
                and c.close(mm(fp.GetPosition().x), port["x"], 1e-4) and c.close(mm(fp.GetPosition().y), port["y"], 1e-4)
                and c.close((fp.GetOrientationDegrees() - port["rot"]) % 360.0, 0.0, 1e-6))
        if not good:
            bad_fp.append(port["ref"])
        else:
            pm = {str(p.GetNumber()): (mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in fp.Pads()}
            for k in range(1, port["pins"] + 1):
                ex, ey = B.port_pad(port, k)
                ax, ay = pm[str(k)]
                if abs(ax - ex) > 0.002 or abs(ay - ey) > 0.002:
                    bad_fp.append(f"{port['ref']}.{k}")
    c.check(not bad_fp, f"{project}: J2-J14 = Connector_JST footprints at the planned positions/rotations, "
                        f"pad coordinates equal the plan" + ("" if not bad_fp else f" (bad: {bad_fp[:4]})"))
    bad_parts = []
    for part in B.PARTS:
        fp = fps.get(part["ref"])
        good = (fp is not None and str(fp.GetFPID().GetLibItemName()) == part["fp"]
                and str(fp.GetFPID().GetLibNickname()) == part["fp_lib"]
                and c.close(mm(fp.GetPosition().x), part["x"], 1e-4) and c.close(mm(fp.GetPosition().y), part["y"], 1e-4)
                and c.close((fp.GetOrientationDegrees() - part.get("rot", 0)) % 360.0, 0.0, 1e-6))
        if not good:
            bad_parts.append(part["ref"])
        else:
            pm = {str(p.GetNumber()): (round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3)) for p in fp.Pads()}
            for num, (ex, ey) in part["pads"].items():
                ax, ay = pm[num]
                if abs(ax - ex) > 0.002 or abs(ay - ey) > 0.002:
                    bad_parts.append(f"{part['ref']}.{num}")
    c.check(not bad_parts, f"{project}: support parts ({', '.join(p['ref'] for p in B.PARTS)}) at the planned positions, "
                           f"pad coordinates equal the plan" + ("" if not bad_parts else f" (bad: {bad_parts[:4]})"))
    _pad_net_parity(c, project, board, nets)

    # ---- routing: counts and layer discipline ----
    tracks = list(board.GetTracks())
    vias = [t for t in tracks if t.GetClass() == "PCB_VIA"]
    segs = [t for t in tracks if t.GetClass() == "PCB_TRACK"]
    exp_vias = {(n, round(x, 3), round(y, 3)) for n, x, y, _k in plan["vias"]}
    got_vias = {(t.GetNetname(), round(mm(t.GetPosition().x), 3), round(mm(t.GetPosition().y), 3)) for t in vias}
    c.check(got_vias == exp_vias and len(vias) == len(exp_vias),
            f"{project}: {len(vias)} through vias (0.6/0.3 mm) match the plan's tap/junction/column vias")
    via_ok = all(c.close(mm(v.GetWidth()), B.VIA_DIA, 1e-6) and c.close(mm(v.GetDrill()), B.VIA_DRILL, 1e-6)
                 and v.GetViaType() == pcbnew.VIATYPE_THROUGH for v in vias)
    c.check(via_ok, f"{project}: every via is a {B.VIA_DIA:.1f} mm / {B.VIA_DRILL:.1f} mm through via (F.Cu-B.Cu)")

    def layer_segs(layer):
        return [t for t in segs if t.GetLayer() == layer]

    fcu = layer_segs(pcbnew.F_Cu)
    in1 = layer_segs(pcbnew.In1_Cu)
    in2 = layer_segs(pcbnew.In2_Cu)
    bcu = layer_segs(pcbnew.B_Cu)
    c.check(len(fcu) + len(in1) + len(in2) + len(bcu) == len(segs) and not bcu,
            f"{project}: all {len(segs)} track segments are on F.Cu ({len(fcu)}), In1.Cu ({len(in1)}) or In2.Cu ({len(in2)}); "
            f"B.Cu is a solid GND plane")
    in1_h = all(abs(t.GetStart().y - t.GetEnd().y) < 1 and t.GetStart().x != t.GetEnd().x for t in in1)
    in2_v = all(abs(t.GetStart().x - t.GetEnd().x) < 1 and t.GetStart().y != t.GetEnd().y for t in in2)
    c.check(in1_h and in2_v, f"{project}: In1.Cu carries only horizontal lane segments, In2.Cu only vertical stubs/columns")
    exp_in1 = {(n, round(y, 2), round(min(x0, x1), 3), round(max(x0, x1), 3), round(w, 2)) for n, _d, y, x0, x1, w in plan["lanes"]}
    got_in1 = {(t.GetNetname(), round(mm(t.GetStart().y), 2), round(min(mm(t.GetStart().x), mm(t.GetEnd().x)), 3),
                round(max(mm(t.GetStart().x), mm(t.GetEnd().x)), 3), round(mm(t.GetWidth()), 2)) for t in in1}
    c.check(got_in1 == exp_in1, f"{project}: In1.Cu lanes ({len(in1)}) equal the plan (one horizontal lane per net)")
    exp_in2 = {(n, round(x, 2), round(min(y0, y1), 2), round(max(y0, y1), 2), round(w, 2))
               for n, x, y0, y1, w in list(plan["stubs"]) + list(plan["columns"])}
    got_in2 = {(t.GetNetname(), round(mm(t.GetStart().x), 2), round(min(mm(t.GetStart().y), mm(t.GetEnd().y)), 2),
                round(max(mm(t.GetStart().y), mm(t.GetEnd().y)), 2), round(mm(t.GetWidth()), 2)) for t in in2}
    c.check(got_in2 == exp_in2, f"{project}: In2.Cu stubs + columns ({len(in2)}) equal the plan "
                                f"({len(plan['stubs'])} tap stubs + {len(plan['columns'])} columns)")
    widths = sorted({round(mm(t.GetWidth()), 3) for t in segs})
    v5 = [t for t in segs if t.GetNetname() == "+5V"]
    v5_w = sorted({round(mm(t.GetWidth()), 3) for t in v5})
    c.check(max(v5_w) == 1.0 and min(widths) >= 0.199 and max(widths) <= 1.0,
            f"{project}: +5V trunk routed with 1.0 mm lanes/column; all track widths {widths} mm within 0.2-1.0 mm")
    # every non-GND net has copper (track segments and vias)
    nets_with_segs = {t.GetNetname() for t in segs}
    missing = sorted(set(B.NETS) - {"GND"} - nets_with_segs)
    c.check(not missing, f"{project}: every non-GND net has routed copper ({len(B.NETS) - 1} nets)" +
            ("" if not missing else f" (missing: {missing[:5]})"))

    zones = list(board.Zones())
    zinfo = {}
    for z in zones:
        lname = {pcbnew.F_Cu: "F.Cu", pcbnew.B_Cu: "B.Cu"}.get(z.GetLayer(), "?")
        zinfo[lname] = {"net": z.GetNetname(), "filled_area_mm2": round(z.GetFilledArea() / 1e12, 1)}
    okz = (len(zones) == 2 and all(z.GetNetname() == "GND" for z in zones) and set(zinfo) == {"F.Cu", "B.Cu"}
           and all(19000.0 < v["filled_area_mm2"] < 22300.0 for v in zinfo.values()))
    c.check(okz, f"{project}: filled GND pours on F.Cu and B.Cu only, clipped to the outline and cut-outs ("
                 + ", ".join("%s %.1f mm2" % (k, v["filled_area_mm2"]) for k, v in zinfo.items()) + ")")

    u1_name = FP_MODULE
    board_info = {
        "size_mm": [210.0, 210.0], "thickness_mm": 3.0, "copper_layers": 4,
        "u1": {"footprint": u1_name, "at_mm": [AV_ORIGIN, AV_ORIGIN], "rotation_deg": 270.0},
        "footprints": sorted(fps), "plate_holes_mm": {k: list(v) for k, v in plate_holes.items()},
        "lanes": len(in1), "tap_stubs_and_columns": len(in2), "f_cu_segments": len(fcu), "vias": len(vias),
        "track_widths_mm": widths, "zones": zinfo, **outline_info,
    }
    return {
        "erc_violations": len(erc_v), "drc": {"violations": len(viol), "unconnected_items": len(unconn),
                                              "schematic_parity": len(parity)},
        "nets": {k: len(v) for k, v in sorted(want.items())}, "board": board_info,
    }


def check_cm5_plate(c: Checker) -> dict:
    """cm5-avionics-plate: CM5 socket site + 5 V feed on the Avionics Plate outline (planning reference)."""
    project = "cm5-avionics-plate"
    d = CARRIERS / project
    sch_path = d / f"{project}.kicad_sch"
    pcb_path = d / f"{project}.kicad_pcb"
    for fn in (f"{project}.kicad_pro", f"{project}.kicad_sch", f"{project}.kicad_pcb", "fp-lib-table",
               "sym-lib-table", "README.md"):
        c.check((d / fn).is_file(), f"{project}: {fn} exists")
    lib_path = KICAD / "CM5.kicad_sym"
    lib_ok = False
    if c.check(lib_path.is_file(), "kicad/CM5.kicad_sym exists"):
        root = kicad_sexp.parse(lib_path.read_text(encoding="utf-8"))
        names = [str(s[1]) for s in kicad_sexp.children(root, "symbol")]
        lib_ok = names == ["CM5_Socket_A", "CM5_Socket_B"]
        c.check(lib_ok, f"kicad/CM5.kicad_sym defines the two 100-pin CM5 socket symbols ({', '.join(names)})")

    pins = {}
    with (REPO / "reference" / "cm5_pinout.csv").open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            pins[int(row["pin"])] = row["signal"].strip()
    c.check(len(pins) == 200 and sorted(pins) == list(range(1, 201)),
            f"reference/cm5_pinout.csv has all 200 CM5 pins ({sum(1 for v in pins.values() if v == 'GND')} GND, "
            f"{sorted(k for k, v in pins.items() if v == '5V_IN')} = 5V_IN)")

    erc_v, nets, viol, unconn, parity = _erc_netlist_drc(c, project, sch_path, pcb_path)

    want_v5 = {("J3", "1"), ("J3", "2"), ("C1", "1"), ("C2", "1")}
    want_gnd = {("J3", "3"), ("J3", "4"), ("C1", "2"), ("C2", "2")}
    for n in range(1, 201):
        ref, pad = ("J1", str(n)) if n <= 100 else ("J2", str(n - 100))
        if pins[n] == "GND":
            want_gnd.add((ref, pad))
        elif pins[n] == "5V_IN":
            want_v5.add((ref, pad))
    c.check(set(nets.get("+5V", [])) == want_v5,
            f"{project}: netlist +5V = {len(want_v5)} pins (J3 1/2, C1/C2, J1 pins 77/79/81/83/85/87)")
    c.check(set(nets.get("GND", [])) == want_gnd,
            f"{project}: netlist GND = {len(want_gnd)} pins (J3 3/4, C1/C2, all {sum(1 for n in range(1, 201) if pins[n] == 'GND')} GND socket pins)")
    used = want_v5 | want_gnd
    all_pins = {("J1", str(n)) for n in range(1, 101)} | {("J2", str(n)) for n in range(1, 101)}
    other = {k: v for k, v in nets.items() if k not in ("+5V", "GND")}
    nc_ok = (len(other) == len(all_pins - used)
             and all(len(v) == 1 and v[0] in (all_pins - used) for v in other.values())
             and all(k.startswith("unconnected-(J1-") or k.startswith("unconnected-(J2-") for k in other))
    c.check(nc_ok, f"{project}: the other {len(other)} socket pins are single-pin no-connect nets")

    board = pcbnew.LoadBoard(str(pcb_path))
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    want_fps = {"J1", "J2", "J3", "C1", "C2", "MH1", "MH2", "MH3", "MH4", "MH5", "MH6", "MH7", "MH8"}
    c.check(set(fps) == want_fps, f"{project}: board footprints = {len(want_fps)} ({', '.join(sorted(want_fps))})")
    c.check(board.GetCopperLayerCount() == 2, f"{project}: 2 copper layers (F.Cu + B.Cu GND plane)")
    outline_info = _check_plate_outline(c, project, board)
    _check_cardinal_holes(c, project, fps, ["MH5", "MH6", "MH7", "MH8"])

    # M2.5 module holes: plate (+16.5,+24), (-16.5,+24), (+16.5,-24), (-16.5,-24)
    hole_ok = True
    for ref, (plate_x, plate_y) in zip(["MH1", "MH2", "MH3", "MH4"], [(16.5, 24.0), (-16.5, 24.0), (16.5, -24.0), (-16.5, -24.0)]):
        fp = fps.get(ref)
        hole_ok = hole_ok and fp is not None and str(fp.GetFPID().GetLibItemName()) == "MountingHole_2.7mm_M2.5"
        if fp is not None:
            pads = list(fp.Pads())
            hole_ok = hole_ok and len(pads) == 1 and pads[0].GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
            hole_ok = hole_ok and c.close(mm(fp.GetPosition().x), AV_ORIGIN + plate_x, 1e-4) \
                and c.close(mm(fp.GetPosition().y), AV_ORIGIN - plate_y, 1e-4) and c.close(mm(pads[0].GetDrillSize().x), 2.7, 1e-4)
    c.check(hole_ok, f"{project}: MH1-MH4 = MountingHole_2.7mm_M2.5 NPTH at plate (+/-16.5, +/-24) mm "
                     f"(CM5 33 x 48 mm module-hole pattern, inset 3.5 mm from the 40 x 55 mm module edges)")

    # sockets: DF40HC(3.0)-100DS footprint at board (93, 112.5) and (127, 112.5), rotated 180 deg
    socket_ok = True
    for ref, (cx, cy) in (("J1", (93.0, 112.5)), ("J2", (127.0, 112.5))):
        fp = fps.get(ref)
        socket_ok = socket_ok and fp is not None and str(fp.GetFPID().GetLibNickname()) == "Pixhawk6X" \
            and str(fp.GetFPID().GetLibItemName()) == FP_X1 and not fp.IsFlipped()
        if fp is not None:
            socket_ok = socket_ok and c.close(mm(fp.GetPosition().x), cx, 1e-4) and c.close(mm(fp.GetPosition().y), cy, 1e-4) \
                and c.close((fp.GetOrientationDegrees() - 180.0) % 360.0, 0.0, 1e-6)
            pm = {str(p.GetNumber()): (mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in fp.Pads()}
            socket_ok = socket_ok and len(pm) == 100
            for k in range(1, 101):
                i = (k - 1) // 2
                ex = cx - 1.54 if k % 2 == 1 else cx + 1.54
                ey = cy - 9.8 + 0.4 * i
                ax, ay = pm[str(k)]
                if abs(ax - ex) > 0.002 or abs(ay - ey) > 0.002:
                    socket_ok = False
                    break
    c.check(socket_ok, f"{project}: J1 / J2 = Pixhawk6X:{FP_X1} at board (93.0, 112.5) / (127.0, 112.5) mm, rotation 180 deg; "
                        f"pad 1 at (91.46, 102.7) / (125.46, 102.7), 0.4 mm pitch rows to y = 122.3, pad columns +/-1.54 mm "
                        f"(matches the official CM5 IO board composite footprint)")
    # CM5 +5V pads: J1 pads 77..87 odd
    p5 = []
    for k in (77, 79, 81, 83, 85, 87):
        p = fps["J1"].FindPadByNumber(str(k))
        p5.append((round(mm(p.GetPosition().x), 2), round(mm(p.GetPosition().y), 2)))
    c.check(p5 == [(91.46, 117.9), (91.46, 118.3), (91.46, 118.7), (91.46, 119.1), (91.46, 119.5), (91.46, 119.9)],
            f"{project}: J1 +5V pads 77/79/81/83/85/87 at board {p5} (column x = 91.46, y = 117.9..119.9)")
    # J3, C1, C2 positions
    exp_parts = {"J3": ("PinHeader_2x02_P2.54mm_Vertical", 52.0, 148.0, 0.0),
                 "C1": ("C_0805_2012Metric", 48.5, 136.0, 180.0),
                 "C2": ("C_0603_1608Metric", 48.5, 131.0, 180.0)}
    parts_ok = True
    for ref, (fpname, x, y, rot) in exp_parts.items():
        fp = fps.get(ref)
        parts_ok = parts_ok and fp is not None and str(fp.GetFPID().GetLibItemName()) == fpname \
            and c.close(mm(fp.GetPosition().x), x, 1e-4) and c.close(mm(fp.GetPosition().y), y, 1e-4) \
            and c.close((fp.GetOrientationDegrees() - rot) % 360.0, 0.0, 1e-6)
    parts_ok = parts_ok and c.close(mm(fps["C1"].FindPadByNumber("1").GetPosition().x), 49.45, 1e-4) \
        and c.close(mm(fps["C2"].FindPadByNumber("1").GetPosition().x), 49.275, 1e-4)
    c.check(parts_ok, f"{project}: J3 2x02 header at (52, 148) mm, C1 10 uF 0805 at (48.5, 136) mm and C2 100 nF 0603 at "
                      f"(48.5, 131) mm (both rotated 180 deg so their +5V pads face the bus)")
    _pad_net_parity(c, project, board, nets)

    tracks = list(board.GetTracks())
    segs = [t for t in tracks if t.GetClass() == "PCB_TRACK"]
    vias = [t for t in tracks if t.GetClass() == "PCB_VIA"]
    fcu = [t for t in segs if t.GetLayer() == pcbnew.F_Cu]
    other_layer = [t for t in segs if t.GetLayer() != pcbnew.F_Cu]
    c.check(bool(fcu) and not other_layer and all(t.GetNetname() == "+5V" for t in fcu) and not vias,
            f"{project}: all {len(fcu)} track segments are F.Cu +5V; no B.Cu tracks and no vias (GND is poured)")
    widths = sorted({round(mm(t.GetWidth()), 3) for t in fcu})
    c.check(widths == [0.2, 0.5, 0.8, 1.0], f"{project}: +5V routed with {widths} mm widths (1.0 mm bus/riser, 0.8 mm J3 tie, "
                                             f"0.5 mm cap branches, 0.2 mm socket tie bar + neck)")
    zones = list(board.Zones())
    zinfo = {}
    for z in zones:
        lname = {pcbnew.F_Cu: "F.Cu", pcbnew.B_Cu: "B.Cu"}.get(z.GetLayer(), "?")
        zinfo[lname] = {"net": z.GetNetname(), "filled_area_mm2": round(z.GetFilledArea() / 1e12, 1)}
    okz = (len(zones) == 2 and all(z.GetNetname() == "GND" for z in zones) and set(zinfo) == {"F.Cu", "B.Cu"}
           and all(19000.0 < v["filled_area_mm2"] < 22300.0 for v in zinfo.values()))
    c.check(okz, f"{project}: filled GND pours on F.Cu and B.Cu clipped to the outline and cut-outs ("
                 + ", ".join("%s %.1f mm2" % (k, v["filled_area_mm2"]) for k, v in zinfo.items()) + ")")

    board_info = {
        "size_mm": [210.0, 210.0], "thickness_mm": 3.0, "copper_layers": 2, "footprints": sorted(fps),
        "sockets": {"J1": {"at_mm": [93.0, 112.5], "pins": "CM5 1-100"}, "J2": {"at_mm": [127.0, 112.5], "pins": "CM5 101-200"},
                    "footprint": FP_X1, "rotation_deg": 180.0, "pitch_mm": 0.4},
        "module_holes_mm": {"MH1": [16.5, 24.0], "MH2": [-16.5, 24.0], "MH3": [16.5, -24.0], "MH4": [-16.5, -24.0]},
        "v5_pads_mm": [list(x) for x in p5], "track_widths_mm": widths, "f_cu_segments": len(fcu), "zones": zinfo,
        **outline_info,
    }
    return {
        "erc_violations": len(erc_v), "drc": {"violations": len(viol), "unconnected_items": len(unconn),
                                              "schematic_parity": len(parity)},
        "nets": {"+5V": len(want_v5), "GND": len(want_gnd), "single_pin_unconnected": len(other)}, "board": board_info,
    }


def check_carrier_glb(c: Checker) -> dict:
    """Validate models/kicad_carriers.glb (structure + stack-frame bounds)."""
    path = REPO / "models" / "kicad_carriers.glb"
    if not c.check(path.is_file(), "models/kicad_carriers.glb exists"):
        return {}
    data = path.read_bytes()
    magic, version, _length = struct.unpack_from("<4sII", data, 0)
    jlen, jtype = struct.unpack_from("<II", data, 12)
    j = json.loads(data[20:20 + jlen].decode("utf-8"))
    nodes = j.get("nodes", [])
    names = [n.get("name") for n in nodes]
    c.check(magic == b"glTF" and version == 2 and jtype == 0x4E4F534A,
            "kicad_carriers.glb: valid glTF 2 binary")
    c.check(all(names) and len(names) == len(set(names)), "kicad_carriers.glb: node names are present and unique")
    bad = []
    for m in j.get("meshes", []):
        for pr in m["primitives"]:
            pc = j["accessors"][pr["attributes"]["POSITION"]]["count"]
            nc = j["accessors"][pr["attributes"]["NORMAL"]]["count"]
            if pc != nc or pc % 3:
                bad.append(m.get("name"))
    c.check(not bad, "kicad_carriers.glb: every mesh primitive is triangles with one NORMAL per POSITION")

    def bounds(i):
        n = nodes[i]
        mn, mx = [1e18] * 3, [-1e18] * 3
        if "mesh" in n:
            for pr in j["meshes"][n["mesh"]]["primitives"]:
                a = j["accessors"][pr["attributes"]["POSITION"]]
                for k in range(3):
                    mn[k] = min(mn[k], a["min"][k])
                    mx[k] = max(mx[k], a["max"][k])
        for ch in n.get("children", []):
            a, b = bounds(ch)
            for k in range(3):
                mn[k] = min(mn[k], a[k])
                mx[k] = max(mx[k], b[k])
        return mn, mx

    index = {n.get("name"): i for i, n in enumerate(nodes)}
    # expected viewer-stack bounds in mm: X/Z horizontal, Y up; carrier top surface at Y = +2.0 mm
    expected = {
        "kicad_carrier_x1": ((-25.0, 37.0), (0.40, 2.15), (-23.0, 23.0)),
        "kicad_carrier_pab": ((-25.0, 37.0), (0.40, 2.15), (-23.0, 23.0)),
        "kicad_carrier_avionics_plate": ((-102.0, 108.0), (-1.00, 2.15), (-105.0, 105.0)),
        "kicad_carrier_cm5_avionics": ((-102.0, 108.0), (-1.00, 2.15), (-105.0, 105.0)),
    }
    summary = {}
    tris = 0
    for name, want in expected.items():
        if not c.check(name in index, f"kicad_carriers.glb: node {name} exists"):
            continue
        mn, mx = bounds(index[name])
        mn = [v * 1000.0 for v in mn]
        mx = [v * 1000.0 for v in mx]
        ok = all(abs(mn[k] - want[k][0]) <= 0.06 and abs(mx[k] - want[k][1]) <= 0.12 for k in range(3))
        c.check(ok, f"kicad_carriers.glb: {name} bounds X {mn[0]:.1f}..{mx[0]:.1f}, Y {mn[1]:.2f}..{mx[1]:.2f}, "
                    f"Z {mn[2]:.1f}..{mx[2]:.1f} mm (stack frame: module PCB centre X=3.0, Z=0; carrier top at Y=+2.0 mm)")
        summary[name] = {"x_mm": [round(mn[0], 2), round(mx[0], 2)], "y_mm": [round(mn[1], 2), round(mx[1], 2)],
                         "z_mm": [round(mn[2], 2), round(mx[2], 2)]}
        stack = [index[name]]
        while stack:
            i = stack.pop()
            if "mesh" in nodes[i]:
                for pr in j["meshes"][nodes[i]["mesh"]]["primitives"]:
                    tris += j["accessors"][pr["attributes"]["POSITION"]]["count"] // 3
            stack += nodes[i].get("children", [])
    summary["triangles"] = tris
    summary["bytes"] = len(data)
    return summary


def main() -> int:
    c = Checker()
    rc, out, _ = run_cli(["version"])
    kicad_version = out.strip() or "unknown"
    footprints = check_footprints(c)
    symbols = check_symbols(c)
    carriers = {
        "pixhawk6x-plain-x1": check_carrier(c, "pixhawk6x-plain-x1", full=False),
        "pixhawk6x-plain-pab": check_carrier(c, "pixhawk6x-plain-pab", full=True),
        "pixhawk6x-avionics-plate": check_avionics_plate(c),
        "cm5-avionics-plate": check_cm5_plate(c),
    }
    glb = check_carrier_glb(c)
    result = {
        "tool": "tools/check_kicad.py",
        "kicad_version": kicad_version,
        "python": sys.version.split()[0],
        "footprints": footprints,
        "symbols": symbols,
        "carriers": carriers,
        "kicad_carrier_glb": glb,
        "checks_passed": sum(1 for x in c.checks if x["ok"]),
        "checks_total": len(c.checks),
        "failures": c.failures,
        "status": "PASS" if not c.failures else "FAIL",
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if c.failures:
        print(f"\nFAILED: {len(c.failures)} of {len(c.checks)} checks failed -> {REPORT.relative_to(REPO)}")
        return 1
    print(f"\nALL {len(c.checks)} KICAD CHECKS PASSED -> {REPORT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
