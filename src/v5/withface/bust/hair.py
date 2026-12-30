"""Swept, sculpted hair. Heights follow the character sheets, down from the crown."""
import numpy as np
from geom import mesh, mat


def _shell(name, rings, material):
    # Tuck the hair behind the ear and leave clearance for the left receiver.
    x, d, h = rings.transpose(2, 0, 1)
    inset = np.clip((39-abs(d))/20, 0, 1)*np.clip((44-abs(h-375))/24, 0, 1)
    x -= np.sign(x)*np.maximum(0, abs(x)-56)*inset*np.where(x>0, .54, .68)
    h -= 10*np.exp(-((x+32)/21)**2-((d+73)/25)**2-((h-347)/32)**2)
    rows, n, _ = rings.shape
    faces = [(i+(j-1)%n, i+j, i+j+n, i+(j-1)%n+n)
             for i in range(0, (rows-1)*n, n) for j in range(n)]
    faces.extend([tuple(reversed(range(n))), tuple(range((rows-1)*n, rows*n))])
    return mesh('Hair | '+name, rings.reshape(-1, 3).tolist(), faces, material)


def _curve(keys, steps=8):
    """Catmull-Rom interpolation of centres and cross-section dimensions."""
    keys = np.asarray(keys, dtype=float)
    a = np.vstack((2*keys[0]-keys[1], keys, 2*keys[-1]-keys[-2]))
    t = np.linspace(0, 1, steps, endpoint=False)[:, None]
    result = []
    for p, q, r, s in zip(a, a[1:], a[2:], a[3:]):
        result.extend(q + .5*t*((r-p) + t*((2*p-5*q+4*r-s) + t*(3*(q-r)+s-p))))
    return np.vstack((result, keys[-1]))


def _unit(x):
    return x/np.linalg.norm(x, axis=-1, keepdims=True)


def _frame(keys):
    path = _curve(keys)
    centres = path[:, :3]
    tangent = _unit(np.gradient(centres, axis=0))
    radial = centres - [0, 3, 350]
    radial[:, 2] = np.minimum(radial[:, 2], 0)
    side = _unit(np.cross(tangent, radial))
    front = np.cross(side, tangent)
    w, t = np.maximum(.12, path[:, 3:].T)
    return centres, side*w[:, None], front*t[:, None]


def _ribbon(name, keys, color, palette, glint=0):
    # The section is broad across the head and shallow along its normal.
    # Subtle longitudinal flutes keep the reflected light aligned with the hair.
    c, w, t = _frame(keys)
    def surface(theta):
        x = np.sin(theta)
        y = np.cos(theta)*(1 + .038*np.sin(10*x+.2) + .017*np.sin(22*x+1.3))
        return c[:, None, :] + w[:, None, :]*x[..., None] + t[:, None, :]*y[..., None]
    theta = np.linspace(0, 2*np.pi, 36, endpoint=False)
    _shell(name, surface(theta), palette[color])
    if glint:
        # Inlaid accents taper before both ends. They track the same surface
        # through the crest of each lock, including its fluted section.
        for i, (offset, width, start, end) in enumerate([
                (.32, .054, .24, .83), (.50, .014, .31, .61), (-.73, .024, .37, .91)]):
            a, b = int(len(c)*start), int(len(c)*end)
            phase = np.linspace(0, np.pi, b-a)
            ang = np.linspace(0, 2*np.pi, 8, endpoint=False)
            angles = np.full((len(c), 8), glint*offset)
            angles[a:b] += ((width*np.sin(phase)[:, None]+.001)*np.sin(ang) +
                            glint*.15*np.cos(phase[:, None]))
            stripe = surface(angles)[a:b]
            stripe += (_unit(t[a:b])[:, None, :]*np.cos(ang)[:, None] *
                       (.11*np.sin(phase)[:, None, None]+.001))
            _shell(name+' | ribbon', stripe, palette[6 if i==2 else 5])


def _cap(anime, palette):
    phi = np.linspace(-np.pi, np.pi, 128, endpoint=False)
    edge = np.radians(np.interp(np.abs(np.degrees(phi)),
                     [0, 27, 50, 65, 80, 93, 105, 125, 180],
                     [64, 67, 78, 94, 91, 88, 108, 139, 153]))
    a = np.linspace(.018, 1, 52)[:, None]*edge
    h = 350-89*np.cos(a)
    r = np.sin(a.clip(0, 1.78 if anime else 2.36))
    x = 70*r*np.sin(phi)
    y = 5-83*r*np.cos(phi)
    rings = np.stack((x, y, h), axis=2)
    # Return along the inside of the hairline, hiding the edge inside the skull.
    rim = rings[-1]
    inside = np.array([0, 4, 350])
    inner = [inside+(rim-inside)*k for k in (.97, .87, .70, .45, .20, .04)]
    _shell('Foundation', np.vstack((rings, inner)), palette[0])


def _back(anime, lock):
    # Overlapping, unequal panels fan out from the offset side part. A short
    # tucked nape on the chestnut version, longer turned-out ends on the bob.
    for i, angle in enumerate([110, 133, 157, 181, 204, 226, 249]):
        def p(deg, r, h, width, thickness):
            a = np.radians(angle+deg)
            return (r*np.sin(a), 6-r*1.16*np.cos(a), h, width, thickness)
        swing = 1 if angle < 180 else -1
        end = (449 if anime else 426) + [0, -10, 1, 1, -5, 3, -3][i]
        flare = [6, 0, 4, -2, 6, 1, 8][i]
        lock('Nape', 1+i%2, [
            (13, 15, 268, 7, 6), p(12, 44, 295, 18, 9),
            p(5, 63, 342, 20, 11), p(3, 68 if anime else 60, 386, 21, 11),
            p(-3, 69+flare if anime else 50, end-15, 14, 7),
            p(-7*swing, 68+flare if anime else 41, end, 1.5, .85)])
        tip = 404+[6, -8, 2, 12, 1, -2, 7][i]+(25 if anime else 0)
        lock('Crown', [2, 3, 2, 3, 3, 2, 3][i], [
            (16, -11, 265, 4, 3), p(7, 29, 267, 14, 6),
            p(14, 57, 293, 20, 9), p(15, 69, 334, 24, 11),
            p(13, 71 if anime else 69, 374, 20, 10),
            p(8, 74 if anime else 63, tip-8, 9, 5),
            p(3, 78 if anime else 57, tip, .4, .3)], 1 if i%2 else -1)
    for s in (-1, 1):
        end = 447 if anime else 417
        lock('Behind ear', 2, [
            (8, 4, 267, 8, 5), (49*s, 11, 293, 17, 12),
            (66*s, 17, 333, 19, 12), (66*s, 29, 373, 15, 8),
            ((76 if anime else 58)*s, 26, end-18, 18, 8),
            ((79 if anime else 49)*s, 14, end, 3, 1)], s)
        if anime:
            lock('Turned ends', 3, [
                (57*s, 34, 322, 12, 6), (68*s, 30, 358, 15, 8),
                (73*s, 24, 391, 16, 7), (80*s, 15, 423, 10, 6),
                (92*s, 4, 441, .4, .3)], -s)


def _temples(anime, lock):
    for s in (-1, 1):
        end = 443 if anime else (406 if s > 0 else 422)
        lock('Temple shadow', 1, [
            (42*s, -27, 298, 12, 10), (57*s, -32, 335, 21, 10),
            (59*s, -28, 373, 13, 9), (57*s, -25, end-11, 9, 5),
            (54*s, -18, end, 1.5, 1)])
        lock('Side sweep', 2, [
            (17, -17, 264, 10, 4), (46*s, -24, 282, 16, 9),
            (66*s, -18, 314, 23, 10), (71*s, -11, 342, 17, 9),
            (73*s, 12, 357, 3, 2)], s)
        lock('Cheek', 3, [
            (39*s, -43, 296, 8, 7), (55*s, -49, 327, 16, 11),
            (57*s, -44, 363, 12, 8), (54*s, -40, end-21, 8, 5),
            ((47 if anime else 54)*s, -26, end+1, .35, .2)], -s)
        lock('Temple silk', 4, [
            (51*s, -47, 322, 6, 3), (54*s, -51, 351, 5, 3),
            (51*s, -49, 380, 2, 2), (52*s, -38, end-9, .14, .12)])


def _fringe(anime, lock):
    lock('Part return', 3, [
        (13, 17, 270, 7, 5), (30, -17, 269, 15, 8),
        (41, -44, 289, 21, 11), (53, -54, 316, 20, 13),
        (60, -50, 343, 13, 8), (68, -36, 365, .3, .2)], 1)
    lock('Part edge', 4, [
        (22, -33, 276, 6, 4), (34, -57, 291, 10, 7),
        (43, -68, 316, 10, 6), (48, -67, 340, 3, 3),
        (56, -60, 351, .25, .2)], -1)
    lock('Lower fringe', 2, [
        (19, -31, 276, 9, 4), (6, -54, 294, 24, 12),
        (-10, -70, 314, 23, 11), (-31, -70, 333, 20, 12),
        (-54, -56, 350, 15, 11), (-79, -34, 370, .45, .35)])
    lock('Falling curl', 3, [
        (16, -43, 280, 9, 5), (14, -66, 298, 15, 12),
        (3, -76, 319, 13, 10), (-6, -79, 335, 8, 7),
        (-13, -77, 357 if anime else 344, .45, .3)], 1)
    lock('Part wisp', 4, [
        (13, -47, 285, 4, 2), (20, -67, 303, 6, 4),
        (15, -78, 321, 5, 4), (5, -81, 346 if anime else 336, .22, .2)])
    lock('Long arc', 3, [
        (15, 16, 267, 10, 6), (0, -12, 265, 19, 7),
        (-25, -42, 279, 23, 10), (-48, -55, 307, 24, 12),
        (-65, -49, 338, 18, 10), (-76, -40, 351, 8, 5),
        (-85, -30, 359, .4, .3)], 1)
    lock('Forelock', 4, [
        (19, 4, 266, 6, 4), (12, -35, 270, 17, 10),
        (0, -64, 287, 22, 12), (-25, -77, 309, 21, 12),
        (-50, -73, 332, 16, 10), (-66, -59, 350, 9, 6),
        (-78, -43, 362, .3, .25)], -1)
    lock('Silk', 3, [
        (4, -69, 289, 3, 2), (-13, -84, 309, 6, 5),
        (-30, -86, 329, 5, 4), (-51, -76, 348, .18, .15)], 1)
    if anime:
        lock('Split fringe', 2, [
            (1, -74, 296, 6, 4), (-9, -83, 318, 10, 7),
            (-21, -81, 334, 8, 6), (-28, -76, 350, .25, .22)], -1)


def build(anime: bool):
    colors = (['1D1A32', '242039', '302D49', '393754', '474369', '646189', '28243F']
              if anime else
              ['502621', '693024', '853D29', '9E4C31', 'B45C39', 'CD7C4D', '743320'])
    palette = [mat(f'Hair {i}', color, .52) for i, color in enumerate(colors)]
    for m in palette:
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .22

    def lock(name, color, keys, glint=0):
        _ribbon(name, keys, color, palette, glint)

    _cap(anime, palette)
    _back(anime, lock)
    _temples(anime, lock)
    _fringe(anime, lock)
