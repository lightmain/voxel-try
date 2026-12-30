"""Front forks, triple clamps, hugger fender, headlight fairing, windshield, bars & mirrors."""
from math import cos, degrees, pi, radians, sin

from forge import (
    bar, box, chamfer_box, cyl, extrude_x, group, loft, rod, rx, ry, rz, tube,
)
from specs import (
    AXLE_Z, FORK_TOP_Y, FORK_TOP_Z, FORK_X, FRONT_Y, RAKE_DEG, SIDES,
    STEER_HEAD, STEER_OFFSET_Y, TIRE_R, fork_pt,
)


def _forks():
    group('13 Front forks & clamps')
    # Central steering stem (inserts inside frame head tube)
    stem_bot = (0.0, fork_pt(79.0)[1] + STEER_OFFSET_Y, 79.0)
    stem_top = (0.0, fork_pt(103.5)[1] + STEER_OFFSET_Y, 103.5)
    rod('Fork | steering stem', stem_bot, stem_top, 3.0, 'steel', n=14)
    cyl('Fork | stem top nut', (stem_top[0], stem_top[1] + 0.3, stem_top[2] + 1.0), 3.6, 2.6, 'silver', axis=(0, 28, 68.5), n=8)

    # Upper & lower gunmetal triple clamps linking left & right fork stanchions
    for label, z_c, h_c in (('lower', 80.5, 5.2), ('upper', 100.5, 4.8)):
        _, fy, fz = fork_pt(z_c)
        box(
            f'Fork | triple clamp {label}',
            (0.0, fy + 1.4, fz),
            (FORK_X * 2.0 + 7.4, 9.2, h_c),
            'gun',
            rot=rx(-RAKE_DEG),
        )
        # Warm stone/bronze lower clamp accent (ref_front.png!)
        if label == 'lower':
            box(
                'Fork | lower clamp trim',
                (0.0, fy - 2.6, fz),
                (FORK_X * 2.0 + 5.0, 2.6, 3.6),
                'stone',
                rot=rx(-RAKE_DEG),
            )

    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        # Upper inverted fork leg (z=80..104)
        rod(f'Fork | upper tube {tag}', fork_pt(79.0, s * FORK_X), fork_pt(104.5, s * FORK_X), 3.1, 'gun', n=16)
        cyl(f'Fork | top cap {tag}', fork_pt(105.0, s * FORK_X), 3.3, 2.2, 'silver', axis=(0, 28, 68.5), n=12)
        # Exposed stanchion tube (z=60..80)
        rod(f'Fork | stanchion {tag}', fork_pt(60.0, s * FORK_X), fork_pt(80.5, s * FORK_X), 2.55, 'slate', n=16)
        # Dust seal ring
        cyl(f'Fork | seal {tag}', fork_pt(62.5, s * FORK_X), 3.3, 2.4, 'gun', axis=(0, 28, 68.5), n=14)
        # Lower slider tube (z=32.5..62.5)
        rod(f'Fork | slider {tag}', fork_pt(32.5, s * FORK_X), fork_pt(62.5, s * FORK_X), 3.0, 'silver', n=16)

        # Signature armored lower fork guard shroud (ivory lower + yellow upper! ref_front & ref_side)
        bar(
            f'Fork | guard lower ivory {tag}',
            fork_pt(35.0, s * (FORK_X + 1.1)),
            fork_pt(53.0, s * (FORK_X + 1.1)),
            4.8, 7.6, 'ivory',
        )
        bar(
            f'Fork | guard upper yellow {tag}',
            fork_pt(51.5, s * (FORK_X + 1.2)),
            fork_pt(63.0, s * (FORK_X + 1.2)),
            5.0, 8.2, 'yellow',
        )
        # Top yellow collar cap on fork guard
        bar(
            f'Fork | guard collar {tag}',
            fork_pt(61.5, s * (FORK_X + 0.5)),
            fork_pt(65.0, s * (FORK_X + 0.5)),
            6.8, 8.0, 'ivory',
        )
        # Recessed dark vertical slot on fork guard side (ref_side.png!)
        bar(
            f'Decal | fork vent {tag}',
            fork_pt(43.0, s * (FORK_X + 3.6)),
            fork_pt(56.5, s * (FORK_X + 3.6)),
            1.4, 2.8, 'slate',
        )
        # Small stone/bone accent stripe inside ivory guard
        bar(
            f'Decal | fork accent {tag}',
            fork_pt(37.5, s * (FORK_X + 3.6)),
            fork_pt(42.0, s * (FORK_X + 3.6)),
            1.4, 3.4, 'gold',
        )
        # Chunky axle clamp foot & outer hex bolt
        chamfer_box(f'Fork | axle foot {tag}', (s * (FORK_X + 0.4), FRONT_Y, AXLE_Z), (6.0, 9.2, 9.2), 'gun', chamfer=1.4, rot=rx(-RAKE_DEG))
        cyl(f'Fork | axle cap {tag}', (s * (FORK_X + 3.2), FRONT_Y, AXLE_Z), 2.5, 2.2, 'silver', axis=(1, 0, 0), n=6)

        # Radial front brake caliper tucked behind lower fork leg (ref_side.png!)
        chamfer_box(f'Fork | caliper {tag}', (s * 10.6, FRONT_Y + 11.2, AXLE_Z + 3.5), (4.8, 8.0, 7.6), 'gun', chamfer=1.2)
        bar(f'Fork | caliper mount lo {tag}', (s * 12.2, FRONT_Y + 2.0, AXLE_Z + 1.0), (s * 11.2, FRONT_Y + 10.0, AXLE_Z + 2.0), 3.6, 4.2, 'gun')
        bar(f'Fork | caliper mount hi {tag}', fork_pt(40.0, s * 12.2), (s * 11.2, FRONT_Y + 10.0, AXLE_Z + 5.5), 3.4, 3.8, 'gun')
        box(f'Fork | caliper pad {tag}', (s * 13.0, FRONT_Y + 11.5, AXLE_Z + 3.5), (1.8, 3.6, 3.8), 'gold')
        # Front brake hose loop (1.3 cm radius so it stays 6-connected in voxels)
        tube(
            f'Fork | brake hose {tag}',
            [
                (s * 10.5, FRONT_Y + 14.0, AXLE_Z + 5.5),
                (s * 10.8, FRONT_Y + 18.0, AXLE_Z + 18.0),
                fork_pt(65.0, s * 10.4),
            ],
            1.3, 'gun', n=8,
        )


def _front_fender():
    group('14 Front fender')
    # Low off-road hugger fender arching closely over front tire (R = 35.8 cm)
    # 1. Ivory front-top arch (-18 deg to +32 deg)
    r_f = TIRE_R + 3.4
    for i in range(-3, 5):
        a = radians(i * 7.8)
        fy = FRONT_Y - r_f * sin(a)
        fz = AXLE_Z + r_f * cos(a)
        box(f'Fender | front arch {i + 3}', (0.0, fy, fz), (19.6, 6.4, 3.2), 'ivory', rot=rx(degrees(a)))
        for s in SIDES:
            box(f'Fender | front rim {i + 3} {"L" if s > 0 else "R"}', (s * 9.8, fy, fz - 0.6), (2.0, 6.2, 3.4), 'bone', rot=rx(degrees(a)))

    # Bright yellow rectangular inset stripe on top front of fender (prominent in ref_front & ref_iso!)
    for i in range(-1, 2):
        a = radians(i * 7.5 + 1.0)
        fy = FRONT_Y - (r_f + 1.1) * sin(a)
        fz = AXLE_Z + (r_f + 1.1) * cos(a)
        box(f'Decal | fender yellow {i + 1}', (0.0, fy, fz), (10.6, 5.2, 2.0), 'yellow', rot=rx(degrees(a)))

    # 2. Light silver/nickel rear splash-guard extension hugging behind front tire (-86 deg to -28 deg)
    # Note: a < 0 -> sin(a) < 0 -> y = FRONT_Y + r*|sin(a)| (BEHIND axle!)
    for i in range(4, 11):
        a = radians(-i * 7.8)
        fy = FRONT_Y - (r_f - 0.3) * sin(a)
        fz = AXLE_Z + (r_f - 0.3) * cos(a)
        box(f'Fender | rear splash {i}', (0.0, fy, fz), (19.0, 6.4, 3.0), 'nickel', rot=rx(degrees(a)))
        for s in SIDES:
            box(f'Fender | rear edge {i} {"L" if s > 0 else "R"}', (s * 9.6, fy, fz), (2.0, 6.2, 3.4), 'steel', rot=rx(degrees(a)))

    # Mounting bridges bolting fender solidly to both fork slider guards around z=61..63
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        bar(f'Fender | mount bridge {tag}', (s * 8.5, FRONT_Y + 12.0, 64.5), fork_pt(63.5, s * FORK_X), 5.0, 5.0, 'steel')
        # Small dark fender side bolt
        box(f'Decal | fender bolt {tag}', (s * 10.6, FRONT_Y + 16.0, 63.0), (1.4, 2.6, 2.2), 'gun')


def _headlight_fairing():
    group('15 Headlight & fairing')
    # Central boxy ivory headlight housing (x=±11.8, y=-66..-50, z=81.5..101.5)
    chamfer_box('Headlight | cowl', (0.0, -58.5, 91.5), (23.6, 15.5, 19.6), 'ivory', chamfer=2.2)
    # Warm stone/bone lower chin & top crown brow
    box('Headlight | chin', (0.0, -58.5, 81.2), (19.6, 13.5, 3.6), 'stone')
    box('Headlight | top brow', (0.0, -56.0, 102.0), (12.0, 10.5, 3.8), 'ivory')
    box('Headlight | brow accent', (0.0, -59.5, 102.2), (8.0, 4.0, 2.6), 'bone')
    # Recessed dark bezel + warm yellow 2-row x 3-cell glowing LED matrix (ref_front!)
    box('Headlight | bezel', (0.0, -65.6, 91.8), (19.4, 2.8, 12.8), 'gun')
    box('Headlight | inner gold', (0.0, -66.1, 91.8), (17.8, 2.2, 11.2), 'ochre')
    for row, vz in enumerate((89.3, 94.3)):
        for col, vx in enumerate((-5.6, 0.0, 5.6)):
            w_cell = 4.6 if col != 1 else 5.2
            box(f'Lamp | headlight {row}_{col}', (vx, -66.8, vz), (w_cell, 2.0, 3.8), 'lamp')
    # Mounting bridge tying headlight housing to front of triple clamps without slicing them!
    box('Headlight | mount block', (0.0, -52.5, 91.0), (22.0, 7.6, 15.0), 'gun')
    box('Headlight | mount stay lo', (0.0, -50.5, 82.0), (14.0, 6.0, 3.6), 'gun')
    box('Headlight | mount stay hi', (0.0, -49.5, 99.0), (14.0, 6.0, 3.6), 'gun')

    # Flanking side cheek pods + stacked upper auxiliary turn-signal lamps (ref_front & ref_iso!)
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        # Yellow collar tab right beside headlight housing (visible in ref_front!)
        box(f'Headlight | ear tab {tag}', (s * 12.6, -60.5, 92.0), (4.0, 7.6, 6.2), 'yellow')
        # Chunky ivory cheek wing shroud flanking the fork tubes
        chamfer_box(f'Fairing | cheek pod {tag}', (s * 19.8, -54.5, 91.5), (10.4, 14.0, 14.5), 'ivory', chamfer=1.6)
        box(f'Fairing | cheek inner {tag}', (s * 14.2, -52.5, 91.5), (7.6, 8.6, 11.5), 'stone')
        # Forward recessed dark fog-lamp housing + amber glowing lens (crisp bezel preserved!)
        box(f'Fairing | fog bezel {tag}', (s * 20.0, -61.2, 92.8), (6.4, 2.2, 6.4), 'gun')
        box(f'Lamp | fog {tag}', (s * 20.0, -61.8, 92.8), (3.4, 1.4, 3.4), 'amber')
        # Small yellow side marker near front-bottom of ivory pod (ref_side.png!)
        box(f'Fairing | side marker bezel {tag}', (s * 24.8, -57.5, 88.2), (1.8, 4.4, 3.8), 'gun')
        box(f'Lamp | side marker {tag}', (s * 25.1, -57.5, 88.2), (1.4, 2.6, 2.2), 'amber')
        box(f'Fairing | side vent {tag}', (s * 24.7, -51.5, 93.5), (1.6, 4.2, 3.2), 'stone')
        # Stacked upper square dark-grey auxiliary turn signal pod (ref_front.png!)
        box(f'Fairing | aux pod {tag}', (s * 20.0, -54.0, 102.2), (8.0, 8.4, 7.6), 'steel')
        box(f'Fairing | aux cap {tag}', (s * 20.0, -54.0, 105.6), (8.4, 8.6, 2.0), 'nickel')
        box(f'Fairing | aux bezel {tag}', (s * 20.0, -57.8, 102.2), (6.2, 1.8, 5.4), 'gun')
        box(f'Lamp | aux lamp {tag}', (s * 20.0, -58.2, 102.2), (3.4, 1.2, 3.0), 'amber')
        # Small rear bridge linking cheek pod to fork area (kept clear of tank)
        box(f'Fairing | rear bridge {tag}', (s * 17.0, -49.0, 92.0), (6.8, 6.8, 11.0), 'ivory')


def _windshield_dash():
    group('16 Windshield & dash')
    # Compact dark-grey digital instrument cluster nestled behind windscreen
    box('Dash | housing', (0.0, -45.5, 104.5), (15.5, 8.0, 6.8), 'gun', rot=rx(-38))
    box('Dash | mount', (0.0, -47.0, 100.5), (14.0, 7.5, 6.5), 'slate')
    box('Decal | dash screen', (0.0, -42.0, 105.8), (11.5, 1.4, 4.0), 'mirror', rot=rx(-38))

    # Angled translucent tinted polycarbonate windshield (y=-55,z=102 -> y=-34,z=125)
    # Tapered trapezoid lofted cleanly so it's ~2.6 cm thick (2 crisp voxels)
    stations = [
        (-54.8, 101.8, 10.6, 2.8),
        (-47.0, 110.5, 10.2, 2.8),
        (-38.0, 120.5,  9.4, 2.6),
        (-34.2, 124.8,  7.4, 2.4),
    ]
    rings = []
    # Normal roughly (0, -0.74, 0.67)
    ny, nz = -0.74, 0.67
    for y, z, hw, th in stations:
        ht = th * 0.5
        rings.append([
            (-hw, y - ny * ht, z - nz * ht),
            ( hw, y - ny * ht, z - nz * ht),
            ( hw, y + ny * ht, z + nz * ht),
            (-hw, y + ny * ht, z + nz * ht),
        ])
    loft('Windshield | glass', rings, 'windshield', smooth=False, caps=True)
    # Lower dark metallic mounting brackets & side spine struts
    box('Windshield | base bracket', (0.0, -52.5, 102.5), (18.6, 5.2, 4.6), 'steel', rot=rx(-42))
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        bar(f'Windshield | stay {tag}', (s * 9.0, -53.5, 102.5), (s * 8.4, -44.0, 113.0), 2.4, 3.0, 'steel')


def _handlebars():
    group('17 Handlebars & mirrors')
    # Bar riser clamps sitting on top triple clamp
    box('Bar | riser bridge', (0.0, -40.5, 104.5), (15.0, 6.2, 5.8), 'gun')
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        bar(f'Bar | riser {tag}', (s * 5.2, -40.5, 104.5), (s * 9.5, -35.0, 110.5), 3.6, 3.8, 'steel', pad=0.8)
    # Swept continuous tapered fatbar (thick enough to guarantee 6-connectivity in voxels)
    pts_bar = [
        (-41.5, -24.0, 116.0),
        (-28.0, -25.0, 116.0),
        (-18.5, -28.5, 115.5),
        (-10.5, -34.5, 110.5),
        (  0.0, -37.0, 109.5),
        ( 10.5, -34.5, 110.5),
        ( 18.5, -28.5, 115.5),
        ( 28.0, -25.0, 116.0),
        ( 41.5, -24.0, 116.0),
    ]
    tube('Bar | main tube', pts_bar, 1.85, 'silver', n=14)
    # Center crossbar brace for extra industrial sturdiness
    cyl('Bar | center pad', (0.0, -37.0, 109.5), 2.5, 10.0, 'gun', axis=(1, 0, 0), n=12)

    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        # Chunky dark switch pod (ref_back shows red kill/start buttons on both sides!)
        chamfer_box(f'Bar | switch pod {tag}', (s * 23.0, -26.2, 116.2), (7.6, 7.2, 7.6), 'gun', chamfer=1.1)
        box(f'Decal | switch red low {tag}', (s * 22.8, -22.6, 114.2), (2.4, 1.4, 2.0), 'red_btn')
        if s < 0:
            # Right pod has bigger red kill switch button above (ref_back.png!)
            box('Decal | switch red hi R', (-22.8, -22.6, 117.6), (2.6, 1.4, 2.4), 'red_btn')
        else:
            box('Decal | switch grey hi L', (22.8, -22.6, 117.6), (2.4, 1.4, 2.2), 'steel')

        # Thick rubber grip (x=±26.5..±39.5) + silver bar-end weight
        cyl(f'Bar | grip {tag}', (s * 33.2, -24.6, 116.0), 2.8, 13.0, 'coal', axis=(1, 0, 0), n=14)
        cyl(f'Bar | grip flange {tag}', (s * 27.2, -25.0, 116.0), 3.4, 1.6, 'rubber', axis=(1, 0, 0), n=14)
        cyl(f'Bar | end weight {tag}', (s * 40.8, -24.0, 116.0), 2.35, 3.2, 'steel', axis=(1, 0, 0), n=12)

        # Curved clutch/brake lever slightly below & in front of grip (2.2 cm thick so solid in voxels!)
        pts_lev = [
            (s * 23.5, -28.0, 114.2),
            (s * 27.5, -31.0, 113.0),
            (s * 34.5, -31.5, 112.5),
            (s * 39.5, -30.5, 111.8),
        ]
        tube(f'Bar | lever {tag}', pts_lev, 1.25, 'silver', n=10)
        box(f'Bar | lever perch {tag}', (s * 24.5, -28.2, 114.5), (3.6, 4.2, 3.6), 'gun')

        # Stepped angled mirror stalk rising from switch pod -> rectangular mirror head (top z = 138.0!)
        pts_stalk = [
            (s * 21.8, -26.5, 118.5),
            (s * 21.8, -26.8, 124.2),
            (s * 28.5, -26.2, 131.5),
            (s * 32.0, -25.8, 132.8),
        ]
        tube(f'Mirror | stalk {tag}', pts_stalk, 1.55, 'gun', n=10)
        # Rectangular beveled dark-steel mirror head (x=±29..±42, z=129..138 -> total bike height = 138 cm!)
        chamfer_box(f'Mirror | head {tag}', (s * 35.4, -26.0, 133.5), (13.4, 4.6, 9.0), 'steel', chamfer=1.1)
        box(f'Mirror | mount boss {tag}', (s * 31.8, -27.2, 132.5), (4.6, 3.4, 4.6), 'slate')
        # Bright pale blue-silver reflective mirror glass facing backward (+Y, visible in ref_back.png!)
        box(f'Decal | mirror glass {tag}', (s * 35.4, -23.4, 133.5), (10.6, 1.4, 6.2), 'mirror')


def build():
    _forks()
    _front_fender()
    _headlight_fairing()
    _windshield_dash()
    _handlebars()
