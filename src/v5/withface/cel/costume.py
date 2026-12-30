"""Light expedition jackets for the two cel portraits."""
from math import sin, cos, pi, sqrt

import numpy as np

from geom import mat, box, tube
from uniform import loft, ring, strip, piping


# Anatomical cross sections in the same (x, depth, image row) frame as the head.
# A single shell spans the mock neck, yoke and chest, with shared boundary rings.
PROFILE = np.array([
    (454, 25, 27, 4), (457, 27, 29, 4), (465, 28, 30, 4),
    (472, 34, 34, 3), (477, 49, 40, 2), (482, 68, 44, 2),
    (488, 85, 47, 1), (496, 96, 49, 0), (506, 99, 50, 0),
    (518, 98, 52, -1), (532, 95, 55, -2), (547, 92, 60, -5),
    (567, 92, 65, -10),
]).T


def dimensions(h):
    return tuple(np.interp(h, PROFILE[0], row) for row in PROFILE[1:])


def chest(x, h):
    w, r, center = dimensions(h)
    return center-r*sqrt(max(0, 1-(x/w)**2))


def build(blue: bool):
    def dye(name, warm, cool):
        return mat('Jacket | '+name, cool if blue else warm)

    white = dye('Canvas', 'FFF7E4', 'F9FBFF')
    edge = dye('Seam', 'D4BFA1', 'B3C3DF')
    yoke = dye('Yoke', 'FFBF36', '38477C')
    dark = dye('Shadow', '253D47', '1D294D')
    knit = dye('Knit', '138889', '283762')
    badge = dye('Disk', '107C7D', 'FAFCFF')
    flare = dye('Solar', 'FFDA62', 'FF8D39')
    accent = dye('Signal', '44DEC6', 'FF9143')
    belt = dye('Straps', '68564B', '515474')
    seam = dye('Piping', '45393B', '282B45')
    silver = dye('Ceramic', 'C6D5D7', 'B5CBEC')
    light = dye('Highlight', 'FFFFF8', 'FFFFFF')

    # Angle-dependent seam: a curved graphic shoulder panel with one clean border.
    rows = [ring(0, d, h, w, r) for h, w, r, d in PROFILE.T[:9]]
    def border(a, offset):
        h = 511+17*sin(a)**2+offset
        w, r, d = dimensions(h)
        return (w*sin(a), d-r*cos(a), h)
    for offset in (0, 2.4):
        rows.append([border(a, offset) for a in np.arange(96)*pi/48])
    rows += [ring(0, d, h, w, r) for h, w, r, d in PROFILE.T[-3:]]
    body = loft('Flight jacket', rows, white)
    for color in (knit, yoke, accent):
        body.data.materials.append(color)
    for p in body.data.polygons:
        if len(p.vertices) == 4:
            row = min(p.vertices)//96
            p.material_index = 1 if row < 4 else 2 if row < 9 else 3 if row == 9 else 0
    piping('Detail | Rolled neck', ring(0, 4, 456, 26.4, 28.4), 1.2, dark)

    # Low cutaway collar, with a colored inset following the front surface.
    def inset(t, u, k):
        h = 473 + 64*t
        x = (2*u-1)*(3+20*(1-t)**.82)
        return (x, chest(x, h)-1.65+4*k, h)
    strip('Placket', inset, knit, 36, 16)
    for side in [0, 1]:
        outline = [inset(t, side, 0) for t in np.linspace(.09, 1, 34)]
        tube('Detail | Facing', outline, 2.05, white)

    def collar(t, u, k):
        a = .62+t*(2*pi-1.24)
        h = 456 + 9*cos(a) + u*(25+3*cos(a))
        return ((40+2*u-5*k)*sin(a), 4-(42+10*u-6*k)*cos(a), h)
    strip('Open stand collar', collar, white, 88, 8, 1)
    tube('Detail | Collar stripe', [collar(t, .19, 0) for t in np.linspace(0, 1, 110)],
         1.25, accent if blue else knit)
    for side in (0, 1):
        tube('Detail | Turned edge', [collar(side, u, 0) for u in np.linspace(0, 1, 8)],
             .9, edge)
    tube('Detail | Zip tape', [(0, chest(0, h), h) for h in range(534, 566)], 2.2, dark)
    box('Fastener', (0, -67, 543), (8, 7, 18), silver, 1.2, rot=(-22, 0, 0))
    box('Detail | Pull', (0, -70.5, 543), (4, 1.6, 10), dark, .6, rot=(-22, 0, 0))

    # The insignia lies on the fabric. All elements use the same tangent frame,
    # including the roundel on the curved sleeve.
    def roundel(place, ink):
        for rad, z, fabric in [(15, .9, dark), (13.6, 1.45, badge)]:
            rows = [[place(rad*cos(a), rad*sin(a), level) for a in np.arange(48)*pi/24]
                    for level in (-2, z)]
            # Add concentric rings so the face follows even the sleeve curvature.
            for r in [11, 8, 5, 2]:
                rows.append([place(r*cos(a), r*sin(a), z) for a in np.arange(48)*pi/24])
            loft('Detail | Mission disk', rows, fabric)
        outline = [(-9, 3), (-2, -8), (0, -9.5), (2, -8), (9, 3)]
        loft('Detail | Solar crest', [[place(x, y, z) for x, y in outline]
                                      for z in (1, 2.6)], ink)
        for h, w in [(6, 8), (9, 4.5)]:
            tube('Detail | Wave', [place(x, h, 2.1) for x in np.linspace(-w, w, 13)], .85, ink)

    roundel(lambda x, h, z: (42+x, chest(42+x, 543+h)-z, 543+h), flare)
    def plate(t, u, k):
        x, h = -58+32*t, 534+12*u
        return (x, chest(x, h)-2+4*k, h)
    strip('Call sign plate', plate, dark, 12, 3, .7)
    strip('Detail | Silver tag', lambda t,u,k: plate(.05+.9*t, .14+.72*u, k-.18),
          silver, 12, 3)
    for q in [.12, .21]:
        tube('Detail | Rank', [plate(q+.035*u, u, -.38) for u in [.2,.8]], .76, knit)

    for s in (-1, 1):
        arm = [(493, 88, 8, 9), (496, 92, 13, 19), (502, 95, 19, 25),
               (510, 97, 23, 29), (520, 100, 25, 31), (538, 103, 26, 31),
               (556, 106, 26, 30), (560, 107, 26, 30), (567, 108, 26, 30)]
        sleeve = loft('Sleeve', [ring(s*x, 10, h, w, r) for h, x, w, r in arm], yoke)
        sleeve.data.materials.append(white)
        sleeve.data.materials.append(accent)
        for p in sleeve.data.polygons:
            if len(p.vertices) == 4:
                i = min(p.vertices)//96
                p.material_index = 2 if i == 6 else 1 if i > 6 else 0

        def shoulder(d, y, z):
            h = 536+y
            levels, *sizes = np.array(arm).T
            x, w, r = [np.interp(h, levels, arr) for arr in sizes]
            return (s*(x+w*sqrt(1-(d/r)**2)+z), 10+d, h)
        roundel(shoulder, flare if blue else white)

        # Slim harness drawn over the shoulder, ending under the rear casing.
        path = np.array([(77, -31, 567), (77, -33, 551), (77, -44, 530),
                         (76, -44, 514), (75, -41, 502), (73, -34, 491),
                         (72, -23, 483), (71, -9, 479), (70, 8, 479),
                         (70, 26, 482), (68, 39, 490), (66, 48, 503),
                         (60, 55, 521), (48, 61, 541), (40, 67, 553)])
        tangent = np.gradient(path, axis=0)
        tangent[3, 1] = 0
        def strap(t, u, k):
            i = t*(len(path)-1)
            j = min(int(i), len(path)-2)
            x, d, h = path[j]*(j+1-i)+path[j+1]*(i-j)
            _, a, b = tangent[j]*(j+1-i)+tangent[j+1]*(i-j)
            distance = (1-11*k)/sqrt(a*a+b*b)
            x += 19*u-9.5
            if i <= 3:
                # The keeper holds the strap flat. Below it, wrap the entire
                # width around the jacket, with a horizontal cut at the base.
                flat, fitted = d-1, chest(x, h)-5
                face = .5*(flat+fitted-sqrt((flat-fitted)**2+4))
                drape = np.clip((h-530)/23, 0, 1)
                face += drape*drape*(3-2*drape)*(fitted-face)
                return (s*x, face+10*k, h)
            return (s*x, d+b*distance, h-a*distance)
        strip('Pack strap', strap, belt, 84, 12, .6)
        for u in [0, 1]:
            tube('Detail | Bound edge', [strap(t, u, 0) for t in np.linspace(.002, 1, 169)],
                 .86, seam)
        tube('Detail | Strap hem', [strap(.035, u, 0) for u in np.linspace(.035, .965, 24)],
             .7, seam)
        box('Keeper', (s*76, -45, 520), (23, 7, 20), dark, 2.1)
        box('Detail | Alloy', (s*76, -49, 520), (21, 3, 17), silver, 1.3)
        box('Detail | Recess', (s*76, -51, 520), (15, 2, 10), seam, .9)
        box('Detail | Beacon', (s*76, -52, 520), (10, 1.5, 3.5), accent, .6)

    box('Pack lining', (0, 55, 531), (93, 32, 72), dark, 8)
    box('Life support', (0, 76, 529), (104, 50, 76), edge, 9)
    box('Hard shell', (0, 96, 532), (96, 21, 70), white, 7)
    box('Grip', (0, 77, 492), (44, 11, 14), dark, 4)
    box('Detail | Battery', (0, 106, 516), (62, 3, 6), knit, 1.2)
    box('Detail | Signal', (0, 107, 516), (39, 3, 3), accent, 1)
    for s in [-1, 1]:
        box('Side dock', (52*s, 78, 535), (10, 26, 30), dark, 4)
        box('Detail | Cartridge', (56*s, 78, 535), (5, 22, 23), silver, 2)
        box('Detail | Lamp', (58*s, 78, 529), (3, 14, 4), light, 1)
