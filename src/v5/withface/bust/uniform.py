"""Tailored field uniform for the two portrait studies, in reference pixels."""
from math import pi, sin, cos, sqrt

import numpy as np

from geom import box, mat, mesh, tube


def loft(name, rows, material, bevel=0):
    n = len(rows[0])
    vertices = [p for row in rows for p in row]
    faces = [(a+i, a+j, a+j+n, a+i+n) for a in range(0, len(vertices)-n, n)
             for i in range(n) for j in [(i+1) % n]]
    faces.extend([tuple(reversed(range(n))), tuple(range(len(vertices)-n, len(vertices)))])
    ob = mesh(name, vertices, faces, material, bevel=bevel)
    for poly in ob.data.polygons:
        if len(poly.vertices) > 4:
            poly.use_smooth = False
    return ob


def strip(name, shape, material, m=32, n=12, bevel=.4):
    """Sweep a closed band. The third argument to shape selects outer or inner skin."""
    rows = []
    for t in np.linspace(0, 1, m+1):
        rows.append([shape(t, u, k) for k in (0, 1)
                     for u in np.linspace(k, 1-k, n+1)])
    return loft(name, rows, material, bevel)


def ring(cx, cy, h, rx, ry):
    return [(cx+rx*sin(t), cy-ry*cos(t), h) for t in np.arange(96)*pi/48]


def piping(name, path, radius, material):
    # Join the last cross-section directly to the first, without overlapping caps.
    path = np.array(path)
    tangent = np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    side = np.cross(tangent, (0, 0, 1))
    side /= np.linalg.norm(side, axis=1)[:, None]
    up = np.cross(side, tangent)
    points = [p+radius*(x*cos(a)+y*sin(a)) for p, x, y in zip(path, side, up)
              for a in np.arange(12)*pi/6]
    faces = [(i+j, i+(j+1)%12, k+(j+1)%12, k+j)
             for i in range(0, len(points), 12) for k in [(i+12) % len(points)]
             for j in range(12)]
    mesh(name, points, faces, material)


# Height, shoulder radius, depth radius, depth centre.
BODY = np.array([(455, 36, 38, 2), (465, 51, 46, 2), (472, 75, 51, 1),
                 (480, 98, 56, 0), (489, 108, 59, 0), (504, 112, 61, 0),
                 (515, 111, 62, 0), (535, 105, 64, 0), (552, 101, 67, -3),
                 (567, 100, 71, -6)]).T


def body(h):
    return tuple(np.interp(h, BODY[0], row) for row in BODY[1:])


def front(x, h):
    w, r, d = body(h)
    return d - r*sqrt(max(0, 1-(x/w)**2))


def build(anime: bool):
    def dye(name, warm, cool, rough=.62, metal=0):
        return mat('Field | '+name, cool if anime else warm, rough, metal)

    canvas = dye('Canvas', 'F7F1E0', 'F0F1F5')
    edging = dye('Binding', 'D3C6AE', 'C2C6D3')
    thread = dye('Thread', 'FFF8E5', 'FAFAFF')
    yoke = dye('Shoulder twill', 'F4B636', '424B73')
    trim = dye('Piping', 'C88625', '293052')
    knit = dye('Rib knit', '1A7978', '293456')
    rib = dye('Rib edge', '268787', '34405F')
    lining = dye('Lining', '10484B', '161A30')
    leather = dye('Harness', '6E6050', '605953')
    welt = dye('Leather edges', '3E352F', '383437')
    stitch = dye('Waxed linen', 'BA9F76', 'ABA49B')
    metal = dye('Brushed alloy', 'BAC1C3', 'B6BCCD', .3, .65)
    dark = dye('Gunmetal', '41484B', '343A4B', .36, .49)
    badge = dye('Enamel', '137F7B', 'F5F7FE', .36)
    sun = dye('Insignia', 'FFD259', 'FB8830', .39)

    # Light jacket and separate shoulder yoke. Each layer follows the chest's taper.
    loft('Jacket', [ring(0, d, h, w, r) for h, w, r, d in BODY.T], canvas)
    def shoulder(t, u, k):
        a = u*2*pi
        h = 458 + t*(49 + 21*abs(sin(a))**1.65)
        w, r, d = body(h)
        return ((w+1.25-2*k)*sin(a), d-(r+1.25-2*k)*cos(a), h)

    # Full revolutions have no side seam, use the inside of the jacket as backing.
    rows = [[shoulder(t, u, 0) for u in np.arange(96)/96] for t in np.linspace(0, 1, 28)]
    rows += [[shoulder(1, u, 1) for u in np.arange(96)/96]]
    rows += [ring(0, 0, 516, 94, 48)]
    loft('Yoke', rows, yoke)
    piping('Yoke edge', [shoulder(1, u, 0) for u in np.arange(144)/144], .78, trim)
    piping('Yoke topstitch', [shoulder(.95, u, 0) for u in np.arange(144)/144], .38, thread)

    # High ribbed underlayer with exposed placket.
    loft('Mock neck', [ring(0, 2, h, w, r) for h, w, r in
         [(445, 33, 34), (447, 36, 37), (452, 36, 37), (465, 38, 42),
          (476, 41, 47), (480, 41, 47)]], knit)
    piping('Folded neckline', ring(0, 2, 447, 35, 36), 1.8, lining)
    for a in np.arange(-1.4, 1.41, .087):
        tube('Neck rib', [(w*sin(a), 2-r*cos(a), h) for h, w, r in
             [(449, 36, 37), (452, 36, 37), (465, 38, 42)]], .36, rib)

    def insert(t, u, k):
        h = 457 + 84*t
        x = (2*u-1)*(5+25*(1-t)**.84)
        return (x, front(x, h)-2.7+5*k, h)
    strip('Inset', insert, knit)
    for i in [1, 2]:
        t = .3+.08*i
        tube('Collar rib', [insert(t, u, 0) for u in np.linspace(0, 1, 35)], .48, rib)
    for side in [0, 1]:
        edge = [insert(t, side, 0) for t in np.linspace(.02, 1, 41)]
        tube('Jacket facing', edge, 3.1, edging)
        tube('Fine piping', [(x, d-2.5, h) for x, d, h in edge], .85, thread)

    # The collar is a thick open arc, rising higher behind the neck.
    def collar(t, u, k):
        a = .58 + t*(2*pi-1.16)
        h = 446 + 8*cos(a) + u*(36 + 5*cos(a))
        return ((51-3*u-9*k)*sin(a), 2-(56+2*u-10*k)*cos(a), h)
    strip('Standing collar', collar, canvas, 96, 6, 1.4)
    for u, r, fabric in [(.085, .6, edging), (.87, .5, edging), (1, 1.2, thread)]:
        tube('Collar seam', [collar(t, u, 0) for t in np.linspace(0, 1, 112)], r, fabric)

    for x in [-3.3, 3.3]:
        tube('Zip tape', [(x, front(x, h)-.4, h) for h in range(536, 565, 2)], 2.7, dark)
    for h in range(538, 563, 3):
        box('Zip tooth', (0, front(0, h)-3, h), (6, 2.4, 1.8), metal, .6)
    box('Slider', (0, -69, 542), (11, 9, 10), dark, 2)
    box('Pull', (0, -75, 552), (9, 6, 22), metal, 1.4, rot=(-18, 0, 0))
    box('Pull inlay', (0, -78, 553), (5, 1.5, 12), dark, .5, rot=(-18, 0, 0))

    def insignia(place, peak):
        for radius, lift, cloth in [(18, 1.1, lining), (16.3, 1.8, badge)]:
            rows = [[place(radius*cos(a), radius*sin(a), dz) for a in np.arange(64)*pi/32]
                    for dz in (-2, lift)]
            loft('Mission roundel', rows, cloth, .45)
        # Raised enamel sunrise and soil lines.
        outline = [(-10, 3), (-3, -9), (0, -11), (3, -9), (10, 3)]
        loft('Sunrise', [[place(x, y, dz) for x, y in outline]
                         for dz in (1.4, 3.2)], peak, .55)
        for w, h in [(9, 6), (6, 9)]:
            tube('Horizon', [place(x, h, 2.5) for x in [-w, w]], .85, peak)

    insignia(lambda x, h, k: (46+x, -63+.30*x-.27*h-k, 545+h), sun)
    box('Identity plate', (-45, -62, 544), (37, 6, 14), dark, 2, rot=(-10, 0, -16))
    box('Satin inlay', (-46, -65, 544), (33, 2, 10), metal, 1, rot=(-10, 0, -16))

    for s in (-1, 1):
        sleeve = [(480, 95, 6, 8), (483, 99, 15, 19), (490, 103, 22, 29),
                  (499, 106, 27, 36), (512, 108, 30, 39), (533, 112, 31, 39),
                  (554, 116, 31, 37), (567, 117, 31, 37)]
        loft('Shoulder cap', [ring(s*x, 16, h, w, r) for h, x, w, r in sleeve], yoke)
        for a in [-1.09, 1.09]:
            tube('Sleeve seam', [(s*(x+w*cos(a)), 16+r*sin(a), h)
                 for h, x, w, r in sleeve[:-1]]+[(s*(117+31*cos(a)), 16+37*sin(a), 566)],
                 .82, trim)
        insignia(lambda x, h, k: (s*(143+.18*h+k), 16+x, 534+h), sun if anime else canvas)

        # Padded shoulder straps, with two contrasting rows of topstitching.
        path = np.array([(89, -30, 563), (88, -49, 554), (86, -54, 537),
                         (84, -54, 516), (82, -49, 496), (80, -40, 481),
                         (78, -23, 470), (77, -6, 466), (77, 12, 466),
                         (76, 31, 470), (74, 48, 484), (73, 58, 504),
                         (67, 65, 526), (59, 70, 551), (52, 75, 562)])
        def strap(t, u, k):
            i = t*(len(path)-1)
            j = min(int(i), len(path)-2)
            x, d, h = path[j]*(j+1-i)+path[j+1]*(i-j)
            _, a, b = path[min(j+2, len(path)-1)]-path[max(j-1, 0)]
            offset = (2-14*k)/sqrt(a*a+b*b)
            return (s*(x+28*u-14), d+b*offset, h-a*offset)
        strip('Load strap', strap, leather, 42, 5, 1.8)
        for u in [0, 1]:
            tube('Bound edge', [strap(t, u, 0) for t in np.linspace(0, 1, 85)], 1.2, welt)
            tube('Saddle stitch', [strap(t, .1+.8*u, 0) for t in np.linspace(0, 1, 85)],
                 .48, stitch)
        box('Buckle', (s*85, -56, 519), (32, 10, 30), dark, 2.6)
        box('Buckle bezel', (s*85, -61, 519), (29, 5, 27), metal, 2.1)
        box('Buckle recess', (s*85, -63.5, 519), (20, 1.9, 15), welt, .9)
        box('Strap return', (s*85, -64, 519), (16, 2, 9), leather, .8)

    box('Back plate', (0, 68, 526), (108, 41, 82), dark, 7)
    box('Sample pack', (0, 99, 525), (124, 66, 84), edging, 8)
    for s in (-1, 1):
        box('Handle socket', (s*23, 101, 486), (11, 18, 29), dark, 3)
        box('Pack frame', (s*62, 103, 538), (12, 35, 39), metal, 3)
    box('Grip', (0, 101, 474), (55, 18, 11), leather, 3)
    box('Lid', (0, 134, 529), (116, 20, 76), canvas, 6)
    box('Pack emblem', (-28, 144, 539), (24, 4, 8), sun, 1)
    box('Pack emblem', (-28, 144, 532), (9, 4, 15), sun, 1)
