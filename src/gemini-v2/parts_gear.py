"""
Utility Belt, Silver H-Buckle, 7 Independent Micro-Tilted Waist Pouches/Canisters,
Surface-Wrapped Thigh Climbing-Harness V-Straps, and Asymmetric Thigh Tactical Gear.

Single fixed voxel size VOX = 0.010 m.
Each pouch/holster/tool is authored in its OWN crisp orthogonal local voxel frame
and attached with a slight natural tilt/angle (ZERO staircasing!).
"""

from __future__ import annotations

import numpy as np
from vox_engine import (
    CUBE, M, VOX, VoxelPart,
    W_X_NY_NZ, W_X_NY_PZ, W_X_PY_NZ, W_X_PY_PZ,
    W_Y_NX_NZ, W_Y_NX_PZ, W_Y_PX_NZ, W_Y_PX_PZ,
    W_Z_NX_NY, W_Z_NX_PY, W_Z_PX_NY, W_Z_PX_PY,
    smoothstep,
)
from parts_torso import torso_extents


def build_belt_and_pouches() -> list[VoxelPart]:
    """Parented to Pelvis (head at world z = 82). Belt sits at wz = 95..100 (lz = 13..18)."""
    parts: list[VoxelPart] = []

    # 1) Main Brown Leather Utility Belt + Silver H-Shaped Center Buckle
    belt = VoxelPart(
        name="Belt_Main",
        bone="Pelvis",
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, 0.0, 0.0),
        ao_strength=0.22,
    )
    for wz in range(95, 101):
        lz = wz - 82
        rx, ry, cy = torso_extents(wz)
        for x in range(-18, 19):
            for y in range(-12, 13):
                d = (abs(x) / (rx + 1.2)) ** 2.9 + (abs(y - cy) / (ry + 1.2)) ** 2.9
                di = (abs(x) / (rx - 0.8)) ** 2.9 + (abs(y - cy) / (ry - 0.8)) ** 2.9
                if d <= 1.0 and di >= 0.88:
                    if wz in (95, 100):
                        col = M["brown_dark"]
                    elif abs(x) == 8 and y < 0:
                        col = M["brown_hi"]  # belt keeper loop
                    elif abs(x) == 9 and y < 0:
                        col = M["brown_dark"]
                    else:
                        col = M["brown_mid"]
                    belt.set(x, y, lz, col)

    # Crisp Silver H-Shaped Center Buckle (11 wide x 7 tall: x=-5..5, lz=12..18, y=-12..-10)
    belt.box(-5, 5, -12, -10, 12, 18, M["metal_bright"])
    belt.paint_box(-5, 5, -12, -12, 12, 12, M["metal_mid"])
    belt.paint_box(-4, 4, -12, -12, 13, 17, M["metal_hi"])
    # Cut deep top & bottom center notches to form iconic crisp industrial H!
    belt.clear_box(-2, 2, -12, -12, 17, 18)
    belt.clear_box(-2, 2, -12, -12, 12, 13)
    belt.box(-2, 2, -11, -10, 17, 18, M["brown_dark"])
    belt.box(-2, 2, -11, -10, 12, 13, M["brown_dark"])
    # Subtle side slots on H-buckle bars
    for s in (-1, 1):
        belt.box(s * 3, s * 4, -12, -12, 15, 15, M["metal_dark"])
        belt.set(s * 4, -12, 16, M["metal_mid"])
    parts.append(belt)

    # Helper for crisp boxy leather flap pouch (authored centered at origin, facing -Y)
    def make_pouch(name, w, d, h, loc_vox, rot_deg, body_m, hi_m, dark_m, clasp_m, bone="Pelvis", extra_fn=None):
        p = VoxelPart(
            name=name,
            bone=bone,
            pivot=(0.5, 0.5, 0.5),
            loc=tuple(c * VOX for c in loc_vox),
            rot_deg=rot_deg,
            ao_strength=0.20,
        )
        x0, x1 = -(w // 2), w - 1 - (w // 2)
        y0, y1 = -(d // 2), d - 1 - (d // 2)
        z0, z1 = -(h // 2), h - 1 - (h // 2)
        p.box(x0, x1, y0, y1, z0, z1, body_m)
        # Slightly thicker overhanging top flap (top 40%)
        zf = z1 - max(2, h // 3)
        p.box(x0, x1, y0 - 1, y1, zf, z1, hi_m)
        p.paint_box(x0, x1, y0 - 1, y0 - 1, zf, zf, dark_m)  # crisp flap edge shadow
        p.paint_box(x0, x1, y0, y0, z0, z0, M["brown_deep"])  # bottom edge
        # Small clasp buckle centered below flap
        if clasp_m is not None:
            p.box(-1, 1, y0 - 1, y0 - 1, zf - 2, zf, clasp_m)
            p.set(0, y0 - 1, zf - 2, M["brown_deep"])
        # Slight side vertical chamfers for sleekness
        for z in range(z0, z1 + 1):
            p.set(x0, y0, z, dark_m, W_Z_NX_NY)
            p.set(x1, y0, z, dark_m, W_Z_PX_NY)
        if extra_fn:
            extra_fn(p, x0, x1, y0, y1, z0, z1, zf)
        return p

    # 2) Front-RIGHT brown pouch (-X, viewer's LEFT)
    parts.append(make_pouch(
        "Pouch_Front_R", w=7, d=5, h=10,
        loc_vox=(-13.0, -11.5, 16.0), rot_deg=(3.0, 0.0, -10.0),
        body_m=M["brown_mid"], hi_m=M["brown_hi"], dark_m=M["brown_dark"], clasp_m=M["tan_hi"],
    ))
    # 3) Front-LEFT brown pouch (+X, viewer's RIGHT — slightly taller/wider)
    parts.append(make_pouch(
        "Pouch_Front_L", w=8, d=5, h=11,
        loc_vox=(12.8, -11.5, 15.5), rot_deg=(3.0, 0.0, 10.0),
        body_m=M["brown_mid"], hi_m=M["brown_hi"], dark_m=M["brown_dark"], clasp_m=M["tan_hi"],
    ))
    # 4 & 5) Side hip twin pouches (both sides)
    for s in (-1, 1):
        tag = "R" if s < 0 else "L"
        parts.append(make_pouch(
            f"Pouch_Side_{tag}", w=11, d=4, h=10,
            loc_vox=(s * 17.5, -1.0, 16.0), rot_deg=(2.0, 0.0, s * 86.0),
            body_m=M["brown_mid"], hi_m=M["brown_hi"], dark_m=M["brown_dark"], clasp_m=None,
            extra_fn=lambda p, x0, x1, y0, y1, z0, z1, zf: (
                p.paint_box(0, 0, y0 - 1, y1, z0, z1, M["brown_deep"]),
                p.box(-3, -2, y0 - 1, y0 - 1, zf - 1, zf, M["tan_mid"]),
                p.box(2, 3, y0 - 1, y0 - 1, zf - 1, zf, M["tan_mid"]),
            ),
        ))
    # 6) Small hanging orange/brown canister under LEFT hip pouch (+X ONLY!)
    can = VoxelPart(
        name="Canister_Hip_L",
        bone="Pelvis",
        pivot=(0.5, 0.5, 0.5),
        loc=(18.0 * VOX, -0.5 * VOX, 8.0 * VOX),
        rot_deg=(0.0, -5.0, 0.0),
        ao_strength=0.18,
    )
    can.chamfer_box_z(-2, 2, -2, 2, -3, 2, M["orange_mid"], bevel=1)
    can.paint_box(-1, 2, -2, 1, -2, 1, M["orange_hi"])
    can.chamfer_box_z(-2, 2, -2, 2, 2, 4, M["metal_deep"], bevel=1)  # dark cap
    can.box(2, 2, -1, 1, -1, 0, M["yellow_bright"])
    can.box(-1, 1, -1, 1, -4, -3, M["orange_dark"])
    parts.append(can)

    # 7) Rear center wide tan/khaki twin-buckle butt-pack (faces +Y -> rot_z = 180)
    def rear_pack_extra(p, x0, x1, y0, y1, z0, z1, zf):
        p.paint_box(0, 0, y0, y0, z0, zf, M["tan_seam"])
        for sx in (-6, 6):
            p.box(sx, sx, y0 - 1, y0, z0, z1, M["brown_dark"])
            p.box(sx - 1, sx + 1, y0 - 2, y0 - 1, zf - 1, zf + 1, M["yellow_bright"])
            p.set(sx, y0 - 2, zf, M["brown_deep"])

    parts.append(make_pouch(
        "Pouch_Rear_Center", w=18, d=6, h=11,
        loc_vox=(0.0, 12.2, 16.0), rot_deg=(-2.0, 0.0, 180.0),
        body_m=M["tan_mid"], hi_m=M["tan_hi"], dark_m=M["tan_dark"], clasp_m=None,
        extra_fn=rear_pack_extra,
    ))

    # 8) Rear-LEFT vertical white/cream canister (+X, viewer's LEFT in back view!)
    wcan = VoxelPart(
        name="Canister_Rear_L",
        bone="Pelvis",
        pivot=(0.5, 0.5, 0.5),
        loc=(12.8 * VOX, 12.0 * VOX, 14.5 * VOX),
        rot_deg=(-2.0, 0.0, -8.0),
        ao_strength=0.20,
    )
    wcan.box(-2, 3, -2, 3, -6, 6, M["white_hi"])
    wcan.paint_box(-2, 3, 2, 3, 2, 6, M["white_bright"])
    wcan.paint_box(-2, 3, 3, 3, 1, 1, M["metal_dark"])  # dark band
    wcan.paint_box(-2, 3, 3, 3, -6, -6, M["white_shd"])
    wcan.box(-1, 2, 3, 3, -4, -1, M["white_bright"])
    wcan.paint_box(-1, 2, 3, 3, -4, -4, M["white_seam"])
    wcan.box(0, 1, 0, 2, 7, 9, M["metal_hi"])   # top cap/antenna nub
    wcan.box(0, 1, 0, 2, -8, -7, M["metal_dark"])  # bottom valve nozzle
    parts.append(wcan)

    # 9) Rear-RIGHT tall brown utility pouch (-X, viewer's RIGHT in back view!)
    parts.append(make_pouch(
        "Pouch_Rear_R", w=6, d=5, h=12,
        loc_vox=(-12.5, 12.0, 15.0), rot_deg=(-2.0, 0.0, 188.0),
        body_m=M["brown_mid"], hi_m=M["brown_hi"], dark_m=M["brown_dark"], clasp_m=M["yellow_bright"],
    ))

    return parts


def build_thigh_harness_and_gear() -> list[VoxelPart]:
    """
    Climbing-harness V-straps (smoothly warped, skinned Pelvis <-> Thigh)
    + asymmetric right holster / orange flare tool
    + asymmetric left twin grey tool pouches.
    """
    parts: list[VoxelPart] = []

    # 1) Surface-wrapped Climbing-Harness V-Straps (both thighs, Pelvis-relative head at wz = 82)
    for s in (-1, 1):
        tag = "R" if s < 0 else "L"
        th_bone = f"Thigh_{tag}"
        # Path from front belt (s*10.5, -10.0, 93) -> D-ring (s*13.8, -9.2, 84) -> inner groin (s*3.0, -9.2, 74)
        v_knots = [
            ( 0.0, s * 10.5, -10.2, 93.5),
            ( 4.5, s * 11.8, -10.0, 89.0),
            ( 7.8, s * 13.0,  -9.7, 85.8),
            ( 9.5, s * 13.6,  -9.6, 84.0),  # silver D-ring corner (smooth bend)
            (11.5, s * 12.2,  -9.6, 82.0),
            (15.5, s *  8.6,  -9.6, 78.6),
            (21.0, s *  3.5,  -9.4, 74.0),
            (25.0, s *  2.2,  -7.0, 72.5),  # wraps neatly into inner thigh
        ]

        def make_v_deform(knots):
            ks = np.array([k[0] for k in knots], float)
            kx = np.array([k[1] for k in knots], float)
            ky = np.array([k[2] for k in knots], float)
            kz = np.array([k[3] - 82.0 for k in knots], float)
            def fn(v: np.ndarray) -> np.ndarray:
                out = np.empty_like(v)
                t = v[:, 0] / VOX
                cx = np.interp(t, ks, kx) * VOX
                cy = np.interp(t, ks, ky) * VOX
                cz = np.interp(t, ks, kz) * VOX
                # 2D perpendicular in-plane width vector (-tz, tx) so vertical AND diagonal runs stay full-width!
                dt = 0.6
                tx = np.interp(t + dt, ks, kx) - np.interp(t - dt, ks, kx)
                tz = np.interp(t + dt, ks, kz) - np.interp(t - dt, ks, kz)
                tlen = np.maximum(np.hypot(tx, tz), 1e-6)
                px_v = -tz / tlen
                pz_v = tx / tlen
                w = v[:, 2]
                out[:, 0] = cx + w * px_v
                out[:, 1] = cy + v[:, 1]
                out[:, 2] = cz + w * pz_v
                return out
            return fn

        def make_v_weights(tb=th_bone):
            def fn(v: np.ndarray) -> dict[str, np.ndarray]:
                wz = 82.0 + v[:, 2] / VOX
                w_th = smoothstep(84.0, 75.0, wz)
                return {"Pelvis": (1.0 - w_th).astype(np.float32), tb: w_th.astype(np.float32)}
            return fn

        vs = VoxelPart(
            name=f"Harness_VStrap_{tag}",
            bone="Pelvis",
            pivot=(0.0, 0.5, 0.5),
            deform_fn=make_v_deform(v_knots),
            weight_fn=make_v_weights(),
            ao_strength=0.18,
        )
        for i in range(0, 25):
            vs.box(i, i, -1, 1, -1, 1, M["brown_mid"])
            vs.paint_box(i, i, -1, -1, -1, -1, M["brown_dark"])
            # Silver D-ring connector at hip-thigh bend (i = 9..11)
            if i in (8, 9, 10, 11):
                vs.box(i, i, -1, 1, -2, 2, M["metal_bright"] if i in (8, 11) else M["metal_hi"])
                if i in (9, 10):
                    vs.box(i, i, -1, 0, -1, 1, M["brown_dark"])
        parts.append(vs)

    # 2) ASYMMETRIC RIGHT THIGH GEAR (parented to Thigh_R, head at wz = 80)
    # 2a) Brown Leather Holster + angled grey pistol/tool grip (outer right thigh, slight natural angle)
    hol = VoxelPart(
        name="Holster_R",
        bone="Thigh_R",
        pivot=(0.5, 0.5, 0.5),
        loc=(-9.6 * VOX, 0.8 * VOX, -11.5 * VOX),
        rot_deg=(3.0, -3.0, 0.0),
        ao_strength=0.20,
    )
    hol.box(-3, 1, -4, 4, -7, 5, M["brown_mid"])
    hol.paint_box(-3, -2, -3, 3, -6, 4, M["brown_hi"])
    hol.paint_box(-3, 1, -4, 4, 5, 5, M["brown_dark"])
    # 45-deg tapered bottom edge of holster + metallic muzzle nozzle
    for y in range(-3, 4):
        hol.set(-3, y, -7, M["brown_dark"], W_Y_NX_NZ)
    hol.box(-3, 0, -2, 2, -9, -8, M["metal_mid"])
    hol.paint_box(-3, -3, -1, 1, -9, -9, M["metal_dark"])
    # Secondary dark strap clamp around back of holster
    hol.box(-3, 0, 2, 4, -6, 4, M["brown_dark"])
    # Angled grey industrial pistol/scanner grip sticking up & slightly back!
    hol.box(-3, 0, -1, 4, 6, 11, M["metal_mid"])
    hol.paint_box(-3, -2, 0, 3, 7, 11, M["metal_hi"])
    hol.box(-3, 0, 3, 6, 9, 11, M["metal_hi"])
    hol.box(-3, 0, 4, 7, 6, 9, M["metal_dark"])
    hol.set(-3, 5, 10, M["metal_bright"], W_X_PY_PZ)
    hol.box(-3, -3, 1, 2, 7, 10, M["metal_deep"])
    parts.append(hol)

    # 2b) Bright Orange Vertical Flare / Multi-Tool (front-outer right thigh, slight tilt matching front.png!)
    fl = VoxelPart(
        name="FlareTool_R",
        bone="Thigh_R",
        pivot=(0.5, 0.5, 0.5),
        loc=(-6.0 * VOX, -8.5 * VOX, -8.2 * VOX),
        rot_deg=(0.0, 8.0, -8.0),  # crisp slight cant matching front.png, tucked cleanly flush!
        ao_strength=0.18,
    )
    fl.chamfer_box_z(-2, 2, -1, 1, -4, 4, M["orange_hi"], bevel=1)
    fl.paint_box(-2, 2, -1, -1, -4, -4, M["orange_dark"])
    fl.paint_box(-2, 2, -1, -1, 4, 4, M["orange_mid"])
    fl.box(-1, 1, -1, -1, 0, 0, M["orange_dark"])  # grip band
    fl.set(0, -1, 2, M["orange_dark"])
    # Silver carabiner loop clipped up to hip harness
    fl.box(-1, 1, -1, 1, 5, 8, M["metal_bright"])
    fl.clear(0, -1, 6)
    fl.clear(0, -1, 7)
    fl.clear(0, 0, 6)
    fl.clear(0, 0, 7)
    # Two bright yellow probe tips poking out bottom
    fl.box(-2, -1, -1, 0, -7, -5, M["yellow_bright"])
    fl.box(1, 2, -1, 0, -7, -5, M["yellow_bright"])
    fl.set(-1, -1, -7, M["yellow_shd"])
    fl.set(1, -1, -7, M["yellow_shd"])
    parts.append(fl)

    # 2c) Slim rear-side orange & twin silver companion tool on back of right thigh (matches back.png!)
    rt = VoxelPart(
        name="RearTool_R",
        bone="Thigh_R",
        pivot=(0.5, 0.5, 0.5),
        loc=(-4.8 * VOX, 8.8 * VOX, -8.5 * VOX),
        rot_deg=(0.0, -8.0, 0.0),
        ao_strength=0.18,
    )
    rt.box(-1, 1, -1, 1, -3, 5, M["orange_hi"])
    rt.paint_box(-1, 1, 1, 1, 1, 1, M["orange_dark"])
    rt.box(-2, -1, 0, 1, -9, -4, M["metal_mid"])
    rt.box(2, 3, 0, 1, -8, 1, M["metal_hi"])
    # Silver outer frame so it reads cleanly in side view without oversized orange block
    rt.box(-2, -2, -1, 1, -4, 5, M["metal_mid"])
    parts.append(rt)

    # 3) ASYMMETRIC LEFT THIGH GEAR (parented to Thigh_L, head at wz = 80)
    # Twin slate-grey boxy tool pouches with vertical yellow latch clasps & protruding silver/yellow tools!
    lt_front = VoxelPart(
        name="ToolPouch_Front_L",
        bone="Thigh_L",
        pivot=(0.5, 0.5, 0.5),
        loc=(9.5 * VOX, -4.0 * VOX, -12.5 * VOX),
        rot_deg=(0.0, 6.0, 18.0),  # crisp natural wrap onto front-outer left thigh!
        ao_strength=0.20,
    )
    lt_front.box(-3, 3, -2, 3, -7, 6, M["metal_dark"])
    lt_front.paint_box(-2, 2, -2, 2, -6, 5, M["metal_mid"])
    lt_front.paint_box(-3, 3, -2, -2, 6, 6, M["metal_bright"])
    lt_front.paint_box(-3, 3, -2, -2, -7, -7, M["metal_deep"])
    # Crisp small vertical yellow latch clasp
    lt_front.box(-1, 1, -3, -2, -2, 1, M["yellow_hi"])
    lt_front.set(0, -3, -1, M["metal_deep"])
    # Protruding silver tool handle/clip sticking out top
    lt_front.box(-2, 1, -1, 1, 7, 12, M["metal_bright"])
    lt_front.clear(0, -1, 9)
    lt_front.clear(0, -1, 10)
    lt_front.clear(0, 0, 9)
    lt_front.clear(0, 0, 10)
    lt_front.clear(-1, -1, 9)
    parts.append(lt_front)

    lt_rear = VoxelPart(
        name="ToolPouch_Rear_L",
        bone="Thigh_L",
        pivot=(0.5, 0.5, 0.5),
        loc=(9.2 * VOX, 3.8 * VOX, -11.0 * VOX),
        rot_deg=(0.0, 5.0, -16.0),
        ao_strength=0.20,
    )
    lt_rear.box(-3, 3, -3, 2, -7, 6, M["metal_dark"])
    lt_rear.paint_box(-2, 2, -2, 2, -6, 5, M["metal_mid"])
    lt_rear.paint_box(-3, 3, 2, 2, 6, 6, M["metal_bright"])
    lt_rear.box(-1, 1, 2, 3, -2, 1, M["yellow_hi"])
    lt_rear.set(0, 3, -1, M["metal_deep"])
    # Protruding silver + yellow cartridge tools out top
    lt_rear.box(-2, 0, -1, 1, 7, 10, M["metal_bright"])
    lt_rear.box(1, 2, -1, 1, 7, 10, M["yellow_bright"])
    parts.append(lt_rear)

    return parts


def build_gear_parts() -> list[VoxelPart]:
    return build_belt_and_pouches() + build_thigh_harness_and_gear()
