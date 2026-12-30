"""V7.2 Torso: work jacket sides, sculpted dark tactical vest, thick MOLLE shoulder
harness with buckles, stepped ivory upper chest plate, signature bright-yellow
chest control box, asymmetric side chest modules, brown utility belt & pouches.
"""
from math import radians

from poly import Local, box, buckle, group, loft, oct_ring, pouch, strap_ring, taper_box


def build():
    group('02 | Torso & Vest')

    # --- 1. Inner workwear torso & exposed yellow/white side jacket panels ---
    # Deep charcoal core (waist to shoulders)
    loft('Torso | inner core', [
        oct_ring(0, 0.4, 100.0, 15.6, 11.4, sides=12, squareness=0.78),
        oct_ring(0, 0.3, 110.0, 16.0, 11.8, sides=12, squareness=0.78),
        oct_ring(0, 0.2, 122.0, 17.6, 12.8, sides=12, squareness=0.76),
        oct_ring(0, 0.2, 134.0, 19.6, 13.4, sides=12, squareness=0.76),
        oct_ring(0, 0.3, 144.0, 19.2, 12.4, sides=12, squareness=0.76),
        oct_ring(0, 0.5, 148.5, 11.4, 8.2,  sides=12, squareness=0.80),
    ], 'coal')

    # Exposed yellow jacket shoulders & upper rib gussets (visible in front_torso & side_torso!)
    for s in (-1, 1):
        # Upper shoulder yellow slope cleanly tucked between harness straps and sleeve
        taper_box(f'Jacket | shoulder {s:+d}', (s * 15.0, 0.3, 143.0),
                  (9.2, 18.0), (7.0, 14.8), 7.2, 'gold', chamfer=0.20,
                  rot=(0, radians(s * 12), 0))
        # Side chest yellow + white reflective band strips showing between vest plate and back pack
        box(f'Jacket | rib yellow hi {s:+d}', (s * 14.8, -4.6, 131.5), (5.2, 11.2, 7.6), 'gold', chamfer=0.18)
        box(f'Jacket | rib white {s:+d}',     (s * 15.2, -4.2, 124.2), (5.0, 11.6, 6.2), 'white', chamfer=0.18)
        box(f'Jacket | rib yellow lo {s:+d}', (s * 14.4, -4.6, 118.4), (4.8, 11.2, 5.2), 'gold_lt', chamfer=0.16)
        # Subtle white accent block on front-side rib (seen in front_torso)
        box(f'Jacket | rib patch {s:+d}',     (s * 13.2, -10.8, 123.5), (3.4, 2.8, 4.8), 'white_dk', chamfer=0.12)

    # --- 2. Dark tactical vest belly, vertical placket & side cummerbund ---
    box('Vest | lower front', (0, -11.4, 113.6), (26.4, 4.6, 12.6), 'coal', chamfer=0.22)
    box('Vest | center placket', (0, -13.6, 113.6), (3.6, 1.4, 12.6), 'cloth_lt', chamfer=0.12)
    box('Vest | center seam', (0, -14.2, 113.6), (0.8, 0.5, 12.4), 'black', chamfer=0.04)
    # Recessed dark backing plate behind chest rig
    box('Vest | upper backplate', (0, -11.8, 129.8), (24.6, 4.4, 22.8), 'slate', chamfer=0.22)
    for s in (-1, 1):
        # Side cummerbund horizontal compression strap with MOLLE ribs
        box(f'Vest | side band {s:+d}', (s * 16.6, -0.5, 113.4), (3.8, 22.8, 5.4), 'coal', chamfer=0.18)
        for ry in (-6.5, -1.5, 3.5, 8.0):
            box(f'Vest | side rib {s:+d} {ry:.0f}', (s * 18.4, ry, 113.4), (0.8, 1.8, 4.8), 'rubber', chamfer=0.06)
        # Lower front side strap flaps
        box(f'Vest | belly flap {s:+d}', (s * 13.6, -12.6, 113.4), (7.6, 2.8, 5.2), 'rubber_lt', chamfer=0.16)
        box(f'Vest | upper flank {s:+d}', (s * 15.8, -8.8, 134.8), (3.6, 6.2, 10.2), 'coal', chamfer=0.16)

    # --- 3. Stepped light-ivory upper chest armor panel (z=133..143.5, snug up to collar!) ---
    box('Chest | ivory panel', (0, -13.8, 138.0), (16.0, 2.8, 10.4), 'ivory_dk', chamfer=0.18)
    box('Chest | ivory mid',   (0, -14.8, 138.2), (11.6, 1.6, 7.2), 'ivory_lt', chamfer=0.14)
    box('Chest | ivory slot',  (0, -15.5, 138.8), (6.4, 0.7, 1.4), 'stone_dk', chamfer=0.06)
    box('Chest | ivory bar',   (0, -15.5, 136.4), (7.8, 0.7, 1.0), 'stone', chamfer=0.05)
    box('Chest | ivory top',   (0, -12.6, 144.4), (12.8, 3.6, 3.6), 'coal', chamfer=0.14)
    # Flanking small grey vertical brackets next to ivory panel
    for s in (-1, 1):
        box(f'Chest | bracket {s:+d}', (s * 8.6, -14.1, 136.6), (2.2, 2.8, 7.6), 'steel_lt', chamfer=0.12)
        box(f'Chest | pin {s:+d}', (s * 8.6, -15.4, 138.8), (1.0, 0.7, 1.4), 'coal', chamfer=0.05)

    # --- 4. Signature bright-yellow chest control box (z=119.5..133.0, front_torso) ---
    # Deep shadow bezel behind box
    box('ChestBox | mount', (0, -14.4, 126.2), (13.4, 3.0, 13.6), 'slate', chamfer=0.18)
    # Main solid bright yellow industrial housing (with subtle top/bottom recessed trim)
    box('ChestBox | body', (0, -16.4, 126.2), (11.8, 4.0, 12.2), 'yellow', chamfer=0.22)
    box('ChestBox | bottom lip', (0, -16.4, 120.2), (11.6, 4.2, 1.4), 'gold_dk', chamfer=0.10)
    box('ChestBox | top lip', (0, -16.4, 132.0), (11.4, 4.1, 1.0), 'gold_lt', chamfer=0.08)
    # Compact bright glowing horizontal bar in upper-center of yellow box (matches front_torso!)
    box('ChestBox | lamp frame', (0, -18.3, 129.6), (5.0, 0.8, 2.4), 'gold_dk', chamfer=0.08)
    box('ChestBox | lamp', (0, -18.6, 129.6), (4.0, 0.7, 1.7), 'lamp', chamfer=0.06)
    # Center horizontal dark grey control strip / latch bar
    box('ChestBox | ctrl bar', (0.2, -18.5, 126.4), (7.6, 1.4, 3.2), 'steel_dk', chamfer=0.14)
    box('ChestBox | ctrl face', (-0.3, -19.1, 126.4), (5.2, 0.6, 1.8), 'coal', chamfer=0.06)
    box('ChestBox | ctrl btn', (2.9, -19.1, 126.4), (1.1, 0.7, 1.4), 'rubber', chamfer=0.05)
    # Left thin vertical metal latch rod on yellow face
    box('ChestBox | latch rod', (-4.2, -18.5, 125.6), (0.85, 0.9, 6.2), 'steel', chamfer=0.06)
    box('ChestBox | latch tab', (-4.2, -18.8, 126.8), (1.4, 0.8, 1.4), 'silver', chamfer=0.06)
    # Corner micro rivets
    for sx in (-4.8, 4.8):
        for sz in (121.6, 130.8):
            box(f'ChestBox | rivet {sx:.0f} {sz:.0f}', (sx, -18.4, sz), (0.65, 0.45, 0.65), 'gold_dk', chamfer=0.04)

    # --- 5. Asymmetric flanking vertical modules beside the yellow chest box ---
    # Viewer's left (character right, x < 0): narrow cool-grey/silver radio/sensor pod
    box('ChestMod.R | base', (-9.2, -14.8, 126.2), (4.6, 3.8, 12.2), 'steel', chamfer=0.18)
    box('ChestMod.R | upper', (-9.2, -16.4, 129.0), (3.4, 1.8, 5.4), 'steel_lt', chamfer=0.14)
    box('ChestMod.R | lower', (-9.2, -16.0, 122.8), (3.8, 1.4, 4.2), 'slate', chamfer=0.12)
    box('ChestMod.R | rail', (-10.2, -17.0, 126.4), (1.0, 1.0, 8.2), 'silver', chamfer=0.06)
    box('ChestMod.R | top clip', (-9.2, -15.4, 133.2), (3.2, 2.4, 2.2), 'ivory_dk', chamfer=0.10)

    # Viewer's right (character left, x > 0): cool-grey & bright yellow banded module pod
    box('ChestMod.L | base', (9.2, -14.8, 126.2), (4.6, 3.8, 12.2), 'steel', chamfer=0.18)
    box('ChestMod.L | top', (9.2, -16.2, 130.4), (3.8, 1.8, 3.2), 'slate', chamfer=0.12)
    box('ChestMod.L | yellow', (9.2, -16.5, 126.8), (4.0, 1.9, 4.4), 'yellow', chamfer=0.14)
    box('ChestMod.L | white', (9.2, -16.5, 123.6), (3.6, 1.6, 2.0), 'ivory', chamfer=0.10)
    box('ChestMod.L | low', (9.2, -16.2, 121.2), (3.8, 1.5, 2.2), 'steel_lt', chamfer=0.10)

    # --- 6. Heavy sculpted MOLLE shoulder harness straps arcing front -> over shoulder -> back ---
    for s in (-1, 1):
        side = 'L' if s > 0 else 'R'
        # Vertical lower-to-upper front strap segments (slightly wider near shoulder, matching front_torso)
        strap_segs = [
            # (x, y, z, w, depth, h, rot_x_deg, rot_y_deg)
            (9.8,  -13.2, 113.0, 3.8, 2.4, 9.6,  0,  0),
            (10.6, -13.6, 120.4, 3.8, 2.6, 6.2,  4,  0),
            (11.6, -13.6, 135.8, 5.2, 3.4, 7.6, -10, s * -6),
            (12.2, -11.8, 142.8, 5.6, 4.0, 8.2, -26, s * -8),
            (12.4,  -6.8, 147.8, 5.8, 8.6, 4.0, -18, s * -4),
            (12.2,   0.8, 149.4, 5.8, 9.2, 4.0,   0, s * -4),
            (12.0,   8.4, 147.6, 5.8, 8.6, 4.0,  22, s * -4),
            (11.6,  12.8, 142.0, 5.4, 4.2, 8.4,  18, s * -6),
            (11.0,  13.8, 134.0, 4.8, 3.4, 9.6,   0,  0),
        ]
        for idx, (sx, sy, sz, sw, sd, sh, rx, ry) in enumerate(strap_segs):
            box(f'Harness.{side} | seg {idx}', (s * sx, sy, sz), (sw, sd, sh),
                'slate' if idx % 2 == 0 else 'coal', chamfer=0.16,
                rot=(radians(rx), radians(ry), 0))
        # Horizontal raised MOLLE webbing ribs over the shoulder arch
        for k, (my, mz, mrx) in enumerate([
            (-12.6, 141.0, -24), (-11.2, 144.6, -34), (-8.4, 147.6, -18),
            (-4.6, 149.6, -6), (-0.8, 150.6, 0), (3.0, 150.4, 6),
            (6.8, 149.0, 16), (10.0, 146.4, 28),
        ]):
            box(f'Harness.{side} | rib {k}', (s * 12.2, my, mz), (6.0, 1.5, 1.4),
                'rubber', chamfer=0.06, rot=(radians(mrx), radians(s * -5), 0))

        # Large upper 3-bar angled metallic adjuster buckle (z~139, front_torso)
        buckle(f'Harness.{side} | top buckle', (s * 11.8, -14.8, 139.2),
               5.2, 4.8, 1.4, 0.95, 'silver' if s > 0 else 'nickel',
               rot=(radians(-20), radians(s * -6), 0), pin=False)
        box(f'Harness.{side} | top bar', (s * 11.8, -15.3, 139.2), (4.6, 0.9, 0.95),
            'brass' if s < 0 else 'silver', chamfer=0.06, rot=(radians(-20), radians(s * -6), 0))

    # Asymmetric lower harness buckles (front_torso: R = bright silver box buckle, L = dark+brass clip)
    buckle('Harness.R | low buckle', (-9.8, -14.8, 114.6), 4.8, 5.4, 1.5, 1.0, 'silver', pin=False)
    box('Harness.R | low tab', (-9.8, -15.1, 115.2), (3.2, 1.1, 1.4), 'nickel', chamfer=0.06)
    box('Harness.R | low loop', (-6.0, -14.4, 114.6), (2.4, 1.4, 3.0), 'steel_lt', chamfer=0.08)

    box('Harness.L | low buckle', (9.8, -14.6, 114.6), (4.2, 2.2, 5.2), 'coal', chamfer=0.14)
    box('Harness.L | low clip', (9.8, -15.5, 114.6), (3.0, 0.9, 1.8), 'brass', chamfer=0.08)
    box('Harness.L | low loop', (6.4, -14.4, 114.6), (2.0, 1.2, 3.0), 'steel_dk', chamfer=0.08)

    # --- 7. Warm-brown utility belt, iconic silver pin buckle & tactical pouches ---
    b_lo = oct_ring(0, 0.4, 100.2, 16.0, 11.8, sides=12, squareness=0.78)
    b_hi = oct_ring(0, 0.4, 106.8, 16.0, 11.8, sides=12, squareness=0.78)
    strap_ring('Belt | leather strap', b_lo, b_hi, 1.9, 'leather')
    # Belt top & bottom stitched dark edge trims
    for tz in (100.4, 106.6):
        tl = oct_ring(0, 0.4, tz - 0.35, 16.0, 11.8, sides=12, squareness=0.78)
        th = oct_ring(0, 0.4, tz + 0.35, 16.0, 11.8, sides=12, squareness=0.78)
        strap_ring(f'Belt | edge {tz:.1f}', tl, th, 2.05, 'leather_dk')
    # Belt keeper loops next to central buckle
    for s in (-1, 1):
        box(f'Belt | keeper {s:+d}', (s * 4.8, -13.6, 103.5), (1.6, 2.2, 7.2), 'leather_dk', chamfer=0.08)

    # Central crisp hollow silver pin buckle
    buckle('Belt | main buckle', (0, -14.2, 103.5), 7.2, 6.2, 1.6, 1.15, 'silver', pin=True, tongue=True)
    box('Belt | leather tongue', (-0.6, -13.6, 103.5), (4.8, 1.2, 4.4), 'coal', chamfer=0.08)

    # Front left & right blocky utility pouches with yellow latches (front_torso)
    pouch('Belt | pouch front R', (-9.4, -14.0, 104.2), (6.0, 4.4, 9.2),
          'taupe', 'taupe_lt', 'yellow', rot=(0, 0, radians(-8)))
    pouch('Belt | pouch front L', (9.4, -14.0, 104.2), (6.0, 4.4, 9.2),
          'taupe', 'taupe_lt', 'yellow', rot=(0, 0, radians(8)))
    # Outer side hip pouches (slightly asymmetric per reference)
    pouch('Belt | pouch side R', (-15.4, -8.8, 103.8), (5.2, 4.8, 8.6),
          'coal', 'steel_dk', 'yellow', rot=(0, 0, radians(-46)))
    pouch('Belt | pouch side L', (15.2, -9.0, 103.6), (4.6, 4.4, 8.0),
          'coal', 'steel_dk', 'brass', rot=(0, 0, radians(46)))
    box('Belt | pouch hip R', (-17.2, -1.6, 103.4), (4.2, 7.4, 7.6), 'rubber_lt', chamfer=0.18)
    box('Belt | pouch hip L', (17.2, -1.6, 103.4), (4.2, 7.4, 7.6), 'rubber_lt', chamfer=0.18)
