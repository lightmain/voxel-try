"""V7.2 Head: stepped ribbed helmet, strapped headlamp, notched amber goggles,
exposed warm-brown cheeks/nape, twin two-tone angled respirator canisters,
and upturned V-front ivory collar. Matched closely to person.webp.
"""
from math import cos, radians, sin

from poly import Local, box, curved_plate, group, loft, oct_ring, prism, taper_box


def build():
    group('01 | Head & Helmet')

    # --- 1. Neck, exposed skin & thick upturned ivory V-collar ---
    loft('Neck | skin', [
        oct_ring(0, 1.0, 146.5, 7.6, 8.2, sides=10, squareness=0.86),
        oct_ring(0, 0.9, 151.0, 6.9, 7.5, sides=10, squareness=0.86),
        oct_ring(0, 0.7, 155.0, 6.7, 7.3, sides=10, squareness=0.86),
    ], 'skin_dk')
    # Dark inner throat shadow behind collar opening
    box('Neck | inner shadow', (0, -4.6, 148.8), (8.2, 4.2, 6.8), 'black', chamfer=0.2)

    # Thick slanted U-shaped upturned ivory collar (seamless wide overlapping segments, no bottom spikes)
    collar_pts = [
        (0,    9.4, 10.4, 148.6, 154.0, 'ivory'),
        (26,   9.4, 10.4, 148.4, 153.6, 'ivory'),
        (52,   9.5, 10.2, 148.0, 153.0, 'ivory_dk'),
        (78,   9.6, 10.0, 147.6, 152.2, 'ivory'),
        (104,  9.5,  9.8, 147.2, 151.4, 'ivory_dk'),
        (128,  9.0,  9.4, 146.8, 150.6, 'ivory_lt'),
        (146,  7.4,  9.0, 146.6, 149.8, 'ivory'),
    ]
    for a_deg, rx, ry, zb, zt, mat in collar_pts:
        signs = (1,) if a_deg == 0 else (-1, 1)
        for s in signs:
            a = radians(s * a_deg)
            cx = sin(a) * rx
            cy = 0.8 + cos(a) * ry
            h = zt - zb
            cz = (zb + zt) * 0.5
            box(f'Collar | seg {s:+d} {a_deg}', (cx, cy, cz), (5.8, 3.0, h),
                mat, chamfer=0.14, rot=(0, 0, -a))
            box(f'Collar | lip {s:+d} {a_deg}', (cx * 0.94, 0.8 + cos(a) * (ry - 1.0), zt - 0.35),
                (5.6, 1.4, 1.0), 'ivory_lt', chamfer=0.06, rot=(0, 0, -a))
    # Rear dark collar base trim
    box('Collar | rear trim', (0, 11.4, 149.2), (15.4, 2.2, 2.4), 'coal', chamfer=0.14)

    # --- 2. Cranium, exposed warm-brown cheeks, dark rear helmet liner ---
    loft('Head | face skin', [
        oct_ring(0, -1.6, 151.8, 7.6, 8.2, sides=12, squareness=0.84),
        oct_ring(0, -2.0, 156.5, 9.2, 9.6, sides=12, squareness=0.84),
        oct_ring(0, -1.6, 162.5, 9.7, 10.2, sides=12, squareness=0.84),
        oct_ring(0, -0.8, 167.5, 9.5, 10.4, sides=12, squareness=0.84),
    ], 'skin')

    # Dark stepped tactical liner / hair padding covering nape, temples & rear cranium
    loft('Head | dark liner', [
        oct_ring(0, 3.8, 153.8, 8.2, 7.8, sides=10, squareness=0.80),
        oct_ring(0, 4.2, 158.0, 9.6, 8.8, sides=10, squareness=0.78),
        oct_ring(0, 3.6, 163.5, 10.6, 9.8, sides=10, squareness=0.78),
        oct_ring(0, 2.2, 168.5, 10.8, 10.8, sides=10, squareness=0.78),
    ], 'rubber')
    # Chunky stepped occipital blocks seen in side_head.png behind ear cup
    box('Head | nape block 1', (0, 10.8, 159.2), (16.4, 5.4, 6.2), 'rubber', chamfer=0.18)
    box('Head | nape block 2', (0, 11.8, 156.2), (13.4, 4.2, 3.6), 'coal', chamfer=0.16)
    box('Head | nape strap', (0, 8.8, 155.2), (17.2, 4.6, 2.2), 'coal', chamfer=0.12)

    # --- 3. Wide stepped industrial helmet (width ~26.8 cm, depth ~28 cm, z=161.5..180) ---
    # Core inner dome
    loft('Helmet | core dome', [
        oct_ring(0, 1.4, 166.2, 12.2, 13.4, sides=12, squareness=0.76, back_scale=1.06),
        oct_ring(0, 1.4, 169.8, 12.5, 13.8, sides=12, squareness=0.76, back_scale=1.06),
        oct_ring(0, 1.3, 173.8, 11.4, 12.6, sides=12, squareness=0.76, back_scale=1.04),
        oct_ring(0, 1.2, 177.0, 9.2, 10.4, sides=12, squareness=0.78, back_scale=1.02),
        oct_ring(0, 1.2, 178.9, 6.0, 7.2, sides=12, squareness=0.80),
    ], 'ivory')

    # Stepped voxel-like horizontal armor bands & longitudinal stiffening ribs (signature iso_upper look!)
    # Lower wrap-around rim band (3-piece angled front brow so it hugs the head naturally)
    box('Helmet | front rim mid', (0, -11.4, 167.2), (16.4, 4.4, 2.5), 'ivory_dk', chamfer=0.16)
    box('Helmet | front rim under', (0, -11.6, 165.8), (15.4, 3.6, 1.2), 'stone', chamfer=0.10)
    for s in (-1, 1):
        box(f'Helmet | front rim side {s:+d}', (s * 9.8, -9.8, 167.2), (5.8, 4.2, 2.5), 'ivory_dk',
            chamfer=0.14, rot=(0, 0, radians(s * 28)))
    box('Helmet | rear drop main', (0, 11.8, 165.0), (22.8, 7.6, 7.2), 'ivory_dk', chamfer=0.20)
    box('Helmet | rear drop step', (0, 14.4, 164.0), (19.6, 3.2, 6.4), 'ivory', chamfer=0.18)
    box('Helmet | rear drop low', (0, 13.8, 161.6), (17.2, 3.6, 2.2), 'stone', chamfer=0.15)

    for s in (-1, 1):
        # Side brow rail above ear cutout (stepped double layer with crisp horizontal shadow groove)
        box(f'Helmet | side brow {s:+d}', (s * 12.2, -2.2, 168.4), (2.4, 14.2, 3.4), 'ivory', chamfer=0.16)
        box(f'Helmet | side brow low {s:+d}', (s * 12.6, -1.8, 166.8), (1.8, 13.0, 1.8), 'ivory_dk', chamfer=0.14)
        box(f'Helmet | side groove {s:+d}', (s * 11.8, 1.2, 170.3), (2.2, 19.6, 0.9), 'stone_dk', chamfer=0.06)
        # Stepped rear ear-flank drop (behind ear cup, z drops from 166.8 to 162.8)
        box(f'Helmet | flank drop {s:+d}', (s * 11.6, 8.8, 165.8), (3.4, 10.8, 6.8), 'ivory', chamfer=0.18)
        box(f'Helmet | flank drop trim {s:+d}', (s * 12.5, 9.6, 164.6), (1.8, 8.6, 4.8), 'ivory_lt', chamfer=0.14)
        box(f'Helmet | flank tab {s:+d}', (s * 12.8, 4.6, 164.8), (1.4, 2.8, 3.2), 'stone', chamfer=0.12)

        # Continuous longitudinal raised armor ribs on crown (smoothly curved, no floating stubs)
        for idx, (rx, z_off, y_len, mat_rib) in enumerate([
            (4.8, 177.1, 17.8, 'ivory_lt'),
            (8.0, 175.0, 18.8, 'ivory'),
            (10.4, 172.3, 19.6, 'ivory_lt'),
        ]):
            taper_box(f'Helmet | rib {s:+d} {idx}', (s * rx, 1.4, z_off),
                      (3.2, y_len), (2.6, y_len - 2.4), 2.1, mat_rib,
                      chamfer=0.12, rot=(0, radians(s * (14 + idx * 14)), 0))
            box(f'Helmet | rib front {s:+d} {idx}', (s * rx, -7.8 + idx * 0.3, z_off - 1.5),
                (2.9, 5.2, 2.0), 'ivory_dk', chamfer=0.10, rot=(radians(32), radians(s * (12 + idx * 12)), 0))
            box(f'Helmet | rib rear {s:+d} {idx}', (s * rx, 10.4 - idx * 0.2, z_off - 1.5),
                (2.9, 5.2, 2.1), 'ivory_dk', chamfer=0.10, rot=(radians(-34), radians(s * (12 + idx * 12)), 0))

        # Subtle transverse step blocks on side crown
        box(f'Helmet | crown plate {s:+d}', (s * 6.0, 1.6, 177.6), (4.8, 14.2, 1.3), 'ivory_lt',
            chamfer=0.10, rot=(0, radians(s * 18), 0))
        box(f'Helmet | side step mid {s:+d}', (s * 11.4, 1.2, 171.8), (2.2, 18.4, 2.3), 'ivory_lt', chamfer=0.12)

        # Flush recessed dark vent slots (crisp dark cutouts visible from front-3/4 and side)
        box(f'Helmet | vent front {s:+d}', (s * 10.55, -0.4, 174.1), (1.5, 5.2, 1.65), 'black', chamfer=0.06,
            rot=(0, radians(s * 28), 0))
        box(f'Helmet | vent rear {s:+d}', (s * 10.9, 8.6, 171.1), (1.5, 3.0, 1.65), 'black', chamfer=0.06,
            rot=(0, radians(s * 20), 0))

        # --- Ear cup / comms puck with 4-lug bone frame ---
        q = Local(s, (9.8, 0.8, 160.2))
        q.prism('Ear | outer frame', (0.4, 0, 0), 3.7, 2.4, 'bone', sides=8, chamfer=0.16, axis=(1, 0, 0))
        q.prism('Ear | inner pad', (1.2, 0, 0), 2.5, 1.6, 'taupe_dk', sides=8, chamfer=0.12, axis=(1, 0, 0))
        for ang in (45, 135, 225, 315):
            r = radians(ang)
            q.box(f'Ear | lug {ang}', (0.8, cos(r) * 3.3, sin(r) * 3.3), (1.8, 1.3, 1.3), 'bone_lt', chamfer=0.08)
        # Upper temple strap connecting ear cup into helmet liner
        q.box('Ear | upper mount', (-0.2, -1.6, 4.2), (2.4, 3.8, 4.2), 'rubber', chamfer=0.14)
        # Cheek/chin strap connecting ear cup forward-down to respirator canister
        q.box('Ear | chin strap', (-1.8, -5.2, -3.6), (2.2, 7.6, 2.6), 'coal', chamfer=0.12,
              rot=(radians(24), 0, radians(-32)))
        q.box('Ear | strap clip', (-1.0, -4.4, -3.2), (2.6, 2.2, 3.0), 'rubber_lt', chamfer=0.10,
              rot=(radians(24), 0, radians(-32)))

    # --- 4. Continuous raised yellow center crest stripe (7 tightly overlapped stepped segments) ---
    crest_segs = [
        ((0, -10.8, 174.4), (3.4, 4.6, 2.2), (48, 0, 0), 'gold'),
        ((0,  -7.8, 177.2), (3.6, 5.2, 2.2), (30, 0, 0), 'yellow'),
        ((0,  -3.6, 179.0), (3.6, 5.4, 2.1), (10, 0, 0), 'yellow'),
        ((0,   1.4, 179.5), (3.6, 6.2, 2.1), (0,  0, 0), 'yellow'),
        ((0,   6.4, 178.9), (3.6, 5.4, 2.1), (-14, 0, 0), 'yellow'),
        ((0,  10.8, 176.6), (3.6, 5.6, 2.2), (-36, 0, 0), 'gold'),
        ((0,  14.2, 171.8), (3.4, 2.4, 6.8), (-14, 0, 0), 'gold'),
        ((0,  15.6, 166.2), (3.4, 2.2, 5.4), (0,  0, 0), 'gold_dk'),
    ]
    for idx, (pos, sz, rot_d, mat) in enumerate(crest_segs):
        box(f'Helmet | crest {idx}', pos, sz, mat, chamfer=0.15,
            rot=tuple(radians(a) for a in rot_d))

    # --- 5. Forehead headlamp strap & glowing industrial lamp (front_head & side_head) ---
    # Two-tone strap (yellow next to lamp, black outer tension clips)
    for s in (-1, 1):
        box(f'Headlamp | band yellow {s:+d}', (s * 5.4, -12.6, 170.6), (4.6, 2.6, 2.6), 'yellow', chamfer=0.14,
            rot=(0, 0, radians(s * 12)))
        box(f'Headlamp | band black {s:+d}', (s * 9.0, -11.4, 170.6), (4.0, 2.8, 2.8), 'black', chamfer=0.14,
            rot=(0, 0, radians(s * 28)))
        box(f'Headlamp | band side {s:+d}', (s * 11.4, -8.8, 170.8), (2.2, 4.0, 2.4), 'coal', chamfer=0.12,
            rot=(0, 0, radians(s * 52)))
        box(f'Headlamp | side cheek {s:+d}', (s * 3.8, -13.6, 171.2), (1.3, 3.6, 4.8), 'stone', chamfer=0.12)

    box('Headlamp | housing', (0, -14.0, 171.4), (7.6, 4.0, 5.2), 'rubber', chamfer=0.20)
    box('Headlamp | top cap', (0, -13.2, 174.0), (6.4, 3.8, 1.4), 'stone_lt', chamfer=0.12)
    box('Headlamp | top knob', (0, -12.2, 175.6), (2.0, 1.8, 2.2), 'coal', chamfer=0.10)
    box('Headlamp | under lip', (0, -13.6, 168.5), (6.6, 3.2, 1.2), 'gold', chamfer=0.10)
    box('Headlamp | bezel', (0, -15.6, 171.4), (6.6, 1.2, 4.2), 'slate', chamfer=0.14)
    box('Headlamp | lens', (0, -16.0, 171.4), (5.2, 0.9, 3.2), 'lamp', chamfer=0.10)

    # --- 6. Wide wrap-around amber goggles with crisp full black frame & nose-bridge notch ---
    curved_plate('Goggles | lens full', (0, -2.6, 161.2), 9.65, 100, 6.0, 1.2, 'visor', segs=8)
    # Upper curved black brow frame standing proudly ahead of lens
    curved_plate('Goggles | top frame', (0, -2.6, 164.6), 9.95, 110, 1.8, 2.2, 'black', segs=8)
    for s in (-1, 1):
        # Lower outer black frame clearly proud of the curved lens
        box(f'Goggles | frame low {s:+d}', (s * 5.2, -11.55, 158.1), (6.0, 2.2, 1.4), 'black', chamfer=0.10,
            rot=(0, 0, radians(s * -24)))
        # Angled nose-notch bevel rail cleanly framing the respirator bridge
        box(f'Goggles | notch rail {s:+d}', (s * 2.1, -12.35, 159.4), (2.8, 1.8, 1.3), 'black', chamfer=0.08,
            rot=(0, radians(s * 40), radians(s * -10)))
        # Thick outer vertical temple frame
        box(f'Goggles | side frame {s:+d}', (s * 8.4, -7.8, 161.4), (2.1, 3.8, 7.0), 'black', chamfer=0.14,
            rot=(0, 0, radians(s * -38)))
        # Elastic goggle strap wrap to rear
        box(f'Goggles | strap {s:+d}', (s * 9.8, -3.4, 163.2), (1.6, 6.6, 3.4), 'rubber', chamfer=0.10)
    # Top nose-notch center horizontal bridge bar
    box('Goggles | notch top', (0, -12.6, 160.3), (2.4, 1.8, 1.1), 'black', chamfer=0.06)

    # --- 7. Sculpted respirator mask & twin two-tone angled octagonal canisters ---
    # Nose bridge wedge plugging cleanly into the goggle notch
    taper_box('Mask | nose bridge', (0, -11.8, 158.2), (6.8, 4.6), (3.8, 3.4), 4.8,
              'steel_dk', chamfer=0.22, rot=(radians(-12), 0, 0))
    taper_box('Mask | upper snout', (0, -12.2, 155.4), (7.6, 5.6), (6.4, 4.8), 4.6,
              'rubber_lt', chamfer=0.24)
    taper_box('Mask | chin block', (0, -10.8, 152.2), (7.8, 6.4), (8.8, 6.2), 3.4,
              'rubber', chamfer=0.22)
    # Central lower exhale valve with recessed dark grille
    prism('Mask | valve outer', (0, -14.4, 154.0), 2.9, 2.0, 'steel', sides=8, chamfer=0.16, axis=(0, -1, 0))
    prism('Mask | valve recess', (0, -15.2, 154.0), 2.0, 1.0, 'black', sides=8, chamfer=0.08, axis=(0, -1, 0))
    for gx in (-0.9, 0.0, 0.9):
        box(f'Mask | valve bar {gx:.1f}', (gx, -15.5, 154.0), (0.38, 0.6, 3.2), 'steel_dk', chamfer=0.04)
    # Side nose cheek vents
    for s in (-1, 1):
        box(f'Mask | cheek rib {s:+d}', (s * 3.4, -12.4, 156.4), (1.6, 3.0, 2.8), 'coal', chamfer=0.12,
            rot=(0, 0, radians(s * -24)))

    # Twin two-tone angled canisters: thick warm-ivory rear ring + dark-grey octagonal grilled cap
    for s in (-1, 1):
        q = Local(s, (6.5, -10.8, 154.6), (radians(5), 0, radians(-44)))
        q.prism('Filter | base mount', (0, 1.2, 0), 3.1, 2.0, 'rubber', sides=8, chamfer=0.14, axis=(0, -1, 0))
        # Iconic light ivory stepped collar on the inner/rear half
        q.prism('Filter | ivory ring', (0, -0.3, 0), 4.05, 2.6, 'ivory', sides=8, chamfer=0.18, axis=(0, -1, 0))
        q.prism('Filter | ivory step', (0, -1.5, 0), 3.75, 0.9, 'ivory_lt', sides=8, chamfer=0.12, axis=(0, -1, 0))
        # Four small recessed notch tabs around ivory ring
        for ang in (0, 90, 180, 270):
            r = radians(ang)
            q.box(f'Filter | lug {ang}', (cos(r) * 3.9, -0.3, sin(r) * 3.9), (0.9, 1.6, 0.9), 'stone', chamfer=0.06)
        # Dark grey octagonal filter cap + grille slats
        q.prism('Filter | cap outer', (0, -2.4, 0), 3.25, 1.5, 'steel_dk', sides=8, chamfer=0.16, axis=(0, -1, 0))
        q.prism('Filter | cap face', (0, -3.05, 0), 2.45, 0.7, 'coal', sides=8, chamfer=0.08, axis=(0, -1, 0))
        for k in (-1, 0, 1):
            q.box(f'Filter | slat {k}', (k * 0.95, -3.3, 0), (0.36, 0.5, 3.4), 'steel', chamfer=0.04)
        q.box('Filter | crossbar', (0, -3.3, 0), (3.4, 0.48, 0.42), 'steel', chamfer=0.04)
