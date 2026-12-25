#!/usr/bin/env python3
"""Generate first-party GLB models for the HawkWorks Pixhawk 6X reference viewer.

Everything here is ORIGINAL simplified geometry authored from published dimensions:

  * reference/pab_module_geometry.json  (module PCB, hole pattern, X1/X2 centres, case envelope)
  * DS-010 v0.7.0 / DS-012 v0.4.0       (connector overall lengths A, mated board-to-board gap)
  * Holybro Pixhawk 6X specification     (38.8 x 31.8 x 14.6 mm module envelope, 3.0 mm gap)

No Holybro CAD/STEP geometry is read, copied or derived here. Holybro's official STEP files are
NOT redistributed. See docs/rights.md.

Outputs (glTF Y-up, metres):
  models/pixhawk6x_module.glb       module_pcb, module_case, module_microsd, pab_x1_plug, pab_x2_plug
  models/pab_reference_carrier.glb  carrier_pcb, pab_x1_receptacle, pab_x2_receptacle, carrier_standoffs
  models/pab_placement_overlay.glb  overlay_pcb_outline, overlay_case_envelope, overlay_holes

Requires: cadquery (OCP) and pygltflib; numpy is installed with cadquery.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import cadquery as cq
import numpy as np
from pygltflib import (
    Accessor, Asset, Attributes, Buffer, BufferView, GLTF2, Material, Mesh, Node,
    PbrMetallicRoughness, Primitive, Scene,
)

REPO = Path(__file__).resolve().parent.parent
GEOMETRY = json.loads((REPO / "reference" / "pab_module_geometry.json").read_text(encoding="utf-8"))
OUT_DIR = REPO / "models"

# --------------------------------------------------------------------------- palette (linear RGB)
# name: (rgb, metallic, roughness, double_sided)
COLORS = {
    "module_pcb":       ((0.020, 0.085, 0.115), 0.05, 0.62, True),
    "carrier_pcb":      ((0.030, 0.155, 0.095), 0.05, 0.66, True),
    "module_case":      ((0.185, 0.215, 0.255), 0.80, 0.38, True),
    "module_case_top":  ((0.265, 0.300, 0.345), 0.80, 0.34, True),
    "connector_dark":   ((0.040, 0.045, 0.052), 0.05, 0.56, True),
    "connector_slot":   ((0.008, 0.009, 0.012), 0.02, 0.70, True),
    "gold":             ((0.760, 0.560, 0.200), 0.90, 0.28, True),
    "brass":            ((0.640, 0.470, 0.170), 0.88, 0.32, True),
    "black":            ((0.010, 0.011, 0.014), 0.02, 0.60, True),
    "pin1_red":         ((0.850, 0.100, 0.085), 0.05, 0.50, True),
    "overlay_cyan":     ((0.000, 0.700, 0.860), 0.00, 0.70, True),
    "overlay_amber":    ((0.960, 0.600, 0.080), 0.00, 0.70, True),
    "overlay_white":    ((0.940, 0.950, 0.960), 0.00, 0.70, True),
}


# --------------------------------------------------------------------------- geometry helpers
def rounded_slab(w: float, h: float, r: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0):
    wp = cq.Workplane("XY").workplane(offset=z0).center(cx, cy).rect(w, h).extrude(z1 - z0)
    if r > 0:
        wp = wp.edges("|Z").fillet(r)
    return wp


def rbox(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float):
    return (cq.Workplane("XY").workplane(offset=z0).center((x0 + x1) / 2, (y0 + y1) / 2)
            .rect(x1 - x0, y1 - y0).extrude(z1 - z0))


def rcyl(cx: float, cy: float, radius: float, z0: float, z1: float):
    return cq.Workplane("XY").workplane(offset=z0).center(cx, cy).circle(radius).extrude(z1 - z0)


def rounded_ring(w: float, h: float, r: float, line: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0):
    outer = rounded_slab(w, h, r, z0, z1, cx, cy)
    inner = rounded_slab(w - 2 * line, h - 2 * line, max(r - line, 0.01), z0, z1, cx, cy)
    return outer.cut(inner)


def circle_ring(cx: float, cy: float, r_out: float, r_in: float, z0: float, z1: float):
    return rcyl(cx, cy, r_out, z0, z1).cut(rcyl(cx, cy, r_in, z0, z1))


# --------------------------------------------------------------------------- scene builder
class ModelScene:
    """Collects tessellated, coloured triangle soups per named node (glTF Y-up, metres)."""

    def __init__(self) -> None:
        self.nodes: dict[str, dict[str, list[tuple[np.ndarray, np.ndarray]]]] = defaultdict(lambda: defaultdict(list))
        self.tri_count = 0

    def add(self, node: str, shape, colour: str, tol: float = 0.05, ang: float = 0.30) -> None:
        wp = shape if isinstance(shape, cq.Workplane) else cq.Workplane("XY").add(shape)
        for solid in wp.solids().vals():
            verts, tris = solid.tessellate(tol, ang)
            if not tris:
                continue
            arr = np.array([v.toTuple() for v in verts], dtype=np.float64)
            pos_chunks, nrm_chunks = [], []
            for a, b, c in tris:
                pa, pb, pc = arr[a], arr[b], arr[c]
                n = np.cross(pb - pa, pc - pa)
                ln = float(np.linalg.norm(n))
                if ln < 1e-12:
                    continue
                n = n / ln
                pts = np.vstack([pa, pb, pc])
                # mm Z-up -> metres Y-up: (x, y, z) -> (x, z, -y); normals likewise
                gpts = np.column_stack([pts[:, 0], pts[:, 2], -pts[:, 1]]) / 1000.0
                gn = np.tile(np.array([n[0], n[2], -n[1]]), (3, 1))
                pos_chunks.append(gpts)
                nrm_chunks.append(gn)
            if pos_chunks:
                self.nodes[node][colour].append((np.vstack(pos_chunks), np.vstack(nrm_chunks)))
                self.tri_count += len(pos_chunks)

    def write(self, path: Path, root_name: str, generator: str) -> None:
        g = GLTF2()
        blob = bytearray()
        mat_index: dict[str, int] = {}

        def add_view(data: bytes, target: int = 34962) -> int:
            while len(blob) % 4:
                blob.append(0)
            off = len(blob)
            blob.extend(data)
            g.bufferViews.append(BufferView(buffer=0, byteOffset=off, byteLength=len(data), target=target))
            return len(g.bufferViews) - 1

        def add_material(colour: str) -> int:
            if colour not in mat_index:
                rgb, metal, rough, ds = COLORS[colour]
                g.materials.append(Material(
                    name=colour,
                    pbrMetallicRoughness=PbrMetallicRoughness(
                        baseColorFactor=[rgb[0], rgb[1], rgb[2], 1.0],
                        metallicFactor=metal, roughnessFactor=rough,
                    ),
                    doubleSided=ds,
                ))
                mat_index[colour] = len(g.materials) - 1
            return mat_index[colour]

        root_children: list[int] = []
        for node_name in sorted(self.nodes):
            part_children: list[int] = []
            for colour, chunks in sorted(self.nodes[node_name].items()):
                pos = np.vstack([c[0] for c in chunks]).astype(np.float32)
                nrm = np.vstack([c[1] for c in chunks])
                nrm = (nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)).astype(np.float32)
                pv = add_view(pos.tobytes())
                nv = add_view(nrm.tobytes())
                g.accessors.append(Accessor(
                    bufferView=pv, componentType=5126, count=len(pos), type="VEC3",
                    min=[float(v) for v in pos.min(axis=0)], max=[float(v) for v in pos.max(axis=0)],
                ))
                g.accessors.append(Accessor(bufferView=nv, componentType=5126, count=len(nrm), type="VEC3"))
                g.meshes.append(Mesh(name=f"{node_name}__{colour}", primitives=[Primitive(
                    attributes=Attributes(POSITION=len(g.accessors) - 2, NORMAL=len(g.accessors) - 1),
                    material=add_material(colour), mode=4,
                )]))
                g.nodes.append(Node(name=f"{node_name}__{colour}", mesh=len(g.meshes) - 1))
                part_children.append(len(g.nodes) - 1)
            g.nodes.append(Node(name=node_name, children=part_children))
            root_children.append(len(g.nodes) - 1)

        g.nodes.append(Node(name=root_name, children=root_children))
        g.scenes.append(Scene(name=root_name, nodes=[len(g.nodes) - 1]))
        g.scene = 0
        g.assets = Asset(version="2.0", generator=generator)
        g.buffers = [Buffer(byteLength=len(blob))]
        g.set_binary_blob(bytes(blob))
        path.parent.mkdir(parents=True, exist_ok=True)
        g.save_binary(str(path))
        print(f"wrote {path.relative_to(REPO)}  ({len(blob) / 1e6:.2f} MB, {len(root_children)} nodes, {self.tri_count} triangles)")


# --------------------------------------------------------------------------- models
def build_module() -> ModelScene:
    """Simplified Pixhawk 6X module envelope, sitting on the 3.00 mm PAB gap."""
    pcb = GEOMETRY["module_pcb"]
    env = GEOMETRY["case_envelope"]
    holes = GEOMETRY["mounting_holes"]
    conns = GEOMETRY["connectors"]
    gap = GEOMETRY["board_to_board_spacing"]
    height = GEOMETRY["module_height"]
    pcb_t = 1.2
    top = gap + height  # 17.60 mm above the carrier top

    s = ModelScene()
    # Module PCB (36.00 x 29.00 x 1.2 mm) sitting on the 3.0 mm gap
    s.add("module_pcb", rounded_slab(pcb["width"], pcb["height"], pcb["corner_radius"], gap, gap + pcb_t), "module_pcb")
    # Case: main shell + raised top cap
    case_bottom = gap + pcb_t
    case_top = top - 0.75
    s.add("module_case", rounded_slab(env["width"], env["height"], pcb["corner_radius"] + 1.4, case_bottom, case_top), "module_case")
    s.add("module_case", rounded_slab(env["width"] - 4.3, env["height"] - 4.3, pcb["corner_radius"] + 0.5, case_top, top), "module_case_top")

    # microSD slot indicator on the left flank (same side as X2 and the card slot)
    s.add("module_microsd", rbox(-env["width"] / 2 - 0.16, -env["width"] / 2 + 0.35, -4.4, 4.0, 9.0, 10.4), "black")

    # Underside PAB plugs (Hirose DF40C-100DP / DF40C-50DP footprints)
    for name, key, plug_w in (("pab_x1_plug", "X1", 2.97), ("pab_x2_plug", "X2", 2.97)):
        cx, cy = conns[key]["centre"]
        length = {"X1": 21.52, "X2": 11.52}[key]  # DS-010 dimension A (module plug)
        s.add(name, rbox(cx - plug_w / 2, cx + plug_w / 2, cy - length / 2, cy + length / 2, 1.86, gap), "connector_dark")
        s.add(name, rbox(cx - 1.10, cx + 1.10, cy - length / 2 + 0.55, cy + length / 2 - 0.55, 1.76, 1.86), "gold")
    return s


def build_carrier() -> ModelScene:
    """First-party simplified demo carrier PCB carrying the PAB footprint."""
    conns = GEOMETRY["connectors"]
    holes = GEOMETRY["mounting_holes"]
    gap = GEOMETRY["board_to_board_spacing"]

    W, H, R, T = 74.0, 48.0, 2.5, 1.6
    s = ModelScene()
    # Demo carrier PCB, top surface at z = 0
    s.add("carrier_pcb", rounded_slab(W, H, R, -T, 0.0), "carrier_pcb")
    # Four M3 carrier mounting holes at the corners (visual only)
    for hx in (-31.0, 31.0):
        for hy in (-19.0, 19.0):
            s.add("carrier_pcb", rcyl(hx, hy, 1.6, 0.0, 0.035), "black")
            s.add("carrier_pcb", circle_ring(hx, hy, 2.85, 1.6, 0.0, 0.06), "gold")
    # Four M2 module standoffs at the module mounting-hole pattern
    for hx, hy in holes["positions"]:
        hexprism = cq.Workplane("XY").workplane(offset=0.0).center(hx, hy).polygon(6, 3.8).extrude(gap)
        s.add("carrier_standoffs", hexprism, "brass")
        s.add("carrier_standoffs", rcyl(hx, hy, 0.85, gap, gap + 0.05), "black")

    # PAB receptacles (DF40HC(3.0)-100DS / -50DS footprints), bodies 3.38 mm wide, 3.00 mm tall
    for name, key in (("pab_x1_receptacle", "X1"), ("pab_x2_receptacle", "X2")):
        c = conns[key]
        cx, cy = c["centre"]
        length = c["length_a_carrier_receptacle"]  # 22.6 / 12.6 mm
        bw = c["width_indicative"]  # 3.38 mm
        s.add(name, rbox(cx - bw / 2, cx + bw / 2, cy - length / 2, cy + length / 2, 0.0, gap), "connector_dark")
        # two gold contact rows + dark centre slot on the mating face
        for dx in (-0.78, 0.78):
            s.add(name, rbox(cx + dx - 0.16, cx + dx + 0.16, cy - length / 2 + 0.9, cy + length / 2 - 0.9, gap - 0.03, gap + 0.035), "gold")
        s.add(name, rbox(cx - 0.28, cx + 0.28, cy - length / 2 + 0.55, cy + length / 2 - 0.55, gap - 0.02, gap + 0.045), "connector_slot")
        # pin 1 marker: bottom-right (+X, -Y) corner of the connector
        s.add(name, rcyl(cx + 1.05, cy - length / 2 + 0.95, 0.50, gap + 0.04, gap + 0.14), "pin1_red")
    return s


def build_overlay() -> ModelScene:
    """Carrier-top-view placement overlay: PCB outline, case envelope and hole rings."""
    pcb = GEOMETRY["module_pcb"]
    env = GEOMETRY["case_envelope"]
    holes = GEOMETRY["mounting_holes"]
    s = ModelScene()
    s.add("overlay_pcb_outline", rounded_ring(pcb["width"], pcb["height"], pcb["corner_radius"], 0.32, 0.05, 0.32), "overlay_cyan")
    s.add("overlay_case_envelope", rounded_ring(env["width"], env["height"], pcb["corner_radius"] + 1.4, 0.32, 0.05, 0.30), "overlay_amber")
    for hx, hy in holes["positions"]:
        s.add("overlay_holes", circle_ring(hx, hy, 1.32, 0.95, 0.05, 0.35), "overlay_white")
    return s


def main() -> None:
    build_module().write(OUT_DIR / "pixhawk6x_module.glb", "Pixhawk6X_Module", "HawkWorks pixhawk-6x-reference tools/generate_viewer_models.py")
    build_carrier().write(OUT_DIR / "pab_reference_carrier.glb", "PAB_Reference_Carrier", "HawkWorks pixhawk-6x-reference tools/generate_viewer_models.py")
    build_overlay().write(OUT_DIR / "pab_placement_overlay.glb", "PAB_Placement_Overlay", "HawkWorks pixhawk-6x-reference tools/generate_viewer_models.py")


if __name__ == "__main__":
    main()
