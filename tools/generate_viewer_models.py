#!/usr/bin/env python3
"""Build all GLB models for the HAWK WORKS Pixhawk 6X reference viewer.

Sources (official Holybro files are NOT committed; download them from
https://docs.holybro.com/autopilot/pixhawk-baseboards/download):

  1. pixhawk6x-REV8-basev2-A-rc08.stp  (sha256 0610fa77...)
     Official 6X REV8 module + Standard Baseboard v2A RC08 assembly.
     -> models/pixhawk6x_module_rev8.glb      (module, kept in the assembly frame)
     -> models/pab_baseboard_v2a_rc08.glb     (baseboard v2A, same frame; loose flat piece removed)

  2. Pixhawk-Basemini-3D-simple.stp    (sha256 974a8cd9...)
     Official Mini Baseboard "3D simple" model, rotated/translated into the same frame
     so the PAB receptacles line up under the module plugs.
     -> models/pab_baseboard_mini.glb

  3. ../payload-standard/models/payload_standard.glb (or --payload-glb PATH)
     HAWK WORKS Payload Standard model from the payload-standard repo (Bottom Plate, Avionics Plate,
     sleeves, standoffs, M3 inserts), rotated/translated so the Avionics Plate top sits under the
     baseboard bottom and the module PCB footprint lines up with the plate's Ø6 access holes.
     -> models/payload_standard_stack.glb

Coordinate frame ("stack frame"): the official assembly frame, Y up, metres in the GLB:
  X = assembly X (right), Y = up, Z = assembly Z. Module PCB centre is at X = +3.0 mm, Z = 0.
  The Payload Standard stack is placed with Bottom Plate top at Y = -20.0 mm, Avionics Plate
  top at Y = -6.0 mm = the bottom of the baseboard. Placement is illustrative; see docs/viewer.md.

Rights: Holybro's STEP files carry no license statement; they are used for this viewer at the
interim custodian's accepted risk and removed on request (docs/rights.md, ADR 0003). The Payload
Standard model is first-party HAWK WORKS work.

Requirements: cadquery (OCP) and pygltflib. Run from the repository root:
    python tools/generate_viewer_models.py --holybro-dir C:\\path\\to\\holybro
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

import cadquery as cq
import numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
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
MODELS = REPO / "models"

HOLYBRO_FILES = {
    "assembly": ("pixhawk6x-REV8-basev2-A-rc08.stp", "0610fa7762f88b5eb867647702c6a34bd2f6fe98ff04c158efb860ad077ac11c"),
    "mini": ("Pixhawk-Basemini-3D-simple.stp", "974a8cd934da4c22b5d64bb4c74574fd79f2e93f3cada805195e8e35278c9631"),
}
PAYLOAD_GLB_DEFAULT = REPO.parent / "payload-standard" / "models" / "payload_standard.glb"

# --------------------------------------------------------------------------- materials (linear RGB)
# key: (rgb, metallic, roughness)
MATERIALS = {
    # Pixhawk 6X module
    "module_case_top":   ((0.270, 0.295, 0.330), 0.86, 0.34),
    "module_case_mid":   ((0.150, 0.168, 0.195), 0.84, 0.40),
    "module_case_base":  ((0.095, 0.108, 0.128), 0.80, 0.46),
    "module_pcb":        ((0.018, 0.070, 0.090), 0.05, 0.62),
    "module_pab_plug":   ((0.720, 0.520, 0.180), 0.92, 0.28),  # gold highlight for the X1/X2 PAB link
    "module_socket":     ((0.540, 0.560, 0.590), 0.88, 0.30),
    "module_internal":   ((0.230, 0.240, 0.260), 0.75, 0.42),
    "module_screw":      ((0.620, 0.640, 0.660), 0.90, 0.28),
    # PAB baseboards (v2A RC08 and Mini)
    "base_case_top":     ((0.330, 0.350, 0.380), 0.86, 0.36),
    "base_case_bottom":  ((0.190, 0.210, 0.240), 0.84, 0.42),
    "base_front_panel":  ((0.250, 0.270, 0.300), 0.86, 0.38),
    "base_pcb":          ((0.022, 0.120, 0.080), 0.05, 0.62),
    "base_ports":        ((0.055, 0.060, 0.070), 0.10, 0.52),
    # small parts
    "comp_dark":         ((0.030, 0.032, 0.038), 0.05, 0.55),
    "comp_ceramic":      ((0.480, 0.440, 0.370), 0.05, 0.55),
    "comp_gold":         ((0.700, 0.540, 0.220), 0.88, 0.30),
    "comp_silver":       ((0.500, 0.520, 0.550), 0.85, 0.33),
    # HAWK WORKS Payload Standard (colours matched to the payload-standard viewer)
    "payload_bottom":    ((0.085, 0.105, 0.135), 0.15, 0.58),
    "payload_avionics":  ((0.400, 0.560, 0.700), 0.35, 0.40),
    "payload_standoff":  ((0.680, 0.450, 0.180), 0.85, 0.30),
    "payload_sleeve":    ((0.560, 0.600, 0.660), 0.85, 0.32),
    "payload_insert":    ((0.840, 0.430, 0.140), 0.82, 0.32),
}

# --------------------------------------------------------------------------- per-solid mapping
# Official assembly (pixhawk6x-REV8-basev2-A-rc08.stp): component 0 = baseboard (6 solids),
# component 1 = Pixhawk 6X module (125 solids). Indices are the solid order returned by XCAF.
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
# Baseboard solids: 0 = front/right housing block, 1 = loose flat flex/bracket under the board (excluded),
# 2 = PCBA/ports (largest), 3 = top case, 4 = bottom case, 5 = main PCB.
BASE_NODE = {
    0: ("baseboard_case", "base_front_panel"),
    2: ("baseboard_ports", "base_ports"),
    3: ("baseboard_case", "base_case_top"),
    4: ("baseboard_case", "base_case_bottom"),
    5: ("baseboard_pcb", "base_pcb"),
}
EXCLUDED_BASE_SOLIDS = {1}

SMALL_COLOURS = ["comp_dark", "comp_dark", "comp_ceramic", "comp_dark", "comp_silver", "comp_gold"]

# Mini Baseboard alignment into the stack frame (mm): rotate 180 deg about Y, then shift.
# 100-pin receptacle local centre x = -12.2 -> +12.2 + 1.7 = 13.9 (module plug X1 at +13.9),
# 50-pin receptacle local centre x = +13.7 -> -13.7 + 1.7 = -12.0 (module plug X2 at -12.0),
# y + 0.16 puts the receptacle tops (local y 2.9) at the module plug bottoms (y 3.06).
MINI_TX, MINI_TY = 1.7, 0.16

# Payload Standard alignment into the stack frame (mm):
# payload glTF (gx, gy, gz) metres -> assembly mm: (gz + 3.0, gy - 20.0, -gx).
PAYLOAD_ASSEMBLY_X0, PAYLOAD_ASSEMBLY_Y0 = 3.0, -20.0

CLUSTER_ABOVE = 3000
CLUSTER_MM = 0.35
TESSELLATE_TOL = 0.15
TESSELLATE_ANG = 0.45


# --------------------------------------------------------------------------- STEP / GLB readers
def _get_name(label) -> str:
    attr = TDataStd_Name()
    if label.FindAttribute(TDataStd_Name.GetID_s(), attr):
        return attr.Get().ToExtString()
    return ""


def _open_step(path: Path):
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    reader.ReadFile(str(path))
    reader.Transfer(doc)
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    free = TDF_LabelSequence()
    shape_tool.GetFreeShapes(free)
    root = free.Value(1)
    comps = TDF_LabelSequence()
    shape_tool.GetComponents_s(root, comps)
    out = []
    for ci in range(1, comps.Length() + 1):
        label = comps.Value(ci)
        shape = shape_tool.GetShape_s(label)
        solids = []
        exp = TopExp_Explorer(shape, TopAbs_SOLID)
        while exp.More():
            solids.append(cq.Shape.cast(TopoDS.Solid_s(exp.Current())))
            exp.Next()
        out.append((_get_name(label), solids))
    return out


def read_glb_triangles(path: Path):
    """Read node -> [(pos_mm Nx3, normal Nx3)] triangles from the payload-standard GLB."""
    data = path.read_bytes()
    magic, _version, length = struct.unpack("<III", data[:12])
    if magic != 0x46546C67:
        raise ValueError(f"{path} is not a GLB")
    off = 12
    chunks = []
    while off < length:
        clen, ctype = struct.unpack("<II", data[off:off + 8])
        off += 8
        chunks.append((ctype, data[off:off + clen]))
        off += clen
    j = json.loads(chunks[0][1].decode("utf-8"))
    blob = chunks[1][1]

    def accessor(idx: int, dtype) -> np.ndarray:
        a = j["accessors"][idx]
        bv = j["bufferViews"][a["bufferView"]]
        start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        count = a["count"] * {"SCALAR": 1, "VEC3": 3}[a["type"]]
        return np.frombuffer(blob, dtype=dtype, count=count, offset=start).reshape(a["count"], -1)

    out = {}
    for node in j["nodes"]:
        if "mesh" not in node:
            continue
        name = node.get("name")
        tris = []
        for prim in j["meshes"][node["mesh"]]["primitives"]:
            pos = accessor(prim["attributes"]["POSITION"], "<f4").astype(np.float64)
            nrm = accessor(prim["attributes"]["NORMAL"], "<f4").astype(np.float64)
            if "indices" in prim:
                idx = accessor(prim["indices"], "<u4").reshape(-1)
                pos = pos[idx]
                nrm = nrm[idx]
            tris.append((pos * 1000.0, nrm))
        out[name] = tris
    return out


# --------------------------------------------------------------------------- triangle processing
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
    means = np.zeros((len(uniq), 3), dtype=np.float64)
    for d in range(3):
        means[:, d] = np.bincount(inv, weights=verts_mm[:, d], minlength=len(uniq)) / counts
    return means, t


def solid_to_triangles(solid, pos_fn=None, nrm_fn=None):
    """Tessellate one CadQuery solid to flat-shaded triangles in mm (positions and per-vertex normals)."""
    verts, tris = solid.tessellate(TESSELLATE_TOL, TESSELLATE_ANG)
    arr = np.array([v.toTuple() for v in verts], dtype=np.float64)
    tris = np.asarray(tris, dtype=np.int64)
    if len(tris) == 0:
        return None, 0
    raw = len(tris)
    if raw > CLUSTER_ABOVE:
        arr, tris = cluster_triangles(arr, tris, CLUSTER_MM)
    if len(tris) == 0:
        return None, raw
    pa, pb, pc = arr[tris[:, 0]], arr[tris[:, 1]], arr[tris[:, 2]]
    n = np.cross(pb - pa, pc - pa)
    ln = np.linalg.norm(n, axis=1)
    ok = ln > 1e-12
    if not np.any(ok):
        return None, raw
    pa, pb, pc, n, ln = pa[ok], pb[ok], pc[ok], n[ok], ln[ok]
    n = n / ln[:, None]
    pos = np.stack([pa, pb, pc], axis=1).reshape(-1, 3)
    nrm = np.repeat(n, 3, axis=0)
    if pos_fn is not None:
        pos = pos_fn(pos)
    if nrm_fn is not None:
        nrm = nrm_fn(nrm)
    return (pos, nrm), raw


class GLB:
    """Indexed, flat-shaded glTF writer: root -> named group -> named nodes -> colour meshes."""

    def __init__(self) -> None:
        self.groups: dict[str, dict[str, dict[str, list[tuple[np.ndarray, np.ndarray]]]]] = defaultdict(
            lambda: defaultdict(lambda: defaultdict(list)))
        self.triangles = 0

    def add(self, group: str, node: str, colour: str, pos_mm: np.ndarray, nrm: np.ndarray) -> None:
        self.groups[group][node][colour].append((pos_mm / 1000.0, nrm))
        self.triangles += len(pos_mm) // 3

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
        for group_name in sorted(self.groups):
            group_children = []
            for node_name in sorted(self.groups[group_name]):
                parts = [add_mesh(node_name, colour, chunks) for colour, chunks in sorted(self.groups[group_name][node_name].items())]
                g.nodes.append(Node(name=node_name, children=parts))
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


# --------------------------------------------------------------------------- model builders
def build_module(module_solids) -> GLB:
    g = GLB()
    n_small = 0
    for idx, solid in enumerate(module_solids):
        if idx in MODULE_NODE:
            node, colour = MODULE_NODE[idx]
        else:
            node, colour = "module_details", SMALL_COLOURS[idx % len(SMALL_COLOURS)]
            n_small += 1
        tri, _raw = solid_to_triangles(solid)
        if tri is None:
            continue
        g.add("pixhawk6x_module", node, colour, *tri)
    g.write(MODELS / "pixhawk6x_module_rev8.glb", "Pixhawk6X_Module_REV8",
            "HAWK WORKS pixhawk-6x-reference tools/generate_viewer_models.py (official Holybro REV8 assembly)")
    return g


def build_v2a(base_solids) -> GLB:
    g = GLB()
    for idx, solid in enumerate(base_solids):
        if idx in EXCLUDED_BASE_SOLIDS:
            print(f"  baseboard: skipping solid {idx} (loose flat flex/bracket under the board)")
            continue
        if idx not in BASE_NODE:
            print(f"  warning: unmapped baseboard solid {idx} skipped")
            continue
        node, colour = BASE_NODE[idx]
        tri, _raw = solid_to_triangles(solid)
        if tri is not None:
            g.add("pab_baseboard_v2a", node, colour, *tri)
    g.write(MODELS / "pab_baseboard_v2a_rc08.glb", "PAB_Baseboard_v2A_RC08",
            "HAWK WORKS pixhawk-6x-reference tools/generate_viewer_models.py (official Holybro v2A RC08 assembly)")
    return g


def mini_pos(p):
    return np.column_stack([-p[:, 0] + MINI_TX, p[:, 1] + MINI_TY, -p[:, 2]])


def mini_nrm(n):
    return np.column_stack([-n[:, 0], n[:, 1], -n[:, 2]])


def build_mini(mini_parts) -> GLB:
    g = GLB()
    for name, solids in mini_parts:
        if name.startswith("PCB-BASEMINI"):
            node, colour = "mini_pcb", "base_pcb"
        elif name.startswith("MOLEX"):
            node, colour = "mini_ports", "base_ports"
        elif name.startswith("DF40HC"):
            node, colour = "mini_ports", "module_pab_plug"  # gold highlight = PAB link
        elif name.startswith("GAI-"):
            node, colour = "mini_case", "base_case_top"
        elif name.startswith("KE-"):
            node, colour = "mini_case", "base_case_bottom"
        else:
            print(f"  warning: unmapped mini component {name!r} skipped")
            continue
        for solid in solids:
            tri, _raw = solid_to_triangles(solid, mini_pos, mini_nrm)
            if tri is not None:
                g.add("pab_baseboard_mini", node, colour, *tri)
    g.write(MODELS / "pab_baseboard_mini.glb", "PAB_Baseboard_Mini",
            "HAWK WORKS pixhawk-6x-reference tools/generate_viewer_models.py (official Holybro Mini Baseboard model)")
    return g


def payload_pos(p):
    # payload frame (mm) -> stack frame (mm)
    return np.column_stack([p[:, 2] + PAYLOAD_ASSEMBLY_X0, p[:, 1] + PAYLOAD_ASSEMBLY_Y0, -p[:, 0]])


def payload_nrm(n):
    return np.column_stack([n[:, 2], n[:, 1], -n[:, 0]])


PAYLOAD_NODE_COLOUR = {
    "bottom_plate": "payload_bottom",
    "avionics_plate": "payload_avionics",
    "standoffs": "payload_standoff",
    "sleeves": "payload_sleeve",
    "m3_inserts": "payload_insert",
}


def build_payload(payload_glb: Path) -> GLB:
    g = GLB()
    data = read_glb_triangles(payload_glb)
    for node, colour in PAYLOAD_NODE_COLOUR.items():
        if node not in data:
            raise SystemExit(f"payload GLB {payload_glb} has no node {node!r}; found {sorted(data)}")
        for pos, nrm in data[node]:
            pos2 = payload_pos(pos)
            nrm2 = payload_nrm(nrm)
            g.add("payload_standard", node, colour, pos2, nrm2)
    g.write(MODELS / "payload_standard_stack.glb", "Payload_Standard_Stack",
            "HAWK WORKS pixhawk-6x-reference tools/generate_viewer_models.py (from payload-standard models/payload_standard.glb)")
    return g


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--holybro-dir", type=Path, required=True,
                    help="directory containing the official pixhawk6x-REV8-basev2-A-rc08.stp and Pixhawk-Basemini-3D-simple.stp")
    ap.add_argument("--payload-glb", type=Path, default=PAYLOAD_GLB_DEFAULT,
                    help="path to payload-standard/models/payload_standard.glb (sibling checkout by default)")
    args = ap.parse_args()

    paths = {key: args.holybro_dir / fn for key, (fn, _sha) in HOLYBRO_FILES.items()}
    for key, path in paths.items():
        if not path.is_file():
            sys.exit(f"missing {path}\nDownload it from https://docs.holybro.com/autopilot/pixhawk-baseboards/download")
        digest = sha256(path)
        if digest != HOLYBRO_FILES[key][1]:
            print(f"warning: {path.name} SHA-256 differs from the tuned revision ({digest})", file=sys.stderr)
    if not args.payload_glb.is_file():
        sys.exit(f"missing payload GLB: {args.payload_glb} (checkout payload-standard as a sibling, or pass --payload-glb)")
    print(f"payload source: {args.payload_glb}  sha256={sha256(args.payload_glb)}")

    parts = _open_step(paths["assembly"])
    if [len(s) for _n, s in parts] != [6, 125]:
        print(f"warning: expected 6 baseboard + 125 module solids, got {[len(s) for _n, s in parts]}", file=sys.stderr)
    base_solids, module_solids = parts[0][1], parts[1][1]

    print("module:")
    build_module(module_solids)
    print("baseboard v2A:")
    build_v2a(base_solids)
    print("baseboard mini:")
    build_mini(_open_step(paths["mini"]))
    print("payload standard:")
    build_payload(args.payload_glb)


if __name__ == "__main__":
    main()
