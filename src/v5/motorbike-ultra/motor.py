"""Cradle, power unit and exhaust. Dimensions in centimetres, nose towards -Y."""
from math import cos, sin, pi, radians

from forge import (bar, box, chamfer_box, cyl, extrude_x, group, hollow_cyl,
                   rod, rx, tube)


def disk(name, x, y, z, radius, thickness, paint, sides=12):
    return cyl(name, (x, y, z), radius, thickness, paint, (1, 0, 0),
               bevel=min(.18, .14 * thickness), n=sides)


def cradle():
    group('03 Frame')
    rod('Steering neck', (0, -47.4, 76), (0, -41.35, 89), 4.6, 'gun', n=16)
    for s in (-1, 1):
        tube('Upper main spar', [(0, -44, 83), (s * 9, -35, 81),
             (s * 11, -26, 79), (s * 12, 9, 78), (s * 12, 20, 74),
             (s * 12, 46, 74), (s * 13, 58, 79)], 2.45, 'gun')
        # Closed loop from the headstock below the power unit to the rear subframe.
        tube('Engine cradle', [(s * 2, -44, 79), (s * 10, -35, 70),
             (s * 11, -24, 44), (s * 11, -23, 30), (s * 11, -19, 25),
             (s * 11, 14, 25), (s * 12, 21, 29), (s * 13, 22, 43),
             (s * 13, 47, 65), (s * 13, 55, 77)], 2.22, 'slate')
        bar('Pivot stay', (s * 14, 21, 43), (s * 14, 12, 76), 4.2, 5, 'gun', .75)
        bar('Stay shoe', (s * 14, 35, 54.3), (s * 14, 41, 59.6), 4.8, 5.6, 'silver', .5)
        disk('Stay shoe bolt', s * 16.45, 38, 57, 1.23, 1.0, 'gun', 6)
        # The broad dog-leg plate sits on the outside of the crankcase.
        extrude_x('Forged pivot plate', [(9, 70), (14, 72), (24.6, 47.6),
                  (26, 45), (25.4, 33), (22, 29), (16, 29), (16, 34),
                  (19, 36), (18.6, 42), (17, 46)], s * 17, s * 20.4, 'bone', .55)
        rod('Plate clamp', (s * 12, 13.8, 64), (s * 19.5, 13.8, 64),
            2.8, 'steel', n=10)
        disk('Pivot boss', s * 19, 22, 43, 5.05, 4.8, 'silver', 8)
        disk('Pivot seat', s * 21.5, 22, 43, 3.5, 1.5, 'gun', 8)
        disk('Pivot locknut', s * 22.25, 22, 43, 2, 1.22, 'steel', 6)
        disk('Plate fastener', s * 20.44, 17, 54.5, 1.48, 1.55, 'steel', 6)
        # Folding pegs and serrated grip pads.
        disk('Footrest hinge', s * 18, 20, 32, 2.55, 6.85, 'steel', 8)
        box('Footrest', (s * 25.7, 20, 31.6), (12, 6.1, 2.5), 'nickel', .52)
        box('Footrest tread', (s * 26.1, 20, 32.9), (10.8, 5.6, 1.5), 'rubber', .34)
        for j in range(4):
            box('Tread rib', (s * (22.9 + 2.23 * j), 20, 33.65),
                (1.25, 5.3, .84), 'coal', .14)
        bar('Heel rail', (s * 18.9, 20, 24), (s * 18.9, 20, 31), 4, 3.1, 'gun', .42)
        box('Bash guard runner', (s * 14, -5, 23.5), (4.4, 39, 3.4), 'steel', .75)
        disk('Runner stop', s * 14, -23.4, 24.6, 3.45, 5, 'bronze', 8)
        box('Runner toe', (s * 15.8, -22.7, 29.4), (5.3, 6.2, 11.5), 'nickel', .91)
        box('Toe inset', (s * 18.45, -22.7, 30.3), (1.4, 4.3, 4.45), 'gun', .28)
        box('Toe reflector', (s * 19.05, -22.7, 30.3), (1.1, 2.3, 2.3), 'yellow', .2)
    disk('Cross shaft', 0, 22, 43, 3.5, 38, 'steel')
    disk('Footrest tie', 0, 20, 32, 2, 36, 'gun')
    extrude_x('Belly pan', [(-24, 32), (-21, 33.7), (-17, 28),
              (14, 28), (16, 24), (8, 21.7), (-19, 21.7), (-24, 26)],
              -13.4, 13.4, 'slate', .88)
    for x in (-8, 0, 8):
        box('Skid strip', (x, -5, 21.6), (3.3, 26, 1.8), 'gun', .44)
    disk('Stand clevis', 15.9, 17, 25, 3.12, 7.1, 'gun', 8)


def cooling():
    # The cooler leans back at its bottom edge to clear the front wheel.
    tilt = 24
    c, s = cos(radians(tilt)), sin(radians(tilt))

    def pt(x, depth, height):
        return x, -31.4 + depth * c - height * s, 66.4 + depth * s + height * c

    def slab(name, pos, dims, paint, edge=.32):
        box(name, pt(*pos), dims, paint, edge, rx(tilt))

    slab('Radiator core', (0, 0, 0), (34, 8, 23.5), 'black', .84)
    for z in (-11.6, 11.6):
        slab('Header tank', (0, -.3, z), (37, 9.7, 3.3), 'steel', .56)
    for z in range(-9, 10, 3):
        slab('Radiator vane', (0, -4.4, z), (35, 2.1, 1.28), 'nickel', .17)
    for x in (-11.3, 0, 11.3):
        slab('Radiator grille brace', (x, -5.45, 0), (1.6, 1.85, 24), 'gun')
    for side in (-1, 1):
        slab('Radiator end', (17 * side, .2, -.75), (4, 10, 24.5), 'nickel', .85)
        slab('Stone guard', (19 * side, 1.55, 2), (3.4, 10.5, 18.4), 'steel', .72)
        for h in (-1.5, 3.1, 7.7):
            box('Angled intake', pt(20.75 * side, 1, h),
                (1.6, 5.2, 2.2), 'yellow', .27, rx(35))
        for h in (-9.5, -5.5):
            slab('Cooler outlet', (19 * side, -2.2, h), (1.74, 3.85, 1.54), 'gun')
        tube('Lower radiator hose', [pt(14 * side, 1, -11),
             (side * 14, -21.8, 47.4), (side * 14, -18, 45)],
             2.1, 'rubber')
        rod('Hose clip', pt(14 * side, 1, -14), pt(14 * side, 1, -12),
            2.5, 'bronze', n=12)


def power_unit():
    group('04 Motor')
    cooling()
    chamfer_box('Drive casting', (0, -1.5, 47.5), (30, 41, 36), 'gun', 4)
    chamfer_box('Reduction gear box', (0, 12.5, 47), (29.6, 17, 28), 'slate', 4)
    box('Oil sump', (0, -10, 29.6), (29, 20, 9.4), 'steel', .87)
    for z in (28.1, 31.3):
        box('Sump rib', (0, -10, z), (32, 20.6, 1.55), 'gun', .3)
    box('Cylinder head', (0, -9, 68), (31, 25.2, 21), 'steel', 2.5)
    for z in (59.5, 62.8, 66.1):
        box('Cooling flange', (0, -9.5, z), (34, 26, 1.55), 'gun', .36)
    for side in (-1, 1):
        def at(x, y, z):
            return side * x, y, z

        # Twin armoured bus bars and the cable gland below the tank.
        chamfer_box('Distribution box', at(16.3, -9.25, 71.5),
                    (5, 25.7, 11.55), 'slate', 1.55)
        for z, paint in ((69, 'silver'), (72, 'nickel'), (75.4, 'gun')):
            box('Terminal bus', at(18.75, -9.3, z), (3.6, 25.8, 2.32), paint, .49)
        for y in (-17.7, -1.44):
            box('Terminal strap', at(19.3, y, 71.6), (4.18, 2.32, 11.84), 'nickel', .4)
            disk('Terminal stud', side * 21.45, y, 73.8, .91, 1, 'gun', 6)
        tube('Supply cable', [at(17.8, 2, 71.6), at(17.8, 9.2, 71.6),
             at(17.8, 12.2, 69.1), at(17.8, 14, 65), at(15, 14, 60.3)],
             1.82, 'steel')
        rod('Cable collar', at(17.8, 5, 71.6), at(17.8, 7.4, 71.6), 2.48, 'gun')
        tube('Return cable', [at(18, -2, 37), at(18, 2.5, 33.5),
             at(18, 7, 31.6), at(17, 12.1, 32.3), at(12, 14, 35)], 1.62, 'slate')
        # Recessed illuminated service panel with stainless corner clamps.
        chamfer_box('Service hatch', at(17.7, -9.5, 46.8), (7.2, 23.4, 23.8), 'gun', 2.6)
        chamfer_box('Hatch face', at(21.1, -9.5, 46.8), (2.45, 20.3, 22.1), 'nickel', 1.65)
        box('Lamp surround', at(22, -9.5, 47.4), (1.65, 17.8, 12.8), 'ochre', .6)
        for z in (45.6, 49.15):
            box('Power indicator', at(22.8, -9.5, z), (1.64, 10.8, 1.58), 'lamp', .28)
        for z in (38.75, 55.22):
            box('Hatch recess', at(22.1, -9.5, z), (1.6, 13.3, 2.1), 'steel', .24)
        for y in (-17.7, -1.3):
            box('Hatch upright', at(22, y, 46.9), (3.39, 3.05, 22.65), 'silver', .63)
            box('Hatch catch', at(23.2, y, 47.4), (1.66, 2.8, 10.65), 'gold', .32)
            for z in (38.8, 54.7):
                disk('Hatch screw', 23.76 * side, y, z, 1.03, 1.2, 'gun', 6)
        for y, z, r in ((10.7, 44.5, 6.75), (11.5, 55.7, 4.59)):
            disk('Pump housing', side * 15, y, z, r, 5.55, 'gun')
            disk('Pump lid', side * 18, y, z, r * .75, 2.14, 'steel', 10)
            disk('Pump plug', side * 19.2, y, z, 1.42, 1.36, 'black', 6)
    disk('Output shaft', 13.4, 12, 36, 3.8, 8.2, 'nickel')
    disk('Drive sprocket', 15, 12, 36, 6.85, 2.8, 'bronze', 18)
    for j in range(12):
        angle = j * pi / 6
        box('Drive tooth', (15, 12 + 6.88 * cos(angle), 36 + 6.88 * sin(angle)),
            (2.3, 1.65, 1.77), 'stone', .19, rx(j * 30))


def exhaust():
    group('05 Exhaust')
    for side in (-1, 1):
        x = side * 16
        tube('Downpipe', [(side * 10, -19, 45), (x, -26, 45),
              (x, -29, 43), (x, -30, 40), (x, -30, 30),
              (x, -29, 27), (x, -26.5, 24.5), (x, -21, 23.5),
              (side * 10, -11, 23.5), (0, -5, 24)], 2.37, 'bronze', n=12)
        for z in (32, 39.2):
            cyl('Header joint', (x, -30, z), 2.68, 2.1, 'stone', n=12)
    tube('Collector', [(0, -5, 24), (-10, 10, 24), (-16, 17, 24),
          (-20.5, 25, 24), (-24.5, 39, 24), (-25, 46, 25),
          (-25, 56, 31)], 2.91, 'bronze', n=12)
    # Rear-facing octagonal silencer, with an open lip and a recessed baffle.
    def outlet(y):
        return (-25, y, 27 + .46 * (y - 49))
    axis = (0, 1, .46)
    rod('Silencer', outlet(49), outlet(86), 6.78, 'steel', n=8, bevel=.67)
    for y in (52, 75, 85):
        cyl('Exhaust band', outlet(y), 7.24, 2.25, 'nickel', axis, n=8)
    cyl('Baffle', outlet(86.2), 5.1, 1.5, 'black', axis, n=8)
    hollow_cyl('Exhaust rim', outlet(87.8), 4.15, 6.3, 4.85,
               'silver', axis, n=8)
    bar('Muffler bracket', outlet(69), (-17, 50, 65), 3.25, 4.1, 'gun', .42)


def stand():
    group('06 Stand')
    disk('Leg head', 18.45, 17, 25, 2.85, 4.3, 'steel', 8)
    disk('Leg pin', 20.7, 17, 25, 1.36, 1.66, 'nickel', 6)
    bar('Stand leg', (18.45, 17, 25), (23, 13.35, 1.2), 3.35, 3.1, 'gun', .4)
    box('Stand shoe', (23, 13.35, 1.06), (6.1, 5.35, 2.12), 'slate', .32)
    tube('Stand tang', [(22.6, 13.9, 4.3), (25.4, 18, 2.6),
          (26, 25.6, 2.55), (26, 26.4, 1.78)], 1, 'steel', n=8)
    rod('Tang grip', (26, 24.5, 4), (26, 26.8, 1.46), 1.22, 'gun', n=8)


def build():
    cradle()
    power_unit()
    exhaust()
    stand()
