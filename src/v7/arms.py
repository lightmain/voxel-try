"""V7.2 Arms & Hands: bulky naturally flared sleeves with crisp stepped elbow folds,
layered shoulder armor plates with white/yellow ID stripe, flared dark gauntlet cuffs,
subtle exposed wrist skin, bone knuckle armor & articulated 3-segment curled fingers.
"""
from math import radians

from poly import Local, box, group, loft, oct_ring, strap_ring, taper_box


def _arm_curve(s, z):
    """Interpolate (cx, cy, rx, ry) matched to person.webp front & side profiles.

    Total width spans ~50 cm at shoulder, ~61 cm at elbow fold, ~63 cm at flared cuff.
    """
    pts = [
        # (z, abs_x, y, rx, ry)
        (88.5,  29.0, -0.8, 4.3, 4.6),   # bare wrist entry
        (90.5,  29.2, -0.7, 4.7, 5.0),   # wrist strap base
        (95.5,  28.8, -0.5, 5.1, 5.4),   # gauntlet mid
        (99.5,  28.4, -0.4, 5.8, 6.0),   # gauntlet flare top
        (100.8, 28.0, -0.3, 6.2, 6.4),   # lower white reflective band bottom
        (107.0, 26.8, -0.1, 5.9, 6.3),   # lower white band top / elbow crease
        (110.2, 26.0,  0.4, 6.8, 7.2),   # bold lower elbow fold bulge
        (114.2, 25.0,  0.9, 6.2, 6.6),   # sharp elbow fold tuck
        (117.6, 24.2,  0.7, 6.7, 7.1),   # upper elbow fold bulge
        (120.5, 23.6,  0.5, 6.1, 6.5),   # upper white band bottom
        (128.5, 22.4,  0.4, 6.3, 6.7),   # upper white band top
        (136.0, 21.6,  0.3, 6.6, 7.1),   # deltoid / under shoulder armor
        (141.5, 20.6,  0.3, 6.4, 6.8),   # shoulder top rounding
        (145.8, 17.6,  0.4, 4.2, 5.0),   # tucked into torso shoulder slope
    ]
    if z <= pts[0][0]:
        _, ax, y, rx, ry = pts[0]
        return s * ax, y, rx, ry
    if z >= pts[-1][0]:
        _, ax, y, rx, ry = pts[-1]
        return s * ax, y, rx, ry
    for a, b in zip(pts, pts[1:]):
        if a[0] <= z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            ax = a[1] + (b[1] - a[1]) * t
            y = a[2] + (b[2] - a[2]) * t
            rx = a[3] + (b[3] - a[3]) * t
            ry = a[4] + (b[4] - a[4]) * t
            return s * ax, y, rx, ry
    return s * 22.0, 0.3, 6.0, 6.4


def _arm_ring(s, z, scale_x=1.0, scale_y=1.0, tilt_y=0.0, tilt_x=0.0):
    cx, cy, rx, ry = _arm_curve(s, z)
    return oct_ring(cx, cy, z, rx * scale_x, ry * scale_y, sides=10,
                    squareness=0.76, tilt_y=tilt_y, tilt_x=tilt_x)


def build():
    group('04 | Arms & Hands')

    for s in (-1, 1):
        side = 'L' if s > 0 else 'R'

        # --- 1. Segmented faceted sleeve bands with deliberate blocky folds ---
        # Upper yellow shoulder & bicep
        loft(f'Sleeve.{side} | upper gold', [
            _arm_ring(s, 145.8, 1.00, 1.00),
            _arm_ring(s, 141.5, 1.02, 1.02, tilt_x=s * -0.10),
            _arm_ring(s, 136.0, 1.02, 1.02, tilt_x=s * -0.06),
            _arm_ring(s, 128.5, 0.99, 0.99, tilt_x=s * -0.08),
        ], 'gold')

        # Upper reflective silver-white band (slightly stepped outward like thick sewn tape)
        loft(f'Sleeve.{side} | band hi', [
            _arm_ring(s, 128.8, 1.03, 1.03, tilt_x=s * -0.08),
            _arm_ring(s, 124.5, 1.05, 1.04, tilt_x=s * -0.08),
            _arm_ring(s, 120.2, 1.03, 1.03, tilt_x=s * -0.08),
        ], 'white')

        # Elbow yellow section: two crisp stepped bloused folds (matches front_torso & side_torso!)
        loft(f'Sleeve.{side} | elbow gold hi', [
            _arm_ring(s, 120.5, 1.00, 1.00, tilt_x=s * -0.06),
            _arm_ring(s, 117.6, 1.06, 1.08, tilt_y=0.14, tilt_x=s * -0.12),
            _arm_ring(s, 114.2, 0.96, 0.98, tilt_y=-0.12, tilt_x=s * -0.06),
        ], 'gold')
        loft(f'Sleeve.{side} | elbow gold lo', [
            _arm_ring(s, 114.6, 0.99, 1.00, tilt_y=-0.10, tilt_x=s * -0.06),
            _arm_ring(s, 110.2, 1.07, 1.09, tilt_y=0.18, tilt_x=s * -0.14),
            _arm_ring(s, 106.6, 0.98, 1.00, tilt_x=s * -0.10),
        ], 'gold_lt')

        # Lower forearm reflective white band (slightly flared over dark gauntlet cuff)
        loft(f'Sleeve.{side} | band lo', [
            _arm_ring(s, 107.2, 1.03, 1.04, tilt_x=s * -0.10),
            _arm_ring(s, 103.8, 1.08, 1.08, tilt_x=s * -0.10),
            _arm_ring(s, 100.2, 1.09, 1.08, tilt_x=s * -0.10),
        ], 'white_lt')

        # --- 2. Heavy dark flared gauntlet cuff + cinched wrist strap ---
        # Upper wider stepped collar on gauntlet (z=96..101.2)
        strap_ring(f'Cuff.{side} | flare top',
                   _arm_ring(s, 96.2, 0.98, 0.98, tilt_x=s * -0.08),
                   _arm_ring(s, 100.8, 1.02, 1.02, tilt_x=s * -0.08),
                   1.35, 'cloth_dk')
        # Main forearm gauntlet sleeve (lowered to z=89.1 so only a subtle sliver of wrist shows)
        loft(f'Cuff.{side} | main', [
            _arm_ring(s, 89.1, 1.01, 1.01, tilt_x=s * -0.05),
            _arm_ring(s, 95.5, 1.05, 1.05, tilt_x=s * -0.08),
            _arm_ring(s, 97.5, 1.04, 1.04, tilt_x=s * -0.08),
        ], 'coal')
        # Cinched dark wrist strap with tiny brass accent bar (z=90.0..92.6)
        strap_ring(f'Cuff.{side} | wrist strap',
                   _arm_ring(s, 90.0, 1.01, 1.01, tilt_x=s * -0.04),
                   _arm_ring(s, 92.6, 1.01, 1.01, tilt_x=s * -0.04),
                   0.95, 'rubber_lt')
        wx_s, wy_s, wrx_s, _ = _arm_curve(s, 91.3)
        box(f'Cuff.{side} | wrist clip', (wx_s + s * (wrx_s + 0.95), wy_s - 0.6, 91.3),
            (0.9, 3.0, 1.3), 'brass', chamfer=0.06)

        # Subtle exposed sliver of warm-brown wrist skin between cuff and glove (~1.1 cm tall)
        loft(f'Hand.{side} | wrist skin', [
            _arm_ring(s, 87.6, 0.92, 0.92),
            _arm_ring(s, 89.5, 0.95, 0.95),
        ], 'skin')

        # --- 3. Layered faceted shoulder armor guard (side_torso & iso_upper!) ---
        strap_ring(f'Shoulder.{side} | strap',
                   _arm_ring(s, 130.6, 1.00, 1.00, tilt_x=s * -0.08),
                   _arm_ring(s, 133.2, 1.00, 1.00, tilt_x=s * -0.08),
                   0.95, 'rubber_lt')
        q = Local(s, (21.8, 0.3, 135.2), (0, radians(-9), 0))
        # Dark backing pad
        q.taper_box('base', (6.4, 0.0, 0.0), (2.2, 11.4), (2.0, 10.2), 11.8, 'slate', chamfer=0.18)
        # Main cool-steel outer frame shield
        q.box('frame top',   (7.5,  0.0,  4.4), (1.3, 10.2, 2.2), 'steel_lt', chamfer=0.14)
        q.box('frame bot',   (7.5,  0.0, -4.4), (1.4, 10.6, 2.4), 'steel', chamfer=0.14)
        q.box('frame front', (7.5, -4.2,  0.0), (1.3,  2.2, 10.6), 'steel_lt', chamfer=0.14)
        q.box('frame rear',  (7.5,  4.2,  0.0), (1.3,  2.2, 10.6), 'steel', chamfer=0.14)
        # Recessed inner plate + iconic white & yellow horizontal ID stripes (side_torso!)
        q.box('recess',      (7.2,  0.0,  0.0), (0.9,  7.4, 7.6), 'ivory_dk', chamfer=0.08)
        q.box('stripe white hi', (7.7, 0.0, 2.2), (0.7, 6.4, 1.6), 'ivory_lt', chamfer=0.06)
        q.box('stripe gold',     (7.8, -0.4, 0.5), (0.75, 5.4, 1.7), 'yellow', chamfer=0.06)
        q.box('stripe stone',    (7.7, 0.6, -1.3), (0.7, 5.6, 1.6), 'stone', chamfer=0.06)
        q.box('stripe white lo', (7.7, 0.0, -2.8), (0.7, 6.2, 1.3), 'ivory', chamfer=0.06)
        # Tiny corner fastener blocks
        for fy, fz in ((-4.2, -4.4), (4.2, -4.4), (-4.0, 4.4), (4.0, 4.4)):
            q.box(f'rivet {fy:.0f} {fz:.0f}', (8.1, fy, fz), (0.55, 0.9, 0.9), 'coal', chamfer=0.04)

        # --- 4. Tactical glove with stepped bone dorsal armor & 3-segment curled fingers ---
        wx, wy, _, _ = _arm_curve(s, 88.0)
        g = Local(s, (s * wx, wy, 88.0), (radians(4), radians(-6), 0))
        # Dark palm core & inner leather grip pad
        g.taper_box('palm', (0.0, -0.3, -4.2), (5.0, 8.6), (5.8, 8.0), 7.8, 'rubber_lt', chamfer=0.20)
        g.box('palm inner', (-2.4, -0.4, -4.4), (1.4, 7.4, 6.6), 'rubber', chamfer=0.14)

        # Stepped warm-bone dorsal knuckle shield (side_legs & iso_lower!)
        g.box('dorsal upper', (2.3, -0.3, -1.8), (2.2, 8.2, 3.0), 'bone_lt', chamfer=0.16)
        g.box('dorsal main',  (2.5, -0.3, -4.8), (2.4, 8.8, 3.6), 'bone', chamfer=0.18)
        g.box('dorsal knuckle', (2.6, -0.3, -7.2), (2.2, 9.0, 1.8), 'bone_lt', chamfer=0.14)
        # Subtle recessed vertical knuckle grooves (3 creases separating the 4 fingers)
        for gy in (-2.0, 0.0, 2.0):
            g.box(f'knuckle line {gy:.0f}', (3.5, gy - 0.2, -4.6), (0.5, 0.42, 6.6), 'bone_dk', chamfer=0.04)

        # Four distinct 3-segment naturally curled blocky fingers
        fingers = [
            # (fy, width, seg1_len, seg2_len, seg3_len, base_z)
            (-3.2, 1.85, 2.9, 2.2, 1.7, -8.2),  # index
            (-1.1, 1.90, 3.2, 2.4, 1.8, -8.4),  # middle
            ( 1.0, 1.82, 2.9, 2.2, 1.6, -8.3),  # ring
            ( 2.9, 1.65, 2.3, 1.8, 1.4, -8.0),  # pinky
        ]
        for idx, (fy, fw, l1, l2, l3, bz) in enumerate(fingers):
            # Proximal phalanx (slight inward curl 12 deg)
            g.box(f'f{idx}_1', (0.6, fy, bz - l1 * 0.45), (2.2, fw, l1), 'cloth_dk', chamfer=0.12,
                  rot=(0, radians(14), 0))
            # Knuckle armor cap on proximal segment
            g.box(f'f{idx}_cap', (1.7, fy, bz - 0.9), (0.7, fw * 0.85, 1.3), 'steel_dk', chamfer=0.06,
                  rot=(0, radians(14), 0))
            # Middle phalanx (curled 30 deg)
            p2x = 0.6 - 0.55
            p2z = bz - l1 - l2 * 0.36
            g.box(f'f{idx}_2', (p2x, fy, p2z), (1.95, fw * 0.92, l2), 'rubber_lt', chamfer=0.11,
                  rot=(0, radians(32), 0))
            # Distal fingertip (curled 46 deg)
            p3x = p2x - 0.95
            p3z = p2z - l2 * 0.52 - l3 * 0.30
            g.box(f'f{idx}_3', (p3x, fy, p3z), (1.7, fw * 0.85, l3), 'rubber', chamfer=0.10,
                  rot=(0, radians(46), 0))

        # Articulated 2-segment thumb angled forward & inward
        g.box('thumb_base', (-0.6, -4.4, -5.2), (2.8, 2.6, 3.4), 'cloth_dk', chamfer=0.14,
              rot=(radians(26), radians(16), 0))
        g.box('thumb_1', (-1.5, -5.6, -7.8), (2.4, 2.1, 2.8), 'rubber_lt', chamfer=0.12,
              rot=(radians(22), radians(28), 0))
        g.box('thumb_2', (-2.4, -6.2, -9.8), (2.0, 1.85, 2.1), 'rubber', chamfer=0.11,
              rot=(radians(12), radians(38), 0))
