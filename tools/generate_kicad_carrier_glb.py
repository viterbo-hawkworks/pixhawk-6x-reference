#!/usr/bin/env python3
"""Build ``models/kicad_carriers.glb`` from the four KiCad reference carriers.

Reads the generated carrier boards (text S-expressions, no pcbnew/CAD kernel needed):

    kicad/carriers/pixhawk6x-plain-x1/pixhawk6x-plain-x1.kicad_pcb
    kicad/carriers/pixhawk6x-plain-pab/pixhawk6x-plain-pab.kicad_pcb
    kicad/carriers/pixhawk6x-avionics-plate/pixhawk6x-avionics-plate.kicad_pcb
    kicad/carriers/cm5-avionics-plate/cm5-avionics-plate.kicad_pcb

and writes one GLB with four top-level group nodes (viewer layer `node` names):

    kicad_carrier_x1              plain X1-only carrier, 62 x 46 mm
    kicad_carrier_pab             plain full-PAB carrier, 62 x 46 mm
    kicad_carrier_avionics_plate  Pixhawk 6X FMU-breakout carrier, 210 x 210 mm R5 diamond
    kicad_carrier_cm5_avionics    Raspberry Pi CM5 socket-site carrier, 210 x 210 mm R5 diamond

Coordinate frame ("stack frame" of the shared viewer, glTF Y up, metres in the GLB):
the official assembly frame, where the module PCB centre is at X = +3.0 mm, Z = 0 and
carrier PCB top surfaces sit at Y = +2.0 mm (the official baseboard PCB top).  X is
right in the carrier top view (X1 side +), -Z is "up" in the carrier top view:

  * small carriers: module centre at board (28, 23) mm:
        X = 3.0 + (x_kicad - 28.0),  Z = y_kicad - 23.0,  Y = 2.0 - depth_below_top
  * Avionics-Plate-shaped carrier: plate centre at board (110, 110) mm, plate frame
    (X across, Y depth, Y up) -> board (X_k = 110 + X_p, Y_k = 110 - Y_p) and, as in
    the Payload Standard stack, plate -> viewer (X = 3.0 - Y_p, Z = -X_p):
        X = y_kicad - 107.0,  Z = 110.0 - x_kicad,  Y = 2.0 - depth_below_top

What is modelled per carrier: PCB body (outline + Edge.Cuts cut-outs, real thickness,
board green), F.Cu tracks (lighter green "copper under mask"), pads (gold; PTH with a
dark drill, NPTH dark), F.SilkS graphics (white; text is omitted) and drill holes.
Zones / ground pours are not modelled as meshes.  This is a first-party visual model
generated from the KiCad boards - it contains no Holybro or other vendor CAD.

Requirements: Python 3 with numpy and pygltflib (pip install numpy pygltflib).  Run from
the repository root after tools/generate_kicad_carriers.py:

    python tools/generate_kicad_carrier_glb.py
"""
from __future__ import annotations

import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from pygltflib import (
    GLTF2, Accessor, Asset, Attributes, Buffer, BufferView, Material, Mesh, Node,
    PbrMetallicRoughness, Primitive, Scene,
)

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
CARRIERS = REPO / "kicad" / "carriers"
OUT = REPO / "models" / "kicad_carriers.glb"
sys.path.insert(0, str(TOOLS))

import kicad_sexp  # noqa: E402

TOP_Y = 2.0            # viewer Y (mm) of the carrier PCB top surface = official baseboard PCB top
MODULE_XY = (28.0, 23.0)
AV_ORIGIN = 110.0

# linear RGB
BOARD = (0.020, 0.105, 0.070)
BOARD_EDGE = (0.032, 0.062, 0.050)
TRACE = (0.085, 0.330, 0.205)
PAD = (0.780, 0.590, 0.210)
HOLE = (0.006, 0.007, 0.008)
SILK = (0.820, 0.820, 0.780)


def material_props(rgb):
    if rgb == PAD:
        return 0.82, 0.30
    if rgb == TRACE:
        return 0.05, 0.45
    if rgb == HOLE:
        return 0.0, 0.80
    if rgb == SILK:
        return 0.0, 0.78
    if rgb == BOARD_EDGE:
        return 0.05, 0.70
    return 0.05, 0.60


# ---------------------------------------------------------------------------
# 2D helpers (viewer XZ plane, mm)
# ---------------------------------------------------------------------------

def rot(u: float, v: float, deg: float) -> tuple[float, float]:
    """KiCad visual rotation (positive = CCW on screen, board Y points down)."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (u * c + v * s, -u * s + v * c)


def signed_area(loop):
    n = len(loop)
    return 0.5 * sum(loop[i][0] * loop[(i + 1) % n][1] - loop[(i + 1) % n][0] * loop[i][1] for i in range(n))


def ensure_ccw(loop):
    return list(loop) if signed_area(loop) > 0 else list(reversed(loop))


def ensure_cw(loop):
    return list(loop) if signed_area(loop) < 0 else list(reversed(loop))


def point_in_poly(pt, poly) -> bool:
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xi:
                inside = not inside
    return inside


def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segs_proper_intersect(a, b, c, d, eps=1e-9) -> bool:
    d1, d2 = _orient(c, d, a), _orient(c, d, b)
    d3, d4 = _orient(a, b, c), _orient(a, b, d)
    return ((d1 > eps and d2 < -eps) or (d1 < -eps and d2 > eps)) and \
           ((d3 > eps and d4 < -eps) or (d3 < -eps and d4 > eps))


def _dist2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def _same(a, b, eps=1e-7):
    return _dist2(a, b) <= eps * eps


def _point_in_tri(p, a, b, c) -> bool:
    # triangle a,b,c is CCW; inclusive of the boundary
    eps = 1e-9
    return _orient(a, b, p) >= -eps and _orient(b, c, p) >= -eps and _orient(c, a, p) >= -eps


def ear_clip(ring):
    """Ear-clip a (weakly simple) CCW polygon; returns triangle index triples."""
    pts = list(ring)
    idx = list(range(len(pts)))
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 200000:
        guard += 1
        n = len(idx)
        ear = False
        for k in range(n):
            i0, i1, i2 = idx[(k - 1) % n], idx[k], idx[(k + 1) % n]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if _orient(a, b, c) <= 1e-12:
                continue
            blocked = False
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                p = pts[j]
                if _same(p, a) or _same(p, b) or _same(p, c):
                    continue
                if _point_in_tri(p, a, b, c):
                    blocked = True
                    break
            if blocked:
                continue
            tris.append((i0, i1, i2))
            idx.pop(k)
            ear = True
            break
        if not ear:
            # drop a collinear / duplicate vertex if that is what is blocking the clip
            removed = False
            for k in range(n):
                i0, i1, i2 = idx[(k - 1) % n], idx[k], idx[(k + 1) % n]
                if abs(_orient(pts[i0], pts[i1], pts[i2])) <= 1e-10 or _same(pts[i1], pts[i2]):
                    idx.pop(k)
                    removed = True
                    break
            if not removed:
                raise RuntimeError("triangulation: ear clipping stuck")
    if len(idx) == 3:
        tris.append(tuple(idx))
    return [(pts[a], pts[b], pts[c]) for a, b, c in tris if abs(_orient(pts[a], pts[b], pts[c])) > 1e-12]


def triangulate_with_holes(outer, holes):
    """Triangulate a simple outer loop with interior hole loops (returns triangles of (x,z))."""
    ring = ensure_ccw(outer)
    hs = [ensure_cw(h) for h in holes]
    for hole in sorted(hs, key=lambda h: max(p[0] for p in h), reverse=True):
        hi = max(range(len(hole)), key=lambda i: hole[i][0])
        hpt = hole[hi]
        order = sorted(range(len(ring)), key=lambda i: _dist2(ring[i], hpt))
        bridge = None
        for ci in order:
            v = ring[ci]
            ok = True
            mid = ((hpt[0] + v[0]) * 0.5, (hpt[1] + v[1]) * 0.5)
            if not point_in_poly(mid, outer):
                continue
            for other in hs:
                if other is not hole and point_in_poly(mid, other):
                    ok = False
                    break
            if not ok:
                continue
            for loop in [ring] + hs:
                n = len(loop)
                for k in range(n):
                    a, b = loop[k], loop[(k + 1) % n]
                    if _same(a, hpt) or _same(b, hpt) or _same(a, v) or _same(b, v):
                        continue
                    if segs_proper_intersect(hpt, v, a, b):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                bridge = ci
                break
        if bridge is None:
            raise RuntimeError("triangulation: no visible bridge vertex for a hole")
        rot_hole = hole[hi:] + hole[:hi]
        ring = ring[:bridge + 1] + rot_hole + [rot_hole[0], ring[bridge]] + ring[bridge + 1:]
    return ear_clip(ring)


def arc_polyline(p1, pm, p2, n=10):
    ax, ay = p1
    bx, by = pm
    cx, cy = p2
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return [p1, p2]
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    a1 = math.atan2(ay - uy, ax - ux)
    am = (math.atan2(by - uy, bx - ux) - a1) % (2.0 * math.pi)
    a2 = (math.atan2(cy - uy, cx - ux) - a1) % (2.0 * math.pi)
    sweep = a2 if am <= a2 else a2 - 2.0 * math.pi
    return [(ux + r * math.cos(a1 + sweep * i / n), uy + r * math.sin(a1 + sweep * i / n)) for i in range(n + 1)]


def circle_poly(cx, cy, r, n=24, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(2.0 * math.pi * i / n), cy + ry * math.sin(2.0 * math.pi * i / n)) for i in range(n)]


def rounded_rect_poly(w, h, r, seg=4):
    hw, hh = w / 2.0, h / 2.0
    r = min(r, hw, hh)
    pts = []
    for cx, cy, a0 in ((hw - r, hh - r, 0.0), (-(hw - r), hh - r, 90.0), (-(hw - r), -(hh - r), 180.0), (hw - r, -(hh - r), 270.0)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90.0 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def ring_poly(inner, outer):
    """Quads between two same-length loops (for thick lines / rings)."""
    quads = []
    n = len(inner)
    for i in range(n):
        j = (i + 1) % n
        quads.append((inner[i], outer[i], outer[j], inner[j]))
    return quads


# ---------------------------------------------------------------------------
# .kicad_pcb parsing (text)
# ---------------------------------------------------------------------------

def _at(node):
    at = kicad_sexp.child(node, "at")
    if at is None:
        return 0.0, 0.0, 0.0
    x, y = float(at[1]), float(at[2])
    a = float(at[3]) if len(at) > 3 else None
    return x, y, a


def _xy(node, tag="start"):
    s = kicad_sexp.child(node, tag)
    return float(s[1]), float(s[2])


def _layer(node):
    l = kicad_sexp.child(node, "layer")
    return str(l[1]) if l is not None else ""


def _stroke(node, default=0.12):
    st = kicad_sexp.child(node, "stroke")
    if st is None:
        return default
    w = kicad_sexp.child(st, "width")
    return float(w[1]) if w is not None else default


def _pts(node):
    pts = kicad_sexp.child(node, "pts")
    out = []
    if pts is None:
        return out
    for item in pts:
        if not isinstance(item, list) or not item:
            continue
        if item[0] == "xy":
            out.append((float(item[1]), float(item[2])))
        elif item[0] == "arc":
            out.extend(arc_polyline(_xy(item), _xy(item, "mid"), _xy(item, "end"), 8)[1:])
    return out


def _graphic_polylines(node):
    """Turn a gr_*/fp_* shape into a list of 2D polylines (local coords)."""
    tag = node[0]
    if tag.endswith("_line"):
        return [[_xy(node), _xy(node, "end")]]
    if tag.endswith("_arc"):
        return [arc_polyline(_xy(node), _xy(node, "mid"), _xy(node, "end"), 10)]
    if tag.endswith("_rect"):   # closed loop (repeats its first point)
        (x1, y1), (x2, y2) = _xy(node), _xy(node, "end")
        return [[(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)]]
    if tag.endswith("_circle"):
        cx, cy = _xy(node, "center")
        ex, ey = _xy(node, "end")
        pts = circle_poly(cx, cy, math.hypot(ex - cx, ey - cy), 32)
        return [pts + [pts[0]]]
    if tag.endswith("_poly"):   # closed loop
        pts = _pts(node)
        return [pts + [pts[0]]] if pts else []
    return []


def load_board(path: Path) -> dict:
    root = kicad_sexp.parse(path.read_text(encoding="utf-8"))
    thickness = float(kicad_sexp.child(kicad_sexp.child(root, "general"), "thickness")[1])
    edge: list[list[tuple[float, float]]] = []
    tracks = []
    footprints = []
    for item in root:
        if not isinstance(item, list) or not item:
            continue
        tag = item[0]
        if tag in ("gr_line", "gr_arc", "gr_rect", "gr_poly", "gr_circle") and _layer(item) == "Edge.Cuts":
            edge.extend(_graphic_polylines(item))
        elif tag == "segment" and _layer(item) == "F.Cu":
            tracks.append({"start": _xy(item), "end": _xy(item, "end"), "width": float(kicad_sexp.child(item, "width")[1])})
        elif tag == "footprint":
            fx, fy, fa = _at(item)
            fa = fa or 0.0
            fp = {"at": (fx, fy, fa), "pads": [], "silk": []}
            for sub in item:
                if not isinstance(sub, list) or not sub:
                    continue
                if sub[0] == "pad":
                    fp["pads"].append(_parse_pad(sub, fx, fy, fa))
                elif sub[0] in ("fp_line", "fp_arc", "fp_rect", "fp_circle", "fp_poly") and _layer(sub) == "F.SilkS":
                    fp["silk"].append((sub, fx, fy, fa))
            footprints.append(fp)
    return {"thickness": thickness, "edge_polylines": edge, "tracks": tracks, "footprints": footprints}


def _parse_pad(node, fx, fy, fa):
    number = str(node[1])
    ptype, shape = str(node[2]), str(node[3])
    lx, ly, pa = _at(node)
    if pa is None:
        pa = fa
    cx, cy = rot(lx, ly, fa)
    cx += fx
    cy += fy
    size = kicad_sexp.child(node, "size")
    w, h = float(size[1]), float(size[2])
    drill = 0.0
    dnode = kicad_sexp.child(node, "drill")
    if dnode is not None:
        vals = [v for v in dnode[1:] if isinstance(v, str) and v not in ("oval", "offset")]
        if vals:
            drill = float(vals[0])
    rr = kicad_sexp.child(node, "roundrect_rratio")
    rratio = float(rr[1]) if rr is not None else 0.25
    layers = kicad_sexp.child(node, "layers")
    layer_set = {str(v) for v in layers[1:]} if layers is not None else set()
    return {"number": number, "type": ptype, "shape": shape, "center": (cx, cy), "angle": pa,
            "w": w, "h": h, "drill": drill, "rratio": rratio, "layers": layer_set}


def build_loops(polylines, tol=0.02):
    remaining = [list(p) for p in polylines if len(p) >= 2]
    loops = []
    while remaining:
        cur = remaining.pop(0)
        changed = True
        while changed:
            changed = False
            for i, pl in enumerate(remaining):
                if _same(cur[-1], pl[0], tol):
                    cur = cur + pl[1:]
                elif _same(cur[-1], pl[-1], tol):
                    cur = cur + list(reversed(pl))[1:]
                elif _same(cur[0], pl[0], tol):
                    cur = list(reversed(pl))[:-1] + cur
                elif _same(cur[0], pl[-1], tol):
                    cur = pl[:-1] + cur
                else:
                    continue
                remaining.pop(i)
                changed = True
                break
        if not _same(cur[0], cur[-1], tol):
            raise RuntimeError("Edge.Cuts loop is not closed")
        loops.append(cur[:-1])
    return loops


def classify_loops(loops):
    """Return (outer_loop, [hole_loops]) from closed loops in viewer XZ coordinates."""
    areas = [abs(signed_area(l)) for l in loops]
    i_out = max(range(len(loops)), key=lambda i: areas[i])
    outer = loops[i_out]
    holes = [l for i, l in enumerate(loops) if i != i_out and point_in_poly(l[0], outer)]
    return outer, holes


# ---------------------------------------------------------------------------
# GLB scene builder
# ---------------------------------------------------------------------------

class Scene3D:
    def __init__(self, name: str):
        self.name = name
        self.groups: dict[str, dict[tuple, list]] = {}   # carrier -> {(node, rgb): [(pts_mm (N,3), normals (N,3))]}

    def _bucket(self, carrier: str, node: str, rgb):
        # sub-node names are unique across the file: <carrier>_<part> (e.g. kicad_carrier_x1_pcb)
        g = self.groups.setdefault(carrier, {})
        return g.setdefault((f"{carrier}_{node}", rgb), [])

    # ---- flat 2D shapes above/below the board (viewer XZ plane, Y in mm) ----
    def flat_tri(self, carrier, node, rgb, tri_pts_xz, y_mm, up=True):
        """Add one triangle given by 3 (X,Z) mm points at height Y; winding fixed for +Y/-Y normal."""
        p = [(x, y_mm, z) for x, z in tri_pts_xz]
        n = face_normal(p)
        if (n[1] >= 0) != up:
            p = [p[0], p[2], p[1]]
            n = (-n[0], -n[1], -n[2])
        # one flat face normal per vertex (shape (1, 3, 3), matching the position block)
        self._bucket(carrier, node, rgb).append(
            (np.array([p], dtype=np.float64), np.array([[n, n, n]], dtype=np.float64)))

    def flat_fan(self, carrier, node, rgb, pts_xz, y_mm, up=True):
        """Convex polygon fan from its centroid."""
        cx = sum(p[0] for p in pts_xz) / len(pts_xz)
        cz = sum(p[1] for p in pts_xz) / len(pts_xz)
        for i in range(len(pts_xz)):
            a, b = pts_xz[i], pts_xz[(i + 1) % len(pts_xz)]
            self.flat_tri(carrier, node, rgb, [(cx, cz), a, b], y_mm, up)

    def flat_quad(self, carrier, node, rgb, a, b, c, d, y_mm, up=True):
        self.flat_tri(carrier, node, rgb, [a, b, c], y_mm, up)
        self.flat_tri(carrier, node, rgb, [a, c, d], y_mm, up)

    def thick_line(self, carrier, node, rgb, a, b, width, y_mm):
        dx, dz = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dz)
        if length < 1e-9:
            return
        nx, nz = -dz / length * width / 2.0, dx / length * width / 2.0
        self.flat_quad(carrier, node, rgb, (a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz),
                       (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz), y_mm)

    def side_quad(self, carrier, node, rgb, a, b, y_top, y_bot, outward_xz):
        """Vertical wall between top and bottom edges a->b (XZ points), facing outward_xz."""
        p = [(a[0], y_top, a[1]), (b[0], y_top, b[1]), (b[0], y_bot, b[1]), (a[0], y_bot, a[1])]
        n = face_normal(p[:3])
        want = (outward_xz[0], 0.0, outward_xz[1])
        if n[0] * want[0] + n[2] * want[2] < 0:
            p = [p[0], p[3], p[2], p[1]]
            n = (-n[0], -n[1], -n[2])
        tris = [p[0], p[1], p[2], p[0], p[2], p[3]]
        nr = [n, n, n, n, n, n]
        self._bucket(carrier, node, rgb).append((np.array([tris], dtype=np.float64), np.array([nr], dtype=np.float64)))

    # ---- output ------------------------------------------------------------
    def write(self, path: Path, generator: str):
        g = GLTF2()
        blob = bytearray()
        mat_index: dict[tuple, int] = {}

        def add_view(data: bytes, target: int = 34962) -> int:
            while len(blob) % 4:
                blob.append(0)
            off = len(blob)
            blob.extend(data)
            g.bufferViews.append(BufferView(buffer=0, byteOffset=off, byteLength=len(data), target=target))
            return len(g.bufferViews) - 1

        def add_material(rgb) -> int:
            key = tuple(round(float(c), 4) for c in rgb)
            if key not in mat_index:
                metal, rough = material_props(rgb)
                g.materials.append(Material(
                    name="kicad_%02x%02x%02x" % tuple(int(round(min(1.0, max(0.0, c)) * 255)) for c in rgb),
                    pbrMetallicRoughness=PbrMetallicRoughness(
                        baseColorFactor=[rgb[0], rgb[1], rgb[2], 1.0], metallicFactor=metal, roughnessFactor=rough),
                    doubleSided=True))
                mat_index[key] = len(g.materials) - 1
            return mat_index[key]

        root_children = []
        tri_total = 0
        for carrier in self.groups:
            buckets = self.groups[carrier]
            by_node: dict[str, list] = defaultdict(list)
            for (node, rgb), chunks in sorted(buckets.items(), key=lambda kv: (kv[0][0], kv[0][1])):
                pos = np.vstack([c[0] for c in chunks]).reshape(-1, 3) / 1000.0  # metres
                nrm = np.vstack([c[1] for c in chunks]).reshape(-1, 3)
                nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
                pv = add_view(pos.astype(np.float32).tobytes())
                nv = add_view(nrm.astype(np.float32).tobytes())
                g.accessors.append(Accessor(bufferView=pv, componentType=5126, count=len(pos), type="VEC3",
                                            min=[float(v) for v in pos.min(axis=0)], max=[float(v) for v in pos.max(axis=0)]))
                g.accessors.append(Accessor(bufferView=nv, componentType=5126, count=len(nrm), type="VEC3"))
                g.meshes.append(Mesh(name=f"{carrier}_{node}__mat", primitives=[Primitive(
                    attributes=Attributes(POSITION=len(g.accessors) - 2, NORMAL=len(g.accessors) - 1),
                    material=add_material(rgb), mode=4)]))
                g.nodes.append(Node(name=f"{node}__part_{len(by_node[node])}", mesh=len(g.meshes) - 1))
                by_node[node].append(len(g.nodes) - 1)
                tri_total += len(pos) // 3
            node_children = []
            for node, parts in by_node.items():
                g.nodes.append(Node(name=node, children=parts))
                node_children.append(len(g.nodes) - 1)
            g.nodes.append(Node(name=carrier, children=node_children))
            root_children.append(len(g.nodes) - 1)

        g.nodes.append(Node(name=self.name, children=root_children))
        g.scenes.append(Scene(name="kicad_carriers", nodes=[len(g.nodes) - 1]))
        g.scene = 0
        g.assets = [Asset(version="2.0", generator=generator)]
        g.buffers = [Buffer(byteLength=len(blob))]
        g.set_binary_blob(bytes(blob))
        g.save_binary(str(path))
        return len(blob), tri_total


def face_normal(p):
    ax, ay, az = p[1][0] - p[0][0], p[1][1] - p[0][1], p[1][2] - p[0][2]
    bx, by, bz = p[2][0] - p[0][0], p[2][1] - p[0][1], p[2][2] - p[0][2]
    nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
    length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return (nx / length, ny / length, nz / length)


# ---------------------------------------------------------------------------
# Carrier -> viewer mapping
# ---------------------------------------------------------------------------

class CarrierModel:
    """Adds one KiCad carrier board to the Scene3D in the viewer stack frame."""

    def __init__(self, scene: Scene3D, carrier: str, board: dict, kind: str):
        self.scene = scene
        self.carrier = carrier
        self.board = board
        self.kind = kind
        self.thickness = board["thickness"]

    # 2D board coords -> viewer XZ (mm)
    def xz(self, xk: float, yk: float) -> tuple[float, float]:
        if self.kind == "avionics":
            return (yk - 107.0, 110.0 - xk)
        return (3.0 + xk - MODULE_XY[0], yk - MODULE_XY[1])

    def pts_xz(self, pts):
        return [self.xz(x, y) for x, y in pts]

    def build(self):
        s, c = self.scene, self.carrier
        outer, holes = classify_loops(build_loops(self.board["edge_polylines"]))
        outer_xz = self.pts_xz(outer)
        holes_xz = [self.pts_xz(h) for h in holes]
        tris = triangulate_with_holes(outer_xz, holes_xz)
        y_top, y_bot = TOP_Y, TOP_Y - self.thickness
        for tri in tris:
            s.flat_tri(c, "pcb", BOARD, tri, y_top, up=True)
            s.flat_tri(c, "pcb", BOARD, tri, y_bot, up=False)
        # side walls (outer CCW, holes CW -> outward normal is the right-hand normal of each edge)
        for loop in [ensure_ccw(outer_xz)] + [ensure_cw(h) for h in holes_xz]:
            n = len(loop)
            for i in range(n):
                a, b = loop[i], loop[(i + 1) % n]
                dx, dz = b[0] - a[0], b[1] - a[1]
                length = math.hypot(dx, dz)
                if length < 1e-9:
                    continue
                s.side_quad(c, "pcb", BOARD_EDGE, a, b, y_top, y_bot, (dz / length, -dx / length))

        # F.Cu tracks (soldermask over copper)
        for tr in self.board["tracks"]:
            self._track(tr)

        # footprints: pads, drills, silk
        for fp in self.board["footprints"]:
            for pad in fp["pads"]:
                self._pad(pad)
            for node, fx, fy, fa in fp["silk"]:
                self._silk(node, fx, fy, fa)

    def _track(self, tr):
        s, c = self.scene, self.carrier
        a, b = self.xz(*tr["start"]), self.xz(*tr["end"])
        w = tr["width"]
        dx, dz = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dz)
        if length < 1e-9:
            return
        ux, uz = dx / length, dz / length
        nx, nz = -uz, ux
        pts = []
        # semicircle cap at b, then at a
        for i in range(7):
            ang = math.pi * i / 6.0
            pts.append((b[0] + (nx * math.cos(ang) + ux * math.sin(ang)) * w / 2.0,
                        b[1] + (nz * math.cos(ang) + uz * math.sin(ang)) * w / 2.0))
        for i in range(7):
            ang = math.pi * i / 6.0
            pts.append((a[0] - (nx * math.cos(ang) + ux * math.sin(ang)) * w / 2.0,
                        a[1] - (nz * math.cos(ang) + uz * math.sin(ang)) * w / 2.0))
        s.flat_fan(c, "copper", TRACE, pts, TOP_Y + 0.035, up=True)

    def _pad(self, pad):
        s, c = self.scene, self.carrier
        on_top = ("F.Cu" in pad["layers"]) or ("*.Cu" in pad["layers"])
        if not on_top:
            return
        shape, w, h = pad["shape"], pad["w"], pad["h"]
        if shape == "circle":
            local = circle_poly(0.0, 0.0, w / 2.0, 28)
        elif shape == "oval":
            if w >= h:
                local = rounded_rect_poly(w, h, h / 2.0, 6)
            else:
                local = [(v, u) for u, v in rounded_rect_poly(h, w, w / 2.0, 6)]
        elif shape == "roundrect":
            local = rounded_rect_poly(w, h, pad["rratio"] * min(w, h), 5)
        else:  # rect / trapezoid / custom fallback
            local = [(-w / 2.0, -h / 2.0), (w / 2.0, -h / 2.0), (w / 2.0, h / 2.0), (-w / 2.0, h / 2.0)]
        cx, cy = pad["center"]
        ang = pad["angle"]
        board_pts = []
        for u, v in local:
            ru, rv = rot(u, v, ang)
            board_pts.append((cx + ru, cy + rv))
        xz = self.pts_xz(board_pts)
        drill = pad["drill"]
        is_th = pad["type"] in ("thru_hole", "np_thru_hole")
        if is_th and pad["type"] == "thru_hole":
            s.flat_fan(c, "pads", PAD, xz, TOP_Y + 0.055, up=True)
            hx, hz = self.xz(cx, cy)
            s.flat_fan(c, "holes", HOLE, circle_poly(hx, hz, drill / 2.0, 24), TOP_Y + 0.072, up=True)
        elif pad["type"] == "np_thru_hole":
            hx, hz = self.xz(cx, cy)
            s.flat_fan(c, "holes", BOARD_EDGE, circle_poly(hx, hz, drill / 2.0 + 0.10, 28), TOP_Y + 0.03, up=True)
            s.flat_fan(c, "holes", HOLE, circle_poly(hx, hz, drill / 2.0, 28), TOP_Y + 0.045, up=True)
        else:
            s.flat_fan(c, "pads", PAD, xz, TOP_Y + 0.055, up=True)

    def _silk(self, node, fx, fy, fa):
        s, c = self.scene, self.carrier
        y = TOP_Y + 0.07
        tag = node[0]
        width = _stroke(node, 0.12)

        def xf(p):
            rx, ry = rot(p[0], p[1], fa)
            return self.xz(rx + fx, ry + fy)

        if tag == "fp_poly":
            pts = _pts(node)
            fill = kicad_sexp.child(node, "fill")
            filled = fill is not None and str(fill[1]) == "solid"
            bpts = [xf(p) for p in pts]
            if filled:
                s.flat_fan(c, "silk", SILK, bpts, y, up=True)
            else:
                for i in range(len(bpts)):
                    s.thick_line(c, "silk", SILK, bpts[i], bpts[(i + 1) % len(bpts)], width, y)
            return
        for pl in _graphic_polylines(node):
            bpts = [xf(p) for p in pl]
            for i in range(len(bpts) - 1):
                s.thick_line(c, "silk", SILK, bpts[i], bpts[i + 1], width, y)


CARRIERS_SPEC = [
    ("kicad_carrier_x1", "pixhawk6x-plain-x1", "small"),
    ("kicad_carrier_pab", "pixhawk6x-plain-pab", "small"),
    ("kicad_carrier_avionics_plate", "pixhawk6x-avionics-plate", "avionics"),
    ("kicad_carrier_cm5_avionics", "cm5-avionics-plate", "avionics"),
]


def main() -> None:
    scene = Scene3D("KiCadCarriers")
    for carrier, project, kind in CARRIERS_SPEC:
        pcb = CARRIERS / project / f"{project}.kicad_pcb"
        board = load_board(pcb)
        CarrierModel(scene, carrier, board, kind).build()
        print(f"read {pcb.relative_to(REPO)} (thickness {board['thickness']} mm, "
              f"{len(board['tracks'])} tracks, {sum(len(f['pads']) for f in board['footprints'])} pads)")
    size, tris = scene.write(OUT, "pixhawk-6x-reference tools/generate_kicad_carrier_glb.py")
    print(f"wrote {OUT.relative_to(REPO)} ({size / 1e6:.2f} MB, {tris} triangles)")


if __name__ == "__main__":
    main()
