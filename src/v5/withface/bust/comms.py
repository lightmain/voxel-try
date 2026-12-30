"""Left ear receiver and cheek boom in the reference sheet's coordinates."""
from math import cos, pi, radians, sin

from mathutils import Vector

from geom import box, grid_faces, mat, mesh


def _loft(name, rings, finish):
    n = len(rings[0])
    points = [p for ring in rings for p in ring]
    faces = grid_faces(len(rings), n, wrap=True, caps=True)
    obj = mesh('Comms | '+name, points, faces, finish)
    for face in obj.data.polygons:
        if len(face.vertices) > 4:
            face.use_smooth = False


def _rounded(w, h, radius, n=7):
    """Rounded rectangle with a straight portion between quarter circles."""
    for i, (sy, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(n+1):
            theta = pi*.5*(i+j/n)
            yield sy*(w-radius)+radius*cos(theta), sz*(h-radius)+radius*sin(theta)


def _receiver(anime, rubber, graphite, alloy, enamel, detail):
    # Slight forward rake at the bottom of the pad.
    angle = radians(8)
    c, s = cos(angle), sin(angle)

    def local(x, y, z):
        return x, c*y-s*z-1, s*y+c*z+374

    def shell(name, rows, finish):
        _loft(name, [[local(x, y, z) for y,z in _rounded(w, h, r)]
                     for x,w,h,r in rows], finish)

    shell('Ear cushion', [(57, 13, 16, 9), (60, 17, 20, 10), (65, 20, 23, 11),
                          (70, 20.7, 24.2, 11), (74, 20, 23, 10), (76, 18, 21, 10)], rubber)
    shell('Carrier', [(71, 19, 21, 9), (74, 20, 22.5, 9), (78, 20, 22.5, 9),
                      (79, 19.5, 22, 8.5)], graphite)
    shell('Perimeter seal', [(78, 19.5, 22, 8), (81, 19.5, 22, 8)], rubber)
    shell('Ceramic cover', [(80, 19, 21.5, 8), (80.5, 20, 22.5, 9),
                            (81.4, 20.2, 22.7, 9), (84, 19.8, 22.3, 8.5),
                            (85.7, 19, 21.5, 8), (86.6, 17.7, 20.2, 7),
                            (86.8, 16.8, 19.3, 6)], enamel)
    shell('Panel gasket', [(86.5, 13.5, 15.3, 4.6), (87.1, 13.5, 15.3, 4.6),
                           (87.3, 13.1, 14.9, 4.2)], graphite if anime else alloy)
    shell('Receiver insert', [(87, 12.7, 14.5, 4), (87.5, 12.7, 14.5, 4),
                              (87.9, 12, 13.8, 3.3)], detail)
    for i in range(-1, 2):
        box('Comms | Vent', local(86.85, i*3.3, 17.1), (.45, 1.7, .85),
            graphite, r=.2, rot=(-8,0,0))

    def pivot(name, rows, finish, n=40):
        # The inner end of the axle sits inside the carrier.
        _loft(name, [[local(x, -17.5+r*cos(2*pi*i/n), 18+r*sin(2*pi*i/n))
                      for i in range(n)] for x,r in rows], finish)

    pivot('Hinge', [(70, 5), (73, 7), (84, 7), (85, 6.5)], rubber)
    pivot('Retaining ring', [(83, 6), (86.5, 6), (87.2, 5.5), (87.4, 5.1)], alloy)
    pivot('Axle', [(87, 4.2), (87.7, 4.2), (88, 3.9)], graphite)
    pivot('Socket', [(87.7, 1.9), (88.2, 1.9)], rubber, n=6)


def _boom(graphite, alloy):
    # Sweep a rounded section around the cheek. Keep the narrow outside
    # strip in the same moving frame as the graphite core.
    a, b, c, d = map(Vector, [(79, -21, 389), (82, -32, 405),
                              (62, -54, 416), (46, -58, 419)])
    core, edge = [], []
    for i in range(49):
        t = i/48
        u = 1-t
        p = a*u**3 + b*(3*u*u*t) + c*(3*u*t*t) + d*t**3
        tangent = ((b-a)*u**2 + (c-b)*(2*u*t) + (d-c)*t**2).normalized()
        out = Vector((-tangent.y, tangent.x, 0)).normalized()
        down = tangent.cross(out)
        w, h = 2.15 + u**3, 2.7 + 1.5*u**3
        core.append([p + out*y + down*z for y,z in _rounded(w, h, 1.45, 4)])
        if 4 <= i <= 44:
            edge.append([p + out*(y+w*.74) + down*(z-.5)
                         for y,z in _rounded(1.0, h*.58, .72, 4)])
    _loft('Microphone boom', core, graphite)
    _loft('Boom trim', edge, alloy)


def _mic(rubber, graphite, alloy, light):
    angle = radians(26)

    def piece(name, x, d, h, size, finish, r):
        p = (43+cos(angle)*x-sin(angle)*d, -59+sin(angle)*x+cos(angle)*d, 419+h)
        box('Comms | '+name, p, size, finish, r=r, rot=(0,0,26))

    piece('Coupler', 8, 0, -.4, (7, 8, 8), alloy, 2.1)
    piece('Microphone shell', 0, 0, 0, (18, 11, 10), graphite, 3.7)
    piece('Wind screen', -2, 4.5, 0, (11.5, 4, 7), rubber, 1.9)
    for x in (-5, -3, -1):
        piece('Acoustic port', x, -5.41, 0, (1, .55, 3.8), rubber, .24)
    piece('Status lamp', 4, -5.45, -.3, (3.2, .5, 1.3), light, .23)


def build(anime: bool):
    rubber = mat('Receiver foam', '1E202A' if anime else '262629', .72)
    graphite = mat('Receiver graphite', '373F53' if anime else '4B5054', .39, .35)
    alloy = mat('Brushed aluminium', '99A8BC' if anime else 'A4ADAE', .32, .58)
    enamel = mat('Ceramic shell', 'DDDFE5' if anime else 'E2E0D9', .29, .12)
    detail = mat('Receiver face', '263D64' if anime else 'BFC7C7', .31, .23)
    light = mat('Microphone indicator', 'FFAB51' if anime else '57DED0', .22)
    _receiver(anime, rubber, graphite, alloy, enamel, detail)
    _boom(graphite, alloy)
    _mic(rubber, graphite, alloy, light)
