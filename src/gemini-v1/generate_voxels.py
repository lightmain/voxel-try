"""
High-Precision 3D Voxel Character Generator: Exoplanet Pioneer
Reference: assets/person.webp (Modern Industrial Engineer Suit)

Coordinate system (integer voxel indices mapped to Blender world axes):
  X: [-31 .. +31] (width 63)  -> -X is character's RIGHT (viewer's LEFT in front view)
                                 +X is character's LEFT  (viewer's RIGHT in front view)
  Y: [-22 .. +22] (depth 45)  -> -Y is FRONT (facing viewer)
                                 +Y is BACK
  Z: [  0 .. 120] (height 121)->  0 is ground (bottom of boot tread), 119 is top of helmet stripe

Scale in Blender: 0.015 m / voxel -> 1.80 m tall.
"""

from __future__ import annotations

import json
import math
import os
import struct
from collections import deque
import numpy as np

# Grid bounds (inclusive world integer coords -> array indices via offset)
X_MIN, X_MAX = -31, 31
Y_MIN, Y_MAX = -22, 22
Z_MIN, Z_MAX = 0, 121

NX = X_MAX - X_MIN + 1  # 63
NY = Y_MAX - Y_MIN + 1  # 45
NZ = Z_MAX - Z_MIN + 1  # 122

# Part IDs (1-based; 0 = empty)
PARTS = {
    1: "01_Helmet_And_Head",
    2: "02_Torso_And_Harness",
    3: "03_Backpack",
    4: "04_Arm_Right",
    5: "05_Arm_Left",
    6: "06_Belt_And_Pouches",
    7: "07_Legs_And_Gear",
    8: "08_Boots",
}

P_HEAD = 1
P_TORSO = 2
P_PACK = 3
P_ARM_R = 4
P_ARM_L = 5
P_BELT = 6
P_LEGS = 7
P_BOOTS = 8

# Palette: id -> (name, (R, G, B) sRGB 0-255, metallic, roughness, emission_strength, coat)
PALETTE = {
    # Off-white / warm cream armor & reflective bands (clean & bright under AgX)
    1:  ("white_hi",      (248, 243, 232), 0.04, 0.40, 0.0, 0.08),
    2:  ("white_mid",     (228, 220, 204), 0.04, 0.45, 0.0, 0.05),
    3:  ("white_shd",     (188, 179, 162), 0.04, 0.52, 0.0, 0.0),

    # Vibrant industrial mustard-gold yellow armor & sleeves (true sRGB for PBR Neutral & glTF)
    4:  ("yellow_hi",     (244, 190, 48),  0.04, 0.42, 0.0, 0.06),
    5:  ("yellow_mid",    (220, 156, 28),  0.04, 0.48, 0.0, 0.02),
    6:  ("yellow_shd",    (176, 114, 18),  0.04, 0.56, 0.0, 0.0),
    7:  ("yellow_deep",   (128, 76, 12),   0.04, 0.64, 0.0, 0.0),

    # Dark olive-charcoal undersuit & trousers
    8:  ("suit_hi",       (118, 112, 102), 0.02, 0.78, 0.0, 0.0),
    9:  ("suit_mid",      (90, 85, 77),    0.02, 0.82, 0.0, 0.0),
    10: ("suit_dark",     (66, 62, 56),    0.02, 0.85, 0.0, 0.0),
    11: ("suit_deep",     (44, 41, 38),    0.02, 0.88, 0.0, 0.0),
    12: ("suit_black",    (28, 26, 24),    0.05, 0.72, 0.0, 0.0),

    # Cool slate / steel metallic hardware & pods
    13: ("metal_hi",      (196, 198, 198), 0.68, 0.28, 0.0, 0.12),
    14: ("metal_mid",     (138, 142, 145), 0.52, 0.36, 0.0, 0.05),
    15: ("metal_dark",    (90, 94, 98),    0.44, 0.42, 0.0, 0.0),
    16: ("metal_deep",    (52, 54, 57),    0.38, 0.48, 0.0, 0.0),

    # Leather brown belts, harness straps, front pouches, holster
    17: ("brown_hi",      (162, 122, 82),  0.02, 0.64, 0.0, 0.0),
    18: ("brown_mid",     (126, 90, 58),   0.02, 0.68, 0.0, 0.0),
    19: ("brown_dark",    (88, 62, 40),    0.02, 0.75, 0.0, 0.0),
    20: ("brown_deep",    (56, 39, 25),    0.02, 0.82, 0.0, 0.0),

    # Sandy tan / khaki knee pads, knuckle plate, rear butt-pack, earcup rim
    21: ("tan_hi",        (220, 202, 170), 0.02, 0.60, 0.0, 0.0),
    22: ("tan_mid",       (188, 168, 134), 0.02, 0.66, 0.0, 0.0),
    23: ("tan_dark",      (142, 122, 92),  0.02, 0.72, 0.0, 0.0),

    # Safety orange tool / canister & vivid red-orange LED
    24: ("orange_hi",     (224, 82, 34),   0.04, 0.42, 0.0, 0.08),
    25: ("orange_dark",   (160, 50, 18),   0.04, 0.52, 0.0, 0.0),
    26: ("red_led",       (224, 38, 22),   0.0,  0.18, 0.75, 0.40),

    # Cheek liner / muted skin-brown under visor
    27: ("cheek_brown",   (142, 88, 68),   0.0,  0.70, 0.0, 0.0),

    # Glossy golden-amber visor glass
    28: ("visor_hi",      (255, 212, 82),  0.28, 0.08, 0.18, 0.92),
    29: ("visor_mid",     (228, 162, 26),  0.34, 0.10, 0.10, 0.92),
    30: ("visor_dark",    (164, 102, 16),  0.34, 0.12, 0.0,  0.88),

    # Emissive lights (warm golden-cream glow)
    31: ("emit_white",    (255, 248, 218), 0.0,  0.14, 4.2, 0.20),
    32: ("emit_yellow",   (255, 206, 56),  0.0,  0.14, 3.2, 0.20),
    33: ("emit_amber",    (242, 158, 20),  0.0,  0.20, 1.5, 0.15),

    # Boot rubber sole & grey-brown gaiter accents
    34: ("sole_mid",      (88, 70, 50),    0.02, 0.86, 0.0, 0.0),
    35: ("sole_dark",     (52, 42, 30),    0.02, 0.90, 0.0, 0.0),
    36: ("glove_mid",     (68, 67, 64),    0.04, 0.66, 0.0, 0.05),
    37: ("glove_dark",    (38, 37, 35),    0.04, 0.72, 0.0, 0.05),
    38: ("pouch_olive",   (108, 100, 88),  0.02, 0.74, 0.0, 0.0),
}

# Material name -> ID helper
M = {v[0]: k for k, v in PALETTE.items()}


class VoxelCanvas:
    def __init__(self) -> None:
        self.mat = np.zeros((NX, NY, NZ), dtype=np.uint8)
        self.part = np.zeros((NX, NY, NZ), dtype=np.uint8)

    @staticmethod
    def _idx(x: int, y: int, z: int):
        return x - X_MIN, y - Y_MIN, z - Z_MIN

    def in_bounds(self, x: int, y: int, z: int) -> bool:
        return X_MIN <= x <= X_MAX and Y_MIN <= y <= Y_MAX and Z_MIN <= z <= Z_MAX

    def get(self, x: int, y: int, z: int) -> int:
        if not self.in_bounds(x, y, z):
            return 0
        return int(self.mat[x - X_MIN, y - Y_MIN, z - Z_MIN])

    def set(self, x: int, y: int, z: int, mat: int, part: int, overwrite: bool = True) -> None:
        if not self.in_bounds(x, y, z):
            return
        ix, iy, iz = x - X_MIN, y - Y_MIN, z - Z_MIN
        if not overwrite and self.mat[ix, iy, iz] != 0:
            return
        self.mat[ix, iy, iz] = mat
        self.part[ix, iy, iz] = 0 if mat == 0 else part

    def clear(self, x: int, y: int, z: int) -> None:
        self.set(x, y, z, 0, 0)

    def box(
        self,
        x0: int, x1: int,
        y0: int, y1: int,
        z0: int, z1: int,
        mat: int, part: int,
        overwrite: bool = True,
    ) -> None:
        """Inclusive integer box [x0..x1] x [y0..y1] x [z0..z1]."""
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        x0, x1 = max(x0, X_MIN), min(x1, X_MAX)
        y0, y1 = max(y0, Y_MIN), min(y1, Y_MAX)
        z0, z1 = max(z0, Z_MIN), min(z1, Z_MAX)
        if x0 > x1 or y0 > y1 or z0 > z1:
            return
        sl = (slice(x0 - X_MIN, x1 - X_MIN + 1),
              slice(y0 - Y_MIN, y1 - Y_MIN + 1),
              slice(z0 - Z_MIN, z1 - Z_MIN + 1))
        if overwrite:
            self.mat[sl] = mat
            self.part[sl] = 0 if mat == 0 else part
        else:
            mask = self.mat[sl] == 0
            self.mat[sl][mask] = mat
            self.part[sl][mask] = 0 if mat == 0 else part

    def mirror_box(self, x0, x1, y0, y1, z0, z1, mat, part_r, part_l=None, overwrite=True):
        if part_l is None:
            part_l = part_r
        self.box(x0, x1, y0, y1, z0, z1, mat, part_l, overwrite)
        self.box(-x1, -x0, y0, y1, z0, z1, mat, part_r, overwrite)

    def mirror_set(self, x, y, z, mat, part_r, part_l=None, overwrite=True):
        if part_l is None:
            part_l = part_r
        self.set(x, y, z, mat, part_l, overwrite)
        self.set(-x, y, z, mat, part_r, overwrite)

    def ellipse_z(
        self, z: int, cx: float, cy: float, rx: float, ry: float,
        mat: int, part: int, power: float = 2.0, overwrite: bool = True,
        chamfer: float | None = None,
    ) -> None:
        if z < Z_MIN or z > Z_MAX or rx <= 0 or ry <= 0:
            return
        for x in range(max(X_MIN, int(math.floor(cx - rx - 1))), min(X_MAX, int(math.ceil(cx + rx + 1))) + 1):
            for y in range(max(Y_MIN, int(math.floor(cy - ry - 1))), min(Y_MAX, int(math.ceil(cy + ry + 1))) + 1):
                dx = abs(x - cx) / rx
                dy = abs(y - cy) / ry
                if dx ** power + dy ** power <= 1.0:
                    if chamfer is not None and (dx + dy) > chamfer:
                        continue
                    self.set(x, y, z, mat, part, overwrite)

    def line3d(self, p0, p1, mat, part, radius=0.0, overwrite=True):
        """Draw a continuous 3D voxel stroke between p0 and p1."""
        x0, y0, z0 = p0
        x1, y1, z1 = p1
        steps = max(1, int(math.ceil(max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)) * 3)))
        ir = int(math.ceil(radius))
        for i in range(steps + 1):
            t = i / steps
            px = x0 + (x1 - x0) * t
            py = y0 + (y1 - y0) * t
            pz = z0 + (z1 - z0) * t
            cx, cy, cz = int(round(px)), int(round(py)), int(round(pz))
            if ir == 0:
                self.set(cx, cy, cz, mat, part, overwrite)
            else:
                for dx in range(-ir, ir + 1):
                    for dy in range(-ir, ir + 1):
                        for dz in range(-ir, ir + 1):
                            if dx * dx + dy * dy + dz * dz <= radius * radius + 0.05:
                                self.set(cx + dx, cy + dy, cz + dz, mat, part, overwrite)

    def keep_largest_component(self) -> int:
        """Remove any tiny accidental disconnected stray voxels; return removed count."""
        occ = self.mat != 0
        visited = np.zeros_like(occ, dtype=bool)
        components = []
        pts = np.argwhere(occ)
        for sx, sy, sz in pts:
            if visited[sx, sy, sz]:
                continue
            comp = []
            q = deque([(int(sx), int(sy), int(sz))])
            visited[sx, sy, sz] = True
            while q:
                cx, cy, cz = q.popleft()
                comp.append((cx, cy, cz))
                for dx, dy, dz in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                    nx, ny, nz = cx + dx, cy + dy, cz + dz
                    if 0 <= nx < NX and 0 <= ny < NY and 0 <= nz < NZ:
                        if occ[nx, ny, nz] and not visited[nx, ny, nz]:
                            visited[nx, ny, nz] = True
                            q.append((nx, ny, nz))
            components.append(comp)
        if len(components) <= 1:
            return 0
        components.sort(key=len, reverse=True)
        removed = 0
        for comp in components[1:]:
            print(f"  [WARN] Removing disconnected component of size {len(comp)} near {tuple(c+o for c,o in zip(comp[0], (X_MIN,Y_MIN,Z_MIN)))}")
            for cx, cy, cz in comp:
                self.mat[cx, cy, cz] = 0
                self.part[cx, cy, cz] = 0
                removed += 1
        return removed


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def interp_curve(z: float, knots: list[tuple]) -> tuple:
    """Piecewise-linear interpolation over [(z, v1, v2, ...), ...] (any order)."""
    if knots[0][0] > knots[-1][0]:
        knots = list(reversed(knots))
    if z <= knots[0][0]:
        return knots[0][1:]
    if z >= knots[-1][0]:
        return knots[-1][1:]
    for i in range(len(knots) - 1):
        z0 = knots[i][0]
        z1 = knots[i + 1][0]
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0) if z1 != z0 else 0.0
            return tuple(lerp(a, b, t) for a, b in zip(knots[i][1:], knots[i + 1][1:]))
    return knots[-1][1:]


# ============================================================================
# 1. HELMET, HEAD, VISOR, RESPIRATOR & COLLAR
# ============================================================================
def build_head(c: VoxelCanvas) -> None:
    # Inner dark balaclava / cranium & neck
    for z in range(95, 114):
        if z <= 101:
            rx, ry, cy = 4.6, 4.6, 0.5
        elif z <= 104:
            rx, ry, cy = 6.2, 6.2, 0.5
        else:
            rx, ry, cy = 7.2, 7.6, 0.8
        col = M["suit_deep"] if z % 3 != 0 else M["suit_dark"]
        c.ellipse_z(z, 0.0, cy, rx, ry, col, P_HEAD, power=2.4)

    # Subtle stepped back-of-head occiput under helmet (matches back view z=104..109)
    c.box(-4, 4, 6, 7, 105, 108, M["suit_dark"], P_HEAD)
    c.box(-3, 3, 7, 8, 106, 108, M["suit_mid"], P_HEAD)
    c.box(-5, 5, 6, 8, 108, 109, M["suit_deep"], P_HEAD)
    c.box(-2, 2, 5, 6, 104, 105, M["brown_deep"], P_HEAD)

    # Cheek warm-brown balaclava liner visible on sides behind respirator
    for s in (-1, 1):
        c.box(s * 5, s * 6, -5, -2, 102, 105, M["cheek_brown"], P_HEAD)
        c.set(s * 6, -1, 103, M["suit_dark"], P_HEAD)
        c.set(s * 6, -1, 104, M["suit_dark"], P_HEAD)

    # High cream armored collar (horseshoe opening in front V-notch below respirator)
    for z in range(96, 104):
        t = (z - 96) / 7.0
        for x in range(-9, 10):
            for y in range(-6, 10):
                # Outer ring around neck
                d_out = (abs(x) / (8.4 - 0.5 * t)) ** 2.6 + (abs(y - 1.2) / (7.4 - 0.3 * t)) ** 2.6
                d_in = (abs(x) / 5.2) ** 2.4 + (abs(y - 1.0) / 4.8) ** 2.4
                if d_out <= 1.0 and d_in >= 0.72:
                    # Front opening V-notch
                    front_cut = -1.5 + t * 3.8
                    if y < front_cut and abs(x) < 3.6 + t * 2.2:
                        continue
                    # Back collar rises higher (to z=103), front sides taper down
                    if z >= 102 and y < 1 and abs(x) < 7:
                        continue
                    if z == 103 and y < 3:
                        continue
                    # Subtle vertical ribbing
                    if z == 103 or (z == 102 and y >= 2):
                        col = M["white_hi"]
                    elif abs(x) in (2, 5, 7) or y in (0, 4):
                        col = M["white_mid"]
                    elif z == 96:
                        col = M["white_shd"]
                    else:
                        col = M["white_hi"] if (x + y) % 2 == 0 else M["white_mid"]
                    c.set(x, y, z, col, P_HEAD)
    # Dark throat seal inside front collar V
    c.box(-3, 3, -5, -3, 96, 98, M["suit_black"], P_HEAD)
    c.box(-2, 2, -6, -4, 96, 97, M["suit_dark"], P_HEAD)

    # Helmet dome (z=110..118, clean fuller stepped voxel profile matching head_front & head_side)
    dome_profile = {
        118: (5.6, 6.8, 0.8),
        117: (6.7, 8.0, 0.9),
        116: (7.5, 8.9, 1.0),
        115: (8.2, 9.6, 1.0),
        114: (8.7, 10.2, 1.0),
        113: (9.1, 10.7, 0.9),
        112: (9.3, 11.0, 0.8),
        111: (9.4, 11.2, 0.7),
        110: (9.2, 11.0, 1.0),
    }
    for z, (rx, ry, cy) in dome_profile.items():
        for x in range(-10, 11):
            for y in range(-11, 13):
                # Trim rear lower edge slightly for clean silhouette
                dx = abs(x) / rx
                dy = abs(y - cy) / ry
                if dx ** 2.6 + dy ** 2.6 <= 1.0:
                    # Slight lower overhang at back (z=110 only back/sides, front visor starts z=110)
                    if z == 110 and y < -7:
                        continue
                    # Subtle panel-step shading
                    if z >= 117:
                        col = M["white_hi"]
                    elif z in (114, 115, 116):
                        col = M["white_hi"] if abs(x) <= 5 and y <= 4 else M["white_mid"]
                    elif z == 110:
                        col = M["white_shd"]
                    else:
                        col = M["white_mid"] if (z == 111 or abs(x) >= 8) else M["white_hi"]
                    c.set(x, y, z, col, P_HEAD)

    # Extra crisp stepped rear helmet shell skirt (z=109..112)
    c.box(-7, 7, 9, 11, 109, 112, M["white_mid"], P_HEAD)
    c.box(-8, 8, 8, 10, 109, 111, M["white_shd"], P_HEAD)
    # Centered back helmet modular rectangular patch
    c.box(-3, 3, 10, 12, 109, 113, M["white_mid"], P_HEAD)
    c.box(-2, 2, 11, 12, 110, 112, M["white_hi"], P_HEAD)
    c.set(-2, 12, 110, M["white_shd"], P_HEAD)
    c.set(2, 12, 110, M["white_shd"], P_HEAD)

    # Raised white side helmet shell ear-guards / rails (z=109..114)
    for s in (-1, 1):
        c.box(s * 9, s * 10, -4, 4, 110, 113, M["white_mid"], P_HEAD)
        c.box(s * 9, s * 10, -2, 3, 113, 114, M["white_hi"], P_HEAD)
        # Small dark horizontal slot on side rail
        c.box(s * 10, s * 10, -2, 2, 112, 112, M["metal_deep"], P_HEAD)
        # Small dark block on upper side of dome (visible in side & iso)
        c.box(s * 8, s * 8, -1, 2, 114, 115, M["metal_deep"], P_HEAD)
        # Lower rear cheek drop
        c.box(s * 8, s * 9, 4, 9, 109, 112, M["white_shd"], P_HEAD)

    # Central yellow dorsal stripe running from front brow over top to back
    c.box(-1, 1, -5, 6, 119, 119, M["yellow_hi"], P_HEAD)
    c.box(-1, 1, -6, 7, 118, 118, M["yellow_hi"], P_HEAD)
    c.box(-1, 1, -7, -6, 117, 117, M["yellow_hi"], P_HEAD)
    c.box(-1, 1, -8, -7, 116, 116, M["yellow_mid"], P_HEAD)
    c.box(-1, 1, 7, 8, 117, 117, M["yellow_mid"], P_HEAD)
    c.box(-1, 1, 8, 9, 116, 116, M["yellow_mid"], P_HEAD)
    c.box(-1, 1, 9, 10, 114, 115, M["yellow_mid"], P_HEAD)
    c.box(-1, 1, 10, 11, 113, 113, M["yellow_shd"], P_HEAD)
    # Crisp stripe seam steps flanking yellow stripe
    for s in (-1, 1):
        c.box(s * 2, s * 2, -5, 6, 118, 118, M["white_hi"], P_HEAD)
        c.box(s * 4, s * 4, -5, 6, 117, 117, M["white_mid"], P_HEAD)

    # Front helmet brim (projecting over visor)
    c.box(-7, 7, -10, -7, 111, 111, M["white_hi"], P_HEAD)
    c.box(-8, 8, -9, -7, 112, 113, M["white_mid"], P_HEAD)
    c.box(-6, 6, -10, -8, 112, 114, M["white_mid"], P_HEAD)
    # Brow strap: dark charcoal outer blocks + bright yellow inner blocks flanking headlamp
    for s in (-1, 1):
        c.box(s * 5, s * 7, -10, -9, 112, 113, M["metal_deep"], P_HEAD)
        c.box(s * 4, s * 4, -10, -9, 112, 113, M["yellow_hi"], P_HEAD)
        # Underside brow shadow
        c.box(s * 6, s * 7, -10, -9, 111, 111, M["white_shd"], P_HEAD)

    # Front Headlamp (slightly wider horizontal industrial housing matching head_front)
    c.box(-3, 3, -11, -8, 111, 115, M["metal_dark"], P_HEAD)
    c.box(-3, 3, -11, -10, 115, 115, M["metal_deep"], P_HEAD)
    c.box(-3, 3, -11, -10, 111, 111, M["metal_deep"], P_HEAD)
    # Glowing cream-white lens (5 wide x 3 tall)
    c.box(-2, 2, -11, -11, 112, 114, M["emit_white"], P_HEAD)
    # Subtle side bezel frames
    c.box(-3, -3, -11, -11, 112, 114, M["metal_mid"], P_HEAD)
    c.box(3, 3, -11, -11, 112, 114, M["metal_mid"], P_HEAD)

    # Comms Pod & Antenna (character's RIGHT side ONLY -> -X)
    c.box(-11, -10, -2, 2, 110, 114, M["white_mid"], P_HEAD)
    c.box(-11, -11, -2, 2, 114, 114, M["white_hi"], P_HEAD)
    c.box(-11, -11, -2, 2, 110, 110, M["white_shd"], P_HEAD)
    # Front face of pod: dark grey port + glowing red LED indicator
    c.set(-11, -2, 113, M["metal_deep"], P_HEAD)
    c.set(-10, -2, 113, M["metal_dark"], P_HEAD)
    c.set(-11, -2, 111, M["red_led"], P_HEAD)
    c.set(-10, -2, 111, M["red_led"], P_HEAD)
    # Vertical antenna stalk rising to z=119
    c.box(-10, -10, 0, 1, 115, 118, M["metal_deep"], P_HEAD)
    c.set(-10, 0, 119, M["metal_mid"], P_HEAD)
    c.set(-10, 1, 119, M["metal_mid"], P_HEAD)

    # Earcups / tactical headset (both sides)
    for s in (-1, 1):
        # Mounting bracket
        c.box(s * 7, s * 8, -2, 4, 104, 109, M["suit_black"], P_HEAD)
        # Tan outer octagonal ring
        c.box(s * 8, s * 9, -1, 3, 105, 108, M["tan_mid"], P_HEAD)
        c.box(s * 8, s * 9, 0, 2, 104, 109, M["tan_hi"], P_HEAD)
        # Inner recessed brown/grey cup
        c.box(s * 9, s * 9, 0, 2, 105, 108, M["brown_dark"], P_HEAD)
        c.set(s * 9, 1, 106, M["brown_mid"], P_HEAD)
        c.set(s * 9, 1, 107, M["brown_mid"], P_HEAD)
        # Dark strap going down-forward to respirator filter
        c.line3d((s * 7, -1, 103), (s * 6, -5, 101), M["metal_deep"], P_HEAD, radius=0.8)

    # Goggle frame & Golden-Amber Visor (z=103..110)
    c.box(-7, 7, -8, -4, 104, 110, M["suit_black"], P_HEAD)
    # Recessed continuous golden-amber visor glass across front (x=-6..+6, y=-8) wrapping cleanly onto sides!
    for x in range(-6, 7):
        for z in range(105, 110):
            if abs(x) == 6 and z in (105, 109):
                c.set(x, -8, z, M["visor_dark"], P_HEAD)
                continue
            if x in (-5, -4):
                col = M["visor_hi"]
            elif x <= 1:
                col = M["visor_mid"]
            elif x <= 4:
                col = M["visor_dark"]
            else:
                col = M["visor_mid"]
            if z == 109 and x not in (-5, -4):
                col = M["visor_dark"]
            c.set(x, -8, z, col, P_HEAD)
    # Trim outer front frame to sleek corner vertical frame only behind visor (y=-4..-3) so wrap is seamless
    for s in (-1, 1):
        c.clear(s * 7, -8, 104)
        c.clear(s * 7, -8, 110)
        c.box(s * 7, s * 7, -8, -8, 105, 109, M["suit_black"], P_HEAD)
        c.box(s * 7, s * 7, -7, -5, 105, 109, M["visor_mid"], P_HEAD)
        c.box(s * 7, s * 7, -7, -6, 106, 108, M["visor_hi"], P_HEAD)
        c.set(s * 7, -5, 105, M["visor_dark"], P_HEAD)
        c.set(s * 7, -5, 109, M["visor_dark"], P_HEAD)
        c.box(s * 7, s * 7, -4, -3, 104, 110, M["suit_black"], P_HEAD)
        # Clear tiny seam at x=±7, y=-8 on middle visor height so 3/4 view reads as smooth wrap-around glass
        c.box(s * 7, s * 7, -8, -8, 106, 108, M["visor_dark"], P_HEAD)
    # Lower visor rim extending under cheeks at z=104
    for x in (-5, -4, -3, 3, 4, 5):
        c.set(x, -8, 104, M["visor_mid"] if x < 0 else M["visor_dark"], P_HEAD)
        c.set(x, -8, 103, M["suit_black"], P_HEAD)
    # Slight brow overhang rim under visor top
    c.box(-5, 5, -9, -8, 110, 110, M["suit_black"], P_HEAD)

    # Central Respirator Snout & Exhale Valve (z=97..105)
    c.box(-2, 2, -9, -6, 98, 103, M["metal_deep"], P_HEAD)
    c.box(-3, 3, -8, -5, 98, 102, M["metal_deep"], P_HEAD)
    # Sloped nose bridge rising between visor lenses
    c.box(-2, 2, -9, -7, 103, 104, M["metal_dark"], P_HEAD)
    c.box(-1, 1, -10, -8, 102, 105, M["metal_dark"], P_HEAD)
    c.box(-1, 1, -10, -9, 104, 104, M["metal_mid"], P_HEAD)
    # Projecting muzzle
    c.box(-2, 2, -10, -9, 98, 102, M["metal_deep"], P_HEAD)
    # Front exhale valve housing (y=-11)
    c.box(-2, 2, -11, -10, 99, 101, M["metal_dark"], P_HEAD)
    c.box(-1, 1, -11, -10, 98, 102, M["metal_dark"], P_HEAD)
    # Recessed dark valve port with lighter rim
    c.box(-1, 1, -11, -11, 99, 101, M["metal_mid"], P_HEAD)
    c.set(0, -11, 100, M["suit_black"], P_HEAD)
    c.set(0, -10, 100, M["suit_black"], P_HEAD)
    # Chin cover underneath
    c.box(-3, 3, -9, -6, 97, 98, M["suit_black"], P_HEAD)

    # Dark collar separation recess behind respirator filters so canisters pop cleanly
    for s in (-1, 1):
        c.box(s * 4, s * 7, -7, -4, 97, 103, M["suit_black"], P_HEAD)

    # Twin Side Octagonal Respirator Filter Canisters (crisp complete white octagon rim + dark 3x3 grille!)
    for s in (-1, 1):
        # Inner dark connector collar joining snout (|x|=2) to canister (|x|=4)
        c.box(s * 3, s * 4, -9, -7, 99, 101, M["metal_deep"], P_HEAD)
        # Solid white octagonal canister drum (center x=s*6, z=100, depth y=-10..-7)
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if abs(dx) == 2 and abs(dz) == 2:
                    continue
                wx = s * 6 + dx
                wz = 100 + dz
                # White cylindrical housing depth
                c.box(wx, wx, -10, -7, wz, wz, M["white_mid"] if dz >= 0 else M["white_shd"], P_HEAD)
                is_rim = abs(dx) == 2 or abs(dz) == 2
                if is_rim:
                    # Complete unbroken bright white octagonal bezel on front face (y=-10)
                    c.set(wx, -10, wz, M["white_hi"] if dz >= 0 else M["white_shd"], P_HEAD)
                else:
                    # Recessed dark 3x3 perforated filter grille inside white octagon
                    if (dx == 0 and dz == 0) or (abs(dx) == 1 and dz == 0) or (dx == 0 and abs(dz) == 1):
                        c.set(wx, -10, wz, M["metal_mid"], P_HEAD)
                    else:
                        c.set(wx, -10, wz, M["suit_black"], P_HEAD)
        # Side outer face (x=s*8): crisp dark grille port framed by top/bottom/front/back white rim
        c.box(s * 8, s * 8, -9, -7, 99, 101, M["white_hi"], P_HEAD)
        c.box(s * 8, s * 8, -9, -8, 99, 101, M["suit_black"], P_HEAD)
        c.set(s * 8, -8, 100, M["metal_mid"], P_HEAD)
        c.set(s * 8, -9, 100, M["metal_mid"], P_HEAD)
        # Keep front-outer corner rim crisp white in front view
        c.box(s * 8, s * 8, -10, -10, 99, 101, M["white_hi"], P_HEAD)


# ============================================================================
# 2. TORSO, ARMORED VEST & CHEST HARNESS
# ============================================================================
def torso_half_extents(z: float) -> tuple[float, float, float]:
    """Return (rx, ry, cy) of torso cross-section at height z."""
    knots = [
        (52,  8.4, 5.2, 0.2),
        (55, 10.6, 5.9, 0.2),
        (60, 10.6, 6.0, 0.2),
        (65, 10.2, 5.9, 0.2),
        (71, 10.0, 5.9, 0.2),
        (78, 10.8, 6.2, 0.2),
        (86, 12.2, 6.6, 0.2),
        (92, 13.0, 6.6, 0.3),
        (95, 11.8, 6.0, 0.4),
        (97,  9.2, 5.2, 0.5),
    ]
    return interp_curve(z, knots)


def build_torso(c: VoxelCanvas) -> None:
    # Base torso undersuit & upper cream armored vest
    for z in range(52, 98):
        rx, ry, cy = torso_half_extents(z)
        part = P_LEGS if z <= 59 else P_TORSO
        for x in range(-14, 15):
            for y in range(-8, 9):
                dx = abs(x) / rx
                dy = abs(y - cy) / ry
                # Slightly boxy-rounded industrial torso
                if dx ** 2.8 + dy ** 2.8 <= 1.0:
                    # Pelvis notch near z=52..54
                    if z <= 53 and abs(x) >= 6:
                        continue
                    # Default dark charcoal-olive undersuit with subtle fabric panel shading
                    if abs(x) == 0 and y < 0 and 60 <= z <= 79:
                        col = M["suit_deep"]  # front center zipper/seam
                    elif abs(x) in (3, 4) and y < 0 and 68 <= z <= 78:
                        col = M["suit_dark"]
                    elif y < 0 and abs(x) <= 5 and 68 <= z <= 78:
                        col = M["suit_mid"]
                    elif y > 0 and 55 <= z <= 59 and 2 <= abs(x) <= 7:
                        col = M["suit_hi"] if z in (56, 58) else M["suit_mid"]  # rear seat panels
                    elif y < 0 and 55 <= z <= 61 and abs(x) <= 4:
                        col = M["suit_hi"] if z >= 57 else M["suit_mid"]
                    else:
                        col = M["suit_dark"] if (z // 4 + abs(x) // 5) % 2 == 0 else M["suit_mid"]

                    # Upper cream-white armored vest (z=77..97, narrower on sides near armpits)
                    in_vest = False
                    if z >= 77:
                        vest_half_x = 9.5 if z < 84 else (10.2 if z < 93 else 9.8)
                        if z <= 79 and abs(x) > 8:
                            vest_half_x = 0
                        if abs(x) <= vest_half_x:
                            # Front & back armor plates
                            if y <= -4 or y >= 4 or z >= 94:
                                in_vest = True
                            # Side plates wrap around lower ribcage
                            elif 78 <= z <= 83 and abs(x) >= 8:
                                in_vest = True
                    if in_vest:
                        if z >= 93 or (y < 0 and abs(x) <= 5 and z >= 87):
                            col = M["white_hi"]
                        elif z <= 79 or abs(x) >= 9:
                            col = M["white_shd"]
                        else:
                            col = M["white_mid"]

                    # Dark armpit gusset around outer upper chest
                    if 82 <= z <= 92 and abs(x) >= 10:
                        col = M["suit_deep"] if z in (85, 86, 89) else M["suit_dark"]

                    c.set(x, y, z, col, part)

    # Extra 1-voxel proud front cream vest plate sculpting (z=79..95)
    c.box(-7, 7, -7, -6, 80, 94, M["white_hi"], P_TORSO)
    c.box(-9, 9, -6, -5, 81, 93, M["white_mid"], P_TORSO)
    c.box(-8, 8, -7, -7, 81, 86, M["white_mid"], P_TORSO)
    # Trim bevel dark outline at bottom of cream vest
    c.box(-8, 8, -7, -7, 79, 79, M["white_shd"], P_TORSO)
    c.box(-5, 5, -7, -7, 94, 95, M["white_hi"], P_TORSO)

    # Extra 1-voxel proud rear cream vest plate behind backpack shoulders
    c.box(-8, 8, 6, 7, 89, 96, M["white_mid"], P_TORSO)

    # Upper sternum rectangular white/grey armored plate (x=-4..+4, z=88..91)
    c.box(-4, 4, -9, -7, 88, 91, M["white_mid"], P_TORSO)
    c.box(-2, 2, -9, -8, 89, 90, M["white_hi"], P_TORSO)
    c.box(-4, -3, -9, -8, 88, 91, M["metal_dark"], P_TORSO)
    c.box(3, 4, -9, -8, 88, 91, M["metal_dark"], P_TORSO)
    c.set(-4, -9, 89, M["metal_mid"], P_TORSO)
    c.set(4, -9, 89, M["metal_mid"], P_TORSO)
    c.box(-2, 2, -9, -9, 88, 88, M["white_shd"], P_TORSO)

    # Central Yellow Telemetry / Control Box (x=-4..+4, z=79..86, y=-10..-7)
    c.box(-4, 4, -10, -7, 79, 86, M["yellow_mid"], P_TORSO)
    c.box(-4, 4, -10, -9, 86, 86, M["yellow_hi"], P_TORSO)
    c.box(-4, 4, -10, -9, 79, 79, M["yellow_shd"], P_TORSO)
    c.box(-4, -4, -10, -10, 79, 85, M["yellow_shd"], P_TORSO)
    c.box(4, 4, -10, -10, 79, 85, M["yellow_shd"], P_TORSO)
    c.box(-3, 3, -10, -10, 80, 85, M["yellow_hi"], P_TORSO)
    # Glowing pale-yellow status bar inside top of chest box
    c.box(-1, 1, -10, -10, 84, 84, M["emit_white"], P_TORSO)
    c.set(-2, -10, 84, M["emit_yellow"], P_TORSO)
    c.set(2, -10, 84, M["emit_yellow"], P_TORSO)
    # Dark grey projecting rectangular display + keypad
    c.box(-2, 2, -11, -10, 81, 82, M["metal_deep"], P_TORSO)
    c.box(-2, 0, -11, -11, 81, 82, M["metal_dark"], P_TORSO)
    # Tiny keypad dots on right of display
    c.set(1, -11, 82, M["metal_mid"], P_TORSO)
    c.set(2, -11, 81, M["metal_mid"], P_TORSO)
    # Small tan detail strip on left of display
    c.box(-3, -3, -10, -10, 81, 82, M["tan_hi"], P_TORSO)
    # Corner micro-bolts
    c.set(-4, -10, 80, M["yellow_deep"], P_TORSO)
    c.set(4, -10, 80, M["yellow_deep"], P_TORSO)

    # Char's RIGHT chest pod (-X, viewer's LEFT): slate-grey vertical sensor/radio unit
    c.box(-8, -6, -9, -7, 79, 86, M["metal_mid"], P_TORSO)
    c.box(-8, -6, -9, -9, 79, 79, M["metal_dark"], P_TORSO)
    c.box(-8, -6, -9, -9, 86, 86, M["metal_hi"], P_TORSO)
    c.set(-7, -9, 85, M["metal_deep"], P_TORSO)
    c.box(-7, -7, -10, -9, 81, 83, M["metal_dark"], P_TORSO)
    c.set(-7, -10, 83, M["metal_deep"], P_TORSO)
    c.set(-8, -9, 81, M["metal_deep"], P_TORSO)
    # Top silver strap clip above pod
    c.box(-8, -6, -8, -7, 87, 88, M["metal_hi"], P_TORSO)

    # Char's LEFT chest pod (+X, viewer's RIGHT): slate-grey pod with yellow T/bar accent
    c.box(6, 8, -9, -7, 79, 86, M["metal_mid"], P_TORSO)
    c.box(6, 8, -9, -9, 79, 79, M["metal_dark"], P_TORSO)
    c.box(6, 8, -9, -9, 86, 86, M["metal_hi"], P_TORSO)
    c.box(6, 8, -10, -9, 84, 84, M["yellow_hi"], P_TORSO)
    c.box(7, 7, -10, -9, 81, 84, M["yellow_hi"], P_TORSO)
    c.set(7, -10, 82, M["emit_yellow"], P_TORSO)
    c.box(6, 8, -9, -9, 80, 80, M["metal_deep"], P_TORSO)
    # Top silver strap clip above pod
    c.box(6, 8, -8, -7, 87, 88, M["metal_hi"], P_TORSO)

    # ---- Shoulder Harness Straps ----
    for s in (-1, 1):
        # Over top of shoulder (from back y=+7 up over z=97..98 to front y=-6)
        c.box(s * 9, s * 11, -4, 6, 95, 97, M["brown_mid"], P_TORSO)
        c.box(s * 9, s * 11, -3, 5, 97, 98, M["brown_hi"], P_TORSO)
        c.box(s * 10, s * 11, 5, 7, 94, 96, M["brown_mid"], P_TORSO)
        # Orange accent bar on back shoulder strap (visible in back & side views)
        c.box(s * 9, s * 11, 6, 7, 95, 95, M["orange_hi"], P_TORSO)

        # Front angled upper shoulder strap (continuous bold brown webbing z=87..97)
        for z in range(87, 98):
            t = (z - 87) / 10.0
            sx = int(round(s * lerp(7.0, 10.2, t)))
            _, ry, cy = torso_half_extents(z)
            sy = min(-8, int(round(cy - ry)) - 1)
            for dx in (-1, 0, 1):
                col = M["brown_dark"] if abs(dx) == 1 else M["brown_hi"]
                c.set(sx + dx, sy, z, col, P_TORSO)
                c.set(sx + dx, sy + 1, z, M["brown_mid"], P_TORSO)

        # Two distinct spaced silver horizontal slider buckles (rich brown webbing clearly visible between!)
        for bz, bx_off in ((94, 9), (90, 8)):
            c.box(s * (bx_off - 1), s * (bx_off + 1), -8, -7, bz, bz, M["metal_hi"], P_TORSO)
            c.box(s * (bx_off - 1), s * (bx_off + 1), -8, -7, bz + 1, bz + 1, M["metal_hi"], P_TORSO)
            c.set(s * bx_off, -8, bz, M["brown_dark"], P_TORSO)
            c.set(s * bx_off, -8, bz + 1, M["brown_mid"], P_TORSO)
        # Ensure clean brown leather band at z=92..93 between the two buckles
        c.box(s * 7, s * 10, -8, -7, 92, 93, M["brown_mid"], P_TORSO)
        c.set(s * 7, -8, 92, M["brown_dark"], P_TORSO)
        c.set(s * 10, -8, 93, M["brown_dark"], P_TORSO)

        # Vertical lower brown harness strap from chest pod down to belt (z=67..79)
        for z in range(67, 79):
            c.set(s * 6, -7, z, M["brown_dark"], P_TORSO)
            c.set(s * 7, -7, z, M["brown_mid"], P_TORSO)
            c.set(s * 8, -7, z, M["brown_dark"], P_TORSO)

        # Diagonal side strap from chest pod to lower back/pack (z=75..80)
        c.line3d((s * 8, -8, 79), (s * 11, -3, 75), M["brown_mid"], P_TORSO, radius=0.9)
        c.line3d((s * 11, -3, 75), (s * 10, 6, 76), M["brown_dark"], P_TORSO, radius=0.9)
        # Small silver angled keeper buckle on front-side ribcage
        c.box(s * 9, s * 10, -7, -6, 77, 79, M["metal_hi"], P_TORSO)

    # Horizontal mid-belly waist strap (z=72..73) wrapping torso
    for z in (72, 73):
        rx, ry, cy = torso_half_extents(z)
        for x in range(-12, 13):
            for y in range(-8, 8):
                d = (abs(x) / (rx + 0.6)) ** 2.8 + (abs(y - cy) / (ry + 0.6)) ** 2.8
                d_in = (abs(x) / (rx - 0.5)) ** 2.8 + (abs(y - cy) / (ry - 0.5)) ** 2.8
                if d <= 1.0 and d_in >= 0.9:
                    # Break in center front (only connects between the two vertical straps and around sides/back)
                    if y < -4 and abs(x) <= 5:
                        continue
                    c.set(x, y, z, M["brown_mid"] if z == 73 else M["brown_dark"], P_TORSO)

    # Asymmetric front belly buckles (z=72..75, tucked cleanly flush to y=-8)
    # Char's RIGHT (-X): bright light-grey square buckle
    c.box(-8, -6, -8, -7, 72, 75, M["white_hi"], P_TORSO)
    c.set(-7, -8, 74, M["metal_deep"], P_TORSO)
    c.set(-7, -8, 73, M["metal_dark"], P_TORSO)
    c.set(-5, -8, 73, M["white_mid"], P_TORSO)
    # Char's LEFT (+X): dark grey buckle with yellow top accent
    c.box(6, 8, -8, -7, 72, 75, M["metal_dark"], P_TORSO)
    c.box(6, 8, -8, -7, 75, 75, M["yellow_hi"], P_TORSO)
    c.box(7, 7, -8, -8, 73, 74, M["metal_deep"], P_TORSO)

    # Tiny rear waist/lower torso horizontal brown strap at z=72
    c.box(-10, 10, 6, 7, 71, 72, M["brown_dark"], P_TORSO)


# ============================================================================
# 3. BACKPACK & POWER CORE
# ============================================================================
def build_backpack(c: VoxelCanvas) -> None:
    # Inner dark structural backplate mounted flush against torso back (y=7..11)
    c.box(-10, 10, 6, 11, 72, 95, M["metal_dark"], P_PACK)
    c.box(-9, 9, 10, 12, 73, 94, M["suit_black"], P_PACK)
    # Clean light-grey & cream side industrial casing panels (matches side.png instead of flat black!)
    for s in (-1, 1):
        c.box(s * 10, s * 10, 8, 12, 75, 95, M["metal_mid"], P_PACK)
        c.box(s * 10, s * 10, 9, 12, 90, 96, M["white_mid"], P_PACK)
        c.box(s * 10, s * 10, 10, 12, 86, 89, M["white_shd"], P_PACK)
        c.box(s * 10, s * 10, 8, 9, 76, 88, M["metal_dark"], P_PACK)
        # Subtle side straps/clamps bridging pack to torso
        c.box(s * 10, s * 11, 4, 8, 75, 78, M["brown_mid"], P_PACK)
        c.box(s * 9, s * 10, 5, 8, 89, 93, M["metal_dark"], P_PACK)

    # Upper off-white rectangular yoke frame (x=-10..+10, z=90..96, y=8..14)
    c.box(-10, 10, 8, 13, 91, 96, M["white_mid"], P_PACK)
    c.box(-10, 10, 11, 14, 95, 96, M["white_hi"], P_PACK)
    # Inner recessed yellow header strip under handle
    c.box(-4, 4, 10, 13, 95, 96, M["yellow_mid"], P_PACK)
    c.box(-3, 3, 12, 13, 96, 96, M["yellow_hi"], P_PACK)
    # Small dark vent corners on upper yoke
    for s in (-1, 1):
        c.box(s * 7, s * 9, 13, 14, 95, 95, M["metal_deep"], P_PACK)
        c.set(s * 8, 14, 93, M["metal_dark"], P_PACK)
        c.set(s * 6, 14, 94, M["metal_deep"], P_PACK)

    # Top arched black/charcoal carry handle (z=96..101, tall clean hollow interior)
    c.box(-4, -4, 10, 12, 96, 100, M["suit_black"], P_PACK)
    c.box(4, 4, 10, 12, 96, 100, M["suit_black"], P_PACK)
    c.box(-3, 3, 10, 12, 100, 101, M["metal_deep"], P_PACK)
    c.box(-3, 3, 11, 11, 101, 101, M["metal_dark"], P_PACK)
    # Ensure hollow gap beneath handle
    c.box(-3, 3, 10, 13, 97, 99, 0, P_PACK)

    # Upper-center white hinged pack module (x=-5..+5, z=83..94, y=11..16)
    c.box(-5, 5, 11, 15, 83, 94, M["white_mid"], P_PACK)
    c.box(-4, 4, 15, 16, 84, 93, M["white_hi"], P_PACK)
    # Top silver lip & recessed center panel seam
    c.box(-5, 5, 13, 16, 94, 94, M["metal_hi"], P_PACK)
    c.box(-5, 5, 13, 16, 83, 83, M["white_shd"], P_PACK)
    c.box(-3, 3, 16, 16, 88, 89, M["white_shd"], P_PACK)
    c.box(-2, 2, 16, 16, 90, 91, M["white_mid"], P_PACK)
    # Vertical slate-grey latch rails along left/right of hinged pack
    for s in (-1, 1):
        c.box(s * 4, s * 4, 15, 16, 84, 93, M["metal_dark"], P_PACK)
        c.box(s * 4, s * 4, 16, 16, 89, 91, M["metal_hi"], P_PACK)
        c.set(s * 3, 16, 93, M["metal_deep"], P_PACK)

    # Lower-center glowing amber power core (x=-5..+5, z=75..82, y=11..15)
    c.box(-5, 5, 11, 14, 75, 82, M["metal_dark"], P_PACK)
    c.box(-4, 4, 12, 15, 76, 82, M["yellow_mid"], P_PACK)
    c.box(-3, 3, 15, 15, 76, 82, M["emit_amber"], P_PACK)
    # Two bright horizontal glowing energy bars
    c.box(-2, 2, 15, 15, 80, 80, M["emit_white"], P_PACK)
    c.box(-2, 2, 15, 15, 78, 78, M["emit_white"], P_PACK)
    c.set(-3, 15, 80, M["emit_yellow"], P_PACK)
    c.set(3, 15, 80, M["emit_yellow"], P_PACK)
    c.set(-3, 15, 78, M["emit_yellow"], P_PACK)
    c.set(3, 15, 78, M["emit_yellow"], P_PACK)
    # Vertical grey brackets flanking power core
    for s in (-1, 1):
        c.box(s * 5, s * 5, 12, 15, 75, 82, M["metal_mid"], P_PACK)
        c.set(s * 5, 15, 76, M["metal_deep"], P_PACK)

    # Twin side vertical glowing battery/coolant cells (|x|=7..10, z=75..85, y=10..15)
    for s in (-1, 1):
        # Upper vertical metal clamp/vent block above cell (z=86..91)
        c.box(s * 7, s * 9, 10, 14, 87, 91, M["metal_dark"], P_PACK)
        c.set(s * 8, 14, 89, M["suit_black"], P_PACK)
        c.set(s * 10, 12, 89, M["suit_black"], P_PACK)
        # Thin white connecting pipe from clamp down to cell
        c.box(s * 8, s * 8, 12, 13, 85, 87, M["white_hi"], P_PACK)
        # Side cell cylindrical-box body
        c.box(s * 7, s * 10, 11, 14, 76, 85, M["metal_mid"], P_PACK)
        c.box(s * 7, s * 10, 11, 14, 85, 85, M["metal_hi"], P_PACK)
        c.box(s * 7, s * 10, 11, 14, 76, 76, M["metal_dark"], P_PACK)
        # Glowing vertical window (visible from BOTH back and side!)
        c.box(s * 8, s * 9, 14, 14, 78, 82, M["emit_yellow"], P_PACK)
        c.box(s * 8, s * 8, 14, 14, 79, 81, M["emit_white"], P_PACK)
        c.box(s * 10, s * 10, 12, 13, 78, 82, M["emit_yellow"], P_PACK)
        c.box(s * 10, s * 10, 12, 12, 79, 81, M["emit_white"], P_PACK)
        # Brass/amber connector ring at bottom of cell
        c.box(s * 8, s * 9, 12, 13, 74, 75, M["yellow_shd"], P_PACK)

    # Bottom U-shaped white/silver manifold pipe frame (z=72..74, y=13..14)
    c.box(-8, 8, 13, 14, 72, 73, M["white_hi"], P_PACK)
    c.box(-8, 8, 14, 14, 72, 72, M["white_shd"], P_PACK)
    for s in (-1, 1):
        c.box(s * 8, s * 9, 13, 14, 72, 74, M["white_hi"], P_PACK)
        # Vertical center-flank struts
        c.box(s * 4, s * 4, 12, 14, 71, 75, M["white_hi"], P_PACK)
        c.set(s * 4, 14, 71, M["metal_dark"], P_PACK)

    # Subtle side-view amber accent flush on lower core flank (doesn't overlap back bars)
    for s in (-1, 1):
        c.box(s * 4, s * 4, 15, 15, 78, 80, M["emit_amber"], P_PACK)

    # Lower hanging black flexible hose loop tucked cleanly at outer lower side (|x|=9, clear of back manifold!)
    for s in (-1, 1):
        hose_pts = [
            (s * 9, 13, 76),
            (s * 9, 15, 76),
            (s * 9, 15, 74),
            (s * 9, 17, 74),
            (s * 9, 17, 70),
            (s * 9, 16, 70),
            (s * 9, 16, 69),
            (s * 9, 13, 69),
            (s * 9, 13, 70),
            (s * 9, 12, 70),
            (s * 9, 12, 74),
        ]
        for i in range(len(hose_pts) - 1):
            c.line3d(hose_pts[i], hose_pts[i + 1], M["metal_deep"], P_PACK, radius=0.0)


# ============================================================================
# 4 & 5. ARMS & GLOVED HANDS (symmetric)
# ============================================================================
def build_arm(c: VoxelCanvas, side: int) -> None:
    """side = -1 for character's RIGHT (-X), +1 for character's LEFT (+X)."""
    part = P_ARM_R if side < 0 else P_ARM_L

    # Centerline knots (z, |x|, y, rx, ry) — fuller athletic shoulders + natural bent forearm
    arm_knots = [
        (60, 24.4, -3.8, 3.4, 3.6),
        (65, 23.0, -2.2, 3.8, 4.0),
        (70, 21.4, -0.2, 4.0, 4.1),
        (75, 19.8,  1.6, 4.2, 4.3),  # elbow clearly slightly back so brown elbow pad pops in side view
        (81, 18.0,  0.8, 4.3, 4.5),
        (87, 15.8,  0.3, 4.6, 4.7),
        (92, 13.8,  0.2, 4.8, 4.9),
        (95, 11.8,  0.4, 3.6, 4.2),
    ]

    for z in range(60, 96):
        ax, ay, rx, ry = interp_curve(z, arm_knots)
        cx = side * ax
        for x in range(int(math.floor(cx - rx - 1)), int(math.ceil(cx + rx + 1)) + 1):
            for y in range(int(math.floor(ay - ry - 1)), int(math.ceil(ay + ry + 1)) + 1):
                dx = (x - cx) / rx
                dy = (y - ay) / ry
                # Slight flare on wrist gauntlet cuff edges
                scale_r = 1.08 if z in (60, 64, 65) else 1.0
                if (abs(dx) / scale_r) ** 2.6 + (abs(dy) / scale_r) ** 2.6 <= 1.0:
                    # Don't overwrite torso chest/shoulder strap interior
                    if side * x < 11 and z >= 91:
                        continue
                    is_outer = (x - cx) * side >= -0.6
                    is_inner = (x - cx) * side < -1.0

                    # Sleeve band coloring by Z
                    if z >= 91:
                        col = M["yellow_hi"] if (z >= 93 or is_outer) else M["yellow_mid"]
                        if is_inner and z <= 92:
                            col = M["suit_dark"]
                    elif 85 <= z <= 90:
                        if (x - cx) * side < 0.2 and z <= 89:
                            col = M["suit_dark"] if y >= ay else M["suit_mid"]
                        else:
                            col = M["yellow_hi"] if z >= 88 else M["yellow_mid"]
                    elif 82 <= z <= 84:
                        col = M["yellow_mid"] if is_outer else M["suit_dark"]
                        if (x - cx) * side >= 0.2 and z == 82:
                            col = M["yellow_hi"]
                    elif 79 <= z <= 81:
                        # Crisp bright upper white reflective band
                        col = M["white_hi"] if z in (79, 80) else M["white_mid"]
                    elif 75 <= z <= 78:
                        col = M["yellow_hi"] if z in (77, 78) else M["yellow_mid"]
                    elif 72 <= z <= 74:
                        # Slightly shaded ochre elbow bend crease
                        col = M["yellow_shd"] if z == 73 else M["yellow_mid"]
                    elif 68 <= z <= 71:
                        col = M["yellow_hi"] if z == 69 else M["yellow_mid"]
                    elif 65 <= z <= 67:
                        # Crisp bright lower white reflective cuff band
                        col = M["white_hi"] if z in (65, 66) else M["white_mid"]
                    else:
                        # z = 60..64: dark ribbed tactical wrist gauntlet
                        if z in (64, 62, 60):
                            col = M["metal_deep"]
                        elif z == 63:
                            col = M["suit_dark"]
                        else:
                            col = M["suit_mid"]

                    c.set(x, y, z, col, part)

        # Outer shoulder armor patch (z=84..90, +1 voxel proud on outer ±X face)
        if 84 <= z <= 90:
            px = int(round(cx + side * (rx + 0.4)))
            for dy_i in range(-3, 4):
                py = int(round(ay)) + dy_i
                is_border = z in (84, 90) or abs(dy_i) == 3
                if is_border:
                    col = M["metal_dark"] if z == 84 else M["metal_mid"]
                elif z in (86, 87) and abs(dy_i) <= 1:
                    col = M["yellow_hi"]
                else:
                    col = M["white_hi"] if z == 88 else M["white_mid"]
                c.set(px, py, z, col, part)
                if not is_border:
                    c.set(px - side, py, z, M["metal_dark"], part, overwrite=False)

        # Raised brown elbow pad on BACK of elbow (z=70..76)
        if 70 <= z <= 76:
            py_back = int(round(ay + ry + 0.5))
            for dx_i in range(-2, 3):
                px = int(round(cx)) + dx_i
                if abs(dx_i) == 2:
                    col = M["brown_dark"]
                elif z in (70, 76):
                    col = M["brown_dark"]
                elif z == 73:
                    col = M["brown_mid"]
                else:
                    col = M["brown_hi"]
                c.set(px, py_back, z, col, part)
                c.set(px, py_back - 1, z, M["brown_dark"], part)

    # Bright yellow outer wrist gauntlet side tab (z=61..62)
    ax62, ay62, rx62, _ = interp_curve(62, arm_knots)
    tx = int(round(side * (ax62 + rx62 + 0.6)))
    ty = int(round(ay62))
    c.box(tx, tx, ty - 1, ty + 1, 61, 62, M["yellow_hi"], part)
    c.set(tx, ty - 1, 61, M["yellow_shd"], part)

    # Gloved Hand (z=50..60, follows bent forearm at cx=side*24.4, cy=-4)
    hx = int(round(side * 24.4))
    hy = -4
    # Fuller tactical palm block (z=55..60)
    for z in range(55, 60):
        cur_x = int(round(hx + side * (0.2 if z >= 57 else 0.0)))
        c.box(cur_x - side * 1, cur_x + side * 1, hy - 2, hy + 2, z, z, M["glove_dark"], part)
        c.box(cur_x - side * 1, cur_x - side * 1, hy - 1, hy + 1, z, z, M["glove_mid"], part)

    # Tan/cream knuckle armor plate on OUTER face of hand (z=55..59)
    for z in range(55, 60):
        for dy_i in range(-2, 3):
            col = M["tan_hi"] if z >= 57 else M["tan_mid"]
            if z == 55 or abs(dy_i) == 2:
                col = M["tan_dark"]
            c.set(hx + side * 2, hy + dy_i, z, col, part)

    # Thumb on front-inner side of palm (2 voxels thick, curving naturally with clear gap)
    c.box(hx - side * 2, hx - side * 1, hy - 3, hy - 2, 56, 58, M["glove_dark"], part)
    c.box(hx - side * 3, hx - side * 2, hy - 3, hy - 2, 54, 56, M["glove_mid"], part)
    c.box(hx - side * 3, hx - side * 2, hy - 3, hy - 2, 53, 54, M["glove_dark"], part)

    # 4 Articulated fingers (clean 2-voxel rounded profile curving inward, no skinny dangling spike)
    finger_specs = [
        (-2, 55, 51),  # index
        (-1, 55, 50),  # middle
        ( 0, 55, 50),  # ring
        ( 1, 55, 51),  # pinky
    ]
    for idx, (dy_off, zt, zb) in enumerate(finger_specs):
        col_f = M["glove_dark"] if idx % 2 == 0 else M["glove_mid"]
        for z in range(zb, zt + 1):
            if z >= 54:
                fx0, fx1 = hx, hx + side * 1
            elif z >= 52:
                fx0, fx1 = hx - side * 1, hx + side * 1
            else:
                fx0, fx1 = hx - side * 1, hx
            c.box(fx0, fx1, hy + dy_off, hy + dy_off, z, z, col_f, part)
    # Extra 1-voxel outer knuckle thickness on back of upper fingers
    c.box(hx + side * 1, hx + side * 1, hy - 2, hy + 1, 53, 55, M["glove_dark"], part)


# ============================================================================
# 6. UTILITY BELT & WAIST POUCHES
# ============================================================================
def build_belt(c: VoxelCanvas) -> None:
    # Main brown leather utility belt (z=63..67)
    for z in range(63, 68):
        rx, ry, cy = torso_half_extents(z)
        for x in range(-12, 13):
            for y in range(-8, 9):
                d = (abs(x) / (rx + 0.9)) ** 2.8 + (abs(y - cy) / (ry + 0.9)) ** 2.8
                d_in = (abs(x) / (rx - 0.8)) ** 2.8 + (abs(y - cy) / (ry - 0.8)) ** 2.8
                if d <= 1.0 and d_in >= 0.85:
                    if z in (63, 67):
                        col = M["brown_dark"]
                    elif abs(x) == 5 and y < 0:
                        col = M["brown_hi"]  # belt keeper loop
                    else:
                        col = M["brown_mid"]
                    c.set(x, y, z, col, P_BELT)

    # Silver H-shaped center buckle (x=-3..+3, z=63..67, y=-8..-7)
    c.box(-3, 3, -8, -7, 63, 67, M["metal_hi"], P_BELT)
    c.box(-3, 3, -8, -8, 63, 63, M["metal_mid"], P_BELT)
    # Notch top & bottom center to form crisp industrial H
    c.box(-1, 1, -8, -8, 67, 67, M["brown_dark"], P_BELT)
    c.box(-1, 1, -8, -8, 63, 63, M["brown_dark"], P_BELT)
    # Subtle side slots on H-buckle
    c.set(-2, -8, 65, M["metal_dark"], P_BELT)
    c.set(2, -8, 65, M["metal_dark"], P_BELT)

    # Front-RIGHT brown pouch (-X, viewer's LEFT — sleek & fitted at y=-9..-6)
    c.box(-11, -7, -9, -6, 62, 68, M["brown_mid"], P_BELT)
    c.box(-11, -7, -9, -7, 66, 68, M["brown_hi"], P_BELT)
    c.box(-11, -7, -9, -9, 65, 65, M["brown_dark"], P_BELT)
    c.box(-11, -7, -9, -9, 62, 62, M["brown_deep"], P_BELT)
    c.box(-9, -8, -9, -9, 64, 65, M["tan_hi"], P_BELT)
    c.set(-9, -9, 64, M["brown_deep"], P_BELT)

    # Front-LEFT brown pouch (+X, viewer's RIGHT — slightly taller/wider)
    c.box(6, 11, -9, -6, 61, 68, M["brown_mid"], P_BELT)
    c.box(6, 11, -9, -7, 66, 68, M["brown_hi"], P_BELT)
    c.box(6, 11, -9, -9, 65, 65, M["brown_dark"], P_BELT)
    c.box(6, 11, -9, -9, 61, 61, M["brown_deep"], P_BELT)
    c.box(8, 9, -9, -9, 63, 64, M["tan_hi"], P_BELT)
    c.set(8, -9, 63, M["brown_deep"], P_BELT)
    c.box(8, 8, -9, -9, 66, 68, M["brown_mid"], P_BELT)

    # Side hip brown pouches (both sides)
    for s in (-1, 1):
        c.box(s * 11, s * 13, -5, 4, 62, 68, M["brown_mid"], P_BELT)
        c.box(s * 11, s * 13, -5, 4, 66, 68, M["brown_hi"], P_BELT)
        c.box(s * 13, s * 13, -5, 4, 65, 65, M["brown_dark"], P_BELT)
        c.box(s * 11, s * 13, 0, 0, 62, 68, M["brown_dark"], P_BELT)  # splits into twin side pouch
        c.set(s * 13, -2, 64, M["brown_deep"], P_BELT)
        c.set(s * 13, 2, 64, M["brown_deep"], P_BELT)

    # Small hanging orange/brown canister under LEFT hip pouch (+X ONLY!)
    c.box(11, 13, -1, 2, 57, 60, M["orange_dark"], P_BELT)
    c.box(12, 13, -1, 1, 58, 59, M["orange_hi"], P_BELT)
    c.box(11, 13, -1, 2, 60, 61, M["metal_deep"], P_BELT)  # dark cap attached to belt pouch
    c.set(13, 0, 58, M["yellow_hi"], P_BELT)

    # Rear center wide tan/khaki twin-buckle butt-pack (x=-6..+6, z=62..69, y=7..11)
    c.box(-6, 6, 7, 11, 62, 69, M["tan_mid"], P_BELT)
    c.box(-6, 6, 7, 11, 66, 69, M["tan_hi"], P_BELT)
    c.box(-6, 6, 11, 11, 65, 65, M["tan_dark"], P_BELT)
    c.box(-6, 6, 11, 11, 62, 62, M["brown_dark"], P_BELT)
    c.box(0, 0, 11, 11, 62, 65, M["tan_dark"], P_BELT)  # subtle center seam
    # Two vertical brown compression straps + yellow square buckles
    for s in (-1, 1):
        c.box(s * 4, s * 4, 11, 11, 62, 69, M["brown_dark"], P_BELT)
        c.box(s * 3, s * 5, 11, 12, 65, 66, M["yellow_hi"], P_BELT)
        c.set(s * 4, 12, 65, M["brown_deep"], P_BELT)

    # Rear-LEFT vertical white/cream canister (+X, viewer's LEFT in back view!)
    c.box(7, 10, 7, 11, 60, 68, M["white_mid"], P_BELT)
    c.box(7, 10, 10, 11, 66, 68, M["white_hi"], P_BELT)
    c.box(7, 10, 11, 11, 65, 65, M["metal_dark"], P_BELT)
    c.box(7, 10, 11, 11, 60, 60, M["white_shd"], P_BELT)
    c.box(8, 9, 11, 11, 62, 63, M["white_hi"], P_BELT)
    c.box(8, 8, 9, 10, 69, 70, M["metal_hi"], P_BELT)  # top antenna/cap nub
    c.set(8, 10, 59, M["metal_dark"], P_BELT)  # bottom valve nozzle

    # Rear-RIGHT tall brown utility pouch (-X, viewer's RIGHT in back view!)
    c.box(-10, -7, 7, 11, 60, 69, M["brown_mid"], P_BELT)
    c.box(-10, -7, 10, 11, 66, 69, M["brown_hi"], P_BELT)
    c.box(-10, -7, 11, 11, 65, 65, M["brown_dark"], P_BELT)
    c.box(-10, -7, 11, 11, 60, 60, M["brown_deep"], P_BELT)
    c.box(-9, -8, 11, 12, 65, 66, M["yellow_hi"], P_BELT)


# ============================================================================
# 7. LEGS, THIGH HARNESS, ASYMMETRIC GEAR & KNEE PADS
# ============================================================================
def leg_center(z: float, side: int) -> tuple[float, float, float, float]:
    """Return (cx, cy, rx, ry) of leg at height z — sturdy cargo trousers with subtle S-curve."""
    knots = [
        (16, 11.4,  1.8, 3.8, 4.0),  # cinched ankle cuff
        (19, 11.1,  1.9, 5.1, 5.1),  # lower shin flare
        (24, 10.8,  2.2, 5.4, 5.4),  # mid calf curved naturally back
        (29, 10.3,  0.5, 4.8, 4.9),  # below knee
        (33, 10.0, -1.0, 5.0, 5.0),  # knee subtly forward
        (38,  9.3, -0.3, 5.2, 5.2),  # lower thigh
        (45,  8.3,  0.1, 5.6, 5.6),  # sturdy mid thigh
        (52,  6.7,  0.2, 6.0, 5.8),  # full upper thigh joining pelvis smoothly
    ]
    ax, cy, rx, ry = interp_curve(z, knots)
    return side * ax, cy, rx, ry


def build_legs(c: VoxelCanvas) -> None:
    # Fill both legs (cargo trousers)
    for side in (-1, 1):
        for z in range(16, 54):
            cx, cy, rx, ry = leg_center(z, side)
            for x in range(int(math.floor(cx - rx - 1)), int(math.ceil(cx + rx + 1)) + 1):
                for y in range(int(math.floor(cy - ry - 1)), int(math.ceil(cy + ry + 1)) + 1):
                    # Keep clean narrow gap between thighs below crotch (z <= 51)
                    if z <= 51 and abs(x) < (1 if z >= 49 else (2 if z >= 45 else 3)):
                        continue
                    dx = (x - cx) / rx
                    dy = (y - cy) / ry
                    if abs(dx) ** 2.7 + abs(dy) ** 2.7 <= 1.0:
                        # Subtle baggy cargo trouser creases & panel tones
                        if z in (18, 28, 37, 38):
                            col = M["suit_deep"]
                        elif 20 <= z <= 27 and y > cy + 2.5 and abs(x - cx) <= 2.6:
                            col = M["suit_hi"] if z in (22, 23, 25) else M["suit_mid"]  # back calf armor panel
                        elif 21 <= z <= 27 and y < cy - 2.0 and abs(x - cx) <= 2.5:
                            col = M["suit_mid"] if z % 2 == 0 else M["suit_dark"]
                        elif (x - cx) * side > 3.0 and 20 <= z <= 27:
                            col = M["suit_dark"]  # outer shin gaiter panel
                        elif 39 <= z <= 45 and y < cy and abs(x - cx) <= 2.2:
                            col = M["suit_hi"] if z in (40, 43) else M["suit_mid"]  # front thigh highlight panel
                        elif (z // 3 + int(abs(x - cx)) // 2) % 3 == 0:
                            col = M["suit_dark"]
                        else:
                            col = M["suit_mid"]
                        c.set(x, y, z, col, P_LEGS)

        # ---- Climbing Harness V-Straps (front & inner thigh) ----
        # Vertical drop from front belt (side*7, -7, 62) to connector (side*9, -6, 56)
        c.line3d((side * 7, -7, 62), (side * 9, -6, 56), M["brown_mid"], P_LEGS, radius=0.7)
        # Diagonal V-strap from (side*9, -6, 56) down-inward to crotch/inner thigh (side*2, -6, 49)
        c.line3d((side * 9, -6, 56), (side * 2, -6, 49), M["brown_mid"], P_LEGS, radius=0.8)
        c.line3d((side * 9, -6, 55), (side * 2, -6, 48), M["brown_dark"], P_LEGS, radius=0.5)
        # Silver D-ring connector at hip-thigh junction
        c.box(side * 8, side * 9, -7, -6, 55, 57, M["metal_hi"], P_LEGS)

        # Horizontal thigh harness strap wrapping around leg (z=46..48)
        for z in (46, 47, 48):
            cx, cy, rx, ry = leg_center(z, side)
            for x in range(int(math.floor(cx - rx - 2)), int(math.ceil(cx + rx + 2)) + 1):
                for y in range(int(math.floor(cy - ry - 2)), int(math.ceil(cy + ry + 2)) + 1):
                    d = (abs(x - cx) / (rx + 0.8)) ** 2.7 + (abs(y - cy) / (ry + 0.8)) ** 2.7
                    di = (abs(x - cx) / (rx - 0.3)) ** 2.7 + (abs(y - cy) / (ry - 0.3)) ** 2.7
                    if d <= 1.0 and di >= 0.9:
                        if z == 48 and side > 0:
                            continue  # slight natural asymmetry in strap thickness
                        col = M["brown_dark"] if z == 46 else M["brown_mid"]
                        c.set(x, y, z, col, P_LEGS)

        # ---- Sculpted Tan/Cream Knee Pad (z=28..36) ----
        kcx, kcy, krx, kry = leg_center(32, side)
        ikx = int(round(kcx))
        iky = int(round(kcy - kry)) - 2
        # Dark brown padded backing wrapping sides of knee
        c.box(ikx - 4, ikx + 4, iky + 2, iky + 4, 29, 35, M["brown_dark"], P_LEGS)
        # Outer tan beveled octagonal armor shell
        for dx_i in range(-3, 4):
            for dz_i in range(-4, 5):
                if abs(dx_i) == 3 and abs(dz_i) == 4:
                    continue
                is_edge = abs(dx_i) == 3 or abs(dz_i) == 4
                c.set(ikx + dx_i, iky + 1, 32 + dz_i, M["tan_dark"] if is_edge else M["tan_mid"], P_LEGS)
                if not is_edge:
                    col = M["tan_hi"] if dz_i >= 1 else M["tan_mid"]
                    if dz_i == -3:
                        col = M["tan_dark"]
                    c.set(ikx + dx_i, iky, 32 + dz_i, col, P_LEGS)
        # Crisp micro corner rivets & upper ridge
        c.box(ikx - 2, ikx + 2, iky, iky, 36, 36, M["tan_hi"], P_LEGS)
        for rx_s in (-2, 2):
            for rz_s in (29, 34):
                c.set(ikx + rx_s, iky, rz_s, M["tan_dark"], P_LEGS)

        # Rear knee horizontal ribbed brown straps (z=30..35)
        for z in range(30, 36):
            cx, cy, rx, ry = leg_center(z, side)
            py_b = int(round(cy + ry)) + 1
            col = M["brown_dark"] if z % 2 == 0 else M["brown_mid"]
            c.box(int(round(cx)) - 3, int(round(cx)) + 3, py_b - 2, py_b, z, z, col, P_LEGS)
            # Side strap continuation
            c.box(int(round(cx + side * (rx - 1))), int(round(cx + side * rx)), py_b - 3, py_b - 2, z, z, M["brown_dark"], P_LEGS)
            c.box(int(round(cx - side * (rx - 1))), int(round(cx - side * rx)), py_b - 3, py_b - 2, z, z, M["brown_dark"], P_LEGS)
        # Small silver side buckle on outer knee strap (visible in side & iso)
        c.box(int(round(kcx + side * (krx + 0.6))), int(round(kcx + side * (krx + 0.6))), 1, 2, 32, 34, M["metal_hi"], P_LEGS)

        # ---- Outer Calf Cargo Pouch (z=23..29, both legs) ----
        ccx, ccy, crx, _ = leg_center(26, side)
        px_out = int(round(ccx + side * crx))
        c.box(px_out, px_out + side * 2, -1, 3, 23, 29, M["pouch_olive"], P_LEGS)
        c.box(px_out + side * 1, px_out + side * 2, -1, 3, 27, 29, M["brown_mid"], P_LEGS)  # flap
        c.box(px_out + side * 2, px_out + side * 2, -1, 3, 26, 26, M["brown_deep"], P_LEGS)
        c.box(px_out + side * 2, px_out + side * 2, -1, 3, 23, 23, M["suit_deep"], P_LEGS)
        # Tiny bright yellow square latch button on flap
        c.set(px_out + side * 2, 1, 27, M["yellow_hi"], P_LEGS)

    # ---- ASYMMETRIC THIGH GEAR ----
    # 1) Char's RIGHT thigh (-X, viewer's LEFT in front view):
    #    Brown holster + grey tool/pistol grip + orange flare tool + silver front strap buckle
    # Silver buckle on front right thigh strap
    c.box(-9, -7, -6, -5, 45, 47, M["metal_hi"], P_LEGS)
    c.set(-8, -6, 46, M["brown_dark"], P_LEGS)
    # Brown holster on outer right thigh
    c.box(-16, -13, -2, 3, 43, 52, M["brown_mid"], P_LEGS)
    c.box(-16, -14, -1, 2, 43, 51, M["brown_hi"], P_LEGS)
    c.box(-16, -14, -2, 3, 52, 52, M["brown_dark"], P_LEGS)
    c.box(-15, -14, -1, 1, 41, 42, M["metal_mid"], P_LEGS)  # lower barrel/nozzle tip
    # Secondary slim grey strap clamp on back of holster
    c.box(-16, -14, 2, 3, 44, 51, M["brown_dark"], P_LEGS)
    # Grey pistol/tool grip sticking up & slightly back from holster
    c.box(-16, -14, 0, 3, 53, 56, M["metal_mid"], P_LEGS)
    c.box(-16, -15, 2, 4, 54, 56, M["metal_hi"], P_LEGS)
    c.set(-15, 1, 55, M["metal_deep"], P_LEGS)
    c.box(-15, -14, 3, 4, 52, 54, M["metal_dark"], P_LEGS)
    # Bright orange vertical flare/multi-tool clipped flush to front-outer right thigh
    c.box(-13, -11, -6, -5, 46, 51, M["orange_hi"], P_LEGS)
    c.box(-13, -11, -6, -6, 46, 46, M["orange_dark"], P_LEGS)
    c.set(-12, -6, 49, M["orange_dark"], P_LEGS)
    c.set(-12, -6, 51, M["orange_dark"], P_LEGS)
    # Silver carabiner loop connecting orange tool up to hip harness
    c.box(-12, -11, -6, -5, 52, 54, M["metal_hi"], P_LEGS)
    c.set(-12, -6, 53, M["suit_dark"], P_LEGS)
    # Two yellow/cream tips sticking out bottom of orange tool
    c.box(-13, -13, -6, -5, 44, 45, M["yellow_hi"], P_LEGS)
    c.box(-11, -11, -6, -5, 44, 45, M["yellow_hi"], P_LEGS)
    # Compact slim rear-side orange & silver tool accents (framed neatly by silver on side_right!)
    c.box(-12, -11, 5, 6, 47, 51, M["orange_hi"], P_LEGS)
    c.box(-13, -13, 5, 6, 42, 51, M["metal_mid"], P_LEGS)
    c.box(-10, -10, 5, 6, 43, 47, M["metal_hi"], P_LEGS)
    # Secondary rear brown strap loop on right thigh
    c.box(-13, -5, 5, 6, 48, 49, M["brown_mid"], P_LEGS)
    c.box(-10, -8, 6, 6, 48, 49, M["metal_hi"], P_LEGS)

    # 2) Char's LEFT thigh (+X, viewer's RIGHT in front view):
    #    Twin slate-grey boxy tool pouches + silver/yellow protruding tools
    # Small gold/tan buckle on front left thigh strap
    c.box(7, 8, -6, -5, 46, 48, M["yellow_hi"], P_LEGS)
    c.set(7, -6, 47, M["brown_dark"], P_LEGS)
    # Front-outer slate-grey tool pouch (tall rectangular)
    c.box(12, 16, -6, -1, 41, 51, M["metal_dark"], P_LEGS)
    c.box(13, 16, -6, -2, 42, 50, M["metal_mid"], P_LEGS)
    c.box(12, 16, -6, -6, 51, 51, M["metal_hi"], P_LEGS)
    c.box(12, 16, -6, -6, 41, 41, M["metal_deep"], P_LEGS)
    # Vertical yellow/tan latch clasp on front of pouch
    c.box(14, 15, -6, -6, 45, 47, M["yellow_mid"], P_LEGS)
    c.set(14, -6, 46, M["metal_deep"], P_LEGS)
    # Protruding silver tool clip/handle out top of front pouch
    c.box(13, 15, -5, -3, 52, 55, M["metal_hi"], P_LEGS)
    c.set(14, -5, 53, M["metal_deep"], P_LEGS)
    # Rear-outer companion slate-grey tool pouch (with crisp small vertical yellow clasp!)
    c.box(13, 16, 0, 5, 42, 51, M["metal_dark"], P_LEGS)
    c.box(14, 16, 1, 5, 43, 50, M["metal_mid"], P_LEGS)
    c.box(14, 15, 5, 5, 45, 47, M["yellow_mid"], P_LEGS)
    c.set(14, 5, 46, M["metal_deep"], P_LEGS)
    # Protruding tools (silver + yellow cartridge) out top of rear pouch
    c.box(13, 14, 1, 3, 52, 54, M["metal_hi"], P_LEGS)
    c.box(15, 15, 1, 2, 52, 54, M["yellow_hi"], P_LEGS)
    # Small rear buckle on left thigh strap
    c.box(7, 9, 6, 6, 47, 48, M["yellow_mid"], P_LEGS)


# ============================================================================
# 8. HEAVY INDUSTRIAL BOOTS (z = 0..17)
# ============================================================================
def build_boots(c: VoxelCanvas) -> None:
    for side in (-1, 1):
        bx = side * 11  # ankle x center

        # Ankle shaft (z=9..16)
        for z in range(9, 17):
            cy = lerp(0.8, 1.8, (z - 9) / 7.0)
            rx = 3.7 if z <= 14 else 3.9
            ry = 4.1 if z <= 13 else 3.9
            for x in range(int(bx - 5), int(bx + 6)):
                for y in range(-5, 7):
                    if (abs(x - bx) / rx) ** 2.8 + (abs(y - cy) / ry) ** 2.8 <= 1.0:
                        if z in (15, 16):
                            # Bright yellow top ankle collar band
                            col = M["yellow_hi"] if z == 16 else M["yellow_mid"]
                            if z == 16 and y < cy - 2.0 and abs(x - bx) <= 2:
                                col = M["tan_hi"]  # padded cream-tan front tongue tab
                            elif z == 15 and y < cy - 2.5 and abs(x - bx) <= 1:
                                col = M["tan_mid"]
                        elif z in (11, 12) and y < cy - 2.2 and abs(x - bx) <= 2:
                            col = M["yellow_hi"]  # front shin yellow accent stripe
                        elif z in (9, 13):
                            col = M["suit_deep"]
                        elif y > cy + 2.2 and abs(x - bx) <= 1 and z in (11, 12):
                            col = M["brown_mid"]
                        else:
                            col = M["suit_dark"] if z % 2 == 0 else M["suit_mid"]
                        c.set(x, y, z, col, P_BOOTS)

        # Lower boot upper body, instep & squared toe cap (z=3..8)
        for z in range(3, 9):
            y_front = -11 if z <= 5 else (-10 if z == 6 else (-8 if z == 7 else -5))
            y_back = 9 if z <= 6 else (8 if z == 7 else 6)
            for y in range(y_front, y_back + 1):
                # Slight outward heroic toe splay (~1 voxel)
                splay = side * (0.8 if y <= -6 else (0.4 if y <= -1 else 0.0))
                fcx = bx + splay
                half_w = 4.2 if z <= 4 else (3.8 if z <= 6 else 3.6)
                if y == y_front or y == y_back:
                    half_w -= 0.7
                for x in range(int(math.floor(fcx - half_w - 1)), int(math.ceil(fcx + half_w + 1)) + 1):
                    if abs(x - fcx) <= half_w:
                        # Toe cap (front y <= -5)
                        if y <= -5:
                            if z == 3 and abs(x - fcx) >= half_w - 1.2:
                                col = M["tan_mid"]
                            elif z in (6, 7) and -8 <= y <= -5 and abs(x - fcx) <= 2.2:
                                col = M["yellow_hi"]  # prominent yellow toe-top patch visible in front & iso!
                            elif z >= 5:
                                col = M["metal_mid"]
                            else:
                                col = M["metal_dark"] if y == y_front else M["suit_mid"]
                        # Heel counter (back y >= 4)
                        elif y >= 4:
                            if z == 6 and y == y_back and abs(x - fcx) <= 1.2:
                                col = M["yellow_hi"]  # crisp compact rear yellow heel square
                            elif z in (5, 6) and abs(x - fcx) >= half_w - 0.9 and y >= 6:
                                col = M["yellow_mid"] if z == 5 else M["brown_hi"]
                            elif z == 3:
                                col = M["tan_mid"]
                            else:
                                col = M["brown_mid"] if y >= 6 else M["suit_dark"]
                        # Midfoot / instep
                        else:
                            if z == 3:
                                col = M["tan_mid"]  # crisp tan lower foxing stripe
                            elif z == 7 and y == -5 and abs(x - fcx) <= 2:
                                col = M["yellow_hi"]
                            elif z >= 6 and abs(x - fcx) <= 2.5 and y <= -2:
                                col = M["tan_hi"]  # instep tongue highlight
                            else:
                                col = M["metal_mid"] if z == 5 else M["suit_mid"]
                        c.set(x, y, z, col, P_BOOTS)

        # Diagonal brown leather instep buckle strap (z=5..9, slightly bolder across front instep)
        for z in range(5, 10):
            sy = int(round(lerp(-6, -1, (z - 5) / 4.0)))
            splay = side * 0.4
            fcx = int(round(bx + splay))
            if z in (7, 8):
                c.box(fcx - 4, fcx + 4, sy - 2, sy, z, z, M["brown_hi"], P_BOOTS)
                c.box(fcx - 3, fcx + 3, sy - 2, sy - 1, z, z, M["brown_mid"], P_BOOTS)
            else:
                # Strap sides wrapping down to sole
                c.set(fcx - 4, sy, z, M["brown_dark"], P_BOOTS)
                c.set(fcx + 4, sy, z, M["brown_dark"], P_BOOTS)
                c.set(fcx - 4, sy + 1, z, M["brown_mid"], P_BOOTS)
                c.set(fcx + 4, sy + 1, z, M["brown_mid"], P_BOOTS)
        # Small silver buckle on outer side of instep strap
        c.box(bx + side * 4, bx + side * 5, -2, -1, 7, 8, M["metal_hi"], P_BOOTS)

        # Heavy Lugged Treaded Rubber Sole (z=0..2)
        for z in range(0, 3):
            for y in range(-12, 10):
                splay = side * (0.9 if y <= -6 else (0.4 if y <= -1 else 0.0))
                fcx = bx + splay
                half_w = 4.6
                if y in (-12, 9):
                    half_w = 3.6
                for x in range(int(math.floor(fcx - half_w - 1)), int(math.ceil(fcx + half_w + 1)) + 1):
                    if abs(x - fcx) <= half_w:
                        if z == 0:
                            # Crisp lugged tread notches on bottom row!
                            is_outer_rim = abs(x - fcx) >= half_w - 1.2 or y in (-12, 9)
                            is_arch_gap = 0 <= y <= 2
                            if is_arch_gap and is_outer_rim:
                                continue
                            if is_outer_rim and y % 3 == 0 and y not in (-12, 9):
                                continue
                            col = M["sole_dark"]
                        elif z == 1:
                            col = M["sole_mid"] if (abs(x - fcx) >= half_w - 1.0) else M["sole_dark"]
                        else:
                            col = M["sole_mid"]
                        c.set(x, y, z, col, P_BOOTS)


# ============================================================================
# MAGICA-VOXEL .VOX WRITER (strict v150 format)
# ============================================================================
def write_vox(path: str, mat: np.ndarray) -> None:
    """Export solid voxels to a standard MagicaVoxel .vox (v150) file."""
    # Note: MagicaVoxel uses Z-up, size_x, size_y, size_z <= 256.
    # Flip Y so front faces -Y? Actually in MagicaVoxel -Y is front too!
    sx, sy, sz = mat.shape
    assert sx <= 256 and sy <= 256 and sz <= 256
    coords = np.argwhere(mat != 0)
    n_vox = len(coords)

    def chunk(cid: bytes, content: bytes, children: bytes = b"") -> bytes:
        return cid + struct.pack("<II", len(content), len(children)) + content + children

    size_chunk = chunk(b"SIZE", struct.pack("<III", sx, sy, sz))

    xyzi_buf = bytearray(4 + n_vox * 4)
    struct.pack_into("<I", xyzi_buf, 0, n_vox)
    off = 4
    for x, y, z in coords:
        cidx = int(mat[x, y, z])
        xyzi_buf[off] = int(x)
        xyzi_buf[off + 1] = int(y)
        xyzi_buf[off + 2] = int(z)
        xyzi_buf[off + 3] = cidx
        off += 4
    xyzi_chunk = chunk(b"XYZI", bytes(xyzi_buf))

    rgba_buf = bytearray(256 * 4)
    for idx in range(1, 256):
        if idx in PALETTE:
            r, g, b = PALETTE[idx][1]
            rgba_buf[(idx - 1) * 4 : idx * 4] = bytes((r, g, b, 255))
        else:
            rgba_buf[(idx - 1) * 4 : idx * 4] = bytes((0, 0, 0, 255))
    rgba_chunk = chunk(b"RGBA", bytes(rgba_buf))

    main_chunk = chunk(b"MAIN", b"", size_chunk + xyzi_chunk + rgba_chunk)
    with open(path, "wb") as f:
        f.write(b"VOX " + struct.pack("<I", 150) + main_chunk)


def generate(out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    c = VoxelCanvas()

    build_torso(c)
    build_legs(c)
    build_boots(c)
    build_arm(c, -1)  # right arm (-X)
    build_arm(c, +1)  # left arm  (+X)
    build_belt(c)
    build_backpack(c)
    build_head(c)

    removed = c.keep_largest_component()

    occ = c.mat != 0
    total = int(occ.sum())
    xs, ys, zs = np.where(occ)
    print(f"Generated Exoplanet Pioneer voxel grid: {NX}x{NY}x{NZ}")
    print(f"Total solid voxels: {total} (removed disconnected: {removed})")
    print(
        f"Occupied world bbox: X=[{xs.min()+X_MIN}..{xs.max()+X_MIN}], "
        f"Y=[{ys.min()+Y_MIN}..{ys.max()+Y_MIN}], "
        f"Z=[{zs.min()+Z_MIN}..{zs.max()+Z_MIN}]"
    )
    for pid, pname in PARTS.items():
        cnt = int((c.part == pid).sum())
        print(f"  Part {pid} ({pname}): {cnt:6d} voxels")

    npz_path = os.path.join(out_dir, "voxels.npz")
    np.savez_compressed(
        npz_path,
        mat=c.mat,
        part=c.part,
        origin=np.array([X_MIN, Y_MIN, Z_MIN], dtype=np.int32),
    )

    meta = {
        "voxel_size": 0.015,
        "origin": [X_MIN, Y_MIN, Z_MIN],
        "shape": [NX, NY, NZ],
        "parts": {str(k): v for k, v in PARTS.items()},
        "palette": {
            str(k): {
                "name": v[0],
                "rgb": list(v[1]),
                "metallic": v[2],
                "roughness": v[3],
                "emission": v[4],
                "coat": v[5],
            }
            for k, v in PALETTE.items()
        },
    }
    with open(os.path.join(out_dir, "palette_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    vox_path = os.path.join(out_dir, "exoplanet_pioneer.vox")
    write_vox(vox_path, c.mat)
    print(f"Saved: {npz_path}, palette_meta.json, {vox_path}")


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    generate(script_dir)
