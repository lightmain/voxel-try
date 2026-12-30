"""Work trousers, field kit, knee armour and boots. Dimensions in reference pixels."""
import numpy as np


# Height, lateral centre, half width, front and back. The two sections meet
# along the centre line above the crotch, then separate at the inseam.
SECTIONS = np.array([
    (740,  0, 98, -73, 74), (776,  0, 99, -73, 74),
    (801, 10, 98, -72, 79), (828, 35, 79, -70, 83),
    (840, 45, 70, -68, 80), (853, 51, 63, -67, 75),
    (864, 56, 56, -67, 68), (874, 59, 53, -68, 61),
    (920, 61, 49, -65, 55), (960, 63, 45, -59, 54),
    (990, 64, 43, -52, 55), (995, 65, 40, -48, 54),
    (1016, 66, 39, -45, 54), (1031, 67, 39, -41, 51),
    (1046, 68, 34, -40, 49), (1070, 69, 33, -37, 54),
    (1094, 69, 33, -24, 61), (1113, 70, 36, -18, 66),
    (1147, 73, 39, -10, 80), (1160, 73, 39, -7, 79),
    (1205, 76, 31,  -2, 75), (1220, 76, 38,  -9, 81),
    (1231, 77, 33,  -6, 77), (1248, 77, 27,   1, 70),
]).T


def section(x, d, h, pad=0):
    cx, rx, front, back = (np.interp(h, SECTIONS[0], r) for r in SECTIONS[1:])
    mid = (back+front)/2
    # Cinched fabric just above the knee, compressed folds on the boot cuff.
    ripple = 3.8*np.maximum(0, 1-abs(h-1025+(x-cx)*.24)/9)
    ripple += 5*np.maximum(0, 1-abs(h-1215-(x-cx)*.35)/8)
    ripple -= 3*np.maximum(0, 1-abs(h-1204-(x-cx)*.35)/6)
    ripple += 3*np.maximum(0, 1-abs(h-862+(x-cx)*.32)/9)
    return (abs((x-cx)/(rx+pad+ripple))**2.35 +
            abs((d-mid)/((back-front)/2+pad+ripple))**2.35) <= 1


def panel(x, d, h, piping=False):
    # Shoulder of the hip panel tapers into a single narrow stripe on the leg.
    centre = np.interp(h, [740, 910, 1040, 1150, 1248], [1, -5, 2, 33, 35])
    width = np.interp(h, [740, 790, 815, 839, 856, 1120, 1248],
                      [60, 60, 53, 31, 15, 12, 10] if piping else
                      [53, 52, 40, 11,  0,  0,  0])
    return (x > 68) & (abs(d-centre) < width)


def trousers(v, s, suffix):
    def draw(start, stop, color, mask, paint=False):
        left, right = sorted((402, 402+s*125))
        (v.paint if paint else v.fill)(
            (left, -90, max(start, top)), (right, 93, min(stop, bottom)), color,
            test=lambda u, d, h: mask(s*(u-402), d, h))

    for top, bottom, bone in [(740, 803, 'pelvis'), (803, 1070, 'thigh'+suffix),
                              (1070, 1246, 'shin'+suffix)]:
        v.use(bone)
        draw(top, bottom, 'ivory', section)
        draw(top, bottom, 'gold', lambda x, d, h: panel(x, d, h, True), True)
        if top < 856:
            if v.anime:
                draw(top, 840, 'orange', lambda x, d, h: panel(x, d, h, True), True)
            draw(top, 856, 'teal', panel, True)
            draw(top, 856, 'cream', lambda x, d, h: (x < 2.1) & (d < -48), True)
        if top == 803:
            draw(812, 1032, 'cream', lambda x, d, h:
                 (d < -29) & (abs(x-64-.045*(h-820)) < 2.2), True)
            draw(837, 871, 'cream', lambda x, d, h:
                 (d < -28) & (x < 56) & (abs(h-863+x*.39) < 2.7), True)
            draw(865, 902, 'cream', lambda x, d, h:
                 (d > 42) & (abs(h-873-x*.13) < 2.5), True)
        if bone != 'pelvis':
            # Two courses of webbing meet at the leg joint.
            draw(1041, 1098, 'rubber', lambda x, d, h:
                 (abs(h-1070+.075*d) < 24) & section(x, d, h, 4))
            draw(1044, 1096, 'graphite', lambda x, d, h:
                 (abs(abs(h-1070+.075*d)-10.8) < 8.7) & section(x, d, h, 4.8))
            draw(1055, 1080, 'leather', lambda x, d, h:
                 (x > 93) & (abs(d-27) < 14) & (abs(h-1068) < 9) & section(x, d, h, 7))
        if s < 0 and top < 900:
            # Follow the front and rear of the right hip up to the belt.
            draw(762, 864, 'brown', lambda x, d, h:
                 (abs(x-41-.83*(h-768)) < 13) & section(x, d, h, 5))
            draw(762, 864, 'leather', lambda x, d, h:
                 (abs(x-41-.83*(h-768)) < 10) & section(x, d, h, 6))
            draw(796, 818, 'silver', lambda x, d, h:
                 (abs(x-41-.83*(h-768)) < 14) & (abs(h-806+.76*(x-73)) < 7)
                 & section(x, d, h, 9))
            if top == 803:
                draw(895, 945, 'brown', lambda x, d, h:
                     (abs(h-926+.17*(x-56)) < 12.7) & section(x, d, h, 5))
                draw(895, 945, 'leather', lambda x, d, h:
                     (abs(h-926+.17*(x-56)) < 9.6) & section(x, d, h, 6))


def pockets(v):
    v.use('pelvis')
    v.box((406, -72, 799), (19, 13, 64), 'cream', r=4)
    v.box((406, -78, 799), (13, 6, 56), 'ivory', r=2)
    v.use('thigh.R')
    v.box((322, -70, 922), (23, 14, 29), 'brown', r=3, rot=(0, -9, 0))
    v.box((322, -76, 922), (19, 9, 26), 'silver', r=2, rot=(0, -9, 0))
    v.box((292, 6, 898), (21, 52, 111), 'brown', r=6)
    v.box((281, 6, 898), (12, 45, 106), 'leather', r=4)
    v.box((280, 5, 858), (19, 36, 30), 'rubber', r=5)
    v.box((277, 5, 858), (17, 28, 22), '#304D60', r=4)
    v.box((278, 5, 913), (19, 47, 85), 'leather', r=5)
    v.box((267, 5, 887), (7, 50, 24), 'brown', r=3)
    v.use('thigh.L')
    v.box((509, 1, 929), (23, 54, 91), 'taupe', r=5)
    v.box((516, 0, 929), (17, 49, 86), 'ivory', r=4)
    v.box((517, 0, 901), (21, 55, 35), 'cream', r=4)
    v.box((517, 0, 897), (24, 53, 33), 'white', r=5)
    v.box((529, 0, 914), (8, 21, 15), 'steel', r=2)


def guard(v, s, suffix):
    v.use('kneepad'+suffix)
    cx = 402+s*69
    # The front plates slope back towards the shin below the kneecap.
    def layer(top, bottom, width, depth, color):
        def shape(u, d, h):
            spread = np.interp(h, [1027, 1048, 1077, 1098, 1118],
                               [20, 30, 31, 26, 18])
            face = np.interp(h, [1027, 1048, 1076, 1101, 1118],
                             [-48, -57, -62, -46, -30])
            return ((abs(u-cx) < spread-width) &
                    (d >= face+depth+.48*np.maximum(0, abs(u-cx)-17)))
        v.fill((cx-32, -70, top), (cx+32, -9, bottom), color, test=shape)
    layer(1026, 1119, 0, 7, 'rubber')
    layer(1031, 1114, 3, 3, 'graphite')
    layer(1036, 1109, 7, 0, 'steel')
    layer(1036, 1085, 9, -2, 'silver')
    layer(1046, 1070, 12, -3, 'shine')
    v.paint((cx-22, -64, 1041), (cx+22, -49, 1054), 'steel',
            test=lambda u, d, h: abs(abs(u-cx)-16) < 3.8)


def boot(v, s, suffix):
    # Each foot points 10.5 degrees out from the direction of travel.
    angle = np.radians(10.5)
    c, k = np.cos(angle), np.sin(angle)
    cx = 402+s*77

    def draw(top, bottom, color, mask, paint=False):
        (v.paint if paint else v.fill)(
            (cx-59, -98, top), (cx+59, 93, bottom), color,
            test=lambda u, d, h: mask(c*s*(u-cx)+k*(d-33),
                                       c*(d-33)-k*s*(u-cx), h))

    def upper(x, y, h):
        front = np.interp(h, [1240, 1270, 1310, 1325, 1342, 1354, 1370],
                         [-34, -34, -36, -50, -78, -108, -116])
        back = np.interp(h, [1240, 1320, 1340], [39, 40, 47])
        return (abs(x/np.interp(h, [1240, 1320, 1370], [26, 27, 31]))**4 +
                abs((2*y-front-back)/(back-front))**4) <= 1

    for top, bottom, bone in [(1238, 1302, 'shin'), (1302, 1380, 'foot')]:
        v.use(bone+suffix)
        draw(top, bottom, 'ivory', upper)
        draw(top, bottom, 'cream', lambda x, y, h: (x < 0) & (y > 23), True)
        draw(top, bottom, 'taupe' if v.anime else 'gold',
             lambda x, y, h: (abs(x) < 23) & (y < -19) & (h < 1346), True)
        draw(top, bottom, 'cream', lambda x, y, h:
             (abs(x) < 16) & (y < -22) & (h < 1344), True)
        if bone == 'shin':
            v.box((cx, 33, 1255), (66, 86, 28), 'pine', r=8, rot=(0, 0, s*10.5))
            v.box((cx, 33, 1254), (68, 88, 22), 'teal', r=6, rot=(0, 0, s*10.5))
            v.box((cx+8*s, -8, 1249), (34, 15, 25), 'taupe', r=4, rot=(0, 0, s*10.5))
            v.box((cx+9*s, -14, 1247), (27, 9, 18), 'ivory', r=3, rot=(0, 0, s*10.5))
        else:
            draw(1317, 1358, 'teal', lambda x, y, h:
                 (y > -9) & (abs(h-1343+.67*abs(y-13)) < 8), True)
            draw(1316, 1337, 'steel', lambda x, y, h: y >= 32, True)
            draw(1344, 1375, 'cream', lambda x, y, h: y < -78, True)
            draw(1346, 1375, 'white', lambda x, y, h:
                 (y < -84) & (abs(x) < 20) & (h < 1361), True)
            draw(1341, 1349, 'teal', lambda x, y, h:
                 (y < -64) & (abs(x) < 17), True)

        # Follow the bend of the tongue down to the toe. Laces sit just proud
        # of the leather so the pattern reads from the front and side.
        def point(x, y, h):
            return (cx+s*(c*x-k*y), 33+k*x+c*y, h)

        rows = [(1276, -34), (1290, -35), (1302, -35), (1315, -40),
                (1325, -50), (1334, -64), (1342, -78)]
        lace = 'teal' if v.anime else 'graphite'
        for i, (h, y) in enumerate(rows):
            if not top <= h < bottom:
                continue
            if v.anime or i == len(rows)-1:
                v.tube(point(-15, y, h), point(15, y, h), 3.8, lace)
            else:
                h1, y1 = rows[i+1]
                for direction in [-1, 1]:
                    v.tube(point(-15*direction, y, h), point(15*direction, y1, h1),
                           3.1, lace)

    def sole(x, y, h):
        width = np.interp(y, [-120, -110, -78, -20, 16, 49], [23, 31, 34, 30, 32, 31])
        return ((abs(x) <= width) & (y >= -119) & (y <= 49) &
                (h >= 1379-9*np.clip((y+62)/65, 0, 1)))
    draw(1369, 1391, 'rubber', sole)
    draw(1387, 1398, 'graphite', lambda x, y, h: sole(x, y, h) &
         ((y >= 6) | (y < -24)) & (((y+119) % 18 < 12) | (abs(x) < 18)))


def build(v):
    for s, suffix in [(1, '.L'), (-1, '.R')]:
        trousers(v, s, suffix)
        guard(v, s, suffix)
        boot(v, s, suffix)
    pockets(v)
