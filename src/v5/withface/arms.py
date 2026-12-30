"""Sleeve panels, half gloves and the field tablet, in reference pixels."""
from math import cos, radians, sin

import numpy as np


def _sleeve(v, s, side):
    def point(x, d, h):
        return 402 + s*x, d, h

    def cut(rows, mat, **kw):
        v.loft([(h, 402+s*x, d, rx, ry) for h, x, d, rx, ry in rows],
               mat, p=2.38, **kw)

    def patch(h0, h1, mat, test):
        # Local coordinates a (outside) and b (towards the back) follow
        # the centreline. Sleeve edges are perpendicular to this line.
        def mask(u, d, h):
            a = s*(u-402) - (141 + (h-677)*.225)
            slope = np.where(h <= 677, .12, -.31)
            b = d - (42 + (h-677)*slope)
            return test(a, b, h + .225*a + slope*b)
        v.paint((402+min(70*s, 215*s), -38, h0),
                (402+max(70*s, 215*s), 92, h1), mat, test=mask)

    v.use('upper_arm'+side)
    cut([(481, 97, 19, 8, 13), (486, 99, 21, 19, 26),
         (496, 103, 24, 27, 35), (512, 107, 24, 31, 40),
         (534, 110, 25, 32, 40), (559, 115, 28, 31, 36),
         (581, 119, 31, 30, 35), (618, 128, 34, 29, 33),
         (645, 133, 39, 30, 34), (654, 136, 40, 29, 33),
         (663, 137, 40, 24, 26), (678, 141, 42, 22, 21)],
        'ivory', under=True)
    patch(551, 669, 'cream', lambda a,b,t: (a < -12) | (abs(a-14)<3))
    patch(475, 569, 'gold', lambda a,b,t:
          t < 562 - .58*np.maximum(0, abs(b)-22) + .73*np.minimum(0, a-3))
    patch(482, 523, 'lemon', lambda a,b,t: (t<505) & (abs(b)<30))
    # The emblem follows the outside of the sleeve.
    shield, peak = ('white', 'orange') if v.anime else ('teal', 'white')
    patch(506, 562, shield, lambda a,b,t: (a>14) & (abs(b)<21) &
          (abs(t-540)<18) & (abs(b)+abs(t-540)<30))
    patch(514, 550, peak, lambda a,b,t:
          (a>17) & (t>=526+1.55*abs(b)) & (t<548))
    turn = (-6, 12*s, 0)
    edge, cloth, trim = ('taupe', 'cream', 'white') if v.anime else ('ochre', 'gold', 'lemon')
    v.box(point(151, 32, 589), (15, 39, 45), edge, r=4, rot=turn)
    v.box(point(154, 32, 590), (12, 36, 40), cloth, r=3, rot=turn)
    v.box(point(153, 32, 576), (16, 42, 16), edge, r=3, rot=turn)
    v.box(point(153, 32, 573), (17, 42, 14), cloth, r=3, rot=turn)
    v.box(point(155, 32, 567), (10, 37, 5), trim, r=2, rot=turn)
    patch(638, 684, 'steel', lambda a,b,t: t>656)
    patch(650, 684, 'graphite', lambda a,b,t: t>668)
    v.oval(point(141, 42, 674), (29, 32, 26), 'graphite')
    v.box(point(143, 66, 677), (42, 25, 54), 'graphite', r=9, rot=turn)
    frame, pad = ('#546782', '#7E93A8') if v.anime else ('#617D83', '#859DA0')
    v.box(point(143, 72, 677), (37, 18, 48), frame, r=7, rot=turn)
    v.box(point(143, 77, 673), (29, 12, 30), pad, r=4, rot=turn)

    v.use('forearm'+side)
    cut([(672, 141, 42, 22, 23), (685, 142, 39, 28, 28),
         (695, 144, 36, 29, 31), (720, 151, 27, 28, 30),
         (753, 159, 16, 26, 28), (784, 166, 6, 23, 24),
         (805, 171, 1, 22, 23), (815, 172, -3, 19, 21)], 'ivory')
    patch(670, 803, 'cream', lambda a,b,t: (a < -13) | (abs(a-12)<3))
    patch(666, 709, 'steel', lambda a,b,t: t<692)
    patch(666, 703, 'graphite', lambda a,b,t: t<681)
    turn = (17, 12*s, 0)
    v.oval(point(169, 3, 797), (27, 30, 16), 'ochre', p=4, rot=turn)
    v.oval(point(169, 3, 796), (28, 31, 14), 'gold', p=4, rot=turn)
    # Inset continues around the front quarter of the cuff, beneath
    # the watch on the specialist's left.
    inset = 'orange' if v.anime else 'teal'
    patch(768, 812, inset, lambda a,b,t:
          (a > 11) & (b < 19) & (abs(t-796) < 7.5))
    v.box(point(194, 3, 790), (8, 43, 15), inset, r=3, rot=turn)
    if not v.anime:
        v.box(point(195, 3, 785), (7, 34, 5), 'aqua', r=2, rot=turn)
    elif s > 0:
        # The left wrist terminal extends above the cinch. The display
        # turns slightly forward, towards the reference's elevated camera.
        angle = (15, 10, -23)
        v.box(point(190, -4, 778), (17, 35, 60), 'steel', r=5, rot=angle)
        v.box(point(193, -5, 778), (16, 32, 57), 'shine', r=4, rot=angle)
        v.box(point(198, -8, 776), (9, 24, 43), 'pine', r=3, rot=angle)
        v.box(point(200, -7, 770), (7, 13, 20), '#549E9C', r=2, rot=angle)
        v.box(point(201, -7, 770), (7, 5, 12), '#153245', r=1, rot=angle)
        v.box(point(203, -15, 799), (8, 22, 7), 'orange', r=2, rot=angle)


def _tablet(v):
    # A single frame shared by the case, screen and gripping fingers.
    pitch, yaw = radians(-10), radians(13)
    rot = (-10, 0, 13)

    def mount(x, y, z):
        d = cos(pitch)*y - sin(pitch)*z
        return (212 + x*cos(yaw) - d*sin(yaw), -7 + x*sin(yaw) + d*cos(yaw),
                918 + sin(pitch)*y + cos(pitch)*z)

    def case(x, y, z, w, d, h, mat, r=1):
        v.box(mount(x,y,z), (w,d,h), mat, r=r, rot=rot)

    case(0, 0, 0, 18, 164, 102, 'graphite', 7)
    case(0, 0, 0, 20, 158, 98, 'silver', 5)
    case(-8, 0, 0, 6, 138, 83, 'rubber', 3)
    case(-9, 0, 0, 5, 131, 76, '#213344', 2)
    case(9, 0, 0, 5, 119, 70, 'steel', 2)
    case(10, 0, 0, 5, 108, 62, 'silver', 2)
    for k in (-1, 1):
        for l in (-1, 1):
            case(0, 70*k, 41*l, 23, 20, 18, 'graphite', 5)
            case(0, 68*k, 40*l, 24, 13, 10, 'steel', 3)
        case(0, 80*k, 0, 15, 8, 43, 'aqua', 3)
        case(-11, -54, 25*k, 5, 14, 5, '#56B79D')
        case(-11, -59, 21*k, 5, 5, 12, '#56B79D')
    case(-11, -59, 1, 5, 5, 7, '#56B79D')
    case(-11, 73, 23, 5, 10, 11, 'orange' if v.anime else 'gold')
    case(0, 0, 49, 10, 68, 6, 'teal', 2)
    return mount


def _hand(v, s, side):
    v.use('hand'+side)
    grip = s < 0
    mount = _tablet(v) if grip else None
    x = 219 if grip else 578
    v.oval((402+s*172, -3, 819), (20, 22, 20), 'brown', p=2.6)
    v.loft([(818, 402+s*172, -3, 19, 21), (834, x, -7, 20, 26),
            (851, x, -8, 20, 30), (867, x, -7, 16, 28)], 'graphite', p=2.7)
    rot = (0, s*7, 13 if grip else 0)
    v.box((x+s*17, -11, 843), (12, 44, 36), 'steel', r=5, rot=rot)
    v.box((x+s*19, -11, 842), (11, 42, 33), 'cream', r=4, rot=rot)
    v.box((x+s*22, -11, 838), (7, 35, 21), 'ivory', r=3, rot=rot)

    def digit(p, q, r, t, width):
        v.tube(p, q, width+1, 'rubber')
        v.tube(q, r, width, 'skin')
        v.tube(r, t, width, 'skin', end=width-.8)

    if grip:
        for y, length in zip((-13, 2, 17, 32), (0, 6, 2, -7)):
            digit(mount(-11, y, -67), mount(-16, y, -40), mount(-17, y, -23),
                  mount(-16, y, -8+length), 5.8)
        digit((231, -19, 843), (237, -31, 855), (236, -34, 871),
              (234, -33, 884), 7)
    else:
        for i, (y, tip) in enumerate(zip((-29, -14, 1, 16), (906, 917, 913, 900))):
            digit((583, y, 857), (585, y, 873-i), (581-i, y, tip-16),
                  (566-i*2, y, tip), 5.8)
        digit((569, -22, 841), (558, -31, 855), (554, -34, 867),
              (554, -31, 879), 7)


def build(v):
    for s, side in ((1, '.L'), (-1, '.R')):
        _sleeve(v, s, side)
        _hand(v, s, side)
