"""Cast wheels, final drive and rear suspension. Distances in centimetres."""
from math import acos, atan2, cos, hypot, pi, sin, tau

from forge import (bar, cyl, extrude_x, group, hollow_cyl, loft, mesh,
                   revolved_ring, rod, tube)

AXLE = 32.5
FRONT, REAR = -72.5, 72.5
X = (1, 0, 0)


def radial(x, y, r, a, offset=0):
    """Wheel-local polar coordinates starting at the contact patch."""
    return (x, y + r*sin(a) + offset*cos(a), AXLE - r*cos(a) + offset*sin(a))


def tread(name, y, phase, stations, length):
    # Each station gives its lateral position, crown radius and circumferential
    # stagger. The inner edges of the blocks are embedded in the casing.
    rings = []
    for x, radius, stagger in stations:
        a = phase + stagger / radius
        half = length / (2*radius)
        rings.append([radial(x, y, radius - drop, a + k*half) for k, drop in (
            (-1, 3.9), (-1, .65), (-.8, 0), (0, 0), (.8, 0), (1, .65), (1, 3.9)
        )])
    loft(name, rings, 'rubber', smooth=False)


def tyre(y, w):
    profile = [(22.6, 0), (22.6, w-2.4), (23.6, w-1), (25.5, w-.5),
               (27.6, w-.75), (29, w-1.9), (30.1, w-4.4), (30.4, 0)]
    profile += [(r, -x) for r, x in profile[-2:0:-1]]
    revolved_ring('Tyre | Carcass', (0, y, AXLE), profile, 'sidewall', n=96)
    pitch = tau / 28
    for i in range(28):
        phase = i * pitch
        shift = .6 * (-1)**i
        tread('Tyre | Centre chevron', y, phase, [
            (shift-3.9, 32, -.9), (shift, 32.5, 0), (shift+3.9, 32, -.9)
        ], 5.55)
        for s in (-1, 1):
            tread('Tyre | Shoulder lug', y, phase + pitch*.39, [
                (s*(4.5 + shift*s), 31.8, 0), (s*(w-2), 31.2, -.5),
                (s*w, 28.9, -1.5)
            ], 4.4)


def casting(y, rear):
    centre = (0, y, AXLE)
    # The raised lip projects past the spokes on both sides of the channel.
    profile = [(19.4, -4.8), (19.4, 4.8), (20.6, 6.6), (23.7, 6.6),
               (23.7, -6.6), (20.6, -6.6)]
    revolved_ring('Alloy | Barrel', centre, profile, 'gold', n=80)
    for s in (-1, 1):
        hollow_cyl('Alloy | Bead lock', (s*6.75, y, AXLE), 20.9, 23.65, 1.9,
                   'yellow', n=80)
    for i in range(5):
        a = pi + i*tau/5
        # Waist at the middle and a wider foot where the spoke meets the rim.
        ribs = []
        for r, dx, dt, sweep in ((5, 5.7, 3.5, -.6), (15, 4.8, 2.3, .4),
                                 (18, 5, 2.6, .9), (20.8, 5.5, 4, 1)):
            ribs.append([radial(x, y, r, a, sweep + t) for x, t in (
                (-dx+1, -dt), (dx-1, -dt), (dx, -dt+1), (dx, dt-1),
                (dx-1, dt), (-dx+1, dt), (-dx, dt-1), (-dx, -dt+1)
            )])
        loft('Alloy | Cast spoke', ribs, 'gold', smooth=False)
    cyl('Alloy | Hub', centre, 7.2, 14.6, 'ochre', X, .55, n=20)
    cyl('Hub | Bearing', centre, 5.9, 18, 'steel', X, .35)
    low, high = (-17.5, 22) if rear else (-14, 14)
    rod('Hub | Spindle', (low, y, AXLE), (high, y, AXLE), 2.7, 'gun')
    for s in (-1, 1):
        drive = rear and s > 0
        x = 15 if drive else 9.5*s
        radius = 11 if drive else 12
        if drive:
            rod('Hub | Drive spacer', (7, y, AXLE), (16, y, AXLE), 5, 'steel')
        pos = (x, y, AXLE)
        part = 'Sprocket' if drive else 'Rotor'
        hollow_cyl(part + ' | Track', pos, radius-3, radius, 2.05, 'silver', n=56)
        cyl(part + ' | Carrier', pos, 5.8, 2.5, 'nickel', X, .22, n=12)
        for i in range(6):
            a = tau*i/6
            bar(part + ' | Web', radial(x, y, 4, a, -1), radial(x, y, radius-2, a, 1),
                2.05, 2.6, 'nickel', .2)
            cyl(part + ' | Stud', radial(x + s*1.25, y, 4.65, a), .79, 1.2,
                'gun', X, n=6)
        if drive:
            for i in range(24):
                a = tau*i/24
                bar('Sprocket | Tooth', radial(x, y, 10.6, a),
                    radial(x, y, 11.8, a), 1.8, 1.6, 'nickel', .14)
        else:
            for i in range(16):
                a = tau*i/16
                cyl('Rotor | Drill', radial(x + s, y, 10.45, a), .63, .42, 'gun', X, n=8)


def swingarm():
    rod('Swing | Brace', (-15, 32, 41), (20, 32, 41), 2.4, 'steel')
    cyl('Swing | Chain guide', (15, 22, 46.8), 2.65, 3.8, 'rubber', X)
    for s, x in ((-1, -14), (1, 19)):
        def plate(name, section, lo, hi, mat, bevel=.35):
            extrude_x('Swing | '+name, section, x+s*lo, x+s*hi, mat, bevel)

        plate('Casting', [(19, 41), (22, 48.5), (31, 47), (70, 38), (76, 36),
                          (76, 29), (70, 27.5), (28, 37), (22, 37)], -2.6, 2.6, 'bone', .75)
        plate('Inset', [(38, 43.3), (67, 36.9), (66, 30.5), (37, 37.1)], 2, 3.3, 'nickel')
        plate('Slot', [(42, 41), (48, 39.7), (47.5, 36.3), (41.5, 37.7)], 3, 4.3, 'gun')
        plate('Mark', [(50, 38.3), (56, 37), (55.5, 35.1), (49.5, 36.4)], 3, 4, 'yellow')
        cyl('Swing | Boss', (x, REAR, AXLE), 5.15, 6.5, 'bone', X, .45, n=10)
        cyl('Swing | Bush', (x+s*3.45, REAR, AXLE), 3.55, 1.7, 'gun', X, .24, n=10)
        cyl('Swing | Nut', (x+s*4.35, REAR, AXLE), 1.86, 1.55, 'silver', X, .18, n=6)

        # Coil over a two-stage telescoping damper.
        def shock(t):
            return (x+(13*s-x)*t, 35+20*t, 41+36*t)

        rod('Shock | Shaft', shock(0), shock(1), 2.05, 'silver')
        rod('Shock | Sleeve', shock(.38), shock(.94), 2.8, 'gun')
        for t in (0, 1):
            cyl('Shock | Eye', shock(t), 3.25, 6, 'steel', X, .33)
        for t in (.13, .42, .89):
            rod('Shock | Retainer', shock(t-.03), shock(t+.03), 4, 'nickel', bevel=.22)
        points = []
        for j in range(97):
            a = j*tau/16
            u, v, w = shock(.435 + .44*j/96)
            points.append((u+3.15*cos(a), v+2.75*sin(a), w-1.53*sin(a)))
        tube('Shock | Spring', points, .87, 'bronze', n=10)
    # The chain guard clears the upper run and returns to the left arm.
    extrude_x('Swing | Chainguard', [(40, 53), (83, 47), (86, 44),
                                    (40, 49.5)], 13, 19, 'gun', .45)
    for y in (42, 65):
        bar('Swing | Stay', (18, y, 45-.21*(y-22)), (18, y+5, 51-.12*(y-40)),
            2.3, 3.1, 'gun', .35, pad=1.7)


def chain():
    # An idler lifts the top run over the swing pivot. For two circles, the
    # projection of their centre separation onto the normal equals r1 - r2.
    def tangent(first, second):
        y, z, r = first
        u, v, s = second
        return atan2(v-z, u-y) + acos((r-s)/hypot(u-y, v-z))

    drive, guide, rear = (12, 36, 7), (22, 46.8, 3.4), (REAR, AXLE, 11.65)
    a, b, c = tangent(drive, guide), tangent(guide, rear), tangent(rear, drive)
    path = []
    for y, z, r, start, stop, count in (
        (*rear, c-tau, b, 24), (*guide, b, a, 6), (*drive, a, c, 16)
    ):
        for i in range(count+1):
            t = start + (stop-start)*i/count
            path.append((y+r*cos(t), z+r*sin(t), t))
    verts, faces = [], []
    for i, (y, z, t) in enumerate(path):
        for j, (x, dr) in enumerate(((13.6, -.94), (16.4, -.94), (16.4, .94), (13.6, .94))):
            verts.append((x, y+dr*cos(t), z+dr*sin(t)))
            p, q = 4*i, 4*((i+1) % len(path))
            k = (j+1) % 4
            faces.append((p+j, p+k, q+k, q+j))
    mesh('Drive | Roller chain', verts, faces, 'gun')
    # Plate spacing follows arc length, including both straight runs.
    distance = 0
    for (y, z, t), (v, w, _) in zip(path, path[1:] + path[:1]):
        length = hypot(v-y, w-z)
        while distance < length:
            u = distance / length
            cyl('Drive | Pin', (16.27, y+(v-y)*u, z+(w-z)*u), .72, 1.05, 'steel', X, n=8)
            distance += 2.83
        distance -= length


def rear_guard():
    sections = []
    for i in range(25):
        a = pi - .74 + i*.076
        sections.append([radial(x, REAR, r, a) for x, r in (
            (-11, 34.8), (-8, 36), (8, 36), (11, 34.8),
            (11, 37), (8, 39), (-8, 39), (-11, 37)
        )])
    loft('Rear | Mudguard', sections, 'coal', smooth=False)
    for x in (-8, 8):
        bar('Rear | Stay', (x, 64, 69), (x, 58, 83), 3, 4, 'slate', .45)
        bar('Rear | Stay', (x, 82, 69), (x, 90, 83), 3, 4, 'slate', .45)


def build():
    for name, y, w in (('07 Front wheel', FRONT, 9), ('08 Rear wheel', REAR, 10)):
        group(name)
        tyre(y, w)
        casting(y, y == REAR)
    group('09 Swingarm')
    swingarm()
    group('10 Chain')
    chain()
    group('11 Rear guard')
    rear_guard()
