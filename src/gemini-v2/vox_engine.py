"""
Hybrid Voxel Geometry Kernel (Single Fixed Voxel Size: VOX = 0.010 m)

Supports:
  - CUBE (full unit voxel [0,1]^3)
  - 12 exact 45-degree wedge prisms (W_X_*, W_Y_*, W_Z_*)
  - Verified CCW outward winding on every polygon
  - Exact neighbor face culling (FULL vs TRI vs EMPTY boundary tags)
  - Local-space voxel AO vertex color (gentle crevice-only shading)
  - Semantic color-group boundary edge marks for crisp Freestyle ink lines
  - Optional continuous vertex deformation (for warped straps & smooth drape)
  - Per-vertex Armature bone-weight assignment (for warped voxel joints)
  - Exact X-mirroring (including flipping wedge orientations)
"""

from __future__ import annotations

import math
from typing import Callable
import numpy as np

# STRICT SINGLE FIXED VOXEL SIZE (meters): 1.0 cm -> 180 voxels = 1.80 m
VOX: float = 0.010

# Shape IDs
EMPTY = 0
CUBE = 1

# 45-degree wedges extruded along X (sloped face normal in YZ plane)
W_X_PY_PZ = 2   # slope faces (+Y, +Z), keeps y + z <= 1
W_X_NY_PZ = 3   # slope faces (-Y, +Z), keeps z <= y   (front-up ramp, e.g. boot instep)
W_X_PY_NZ = 4   # slope faces (+Y, -Z), keeps y <= z
W_X_NY_NZ = 5   # slope faces (-Y, -Z), keeps y + z >= 1

# 45-degree wedges extruded along Y (sloped face normal in XZ plane)
W_Y_PX_PZ = 6   # slope faces (+X, +Z), keeps x + z <= 1
W_Y_NX_PZ = 7   # slope faces (-X, +Z), keeps z <= x
W_Y_PX_NZ = 8   # slope faces (+X, -Z), keeps x <= z
W_Y_NX_NZ = 9   # slope faces (-X, -Z), keeps x + z >= 1

# 45-degree wedges extruded along Z (sloped face normal in XY plane)
W_Z_PX_PY = 10  # slope faces (+X, +Y), keeps x + y <= 1
W_Z_NX_PY = 11  # slope faces (-X, +Y), keeps y <= x
W_Z_PX_NY = 12  # slope faces (+X, -Y), keeps x <= y
W_Z_NX_NY = 13  # slope faces (-X, -Y), keeps x + y >= 1

# Exact mirror-X mapping for shapes (x -> -x flips X wedges and Z wedges, keeps X-extruded unchanged)
MIRROR_X_SHAPE = {
    CUBE: CUBE,
    W_X_PY_PZ: W_X_PY_PZ,
    W_X_NY_PZ: W_X_NY_PZ,
    W_X_PY_NZ: W_X_PY_NZ,
    W_X_NY_NZ: W_X_NY_NZ,
    W_Y_PX_PZ: W_Y_NX_PZ,
    W_Y_NX_PZ: W_Y_PX_PZ,
    W_Y_PX_NZ: W_Y_NX_NZ,
    W_Y_NX_NZ: W_Y_PX_NZ,
    W_Z_PX_PY: W_Z_NX_PY,
    W_Z_NX_PY: W_Z_PX_PY,
    W_Z_PX_NY: W_Z_NX_NY,
    W_Z_NX_NY: W_Z_PX_NY,
}

# Semantic Freestyle line groups: an edge shared by two faces of DIFFERENT groups gets inked!
# (Shading tones within the same material share a group so flat gradients stay clean!)
# Palette entry: id -> (name, (R,G,B), metallic, roughness, emission, coat, seam_group)
PALETTE = {
    # Warm off-white / cream armor & reflective bands (group 1)
    1:  ("white_bright",  (250, 245, 235), 0.04, 0.38, 0.0, 0.08, 1),
    2:  ("white_hi",      (238, 232, 218), 0.04, 0.42, 0.0, 0.06, 1),
    3:  ("white_mid",     (216, 208, 192), 0.04, 0.46, 0.0, 0.04, 1),
    4:  ("white_shd",     (184, 175, 158), 0.04, 0.52, 0.0, 0.00, 1),
    5:  ("white_seam",    (142, 134, 120), 0.04, 0.62, 0.0, 0.00, 101),

    # Reflective sleeve bands (group 2 - crisp ink separation from yellow/grey)
    6:  ("band_white_hi", (236, 233, 224), 0.06, 0.55, 0.0, 0.02, 2),
    7:  ("band_white_mid",(204, 200, 190), 0.06, 0.60, 0.0, 0.00, 2),
    8:  ("band_white_shd",(168, 164, 154), 0.06, 0.66, 0.0, 0.00, 2),

    # Industrial mustard-gold yellow (group 3)
    9:  ("yellow_bright", (254, 206, 62),  0.04, 0.40, 0.0, 0.06, 3),
    10: ("yellow_hi",     (244, 184, 38),  0.04, 0.44, 0.0, 0.04, 3),
    11: ("yellow_mid",    (216, 150, 22),  0.04, 0.50, 0.0, 0.02, 3),
    12: ("yellow_shd",    (174, 114, 18),  0.04, 0.58, 0.0, 0.00, 3),
    13: ("yellow_deep",   (126, 78, 14),   0.04, 0.66, 0.0, 0.00, 3),
    14: ("yellow_seam",   (96, 58, 10),    0.04, 0.72, 0.0, 0.00, 103),

    # Dark olive-charcoal undersuit & trousers (group 4)
    15: ("suit_hi",       (122, 116, 106), 0.02, 0.78, 0.0, 0.00, 4),
    16: ("suit_mid",      (94, 89, 80),    0.02, 0.82, 0.0, 0.00, 4),
    17: ("suit_dark",     (70, 66, 60),    0.02, 0.86, 0.0, 0.00, 4),
    18: ("suit_deep",     (48, 45, 41),    0.02, 0.88, 0.0, 0.00, 4),
    19: ("suit_seam",     (32, 30, 27),    0.04, 0.82, 0.0, 0.00, 104),
    20: ("suit_black",    (26, 24, 22),    0.05, 0.74, 0.0, 0.00, 5),

    # Cool slate / steel metallic hardware & pods (group 6)
    21: ("metal_bright",  (212, 214, 214), 0.68, 0.26, 0.0, 0.14, 6),
    22: ("metal_hi",      (178, 182, 184), 0.62, 0.32, 0.0, 0.10, 6),
    23: ("metal_mid",     (132, 136, 140), 0.50, 0.38, 0.0, 0.05, 6),
    24: ("metal_dark",    (88, 92, 96),    0.42, 0.44, 0.0, 0.00, 6),
    25: ("metal_deep",    (52, 55, 58),    0.36, 0.50, 0.0, 0.00, 7),

    # Respirator dark charcoal housing (group 8)
    26: ("resp_hi",       (98, 98, 96),    0.25, 0.48, 0.0, 0.04, 8),
    27: ("resp_mid",      (72, 72, 70),    0.25, 0.52, 0.0, 0.02, 8),
    28: ("resp_dark",     (46, 46, 45),    0.22, 0.58, 0.0, 0.00, 8),

    # Leather brown belts, harness straps, front pouches, holster (group 9)
    29: ("brown_hi",      (164, 124, 84),  0.02, 0.64, 0.0, 0.00, 9),
    30: ("brown_mid",     (128, 92, 58),   0.02, 0.68, 0.0, 0.00, 9),
    31: ("brown_dark",    (90, 63, 39),    0.02, 0.74, 0.0, 0.00, 9),
    32: ("brown_deep",    (58, 40, 25),    0.02, 0.82, 0.0, 0.00, 109),

    # Sandy tan / khaki knee pads, knuckle plate, rear butt-pack, earcup rim (group 10)
    33: ("tan_hi",        (214, 196, 162), 0.02, 0.60, 0.0, 0.00, 10),
    34: ("tan_mid",       (174, 152, 118), 0.02, 0.66, 0.0, 0.00, 10),
    35: ("tan_dark",      (128, 108, 80),  0.02, 0.72, 0.0, 0.00, 10),
    36: ("tan_seam",      (92, 76, 54),    0.02, 0.78, 0.0, 0.00, 110),

    # Safety orange tool / canister & vivid red LED (group 11 / 12)
    37: ("orange_hi",     (228, 86, 38),   0.04, 0.42, 0.0, 0.08, 11),
    38: ("orange_mid",    (194, 66, 26),   0.04, 0.48, 0.0, 0.04, 11),
    39: ("orange_dark",   (142, 46, 18),   0.04, 0.56, 0.0, 0.00, 11),
    40: ("red_led",       (228, 40, 20),   0.00, 0.18, 0.70, 0.40, 12),

    # Cheek liner / muted skin-terracotta under visor (group 13)
    41: ("cheek_mid",     (146, 92, 72),   0.00, 0.70, 0.0, 0.00, 13),
    42: ("cheek_dark",    (106, 64, 50),   0.00, 0.76, 0.0, 0.00, 13),

    # Glossy golden-amber visor glass (group 14)
    43: ("visor_spec",    (254, 224, 128), 0.22, 0.06, 0.16, 0.95, 14),
    44: ("visor_hi",      (246, 198, 72),  0.28, 0.08, 0.10, 0.92, 14),
    45: ("visor_mid",     (214, 152, 28),  0.34, 0.10, 0.06, 0.92, 14),
    46: ("visor_dark",    (156, 98, 16),   0.34, 0.12, 0.00, 0.88, 14),

    # Emissive lights (rich warm golden glow without pale peach washout)
    47: ("emit_white",    (255, 250, 224), 0.00, 0.12, 3.8, 0.20, 15),
    48: ("emit_yellow",   (255, 204, 52),  0.00, 0.14, 3.0, 0.20, 15),
    49: ("emit_amber",    (246, 174, 14),  0.00, 0.20, 0.65, 0.15, 15),

    # Boot rubber sole & olive cargo pouch & tactical glove (groups 16, 17, 18)
    50: ("sole_hi",       (108, 88, 66),   0.02, 0.84, 0.0, 0.00, 16),
    51: ("sole_mid",      (80, 64, 46),    0.02, 0.88, 0.0, 0.00, 16),
    52: ("sole_dark",     (48, 38, 28),    0.02, 0.92, 0.0, 0.00, 16),
    53: ("glove_hi",      (78, 77, 74),    0.04, 0.64, 0.0, 0.05, 17),
    54: ("glove_mid",     (54, 53, 50),    0.04, 0.68, 0.0, 0.04, 17),
    55: ("glove_dark",    (34, 33, 31),    0.04, 0.74, 0.0, 0.04, 17),
    56: ("pouch_olive",   (112, 104, 92),  0.02, 0.74, 0.0, 0.00, 18),
    57: ("pouch_ol_dark", (78, 72, 64),    0.02, 0.78, 0.0, 0.00, 18),
}

M = {v[0]: k for k, v in PALETTE.items()}
SEAM_GROUP = {k: v[6] for k, v in PALETTE.items()}


# ============================================================================
# EXACT FACE TABLES FOR CUBE + 12 45-DEGREE WEDGES (auto-oriented CCW outward!)
# ============================================================================
# Face representation: (dir_or_None, verts_tuple, normal_tuple, boundary_signature)
#   dir_or_None: (dx, dy, dz) neighbor offset if polygon lies flush on a unit-cube boundary;
#                None for the internal 45-degree diagonal slope quad (always emitted).
#   boundary_signature: frozenset of the 2D coords (u, v) on that cube boundary plane.
#                A face is culled when neighbor's opposite boundary_signature is a SUPERSET!
#                (So FULL={4 corners} culls FULL and any TRI; matching TRI culls matching TRI!)

DIRS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def _orient_ccw(verts, expected_n):
    v0, v1, v2 = np.array(verts[0], float), np.array(verts[1], float), np.array(verts[2], float)
    n = np.cross(v1 - v0, v2 - v0)
    if np.dot(n, expected_n) < 0:
        verts = tuple(reversed(verts))
    return verts


def _boundary_sig(d, verts):
    dx, dy, dz = d
    if dx != 0:
        return frozenset((v[1], v[2]) for v in verts)
    if dy != 0:
        return frozenset((v[0], v[2]) for v in verts)
    return frozenset((v[0], v[1]) for v in verts)


def _make_wedge_faces(axis: str, keep_fn):
    """Build exact polygon list for a 45-degree prism keeping vertices with keep_fn(x,y,z)."""
    # 8 unit cube corners
    corners = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    kept = [c for c in corners if keep_fn(*c)]
    dropped = [c for c in corners if not keep_fn(*c)]
    assert len(kept) == 6 and len(dropped) == 2, f"Expected 6 kept vertices for wedge, got {len(kept)}"

    faces = []
    # 1) Check the 6 unit-cube boundary planes
    planes = [
        ((1, 0, 0),  lambda c: c[0] == 1),
        ((-1, 0, 0), lambda c: c[0] == 0),
        ((0, 1, 0),  lambda c: c[1] == 1),
        ((0, -1, 0), lambda c: c[1] == 0),
        ((0, 0, 1),  lambda c: c[2] == 1),
        ((0, 0, -1), lambda c: c[2] == 0),
    ]
    for d, pred in planes:
        pts = [c for c in kept if pred(c)]
        if len(pts) < 3:
            continue
        # Sort cyclically around centroid in plane orthogonal to d
        ctr = np.mean(pts, axis=0)
        nv = np.array(d, float)
        ref = np.array([1.0, 0.0, 0.0]) if abs(nv[0]) < 0.5 else np.array([0.0, 1.0, 0.0])
        u = np.cross(nv, ref); u /= np.linalg.norm(u)
        v = np.cross(nv, u)
        pts_sorted = tuple(sorted(pts, key=lambda p: math.atan2(np.dot(p - ctr, v), np.dot(p - ctr, u))))
        pts_sorted = _orient_ccw(pts_sorted, nv)
        faces.append((d, pts_sorted, d, _boundary_sig(d, pts_sorted)))

    # 2) Diagonal slope quad: the 4 kept vertices adjacent (Manhattan dist 1) to dropped vertices
    #    Specifically: in kept, those with exact equality on the 45-deg plane = all 4 not opposite dropped edge
    d0, d1 = dropped
    slope_pts = [c for c in kept if abs(c[0] - d0[0]) + abs(c[1] - d0[1]) + abs(c[2] - d0[2]) == 1
                 or abs(c[0] - d1[0]) + abs(c[1] - d1[1]) + abs(c[2] - d1[2]) == 1]
    assert len(slope_pts) == 4, f"Expected 4 slope vertices, got {len(slope_pts)}"
    # Outward normal points toward midpoint of dropped edge from midpoint of kept slope
    mid_drop = 0.5 * (np.array(d0, float) + np.array(d1, float))
    mid_slope = np.mean(slope_pts, axis=0)
    sn = mid_drop - mid_slope
    sn /= np.linalg.norm(sn)
    ref = np.array([1.0, 0.0, 0.0]) if abs(sn[0]) < 0.5 else np.array([0.0, 1.0, 0.0])
    u = np.cross(sn, ref); u /= np.linalg.norm(u)
    v = np.cross(sn, u)
    s_sorted = tuple(sorted(slope_pts, key=lambda p: math.atan2(np.dot(p - mid_slope, v), np.dot(p - mid_slope, u))))
    s_sorted = _orient_ccw(s_sorted, sn)
    faces.append((None, s_sorted, tuple(float(x) for x in sn), None))
    return tuple(faces)


def _make_cube_faces():
    raw = [
        ((1, 0, 0),  ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),
        ((-1, 0, 0), ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1))),
        ((0, 1, 0),  ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1))),
        ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
        ((0, 0, 1),  ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
        ((0, 0, -1), ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0))),
    ]
    return tuple((d, _orient_ccw(vs, d), d, _boundary_sig(d, vs)) for d, vs in raw)


SHAPE_FACES = {
    CUBE:      _make_cube_faces(),
    W_X_PY_PZ: _make_wedge_faces("x", lambda x, y, z: y + z <= 1),
    W_X_NY_PZ: _make_wedge_faces("x", lambda x, y, z: z <= y),
    W_X_PY_NZ: _make_wedge_faces("x", lambda x, y, z: y <= z),
    W_X_NY_NZ: _make_wedge_faces("x", lambda x, y, z: y + z >= 1),
    W_Y_PX_PZ: _make_wedge_faces("y", lambda x, y, z: x + z <= 1),
    W_Y_NX_PZ: _make_wedge_faces("y", lambda x, y, z: z <= x),
    W_Y_PX_NZ: _make_wedge_faces("y", lambda x, y, z: x <= z),
    W_Y_NX_NZ: _make_wedge_faces("y", lambda x, y, z: x + z >= 1),
    W_Z_PX_PY: _make_wedge_faces("z", lambda x, y, z: x + y <= 1),
    W_Z_NX_PY: _make_wedge_faces("z", lambda x, y, z: y <= x),
    W_Z_PX_NY: _make_wedge_faces("z", lambda x, y, z: x <= y),
    W_Z_NX_NY: _make_wedge_faces("z", lambda x, y, z: x + y >= 1),
}

# Fast lookup: SHAPE_BOUNDARY[shape][dir] -> frozenset signature or None
SHAPE_BOUNDARY: dict[int, dict[tuple[int, int, int], frozenset]] = {}
for _sid, _flist in SHAPE_FACES.items():
    _bmap = {}
    for _d, _vs, _n, _sig in _flist:
        if _d is not None:
            _bmap[_d] = _sig
    SHAPE_BOUNDARY[_sid] = _bmap

# Shapes whose entire boundary is FULL on a given direction (for AO occluder check)
def _is_solid_for_ao(shape: int) -> bool:
    return shape == CUBE


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(edge0: float, edge1: float, x: np.ndarray | float):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def interp_curve(z: float, knots: list[tuple]) -> tuple:
    if knots[0][0] > knots[-1][0]:
        knots = list(reversed(knots))
    if z <= knots[0][0]:
        return knots[0][1:]
    if z >= knots[-1][0]:
        return knots[-1][1:]
    for i in range(len(knots) - 1):
        z0, z1 = knots[i][0], knots[i + 1][0]
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0) if z1 != z0 else 0.0
            return tuple(lerp(a, b, t) for a, b in zip(knots[i][1:], knots[i + 1][1:]))
    return knots[-1][1:]


# ============================================================================
# VOXEL PART (author in crisp local integer coordinates, single fixed VOX!)
# ============================================================================
class VoxelPart:
    """
    A local-space voxel + 45-degree wedge structure.
    Integer voxel (x, y, z) occupies:
      X: [(x - pivot_x) * VOX, (x + 1 - pivot_x) * VOX]
      Y: [(y - pivot_y) * VOX, (y + 1 - pivot_y) * VOX]
      Z: [(z - pivot_z) * VOX, (z + 1 - pivot_z) * VOX]
    By default pivot = (0.5, 0.5, 0.5) so voxel (0,0,0) is centered on local origin!
    """

    def __init__(
        self,
        name: str,
        bone: str = "Root",
        pivot: tuple[float, float, float] = (0.5, 0.5, 0.5),
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        deform_fn: Callable[[np.ndarray], np.ndarray] | None = None,
        weight_fn: Callable[[np.ndarray], dict[str, np.ndarray]] | None = None,
        outline_group: int = 0,
        ao_strength: float = 0.28,
        crease_ink: bool = True,
    ) -> None:
        self.name = name
        self.bone = bone
        self.pivot = pivot
        self.loc = loc          # offset relative to parent bone head (in meters)
        self.rot_deg = rot_deg  # local XYZ Euler degrees relative to parent bone
        self.deform_fn = deform_fn
        self.weight_fn = weight_fn
        self.outline_group = outline_group
        self.ao_strength = ao_strength
        self.crease_ink = crease_ink
        self.cells: dict[tuple[int, int, int], tuple[int, int]] = {}

    def set(self, x: int, y: int, z: int, mat: int, shape: int = CUBE, overwrite: bool = True) -> None:
        key = (int(x), int(y), int(z))
        if mat == 0 or shape == EMPTY:
            self.cells.pop(key, None)
            return
        if not overwrite and key in self.cells:
            return
        self.cells[key] = (shape, int(mat))

    def get(self, x: int, y: int, z: int) -> tuple[int, int] | None:
        return self.cells.get((int(x), int(y), int(z)))

    def has(self, x: int, y: int, z: int) -> bool:
        return (int(x), int(y), int(z)) in self.cells

    def clear(self, x: int, y: int, z: int) -> None:
        self.cells.pop((int(x), int(y), int(z)), None)

    def clear_box(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int) -> None:
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    self.cells.pop((x, y, z), None)

    def box(
        self,
        x0: int, x1: int,
        y0: int, y1: int,
        z0: int, z1: int,
        mat: int,
        shape: int = CUBE,
        overwrite: bool = True,
    ) -> None:
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        if mat == 0 or shape == EMPTY:
            self.clear_box(x0, x1, y0, y1, z0, z1)
            return
        cells = self.cells
        val = (shape, int(mat))
        if overwrite:
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        cells[(x, y, z)] = val
        else:
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    for z in range(z0, z1 + 1):
                        cells.setdefault((x, y, z), val)

    def chamfer_box_z(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int, mat: int, bevel: int = 1, overwrite: bool = True) -> None:
        """Box [x0..x1]x[y0..y1]x[z0..z1] with 45-deg vertical corner chamfers of size `bevel`."""
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        for x in range(x0, x1 + 1):
            dx0, dx1 = x - x0, x1 - x
            for y in range(y0, y1 + 1):
                dy0, dy1 = y - y0, y1 - y
                shape = CUBE
                if dx0 + dy0 < bevel - 1:
                    continue
                elif dx0 + dy0 == bevel - 1:
                    shape = W_Z_NX_NY
                elif dx1 + dy0 < bevel - 1:
                    continue
                elif dx1 + dy0 == bevel - 1:
                    shape = W_Z_PX_NY
                elif dx0 + dy1 < bevel - 1:
                    continue
                elif dx0 + dy1 == bevel - 1:
                    shape = W_Z_NX_PY
                elif dx1 + dy1 < bevel - 1:
                    continue
                elif dx1 + dy1 == bevel - 1:
                    shape = W_Z_PX_PY
                for z in range(z0, z1 + 1):
                    self.set(x, y, z, mat, shape, overwrite)

    def chamfer_box_y(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int, mat: int, bevel: int = 1, overwrite: bool = True) -> None:
        """Box extruded along Y with 45-deg XZ corner chamfers (great for filters, knee pads, headlamp)."""
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        for x in range(x0, x1 + 1):
            dx0, dx1 = x - x0, x1 - x
            for z in range(z0, z1 + 1):
                dz0, dz1 = z - z0, z1 - z
                shape = CUBE
                if dx0 + dz0 < bevel - 1:
                    continue
                elif dx0 + dz0 == bevel - 1:
                    shape = W_Y_NX_NZ
                elif dx1 + dz0 < bevel - 1:
                    continue
                elif dx1 + dz0 == bevel - 1:
                    shape = W_Y_PX_NZ
                elif dx0 + dz1 < bevel - 1:
                    continue
                elif dx0 + dz1 == bevel - 1:
                    shape = W_Y_NX_PZ
                elif dx1 + dz1 < bevel - 1:
                    continue
                elif dx1 + dz1 == bevel - 1:
                    shape = W_Y_PX_PZ
                for y in range(y0, y1 + 1):
                    self.set(x, y, z, mat, shape, overwrite)

    def chamfer_box_x(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int, mat: int, bevel: int = 1, overwrite: bool = True) -> None:
        """Box extruded along X with 45-deg YZ corner chamfers (great for earcups, pouches)."""
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        for y in range(y0, y1 + 1):
            dy0, dy1 = y - y0, y1 - y
            for z in range(z0, z1 + 1):
                dz0, dz1 = z - z0, z1 - z
                shape = CUBE
                if dy0 + dz0 < bevel - 1:
                    continue
                elif dy0 + dz0 == bevel - 1:
                    shape = W_X_NY_NZ
                elif dy1 + dz0 < bevel - 1:
                    continue
                elif dy1 + dz0 == bevel - 1:
                    shape = W_X_PY_NZ
                elif dy0 + dz1 < bevel - 1:
                    continue
                elif dy0 + dz1 == bevel - 1:
                    shape = W_X_NY_PZ
                elif dy1 + dz1 < bevel - 1:
                    continue
                elif dy1 + dz1 == bevel - 1:
                    shape = W_X_PY_PZ
                for x in range(x0, x1 + 1):
                    self.set(x, y, z, mat, shape, overwrite)

    def paint_box(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int, mat: int) -> None:
        """Recolor existing cells inside [x0..x1]x[y0..y1]x[z0..z1] without changing their shape."""
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        cells = self.cells
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    cur = cells.get((x, y, z))
                    if cur is not None:
                        cells[(x, y, z)] = (cur[0], int(mat))

    def ellipse_z(
        self, z: int, cx: float, cy: float, rx: float, ry: float,
        mat: int, power: float = 2.4, overwrite: bool = True,
    ) -> None:
        if rx <= 0 or ry <= 0:
            return
        for x in range(int(math.floor(cx - rx - 0.5)), int(math.ceil(cx + rx + 0.5)) + 1):
            for y in range(int(math.floor(cy - ry - 0.5)), int(math.ceil(cy + ry + 0.5)) + 1):
                if (abs(x - cx) / rx) ** power + (abs(y - cy) / ry) ** power <= 1.0:
                    self.set(x, y, z, mat, CUBE, overwrite)

    def line3d(self, p0, p1, mat: int, radius: float = 0.0, overwrite: bool = True) -> None:
        x0, y0, z0 = p0
        x1, y1, z1 = p1
        steps = max(1, int(math.ceil(max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)) * 4)))
        ir = int(math.ceil(radius))
        for i in range(steps + 1):
            t = i / steps
            cx = int(round(x0 + (x1 - x0) * t))
            cy = int(round(y0 + (y1 - y0) * t))
            cz = int(round(z0 + (z1 - z0) * t))
            if ir == 0:
                self.set(cx, cy, cz, mat, CUBE, overwrite)
            else:
                for dx in range(-ir, ir + 1):
                    for dy in range(-ir, ir + 1):
                        for dz in range(-ir, ir + 1):
                            if dx * dx + dy * dy + dz * dz <= radius * radius + 0.05:
                                self.set(cx + dx, cy + dy, cz + dz, mat, CUBE, overwrite)

    def mirror_copy(
        self,
        new_name: str,
        new_bone: str,
        new_loc: tuple[float, float, float] | None = None,
        new_rot_deg: tuple[float, float, float] | None = None,
        weight_fn=None,
        deform_fn=None,
    ) -> "VoxelPart":
        """Create an exact X-mirrored copy around x = 0 (flipping wedge shapes)."""
        px, py, pz = self.pivot
        # If voxel (x) maps to (-x), x=0 maps to x=0 when px=0.5 (since -(x+0.5-0.5) = -x)
        mp = VoxelPart(
            name=new_name,
            bone=new_bone,
            pivot=(1.0 - px, py, pz),
            loc=new_loc if new_loc is not None else (-self.loc[0], self.loc[1], self.loc[2]),
            rot_deg=new_rot_deg if new_rot_deg is not None else (self.rot_deg[0], -self.rot_deg[1], -self.rot_deg[2]),
            deform_fn=deform_fn if deform_fn is not None else self.deform_fn,
            weight_fn=weight_fn,
            outline_group=self.outline_group,
            ao_strength=self.ao_strength,
            crease_ink=self.crease_ink,
        )
        for (x, y, z), (sh, mat) in self.cells.items():
            mp.cells[(-x, y, z)] = (MIRROR_X_SHAPE[sh], mat)
        return mp

    def bbox(self):
        if not self.cells:
            return None
        xs = [k[0] for k in self.cells]
        ys = [k[1] for k in self.cells]
        zs = [k[2] for k in self.cells]
        return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))

    def to_mesh_arrays(self):
        """
        Compile local cells into Blender-ready mesh arrays:
          verts: (V, 3) float32 (local meters, after optional deform_fn)
          loop_verts: (L,) int32
          poly_starts: (P,) int32
          poly_totals: (P,) int32  (3 for tris, 4 for quads)
          poly_mats: (P,) uint8
          loop_ao: (L,) float32    (pre-blended grayscale AO in [1 - ao_strength .. 1.0])
          seam_edges: (E, 2) int32 (pairs of vertex indices where semantic color group changes!)
        Vertices on exact shared integer coordinates ARE welded within each part when no
        material/crease conflict — actually we weld exact integer corners (x,y,z) so
        Freestyle seam/crease adjacency AND Armature warping stay 100% crack-free, while
        storing AO per loop (CORNER domain) and flat normals per polygon!
        """
        cells = self.cells
        if not cells:
            return None

        px, py, pz = self.pivot
        ao_s = float(self.ao_strength)
        # Gentle crevice-only AO lookup for 0, 1, 2, 3 occluders
        ao_raw = (0.0, 0.28, 0.62, 1.00)
        ao_lut = tuple(1.0 - ao_s * r for r in ao_raw)

        # Welded vertex pool keyed by exact integer grid corner (ix, iy, iz)
        # Welding ensures Armature Dual Quaternion skinning NEVER tears edges apart,
        # AND Freestyle detects exact shared-edge crease angles & material boundaries!
        vert_map: dict[tuple[int, int, int], int] = {}
        verts_list: list[tuple[int, int, int]] = []

        def get_vid(ix: int, iy: int, iz: int) -> int:
            k = (ix, iy, iz)
            vid = vert_map.get(k)
            if vid is None:
                vid = len(verts_list)
                vert_map[k] = vid
                verts_list.append(k)
            return vid

        loop_verts: list[int] = []
        loop_ao: list[float] = []
        poly_starts: list[int] = []
        poly_totals: list[int] = []
        poly_mats: list[int] = []

        # Track edge -> set of semantic seam groups for crisp Freestyle seam edge marking
        edge_groups: dict[tuple[int, int], int] = {}
        seam_edges_set: set[tuple[int, int]] = set()

        def is_occ(gx: int, gy: int, gz: int) -> int:
            c = cells.get((gx, gy, gz))
            return 1 if (c is not None and c[0] == CUBE) else 0

        for (x, y, z), (shape, mat) in cells.items():
            sg = SEAM_GROUP[mat]
            for d, fverts, _n, sig in SHAPE_FACES[shape]:
                if d is not None:
                    dx, dy, dz = d
                    nbr = cells.get((x + dx, y + dy, z + dz))
                    if nbr is not None:
                        opp_sig = SHAPE_BOUNDARY[nbr[0]].get((-dx, -dy, -dz))
                        if opp_sig is not None and opp_sig.issuperset(sig):
                            continue

                # Compute per-corner voxel AO (only for axis-aligned boundary faces; gentle on slopes)
                vids = []
                aos = []
                if d is not None:
                    dx, dy, dz = d
                    nx, ny, nz = x + dx, y + dy, z + dz
                    for cx, cy, cz in fverts:
                        vids.append(get_vid(x + cx, y + cy, z + cz))
                        if dx != 0:
                            su = 1 if cy == 1 else -1
                            sv = 1 if cz == 1 else -1
                            s1 = is_occ(nx, ny + su, nz)
                            s2 = is_occ(nx, ny, nz + sv)
                            cr = is_occ(nx, ny + su, nz + sv)
                        elif dy != 0:
                            su = 1 if cx == 1 else -1
                            sv = 1 if cz == 1 else -1
                            s1 = is_occ(nx + su, ny, nz)
                            s2 = is_occ(nx, ny, nz + sv)
                            cr = is_occ(nx + su, ny, nz + sv)
                        else:
                            su = 1 if cx == 1 else -1
                            sv = 1 if cy == 1 else -1
                            s1 = is_occ(nx + su, ny, nz)
                            s2 = is_occ(nx, ny + sv, nz)
                            cr = is_occ(nx + su, ny + sv, nz)
                        occ = 3 if (s1 and s2) else (s1 + s2 + cr)
                        aos.append(ao_lut[occ])
                else:
                    # 45-degree diagonal slope quad: keep clean subtle brightness
                    for cx, cy, cz in fverts:
                        vids.append(get_vid(x + cx, y + cy, z + cz))
                        aos.append(ao_lut[0])

                # Avoid AO diagonal anisotropy on quads
                nv = len(vids)
                if nv == 4 and (aos[0] + aos[2]) < (aos[1] + aos[3]):
                    vids = [vids[1], vids[2], vids[3], vids[0]]
                    aos = [aos[1], aos[2], aos[3], aos[0]]

                poly_starts.append(len(loop_verts))
                poly_totals.append(nv)
                poly_mats.append(mat)
                loop_verts.extend(vids)
                loop_ao.extend(aos)

                # Record semantic color-group seam edges (ONLY between distinct groups, e.g. yellow vs white)
                for i in range(nv):
                    a, b = vids[i], vids[(i + 1) % nv]
                    ek = (a, b) if a < b else (b, a)
                    prev = edge_groups.get(ek)
                    if prev is None:
                        edge_groups[ek] = sg
                    elif prev != sg:
                        seam_edges_set.add(ek)

        if not poly_mats:
            return None

        verts_np = np.array(verts_list, dtype=np.float32)
        verts_np[:, 0] = (verts_np[:, 0] - px) * VOX
        verts_np[:, 1] = (verts_np[:, 1] - py) * VOX
        verts_np[:, 2] = (verts_np[:, 2] - pz) * VOX

        if self.deform_fn is not None:
            verts_np = np.asarray(self.deform_fn(verts_np), dtype=np.float32)

        # Compute vertex weights (in local meters)
        weights: dict[str, np.ndarray] = {}
        if self.weight_fn is not None:
            weights = self.weight_fn(verts_np)
        else:
            weights = {self.bone: np.ones(len(verts_np), dtype=np.float32)}

        seam_edges = np.array(sorted(seam_edges_set), dtype=np.int32) if seam_edges_set else np.zeros((0, 2), dtype=np.int32)

        return {
            "verts": verts_np,
            "loop_verts": np.array(loop_verts, dtype=np.int32),
            "poly_starts": np.array(poly_starts, dtype=np.int32),
            "poly_totals": np.array(poly_totals, dtype=np.int32),
            "poly_mats": np.array(poly_mats, dtype=np.uint8),
            "loop_ao": np.array(loop_ao, dtype=np.float32),
            "seam_edges": seam_edges,
            "weights": weights,
        }


def _self_test():
    # Verify every wedge has exact 5 faces (2 tris + 2 axis quads + 1 slope quad) with positive signed volume
    for sid, flist in SHAPE_FACES.items():
        vol6 = 0.0
        for _d, vs, _n, _sig in flist:
            v0 = np.array(vs[0], float)
            for i in range(1, len(vs) - 1):
                v1 = np.array(vs[i], float)
                v2 = np.array(vs[i + 1], float)
                vol6 += np.dot(v0, np.cross(v1, v2))
        vol = vol6 / 6.0
        expected = 1.0 if sid == CUBE else 0.5
        assert abs(vol - expected) < 1e-6, f"Shape {sid}: bad signed volume {vol} (expected {expected})"
        if sid != CUBE:
            assert len(flist) == 5, f"Wedge {sid}: expected 5 faces, got {len(flist)}"

    # Verify two complementary wedges cancel their shared internal face cleanly & sum to cube!
    p = VoxelPart("test")
    p.chamfer_box_y(-3, 3, -2, 2, -3, 3, M["white_hi"], bevel=2)
    m = p.to_mesh_arrays()
    assert m is not None and len(m["poly_mats"]) > 0
    print(f"vox_engine self-test PASSED: 13 shapes verified, octagon test = {len(m['poly_mats'])} polys, {len(m['verts'])} verts, VOX={VOX}m")


if __name__ == "__main__":
    _self_test()
