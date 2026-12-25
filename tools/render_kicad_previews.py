#!/usr/bin/env python3
"""Render the documentation preview images for the KiCad reference carriers.

Uses KiCad 8's ``kicad-cli`` to plot PDFs, then PyMuPDF + Pillow to rasterise and
compose them into ``docs/images/``:

    kicad-plain-x1-pcb.png         kicad-plain-x1-sch.png
    kicad-plain-pab-pcb.png        kicad-plain-pab-sch.png
    kicad-avionics-plate-pcb.png   kicad-avionics-plate-sch.png
    kicad-cm5-avionics-pcb.png     kicad-cm5-avionics-sch.png

Run with any Python that has ``kicad-cli`` on PATH or in the default KiCad 8
location, plus ``pymupdf`` and ``pillow``::

    python tools/render_kicad_previews.py

The boards are plotted from the committed .kicad_pcb files.  KiCad's PDF plotter
draws the F.Cu ground pour on top of the silkscreen, so each board preview is a
composite of two plots of the same area: a lightened copper plot (F.Cu) under the
dark-footprint/silkscreen plot (F.SilkS, F.Fab, F.CrtYd, Edge.Cuts).
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import pymupdf
from PIL import Image

REPO = Path(__file__).resolve().parent.parent
CARRIERS = REPO / "kicad" / "carriers"
OUT = REPO / "docs" / "images"
MM_PER_PT = 25.4 / 72.0
INK = (16, 35, 63)  # dark navy for the outline/silkscreen overlay

CLI_CANDIDATES = [
    shutil.which("kicad-cli"),
    r"C:\Program Files\KiCad\8.0\bin\kicad-cli.exe",
    r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe",
    "/usr/bin/kicad-cli",
    "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
]


def find_cli() -> str:
    for c in CLI_CANDIDATES:
        if c and Path(c).exists():
            return str(c)
    raise SystemExit("kicad-cli not found (install KiCad 8 or put kicad-cli on PATH)")


def render_pdf(pdf: Path, zoom: float) -> Image.Image:
    with pymupdf.open(pdf) as doc:
        page = doc[0]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def pdf_width(pdf: Path) -> float:
    with pymupdf.open(pdf) as doc:
        return doc[0].rect.width


def crop_mm(img: Image.Image, zoom: float, box_mm: tuple[float, float, float, float]) -> Image.Image:
    to_px = zoom / MM_PER_PT
    x0, y0, x1, y1 = box_mm
    return img.crop((round(x0 * to_px), round(y0 * to_px), round(x1 * to_px), round(y1 * to_px)))


def composite_board(copper_pdf: Path, over_pdf: Path, zoom: float, box_mm, lighten: float = 0.60) -> Image.Image:
    copper = crop_mm(render_pdf(copper_pdf, zoom), zoom, box_mm)
    over = crop_mm(render_pdf(over_pdf, zoom), zoom, box_mm)
    white = Image.new("RGB", copper.size, (255, 255, 255))
    base = Image.blend(copper, white, lighten)
    # ink mask from the overlay plot: anything noticeably darker than white
    gray = over.convert("L")
    lut = [max(0, min(255, int((255 - v) * 3.2))) for v in range(256)]
    mask = gray.point(lut)
    ink = Image.new("RGB", copper.size, INK)
    base.paste(ink, (0, 0), mask)
    return base


# project -> (short name, copper/overlay crop box in page mm, zoom px per pt)
# Boards are plotted at their KiCad board coordinates (page origin top-left):
# the 62 x 46 mm carriers sit at (0..62, 0..46) mm, the Avionics-Plate-shaped carrier at
# (5..215, 5..215) mm on an A3 sheet.  Stay inside the page so no off-page black is cropped.
PROJECTS = [
    # project, short name, copper/overlay crop box (page mm), zoom px per pt, plotted copper layers
    ("pixhawk6x-plain-x1", "plain-x1", (0.0, 0.0, 63.4, 47.8), 10.0, "F.Cu,Edge.Cuts"),
    ("pixhawk6x-plain-pab", "plain-pab", (0.0, 0.0, 63.4, 47.8), 10.0, "F.Cu,Edge.Cuts"),
    ("pixhawk6x-avionics-plate", "avionics-plate", (3.4, 3.4, 216.6, 216.6), 3.0, "F.Cu,In1.Cu,In2.Cu,Edge.Cuts"),
    ("cm5-avionics-plate", "cm5-avionics", (3.4, 3.4, 216.6, 216.6), 3.0, "F.Cu,Edge.Cuts"),
]


def main() -> None:
    cli = find_cli()
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="p6x-preview-") as td:
        t = Path(td)
        for project, short, box_mm, zoom, copper_layers in PROJECTS:
            d = CARRIERS / project
            pcb = str(d / f"{project}.kicad_pcb")

            copper_pdf = t / f"{project}-copper.pdf"
            subprocess.run([cli, "pcb", "export", "pdf", "--layers", copper_layers,
                            "--output", str(copper_pdf), pcb], check=True, capture_output=True)
            over_pdf = t / f"{project}-over.pdf"
            subprocess.run([cli, "pcb", "export", "pdf",
                            "--layers", "F.SilkS,F.Fab,F.CrtYd,Edge.Cuts",
                            "--output", str(over_pdf), pcb], check=True, capture_output=True)
            img = composite_board(copper_pdf, over_pdf, zoom=zoom, box_mm=box_mm)
            out = OUT / f"kicad-{short}-pcb.png"
            img.save(out, optimize=True)
            print(f"wrote docs/images/{out.name} {img.width}x{img.height}")

            sch_pdf = t / f"{project}-sch.pdf"
            subprocess.run([cli, "sch", "export", "pdf", "--output", str(sch_pdf),
                            str(d / f"{project}.kicad_sch")], check=True, capture_output=True)
            zoom = 2000.0 / pdf_width(sch_pdf)
            img = render_pdf(sch_pdf, zoom)
            out = OUT / f"kicad-{short}-sch.png"
            img.save(out, optimize=True)
            print(f"wrote docs/images/{out.name} {img.width}x{img.height}")


if __name__ == "__main__":
    main()
