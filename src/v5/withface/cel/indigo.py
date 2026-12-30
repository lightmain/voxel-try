"""Midnight bob with a side part, enamel clips and broken highlights."""
import numpy as np
from geom import mesh, mat, tube


def _strip(name, v, material):
    rows, n, _ = v.shape
    faces = [(i+j, i+(j+1)%n, i+n+(j+1)%n, i+n+j)
             for i in range(0, (rows-1)*n, n) for j in range(n)]
    faces += [tuple(reversed(range(n))), tuple(range((rows-1)*n, rows*n))]
    mesh(name, v.reshape(-1, 3), faces, material)


def _curve(h, keys):
    a, *columns = np.array(keys, dtype=float).T
    k = np.clip(np.searchsorted(a, h)-1, 0, len(a)-2)
    dt = a[k+1]-a[k]
    t = (h-a[k])/dt
    for col in columns:
        # Limit the tangent when a fast sweep over the crown levels out.
        secant = np.diff(col)/np.diff(a)
        l, r = secant[:-1], secant[1:]
        middle = np.divide(2*l*r, l+r, out=np.zeros_like(l), where=l*r > 0)
        slope = np.r_[secant[0], middle, secant[-1]]
        yield col[k] + (col[k+1]-col[k])*t*t*(3-2*t) + dt*t*(1-t)*(
            (1-t)*slope[k]-t*slope[k+1])


def _cap(color):
    theta = np.linspace(-np.pi, np.pi, 120, endpoint=False)
    limit = np.interp(np.abs(np.degrees(theta)), [0, 30, 54, 73, 90, 112, 145],
                      [316, 322, 345, 367, 362, 408, 418])
    h = 247.3 + np.linspace(0, 1, 60)[:, None]**1.55*(limit-247.3)
    x, y = _curve(h, [(247.3, 5, 7), (249, 15, 18), (255, 27, 29), (266, 45, 49),
                      (293, 70, 75), (326, 77, 83), (376, 72, 81),
                      (418, 69, 76), (447, 63, 66)])
    shell = np.stack((x*np.sin(theta), 4-y*np.cos(theta), h), axis=2)
    inside = [0, 4, 354]
    rim = [inside+(shell[-1]-inside)*t for t in (.91, .7, .4, .18, .02)]
    _strip('Lock | Underlayer', np.vstack([shell, rim]), color)


def _lock(name, keys, color, palette, flash=None, seam=False):
    """Each section is a flattened leaf with one curved face and sharp edges.
    Keys give height, centre, half-width and orientation around the scalp.
    """
    def sample(h, u, back=False, shift=0):
        x, d, w, a = _curve(h, keys)
        w, a = np.maximum(w, .16), np.radians(a)
        r = ((1-u*u)*(.29*w+.35) if not back else -.22*w*(1-u*u)) + shift
        return np.stack(np.broadcast_arrays(x+u*w*np.cos(a)+r*np.sin(a),
                         d+u*w*np.sin(a)-r*np.cos(a), h), axis=-1)

    h = np.linspace(keys[0][0], keys[-1][0], 65)[:, None]
    front = sample(h, np.linspace(-1, 1, 13))
    rear = sample(h, np.linspace(.75, -.75, 7), True)
    _strip('Lock | '+name, np.concatenate([front, rear], axis=1), palette[color])

    def brush(a, b, start, end, width, ink):
        t = np.linspace(.002, .998, 16)[:, None]
        phi = np.linspace(0, 2*np.pi, 8, endpoint=False)
        u = a+t*(b-a)+width*np.sin(np.pi*t)**.78*np.sin(phi)
        points = sample(start+t*(end-start), u, shift=.12+.115*np.cos(phi))
        _strip('Detail | '+ink, points, palette[ink])

    if flash:
        height, direction = flash
        # Stepped, asymmetric glints broken across adjacent sheets of hair.
        for a, b, start, end, width, color in [
                (-.58, -.43, -3, 2, .08, 'light'), (-.31, -.03, -6, 5, .21, 'light'),
                (.04, .21, -4, 2, .13, 'light'), (.29, .53, -7, 3, .08, 'light'),
                (.57, .65, -3, 1, .04, 'ice'), (-.29, -.16, -4, 1, .05, 'ice')]:
            brush(a*direction, b*direction, height+start, height+end, width, color)
    if seam:
        lo, hi = h[0, 0], h[-1, 0]
        brush(-.69, -.46, lo+.21*(hi-lo), lo+.92*(hi-lo), .022, 'ink')
        brush(.49, .72, lo+.52*(hi-lo), lo+.94*(hi-lo), .024, 'edge')
    return sample


def _back(lock):
    for i, a in enumerate([103, 123, 146, 164, 187, 210, 232, 256]):
        def p(h, deg, r, w):
            t = np.radians(a+deg)
            return h, r*np.sin(t), 4-1.09*r*np.cos(t), w, a+deg
        side = 1 if a < 180 else -1
        end = [454, 466, 445, 452, 461, 449, 471, 456][i]
        lock('Nape', [(276, 10, 24, 5, a), p(322, 8, 71, 19),
                      p(378, 4, 70, 22), p(423, -4, 70, 18),
                      p(end-12, -6, 72, 11), p(end, -10, 62, .18)], 1+i%2)
        end -= [23, 16, 21, -9, 40, 19, 33, 12][i]
        root = (247.5, 5, 7, 4, a)
        lock('Mantle', [root, p(252, 8, 24, 11), p(264, 8, 47, 15), p(298, 11, 71, 22),
              p(339, 7, 77, 22), p(381, 5, 75, 17), p(end-10, 3, 79, 10),
              p(end, 5*side, 85 if i%2 else 71, .18)],
             3 if i%3 else 2, (300+3*i%7, side), i%2==0)


def _temples(s, lock):
    def rows(knots):
        return [(h, s*x, d, width, s*a) for h, x, d, width, a in knots]
    lock('Behind ear', rows([(259, 23, 2, 8, 78), (291, 64, 10, 21, 95),
        (336, 75, 14, 22, 104), (382, 70, 27, 14, 112),
        (421, 77, 23, 22, 96), (442, 83, 14, 13, 79),
        (457, 94, 7, .15, 52)]), 3, (311, -s), True)
    lock('Returning tip', rows([(337, 62, 27, 14, 116),
        (383, 68, 32, 16, 116), (426, 74, 7, 15, 78),
        (447, 80, 0, 8, 55), (466, 73, -18, .14, 47)]), 2)
    lock('Inner curtain', rows([(299, 47, -33, 12, 48),
        (353, 62, -31, 20, 71), (389, 64, -28, 16, 66),
        (427, 65, -25, 14, 51), (449, 59, -37, 7, 39),
        (460, 46, -45, .15, 37)]), 1)
    lock('Silhouette', rows([(258, 18, -14, 11, 38),
        (282, 58, -27, 20, 67), (322, 76, -18, 22, 78),
        (350, 79, -9, 18, 88), (372, 72, 2, .18, 87)]), 3, (306, s))
    lock('Framing lock', rows([(266, 30, -34, 6, 33),
        (313, 56, -54, 17, 56), (354, 64, -46, 15, 52),
        (394, 62, -43, 12, 49), (430, 55, -50, 8, 41),
        (446 if s<0 else 437, 41, -53, .15, 27)]), 3, (310, s), True)
    lock('Split ends', rows([(328, 61, -49, 6, 44),
        (363, 69, -44, 9, 54), (398, 68, -38, 8, 46),
        (423, 64, -44, 4, 37), (442, 59, -51, .18, 25)]), 2)


def _fringe(lock):
    lock('Fringe shadow', [(268, 12, -38, 12, 10), (294, 0, -68, 32, 0),
         (317, -11, -77, 30, -8), (338, -28, -75, 23, -21),
         (354, -49, -62, .16, -43)], 1)
    lock('Cross sweep', [(249, 10, -4, 8, -12), (261, -20, -44, 24, -24),
         (296, -49, -58, 27, -44), (326, -69, -44, 20, -55),
         (351, -80, -29, 9, -58), (368, -89, -13, .14, -64)],
         3, (302, -1), True)
    lock('Side part', [(247, 13, 1, 5, 34), (258, 32, -36, 15, 37),
         (285, 47, -57, 22, 38), (317, 52, -66, 20, 41),
         (344, 61, -60, 12, 48), (362, 69, -48, .12, 55)], 4, (308, 1), True)
    lock('Right bang', [(262, 21, -35, 8, 24), (294, 30, -74, 15, 20),
         (322, 38, -78, 14, 26), (344, 48, -73, 6, 26),
         (361, 52, -65, .14, 31)], 3, (305, 1))
    lock('Feather', [(270, 20, -43, 4, 12), (299, 22, -77, 8, 16),
         (327, 24, -82, 6, 16), (345, 32, -80, .14, 18)], 2)
    lock('Long bang', [(249, 13, -11, 6, 10), (265, 7, -55, 18, 0),
         (298, -3, -80, 22, -4), (324, -17, -83, 18, -12),
         (347, -35, -78, 9, -20), (359, -47, -72, .12, -33)], 3, (304, -1), True)
    clip = lock('Layer', [(253, 4, -16, 9, -13), (270, -21, -59, 17, -24),
         (303, -40, -77, 23, -28), (334, -54, -70, 17, -34),
         (355, -68, -58, 7, -42), (373, -74, -42, .14, -51)], 4, (301, -1), True)
    lock('Broken fringe', [(288, -10, -77, 9, -7), (313, -16, -85, 13, -10),
         (332, -21, -86, 9, -16), (352, -29, -81, .13, -16)], 3, (301, -1))
    lock('Centre tip', [(266, 17, -53, 5, 10), (295, 12, -80, 13, 5),
         (323, 10, -86, 11, 4), (346, 3, -84, 7, 0),
         (369, -3, -80, .12, -6)], 4, (307, 1), True)
    lock('Centre split', [(305, 15, -84, 4, 6), (325, 17, -86, 5, 9),
         (342, 15, -84, 3, 8), (358, 8, -81, .14, 6)], 2)
    return clip


def build():
    palette = {i: mat('Hair | Midnight '+str(i), code) for i, code in enumerate(
        ['171832', '1D1D3C', '27274A', '35365C', '41436C'])}
    palette.update(light=mat('Gleam | Lilac', '7074AB'), ice=mat('Gleam | Silver', 'ABBBE5'),
                   ink=mat('Hair | Ink', '171633'), edge=mat('Gleam | Edge', '575E93'))

    def lock(name, keys, color, flash=None, seam=False):
        return _lock(name, keys, color, palette, flash, seam)

    _cap(palette[2])
    _back(lock)
    for s in (-1, 1):
        _temples(s, lock)
    surface = _fringe(lock)
    for y, length in [(322, .64), (330, .47)]:
        t = np.linspace(-1, 1, 16)
        curve = surface(y+3*t, t*length, shift=1.4)
        tube('Lock | Enamel clip', curve, 2.15, mat('Hair | Saffron', 'FF943A'))
        tube('Detail | Clip gleam', curve+[0, -1.8, -.8], .47,
             mat('Gleam | Enamel', 'FFDB91'))
    for s in (-1, 1):
        h = np.linspace(356, 445, 30)
        x, y = _curve(h, [(356, 70, -44), (389, 76, -37),
                          (419, 83, -22), (445, 91, -8)])
        tube('Detail | Flyaway', np.stack((s*x, y, h), axis=1),
             np.linspace(1.26, .09, len(h))**.71, palette[2])
