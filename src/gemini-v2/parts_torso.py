"""
Pelvis, Core Torso, Armored Vest, Chest Telemetry Rig, Surface-Wrapped Shoulder
Straps, and Backpack (with 45-deg manifold pipe elbows & chamfered battery cells).
Single fixed voxel size VOX = 0.010 m.
"""

from __future__ import annotations

import math
import numpy as np
from vox_engine import (
    CUBE, M, VOX, VoxelPart,
    W_X_NY_NZ, W_X_NY_PZ, W_X_PY_NZ, W_X_PY_PZ,
    W_Y_NX_NZ, W_Y_NX_PZ, W_Y_PX_NZ, W_Y_PX_PZ,
    W_Z_NX_NY, W_Z_NX_PY, W_Z_PX_NY, W_Z_PX_PY,
    interp_curve, lerp, smoothstep,
)


def torso_extents(wz: float) -> tuple[float, float, float]:
    """Return (rx, ry, cy) of torso cross-section at world voxel height wz (77..146)."""
    knots = [
        ( 77, 11.8,  7.6, 0.2),  # smooth pelvis crotch bridge
        ( 82, 16.0,  8.8, 0.2),  # hips
        ( 90, 16.2,  9.0, 0.2),  # upper hips
        ( 97, 15.2,  8.8, 0.2),  # belt waist (trim athletic taper!)
        (106, 15.0,  8.8, 0.2),  # lower ribcage / belly
        (117, 16.2,  9.4, 0.2),  # lower chest
        (129, 18.4,  9.9, 0.2),  # mid chest
        (138, 19.6, 10.0, 0.3),  # broad upper chest
        (143, 17.8,  9.0, 0.4),  # trapezius taper
        (146, 13.8,  7.8, 0.5),  # collar base
    ]
    return interp_curve(wz, knots)


def build_torso_core() -> VoxelPart:
    """
    Continuous pelvis + abdomen + upper cream armored vest (world z = 77..146).
    Authored relative to Pelvis bone head (0, 0, 82) so lz = wz - 82.
    """
    def torso_weights(v: np.ndarray) -> dict[str, np.ndarray]:
        wz = 82.0 + v[:, 2] / VOX
        w_up = smoothstep(112.0, 124.0, wz)
        w_lo = smoothstep(90.0, 100.0, wz) * (1.0 - w_up)
        w_pel = 1.0 - w_up - w_lo
        return {
            "Pelvis": w_pel.astype(np.float32),
            "Spine_Lower": w_lo.astype(np.float32),
            "Spine_Upper": w_up.astype(np.float32),
        }

    t = VoxelPart(
        name="Torso_Core",
        bone="Pelvis",
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, 0.0, 0.0),
        weight_fn=torso_weights,
        ao_strength=0.24,
    )

    for wz in range(77, 147):
        lz = wz - 82
        rx, ry, cy = torso_extents(wz)
        for x in range(-21, 22):
            for y in range(-12, 13):
                dx = abs(x) / rx
                dy = abs(y - cy) / ry
                if dx ** 2.9 + dy ** 2.9 <= 1.0:
                    # Slight upward notch at outer hip-crotch transition
                    if wz <= 79 and abs(x) >= 10:
                        continue
                    # Default olive-charcoal undersuit with crisp structural panel shading
                    if x == 0 and y < 0 and 88 <= wz <= 119:
                        col = M["suit_seam"]  # front center vertical seam / placket
                    elif abs(x) == 5 and y < 0 and 100 <= wz <= 118:
                        col = M["suit_dark"]  # twin subtle princess/rib seams
                    elif y < 0 and abs(x) <= 7 and 100 <= wz <= 118:
                        col = M["suit_mid"]
                    elif y < 0 and abs(x) <= 6 and 81 <= wz <= 92:
                        # Clean front pelvis fly/gusset panel
                        if wz in (82, 83) and abs(x) <= 2:
                            col = M["suit_dark"]
                        elif abs(x) == 4 and wz >= 85:
                            col = M["suit_seam"]
                        elif abs(x) <= 3 and wz >= 84:
                            col = M["suit_hi"]
                        else:
                            col = M["suit_mid"]
                    elif y > 0 and 83 <= wz <= 90 and 3 <= abs(x) <= 11:
                        # Rear trouser seat pockets (matches back.png!)
                        if wz == 83 or abs(x) in (3, 11):
                            col = M["suit_dark"]
                        else:
                            col = M["suit_hi"] if wz in (85, 86, 88) else M["suit_mid"]
                    else:
                        col = M["suit_dark"] if abs(x) >= rx - 2.5 else M["suit_mid"]

                    # Upper warm-cream armored vest (wz = 116..146)
                    in_vest = False
                    if wz >= 116:
                        vest_hw = 14.5 if wz < 126 else (15.4 if wz < 140 else 14.2)
                        if wz <= 119 and abs(x) > 12:
                            vest_hw = 0
                        if abs(x) <= vest_hw:
                            if y <= -6 or y >= 6 or wz >= 142:
                                in_vest = True
                            elif 117 <= wz <= 125 and abs(x) >= 12:
                                in_vest = True
                    if in_vest:
                        if wz >= 140 or (y < 0 and abs(x) <= 8 and wz >= 131):
                            col = M["white_bright"]
                        elif wz <= 119 or abs(x) >= 13:
                            col = M["white_shd"]
                        else:
                            col = M["white_hi"] if y < 0 else M["white_mid"]

                    # Dark charcoal armpit gusset separating cream vest from yellow sleeves
                    if 123 <= wz <= 139 and abs(x) >= 15:
                        col = M["suit_deep"] if wz in (128, 134) else M["suit_dark"]

                    t.set(x, y, lz, col)

    # Extra 1-voxel proud front cream vest plate sculpting (wz = 119..142)
    t.box(-11, 11, -11, -9, 120 - 82, 141 - 82, M["white_bright"])
    t.box(-13, 13, -10, -8, 122 - 82, 139 - 82, M["white_hi"])
    t.paint_box(-11, 11, -11, -11, 120 - 82, 120 - 82, M["white_shd"])
    t.paint_box(-13, -13, -10, -10, 122 - 82, 139 - 82, M["white_shd"])
    t.paint_box(13, 13, -10, -10, 122 - 82, 139 - 82, M["white_shd"])
    # Subtle horizontal & vertical engineered panel lines flanking sternum plate on cream chest vest
    t.paint_box(-10, 10, -11, -11, 138 - 82, 138 - 82, M["white_mid"])
    t.paint_box(-8, -8, -11, -11, 130 - 82, 141 - 82, M["white_mid"])
    t.paint_box(8, 8, -11, -11, 130 - 82, 141 - 82, M["white_mid"])
    t.paint_box(-10, 10, -11, -11, 131 - 82, 131 - 82, M["white_mid"])
    # Subtle rear vest plate rim behind backpack shoulders
    t.box(-12, 12, 9, 10, 134 - 82, 144 - 82, M["white_hi"])

    # Horizontal waist / mid-belly brown strap wrapping lower torso (wz = 108..110)
    for wz in (108, 109, 110):
        lz = wz - 82
        rx, ry, cy = torso_extents(wz)
        for x in range(-17, 18):
            for y in range(-11, 12):
                d = (abs(x) / (rx + 0.9)) ** 2.9 + (abs(y - cy) / (ry + 0.9)) ** 2.9
                di = (abs(x) / (rx - 0.5)) ** 2.9 + (abs(y - cy) / (ry - 0.5)) ** 2.9
                if d <= 1.0 and di >= 0.92:
                    # Leave open in center front between the two vertical straps
                    if y < -6 and abs(x) <= 9:
                        continue
                    col = M["brown_dark"] if wz == 108 else M["brown_mid"]
                    if y > 6 and wz == 109:
                        col = M["brown_dark"]
                    t.set(x, y, lz, col)
    # Subtle vertical brown ribbing loops on front belly strap
    for s in (-1, 1):
        for bx in (12, 14):
            t.box(s * bx, s * bx, -9, -8, 108 - 82, 110 - 82, M["brown_dark"])

    return t


def _build_shoulder_strap(side: int) -> VoxelPart:
    """
    Smoothly warped continuous brown webbed shoulder strap (no voxel staircasing!).
    Authored flat along local Z in [0..44], width 4 voxels (x=-1..2), thickness 2 (y=0..1),
    then smoothly warped along the chest & over-the-shoulder contour!
    """
    tag = "R" if side < 0 else "L"
    # Keyframe centerline in Spine_Upper-relative coords (head at z=118): (x, y_front, wz)
    path_knots = [
        ( 0.0, side * 10.5, -10.2, 100.0),  # attaches into belt
        (10.0, side * 10.5, -10.5, 110.0),  # mid-belly buckle
        (18.0, side * 10.5, -10.9, 118.0),  # bottom of chest pod
        (28.0, side * 10.8, -11.4, 129.0),  # top of chest pod
        (37.0, side * 13.8, -10.8, 139.0),  # upper chest angled outward
        (42.0, side * 15.6,  -8.0, 144.8),  # front top of shoulder
        (47.0, side * 15.8,   0.0, 147.2),  # apex over shoulder
        (52.0, side * 15.4,   8.0, 145.0),  # rear shoulder drop
        (57.0, side * 14.0,  11.0, 138.0),  # attaches into backpack yoke
    ]

    def deform_strap(v: np.ndarray) -> np.ndarray:
        out = np.empty_like(v)
        ks = np.array([k[0] for k in path_knots], float)
        kx = np.array([k[1] for k in path_knots], float)
        ky = np.array([k[2] for k in path_knots], float)
        kz = np.array([k[3] - 118.0 for k in path_knots], float)

        s = v[:, 2] / VOX   # along strap [0..57]
        u = v[:, 0]         # across strap width (meters)
        n = v[:, 1]         # thickness outward (meters; -1 = outward normal, +1 = inward)

        cx = np.interp(s, ks, kx) * VOX
        cy = np.interp(s, ks, ky) * VOX
        cz = np.interp(s, ks, kz) * VOX

        # Tangent via small finite difference
        ds = 0.5
        tx = (np.interp(s + ds, ks, kx) - np.interp(s - ds, ks, kx))
        ty = (np.interp(s + ds, ks, ky) - np.interp(s - ds, ks, ky))
        tz = (np.interp(s + ds, ks, kz) - np.interp(s - ds, ks, kz))
        tlen = np.maximum(np.sqrt(tx * tx + ty * ty + tz * tz), 1e-6)
        tx /= tlen; ty /= tlen; tz /= tlen

        # Outward normal roughly perpendicular to tangent in YZ plane (cross(+X, T))
        nx_v = np.zeros_like(tx)
        ny_v = -tz
        nz_v = ty
        nlen = np.maximum(np.sqrt(ny_v * ny_v + nz_v * nz_v), 1e-6)
        ny_v /= nlen; nz_v /= nlen

        # Right/width vector = cross(T, N)
        bx = ty * nz_v - tz * ny_v
        by = tz * nx_v - tx * nz_v
        bz = tx * ny_v - ty * nx_v
        blen = np.maximum(np.sqrt(bx * bx + by * by + bz * bz), 1e-6)
        bx /= blen; by /= blen; bz /= blen

        # Flip outward normal so n < 0 points outward from chest/shoulder
        out[:, 0] = cx + u * bx - n * nx_v
        out[:, 1] = cy + u * by - n * ny_v
        out[:, 2] = cz + u * bz - n * nz_v
        return out

    def strap_weights(v: np.ndarray) -> dict[str, np.ndarray]:
        wz = 118.0 + v[:, 2] / VOX
        w_up = smoothstep(112.0, 124.0, wz)
        w_lo = smoothstep(95.0, 102.0, wz) * (1.0 - w_up)
        w_pel = 1.0 - w_up - w_lo
        return {
            "Pelvis": w_pel.astype(np.float32),
            "Spine_Lower": w_lo.astype(np.float32),
            "Spine_Upper": w_up.astype(np.float32),
        }

    p = VoxelPart(
        name=f"Shoulder_Strap_{tag}",
        bone="Spine_Upper",
        pivot=(0.5, 0.5, 0.0),
        loc=(0.0, 0.0, 0.0),
        deform_fn=deform_strap,
        weight_fn=strap_weights,
        ao_strength=0.18,
    )
    # Continuous straight webbing strip s = 0..56, width x = -1..+1 (3 voxels), thickness y = 0..1
    for s in range(0, 57):
        # Slightly wider over top of shoulder
        hw = 2 if s >= 30 else 1
        for x in range(-hw, hw + 1):
            is_edge = abs(x) == hw
            col = M["brown_dark"] if is_edge else (M["brown_hi"] if 35 <= s <= 50 else M["brown_mid"])
            # Orange accent stripe on rear shoulder strap (matches back.png & side.png!)
            if s in (53, 54):
                col = M["orange_hi"] if not is_edge else M["orange_dark"]
            p.set(x, 0, s, col)
            p.set(x, 1, s, M["brown_dark"])
        # Twin distinct crisp silver rectangular slider buckles on upper chest (s=32..35 and s=38..41)!
        if s in (32, 35, 38, 41):
            p.box(-2, 2, -1, 0, s, s, M["metal_bright"])
        elif s in (33, 34, 39, 40):
            p.set(-2, -1, s, M["metal_hi"])
            p.set(2, -1, s, M["metal_hi"])
            p.set(-2, 0, s, M["metal_mid"])
            p.set(2, 0, s, M["metal_mid"])
            p.paint_box(-1, 1, 0, 0, s, s, M["brown_mid"])
    return p


def build_chest_rig() -> list[VoxelPart]:
    """
    Front chest hardware, yellow telemetry box, sternum plate, asymmetric radio/sensor pods,
    asymmetric belly buckles, diagonal ribcage straps, and surface-wrapped shoulder straps.
    """
    parts: list[VoxelPart] = []

    # Upper chest hardware (parented strictly to Spine_Upper at z = 118)
    rig = VoxelPart(
        name="Chest_Rig",
        bone="Spine_Upper",
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, 0.0, 0.0),
        ao_strength=0.22,
    )
    # 1) Upper sternum rectangular white/grey armored plate (wz = 132..137 -> lz = 14..19)
    rig.box(-7, 7, -14, -10, 14, 19, M["white_hi"])
    rig.paint_box(-4, 4, -14, -14, 15, 18, M["white_bright"])
    # Recessed thin center rectangle outline (matches torso_front.png!)
    rig.paint_box(-4, 4, -14, -14, 14, 14, M["white_seam"])
    rig.paint_box(-4, 4, -14, -14, 19, 19, M["white_mid"])
    rig.box(-3, 3, -15, -14, 16, 17, M["white_bright"])
    # Dark slate side bracket clamps
    for s in (-1, 1):
        rig.box(s * 5, s * 7, -14, -10, 14, 19, M["metal_dark"])
        rig.paint_box(s * 6, s * 7, -14, -14, 16, 17, M["metal_mid"])
        rig.set(s * 7, -14, 14, M["metal_deep"])

    # 2) Central Yellow Telemetry / Control Box (15 wide x 12 tall: x=-7..7, wz=119..130 -> lz=1..12)
    rig.box(-7, 7, -15, -10, 1, 12, M["yellow_mid"])
    rig.paint_box(-7, 7, -15, -14, 12, 12, M["yellow_bright"])
    rig.paint_box(-7, 7, -15, -14, 1, 1, M["yellow_shd"])
    rig.paint_box(-7, -7, -15, -15, 1, 11, M["yellow_shd"])
    rig.paint_box(7, 7, -15, -15, 1, 11, M["yellow_shd"])
    rig.paint_box(-6, 6, -15, -15, 2, 11, M["yellow_hi"])
    # Subtle inner recessed bezel seam
    rig.paint_box(-5, 5, -15, -15, 3, 10, M["yellow_bright"])
    # Crisp glowing pale-yellow status bar near top (lz = 9..10, x = -2..+2) + amber surround
    rig.box(-3, 3, -15, -15, 9, 10, M["emit_amber"])
    rig.box(-2, 2, -16, -15, 9, 10, M["emit_white"])
    rig.paint_box(-2, 2, -16, -16, 10, 10, M["emit_yellow"])
    rig.set(-3, -15, 9, M["emit_yellow"])
    rig.set(3, -15, 9, M["emit_yellow"])
    # Crisp dark ochre bottom seam line on yellow chest box
    rig.paint_box(-6, 6, -15, -15, 2, 2, M["yellow_shd"])
    # Projecting dark slate rectangular display screen + 2x2 keypad (x = -3..4, lz = 5..7)
    rig.box(-3, 4, -16, -15, 5, 7, M["metal_deep"])
    rig.paint_box(-3, 1, -16, -16, 5, 7, M["metal_dark"])
    # 2x2 micro keypad buttons on right side of display
    rig.set(2, -16, 7, M["metal_mid"])
    rig.set(3, -16, 7, M["metal_hi"])
    rig.set(2, -16, 5, M["metal_mid"])
    rig.set(3, -16, 5, M["metal_mid"])
    # Vertical tan/cream detail tab left of display
    rig.box(-5, -4, -16, -15, 5, 7, M["tan_hi"])
    rig.paint_box(-5, -4, -16, -16, 5, 5, M["tan_dark"])
    # 4 corner micro-bolts + bottom shadow lip
    for sx in (-6, 6):
        for sz in (2, 11):
            rig.set(sx, -15, sz, M["yellow_deep"])
    rig.box(-6, 6, -15, -14, 0, 0, M["yellow_shd"])

    # 3) Char's RIGHT chest pod (-X, viewer's LEFT): slate-grey vertical radio/sensor unit
    rig.box(-13, -9, -15, -10, 1, 12, M["metal_mid"])
    rig.paint_box(-13, -9, -15, -15, 12, 12, M["metal_bright"])
    rig.paint_box(-13, -9, -15, -15, 1, 1, M["metal_dark"])
    rig.paint_box(-12, -10, -15, -15, 2, 11, M["metal_hi"])
    # Top twin dark vent slots & lower recessed sensor toggle
    rig.box(-12, -10, -15, -15, 10, 10, M["metal_deep"])
    rig.set(-11, -15, 8, M["metal_dark"])
    rig.box(-12, -10, -16, -15, 4, 7, M["metal_dark"])
    rig.set(-11, -16, 6, M["metal_deep"])
    rig.set(-11, -16, 4, M["metal_mid"])
    rig.set(-12, -15, 2, M["metal_deep"])
    # Top silver strap clip frame above pod
    rig.box(-12, -9, -13, -10, 13, 15, M["metal_bright"])
    rig.set(-11, -13, 14, M["metal_deep"])

    # 4) Char's LEFT chest pod (+X, viewer's RIGHT): slate-grey pod with glowing yellow T-bar!
    rig.box(9, 13, -15, -10, 1, 12, M["metal_mid"])
    rig.paint_box(9, 13, -15, -15, 12, 12, M["metal_bright"])
    rig.paint_box(9, 13, -15, -15, 1, 1, M["metal_dark"])
    rig.paint_box(10, 12, -15, -15, 2, 11, M["metal_hi"])
    rig.box(10, 12, -15, -15, 10, 10, M["metal_deep"])
    # Vivid yellow T-bar detail
    rig.box(9, 13, -16, -15, 8, 8, M["yellow_bright"])
    rig.box(11, 11, -16, -15, 4, 8, M["yellow_hi"])
    rig.set(11, -16, 6, M["emit_yellow"])
    rig.box(10, 12, -15, -15, 2, 2, M["metal_deep"])
    # Top silver strap clip frame above pod
    rig.box(9, 12, -13, -10, 13, 15, M["metal_bright"])
    rig.set(11, -13, 14, M["metal_deep"])

    parts.append(rig)

    # Diagonal lower-side brown ribcage straps (smoothly warped, symmetric!)
    for s in (-1, 1):
        tag = "R" if s < 0 else "L"
        side_knots = [
            (0.0, s * 11.5, -11.8, 120.0),
            (6.0, s * 15.5,  -8.0, 116.0),
            (12.0, s * 16.4,  -1.0, 113.0),
            (18.0, s * 15.8,   6.0, 114.0),
            (23.0, s * 14.0,  10.5, 116.0),
        ]
        def make_side_deform(knots):
            ks = np.array([k[0] for k in knots], float)
            kx = np.array([k[1] for k in knots], float)
            ky = np.array([k[2] for k in knots], float)
            kz = np.array([k[3] - 118.0 for k in knots], float)
            def fn(v: np.ndarray) -> np.ndarray:
                out = np.empty_like(v)
                t = v[:, 0] / VOX
                cx = np.interp(t, ks, kx) * VOX
                cy = np.interp(t, ks, ky) * VOX
                cz = np.interp(t, ks, kz) * VOX
                # radial outward vector in XY
                r = np.maximum(np.hypot(cx, cy), 1e-6)
                rx, ry = cx / r, cy / r
                out[:, 0] = cx + v[:, 1] * rx
                out[:, 1] = cy + v[:, 1] * ry
                out[:, 2] = cz + v[:, 2]
                return out
            return fn
        ss = VoxelPart(
            name=f"Side_Strap_{tag}",
            bone="Spine_Upper",
            pivot=(0.0, 0.5, 0.5),
            deform_fn=make_side_deform(side_knots),
            ao_strength=0.18,
        )
        for i in range(0, 23):
            ss.box(i, i, 0, 1, -1, 1, M["brown_mid"])
            ss.paint_box(i, i, 0, 0, -1, -1, M["brown_dark"])
            if i in (2, 3, 4):
                # Small silver keeper buckle on front-side ribcage
                ss.box(i, i, 0, 1, -1, 1, M["metal_hi"] if i != 3 else M["brown_dark"])
                if i == 3:
                    ss.set(i, 1, -1, M["metal_mid"])
                    ss.set(i, 1, 1, M["metal_mid"])
        parts.append(ss)

    # Asymmetric front belly buckles (Spine_Lower head at z = 96; wz = 107..113 -> lz = 11..17)
    bk = VoxelPart(
        name="Belly_Buckles",
        bone="Spine_Lower",
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, 0.0, 0.0),
        ao_strength=0.20,
    )
    # Char's RIGHT (-X): crisp light-grey square buckle with dark slots & side tab
    bk.box(-13, -9, -12, -10, 11, 16, M["white_bright"])
    bk.paint_box(-13, -9, -12, -12, 11, 11, M["white_shd"])
    bk.box(-12, -10, -12, -12, 14, 15, M["metal_deep"])
    bk.box(-12, -10, -12, -12, 12, 12, M["metal_dark"])
    bk.box(-8, -7, -11, -10, 13, 14, M["white_hi"])
    # Char's LEFT (+X): dark grey buckle with bright yellow top stripe
    bk.box(9, 13, -12, -10, 11, 16, M["metal_dark"])
    bk.box(9, 13, -12, -10, 16, 17, M["yellow_bright"])
    bk.paint_box(9, 13, -12, -12, 11, 11, M["metal_deep"])
    bk.box(10, 12, -12, -12, 12, 14, M["metal_deep"])
    bk.set(11, -12, 13, M["metal_mid"])
    parts.append(bk)

    # Surface-wrapped shoulder straps
    parts.append(_build_shoulder_strap(-1))
    parts.append(_build_shoulder_strap(+1))
    return parts


def build_backpack() -> VoxelPart:
    """
    High-precision industrial backpack (parented to Spine_Upper at z = 118).
    Covers wz = 105..151 (lz = -13..+33), y = +9..+24.
    Uses 45-deg wedges on carry handle corners, manifold pipe elbows, & battery cell chamfers!
    """
    bp = VoxelPart(
        name="Backpack",
        bone="Spine_Upper",
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, 0.0, 0.0),
        ao_strength=0.22,
    )
    # 1) Structural chassis flush against back (y = 9..17, x = -14..14, lz = -10..+26)
    bp.box(-14, 14, 9, 16, -9, 25, M["metal_dark"])
    bp.box(-13, 13, 15, 18, -8, 24, M["suit_black"])
    # Clean light-grey & cream industrial side casing panels (matches side.png!)
    for s in (-1, 1):
        bp.box(s * 14, s * 15, 11, 18, -5, 25, M["metal_mid"])
        bp.box(s * 14, s * 15, 12, 19, 16, 26, M["white_hi"])
        bp.paint_box(s * 15, s * 15, 13, 18, 20, 25, M["white_bright"])
        bp.box(s * 15, s * 15, 13, 18, 12, 15, M["white_mid"])
        bp.paint_box(s * 15, s * 15, 11, 12, -4, 12, M["metal_dark"])
        # Side mounting latch blocks connecting pack to torso
        bp.box(s * 13, s * 15, 6, 11, 17, 22, M["metal_dark"])

    # 2) Upper warm-cream rectangular yoke frame (x=-15..15, lz=19..27, y=12..21)
    bp.box(-15, 15, 12, 20, 19, 27, M["white_hi"])
    bp.paint_box(-15, 15, 17, 20, 25, 27, M["white_bright"])
    # Recessed yellow header strip peeking under top handle
    bp.box(-7, 7, 15, 20, 26, 27, M["yellow_mid"])
    bp.paint_box(-6, 6, 17, 20, 27, 27, M["yellow_bright"])
    # Crisp dark vent corner cutouts on upper yoke
    for s in (-1, 1):
        bp.box(s * 10, s * 13, 20, 21, 25, 25, M["metal_deep"])
        bp.set(s * 12, 21, 24, M["metal_dark"])
        bp.set(s * 12, 21, 22, M["metal_dark"])
        bp.set(s * 9, 21, 24, M["metal_deep"])

    # 3) Top arched black/charcoal carry handle (lz = 27..33, y = 15..18, 45-deg outer corners!)
    bp.box(-7, -6, 15, 18, 27, 31, M["suit_black"])
    bp.box(6, 7, 15, 18, 27, 31, M["suit_black"])
    bp.box(-5, 5, 15, 18, 31, 33, M["metal_deep"])
    bp.paint_box(-5, 5, 16, 17, 33, 33, M["metal_dark"])
    for y in range(15, 19):
        bp.set(-6, y, 32, M["metal_deep"], W_Y_NX_PZ)
        bp.set(6, y, 32, M["metal_deep"], W_Y_PX_PZ)
        bp.set(-7, y, 31, M["suit_black"], W_Y_NX_PZ)
        bp.set(7, y, 31, M["suit_black"], W_Y_PX_PZ)
    # Hollow cutout beneath handle
    bp.clear_box(-5, 5, 14, 20, 28, 30)

    # 4) Upper-center white hinged pack module (x=-8..8, lz=7..23, y=17..24)
    bp.box(-8, 8, 17, 23, 7, 23, M["white_hi"])
    bp.box(-7, 7, 23, 24, 8, 22, M["white_bright"])
    # Top silver hinge lip & bottom shadow lip
    bp.box(-8, 8, 19, 24, 23, 24, M["metal_hi"])
    bp.paint_box(-8, 8, 24, 24, 24, 24, M["metal_bright"])
    bp.paint_box(-8, 8, 20, 24, 7, 7, M["white_shd"])
    # Recessed horizontal center panel & handle bar (matches torso_back.png!)
    bp.box(-4, 4, 24, 24, 15, 18, M["white_mid"])
    bp.paint_box(-3, 3, 24, 24, 16, 17, M["white_bright"])
    bp.paint_box(-4, 4, 24, 24, 14, 14, M["white_seam"])
    bp.paint_box(-5, 5, 24, 24, 19, 19, M["white_seam"])
    # Twin vertical slate-grey latch rails along left/right of hinged pack
    for s in (-1, 1):
        bp.box(s * 6, s * 7, 22, 24, 8, 22, M["metal_dark"])
        bp.box(s * 6, s * 7, 24, 24, 14, 18, M["metal_hi"])
        bp.set(s * 5, 24, 21, M["metal_deep"])
        bp.set(s * 6, 24, 9, M["metal_deep"])

    # 5) Lower-center glowing amber power core (x=-7..7, lz=-4..6, y=17..22)
    bp.box(-8, 8, 17, 21, -5, 6, M["metal_dark"])
    bp.box(-6, 6, 18, 22, -4, 6, M["yellow_mid"])
    bp.paint_box(-5, 5, 22, 22, -3, 5, M["emit_amber"])
    bp.paint_box(-5, 5, 22, 22, 5, 5, M["yellow_bright"])
    # Two razor-sharp glowing horizontal cream-white energy bars!
    bp.box(-4, 4, 22, 22, 3, 4, M["emit_white"])
    bp.box(-4, 4, 22, 22, -1, 0, M["emit_white"])
    for s in (-1, 1):
        bp.set(s * 5, 22, 3, M["emit_yellow"])
        bp.set(s * 5, 22, 4, M["emit_yellow"])
        bp.set(s * 5, 22, -1, M["emit_yellow"])
        bp.set(s * 5, 22, 0, M["emit_yellow"])
        # Dark horizontal separator fin between the two glowing bars
        bp.paint_box(-4, 4, 22, 22, 1, 1, M["yellow_mid"])
        # Vertical metallic brackets flanking power core
        bp.box(s * 7, s * 8, 18, 22, -5, 6, M["metal_mid"])
        bp.paint_box(s * 8, s * 8, 22, 22, -4, -4, M["metal_deep"])
        bp.paint_box(s * 8, s * 8, 22, 22, 5, 5, M["metal_deep"])
    # Subtle rear-edge amber glow strip peeking in side view
    for s in (-1, 1):
        bp.box(s * 6, s * 6, 22, 22, 0, 3, M["emit_yellow"])

    # 6) Twin side vertical glowing battery/coolant cells (|x|=10..15, lz=-4..10, y=16..22)
    for s in (-1, 1):
        # Upper vertical clamp/vent block above cell (lz = 13..19)
        bp.box(s * 10, s * 14, 16, 21, 13, 19, M["metal_dark"])
        bp.box(s * 11, s * 13, 21, 21, 15, 17, M["metal_mid"])
        bp.set(s * 12, 21, 16, M["suit_black"])
        bp.box(s * 15, s * 15, 17, 19, 15, 17, M["metal_deep"])
        bp.set(s * 15, 18, 16, M["suit_black"])
        # Thin white connecting pipe from clamp down to cell
        bp.box(s * 12, s * 13, 18, 20, 10, 13, M["white_bright"])
        # Chamfered octagonal-edge vertical battery cell casing (45-deg vertical corners!)
        x0, x1 = (10, 15) if s > 0 else (-15, -10)
        bp.chamfer_box_z(x0, x1, 16, 22, -4, 10, M["metal_mid"], bevel=1)
        bp.paint_box(x0, x1, 16, 22, 10, 10, M["metal_bright"])
        bp.paint_box(x0, x1, 16, 22, -4, -4, M["metal_dark"])
        # Glowing vertical window (back face y=22 AND outer side face x=s*15!)
        bp.box(s * 12, s * 13, 22, 22, -1, 6, M["emit_yellow"])
        bp.box(s * 12, s * 13, 22, 22, 0, 5, M["emit_white"])
        bp.box(s * 15, s * 15, 18, 20, -1, 6, M["emit_yellow"])
        bp.box(s * 15, s * 15, 19, 19, 0, 5, M["emit_white"])
        # Brass/amber connector ring at bottom of cell
        bp.box(s * 11, s * 14, 17, 20, -6, -5, M["yellow_shd"])

    # 7) Bottom U-shaped white/silver manifold pipe with exact 45-deg corner elbows!
    bp.box(-12, 12, 19, 21, -10, -9, M["white_bright"])
    bp.paint_box(-12, 12, 21, 21, -10, -10, M["white_shd"])
    for s in (-1, 1):
        bp.box(s * 12, s * 13, 19, 21, -9, -6, M["white_bright"])
        for y in range(19, 22):
            bp.set(s * 13, y, -10, M["white_shd"], W_Y_PX_NZ if s > 0 else W_Y_NX_NZ)
        # Vertical twin support struts tying U-pipe to power core
        bp.box(s * 6, s * 7, 18, 21, -11, -5, M["white_hi"])
        bp.paint_box(s * 6, s * 7, 21, 21, -11, -11, M["metal_dark"])

    # 8) Lower hanging black flexible hose loop (clearly seen in side.png, crisp stepped arc!)
    for s in (-1, 1):
        hx = s * 14
        hose_pts = [
            (hx, 18, -5), (hx, 21, -5), (hx, 22, -6), (hx, 23, -7),
            (hx, 24, -9), (hx, 24, -12), (hx, 23, -13), (hx, 21, -14),
            (hx, 18, -14), (hx, 17, -13), (hx, 16, -11), (hx, 16, -8),
        ]
        for i in range(len(hose_pts) - 1):
            bp.line3d(hose_pts[i], hose_pts[i + 1], M["suit_black"], radius=0.0)
        # Ensure strict 6-connected corner smoothness (1-voxel thick crisp hose!)
        for i in range(len(hose_pts) - 1):
            a, b = hose_pts[i], hose_pts[i + 1]
            if a[1] != b[1] and a[2] != b[2]:
                bp.set(hx, b[1], a[2], M["metal_deep"])

    return bp
