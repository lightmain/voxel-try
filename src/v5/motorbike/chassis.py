"""Frame cradle, engine & glowing power core, exhaust, swingarm, rear shocks, kickstand."""
from math import cos, pi, sin

from forge import (
    bar, box, chamfer_box, cyl, extrude_x, group, hollow_cyl, rod, rx, ry, rz, tube,
)
from specs import (
    AXLE_Z, FORK_TOP_Y, KICK_FOOT, KICK_PIVOT, PANNIER_CENTER_YZ, PANNIER_SIZE,
    PANNIER_X, REAR_Y, SIDES, STEER_HEAD, STEER_TAIL, SWING_PIVOT, SWING_X,
    TOP_CASE_CENTER, TOP_CASE_SIZE, fork_pt,
)


def _frame():
    group('03 Frame & cradle')
    # Steering head tube (aligned along rake axis, connects to steering stem)
    hd_bot = (0.0, STEER_HEAD[1] - 6.8, 79.0)
    hd_top = (0.0, STEER_HEAD[1] + 2.4, 102.0)
    rod('Frame | steering head', hd_bot, hd_top, 4.6, 'gun', n=20)
    # Central backbone spine running back from head tube under tank & seat
    bar('Frame | upper spine', (0.0, -40.0, 88.0), (0.0, 22.0, 74.0), 10.0, 7.0, 'gun')
    box('Frame | neck gusset', (0.0, -35.0, 80.5), (12.0, 14.0, 11.0), 'gun')
    bar('Frame | mid spine', (0.0, 18.0, 75.0), (0.0, 58.0, 78.0), 14.0, 6.0, 'gun')
    # Central dark engine-bay core block (keeps entire chassis solidly connected)
    box('Frame | core block', (0.0, -6.0, 50.0), (20.0, 44.0, 48.0), 'slate')
    box('Frame | rear core block', (0.0, 26.0, 63.0), (18.0, 28.0, 22.0), 'gun')
    # Lower skid plate / belly pan (z = 21..26)
    chamfer_box('Frame | belly pan', (0.0, -6.0, 23.0), (24.0, 56.0, 5.2), 'gun', chamfer=1.4)
    box('Frame | skid lower rib', (0.0, -10.0, 21.0), (20.0, 34.0, 2.2), 'steel')
    box('Frame | skid front bash', (0.0, -30.0, 26.0), (19.0, 8.0, 8.0), 'steel', rot=rx(28))

    # Twin tubular downtubes & cradle rails
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        bar(f'Frame | downtube {tag}', (s * 7.0, -39.0, 82.0), (s * 8.5, -24.0, 24.0), 4.0, 4.4, 'gun')
        bar(f'Frame | lower rail {tag}', (s * 8.5, -24.0, 24.0), (s * 10.5, 22.0, 24.0), 4.0, 4.0, 'gun')
        bar(f'Frame | upper trellis {tag}', (s * 7.5, -36.0, 82.0), (s * 11.5, 19.0, 64.0), 3.6, 3.6, 'slate')
        bar(f'Frame | subframe top {tag}', (s * 11.0, 18.0, 74.0), (s * 12.0, 92.0, 82.5), 3.8, 3.8, 'gun')

        # Signature silver curved boomerang rearset / pivot gusset plate (ref_side.png!)
        pts_boom = [
            (7.0, 68.5), (13.0, 69.0), (23.5, 51.0), (26.5, 42.0),
            (25.0, 30.0), (20.5, 28.0), (19.5, 41.5), (11.5, 62.5),
        ]
        extrude_x(f'Frame | pivot plate {tag}', pts_boom, s * 13.8, s * 17.6, 'silver')
        # Upper curved silver tube entering behind cylinder (ref_side.png)
        tube(
            f'Frame | arch tube {tag}',
            [(s * 14.5, 4.0, 69.0), (s * 15.2, 11.0, 67.5), (s * 15.6, 17.0, 58.0)],
            2.1, 'nickel', n=14,
        )
        # Big circular swingarm pivot boss & bolt
        cyl(f'Frame | pivot boss {tag}', (s * 16.2, SWING_PIVOT[1], SWING_PIVOT[2]), 4.4, 4.6, 'silver', axis=(1, 0, 0), n=16)
        cyl(f'Frame | pivot bolt {tag}', (s * 18.2, SWING_PIVOT[1], SWING_PIVOT[2]), 2.2, 2.2, 'gun', axis=(1, 0, 0), n=8)
        # Lower heel plate & silver footpeg bracket
        box(f'Frame | heel bracket {tag}', (s * 15.5, 18.5, 30.5), (4.6, 15.0, 3.8), 'silver')
        box(f'Frame | peg arm {tag}', (s * 19.0, 21.0, 29.0), (7.0, 5.2, 3.4), 'gun')
        # Wide ribbed off-road footpeg
        box(f'Frame | footpeg {tag}', (s * 24.0, 21.0, 29.5), (9.0, 6.2, 2.6), 'steel')
        for k in range(-1, 2):
            box(f'Frame | peg tooth {tag} {k}', (s * 24.2, 21.0 + k * 2.0, 30.9), (7.8, 1.0, 0.9), 'coal')

        # Rear diagonal subframe strut (pivot -> rear subframe rack) with silver mid-clamp
        p_a = (s * 14.2, 43.0, 53.0)
        bar(f'Frame | rear diag strut {tag}', (s * 13.8, 25.0, 41.0), (s * 15.2, 56.0, 74.0), 3.4, 3.4, 'slate', pad=1.0)
        bar(f'Frame | rear diag clamp {tag}', (s * 14.5, 37.5, 54.0), (s * 14.7, 42.5, 59.5), 4.6, 4.6, 'silver')
        bar(f'Frame | rear diag brace {tag}', (s * 14.5, 39.5, 56.5), (s * 14.8, 49.0, 43.5), 2.8, 2.8, 'nickel')

        # Side rear shock upper mount tab
        box(f'Frame | shock mount top {tag}', (s * 13.5, 58.0, 74.5), (5.0, 6.5, 5.0), 'gun')

        # Pannier mounting rack connecting subframe to pannier inner wall
        py, pz = PANNIER_CENTER_YZ
        bar(f'Frame | pannier stay front {tag}', (s * 12.5, 54.0, 78.0), (s * (PANNIER_X - 5.5), 57.0, 75.0), 3.4, 3.4, 'gun')
        bar(f'Frame | pannier stay rear {tag}', (s * 12.5, 88.0, 79.0), (s * (PANNIER_X - 5.5), 86.0, 75.0), 3.4, 3.4, 'gun')
        box(f'Frame | pannier plate {tag}', (s * (PANNIER_X - 7.8), py, pz + 2.0), (3.6, 32.0, 12.0), 'gun')
        # Horizontal crossbar tying left & right pannier racks under tail
        bar(f'Frame | pannier cross {tag}', (s * 11.0, 86.0, 78.0), (s * (PANNIER_X - 6.0), 86.0, 64.0), 2.8, 2.8, 'slate')

    # Cross bridge linking left/right subframe rails (top rack plate sits in 12 Tail & lights)
    box('Frame | rear cross bridge', (0.0, 58.0, 79.0), (26.0, 8.0, 5.0), 'gun')
    box('Frame | tail cross bridge', (0.0, 88.0, 81.5), (26.0, 10.0, 5.0), 'gun')
    # Kickstand mounting lug on left lower rail
    box('Frame | kickstand lug', (KICK_PIVOT[0] - 1.5, KICK_PIVOT[1], KICK_PIVOT[2]), (6.0, 6.5, 5.0), 'gun')
    # Small lower center-stand/peg cross tube
    cyl('Frame | swing pivot tube', (0.0, SWING_PIVOT[1], SWING_PIVOT[2]), 3.6, 30.0, 'steel', axis=(1, 0, 0), n=16)


def _engine():
    group('04 Engine & cooling')
    # Front radiator core behind front wheel (visible in ref_front & ref_iso)
    box('Engine | radiator core', (0.0, -30.5, 58.0), (23.0, 7.5, 34.0), 'sidewall', rot=rx(-14))
    for z in range(44, 73, 4):
        box(f'Engine | rad fin {z}', (0.0, -33.2 + (z - 58) * 0.25, z), (20.0, 3.0, 1.4), 'steel', rot=rx(-14))
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        box(f'Engine | rad tank {tag}', (s * 11.8, -30.5, 58.0), (3.8, 8.0, 34.0), 'gun', rot=rx(-14))

        # Forward slanted radiator shroud with 3 yellow diagonal vents (ref_side.png!)
        pts_shroud = [
            (-40.5, 76.5), (-31.0, 78.0), (-23.0, 63.0), (-26.5, 59.0), (-34.5, 61.5),
        ]
        extrude_x(f'Engine | rad shroud {tag}', pts_shroud, s * 11.5, s * 17.2, 'steel')
        # Lower ivory/silver cheek extension on radiator shroud
        pts_shroud_lo = [
            (-41.0, 69.5), (-35.5, 70.5), (-30.5, 58.5), (-36.0, 57.5),
        ]
        extrude_x(f'Engine | rad strut {tag}', pts_shroud_lo, s * 12.0, s * 17.6, 'silver')
        # 3 crisp yellow diagonal vent slashes
        for k in range(3):
            vy = -34.0 + k * 2.5
            vz = 72.5 - k * 3.0
            box(
                f'Decal | rad vent {tag} {k}',
                (s * 17.5, vy, vz), (1.4, 3.8, 1.6), 'yellow', rot=rx(-28),
            )
        # Forward yellow horizontal intake slits (visible in ref_front.png!)
        for k in range(3):
            box(
                f'Decal | rad front slit {tag} {k}',
                (s * 15.6, -37.2 + k * 0.9, 69.0 - k * 3.2), (3.6, 1.4, 1.4), 'yellow',
            )

        # Upper rectangular finned cylinder / airbox block (y=-25..+4, z=61..75)
        box(f'Engine | upper block {tag}', (s * 12.2, -10.5, 68.5), (10.5, 29.0, 14.0), 'steel')
        for z in (64.0, 68.0, 72.0):
            box(f'Engine | upper rib {tag} {int(z)}', (s * 17.2, -10.5, z), (2.4, 24.0, 1.8), 'nickel')
        # Vertical silver end caps on upper block
        for vy in (-21.0, -1.0):
            box(f'Engine | upper strap {tag} {int(vy)}', (s * 17.0, vy, 68.5), (3.2, 4.2, 13.6), 'silver')
        # Dark recessed throat between upper cylinder and lower power core
        box(f'Engine | mid manifold {tag}', (s * 11.5, -10.0, 57.5), (10.0, 26.0, 9.0), 'gun')
        for vy in (-20.0, -14.0, -8.0, -2.0):
            box(f'Engine | mid fin {tag} {int(vy)}', (s * 16.0, vy, 57.5), (2.2, 2.8, 7.6), 'slate')

        # Lower iconic boxy power-core housing (y=-23..+2, z=33..54, x=±11..±19)
        box(f'Engine | core case {tag}', (s * 13.5, -10.5, 43.5), (11.0, 24.5, 20.5), 'steel')
        box(f'Engine | core recess {tag}', (s * 18.6, -10.5, 43.5), (2.2, 17.0, 14.0), 'gun')
        # Silver/ivory outer armor frame around power core
        for vy in (-20.0, -1.0):
            box(f'Engine | core post {tag} {int(vy)}', (s * 19.0, vy, 43.5), (3.2, 4.2, 20.0), 'silver')
            box(f'Engine | core bolt {tag} {int(vy)}', (s * 20.5, vy, 43.5), (1.2, 2.0, 14.0), 'steel')
        for vz in (34.8, 52.2):
            box(f'Engine | core rail {tag} {int(vz)}', (s * 19.0, -10.5, vz), (3.2, 22.0, 3.0), 'silver')
        # Yellow inner trim bezel & DUAL GLOWING AMBER/YELLOW HORIZONTAL BARS (distinct gap!)
        box(f'Engine | core amber frame {tag}', (s * 19.2, -10.5, 43.5), (2.2, 14.5, 11.2), 'gun')
        for k, vz in enumerate((40.2, 46.8)):
            box(f'Lamp | engine bar {tag} {k}', (s * 19.8, -10.5, vz), (1.8, 12.6, 2.0), 'lamp')
        # Lower front bronze/silver sensor cube (y=-25, z=29)
        box(f'Engine | lower sensor {tag}', (s * 14.8, -23.5, 29.0), (5.5, 6.2, 5.8), 'silver')
        box(f'Decal | sensor dot {tag}', (s * 17.5, -23.5, 29.0), (1.2, 2.6, 2.2), 'yellow')

        # Lower ribbed sump housing below power core
        box(f'Engine | sump {tag}', (s * 12.0, -10.5, 29.0), (11.0, 22.0, 8.0), 'gun')
        for vz in (27.5, 30.8):
            box(f'Engine | sump rib {tag} {int(vz)}', (s * 17.0, -10.5, vz), (2.4, 18.0, 1.6), 'slate')

        # Rear crankcase / clutch / gearbox cover (y=+2..+19, z=30..57)
        box(f'Engine | crankcase {tag}', (s * 12.0, 10.5, 43.5), (11.5, 18.0, 25.0), 'gun')
        cyl(f'Engine | clutch housing {tag}', (s * 16.5, 10.0, 42.5), 7.4, 4.4, 'steel', axis=(1, 0, 0), n=16)
        cyl(f'Engine | clutch cap {tag}', (s * 18.2, 10.0, 42.5), 4.6, 2.4, 'slate', axis=(1, 0, 0), n=12)
        cyl(f'Engine | starter housing {tag}', (s * 15.8, 11.0, 55.5), 4.6, 3.8, 'slate', axis=(1, 0, 0), n=12)
        # Small red coolant/oil cap detail behind upper cylinder (visible in ref_side!)
        cyl(f'Engine | red cap {tag}', (s * 13.5, 8.5, 61.5), 1.8, 3.6, 'red_btn', axis=(0, 0, 1), n=10)

    # Central horizontal engine bridge behind radiator
    box('Engine | upper core center', (0.0, -10.0, 68.5), (20.0, 26.0, 14.0), 'gun')
    box('Engine | lower core center', (0.0, -10.0, 40.0), (20.0, 28.0, 24.0), 'gun')


def _exhaust():
    group('05 Exhaust')
    # 2-into-1 bronze exhaust headers harmonizing side/iso (left header visible) & back (right muffler!)
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        pts_hdr = [
            (s * 10.5, -24.0, 46.0),
            (s * 14.0, -29.5, 43.0),
            (s * 15.0, -31.8, 36.0),
            (s * 14.5, -31.0, 27.5),
            (s * 12.2, -24.5, 22.8),
            (s * 11.2, -14.0, 22.2),
        ]
        tube(f'Exhaust | header {tag}', pts_hdr, 2.9, 'bronze', n=14)
        # Heat-wrap clamp ring
        cyl(f'Exhaust | clamp {tag}', (s * 14.9, -31.6, 34.0), 3.3, 2.0, 'stone', axis=(0, 0, 1), n=14)

    # Crossover collector under the belly linking left header to right mid-pipe
    tube(
        'Exhaust | collector cross',
        [(12.2, -17.0, 22.4), (10.5, -13.0, 22.2), (5.0, -10.0, 22.0),
         (0.0, -9.0, 22.0), (-5.0, -9.5, 22.0), (-11.5, -11.5, 22.2)],
        3.2, 'bronze', n=14,
    )
    # Right-side (-X) mid-pipe running back & tucked snugly behind belly pan before muffler
    pts_mid = [
        (-11.2, -13.0, 22.2),
        (-13.0, 6.0, 25.0),
        (-15.5, 26.0, 28.5),
        (-17.8, 42.0, 33.5),
        (-19.5, 52.0, 38.0),
    ]
    tube('Exhaust | mid pipe R', pts_mid, 3.0, 'bronze', n=14)

    # Heavy upswept octagonal-voxel muffler on RIGHT side (-X, clearly visible in ref_back.png!)
    axis = (-0.8, 24.0, 7.0)
    mid = (-20.2, 63.0, 41.2)
    cyl('Exhaust | muffler body', mid, 7.5, 24.0, 'steel', axis=axis, n=8)
    cyl('Exhaust | muffler band front', (-19.9, 54.0, 38.6), 8.0, 2.6, 'gun', axis=axis, n=8)
    cyl('Exhaust | muffler band rear', (-20.4, 70.0, 43.2), 8.0, 2.6, 'gun', axis=axis, n=8)
    # Bright silver chamfered end-cap + deep hollow black exhaust bore (ref_back.png!)
    hollow_cyl('Exhaust | muffler cap', (-20.65, 75.5, 44.8), 4.0, 7.6, 3.6, 'silver', axis=axis, n=8)
    cyl('Exhaust | muffler bore', (-20.45, 72.8, 44.0), 4.1, 4.4, 'black', axis=axis, n=8)
    # Short recessed hanger tab connecting muffler to right subframe
    bar('Exhaust | hanger', (-16.0, 58.0, 43.0), (-14.0, 56.0, 58.0), 3.0, 3.4, 'gun')


def _swingarm():
    group('06 Swingarm & drive')
    py, pz = SWING_PIVOT[1], SWING_PIVOT[2]
    # Heavy cross-brace & pivot tube joining left/right beams (keeps swingarm 1 connected piece)
    cyl('Swingarm | pivot barrel', (0.0, py, pz), 3.4, SWING_X * 2.0 + 3.0, 'gun', axis=(1, 0, 0), n=16)
    box('Swingarm | cross brace', (0.0, py + 9.0, pz - 1.5), (SWING_X * 2.0 - 1.0, 8.5, 7.2), 'steel')

    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        # Main massive boxed silver aluminum beam (clean wide outer silver face!)
        a = (s * (SWING_X + 0.5), py, pz)
        b = (s * (SWING_X + 0.5), REAR_Y, AXLE_Z)
        bar(f'Swingarm | beam {tag}', a, b, 5.2, 8.6, 'silver', pad=2.0)
        # Inner stepped gusset block (kept strictly inboard so silver face stays pure)
        bar(f'Swingarm | beam inner {tag}', (s * (SWING_X - 2.0), py + 2.0, pz), (s * (SWING_X - 1.8), 48.0, 36.5), 2.6, 9.6, 'nickel')
        # Outer sleek dark recessed channel strip (ref_side.png)
        bar(
            f'Decal | swingarm channel {tag}',
            (s * (SWING_X + 3.1), 37.0, 38.5),
            (s * (SWING_X + 3.1), 62.0, 34.2),
            0.9, 1.9, 'gun',
        )
        # Small yellow technical decal stripe inside channel
        bar(
            f'Decal | swingarm stripe {tag}',
            (s * (SWING_X + 3.2), 49.0, 36.5),
            (s * (SWING_X + 3.2), 55.0, 35.4),
            0.9, 1.5, 'yellow',
        )
        # Chunky vertical silver mid-clamp collar & rear axle adjuster block
        box(f'Swingarm | mid clamp {tag}', (s * (SWING_X + 1.4), 40.5, 38.0), (5.0, 4.4, 10.0), 'ivory')
        box(f'Swingarm | mid block {tag}', (s * (SWING_X + 2.8), 45.8, 37.2), (2.4, 3.2, 4.2), 'gun')
        chamfer_box(f'Swingarm | axle block {tag}', (s * (SWING_X + 0.8), REAR_Y, AXLE_Z), (6.0, 10.0, 10.0), 'steel', chamfer=1.6)
        cyl(f'Swingarm | axle nut {tag}', (s * (SWING_X + 3.4), REAR_Y, AXLE_Z), 2.8, 2.2, 'gun', axis=(1, 0, 0), n=6)
        # Shock lower mounting lug
        box(f'Swingarm | shock lug {tag}', (s * SWING_X, 55.5, 38.5), (5.2, 5.5, 5.0), 'gun')

    # Left (+X): sleek black upper chain guard & taut upper/lower drive chain runs
    bar('Swingarm | chain guard', (11.5, 31.0, 44.5), (11.5, 70.0, 45.5), 4.0, 3.6, 'coal', pad=1.0)
    bar('Swingarm | chain guard tail', (11.5, 68.0, 45.5), (11.5, 81.0, 42.5), 3.6, 2.6, 'coal')
    # Upper chain run (countershaft -> top of rear sprocket)
    bar('Swingarm | chain upper', (11.0, 23.0, 42.5), (11.0, REAR_Y, AXLE_Z + 13.0), 2.4, 2.4, 'gun')
    # Lower chain run (countershaft -> bottom of rear sprocket)
    bar('Swingarm | chain lower', (11.0, 23.0, 35.5), (11.0, REAR_Y, AXLE_Z - 13.0), 2.4, 2.4, 'gun')
    # Small chain slider tabs tying lower chain run cleanly to swingarm & sprocket hub
    box('Swingarm | chain guide rear', (12.0, 62.0, 27.5), (4.6, 6.0, 7.5), 'gun')
    box('Swingarm | chain slider front', (11.5, 25.0, 38.5), (4.2, 6.0, 8.0), 'gun')
    # Right (-X): rear brake caliper mounted on swingarm over rear rotor
    chamfer_box('Swingarm | rear caliper R', (-11.5, REAR_Y - 8.5, AXLE_Z + 7.5), (5.2, 7.5, 6.8), 'gun', chamfer=1.2)
    box('Swingarm | rear caliper pad R', (-13.6, REAR_Y - 8.5, AXLE_Z + 7.5), (1.8, 3.2, 3.2), 'ochre')


def _rear_shocks():
    group('07 Rear shocks')
    for s in SIDES:
        tag = 'L' if s > 0 else 'R'
        bot = (s * 13.6, 55.5, 38.5)
        top = (s * 13.4, 57.5, 73.5)
        rod(f'Shock | damper {tag}', bot, top, 2.2, 'slate', n=14)
        # Upper & lower silver clevis mounts
        box(f'Shock | clevis bot {tag}', bot, (4.8, 4.8, 5.2), 'silver')
        box(f'Shock | clevis top {tag}', top, (4.8, 4.8, 5.2), 'silver')
        # Upper reservoir collar
        cyl(f'Shock | collar {tag}', (s * 13.5, 57.2, 68.5), 3.6, 3.8, 'gun', axis=(0, 2, 35), n=14)
        # 8 stacked brass/ochre coil spring rings (very prominent in ref_back.png!)
        for k in range(8):
            t = 0.22 + k * 0.082
            p = (
                bot[0] + (top[0] - bot[0]) * t,
                bot[1] + (top[1] - bot[1]) * t,
                bot[2] + (top[2] - bot[2]) * t,
            )
            cyl(
                f'Shock | coil {tag} {k}',
                p, 3.7, 1.9, 'brass' if k % 2 == 0 else 'ochre', axis=(0, 2, 35), n=14,
            )


def _kickstand():
    group('08 Kickstand')
    px, py, pz = KICK_PIVOT
    fx, fy, fz = KICK_FOOT
    # Main angled side-stand leg (stops at z=2.2 inside footpad so tilted corners never dip below 0)
    bar('Kickstand | leg', (px, py, pz), (fx, fy, 2.2), 3.0, 3.4, 'gun', pad=0.0)
    # Upper clevis pivot head
    cyl('Kickstand | pivot', (px, py, pz), 3.0, 4.2, 'steel', axis=(1, 0, 0), n=12)
    # Flat rectangular footpad resting flush at z = 0.0
    box('Kickstand | footpad', (fx + 0.5, fy, 1.25), (6.4, 7.6, 2.5), 'gun')
    # Sideways heel-tang halfway down the leg (visible in ref_front & ref_back!)
    bar('Kickstand | heel tang', (18.2, 14.3, 11.2), (22.2, 14.0, 13.2), 2.4, 2.4, 'gun')
    # Small subtle rear return spring rod beside upper leg
    bar('Kickstand | spring', (px - 1.2, py + 1.8, pz - 1.0), (16.4, 15.8, 17.0), 1.8, 1.8, 'steel')


def build():
    _frame()
    _engine()
    _exhaust()
    _swingarm()
    _rear_shocks()
    _kickstand()
