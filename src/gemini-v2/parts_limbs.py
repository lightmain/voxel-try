"""
Articulated Limbs, Hands (with separated curved fingers), Rigid Armor Pads,
and Heavy Industrial Boots (with exact 45-deg instep/toe slopes).

Single fixed voxel size VOX = 0.010 m.
Each arm and leg is built STRAIGHT VERTICAL in its own exact local voxel frame,
then cleanly posed via Blender Armature + Dual Quaternion skinning so:
  - UpperArm, Forearm, Thigh, Shin remain 100% pure undistorted exact voxels!
  - Shoulder, Elbow, Wrist, Hip, Knee, Ankle warp smoothly with ZERO cracks/staircasing!
  - Hard armor pads (shoulder patch, elbow pad, knee pad, calf pouch, knuckle plate, boot)
    stay 100% rigid exact voxels!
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


# ============================================================================
# ARM (straight vertical in rest pose relative to UpperArm head at (s*20, 0.5, 138))
#   UpperArm head = lz 0 (wz 138)
#   Elbow         = lz -27 (wz 111)
#   Wrist         = lz -52 (wz 86)
# ============================================================================
def _build_arm_side(side: int) -> list[VoxelPart]:
    tag = "R" if side < 0 else "L"
    up_bone = f"UpperArm_{tag}"
    fo_bone = f"Forearm_{tag}"
    hd_bone = f"Hand_{tag}"
    ep_bone = f"ElbowPad_{tag}"

    parts: list[VoxelPart] = []

    def arm_weights(v: np.ndarray) -> dict[str, np.ndarray]:
        lx = (v[:, 0] / VOX) * side   # + = outward, - = inward toward torso
        lz = v[:, 2] / VOX            # 0 = shoulder, -27 = elbow, -52 = wrist
        # Smooth warped shoulder/armpit transition on inner face (starts at lx=-2 so outer deltoid stays chunky!)
        w_spine = smoothstep(-2.0, -7.0, lx) * smoothstep(-9.0, 2.0, lz)
        # Smooth warped elbow joint centered at lz = -27 (span -32..-22)
        w_fo_raw = smoothstep(-22.0, -32.0, lz)
        # Slight wrist tuck blend at very bottom (-51..-53)
        w_hd_raw = smoothstep(-50.5, -53.5, lz)

        rem = 1.0 - w_spine
        w_hd = rem * w_hd_raw
        w_fo = rem * w_fo_raw * (1.0 - w_hd_raw)
        w_up = np.maximum(0.0, 1.0 - w_spine - w_fo - w_hd)
        return {
            "Spine_Upper": w_spine.astype(np.float32),
            up_bone: w_up.astype(np.float32),
            fo_bone: w_fo.astype(np.float32),
            hd_bone: w_hd.astype(np.float32),
        }

    arm = VoxelPart(
        name=f"Arm_Sleeve_{tag}",
        bone=up_bone,
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, 0.0, 0.0),
        weight_fn=arm_weights,
        ao_strength=0.18,
    )

    # Straight vertical arm cross-section (lz, rx, ry)
    profile = [
        (-53, 4.9, 5.2),  # wrist cuff
        (-49, 5.4, 5.7),  # gauntlet mid
        (-45, 5.7, 6.0),  # gauntlet top flare
        (-40, 5.7, 5.9),  # lower forearm
        (-33, 6.1, 6.2),  # upper forearm
        (-27, 6.2, 6.3),  # elbow joint
        (-19, 6.5, 6.7),  # lower bicep
        (-10, 6.9, 7.1),  # mid upper arm
        ( -2, 7.3, 7.3),  # deltoid bulge (clean flat sides, no 1-voxel nipple)
        (  3, 6.8, 6.9),  # broad heroic upper shoulder cap
        (  6, 5.2, 5.6),  # crisp deltoid crown
    ]

    for lz in range(-53, 7):
        rx, ry = interp_curve(lz, profile)
        # Crisp flare ridges on wrist gauntlet (-53, -49, -46)
        if lz in (-53, -46):
            rx += 0.35
            ry += 0.35
        for x in range(-9, 10):
            for y in range(-9, 10):
                # Shift inner shoulder slightly inward into torso at top so armpit never gaps
                ox = x * side
                if lz >= -8 and ox < 0:
                    eff_rx = rx + 2.0 * (1.0 - max(0.0, (-lz - 2.0) / 6.0))
                else:
                    eff_rx = rx
                if (abs(x) / eff_rx) ** 2.7 + (abs(y) / ry) ** 2.7 <= 1.0:
                    # Crisp straight horizontal sleeve bands (ZERO staircasing when rotated!)
                    if lz >= -2:
                        # Yellow shoulder deltoid cap
                        col = M["yellow_bright"] if (lz >= 2 or ox >= 2) else M["yellow_hi"]
                        if ox <= -3 and lz <= -1:
                            col = M["suit_dark"]
                    elif -12 <= lz <= -3:
                        # Upper sleeve: dark grey inner armpit gusset + vibrant yellow outer shoulder
                        if ox <= 0:
                            col = M["suit_dark"] if abs(y) <= 4 else M["suit_deep"]
                        elif ox == 1 and lz <= -6 and abs(y) >= 3:
                            col = M["suit_mid"]
                        else:
                            col = M["yellow_bright"] if (lz >= -5 and ox >= 4) else M["yellow_hi"]
                    elif -16 <= lz <= -13:
                        # Yellow bicep band right above white reflective stripe
                        col = M["yellow_hi"] if ox >= -1 else M["yellow_mid"]
                        if ox <= -4 and lz >= -14:
                            col = M["suit_dark"]
                    elif -21 <= lz <= -17:
                        # Crisp BRIGHT upper white reflective band (5 voxels tall!)
                        col = M["band_white_hi"] if lz in (-20, -19, -18) else M["band_white_mid"]
                        if abs(y) >= 5:
                            col = M["band_white_shd"]
                    elif -25 <= lz <= -22:
                        # Lower bicep bright yellow
                        col = M["yellow_hi"] if lz in (-22, -23) else M["yellow_mid"]
                    elif -30 <= lz <= -26:
                        # Elbow crease: warm ochre shading + subtle front fold line
                        if lz == -28 and y < 0:
                            col = M["yellow_shd"]
                        elif lz == -27 and y < -3:
                            col = M["yellow_deep"]
                        else:
                            col = M["yellow_mid"] if y >= 0 else M["yellow_shd"]
                    elif -39 <= lz <= -31:
                        # Forearm yellow with subtle seam lines matching torso_iso
                        if lz == -35 and ox >= 2:
                            col = M["yellow_mid"]
                        elif lz in (-32, -33) and y < 0:
                            col = M["yellow_mid"]
                        else:
                            col = M["yellow_hi"] if ox >= 0 else M["yellow_mid"]
                    elif -44 <= lz <= -40:
                        # Crisp BRIGHT lower white reflective cuff band (5 voxels tall!)
                        col = M["band_white_hi"] if lz in (-43, -42, -41) else M["band_white_mid"]
                        if abs(y) >= 5:
                            col = M["band_white_shd"]
                        # Subtle vertical panel ribs on white cuff (matches front.png & iso.png!)
                        if abs(y) in (2, 4) and lz in (-44, -40):
                            col = M["band_white_shd"]
                    else:
                        # lz = -53..-45: dark charcoal ribbed tactical wrist gauntlet
                        if lz in (-45, -48, -50, -53):
                            col = M["metal_deep"]
                        elif lz in (-46, -47):
                            col = M["suit_dark"]
                        else:
                            col = M["suit_mid"] if abs(y) <= 3 else M["suit_dark"]
                    arm.set(x, y, lz, col)

    # Bright yellow outer wrist gauntlet side tab (rigid block on forearm lz = -52..-50)
    arm.box(side * 6, side * 6, -2, 2, -52, -50, M["yellow_bright"])
    arm.paint_box(side * 6, side * 6, -2, 2, -52, -52, M["yellow_shd"])
    parts.append(arm)

    # Rigid Outer Shoulder Armor Patch (grey frame + white plate + yellow horizontal stripe!)
    sp = VoxelPart(
        name=f"Shoulder_Patch_{tag}",
        bone=up_bone,
        pivot=(0.5, 0.5, 0.5),
        loc=(side * 7.6 * VOX, 0.0, -7.5 * VOX),
        ao_strength=0.20,
    )
    sp.box(-side * 2, 0, -5, 5, -5, 5, M["metal_mid"])
    sp.paint_box(0, 0, -5, 5, 5, 5, M["metal_bright"])
    sp.paint_box(0, 0, -5, 5, -5, -5, M["metal_dark"])
    sp.paint_box(0, 0, -4, 4, -4, 4, M["white_bright"])
    sp.paint_box(0, 0, -4, 4, -4, -3, M["white_hi"])
    # Crisp bright yellow horizontal bar across middle of shoulder patch
    sp.box(0, 0, -3, 3, -1, 1, M["yellow_bright"])
    sp.paint_box(0, 0, -3, 3, -1, -1, M["yellow_hi"])
    # Outer vertical slate dark rim accents
    sp.paint_box(0, 0, -5, -5, -4, 4, M["metal_dark"])
    sp.paint_box(0, 0, 5, 5, -4, 4, M["metal_dark"])
    parts.append(sp)

    # Rigid Raised Brown Elbow Pad (parented to ElbowPad half-angle bone at elbow!)
    ep = VoxelPart(
        name=f"Elbow_Pad_{tag}",
        bone=ep_bone,
        pivot=(0.5, 0.5, 0.5),
        loc=(side * 0.3 * VOX, 5.9 * VOX, 0.0),
        ao_strength=0.20,
    )
    ep.chamfer_box_y(-4, 4, -1, 1, -5, 5, M["brown_mid"], bevel=1)
    ep.paint_box(-2, 2, 1, 1, -3, 4, M["brown_hi"])
    ep.paint_box(-4, -3, 0, 1, -4, 4, M["brown_dark"])
    ep.paint_box(3, 4, 0, 1, -4, 4, M["brown_dark"])
    ep.paint_box(-4, 4, 1, 1, -5, -4, M["brown_dark"])
    ep.paint_box(-2, 2, 1, 1, -2, -2, M["brown_dark"])  # horizontal articulated hinge seam
    parts.append(ep)

    # ------------------------------------------------------------------
    # ARTICULATED TACTICAL GLOVE & HAND (parented to Hand_R/L at wrist lz = 0 -> wz 86)
    # ------------------------------------------------------------------
    hand = VoxelPart(
        name=f"Hand_Glove_{tag}",
        bone=hd_bone,
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, 0.0, 0.0),
        ao_strength=0.20,
    )
    # Wrist cuff bridge overlapping gauntlet
    hand.box(-3, 3, -4, 4, -1, 1, M["glove_dark"])
    # Main sculpted palm (lz = -8..-2, width 5 in X, depth 9 in Y)
    hand.box(-2, 2, -4, 4, -7, -2, M["glove_dark"])
    # Subtle bevel along palm sides using 45-deg wedges
    for lz in range(-7, -1):
        hand.set(-2, -4, lz, M["glove_mid"], W_Z_NX_NY)
        hand.set(2, -4, lz, M["glove_mid"], W_Z_PX_NY)
        hand.set(-2, 4, lz, M["glove_dark"], W_Z_NX_PY)
        hand.set(2, 4, lz, M["glove_dark"], W_Z_PX_PY)
    # Inner palm slightly lighter grippy rubber pad
    hand.box(-side * 2, -side * 2, -2, 2, -6, -3, M["glove_hi"])
    # Crisp tan/cream beveled octagonal knuckle armor plate on OUTER back of hand (x = side*3)
    hand.chamfer_box_x(side * 2, side * 3, -3, 3, -7, -2, M["tan_mid"], bevel=1)
    hand.paint_box(side * 3, side * 3, -2, 2, -5, -2, M["tan_hi"])
    hand.paint_box(side * 3, side * 3, -3, 3, -7, -6, M["tan_dark"])
    hand.paint_box(side * 3, side * 3, -3, -3, -6, -3, M["tan_dark"])
    hand.paint_box(side * 3, side * 3, 3, 3, -6, -3, M["tan_dark"])
    parts.append(hand)

    # 4 individually curved separated fingers (exact local voxels + 45-deg fingertip chamfer!)
    # Placed at y = -3.4, -1.2, +1.0, +3.1 (small crisp 0.2-voxel gap between fingers!)
    finger_specs = [
        ("Index",  -3.3, 8, 12.0),
        ("Middle", -1.1, 9, 14.0),
        ("Ring",    1.1, 8, 16.0),
        ("Pinky",   3.2, 6, 18.0),
    ]
    for fname, fy, flen, curl_deg in finger_specs:
        # Smooth slight inward curl toward thigh (-side * X) along finger length
        def make_f_deform(s=side, c_rad=math.radians(curl_deg)):
            def fn(v: np.ndarray) -> np.ndarray:
                out = v.copy()
                # v[:, 2] runs from 0 down to -flen*VOX
                t = np.clip(-v[:, 2] / (flen * VOX), 0.0, 1.0)
                bend = s * (t * t) * 2.2 * VOX
                out[:, 0] -= bend  # curls inward toward torso!
                return out
            return fn

        fp = VoxelPart(
            name=f"Hand_{fname}_{tag}",
            bone=hd_bone,
            pivot=(0.5, 0.5, 1.0),
            loc=(side * 0.5 * VOX, fy * VOX, -7.2 * VOX),
            deform_fn=make_f_deform(),
            ao_strength=0.18,
        )
        # 2 voxels thick in X, 2 voxels wide in Y, flen voxels long
        for z in range(-flen + 1, 1):
            col = M["glove_dark"] if z in (0, -3) else M["glove_mid"]
            fp.box(-1, 0, -1, 0, z, z, col)
            # Subtle lighter knuckle segment on outer face
            if z in (-1, -4):
                fp.set(0 if side > 0 else -1, -1, z, M["glove_hi"])
                fp.set(0 if side > 0 else -1, 0, z, M["glove_hi"])
        # Rounded 45-deg fingertip chamfer
        fp.set(0 if side > 0 else -1, -1, -flen + 1, M["glove_dark"], W_Y_PX_NZ if side > 0 else W_Y_NX_NZ)
        fp.set(0 if side > 0 else -1, 0, -flen + 1, M["glove_dark"], W_Y_PX_NZ if side > 0 else W_Y_NX_NZ)
        parts.append(fp)

    # Articulated Thumb (rotated inward-forward & downward on front-inner palm!)
    thumb = VoxelPart(
        name=f"Hand_Thumb_{tag}",
        bone=hd_bone,
        pivot=(0.5, 0.5, 1.0),
        loc=(-side * 2.2 * VOX, -3.4 * VOX, -4.5 * VOX),
        rot_deg=(-18.0, -side * 26.0, 0.0),
        ao_strength=0.18,
    )
    for z in range(-5, 1):
        thumb.box(-1, 0, -1, 0, z, z, M["glove_mid"] if z in (-1, -2, -4) else M["glove_dark"])
    thumb.set(-1 if side > 0 else 0, -1, -5, M["glove_dark"], W_Y_NX_NZ if side > 0 else W_Y_PX_NZ)
    thumb.set(-1 if side > 0 else 0, 0, -5, M["glove_dark"], W_Y_NX_NZ if side > 0 else W_Y_PX_NZ)
    parts.append(thumb)

    return parts


# ============================================================================
# LEG (straight vertical in rest pose relative to Thigh head at (s*11, 0.2, 80))
#   Hip   = lz 0   (wz 80)
#   Knee  = lz -31 (wz 49)
#   Ankle = lz -58 (wz 22)
# ============================================================================
def _build_leg_side(side: int) -> list[VoxelPart]:
    tag = "R" if side < 0 else "L"
    th_bone = f"Thigh_{tag}"
    sh_bone = f"Shin_{tag}"
    kp_bone = f"KneePad_{tag}"
    bt_bone = f"Boot_{tag}"

    parts: list[VoxelPart] = []

    def leg_weights(v: np.ndarray) -> dict[str, np.ndarray]:
        lz = v[:, 2] / VOX  # 0 = hip, -31 = knee, -58 = ankle
        # Smooth warped hip transition (lz -6..+4)
        w_pel = smoothstep(-6.0, 4.0, lz)
        # Smooth warped knee bend centered at lz = -31 (span -36..-26)
        w_sh_raw = smoothstep(-26.0, -36.0, lz)
        # Subtle ankle tuck into boot (-54..-58)
        w_bt_raw = smoothstep(-53.5, -58.5, lz)

        rem = 1.0 - w_pel
        w_bt = rem * w_bt_raw
        w_sh = rem * w_sh_raw * (1.0 - w_bt_raw)
        w_th = np.maximum(0.0, 1.0 - w_pel - w_sh - w_bt)
        return {
            "Pelvis": w_pel.astype(np.float32),
            th_bone: w_th.astype(np.float32),
            sh_bone: w_sh.astype(np.float32),
            bt_bone: w_bt.astype(np.float32),
        }

    leg = VoxelPart(
        name=f"Leg_Trouser_{tag}",
        bone=th_bone,
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, 0.0, 0.0),
        weight_fn=leg_weights,
        ao_strength=0.22,
    )

    # Sturdy cargo trouser cross-section (lz, rx, ry) — tapered cleanly INSIDE boot collar at bottom!
    profile = [
        (-59, 4.1, 4.2),  # tucked cleanly inside boot shaft (zero poke-through!)
        (-56, 4.3, 4.5),  # tucked cleanly inside yellow boot collar!
        (-53, 5.9, 6.0),  # cinched ankle cuff right above boot collar
        (-50, 7.6, 7.6),  # lower shin baggy cargo blouse
        (-43, 7.9, 7.9),  # mid calf (clean flat face, no protruding 1-voxel bump!)
        (-36, 7.2, 7.2),  # below knee cinch
        (-31, 7.4, 7.4),  # knee
        (-24, 7.8, 7.8),  # lower thigh
        (-13, 8.4, 8.4),  # sturdy mid thigh
        ( -2, 8.9, 8.8),  # upper thigh joining pelvis
        (  5, 8.4, 8.2),  # embedded into pelvis
    ]

    for lz in range(-59, 6):
        rx, ry = interp_curve(lz, profile)
        for x in range(-10, 11):
            for y in range(-10, 11):
                ox = x * side
                # Keep crisp separation between inner thighs below crotch (lz <= -4)
                if lz <= -4 and ox < -min(rx, 7.8 + 0.06 * (-lz)):
                    continue
                if (abs(x) / rx) ** 2.7 + (abs(y) / ry) ** 2.7 <= 1.0:
                    # Crisp industrial cargo trouser panels & natural fold creases
                    if lz in (-53, -52, -37, -23):
                        col = M["suit_deep"]  # subtle cinch crease
                    elif -49 <= lz <= -39 and y > 4 and abs(x) <= 4:
                        # Rear calf reinforced panel (matches back.png!)
                        col = M["suit_hi"] if lz in (-47, -46, -42, -41) else M["suit_mid"]
                    elif -49 <= lz <= -39 and y < -3 and abs(x) <= 4:
                        col = M["suit_hi"] if lz in (-44, -43, -48) else M["suit_mid"]
                    elif -49 <= lz <= -39 and ox >= 5:
                        col = M["suit_dark"]
                    elif -21 <= lz <= -11 and y < -2 and abs(x) <= 3:
                        # Front thigh panel highlight
                        col = M["suit_hi"] if lz in (-19, -18, -14, -13) else M["suit_mid"]
                    elif abs(x) == 0 and (-21 <= lz <= -8) and y < 0:
                        col = M["suit_dark"]  # subtle vertical trouser seam
                    elif ox >= rx - 2.0 or ox <= -(rx - 2.0):
                        col = M["suit_dark"]
                    else:
                        col = M["suit_mid"]
                    leg.set(x, y, lz, col)

        # Rear knee horizontal ribbed brown accordion straps (lz = -35..-27, back y > 0)
        if -35 <= lz <= -27:
            by = int(round(ry)) + 1
            col = M["brown_dark"] if lz % 2 == 0 else M["brown_mid"]
            leg.box(-5, 5, by - 2, by, lz, lz, col)
            # Wrap slightly onto sides
            leg.box(int(round(side * (rx - 1))), int(round(side * rx)), by - 4, by - 2, lz, lz, M["brown_dark"])
            leg.box(int(round(-side * rx)), int(round(-side * (rx - 1))), by - 4, by - 2, lz, lz, M["brown_dark"])

    # Outer knee strap silver side buckle (visible in side & iso!)
    leg.box(side * 8, side * 8, 1, 3, -33, -29, M["metal_bright"])
    leg.box(side * 8, side * 8, 2, 2, -32, -30, M["brown_dark"])

    # Horizontal brown thigh harness strap wrapping straight local thigh (lz = -12..-9)
    for lz in (-12, -11, -10, -9):
        if lz == -9 and side > 0:
            continue  # subtle asymmetry matching reference
        rx, ry = interp_curve(lz, profile)
        for x in range(-10, 11):
            for y in range(-10, 11):
                d = (abs(x) / (rx + 0.9)) ** 2.7 + (abs(y) / (ry + 0.9)) ** 2.7
                di = (abs(x) / (rx - 0.3)) ** 2.7 + (abs(y) / (ry - 0.3)) ** 2.7
                if d <= 1.0 and di >= 0.92:
                    leg.set(x, y, lz, M["brown_dark"] if lz == -12 else M["brown_mid"])
    # Secondary rear brown strap loop on right thigh (matches back.png!)
    if side < 0:
        for lz in (-8, -7):
            leg.box(-6, 7, 8, 9, lz, lz, M["brown_mid"] if lz == -7 else M["brown_dark"])
        leg.box(1, 3, 9, 9, -8, -7, M["metal_hi"])
    # Front thigh strap buckles (asymmetric!)
    if side < 0:
        leg.box(-2, 2, -10, -8, -12, -9, M["metal_bright"])
        leg.box(-1, 1, -10, -10, -11, -10, M["brown_dark"])
    else:
        leg.box(-2, 1, -10, -8, -12, -10, M["yellow_bright"])
        leg.set(-1, -10, -11, M["brown_dark"])
        leg.box(-2, 1, 9, 9, -11, -10, M["yellow_mid"])

    parts.append(leg)

    # Rigid Sculpted Octagonal 45-deg Beveled Tan Knee Pad (parented to KneePad half-angle bone!)
    kp = VoxelPart(
        name=f"Knee_Pad_{tag}",
        bone=kp_bone,
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, -7.8 * VOX, 0.0),
        ao_strength=0.22,
    )
    # Dark brown padded backing wrapping sides of knee
    kp.box(-6, 6, 0, 2, -5, 5, M["brown_dark"])
    kp.paint_box(-6, -5, 0, 2, -4, 4, M["brown_mid"])
    kp.paint_box(5, 6, 0, 2, -4, 4, M["brown_mid"])
    # Outer tan beveled octagonal armor shell (11 wide x 13 tall, exact 45-deg corners!)
    kp.chamfer_box_y(-5, 5, -1, 0, -6, 6, M["tan_mid"], bevel=2)
    kp.paint_box(-5, 5, -1, 0, 5, 6, M["tan_hi"])
    kp.paint_box(-5, 5, -1, 0, -6, -5, M["tan_dark"])
    # Raised inner cream-tan shield plate (7 wide x 9 tall, bevel=1)
    kp.chamfer_box_y(-3, 3, -2, -1, -4, 4, M["tan_hi"], bevel=1)
    kp.paint_box(-2, 2, -2, -2, -1, 3, M["tan_hi"])
    kp.paint_box(-2, 2, -2, -2, -4, -3, M["tan_mid"])
    # Crisp horizontal crease + 4 corner rivets
    kp.paint_box(-3, 3, -2, -2, 0, 0, M["tan_mid"])
    for rx_s in (-2, 2):
        for rz_s in (-3, 3):
            kp.set(rx_s, -2, rz_s, M["tan_seam"])
    parts.append(kp)

    # Rigid Outer Calf Cargo Pouch (parented to Shin at wz = 49; calf pouch sits lz = -16..-6)
    cp = VoxelPart(
        name=f"Calf_Pouch_{tag}",
        bone=sh_bone,
        pivot=(0.5, 0.5, 0.5),
        loc=(side * 7.8 * VOX, 1.0 * VOX, -11.5 * VOX),
        rot_deg=(4.0, 0.0, 0.0),  # subtle natural tilt following shin taper
        ao_strength=0.20,
    )
    cp.box(0, side * 3, -4, 4, -5, 5, M["pouch_olive"])
    cp.paint_box(side * 3, side * 3, -4, 4, -5, -4, M["pouch_ol_dark"])
    # Fold-over brown leather top flap
    cp.box(side * 1, side * 3, -4, 4, 1, 5, M["brown_mid"])
    cp.paint_box(side * 3, side * 3, -4, 4, 4, 5, M["brown_hi"])
    cp.paint_box(side * 3, side * 3, -4, 4, 0, 0, M["brown_deep"])
    # Crisp bright yellow square latch button on flap (matches side.png & iso.png!)
    cp.box(side * 3, side * 3, -1, 1, 1, 2, M["yellow_bright"])
    cp.set(side * 3, 0, 1, M["yellow_shd"])
    parts.append(cp)

    return parts


# ============================================================================
# HEAVY INDUSTRIAL BOOT (with exact 45-deg instep & toe-cap slopes!)
# Parented to Boot_R/L bone head at (s*11, 0.2, 22) -> local z = 0 is wz 22, z = -22 is ground!
# ============================================================================
def _build_boot_side(side: int) -> list[VoxelPart]:
    tag = "R" if side < 0 else "L"
    bt_bone = f"Boot_{tag}"
    parts: list[VoxelPart] = []

    b = VoxelPart(
        name=f"Boot_{tag}",
        bone=bt_bone,
        pivot=(0.5, 0.5, 0.0),  # z = -22 bottom face sits EXACTLY at -22 * VOX = ground!
        loc=(0.0, 0.0, 0.0),
        ao_strength=0.22,
    )

    # 1) Ankle shaft (lz = -10..+2 -> wz = 12..24)
    for lz in range(-10, 3):
        t = (lz + 10) / 12.0
        cy = lerp(0.0, 0.4, t)
        rx = 5.4 if lz <= -1 else 6.0
        ry = 5.9 if lz <= -2 else 6.2
        for x in range(-7, 8):
            for y in range(-7, 8):
                if (abs(x) / rx) ** 2.8 + (abs(y - cy) / ry) ** 2.8 <= 1.0:
                    if lz in (0, 1, 2):
                        # Bright yellow top ankle collar band!
                        col = M["yellow_bright"] if lz == 2 else M["yellow_hi"]
                        # Padded cream-tan front tongue tab (matches front.png & iso.png!)
                        if y < cy - 3.0 and abs(x) <= 3:
                            col = M["tan_hi"] if lz >= 1 else M["tan_mid"]
                    elif lz in (-5, -4) and y < cy - 3.2 and abs(x) <= 3:
                        col = M["yellow_bright"]  # front shin yellow accent bar
                    elif lz in (-10, -7, -2):
                        col = M["suit_deep"]
                    elif y > cy + 3.2 and abs(x) <= 2 and lz in (-6, -5):
                        col = M["brown_mid"]
                    else:
                        col = M["suit_dark"] if lz % 2 == 0 else M["suit_mid"]
                    b.set(x, y, lz, col)
    # Extra crisp tan padded tongue collar lip sticking 1 voxel proud in front
    b.box(-3, 3, -6, -5, 0, 2, M["tan_hi"])
    b.paint_box(-3, 3, -6, -6, 2, 2, M["tan_hi"])

    # 2) Lower boot body & squared industrial toe cap (lz = -18..-11 -> wz = 4..11)
    #    Use EXACT 45-degree wedges along the toe & instep ramp!
    for lz in range(-18, -10):
        # Smooth exact 1-per-step 45-deg instep slope from toe (lz=-15, y=-17) up to ankle (lz=-10, y=-7)
        if lz <= -15:
            y_front = -18
        elif lz == -14:
            y_front = -16
        elif lz == -13:
            y_front = -14
        elif lz == -12:
            y_front = -11
        else:
            y_front = -8
        y_back = 10 if lz <= -14 else (9 if lz == -13 else 7)
        half_w = 6.0 if lz <= -16 else (5.6 if lz <= -13 else 5.4)
        for y in range(y_front, y_back + 1):
            hw = half_w - (1.0 if y in (y_front, y_back) else 0.0)
            for x in range(-7, 8):
                if abs(x) <= hw:
                    if y <= -9:
                        # Grey steel toe cap + vivid yellow toe-top patch!
                        if lz == -18 and abs(x) >= hw - 1.2:
                            col = M["tan_mid"]
                        elif lz in (-14, -13) and -13 <= y <= -9 and abs(x) <= 3.2:
                            col = M["yellow_bright"]
                        elif lz >= -15:
                            col = M["metal_mid"] if y >= -16 else M["metal_dark"]
                        else:
                            col = M["metal_dark"] if y == y_front else M["suit_mid"]
                    elif y >= 5:
                        # Heel counter
                        if lz == -14 and y >= 9 and abs(x) <= 2:
                            col = M["yellow_bright"]  # crisp compact rear heel accent
                        elif lz in (-16, -15) and abs(x) >= hw - 1.2 and y >= 7:
                            col = M["yellow_hi"] if lz == -15 else M["brown_hi"]
                        elif lz == -18:
                            col = M["tan_mid"]
                        else:
                            col = M["brown_mid"] if y >= 7 else M["suit_dark"]
                    else:
                        # Midfoot / instep
                        if lz == -18:
                            col = M["tan_mid"]  # crisp tan lower foxing stripe
                        elif lz == -12 and y <= -7 and abs(x) <= 3:
                            col = M["yellow_bright"]
                        elif lz >= -13 and abs(x) <= 3 and y <= -5:
                            col = M["tan_hi"]
                        else:
                            col = M["metal_mid"] if lz == -16 else M["suit_mid"]
                    b.set(x, y, lz, col)

    # Exact 45-degree sloped front toe bumper & instep ramp (strictly 1 wedge per step, zero sawtooth!)
    for x in range(-4, 5):
        b.set(x, -18, -15, M["metal_dark"], W_X_NY_PZ)
        b.set(x, -17, -14, M["metal_mid"], W_X_NY_PZ)
        b.set(x, -15, -13, M["metal_hi"], W_X_NY_PZ)
        b.set(x, -13, -12, M["yellow_bright"] if abs(x) <= 2 else M["metal_mid"], W_X_NY_PZ)
        b.set(x, -12, -12, M["yellow_bright"] if abs(x) <= 2 else M["metal_hi"], CUBE)
        b.set(x, -10, -11, M["tan_hi"] if abs(x) <= 3 else M["suit_mid"], W_X_NY_PZ)
        b.set(x, -9, -11, M["tan_hi"] if abs(x) <= 3 else M["suit_mid"], CUBE)
        b.set(x, -7, -10, M["suit_dark"], W_X_NY_PZ)
        # Rear heel 45-deg bevel
        b.set(x, 10, -13, M["brown_mid"], W_X_PY_PZ)
        b.set(x, 8, -11, M["suit_dark"], W_X_PY_PZ)
    # 45-deg vertical front toe-box corner chamfers
    for lz in range(-18, -14):
        b.set(-5, -18, lz, M["metal_dark"], W_Z_NX_NY)
        b.set(5, -18, lz, M["metal_dark"], W_Z_PX_NY)
        b.set(-6, -17, lz, M["tan_mid"] if lz == -18 else M["metal_dark"], W_Z_NX_NY)
        b.set(6, -17, lz, M["tan_mid"] if lz == -18 else M["metal_dark"], W_Z_PX_NY)

    # 3) Heavy Lugged Treaded Rubber Sole (lz = -22..-19 -> wz = 0..3)
    for lz in range(-22, -18):
        for y in range(-19, 12):
            hw = 6.4
            if y in (-19, 11):
                hw = 4.6
            elif y in (-18, 10):
                hw = 5.6
            for x in range(-7, 8):
                if abs(x) <= hw:
                    if lz == -22:
                        # Crisp notched lugged tread on bottom row (matches side.png & iso.png!)
                        is_rim = abs(x) >= hw - 1.4 or y in (-19, 11)
                        is_arch = 0 <= y <= 3
                        if is_arch and is_rim:
                            continue
                        if is_rim and (y % 4 == 0) and y not in (-19, 11):
                            continue
                        col = M["sole_dark"]
                    elif lz == -21:
                        col = M["sole_mid"] if abs(x) >= hw - 1.5 else M["sole_dark"]
                    elif lz == -20:
                        col = M["sole_hi"] if abs(x) >= hw - 1.2 else M["sole_mid"]
                    else:
                        col = M["sole_mid"]
                    b.set(x, y, lz, col)
    # 45-deg front sole bumper corners
    for lz in range(-21, -18):
        b.set(-5, -19, lz, M["sole_mid"], W_Z_NX_NY)
        b.set(5, -19, lz, M["sole_mid"], W_Z_PX_NY)
    parts.append(b)

    # 4) Independent surface-wrapped diagonal brown leather instep strap + silver buckle!
    strap = VoxelPart(
        name=f"Boot_InstepStrap_{tag}",
        bone=bt_bone,
        pivot=(0.5, 0.5, 0.5),
        loc=(0.0, -8.3 * VOX, -11.6 * VOX),
        rot_deg=(38.0, 0.0, 0.0),  # slants cleanly along the 45-deg boot instep slope!
        ao_strength=0.18,
    )
    # U-shaped leather strap hugging cleanly across top & sides (ends tucked cleanly above sole!)
    strap.box(-6, 6, -1, 1, -1, 1, M["brown_hi"])
    strap.paint_box(-6, 6, -1, -1, -1, 1, M["brown_mid"])
    strap.paint_box(-6, 6, 1, 1, 1, 1, M["brown_hi"])
    strap.box(-6, -6, -1, 1, -5, -1, M["brown_dark"])
    strap.box(6, 6, -1, 1, -5, -1, M["brown_dark"])
    strap.paint_box(-6, -6, 0, 0, -4, -1, M["brown_mid"])
    strap.paint_box(6, 6, 0, 0, -4, -1, M["brown_mid"])
    # Silver buckle flush on outer side of instep strap
    strap.box(side * 6, side * 7, -1, 1, -3, -1, M["metal_bright"])
    strap.set(side * 7, 0, -2, M["brown_dark"])
    parts.append(strap)

    return parts


def build_limb_parts() -> list[VoxelPart]:
    parts: list[VoxelPart] = []
    for side in (-1, 1):
        parts.extend(_build_arm_side(side))
        parts.extend(_build_leg_side(side))
        parts.extend(_build_boot_side(side))
    return parts
