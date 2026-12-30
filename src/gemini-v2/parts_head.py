"""
Head, Helmet, Visor, Rotated Octagonal Respirator Filters, Earcups & Collar.
Single fixed voxel size VOX = 0.010 m.
All head parts sit in world-aligned local coords relative to Head bone (0, 0, 155)
or Spine_Upper (0, 0, 118) for the high collar / neck transition.
"""

from __future__ import annotations

import math
import numpy as np
from vox_engine import (
    CUBE, M, VOX, VoxelPart,
    W_X_NY_NZ, W_X_NY_PZ, W_X_PY_NZ, W_X_PY_PZ,
    W_Y_NX_NZ, W_Y_NX_PZ, W_Y_PX_NZ, W_Y_PX_PZ,
    W_Z_NX_NY, W_Z_NX_PY, W_Z_PX_NY, W_Z_PX_PY,
    smoothstep,
)


def _build_respirator_filter(side: int) -> VoxelPart:
    """
    Independent octagonal respirator filter canister (45-deg corner wedges!)
    Authored facing straight -Y in its own exact local voxel frame, then rotated
    outward by ±30 deg around Z and slightly downward so there is ZERO aliasing!
    side = -1 for RIGHT (-X), +1 for LEFT (+X).
    """
    tag = "R" if side < 0 else "L"
    # Placed at cheek flank beside central snout (Head bone head is at z=155)
    # World z ~ 150 -> local to Head bone z = -5
    p = VoxelPart(
        name=f"Resp_Filter_{tag}",
        bone="Head",
        pivot=(0.5, 0.5, 0.5),
        loc=(side * 8.6 * VOX, -11.0 * VOX, -5.0 * VOX),
        rot_deg=(-6.0, side * 4.0, side * 34.0),  # angled naturally outward-forward & slightly down
        ao_strength=0.22,
    )
    # 1) Rear connector neck attaching cleanly into respirator cheek socket (y = +2..+4)
    p.chamfer_box_y(-2, 2, 2, 4, -2, 2, M["resp_dark"], bevel=1)
    p.paint_box(-2, 2, 2, 2, -2, 2, M["resp_mid"])

    # 2) Crisp 9x9 octagonal drum shell (x=-4..4, z=-4..4, y=-2..+1) with exact 2-voxel 45-deg corners!
    p.chamfer_box_y(-4, 4, -1, 1, -4, 4, M["white_mid"], bevel=2)
    # Subtle top/bottom tone gradation on outer rim
    p.paint_box(-4, 4, -1, 1, 2, 4, M["white_bright"])
    p.paint_box(-4, 4, -1, 1, -1, 1, M["white_hi"])
    p.paint_box(-4, 4, -1, 1, -4, -3, M["white_shd"])
    # Back bevel rim ring
    p.paint_box(-4, 4, 1, 1, -4, 4, M["white_shd"])
    # Outer white front bezel (y = -2), leaving recessed 7x7 octagonal face inside
    p.chamfer_box_y(-4, 4, -2, -2, -4, 4, M["white_hi"], bevel=2)
    p.paint_box(-4, 4, -2, -2, 3, 4, M["white_bright"])
    p.paint_box(-4, 4, -2, -2, -4, -3, M["white_shd"])

    # 3) Recessed inner dark octagonal filter grille (x=-3..3, z=-3..3, y=-1; clear y=-2 inside)
    for x in range(-3, 4):
        for z in range(-3, 4):
            if abs(x) + abs(z) <= 4:
                p.clear(x, -2, z)
                # Outer inner ring of recessed face = dark gasket frame
                if abs(x) == 3 or abs(z) == 3 or abs(x) + abs(z) == 4:
                    p.set(x, -1, z, M["resp_dark"])
                else:
                    # Gritty dark industrial radial perforated grille (matches head_front!)
                    is_hole = (
                        (x == 0 and z == 0)
                        or (abs(x) == 2 and z == 0)
                        or (x == 0 and abs(z) == 2)
                        or (abs(x) == 1 and abs(z) == 1)
                        or (abs(x) == 2 and abs(z) == 1)
                        or (abs(x) == 1 and abs(z) == 2)
                    )
                    if is_hole:
                        p.set(x, -1, z, M["suit_black"])
                    elif (abs(x) == 1 and z == 0) or (x == 0 and abs(z) == 1):
                        p.set(x, -1, z, M["resp_hi"])
                    else:
                        p.set(x, -1, z, M["resp_mid"])
    # Chamfer inner bezel corners at y=-2 for crisp octagonal inner lip
    p.set(-3, -2, 2, M["white_mid"])
    p.set(3, -2, 2, M["white_mid"])
    p.set(-2, -2, 3, M["white_hi"])
    p.set(2, -2, 3, M["white_hi"])
    p.set(-3, -2, -2, M["white_shd"])
    p.set(3, -2, -2, M["white_shd"])
    p.set(-2, -2, -3, M["white_shd"])
    p.set(2, -2, -3, M["white_shd"])
    return p


def _build_earcup(side: int) -> VoxelPart:
    tag = "R" if side < 0 else "L"
    p = VoxelPart(
        name=f"Helmet_Earcup_{tag}",
        bone="Head",
        pivot=(0.5, 0.5, 0.5),
        loc=(side * 11.5 * VOX, 1.5 * VOX, 4.5 * VOX),  # world z ~ 159.5
        rot_deg=(0.0, 0.0, 0.0),
        ao_strength=0.22,
    )
    # Dark inner mounting stem
    p.box(-side * 1, 0, -2, 2, -2, 2, M["suit_black"])
    # Crisp 7x7 octagonal tan headset housing (45-deg corners!)
    p.chamfer_box_x(0, side * 1, -3, 3, -3, 3, M["tan_mid"], bevel=2)
    p.paint_box(side * 1, side * 1, -3, 3, 2, 3, M["tan_hi"])
    p.paint_box(side * 1, side * 1, -3, 3, -3, -2, M["tan_dark"])
    # Recessed dark brown-grey outer earpad cup
    for y in range(-2, 3):
        for z in range(-2, 3):
            if abs(y) + abs(z) <= 3:
                if abs(y) == 2 or abs(z) == 2:
                    p.set(side * 1, y, z, M["brown_dark"])
                else:
                    p.set(side * 1, y, z, M["brown_mid"] if z >= 0 else M["brown_dark"])
    p.set(side * 1, 0, 0, M["brown_hi"])
    return p


def build_head_parts() -> list[VoxelPart]:
    """
    Returns [Neck_Collar, Head_Helmet, Resp_Filter_R, Resp_Filter_L, Helmet_Earcup_R, Helmet_Earcup_L].
    Head bone head is at world (0, 0, 155).
    """
    parts: list[VoxelPart] = []

    # ------------------------------------------------------------------
    # 1. NECK & HIGH ARMORED COLLAR (world z = 143..156, Head-relative z = -12..+1)
    #    Uses smooth Neck/Head/Spine_Upper skin weights on inner neck!
    # ------------------------------------------------------------------
    def neck_weights(v: np.ndarray) -> dict[str, np.ndarray]:
        # v[:, 2] is local to Spine_Upper (z=118), so collar sits at z = 0.25..0.38 m
        z = v[:, 2] / VOX  # relative to 118 -> world z = 118 + z
        wz = 118.0 + z
        w_head = smoothstep(150.0, 156.0, wz)
        w_spine = 1.0 - w_head
        # High collar armor stays mostly locked to Spine_Upper (outer radius > 7.5)
        r = np.hypot(v[:, 0] / VOX, (v[:, 1] / VOX) - 1.0)
        is_collar = r > 7.2
        w_head = np.where(is_collar, w_head * 0.12, w_head)
        w_spine = 1.0 - w_head
        return {"Spine_Upper": w_spine.astype(np.float32), "Head": w_head.astype(np.float32)}

    collar = VoxelPart(
        name="Neck_Collar",
        bone="Spine_Upper",
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, 0.0, 0.0),
        weight_fn=neck_weights,
        ao_strength=0.26,
    )
    # Inner dark balaclava neck cylinder (world z = 142..156 -> local z = 24..38)
    for lz in range(24, 39):
        wz = 118 + lz
        t = (wz - 142) / 14.0
        rx = 6.8 + 0.5 * t
        ry = 6.8 + 0.4 * t
        collar.ellipse_z(lz, 0.0, 0.8, rx, ry, M["suit_deep"] if lz % 3 != 0 else M["suit_dark"], power=2.4)
    # Dark throat seal block visible inside front V-notch of collar (world z = 144..148)
    collar.box(-4, 4, -8, -5, 26, 29, M["suit_black"])
    collar.box(-3, 3, -9, -6, 26, 28, M["suit_deep"])

    # High ribbed warm-cream armored collar (horseshoe opening in front V-notch!)
    for wz in range(144, 156):
        lz = wz - 118
        t = (wz - 144) / 11.0
        rx_out = 12.6 - 0.8 * t
        ry_out = 11.4 - 0.5 * t
        rx_in = 7.4
        ry_in = 7.0
        for x in range(-13, 14):
            for y in range(-9, 14):
                d_out = (abs(x) / rx_out) ** 2.6 + (abs(y - 1.6) / ry_out) ** 2.6
                d_in = (abs(x) / rx_in) ** 2.4 + (abs(y - 1.2) / ry_in) ** 2.4
                if d_out <= 1.0 and d_in >= 0.72:
                    # Front V-notch opening below respirator
                    front_cut = -2.2 + t * 5.8
                    if y < front_cut and abs(x) < 4.5 + t * 4.0:
                        continue
                    # Back collar peaks cleanly at wz=155, slopes down toward front-sides
                    if wz >= 153 and y < 2 and abs(x) < 10:
                        continue
                    if wz >= 154 and y < 4:
                        continue
                    # Crisp vertical ribbed padding matching head_back & torso_iso
                    if wz >= 154 or (wz == 153 and y >= 3):
                        col = M["white_bright"]
                    elif wz == 144:
                        col = M["white_shd"]
                    elif abs(x) in (3, 7, 10) or y in (1, 6):
                        col = M["white_mid"]
                    elif abs(x) in (1, 5, 9) and y < 0:
                        col = M["white_hi"]
                    else:
                        col = M["white_bright"] if (wz >= 150 and y >= 4) else M["white_hi"]
                    collar.set(x, y, lz, col)
    # Clean central raised back-collar rectangular plate (matches head_back.png!)
    collar.box(-6, 6, 11, 12, 146 - 118, 155 - 118, M["white_hi"])
    collar.paint_box(-5, 5, 12, 12, 149 - 118, 154 - 118, M["white_bright"])
    collar.paint_box(-6, 6, 12, 12, 146 - 118, 147 - 118, M["white_shd"])
    parts.append(collar)

    # ------------------------------------------------------------------
    # 2. HEAD & HELMET (local z = 0 corresponds to world z = 155; top = z +24 -> world 179)
    # ------------------------------------------------------------------
    h = VoxelPart(
        name="Head_Helmet",
        bone="Head",
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, 0.0, 0.0),
        ao_strength=0.22,
    )

    # Inner dark cranium & balaclava (lz = -5..+15 -> world 150..170)
    for lz in range(-5, 16):
        if lz <= 0:
            rx, ry, cy = 8.4, 8.6, 0.8
        elif lz <= 3:
            rx, ry, cy = 10.2, 10.4, 1.0
        else:
            rx, ry, cy = 11.2, 11.8, 1.2
        col = M["suit_deep"] if lz % 3 != 0 else M["suit_dark"]
        h.ellipse_z(lz, 0.0, cy, rx, ry, col, power=2.5)

    # Stepped dark occiput / rear helmet neck pad (world 156..164 -> lz = 1..9)
    h.box(-7, 7, 10, 12, 2, 7, M["suit_dark"])
    h.box(-5, 5, 11, 13, 3, 6, M["suit_mid"])
    h.box(-9, 9, 10, 12, 6, 9, M["suit_deep"])
    h.box(-4, 4, 9, 10, 0, 2, M["brown_deep"])
    h.box(-8, 8, 9, 11, 4, 5, M["suit_seam"])

    # Warm muted terracotta cheek liner visible in side view behind visor/respirator
    for s in (-1, 1):
        h.box(s * 8, s * 10, -8, -3, -3, 3, M["cheek_mid"])
        h.paint_box(s * 10, s * 10, -8, -6, -3, 0, M["cheek_dark"])
        # Vertical dark goggle strap down side of cheek
        h.box(s * 10, s * 10, -3, -1, -2, 6, M["resp_dark"])
        h.box(s * 10, s * 10, -1, 1, -2, 6, M["suit_black"])
        # Dark respirator jaw strap extending from snout back toward earcup
        h.box(s * 9, s * 10, -6, 1, -5, -2, M["resp_mid"])
        h.paint_box(s * 10, s * 10, -4, -4, -5, -2, M["resp_dark"])

    # Helmet dome (world z = 165..178 -> lz = 10..23; crisp voxel stepping matching head_front/side!)
    dome_profile = {
        23: ( 8.4, 10.0, 1.0),
        22: ( 9.8, 11.8, 1.1),
        21: (10.8, 13.0, 1.2),
        20: (11.6, 14.0, 1.2),
        19: (12.2, 14.8, 1.2),
        18: (12.7, 15.4, 1.2),
        17: (13.2, 16.0, 1.1),
        16: (13.6, 16.5, 1.0),
        15: (14.0, 16.8, 0.9),
        14: (14.2, 17.0, 0.8),
        13: (14.2, 17.0, 0.9),
        12: (14.0, 16.8, 1.1),
        11: (13.6, 16.5, 1.3),
        10: (13.0, 16.0, 1.6),
    }
    for lz, (rx, ry, cy) in dome_profile.items():
        for x in range(-15, 16):
            for y in range(-17, 19):
                dx = abs(x) / rx
                dy = abs(y - cy) / ry
                # Higher squircle exponent (4.0) yields bold, clean industrial voxel tiers without noisy 1x1 stipple!
                if dx ** 4.0 + dy ** 4.0 <= 1.0:
                    # Keep visor opening clear on lower front (lz <= 11, y < -10)
                    if lz <= 11 and y < -11:
                        continue
                    if lz >= 21:
                        col = M["white_bright"]
                    elif lz >= 17:
                        col = M["white_bright"] if (abs(x) <= 7 and y <= 6) else M["white_hi"]
                    elif lz <= 11:
                        col = M["white_shd"]
                    else:
                        col = M["white_hi"] if (lz >= 13 and abs(x) <= 11) else M["white_mid"]
                    h.set(x, y, lz, col)

    # Crisp horizontal subtle panel rib lines on helmet dome (matches head_front & torso_iso)
    h.paint_box(-10, 10, -14, 15, 19, 19, M["white_mid"])
    # Vertical rear helmet stepped skirt & centered modular rear plate (matches head_back.png!)
    h.box(-11, 11, 14, 17, 9, 13, M["white_mid"])
    h.box(-12, 12, 12, 15, 9, 12, M["white_shd"])
    h.box(-4, 4, 16, 18, 9, 15, M["white_hi"])
    h.paint_box(-3, 3, 18, 18, 11, 14, M["white_bright"])
    h.set(-3, 18, 10, M["white_seam"])
    h.set(3, 18, 10, M["white_seam"])
    h.paint_box(-4, 4, 18, 18, 15, 15, M["white_seam"])

    # Raised white side helmet ear-guard shells & accessory rails (lz = 8..16)
    for s in (-1, 1):
        h.box(s * 13, s * 14, -7, 6, 10, 14, M["white_hi"])
        h.box(s * 13, s * 14, -4, 5, 14, 15, M["white_bright"])
        h.box(s * 12, s * 14, 6, 13, 9, 13, M["white_mid"])
        # Lower temple step-down framing earcup
        h.box(s * 12, s * 14, -1, 5, 9, 10, M["white_shd"])
        # Crisp dark horizontal rail slot on side plate (visible in head_side & torso_iso!)
        h.box(s * 14, s * 14, -3, 3, 12, 12, M["metal_deep"])
        # Small dark upper side mounting clip block (head_side & torso_iso!)
        h.box(s * 12, s * 13, -1, 4, 16, 17, M["metal_deep"])
        h.paint_box(s * 13, s * 13, 0, 3, 17, 17, M["metal_dark"])
        # Thin front-side white visor temple shield
        h.box(s * 13, s * 14, -12, -7, 11, 14, M["white_hi"])
        # 45-deg lower rear corner bevel on helmet skirt
        h.set(s * 14, 13, 9, M["white_shd"], W_X_PY_NZ)

    # Central yellow dorsal stripe running from front brow over top (lz=24 -> world 179!) down back
    h.box(-2, 2, -8, 9, 24, 24, M["yellow_bright"])
    h.box(-2, 2, -10, -9, 23, 23, M["yellow_hi"])
    h.box(-2, 2, -12, -11, 22, 22, M["yellow_hi"])
    h.box(-2, 2, -13, -13, 20, 21, M["yellow_mid"])
    h.box(-2, 2, -14, -14, 18, 19, M["yellow_mid"])
    # Back continuation of yellow stripe
    h.box(-2, 2, 10, 12, 23, 23, M["yellow_hi"])
    h.box(-2, 2, 13, 14, 21, 22, M["yellow_mid"])
    h.box(-2, 2, 15, 16, 19, 20, M["yellow_mid"])
    h.box(-2, 2, 16, 17, 16, 18, M["yellow_mid"])
    # Subtle bevel along front/back tip of yellow stripe crest using 45-deg wedge
    for x in range(-2, 3):
        h.set(x, -9, 24, M["yellow_bright"], W_X_NY_PZ)
        h.set(x, 10, 24, M["yellow_hi"], W_X_PY_PZ)

    # Front helmet brim projecting crisply over visor (lz = 11..15)
    h.box(-12, 12, -15, -11, 11, 12, M["white_hi"])
    h.paint_box(-12, 12, -15, -14, 11, 11, M["white_shd"])
    h.box(-11, 11, -16, -12, 12, 15, M["white_hi"])
    h.box(-9, 9, -16, -14, 15, 16, M["white_bright"])
    # Brow strap: outer dark charcoal clamps + bright yellow inner blocks flanking headlamp
    for s in (-1, 1):
        h.box(s * 8, s * 11, -16, -14, 13, 15, M["metal_deep"])
        h.paint_box(s * 8, s * 11, -16, -16, 15, 15, M["metal_dark"])
        h.box(s * 5, s * 7, -16, -14, 13, 15, M["yellow_hi"])
        h.paint_box(s * 5, s * 7, -16, -16, 15, 15, M["yellow_bright"])
        # Yellow strip peeking slightly underneath headlamp center
    h.box(-3, 3, -15, -14, 11, 11, M["yellow_mid"])

    # Front Headlamp (9 wide x 6 tall: x=-4..4, lz=12..17, y=-18..-13)
    h.chamfer_box_y(-4, 4, -18, -13, 12, 17, M["metal_dark"], bevel=1)
    h.paint_box(-4, 4, -18, -17, 17, 17, M["metal_deep"])
    h.paint_box(-4, 4, -18, -17, 12, 12, M["metal_deep"])
    h.paint_box(-4, -4, -18, -18, 13, 16, M["metal_mid"])
    h.paint_box(4, 4, -18, -18, 13, 16, M["metal_mid"])
    # Bright glowing cream-white rectangular lens (7 wide x 4 tall)
    h.box(-3, 3, -18, -18, 13, 16, M["emit_white"])
    h.paint_box(-3, 3, -18, -18, 13, 13, M["emit_yellow"])
    # Subtle warm top reflection rim on bezel
    h.paint_box(-3, 3, -18, -17, 17, 17, M["metal_mid"])

    # Comms Pod & Antenna (character's RIGHT side ONLY -> -X, x = -17..-15)
    h.box(-17, -15, -3, 3, 10, 16, M["white_mid"])
    h.paint_box(-17, -17, -3, 3, 16, 16, M["white_bright"])
    h.paint_box(-17, -17, -3, 3, 10, 10, M["white_shd"])
    # Front face of pod: dark grey mic/sensor square + vivid cherry-red LED!
    h.box(-17, -15, -3, -3, 14, 15, M["metal_deep"])
    h.box(-17, -15, -3, -3, 11, 12, M["red_led"])
    # Side panel seam detail on pod
    h.box(-17, -17, -1, 1, 12, 14, M["white_hi"])
    # Vertical dark antenna stalk rising to lz=24 (world 179!) with silver tip
    h.box(-16, -15, 0, 1, 17, 22, M["metal_deep"])
    h.box(-16, -15, 0, 1, 23, 24, M["metal_hi"])

    # Goggle Frame & Wrap-Around Golden-Amber Visor (lz = 1..10 -> world 156..165)
    h.box(-11, 11, -13, -6, 1, 10, M["suit_black"])
    # Sleek rounded outer corners of goggle frame using 45-deg wedges
    for s in (-1, 1):
        h.set(s * 11, -13, 10, M["suit_black"], W_Y_PX_PZ if s > 0 else W_Y_NX_PZ)
        h.set(s * 11, -13, 1, M["suit_black"], W_Y_PX_NZ if s > 0 else W_Y_NX_NZ)
        # Side temple vertical frame behind wrap-around visor
        h.box(s * 11, s * 11, -6, -4, 2, 10, M["suit_black"])
        h.box(s * 10, s * 11, -12, -7, 10, 10, M["suit_black"])
        h.box(s * 10, s * 11, -12, -7, 1, 1, M["suit_black"])
    # Top overhanging dark brow bar
    h.box(-10, 10, -14, -12, 10, 10, M["suit_black"])
    # Continuous glossy golden-amber visor lens across front (x=-9..+9, y=-13, lz=2..9)
    for x in range(-9, 10):
        for lz in range(2, 10):
            # Subtle stepped bottom notch around central nose bridge (matches head_front!)
            if lz == 2 and abs(x) >= 8:
                h.set(x, -13, lz, M["resp_mid"])
                continue
            if lz == 2 and abs(x) <= 3:
                continue
            # Stylized specular highlight reflection band matching head_front.png
            if x in (-8, -7, -6) and lz >= 3:
                col = M["visor_spec"] if (x == -7 or lz >= 6) else M["visor_hi"]
            elif x <= 1:
                col = M["visor_hi"] if lz <= 5 else M["visor_mid"]
            elif x <= 6:
                col = M["visor_dark"]
            else:
                col = M["visor_mid"] if lz >= 5 else M["visor_hi"]
            if lz == 9 and x not in (-8, -7, -6):
                col = M["visor_dark"]
            h.set(x, -13, lz, col)
    # Seamless amber visor wrap onto both sides (x = ±10..±11, y = -12..-7, lz = 3..9)
    for s in (-1, 1):
        for y in range(-12, -6):
            for lz in range(3, 10):
                col = M["visor_hi"] if y <= -10 else M["visor_mid"]
                if lz == 9 or lz == 3:
                    col = M["visor_dark"]
                h.set(s * 10, y, lz, col)
        # 45-deg beveled wrap-around corner on outer front edge (x=±11, y=-12)
        for lz in range(3, 9):
            h.set(s * 11, -12, lz, M["visor_dark"], W_Z_PX_NY if s > 0 else W_Z_NX_NY)
            h.box(s * 11, s * 11, -11, -7, lz, lz, M["visor_mid"] if lz <= 7 else M["visor_dark"])

    # Central Respirator Mask Snout & Octagonal Exhale Valve (world z = 146..158 -> lz = -9..+3)
    # Main dark mask body under visor
    h.box(-5, 5, -13, -7, -8, 1, M["resp_dark"])
    h.box(-6, 6, -11, -6, -7, 0, M["resp_dark"])
    # 45-deg sloped nose bridge rising cleanly between visor lenses (x=-3..3, lz=0..3)
    h.box(-3, 3, -15, -12, -1, 1, M["resp_mid"])
    h.box(-2, 2, -15, -12, 2, 3, M["resp_mid"])
    h.paint_box(-1, 1, -15, -15, 1, 2, M["resp_hi"])
    for x in range(-2, 3):
        h.set(x, -15, 3, M["resp_hi"], W_X_NY_PZ)
        h.set(x, -14, 3, M["resp_mid"])
    for s in (-1, 1):
        h.set(s * 3, -15, 1, M["resp_mid"], W_Y_PX_PZ if s > 0 else W_Y_NX_PZ)
        h.set(s * 4, -14, -1, M["resp_mid"], W_Y_PX_PZ if s > 0 else W_Y_NX_PZ)
        h.set(s * 4, -14, -2, M["resp_dark"])
    # Projecting muzzle housing (lz = -8..-2, y = -16..-13)
    h.chamfer_box_y(-4, 4, -16, -13, -8, -1, M["resp_mid"], bevel=1)
    h.paint_box(-4, 4, -15, -13, -8, -7, M["resp_dark"])
    # Front octagonal exhale valve housing (5x5 at y = -17, lz = -7..-3)
    h.chamfer_box_y(-2, 2, -17, -16, -7, -3, M["resp_hi"], bevel=1)
    h.paint_box(-1, 1, -17, -17, -6, -4, M["resp_mid"])
    # Crisp recessed dark center exhale port (3x3 ring + center dark dot)
    h.box(-1, 1, -17, -17, -6, -4, M["suit_black"])
    h.set(0, -17, -5, M["resp_dark"])
    # Frame rivets/bezel around exhale valve
    h.set(-2, -17, -5, M["metal_mid"])
    h.set(2, -17, -5, M["metal_mid"])
    h.set(0, -17, -3, M["metal_mid"])
    h.set(0, -17, -7, M["resp_dark"])
    # Chin guard underneath muzzle
    h.box(-4, 4, -14, -8, -9, -8, M["suit_black"])
    for x in range(-3, 4):
        h.set(x, -15, -9, M["suit_black"], W_X_NY_NZ)

    parts.append(h)

    # 3. Twin independent rotated octagonal respirator filter canisters
    parts.append(_build_respirator_filter(-1))
    parts.append(_build_respirator_filter(+1))

    # 4. Twin octagonal earcups
    parts.append(_build_earcup(-1))
    parts.append(_build_earcup(+1))

    return parts
