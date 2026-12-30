"""Field jacket, webbing, utility belt and specimen pack in reference pixels."""
from math import radians, sin, cos

import numpy as np


# Front and profile measurements: row, half width, front depth, rear depth.
SECTIONS = np.array([
    (451, 33, -36, 38), (463, 52, -44, 44), (474, 80, -51, 50),
    (484, 108, -56, 57), (508, 114, -59, 61), (535, 104, -64, 63),
    (553, 99, -70, 64), (578, 96, -81, 64), (592, 95, -85, 63),
    (604, 95, -82, 62), (620, 92, -73, 60), (633, 90, -67, 57),
    (649, 88, -65, 56), (653, 89, -67, 58), (665, 87, -66, 57),
    (668, 77, -61, 54), (686, 77, -61, 55), (694, 81, -63, 59),
    (701, 80, -62, 58), (718, 87, -65, 65), (738, 96, -72, 72),
    (757, 99, -73, 74),
]).T


def surfaces(u, h):
    """Depth of the jacket at each horizontal and vertical sample."""
    x = abs(u - 402)
    width, front, back = (np.interp(h, SECTIONS[0], row) for row in SECTIONS[1:])
    span = .5 * (back - front) * np.maximum(0, 1 - (x / width)**2.4)**(1 / 2.4)
    center = .5 * (back + front)
    curve = np.maximum(0, 1 - ((x - 43) / 42)**2 - ((h - 592) / 49)**2)
    return center - span - 9 * curve, center + span, width


def suit(v):
    def volume(u, d, h):
        front, rear, width = surfaces(u, h)
        return (abs(u - 402) <= width) & (d >= front) & (d <= rear)

    v.fill((286, -97, 451), (518, 75, 757), 'ivory', test=volume)
    v.loft([(399, 402, 3, 34, 32), (438, 402, 2, 32, 34),
            (461, 402, 0, 34, 35)], 'skin')

    def panel(color, top, bottom, test):
        v.paint((286, -98, top), (518, 77, bottom), color,
                test=lambda u, d, h: test(abs(u - 402), d, h))

    # A short bolero over the long fitted undersuit.
    panel('gold', 458, 536, lambda x, d, h: h < 499 + .31*x)
    panel('gold', 598, 652, lambda x, d, h: x > np.maximum(55, 87 - .98*(h - 598)))
    panel('ochre', 648, 654, lambda x, d, h: x >= 55)
    panel('cream', 652, 667, lambda x, d, h: x >= 49)
    panel('white', 652, 657, lambda x, d, h: x >= 49)
    trim = 'orange' if v.anime else 'gold'
    panel(trim, 667, 756, lambda x, d, h: x > 42 + .08*(h - 667))
    panel('teal', 667, 756, lambda x, d, h: x > 57 + .06*(h - 667))
    panel('pine', 668, 741, lambda x, d, h: abs(d) < 5)
    panel('cream', 565, 747, lambda x, d, h:
          (d < 0) & (abs(x - np.interp(h, [565, 590, 626, 669, 740],
                                      [79, 62, 55, 38, 38])) < 3))

    # The knitted collar shows through the triangular jacket opening.
    throat = lambda h: np.interp(h, [459, 481, 501, 538], [36, 31, 22, 5])
    v.loft([(445, 402, 1, 36, 37), (477, 402, 0, 40, 45),
            (490, 402, 1, 42, 48)], 'teal', p=2.4)
    panel('pine', 445, 454, lambda x, d, h: x >= 0)
    panel('cream', 463, 546, lambda x, d, h: (d < 0) & (x < throat(h) + 8))
    panel('pine', 457, 542, lambda x, d, h: (d < 0) & (x <= throat(h) + 2))
    panel('teal', 453, 535, lambda x, d, h: (d < 0) & (x < throat(h) - 2))

    def collar(u, d, h):
        # Standing collar opens at the front and rises behind the neck.
        x = abs(u - 402)
        radius = (x/54)**2.4 + (abs(d-2)/57)**2.4
        return ((radius <= 1) & (radius >= .41) & (h >= 446 - .18*d)
                & ((d > 0) | (x >= throat(h) - 3)))

    v.fill((346, -56, 435), (458, 60, 501), 'cream', test=collar)
    v.paint((346, -56, 435), (458, 60, 467), 'white', only='cream',
            test=lambda u, d, h: h < 453 - .18*d)

    def applique(x, y, w, height, color, rise=4, test=None):
        # Follow the actual front surface so patches do not float on the chest.
        def mask(u, d, h):
            f = surfaces(u, h)[0]
            result = (d >= f - rise) & (d <= f + 5)
            return result if test is None else result & test(u - x, h - y)

        v.fill((x-w/2, -110, y-height/2), (x+w/2, -29, y+height/2), color, test=mask)

    applique(402, 641, 12, 204, 'steel')
    applique(402, 641, 5, 204, 'silver')
    applique(402, 554, 12, 25, 'graphite', 8)
    applique(402, 554, 7, 15, 'shine', 10)
    applique(357, 544, 38, 15, 'graphite')
    applique(357, 544, 31, 9, 'silver', 6)

    # The two crews use different versions of the same stepped mountain.
    for radius, color in ((18, 'pine'), (15, 'white' if v.anime else 'teal')):
        applique(448, 545, 38, 38, color, test=lambda x, y: x*x + y*y <= radius**2)
    if v.anime:
        applique(448, 546, 22, 18, trim, 6, lambda x, y: abs(x) < (y + 16)*.61)
    else:
        applique(448, 543, 22, 18, 'lemon', 6, lambda x, y: abs(x) < (y + 11)*.65)
        applique(448, 553, 17, 4, 'aqua', 6)


def harness(v):
    # Each strap goes over the shoulder and returns under the arm.
    def strap(u, d, h, half_width, lift):
        x = abs(u - 402)
        center = np.interp(h, [465, 520, 584, 628], [78, 86, 92, 91])
        f, b, _ = surfaces(u, h)
        front = np.interp(h, [465, 481, 517, 578, 600, 628],
                          [-4, -34, -47, -21, -14, -8])
        back = np.interp(h, [465, 481, 517, 578, 600, 628], [12, 40, 51, 36, 29, 22])
        low = np.minimum(front, f - 7) - lift
        high = np.maximum(back, b + 7) + lift
        taper = np.interp(h, [465, 525, 564, 608, 628], [0, 0, 2, 6, 9])
        return ((abs(x - center) <= half_width - taper) & (d >= low) & (d <= high)
                & ((d < f + 6) | (d > b - 6) | (h <= 484) | (h > 600)))

    for s in (-1, 1):
        u = 402 + 85*s
        v.fill((u-24, -76, 466), (u+24, 76, 626), 'brown',
               test=lambda u, d, h: strap(u, d, h, 15, 0))
        v.fill((u-24, -76, 469), (u+24, 76, 617), 'leather',
               test=lambda u, d, h: strap(u, d, h, 11, 2))
        v.box((u, -53, 520), (33, 20, 32), 'graphite', r=4)
        v.box((u, -62, 520), (29, 7, 27), 'silver', r=3)
        v.box((u, -66, 520), (16, 5, 14), 'brown')
        v.box((u, -68, 520), (13, 4, 7), 'leather')


def pack(v):
    v.use('pack')
    # Back plate, integrated handle and pale hard shell.
    v.box((402, 66, 574), (103, 39, 148), 'brown', r=11)
    for s in (-1, 1):
        v.box((402 + s*23, 101, 484), (10, 18, 32), 'graphite', r=3)
    v.box((402, 101, 474), (55, 19, 11), 'steel', r=3)
    v.box((402, 96, 576), (131, 61, 186), 'steel', r=11)
    v.box((402, 102, 575), (125, 61, 178), 'cream', r=10)
    v.box((402, 131, 535), (118, 19, 94), 'graphite', r=8)
    v.box((402, 134, 533), (115, 20, 86), 'ivory', r=9)
    v.box((402, 144, 567), (58, 6, 9), 'silver', r=2)
    v.box((402, 147, 570), (41, 5, 8), 'shine')
    emblem = 'orange' if v.anime else 'gold'
    v.box((374, 145, 539), (24, 6, 8), emblem)
    v.box((374, 145, 532), (9, 6, 15), emblem)
    v.box((402, 130, 635), (70, 29, 63), 'steel', r=5)
    v.box((402, 136, 630), (58, 25, 56), 'silver', r=6)
    for s in (-1, 1):
        v.box((402 + 29*s, 139, 638), (13, 23, 62), 'graphite', r=3)
        v.box((402 + 29*s, 152, 638), (8, 5, 53), 'steel')
        v.box((402 + 66*s, 108, 543), (14, 35, 38), 'graphite', r=3)
        v.box((402 + 73*s, 108, 541), (7, 27, 29), 'silver', r=3)
        v.box((402 + 69*s, 105, 615), (24, 40, 57), 'brown', r=5)
        v.box((402 + 73*s, 105, 612), (24, 35, 48), 'leather', r=5)
        v.box((402 + 78*s, 106, 598), (22, 38, 17), 'tan', r=3)


def belt(v):
    v.use('pelvis')
    v.loft([(735, 402, 0, 100, 77), (740, 402, 0, 105, 81),
            (769, 402, 0, 106, 82), (773, 402, 0, 101, 78)], 'brown', p=2.35)
    v.loft([(743, 402, 0, 106, 82), (766, 402, 0, 107, 83)], 'leather', p=2.35)
    v.box((402, -82, 758), (58, 16, 38), 'graphite', r=4)
    v.box((402, -89, 758), (49, 9, 23), 'silver')
    for s in (-1, 1):
        v.box((402 + 18*s, -90, 758), (14, 8, 34), 'silver', r=2)
        v.box((402 + 25*s, -91, 758), (6, 9, 33), 'steel')
        v.box((402 + 46*s, 77, 752), (14, 15, 36), 'steel', r=2)
        v.box((402 + 46*s, 83, 752), (9, 6, 29), 'silver')
        pouch(v, s)


def pouch(v, s):
    """Leather belt pockets wrap around the hips, silver clasp facing out."""
    angle = 42
    nx, ny = s * sin(radians(angle)), -cos(radians(angle))

    def layer(distance, h, size, color):
        xyz = (402 + s * 86 + nx*distance, -49 + ny*distance, h)
        v.box(xyz, size, color, r=3, rot=(0, 0, s*angle))

    layer(0, 759, (52, 39, 77), 'brown')
    layer(9, 760, (43, 31, 69), 'leather')
    layer(19, 742, (49, 16, 32), 'steel' if s > 0 else 'tan')
    layer(27, 760, (17, 8, 20), 'graphite')
    layer(31, 760, (12, 6, 14), 'aqua' if s > 0 and not v.anime else 'silver')

    # A rear-mounted sample canister on the same hip as the handheld unit.
    if s < 0:
        v.box((335, 64, 758), (44, 38, 77), 'graphite', r=6, rot=(0, 0, 32))
        for h, height, color in [(736, 18, 'steel' if v.anime else 'teal'),
                                 (756, 19, 'orange' if v.anime else 'gold'),
                                 (777, 24, 'shine'), (788, 7, 'steel')]:
            v.box((331, 72, h), (40, 36, height), color, r=4, rot=(0, 0, 32))
        v.box((322, 86, 737), (15, 14, 32), 'silver', r=3, rot=(0, 0, 32))


def build(v):
    v.use('chest')
    suit(v)
    harness(v)
    pack(v)
    belt(v)
