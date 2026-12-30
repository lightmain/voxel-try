"""V7.2 Trousers, thigh straps, asymmetric tool holsters, angled 3-tier bone
kneepads, rear knee strap with silver buckle, and outer calf utility pods.

Crucial design goal: rich, chunky, deliberate low-poly folds (especially the
heavy bloused cuff stack above the boots) with ZERO noisy high-frequency clutter.
"""
from math import radians

from poly import Local, box, buckle, group, loft, oct_ring, pouch, prism, strap_ring, taper_box


def _leg_curve(s, z):
    """Interpolate (cx, cy, rx, ry, back_scale) matched to person.webp legs."""
    pts = [
        # (z, abs_x, y, rx, ry, back_scale)
        (23.5, 12.6,  1.6, 6.4, 6.8, 1.00),  # tucked tightly into boot collar
        (25.6, 12.6,  1.6, 8.2, 8.4, 1.06),  # sharp tuck step
        (28.4, 12.6,  1.5, 9.5, 9.6, 1.12),  # bold lower bloused fold above boot!
        (32.0, 12.5,  1.5, 9.2, 9.4, 1.14),  # upper bloused fold
        (34.8, 12.4,  1.4, 8.5, 8.8, 1.12),  # crease above blousing
        (40.5, 12.2,  1.4, 8.6, 9.2, 1.22),  # full muscular calf bulge (side_legs!)
        (46.8, 12.0,  1.1, 8.3, 8.9, 1.18),  # upper calf
        (51.8, 11.8,  0.6, 7.8, 8.2, 1.02),  # cinched under knee strap
        (56.2, 11.6,  0.4, 8.3, 8.7, 1.04),  # knee joint
        (61.0, 11.4,  0.2, 8.8, 9.2, 1.06),  # lower thigh
        (69.0, 11.0,  0.2, 9.1, 9.6, 1.06),  # mid thigh
        (77.5, 10.4,  0.3, 9.4, 10.0, 1.08), # upper thigh (under slanted strap)
        (84.5,  9.5,  0.4, 9.7, 10.6, 1.10), # hip/crotch junction
    ]
    if z <= pts[0][0]:
        _, ax, y, rx, ry, bs = pts[0]
        return s * ax, y, rx, ry, bs
    if z >= pts[-1][0]:
        _, ax, y, rx, ry, bs = pts[-1]
        return s * ax, y, rx, ry, bs
    for a, b in zip(pts, pts[1:]):
        if a[0] <= z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            vals = [u + (v - u) * t for u, v in zip(a[1:], b[1:])]
            return s * vals[0], vals[1], vals[2], vals[3], vals[4]
    return s * 11.5, 0.5, 8.6, 9.0, 1.05


def _leg_ring(s, z, sx=1.0, sy=1.0, tilt_y=0.0, tilt_x=0.0):
    cx, cy, rx, ry, bs = _leg_curve(s, z)
    return oct_ring(cx, cy, z, rx * sx, ry * sy, sides=10,
                    squareness=0.74, back_scale=bs, tilt_y=tilt_y, tilt_x=tilt_x)


def build():
    group('05 | Trousers & Gear')

    # --- 1. Pelvis / seat block with crisp fly placket & twin rear patch pockets ---
    loft('Trousers | pelvis', [
        oct_ring(0, 0.4, 82.8, 17.8, 11.2, sides=12, squareness=0.76, back_scale=1.08),
        oct_ring(0, 0.4, 89.5, 17.4, 11.5, sides=12, squareness=0.76, back_scale=1.10),
        oct_ring(0, 0.4, 96.5, 16.6, 11.7, sides=12, squareness=0.76, back_scale=1.06),
        oct_ring(0, 0.4, 102.5, 16.0, 11.6, sides=12, squareness=0.78),
    ], 'cloth')
    # Front fly placket & center crotch shadow
    box('Trousers | fly', (0, -11.3, 92.8), (3.0, 1.4, 12.6), 'cloth_lt', chamfer=0.14)
    box('Trousers | fly seam', (1.2, -11.9, 92.8), (0.6, 0.5, 12.4), 'cloth_dk', chamfer=0.04)
    box('Trousers | waist band', (0, -11.2, 99.2), (16.4, 1.2, 2.2), 'cloth_lt', chamfer=0.10)
    # Rear flat patch pockets (back_legs)
    for s in (-1, 1):
        box(f'Trousers | rear pocket {s:+d}', (s * 9.8, 12.2, 94.2), (9.2, 1.8, 8.8), 'cloth_lt', chamfer=0.16)
        box(f'Trousers | pocket welt {s:+d}', (s * 9.8, 12.9, 97.6), (8.8, 0.9, 1.4), 'cloth_dk', chamfer=0.08)

    for s in (-1, 1):
        side = 'L' if s > 0 else 'R'

        # --- 2. Clean, chunky, flat-shaded trouser legs with deliberate cuff blousing ---
        # Upper thigh to knee (clean vertical/faceted panels, zero noisy clutter)
        loft(f'Trousers.{side} | thigh', [
            _leg_ring(s, 84.5, 1.00, 1.00),
            _leg_ring(s, 77.5, 0.99, 0.99, tilt_x=s * 0.06),
            _leg_ring(s, 69.0, 1.01, 1.00, tilt_y=0.06),
            _leg_ring(s, 61.0, 1.00, 1.02, tilt_y=-0.05),
            _leg_ring(s, 56.2, 0.98, 1.00),
            _leg_ring(s, 51.8, 0.96, 0.98),
        ], 'cloth')

        # Lower shin & full calf bulge
        loft(f'Trousers.{side} | shin', [
            _leg_ring(s, 52.0, 0.97, 0.99),
            _leg_ring(s, 46.8, 1.01, 1.02, tilt_y=0.08),
            _leg_ring(s, 40.5, 1.03, 1.04, tilt_y=0.06),
            _leg_ring(s, 34.6, 0.97, 0.98, tilt_y=-0.06),
        ], 'cloth')

        # Heavy bloused cuff stack directly above the boot collar (signature silhouette!)
        loft(f'Trousers.{side} | blousing hi', [
            _leg_ring(s, 35.0, 0.99, 1.00, tilt_y=-0.04),
            _leg_ring(s, 32.2, 1.06, 1.06, tilt_y=0.10),
            _leg_ring(s, 30.2, 0.99, 1.00, tilt_y=-0.08),
        ], 'cloth_lt')
        loft(f'Trousers.{side} | blousing lo', [
            _leg_ring(s, 30.6, 1.01, 1.02, tilt_y=-0.06),
            _leg_ring(s, 28.0, 1.07, 1.07, tilt_y=0.10),
            _leg_ring(s, 25.4, 0.98, 0.98),
            _leg_ring(s, 23.5, 0.98, 0.98),
        ], 'cloth')

        # Remove intersecting flat thigh plate; clean 10-sided faceted thigh reads much sharper.

        # --- 3. Slanted warm-brown thigh suspension strap (low inner -> high outer!) ---
        # Positive tilt_x for s=+1 raises z when dx > 0 (outer); for s=-1, negative tilt_x raises outer!
        st_lo = _leg_ring(s, 77.2, 1.00, 1.00, tilt_x=s * 0.22)
        st_hi = _leg_ring(s, 81.2, 1.00, 1.00, tilt_x=s * 0.22)
        strap_ring(f'ThighStrap.{side} | band', st_lo, st_hi, 1.15, 'leather')
        # Front & rear large hollow brass rectangular buckles (front_legs & back_legs!)
        bcx, bcy, brx, bry, bbs = _leg_curve(s, 79.2)
        buckle(f'ThighStrap.{side} | front buckle', (bcx - s * 1.6, bcy - bry - 1.25, 79.0),
               3.6, 4.4, 1.2, 0.72, 'brass', rot=(0, radians(s * -12), radians(s * 6)), pin=True)
        buckle(f'ThighStrap.{side} | back buckle', (bcx - s * 1.4, bcy + bry * bbs + 1.25, 79.0),
               3.6, 4.4, 1.2, 0.72, 'brass', rot=(0, radians(s * -12), radians(180 + s * -6)), pin=True)

        # --- 4. Angled 3-tier bone-white industrial knee pad (front_legs, side_legs, iso_lower!) ---
        # Single wide dark-brown/grey cinch strap behind knee with prominent silver side buckle
        ks_lo = _leg_ring(s, 52.0, 1.00, 1.00)
        ks_hi = _leg_ring(s, 57.6, 1.00, 1.00)
        strap_ring(f'Knee.{side} | rear strap', ks_lo, ks_hi, 1.10, 'taupe_dk')
        # Secondary thin inner lower strap edge
        ks2_lo = _leg_ring(s, 53.6, 1.00, 1.00)
        ks2_hi = _leg_ring(s, 56.0, 1.00, 1.00)
        strap_ring(f'Knee.{side} | strap rib', ks2_lo, ks2_hi, 1.32, 'leather_dk')

        kx, ky, krx, kry, _ = _leg_curve(s, 54.8)
        # Iconic large silver outer side buckle on knee strap (side_legs!)
        buckle(f'Knee.{side} | side buckle', (kx + s * (krx + 1.35), ky - 0.6, 54.8),
               4.2, 5.4, 1.4, 0.85, 'silver', rot=(0, 0, radians(s * 90)), pin=True)

        # Angled knee pad assembly (tilted ~13 deg top-forward to hug the bent-looking knee!)
        kp = Local(s, (s * kx, ky - kry - 1.1, 53.6), (radians(-13), 0, radians(s * -4)))
        # Dark recessed backing shell
        kp.box('backing', (0.0, 0.8, 0.0), (12.8, 2.2, 16.2), 'coal', chamfer=0.20)
        # Top & bottom recessed stepped armor wings
        kp.box('wing top', (0.0, -0.4,  6.8), (8.8, 2.2, 3.8), 'bone_lt', chamfer=0.16)
        kp.box('wing bot', (0.0, -0.4, -7.2), (8.2, 2.2, 3.4), 'bone_dk', chamfer=0.16)
        # Left & right wrap-around stepped side flange cheeks
        kp.box('cheek in',  (-5.2, 0.4, -0.2), (3.2, 2.8, 12.2), 'bone_dk', chamfer=0.18, rot=(0, 0, radians(-18)))
        kp.box('cheek out', ( 5.2, 0.4, -0.2), (3.4, 2.8, 12.2), 'bone',    chamfer=0.18, rot=(0, 0, radians(18)))
        # Wide stepped main bone armor plate (upper half slightly brighter, lower half subtle step)
        kp.box('plate hi', (0.0, -1.6,  2.2), (10.6, 2.6, 7.6), 'bone_lt', chamfer=0.18)
        kp.box('plate lo', (0.0, -1.4, -3.4), (9.8,  2.4, 5.4), 'bone',    chamfer=0.18)
        # Subtle horizontal stepped crease groove across middle of knee shield
        kp.box('crease', (0.0, -2.75, -1.0), (9.8, 0.55, 0.7), 'stone_dk', chamfer=0.04)
        # Micro dark vent/rivet pinhole details (very crisp on front_legs & iso_lower!)
        for rx_, rz_ in ((-3.4, 4.4), (0.8, 4.6), (3.4, 4.4), (-3.0, -5.0), (3.0, -5.0)):
            kp.box(f'rivet {rx_:.0f} {rz_:.0f}', (rx_, -2.85, rz_), (0.75, 0.45, 0.75), 'coal', chamfer=0.04)

        # Outer calf dual-cell grey utility pod (side_legs & iso_lower, z=39..49)
        cx_, cy_, crx_, _, _ = _leg_curve(s, 44.2)
        cp = Local(s, (s * (cx_ + s * (crx_ + 1.8)), cy_ + 0.8, 44.2), (0, radians(-4), radians(90)))
        cp.pouch('pod main', (0.0, 0.0, 0.0), (5.6, 3.6, 9.8), 'steel_dk', 'steel', 'yellow')
        cp.box('pod mini', (3.6, 0.2, 1.2), (2.4, 3.0, 6.4), 'coal', chamfer=0.14)
        cp.box('pod mini lid', (3.6, -0.2, 3.6), (2.5, 3.4, 2.0), 'steel_lt', chamfer=0.10)
        cp.box('pod tube', (-3.4, 0.4, 3.8), (1.8, 2.2, 5.4), 'rubber_lt', chamfer=0.12)

    # --- 5. Asymmetric thigh tool holsters & tools (strictly matched to person.webp!) ---
    # A) Character RIGHT thigh (x < 0, viewer's LEFT in front view):
    #    - Prominent burnt-orange thick handle tool in front holster + metal head + hanger strap
    #    - Second taller burnt-orange dual-segment canister/tool hanging slightly further back
    rx, ry, rrx, rry, _ = _leg_curve(-1, 76.0)
    # Front-outer holster sleeve with orange-red tool (hanger anchored cleanly behind belt pouch)
    box('ToolR | front hanger', (-16.8, -8.0, 92.6), (2.0, 2.2, 16.0), 'leather_dk', chamfer=0.10,
        rot=(radians(8), radians(-14), 0))
    box('ToolR | front clip',   (-15.0, -9.8, 99.6), (2.4, 1.4, 2.2), 'brass', chamfer=0.08)
    box('ToolR | front sleeve', (-21.0, -7.8, 72.2), (4.6, 5.6, 13.8), 'steel_dk', chamfer=0.18,
        rot=(0, radians(-4), radians(-18)))
    box('ToolR | front trim',   (-21.6, -9.8, 74.0), (2.2, 2.2, 6.2), 'brass', chamfer=0.10,
        rot=(0, radians(-4), radians(-18)))
    # Bright orange-red chunky handle (front_legs!)
    box('ToolR | orange handle', (-20.4, -7.6, 82.0), (4.2, 4.6, 8.8), 'red', chamfer=0.20,
        rot=(0, radians(-8), radians(-18)))
    box('ToolR | orange rib',    (-20.8, -9.6, 82.2), (1.8, 1.2, 6.2), 'black', chamfer=0.06,
        rot=(0, radians(-8), radians(-18)))
    box('ToolR | metal head',    (-18.8, -7.8, 89.2), (2.4, 3.2, 6.6), 'silver', chamfer=0.12,
        rot=(0, radians(-20), radians(-18)))
    box('ToolR | head jaw',      (-17.8, -8.2, 93.4), (3.0, 2.6, 3.6), 'bone', chamfer=0.12,
        rot=(0, radians(-24), radians(-18)))

    # Outer/rear dual-segment orange-red cylinder tool (visible in both front & back views!)
    box('ToolR | rear sleeve', (-23.2, -0.2, 72.8), (4.8, 6.6, 14.2), 'steel', chamfer=0.18)
    box('ToolR | rear orange', (-23.6, -0.2, 83.4), (4.4, 5.4, 9.8), 'red_lt', chamfer=0.22)
    box('ToolR | rear band',   (-23.6, -0.2, 84.8), (4.6, 5.6, 1.4), 'red_dk', chamfer=0.08)
    box('ToolR | rear cap',    (-23.6, -0.2, 88.6), (3.4, 4.2, 1.6), 'coal', chamfer=0.10)
    # Companion grey rear-thigh vertical pouch on right leg (seen in back_legs)
    pouch('ToolR | back pouch', (-19.2, 8.6, 75.0), (6.0, 4.8, 14.2),
          'steel_dk', 'steel', 'yellow', rot=(0, 0, radians(162)))

    # Small upper hip orange flare/bottle on character right side-rear (back_legs: z=91..97)
    box('HipFlare.R | body', (-21.8, 4.8, 93.8), (4.0, 4.4, 7.6), 'red', chamfer=0.20)
    box('HipFlare.R | band', (-21.8, 4.8, 94.4), (4.2, 4.6, 1.2), 'black', chamfer=0.06)
    box('HipFlare.R | cap',  (-21.8, 4.8, 98.0), (2.8, 3.0, 1.6), 'coal', chamfer=0.10)

    # B) Character LEFT thigh (x > 0, viewer's RIGHT in front view, front/mid/back triple pouches!):
    # Upper-left side waist orange bottle (front_legs viewer's right, z=91..98)
    box('HipFlare.L | body', (21.6, -0.4, 94.2), (3.8, 4.2, 8.0), 'red', chamfer=0.20,
        rot=(0, radians(10), 0))
    box('HipFlare.L | cap',  (20.9, -0.4, 98.4), (2.4, 2.6, 1.6), 'black', chamfer=0.08,
        rot=(0, radians(10), 0))

    # Front vertical grey holster + tall silver/white flashlight & secondary white tube
    pouch('ToolL | front pouch', (20.4, -7.8, 74.6), (6.8, 5.4, 15.2),
          'steel', 'steel_lt', 'yellow', rot=(0, radians(4), radians(22)))
    box('ToolL | front hanger', (16.2, -8.0, 92.6), (2.0, 2.2, 16.0), 'leather_dk', chamfer=0.10,
        rot=(radians(8), radians(16), 0))
    box('ToolL | hanger clip',  (14.4, -9.8, 99.4), (2.4, 1.4, 2.2), 'yellow', chamfer=0.08)
    # Tall iconic silver/white scanner/flashlight sticking up out of front pouch
    prism('ToolL | scanner', (19.0, -7.8, 88.2), 1.65, 11.2, 'ivory_lt', sides=8, chamfer=0.14,
          axis=(-0.18, -0.04, 0.98))
    prism('ToolL | scanner top', (17.9, -8.0, 93.8), 1.75, 1.6, 'silver', sides=8, chamfer=0.10,
          axis=(-0.18, -0.04, 0.98))
    box('ToolL | scanner eye', (18.4, -9.4, 91.6), (1.0, 0.8, 1.8), 'black', chamfer=0.04)
    # Companion shorter bone tube + small yellow-top vial
    prism('ToolL | white tube', (22.0, -6.8, 85.4), 1.4, 6.2, 'ivory', sides=8, chamfer=0.10)
    box('ToolL | yellow cap', (23.6, -5.8, 83.6), (1.6, 1.6, 2.2), 'yellow', chamfer=0.06)

    # Middle outer grey tactical pouch (side_legs & iso_lower) with silver/yellow block inserts
    pouch('ToolL | mid pouch', (22.6, -0.6, 75.4), (6.6, 4.8, 14.4),
          'steel_dk', 'steel', 'yellow', rot=(0, radians(2), radians(84)))
    box('ToolL | mid insert 1', (22.2, -2.0, 84.4), (3.4, 3.0, 3.8), 'ivory_lt', chamfer=0.12)
    box('ToolL | mid insert 2', (22.2,  1.2, 84.2), (3.4, 3.0, 3.6), 'steel_lt', chamfer=0.12)
    box('ToolL | mid insert y', (23.6,  0.0, 83.6), (1.0, 3.2, 1.4), 'yellow', chamfer=0.05)

    # Rear outer grey tactical pouch (side_legs & back_legs)
    pouch('ToolL | rear pouch', (20.4, 7.6, 75.4), (7.4, 4.8, 14.4),
          'steel', 'steel_lt', 'yellow', rot=(0, 0, radians(142)))
