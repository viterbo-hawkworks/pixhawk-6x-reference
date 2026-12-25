#!/usr/bin/env python3
"""Build the viewer GLB from Holybro's official Pixhawk 6X + PAB Baseboard v2A STEP assembly.

SOURCE FILE (not committed to this repo; download it yourself from Holybro):
  https://docs.holybro.com/autopilot/pixhawk-baseboards/download
  file: pixhawk6x-REV8-basev2-A-rc08.stp   (official Holybro assembly: 6X REV8 module + Standard Baseboard v2A RC08)

The official STEP files carry no license statement. The HawkWorks interim custodian accepted the
risk of using them for this public reference (see docs/rights.md and ADR 0003). If Holybro asks
for removal, delete models/pixhawk6x_basev2a.glb and restore the first-party model.

The STEP geometry is only read here, at generation time. The resulting GLB is committed so the
Pages workflow and the viewer builder do not need the STEP file or CadQuery.

Coordinate frames:
  * STEP assembly frame: X right, Y up, Z toward the viewer (mm). The file already has Y up.
  * glTF output: same axes in metres (x, y, z) / 1000, Y up. Node names are documented in docs/viewer.md.

Requirements: cadquery (OCP) and pygltflib; numpy comes with cadquery.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from collections import defaultdict
from pathlib import Path

import cadquery as cq
import numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from pygltflib import (
    Accessor, Asset, Attributes, Buffer, BufferView, GLTF2, Material, Mesh, Node,
    PbrMetallicRoughness, Primitive, Scene,
)

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "models" / "pixhawk6x_basev2a.glb"
STEP_NAME = "pixhawk6x-REV8-basev2-A-rc08.stp"
STEP_SHA256 = "0610fa7762f88b5eb867647702c6a34bd2f6fe98ff04c158efb860ad077ac11c"

# --------------------------------------------------------------------------- materials (linear RGB)
# key: (rgb, metallic, roughness)
MATERIALS = {
    # Pixhawk 6X module
    "module_case_top":   ((0.270, 0.295, 0.330), 0.86, 0.34),
    "module_case_mid":   ((0.150, 0.168, 0.195), 0.84, 0.40),
    "module_case_base":  ((0.095, 0.108, 0.128), 0.80, 0.46),
    "module_pcb":        ((0.018, 0.070, 0.090), 0.05, 0.62),
    "module_pab_plug":   ((0.720, 0.520, 0.180), 0.92, 0.28),  # gold highlight for the X1/X2 plugs
    "module_socket":     ((0.540, 0.560, 0.590), 0.88, 0.30),
    "module_internal":   ((0.230, 0.240, 0.260), 0.75, 0.42),
    "module_screw":      ((0.620, 0.640, 0.660), 0.90, 0.28),
    # Carrier / Standard Baseboard v2A
    "base_case_top":     ((0.330, 0.350, 0.380), 0.86, 0.36),
    "base_case_bottom":  ((0.190, 0.210, 0.240), 0.84, 0.42),
    "base_front_panel":  ((0.250, 0.270, 0.300), 0.86, 0.38),
    "base_pcb":          ((0.022, 0.120, 0.080), 0.05, 0.62),
    "base_ports":        ((0.055, 0.060, 0.070), 0.10, 0.52),
    "base_bracket":      ((0.420, 0.440, 0.470), 0.86, 0.36),
    # small parts
    "comp_dark":         ((0.030, 0.032, 0.038), 0.05, 0.55),
    "comp_ceramic":      ((0.480, 0.440, 0.370), 0.05, 0.55),
    "comp_gold":         ((0.700, 0.540, 0.220), 0.88, 0.30),
    "comp_silver":       ((0.500, 0.520, 0.550), 0.85, 0.33),
}

# Per-solid assignment for the two top-level components of pixhawk6x-REV8-basev2-A-rc08.stp
# (solid indices in the order returned by XCAF for each top-level component).
MODULE_NODE = {
    0: ("module_case", "module_case_base"),
    16: ("module_case", "module_case_mid"),
    116: ("module_case", "module_case_top"),
    117: ("module_case", "module_screw"),
    118: ("module_case", "module_screw"),
    119: ("module_case", "module_screw"),
    120: ("module_case", "module_screw"),
    1: ("module_pcb", "module_pcb"),
    7: ("module_pab_plugs", "module_pab_plug"),
    8: ("module_pab_plugs", "module_pab_plug"),
    2: ("module_details", "module_socket"),
    31: ("module_details", "module_socket"),
    14: ("module_details", "comp_dark"),
    15: ("module_details", "comp_gold"),
    113: ("module_details", "module_internal"),
    17: ("module_details", "module_internal"),
    114: ("module_details", "comp_ceramic"),
    115: ("module_details", "comp_ceramic"),
}
# Baseboard solids: 0 = front/right housing block, 1 = side bracket, 2 = PCBA/ports (largest), 3 = top case,
# 4 = bottom case, 5 = main PCB.
BASE_NODE = {
    0: ("baseboard_case", "base_front_panel"),
    1: ("baseboard_ports", "base_bracket"),
    2: ("baseboard_ports", "base_ports"),
    3: ("baseboard_case", "base_case_top"),
    4: ("baseboard_case", "base_case_bottom"),
    5: ("baseboard_pcb", "base_pcb"),
}

# Small parts get a deterministic neutral colour so they read as SMD components without inventing
# vendor colours (the STEP has no usable colour data).
SMALL_COLOURS = ["comp_dark", "comp_dark", "comp_ceramic", "comp_dark", "comp_silver", "comp_gold"]

# Solids with more triangles than this are vertex-clustered to keep the page small.
CLUSTER_ABOVE = 3000
CLUSTER_MM = 0.35
TESSELLATE_TOL = 0.15
TESSELLATE_ANG = 0.45


def get_components(step_path: Path):
    """Return [(name, [solid_compound...])] for the two top-level components of the official assembly."""
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(False)
    reader.ReadFile(str(step_path))
    reader.Transfer(doc)
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    free = TDF_LabelSequence()
    shape_tool.GetFreeShapes(free)
    top = free.Value(1)
    comps = TDF_LabelSequence()
    shape_tool.GetComponents_s(top, comps)
    out = []
    for ci in range(1, comps.Length() + 1):
        shape = shape_tool.GetShape_s(comps.Value(ci))
        solids = []
        exp = TopExp_Explorer(shape, TopAbs_SOLID)
        while exp.More():
            solids.append(cq.Shape.cast(TopoDS.Solid_s(exp.Current())))
            exp.Next()
        out.append(solids)
    if [len(s) for s in out] != [6, 125]:
        print(f"warning: expected 6 baseboard + 125 module solids, got {[len(s) for s in out]}", file=sys.stderr)
    return out


def cluster_triangles(verts_mm: np.ndarray, tris: np.ndarray, cell_mm: float):
    """Cheap vertex-clustering decimation: snap vertices to a cell grid, drop collapsed triangles."""
    q = np.round(verts_mm / cell_mm).astype(np.int64)
    uniq, inv, counts = np.unique(q, axis=0, return_inverse=True, return_counts=True)
    t = inv[np.asarray(tris, dtype=np.int64)]
    keep = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    t = t[keep]
    if len(t) == 0:
        return np.zeros((0, 3)), t
    _, first = np.unique(np.sort(t, axis=1), axis=0, return_index=True)
    t = t[np.sort(first)]
    # Put each merged vertex at the mean of the original vertices in its cell.
    means = np.zeros((len(uniq), 3), dtype=np.float64)
    for d in range(3):
        means[:, d] = np.bincount(inv, weights=verts_mm[:, d], minlength=len(uniq)) / counts
    return means, t


class GLB:
    """Indexed, flat-shaded glTF writer with a root -> named groups -> named nodes -> mesh hierarchy."""

    def __init__(self) -> None:
        self.groups: dict[str, dict[str, dict[str, list[tuple[np.ndarray, np.ndarray]]]]] = defaultdict(
            lambda: defaultdict(lambda: defaultdict(list)))
        self.triangles = 0

    def add(self, group: str, node: str, colour: str, pos_m: np.ndarray, nrm: np.ndarray) -> None:
        self.groups[group][node][colour].append((pos_m.astype(np.float64), nrm.astype(np.float64)))
        self.triangles += len(pos_m) // 3

    def write(self, path: Path, root_name: str, generator: str) -> None:
        g = GLTF2()
        blob = bytearray()
        mat_index: dict[str, int] = {}

        def add_view(data: bytes, target: int) -> int:
            while len(blob) % 4:
                blob.append(0)
            off = len(blob)
            blob.extend(data)
            g.bufferViews.append(BufferView(buffer=0, byteOffset=off, byteLength=len(data), target=target))
            return len(g.bufferViews) - 1

        def add_material(colour: str) -> int:
            if colour not in mat_index:
                rgb, metal, rough = MATERIALS[colour]
                g.materials.append(Material(
                    name=colour,
                    pbrMetallicRoughness=PbrMetallicRoughness(
                        baseColorFactor=[rgb[0], rgb[1], rgb[2], 1.0],
                        metallicFactor=metal, roughnessFactor=rough,
                    ),
                    doubleSided=True,
                ))
                mat_index[colour] = len(g.materials) - 1
            return mat_index[colour]

        def add_mesh(node_name: str, colour: str, chunks) -> int:
            pos = np.vstack([c[0] for c in chunks])
            nrm = np.vstack([c[1] for c in chunks])
            # Weld identical (position, normal) pairs so flat faces share vertices -> much smaller GLB.
            pkey = np.round(pos * 1e6).astype(np.int64)   # 0.001 mm grid
            nkey = np.round(nrm * 1000).astype(np.int64)
            keys = np.hstack([pkey, nkey])
            _, first, inv = np.unique(keys, axis=0, return_index=True, return_inverse=True)
            vpos = pos[first].astype(np.float32)
            vnrm = nrm[first]
            vnrm = (vnrm / np.maximum(np.linalg.norm(vnrm, axis=1, keepdims=True), 1e-12)).astype(np.float32)
            idx = inv.astype(np.uint32)
            pv = add_view(vpos.tobytes(), 34962)
            nv = add_view(vnrm.tobytes(), 34962)
            iv = add_view(idx.tobytes(), 34963)
            g.accessors.append(Accessor(bufferView=pv, componentType=5126, count=len(vpos), type="VEC3",
                                        min=[float(v) for v in vpos.min(axis=0)], max=[float(v) for v in vpos.max(axis=0)]))
            g.accessors.append(Accessor(bufferView=nv, componentType=5126, count=len(vnrm), type="VEC3"))
            g.accessors.append(Accessor(bufferView=iv, componentType=5125, count=len(idx), type="SCALAR"))
            g.meshes.append(Mesh(name=f"{node_name}__{colour}", primitives=[Primitive(
                attributes=Attributes(POSITION=len(g.accessors) - 3, NORMAL=len(g.accessors) - 2),
                indices=len(g.accessors) - 1, material=add_material(colour), mode=4,
            )]))
            g.nodes.append(Node(name=f"{node_name}__{colour}", mesh=len(g.meshes) - 1))
            return len(g.nodes) - 1

        root_children = []
        for group_name in ("pixhawk6x_module", "pab_baseboard_v2a"):
            nodes = self.groups.get(group_name, {})
            group_children = []
            for node_name in sorted(nodes):
                part_children = [add_mesh(node_name, colour, chunks) for colour, chunks in sorted(nodes[node_name].items())]
                g.nodes.append(Node(name=node_name, children=part_children))
                group_children.append(len(g.nodes) - 1)
            g.nodes.append(Node(name=group_name, children=group_children))
            root_children.append(len(g.nodes) - 1)

        g.nodes.append(Node(name=root_name, children=root_children))
        g.scenes.append(Scene(name=root_name, nodes=[len(g.nodes) - 1]))
        g.scene = 0
        g.assets = Asset(version="2.0", generator=generator)
        g.buffers = [Buffer(byteLength=len(blob))]
        g.set_binary_blob(bytes(blob))
        path.parent.mkdir(parents=True, exist_ok=True)
        g.save_binary(str(path))
        print(f"wrote {path.relative_to(REPO)}  ({len(blob) / 1e6:.2f} MB, {self.triangles} triangles, {len(g.nodes)} nodes)")


def build(step_path: Path, out_path: Path) -> None:
    base_solids, module_solids = get_components(step_path)
    glb = GLB()

    def handle(group: str, solids, mapping: dict[int, tuple[str, str]], small: bool) -> None:
        for idx, solid in enumerate(solids):
            verts, tris = solid.tessellate(TESSELLATE_TOL, TESSELLATE_ANG)
            arr = np.array([v.toTuple() for v in verts], dtype=np.float64)
            tris = np.asarray(tris, dtype=np.int64)
            if len(tris) > CLUSTER_ABOVE:
                arr, tris = cluster_triangles(arr, tris, CLUSTER_MM)
            if mapping and idx in mapping:
                node, colour = mapping[idx]
            else:
                node, colour = ("module_details", SMALL_COLOURS[idx % len(SMALL_COLOURS)]) if small else ("unknown", "comp_dark")
            if len(tris) == 0:
                continue
            # glTF Y-up metres: the STEP assembly frame is already Y up, so just scale.
            pa, pb, pc = arr[tris[:, 0]], arr[tris[:, 1]], arr[tris[:, 2]]
            n = np.cross(pb - pa, pc - pa)
            ln = np.linalg.norm(n, axis=1)
            ok = ln > 1e-12
            if not np.any(ok):
                continue
            pa, pb, pc, n, ln = pa[ok], pb[ok], pc[ok], n[ok], ln[ok]
            n = n / ln[:, None]
            pos = np.stack([pa, pb, pc], axis=1).reshape(-1, 3) / 1000.0
            nrm = np.repeat(n, 3, axis=0)
            glb.add(group, node, colour, pos, nrm)
            if idx % 25 == 0:
                print(f"  {group}: solid {idx}/{len(solids)} ({len(tris)} tris)")

    handle("pab_baseboard_v2a", base_solids, BASE_NODE, small=False)
    handle("pixhawk6x_module", module_solids, MODULE_NODE, small=True)
    glb.write(out_path, "Pixhawk6X_Official_REV8_BaseV2A",
              "HawkWorks pixhawk-6x-reference tools/generate_official_viewer_model.py (from Holybro official STEP)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step", type=Path, default=REPO / "source" / "holybro" / STEP_NAME,
                    help=f"path to the official {STEP_NAME} (downloaded from Holybro; not committed)")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    if not args.step.is_file():
        sys.exit(f"STEP file not found: {args.step}\nDownload {STEP_NAME} from https://docs.holybro.com/autopilot/pixhawk-baseboards/download "
                 f"and pass --step PATH (expected SHA-256 {STEP_SHA256}).")
    digest = hashlib.sha256(args.step.read_bytes()).hexdigest()
    print(f"source: {args.step.name}  sha256={digest}")
    if digest != STEP_SHA256:
        print("warning: SHA-256 differs from the revision this generator was tuned on; check the output", file=sys.stderr)
    build(args.step, args.out)


if __name__ == "__main__":
    main()
