"""Fuel tank, ribbed two-tier seat, yellow side panels, and tail/lights/license plate."""
from forge import (
    bar, box, chamfer_box, cyl, extrude_x, extrude_y, group, loft, rx,
)
from specs import SIDES, TOP_CASE_CENTER, TOP_CASE_SIZE


def _fuel_tank():
    group('09 Fuel tank')
    # Multi-station lofted tank profile from y=-38 (front) to y=+14 (seat join)
    # Matches the crisp stepped boxy yellow silhouette in ref_side.png & ref_iso.png!
    stations = [
        # (y, half_w_bot, half_w_mid, half_w_top, z_bot, z_mid, z_top)
        (-35.0, 10.5, 13.2,  9.8, 81.5, 92.5,  97.0),
        (-28.0, 13.2, 15.8, 12.2, 81.5, 98.5, 104.8),
        (-22.0, 13.6, 16.0, 12.6, 81.5, 99.5, 105.6),
        ( -8.0, 13.6, 16.0, 12.2, 81.5, 99.2, 105.4),
        (  1.0, 12.4, 14.4, 10.2, 80.5, 94.8, 100.8),
        (  8.5, 10.2, 11.8,  8.0, 78.5, 89.2,  94.0),
        ( 14.5,  8.6,  9.8,  6.4, 75.5, 84.5,  87.5),
    ]
    rings = []
    for y, wb, wm, wt, zb, zm, zt in stations:
        rings.append([
            (-wb, y, zb), (wb, y, zb),
            (wm, y, zb + 4.0), (wm, y, zm),
            (wt, y, zt), (-wt, y, zt),
            (-wm, y, zm), (-wm, y, zb + 4.0),
        ])
    loft('Tank | main shell', rings, 'yellow', smooth=False, caps=True)

    # Recessed dark lower trim & spine ridge
    box('Tank | lower keel', (0.0, -14.0, 79.5), (22.0, 44.0, 5.5), 'gun')
    box('Tank | rear lip', (0.0, 9.0, 77.5), (21.0, 10.0, 4.5), 'gold')
    # Center gunmetal filler cap & slight top raised spine strip
    chamfer_box('Tank | top crown strip', (0.0, -15.5, 105.8), (9.5, 17.0, 2.2), 'gold', chamfer=0.6)
    chamfer_box('Tank | filler cap', (0.0, -15.5, 106.8), (7.6, 7.6, 2.4), 'gun', chamfer=0.9)
    cyl('Tank | filler lock', (0.0, -15.5, 108.0), 1.8, 1.2, 'steel', axis=(0, 0, 1), n=8)

    # Flank details: ivory front transition wedge, subtle darker gold lower band, crisp stencil text
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        box(f'Tank | lower shade {tag}', (s * 14.4, -14.0, 82.8), (3.4, 41.0, 2.6), 'gold')
        box(f'Tank | upper shoulder {tag}', (s * 13.2, -16.0, 102.0), (4.6, 22.0, 2.2), 'yellow')
        # Ivory fairing wrap cheek overlapping front side of tank (ref_side.png)
        pts_wrap = [
            (-42.0, 96.5), (-26.5, 96.5), (-29.5, 86.5), (-37.0, 86.5), (-44.0, 81.5), (-48.0, 81.5),
        ]
        extrude_x(f'Tank | ivory cheek {tag}', pts_wrap, s * 11.5, s * 16.8, 'ivory')
        # Subtle rivet decals on ivory cheek (tank stencil text stamped razor-sharp in voxelize.py)
        box(f'Decal | cheek vent {tag}', (s * 16.9, -34.0, 92.5), (1.2, 5.4, 2.0), 'stone')
        box(f'Decal | cheek bolt {tag}', (s * 16.9, -41.5, 90.0), (1.2, 2.2, 2.2), 'gun')


def _seat():
    group('10 Seat')
    # Two-tier sculpted dark charcoal saddle (y=+11..+57)
    # Front lip kicks up against tank (z=89), dipped rider pan (z=81..86), rear bolster rises to z=93
    pts_side = [
        (11.5, 84.5), (14.5, 90.0), (18.5, 89.5), (21.5, 86.8),
        (39.0, 86.8), (43.5, 88.5), (49.5, 93.2), (55.5, 93.2),
        (57.5, 89.5), (56.5, 82.0), (49.0, 77.5), (20.0, 77.5), (12.0, 79.5),
    ]
    extrude_x('Seat | main pan', pts_side, -9.8, 9.8, 'coal')
    # Slightly narrower raised cushion top for rounded chamfered saddle feel
    pts_top = [
        (14.5, 88.5), (18.0, 90.5), (21.5, 87.8),
        (39.0, 87.8), (43.5, 89.5), (49.5, 94.2), (55.0, 94.2),
        (56.2, 91.5), (50.0, 86.0), (20.5, 84.0),
    ]
    extrude_x('Seat | cushion crown', pts_top, -7.8, 7.8, 'rubber')
    # Dark gunmetal base pan underneath joining frame
    box('Seat | base tray', (0.0, 35.0, 77.5), (17.5, 39.0, 4.2), 'gun')
    # Transverse ribbed pleats along the rider pan (prominent in ref_iso.png!)
    for k in range(6):
        vy = 23.0 + k * 3.2
        box(f'Seat | pleat {k}', (0.0, vy, 88.1), (15.2, 1.5, 1.6), 'sidewall')
    for k in range(3):
        vy = 43.0 + k * 3.0
        vz = 89.4 + k * 1.5
        box(f'Seat | rear pleat {k}', (0.0, vy, vz), (15.2, 1.6, 1.6), 'sidewall', rot=rx(28))


def _side_panels():
    group('11 Side panels')
    # Signature trapezoidal yellow under-seat fairing panels (ref_side.png!)
    pts_panel = [
        (19.0, 74.0), (47.5, 74.0), (47.5, 70.5), (30.5, 59.5), (22.0, 59.5), (17.5, 68.5),
    ]
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        extrude_x(f'Panel | underseat {tag}', pts_panel, s * 10.5, s * 15.6, 'yellow')
        # Subtle recessed border plate & dark ventilation groove
        pts_in = [
            (21.5, 72.0), (42.0, 72.0), (30.0, 62.0), (23.0, 62.0), (20.0, 68.0),
        ]
        extrude_x(f'Panel | inset {tag}', pts_in, s * 14.8, s * 16.0, 'gold')
        box(f'Decal | panel slit {tag}', (s * 16.1, 26.5, 71.2), (1.2, 9.5, 1.8), 'gun')
        box(f'Decal | panel bolt {tag}', (s * 16.1, 37.5, 70.2), (1.2, 2.2, 2.2), 'gun')
        # Forward small triangular connector bridge to frame under seat
        box(f'Panel | mount {tag}', (s * 10.0, 29.0, 68.0), (5.0, 18.0, 10.0), 'gun')


def _tail():
    group('12 Tail & lights')
    # Yellow upper tail cowl + top-case luggage rack plate (stays attached to chassis when top case moves!)
    ty, tz = TOP_CASE_CENTER[1], TOP_CASE_CENTER[2]
    tw, td, th = TOP_CASE_SIZE
    box('Tail | top rack plate', (0.0, ty, tz - th * 0.5 - 1.6), (tw - 6.0, td - 4.0, 4.4), 'gun')
    box('Tail | top rack rail L', (15.5, ty, tz - th * 0.5 - 2.6), (4.0, td - 2.0, 3.2), 'steel')
    box('Tail | top rack rail R', (-15.5, ty, tz - th * 0.5 - 2.6), (4.0, td - 2.0, 3.2), 'steel')
    box('Tail | yellow cowl', (0.0, 76.0, 85.0), (24.0, 44.0, 4.8), 'yellow')
    box('Tail | upper arch L', (11.8, 76.0, 82.0), (4.6, 44.0, 5.2), 'gold')
    box('Tail | upper arch R', (-11.8, 76.0, 82.0), (4.6, 44.0, 5.2), 'gold')
    # Dark tail fairing housing & under-fender spine
    box('Tail | rear housing', (0.0, 96.5, 78.5), (22.0, 10.0, 9.8), 'gun')
    box('Tail | undertray', (0.0, 72.0, 79.5), (20.0, 46.0, 5.5), 'slate')

    # Bright glowing RED taillight (2-row / twin bright LED bar matching ref_back.png!)
    box('Tail | brake bezel', (0.0, 101.0, 78.5), (17.0, 2.6, 6.8), 'sidewall')
    box('Lamp | taillight lens', (0.0, 102.0, 78.5), (14.4, 2.0, 4.8), 'tail')
    # Subtle lower red reflector bar below taillight
    box('Tail | reflector holder', (0.0, 100.2, 72.8), (11.0, 3.0, 3.4), 'gun')
    box('Decal | rear reflector', (0.0, 101.6, 72.8), (8.6, 1.4, 2.2), 'reflector')

    # Flanking glowing AMBER rear turn signals (ref_back.png!)
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        box(f'Tail | signal pod {tag}', (s * 14.5, 97.5, 76.8), (7.6, 6.6, 5.4), 'gun')
        box(f'Lamp | rear signal {tag}', (s * 14.8, 100.8, 76.8), (5.2, 1.8, 3.4), 'amber')
        # Small outer amber side dot visible in ref_side.png
        box(f'Lamp | rear signal side {tag}', (s * 18.2, 98.0, 76.8), (1.4, 3.0, 2.8), 'amber')

    # Angled ivory-white rectangular license plate & recessed dark mounting bracket
    bar('Tail | plate stay', (0.0, 95.0, 76.0), (0.0, 99.8, 65.0), 10.0, 3.6, 'gun')
    box('Tail | plate backing', (0.0, 102.0, 65.5), (19.6, 2.2, 10.6), 'gun', rot=rx(24))
    box('Tail | license plate', (0.0, 103.8, 66.0), (18.6, 2.4, 9.6), 'ivory', rot=rx(24))
    for sx in SIDES:
        for sz in (-1, 1):
            box(
                f'Decal | plate bolt {sx} {sz}',
                (sx * 7.2, 104.8 - sz * 1.1, 66.0 + sz * 2.8),
                (1.1, 1.1, 1.1), 'stone', rot=rx(24),
            )

    # Sturdy bridge tying inner rear splash fender directly into undertray (prevents fragment!)
    box('Tail | fender bridge', (0.0, 68.0, 74.0), (14.0, 18.0, 11.0), 'gun')

    # Curved dark inner rear wheel splash guard (hugging upper front arc of rear wheel)
    for k in range(-3, 5):
        from math import cos, degrees, sin
        a = k * 0.22 - 0.15
        ry_p = 72.0 - 36.2 * sin(a)
        rz_p = 32.5 + 36.2 * cos(a)
        box(f'Tail | inner fender {k}', (0.0, ry_p, rz_p), (20.4, 9.2, 2.8), 'gun', rot=rx(degrees(a)))


def build():
    _fuel_tank()
    _seat()
    _side_panels()
    _tail()
