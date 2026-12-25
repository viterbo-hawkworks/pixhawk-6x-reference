#!/usr/bin/env python3
"""Consistency checks for the Pixhawk 6X reference data.

Standard library only. Run from anywhere:

    python tools/check_reference.py

Checks:
  * reference/pab_x1_pinout.csv and pab_x2_pinout.csv have every pin exactly once.
  * The paired pin tables in docs/pab-interface.md match the CSVs exactly.
  * GND pin lists and counts in docs/pab-interface.md match the CSVs.
  * reference/pab_module_geometry.json is internally consistent.
  * Local Markdown links point at files/directories that exist.

Exit code 0 = all checks passed.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

EXPECTED = {"X1": ("pab_x1_pinout.csv", 100), "X2": ("pab_x2_pinout.csv", 50)}
ALLOWED_GROUPS = {
    "GND", "POWER_IN", "POWER_IN_SENSE", "POWER_CTRL", "PWM", "I2C", "UART", "CAN", "USB",
    "ADC", "DEBUG", "BOARD_ID", "RTC", "SAFETY", "CONTROL", "ETH", "SPI", "GPIO", "SPARE", "OTHER",
}

errors: list[str] = []
warnings: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)


def load_pinout(tag: str) -> dict[int, tuple[str, str]]:
    fn, count = EXPECTED[tag]
    path = REPO / "reference" / fn
    rows: dict[int, tuple[str, str]] = {}
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["pin", "signal", "group"]:
            fail(f"{fn}: unexpected header {reader.fieldnames}")
            return rows
        for lineno, row in enumerate(reader, start=2):
            try:
                pin = int(row["pin"])
            except (TypeError, ValueError):
                fail(f"{fn}:{lineno}: pin is not an integer: {row['pin']!r}")
                continue
            signal, group = (row["signal"] or "").strip(), (row["group"] or "").strip()
            if pin in rows:
                fail(f"{fn}:{lineno}: duplicate pin {pin}")
            if not signal:
                fail(f"{fn}:{lineno}: empty signal")
            if group not in ALLOWED_GROUPS:
                fail(f"{fn}:{lineno}: unknown group {group!r}")
            if signal == "GND" and group != "GND":
                fail(f"{fn}:{lineno}: GND signal must have group GND")
            rows[pin] = (signal, group)
    missing = sorted(set(range(1, count + 1)) - rows.keys())
    extra = sorted(set(rows) - set(range(1, count + 1)))
    if missing:
        fail(f"{fn}: missing pins {missing}")
    if extra:
        fail(f"{fn}: pins out of range {extra}")
    return rows


def check_doc_tables(doc: str, rows: dict[int, tuple[str, str]], tag: str) -> None:
    header = "| Odd pin | Signal | Even pin | Signal |\n|---:|---|---:|---|\n"
    # The X1 and X2 tables use the same header; locate the one that follows the given tag.
    marker = f"## 4. X1 pinout" if tag == "X1" else "## 5. X2 pinout"
    m = doc.find(marker)
    if m < 0:
        fail(f"pab-interface.md: section for {tag} not found")
        return
    start = doc.find(header, m)
    if start < 0:
        fail(f"pab-interface.md: {tag} table header not found")
        return
    start += len(header)
    block = doc[start:].split("\n\n", 1)[0].strip("\n")
    seen: dict[int, str] = {}
    for lineno, line in enumerate(block.splitlines(), start=1):
        if not line.startswith("|"):
            fail(f"pab-interface.md {tag} table row {lineno}: not a table row: {line!r}")
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != 4:
            fail(f"pab-interface.md {tag} table row {lineno}: expected 4 cells, got {len(cells)}")
            continue
        for pin_s, sig_s in ((cells[0], cells[1]), (cells[2], cells[3])):
            try:
                pin = int(pin_s)
            except ValueError:
                fail(f"pab-interface.md {tag} table row {lineno}: bad pin {pin_s!r}")
                continue
            sig = sig_s.strip("`")
            if pin in seen:
                fail(f"pab-interface.md {tag} table: pin {pin} listed twice")
            seen[pin] = sig
            if pin not in rows:
                fail(f"pab-interface.md {tag} table: pin {pin} not in CSV")
            elif rows[pin][0] != sig:
                fail(f"pab-interface.md {tag} pin {pin}: doc has {sig!r}, CSV has {rows[pin][0]!r}")
    if set(seen) != set(rows):
        fail(f"pab-interface.md {tag} table: pins missing {sorted(set(rows) - set(seen))}")


def check_gnd_lists(doc: str, rows: dict[int, tuple[str, str]], tag: str) -> None:
    gnd = sorted(p for p, (sig, _g) in rows.items() if sig == "GND")
    phrase = f"GND pins ({len(gnd)}):** " + ", ".join(str(p) for p in gnd) + "."
    if phrase not in doc:
        fail(f"pab-interface.md: GND list for {tag} does not match CSV (expected {len(gnd)} pins: {gnd})")


def check_signal_presence(doc: str, rows: dict[int, tuple[str, str]], tag: str) -> None:
    missing = [f"{p}:{sig}" for p, (sig, _g) in rows.items() if f"`{sig}`" not in doc]
    if missing:
        warnings.append(f"{tag}: signals not individually backticked in pab-interface.md: {missing[:6]}"
                        + (" ..." if len(missing) > 6 else ""))


def check_geometry() -> None:
    g = json.loads((REPO / "reference" / "pab_module_geometry.json").read_text(encoding="utf-8"))
    pcb = g["module_pcb"]
    W, H = pcb["width"], pcb["height"]
    holes = g["mounting_holes"]
    conns = g["connectors"]
    X1, X2 = conns["X1"], conns["X2"]

    def close(a: float, b: float, tol: float = 1e-6) -> bool:
        return abs(a - b) <= tol

    if not (pcb["corner_radius"] > 0 and 2 * pcb["corner_radius"] < min(W, H)):
        fail("geometry: corner radius does not fit the PCB")
    if holes["count"] != 4 or len(holes["positions"]) != 4:
        fail("geometry: expected 4 mounting holes")
    px, py = holes["pattern_x"] / 2, holes["pattern_y"] / 2
    expected_pos = {(px, py), (px, -py), (-px, py), (-px, -py)}
    if {tuple(p) for p in holes["positions"]} != expected_pos:
        fail("geometry: hole positions do not match ±pattern/2")
    if not close((W - holes["pattern_x"]) / 2, holes["edge_inset"]) or not close((H - holes["pattern_y"]) / 2, holes["edge_inset"]):
        fail("geometry: edge_inset != (PCB - pattern)/2")
    if holes["drill"] >= holes["pad_diameter"]:
        fail("geometry: drill must be smaller than pad")

    for name, c in (("X1", X1), ("X2", X2)):
        cx, cy = c["centre"]
        if not close(cy, 0.0):
            fail(f"geometry: {name} not on the horizontal centreline")
        if not close(cx + W / 2, c["from_pcb_left_edge"]):
            fail(f"geometry: {name} from_pcb_left_edge mismatch")
        if not close(W / 2 - cx, c["from_pcb_right_edge"]):
            fail(f"geometry: {name} from_pcb_right_edge mismatch")
        if not (c["length_a_carrier_receptacle"] / 2 < H / 2):
            fail(f"geometry: {name} body extends beyond the PCB height")
        if not (c["width_indicative"] / 2 < W / 2):
            fail(f"geometry: {name} body extends beyond the PCB width")
        if c["pins"] not in (50, 100):
            fail(f"geometry: {name} unexpected pin count")
    if not close(X1["centre"][0] + W / 2, 28.9) or not close(X2["centre"][0] + W / 2, 3.0):
        fail("geometry: connector edge offsets differ from DS-010/DS-012 values 28.90 / 3.00")
    if not close(X1["centre"][0] - X2["centre"][0], g["connector_centre_spacing"]):
        fail("geometry: connector_centre_spacing mismatch")
    if not close(X1["length_a_carrier_receptacle"], 22.6) or not close(X2["length_a_carrier_receptacle"], 12.6):
        fail("geometry: connector A dimensions differ from DS-010 values 22.6 / 12.6")
    if not close(g["board_to_board_spacing"], 3.0):
        fail("geometry: board_to_board_spacing should be 3.0 mm")
    env = g["case_envelope"]
    if not (env["width"] >= W and env["height"] >= H):
        fail("geometry: case envelope smaller than PCB")


def check_local_links() -> None:
    link_re = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
    for md in sorted(REPO.rglob("*.md")):
        if ".git" in md.parts:
            continue
        text = md.read_text(encoding="utf-8")
        for target in link_re.findall(text):
            target = target.strip().strip("<>")
            if not target or target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            resolved = (md.parent / path_part).resolve()
            if not resolved.exists():
                fail(f"{md.relative_to(REPO)}: broken local link {target!r}")


def main() -> int:
    doc = (REPO / "docs" / "pab-interface.md").read_text(encoding="utf-8")
    for tag in ("X1", "X2"):
        rows = load_pinout(tag)
        check_doc_tables(doc, rows, tag)
        check_gnd_lists(doc, rows, tag)
        check_signal_presence(doc, rows, tag)
    check_geometry()
    check_local_links()
    for img in ("pab_carrier_top_view.png", "pab_carrier_top_view.svg"):
        if not (REPO / "docs" / "images" / img).is_file():
            fail(f"docs/images/{img} missing (run tools/make_geometry_diagram.py)")

    for w in warnings:
        print("WARN:", w)
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors:
            print(" -", e)
        return 1
    print("OK: X1 (100 pins), X2 (50 pins), doc tables, GND lists, geometry, local links and diagram files all consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
