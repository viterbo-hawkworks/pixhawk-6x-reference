#!/usr/bin/env python3
"""Generate the carrier-top-view placement diagram for the Pixhawk 6X PAB footprint.

Reads reference/pab_module_geometry.json and writes
docs/images/pab_carrier_top_view.svg and .png.

The diagram deliberately shows the *carrier top view* (module seated, microSD slot
on the left). DS-010 / DS-012 print the mirrored module bottom view; see
docs/pab-interface.md.

Requires: matplotlib (and numpy, installed with it).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, PathPatch, Rectangle
from matplotlib.path import Path as MPath

REPO = Path(__file__).resolve().parent.parent
COLOURS = {
    "pcb_fill": "#eef4fa",
    "pcb_edge": "#1f3a5f",
    "case": "#7c8b9c",
    "X1": "#b45309",
    "X1_fill": "#fde9cf",
    "X2": "#0f766e",
    "X2_fill": "#d5f2ee",
    "hole_edge": "#334155",
    "pin1": "#dc2626",
    "dim": "#334155",
    "muted": "#64748b",
}


def rounded_rect_path(x0: float, y0: float, w: float, h: float, r: float) -> MPath:
    """Closed rounded-rectangle path with explicit corner arcs (data coordinates)."""
    k = 0.5522847498 * r  # cubic Bezier approximation of a quarter circle
    x1, y1 = x0 + w, y0 + h
    verts = [
        (x0 + r, y0),
        (x1 - r, y0),
        (x1 - r + k, y0), (x1, y0 + r - k), (x1, y0 + r),
        (x1, y1 - r),
        (x1, y1 - r + k), (x1 - r + k, y1), (x1 - r, y1),
        (x0 + r, y1),
        (x0 + r - k, y1), (x0, y1 - r + k), (x0, y1 - r),
        (x0, y0 + r),
        (x0, y0 + r - k), (x0 + r - k, y0), (x0 + r, y0),
        (x0 + r, y0),
    ]
    codes = [
        MPath.MOVETO,
        MPath.LINETO,
        MPath.CURVE4, MPath.CURVE4, MPath.CURVE4,
        MPath.LINETO,
        MPath.CURVE4, MPath.CURVE4, MPath.CURVE4,
        MPath.LINETO,
        MPath.CURVE4, MPath.CURVE4, MPath.CURVE4,
        MPath.LINETO,
        MPath.CURVE4, MPath.CURVE4, MPath.CURVE4,
        MPath.CLOSEPOLY,
    ]
    return MPath(verts, codes)


def dim_h(ax, x0: float, x1: float, y: float, label: str, ext_from: float | None = None,
          text_dy: float = 0.9, fontsize: float = 8.5) -> None:
    """Horizontal dimension arrow from x0 to x1 at height y."""
    col = COLOURS["dim"]
    ax.annotate("", xy=(x0, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="<->", color=col, lw=0.9, shrinkA=0, shrinkB=0))
    if ext_from is not None:
        for x in (x0, x1):
            ax.plot([x, x], [ext_from, y], color=col, lw=0.5, alpha=0.6, zorder=1)
    ax.text((x0 + x1) / 2, y + text_dy, label, ha="center", va="center",
            fontsize=fontsize, color=col)


def dim_v(ax, y0: float, y1: float, x: float, label: str, ext_from: float | None = None,
          text_dx: float = -1.0, fontsize: float = 8.5) -> None:
    """Vertical dimension arrow from y0 to y1 at horizontal position x."""
    col = COLOURS["dim"]
    ax.annotate("", xy=(x, y0), xytext=(x, y1),
                arrowprops=dict(arrowstyle="<->", color=col, lw=0.9, shrinkA=0, shrinkB=0))
    if ext_from is not None:
        for y in (y0, y1):
            ax.plot([ext_from, x], [y, y], color=col, lw=0.5, alpha=0.6, zorder=1)
    ax.text(x + text_dx, (y0 + y1) / 2, label, ha="center", va="center", rotation=90,
            fontsize=fontsize, color=col)


def draw(g: dict, out_dir: Path) -> tuple[Path, Path]:
    pcb = g["module_pcb"]
    W, H, R = pcb["width"], pcb["height"], pcb["corner_radius"]
    x0, y0 = -W / 2, -H / 2
    holes = g["mounting_holes"]
    conns = g["connectors"]
    x1, x2 = conns["X1"], conns["X2"]

    fig, ax = plt.subplots(figsize=(11.5, 10.4))
    ax.set_xlim(-29.5, 27.5)
    ax.set_ylim(-24.8, 27.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # Header text
    ax.text(0, 25.6, "Pixhawk 6X on a PAB carrier — module footprint, carrier top view",
            ha="center", va="center", fontsize=14, fontweight="bold", color=COLOURS["pcb_edge"])
    ax.text(0, 23.7,
            "Seen from above the carrier (component side), with the module's microSD slot on the left. "
            "Origin = module PCB centre. Dimensions in mm.",
            ha="center", va="center", fontsize=8.8, color=COLOURS["muted"])
    ax.text(0, 22.3,
            "Pin 1 of both connectors is at the bottom-right (odd pins run up the right-hand column). "
            "DS-010 / DS-012 print the mirrored bottom view — see docs/pab-interface.md.",
            ha="center", va="center", fontsize=8.2, color=COLOURS["muted"], style="italic")

    # Case envelope
    env = g["case_envelope"]
    ax.add_patch(Rectangle((-env["width"] / 2, -env["height"] / 2), env["width"], env["height"],
                           fill=False, edgecolor=COLOURS["case"], lw=1.1, ls=(0, (5, 3)), zorder=1))

    # PCB
    ax.add_patch(PathPatch(rounded_rect_path(x0, y0, W, H, R), facecolor=COLOURS["pcb_fill"],
                           edgecolor=COLOURS["pcb_edge"], lw=2.0, zorder=2))

    # Centreline
    ax.plot([x0, -x0], [0, 0], color=COLOURS["case"], lw=0.6, ls=(0, (2, 2)), zorder=3)

    # Mounting holes (board + string)
    for hx, hy in holes["positions"]:
        ax.add_patch(Circle((hx, hy), holes["pad_diameter"] / 2, facecolor="none",
                            edgecolor=COLOURS["hole_edge"], lw=0.8, ls=(0, (2, 1.5)), zorder=4))
        ax.add_patch(Circle((hx, hy), holes["drill"] / 2, facecolor="white",
                            edgecolor=COLOURS["hole_edge"], lw=1.1, zorder=5))

    # Connectors
    for name, c in (("X2", x2), ("X1", x1)):
        cx, cy = c["centre"]
        length = c["length_a_carrier_receptacle"]
        bw = c["width_indicative"]
        col, fill = COLOURS[name], COLOURS[f"{name}_fill"]
        ax.add_patch(Rectangle((cx - bw / 2, cy - length / 2), bw, length,
                               facecolor=fill, edgecolor=col, lw=1.6, zorder=6))
        # two contact rows (suggestive only)
        for dx in (-0.75, 0.75):
            ax.add_patch(Rectangle((cx + dx - 0.22, cy - length / 2 + 0.9), 0.44, length - 1.8,
                                   facecolor=col, edgecolor="none", alpha=0.35, zorder=7))
        ax.text(cx, cy + 1.6, f"{name}\n{c['pins']}-pin", ha="center", va="center", rotation=90,
                fontsize=9.5, fontweight="bold", color=col, zorder=8)
        # pin 1 marker (bottom-right)
        p1x, p1y = cx + bw / 2 - 0.15, cy - length / 2 + 0.35
        ax.add_patch(Circle((p1x, p1y), 0.55, facecolor=COLOURS["pin1"], edgecolor="white",
                            lw=0.8, zorder=9))
        ax.text(p1x, p1y - 1.25, "1", ha="center", va="top", fontsize=8.5,
                fontweight="bold", color=COLOURS["pin1"], zorder=9)

    # Central information card (uses the free space between the connectors)
    card = (
        "4× Ø2.00 mounting holes, 3.6 mm pads tied to GND\n"
        "  hole centres: 31.40 × 24.40 mm (2.30 mm from each edge)\n"
        "X2 (50-pin, optional): 3.00 mm from LEFT PCB edge\n"
        "X1 (100-pin, mandatory): 7.10 mm from RIGHT PCB edge\n"
        "X2–X1 centre spacing: 25.90 mm (both on the centreline)\n"
        "Mated board-to-board spacing: 3.00 mm"
    )
    ax.text(-1.9, 0.0, card, ha="center", va="center", fontsize=8.0, color=COLOURS["pcb_edge"],
            linespacing=1.55, zorder=10,
            bbox=dict(boxstyle="round,pad=0.55", facecolor="white", edgecolor="#c7d2de", alpha=0.95))

    # Dimension lines
    # PCB width and hole-pattern width below the board
    dim_h(ax, -W / 2, W / 2, -17.3, "36.00  PCB outline", ext_from=-H / 2)
    dim_h(ax, -holes["pattern_x"] / 2, holes["pattern_x"] / 2, -19.6, "31.40  hole centres",
          ext_from=-holes["pattern_y"] / 2)
    dim_h(ax, x2["centre"][0], x1["centre"][0], -21.9, "25.90  connector centres",
          ext_from=-max(x1["length_a_carrier_receptacle"], x2["length_a_carrier_receptacle"]) / 2)
    # PCB height and hole-pattern height on the left
    dim_v(ax, -H / 2, H / 2, -22.2, "29.00  PCB outline", ext_from=-W / 2 - 0.6)
    dim_v(ax, -holes["pattern_y"] / 2, holes["pattern_y"] / 2, -25.3, "24.40  hole centres",
          ext_from=-holes["pattern_x"] / 2 - 0.2)
    # Edge offsets above the board
    dim_h(ax, -W / 2, x2["centre"][0], 18.0, "3.00", ext_from=H / 2, text_dy=1.1)
    dim_h(ax, x1["centre"][0], W / 2, 18.0, "7.10", ext_from=H / 2, text_dy=1.1)
    ax.text(-16.5, 20.1, "to X2 centre", ha="left", va="center", fontsize=7.5, color=COLOURS["muted"])
    ax.text(14.4, 20.1, "from X1 centre", ha="right", va="center", fontsize=7.5, color=COLOURS["muted"])

    # Right-side legend for the envelope
    ax.annotate("case envelope (max)\n38.8 × 31.8 mm", xy=(env["width"] / 2, 13.4),
                xytext=(22.6, 10.0), fontsize=7.8, color=COLOURS["case"], ha="left", va="center",
                arrowprops=dict(arrowstyle="-", color=COLOURS["case"], lw=0.8))

    # Footer
    footer = (
        "Carrier receptacles:   X1  Hirose DF40HC(3.0)-100DS-0.4V(58)   |   X2  Hirose DF40HC(3.0)-50DS-0.4V(51)\n"
        "Module plugs:   X1  DF40C-100DP-0.4V(51)   |   X2  DF40C-50DP-0.4V(51).   Case envelope dashed; PCB outline solid.\n"
        "Source: Pixhawk Standards DS-010 v0.7.0 and DS-012 v0.4.0 mechanical drawings; connector x positions checked against Holybro\n"
        "pixhawk6x-REV8-basev2-A-rc08.stp. Pin-1 end/column derived from the mirrored bottom view — verify on a physical module."
    )
    fig.text(0.5, 0.018, footer, ha="center", va="bottom", fontsize=7.5, color=COLOURS["muted"],
             linespacing=1.45)

    fig.subplots_adjust(left=0.02, right=0.98, top=0.99, bottom=0.09)

    out_dir.mkdir(parents=True, exist_ok=True)
    png = out_dir / "pab_carrier_top_view.png"
    svg = out_dir / "pab_carrier_top_view.svg"
    fig.savefig(png, dpi=220, facecolor="white", metadata={"Software": None})
    fig.savefig(svg, facecolor="white", metadata={"Date": None, "Creator": None})
    plt.close(fig)
    return png, svg


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--geometry", type=Path, default=REPO / "reference" / "pab_module_geometry.json")
    ap.add_argument("--out", type=Path, default=REPO / "docs" / "images")
    args = ap.parse_args()
    g = json.loads(args.geometry.read_text(encoding="utf-8"))
    png, svg = draw(g, args.out)
    print(f"wrote {png.relative_to(REPO) if png.is_relative_to(REPO) else png}")
    print(f"wrote {svg.relative_to(REPO) if svg.is_relative_to(REPO) else svg}")


if __name__ == "__main__":
    main()
