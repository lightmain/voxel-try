"""V7.2 Heavy industrial safety boots: deep-lugged sole with arch cutout,
stepped stone steel-toe cap, bright yellow toe & ankle bands, laced yellow tongue
with twin dark cross-straps, pale angled ankle support yoke, and front bone tongue block.
"""
from math import radians

from poly import Local, box, group, loft, oct_ring, strap_ring, taper_box


def build():
    group('06 | Boots')

    for s in (-1, 1):
        side = 'L' if s > 0 else 'R'
        bx = s * 12.6

        # --- 1. Heavy treaded outsole (z = 0.0 .. 4.6) with clear arch cutout (side_legs!) ---
        # Front forefoot lug teeth (touching z = 0.0)
        for ly in (-17.2, -13.4, -9.6, -5.8):
            box(f'Boot.{side} | lug F {ly:.0f}', (bx, ly, 1.0), (14.4, 2.5, 2.0), 'black', chamfer=0.12)
        # Rear heel block lugs (gap at y in [-4.5, +1.5] forms crisp arch notch!)
        for ly in (3.0, 6.8, 10.2):
            box(f'Boot.{side} | lug R {ly:.0f}', (bx, ly, 1.0), (14.4, 2.6, 2.0), 'black', chamfer=0.12)
        # Side outer bumper teeth flanking the toe & heel (gives blocky front_legs footprint!)
        for k in (-1, 1):
            for ly in (-15.0, -10.4, -5.8, 5.2, 9.2):
                box(f'Boot.{side} | side lug {k:+d} {ly:.0f}', (bx + k * 7.2, ly, 1.4),
                    (1.4, 3.0, 2.4), 'rubber', chamfer=0.10)

        # Continuous thick rubber midsole (z = 1.8 .. 4.8)
        box(f'Boot.{side} | midsole', (bx, -3.4, 3.3), (14.8, 29.8, 3.0), 'rubber', chamfer=0.22)
        # Front/side/rear stepped pale-stone & yellow bumper welt stripe (side_legs!)
        box(f'Boot.{side} | welt front', (bx, -16.8, 5.2), (14.0, 3.6, 1.6), 'rubber_lt', chamfer=0.12)
        box(f'Boot.{side} | welt yellow R', (bx, 11.2, 5.6), (13.4, 1.8, 2.0), 'yellow', chamfer=0.10)
        for k in (-1, 1):
            box(f'Boot.{side} | welt side y {k:+d}', (bx + k * 7.1, -11.0, 5.2), (1.0, 4.2, 1.5), 'yellow', chamfer=0.08)
            box(f'Boot.{side} | welt side s {k:+d}', (bx + k * 7.1, -3.0, 5.2), (1.0, 10.4, 1.5), 'stone', chamfer=0.08)
            box(f'Boot.{side} | welt side b {k:+d}', (bx + k * 7.1, 6.2, 5.2), (1.0, 7.6, 1.6), 'stone_lt', chamfer=0.08)

        # --- 2. Chunky lower boot upper & iconic stepped steel-toe cap ---
        taper_box(f'Boot.{side} | upper base', (bx, -3.4, 7.6), (14.2, 27.6), (13.2, 24.4), 5.8,
                  'coal', chamfer=0.26)
        # Front wide armored toe bumper + stepped pale-stone steel-toe top plate (front_legs & iso_lower!)
        taper_box(f'Boot.{side} | toe shell', (bx, -14.2, 7.2), (13.4, 8.6), (12.0, 7.2), 5.0,
                  'cloth_dk', chamfer=0.22)
        taper_box(f'Boot.{side} | toe cap', (bx, -14.0, 9.8), (10.6, 6.4), (9.2, 4.8), 1.8,
                  'stone_lt', chamfer=0.16)
        box(f'Boot.{side} | toe lip', (bx, -17.6, 7.2), (10.8, 1.8, 3.6), 'cloth_lt', chamfer=0.14)
        # Signature bold bright-yellow horizontal stripe directly behind the stone toe cap!
        taper_box(f'Boot.{side} | toe yellow', (bx, -9.8, 10.6), (12.4, 3.6), (11.6, 3.2), 2.4,
                  'yellow', chamfer=0.16, rot=(radians(-12), 0, 0))

        # --- 3. Sloped instep, bright yellow tongue & twin dark cross-straps ---
        taper_box(f'Boot.{side} | instep slope', (bx, -4.6, 12.6), (12.0, 10.4), (10.6, 7.4), 5.2,
                  'cloth', chamfer=0.22, rot=(radians(-18), 0, 0))
        # Yellow ribbed tongue peeking boldly through the dark lacing straps
        box(f'Boot.{side} | tongue yellow 1', (bx, -7.8, 13.0), (7.8, 2.8, 2.2), 'yellow', chamfer=0.12,
            rot=(radians(-28), 0, 0))
        box(f'Boot.{side} | tongue yellow 2', (bx, -6.4, 15.6), (7.6, 2.8, 2.4), 'yellow', chamfer=0.12,
            rot=(radians(-22), 0, 0))
        box(f'Boot.{side} | tongue yellow 3', (bx, -5.6, 18.2), (7.2, 2.4, 2.0), 'gold', chamfer=0.10)
        # Twin dark armored lacing cross-straps + metallic side eyelets
        for sy, sz, srx in ((-8.6, 12.2, -32), (-7.0, 14.8, -26)):
            box(f'Boot.{side} | lace strap {sz:.0f}', (bx, sy, sz), (10.6, 2.0, 1.5), 'rubber', chamfer=0.10,
                rot=(radians(srx), 0, 0))
            for k in (-1, 1):
                box(f'Boot.{side} | eyelet {k:+d} {sz:.0f}', (bx + k * 4.8, sy + 0.4, sz),
                    (1.4, 1.8, 1.7), 'stone_lt', chamfer=0.06, rot=(radians(srx), 0, 0))

        # Side diagonal pale-bone Y-shaped ankle support brace hugged tightly against boot shaft
        for k in (-1, 1):
            q = Local(k, (k * bx + 6.0, 1.2, 11.4))
            q.box('yoke diag', (0.0, -3.0, 1.2), (1.2, 8.2, 2.1), 'bone', chamfer=0.10,
                  rot=(radians(38), 0, 0))
            q.box('yoke rear', (0.0, 2.8, -0.4), (1.2, 5.8, 2.1), 'bone_dk', chamfer=0.10,
                  rot=(radians(-26), 0, 0))
            q.box('yoke rivet', (0.5, 0.2, -1.0), (0.7, 1.6, 1.6), 'steel', chamfer=0.05)

        # Heel counter armor (back_legs!)
        box(f'Boot.{side} | heel block', (bx, 9.6, 8.4), (13.2, 4.4, 6.2), 'cloth_dk', chamfer=0.22)
        box(f'Boot.{side} | heel ridge', (bx, 10.6, 12.4), (9.8, 3.4, 3.8), 'cloth_lt', chamfer=0.18)
        box(f'Boot.{side} | heel tab',   (bx, 10.8, 15.8), (4.6, 2.2, 3.2), 'stone', chamfer=0.12)
        box(f'Boot.{side} | heel loop',  (bx, 11.6, 15.8), (2.6, 0.9, 1.6), 'yellow', chamfer=0.06)

        # --- 4. Faceted ankle shaft, mid strap & bright-yellow collar with front bone guard ---
        loft(f'Boot.{side} | shaft', [
            oct_ring(bx, 1.8, 10.5, 6.7, 7.8, sides=10, squareness=0.76),
            oct_ring(bx, 1.8, 16.5, 6.6, 7.4, sides=10, squareness=0.76),
            oct_ring(bx, 1.6, 23.8, 6.9, 7.5, sides=10, squareness=0.76),
        ], 'coal')

        # Mid-shaft cinched dark strap (z=16.6..20.0) + small side yellow latch
        ms_lo = oct_ring(bx, 1.7, 16.6, 6.6, 7.4, sides=10, squareness=0.76)
        ms_hi = oct_ring(bx, 1.7, 19.8, 6.7, 7.4, sides=10, squareness=0.76)
        strap_ring(f'Boot.{side} | mid strap', ms_lo, ms_hi, 1.05, 'cloth_lt')
        box(f'Boot.{side} | mid front tab', (bx, -6.2, 18.4), (4.8, 1.6, 2.8), 'coal', chamfer=0.10)
        box(f'Boot.{side} | mid front y',   (bx, -6.9, 18.2), (3.4, 0.7, 1.2), 'yellow', chamfer=0.05)
        for k in (-1, 1):
            box(f'Boot.{side} | mid buckle {k:+d}', (bx + k * 7.5, -0.4, 18.2), (1.3, 3.4, 3.0), 'steel_dk', chamfer=0.08)
            box(f'Boot.{side} | mid dot {k:+d}',    (bx + k * 8.1, -0.4, 18.2), (0.6, 1.4, 1.2), 'yellow', chamfer=0.04)

        # Iconic thick bright-yellow ankle collar ring (z=21.2..24.6)
        yc_lo = oct_ring(bx, 1.6, 21.4, 6.8, 7.5, sides=10, squareness=0.76)
        yc_hi = oct_ring(bx, 1.6, 24.6, 6.9, 7.5, sides=10, squareness=0.76)
        strap_ring(f'Boot.{side} | yellow collar', yc_lo, yc_hi, 1.25, 'yellow')

        # Distinctive pale-bone rectangular shin-tongue guard overlapping the front yellow collar!
        box(f'Boot.{side} | collar guard', (bx, -6.2, 23.8), (6.8, 2.8, 4.2), 'bone_lt', chamfer=0.16)
        box(f'Boot.{side} | guard top',    (bx, -6.2, 25.4), (5.8, 2.2, 1.4), 'bone', chamfer=0.10)
