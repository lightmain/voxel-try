"""Helmet, hood, visor and respirator. Dimensions in centimetres."""
from forge import *


def _sp(t, p):
    return math.copysign(abs(t) ** p, t)


def _around(n=80):
    return (2*pi*i/n for i in range(n))


def _hood():
    group("01 Hood & ear seals")
    rings = []
    for z, cy, rx, ry in (
        (141, -.5, 7.8, 7.1), (145, -.5, 8.1, 7.8), (149, -.4, 7.7, 7.9),
        (150, -.4, 7.9, 8.1), (151, -.4, 7.8, 8.3), (152, -.6, 8, 8.5),
        (153.4, -.4, 8.2, 8.9), (157, -.35, 8.7, 10), (161, -.6, 9, 10.5),
        (166, -.5, 9.2, 10.6), (170, -.45, 8.4, 9.8), (172, -.45, 6.2, 7.7),
    ):
        ring = []
        for a in _around(56):
            f = 1 + .006*sin(5*a + z*.36) + .008*cos(3*a-z*.6)
            lift = min(1, max(0, (z-148)/4)) * max(0, min(1, (161-z)/6))
            ring.append((_sp(sin(a), .9)*rx*f, cy-ry*f*_sp(cos(a), .92), z-1.8*lift*cos(a)))
        rings.append(ring)
    loft("Balaclava", rings, "coal", sub=1)

    # The padded lobes below the rear shell follow the incline of the jaw.
    for i, (z, rx, ry) in enumerate(((155.3, 8.6, 9.9), (157.7, 9.05, 10.95), (160, 9.7, 11.55), (162, 10.4, 12.2))):
        rings = []
        for a in np.linspace(1.12, 2*pi-1.12, 45):
            r = Vector((rx*sin(a), -ry*cos(a), 0))
            c = Vector((0, -.1, z + .56*cos(2*a)))
            rings.append([c + r*(.94 + .075*_sp(cos(t), .52)) +
                          Vector((0, 0, 1.53*_sp(sin(t), .55))) for t in _around(16)])
        loft("Nape pad %d" % (i+1), rings, ("rubber", "black", "rubber", "black")[i], sub=1)

    for s in (-1, 1):
        # Shell hinge, cheek webbing and the tension adjuster at the jaw.
        ball("Temple seal", (s*8.25, -2.5, 160.5), (2.95, 10, 10.6), "rubber")
        ball("Cheek lining", (s*6.98, -6.46, 157.39), (3.13, 7.17, 6.61), "leather", (0, 0, s*-.63))
        box("Jaw webbing", (s*8.02, -4.5, 155.5), (1.42, 10.8, 2.4), "seam",
            .32, (.37, 0, -s*.36))
        box("Jaw adjuster", (s*9.03, -5, 155.42), (.65, 2.82, 2.88), "gun",
            .25, (.37, 0, -s*.36))
        box("Adjustment tab", (s*9.37, -5.14, 155.47), (.21, 1.5, 1.55), "steel",
            .075, (.37, 0, -s*.36))
        box("Ear mount", (s*9.65, .08, 164.7), (2, 7.1, 6), "black", .82)
        for x, r, depth, mat, n, b in (
            (9.12, 4.31, 2.36, "black", 40, .46), (10.15, 3.82, 1.26, "gun", 12, .25),
            (10.67, 3.24, .95, "stone", 10, .2), (11.1, 2.52, .35, "leather", 10, .15),
            (11.25, 2.15, .34, "rubber", 10, .11),
        ):
            cyl("Ear protector", (x*s, 0, 162), r, depth, mat, (s, 0, 0), b, n)
        for k in (-1, 1):
            cyl("Ear pin", (s*11.15, k*2.77, 162), .24, .13, "gun", (s, 0, 0), .04, 10)


def _annulus(name, rings, mat):
    # Connect both ends of the cross-section to leave an open centre.
    n, m = len(rings[0]), len(rings)
    faces = [(j*n+i, j*n+(i+1)%n, ((j+1)%m)*n+(i+1)%n, ((j+1)%m)*n+i)
             for j in range(m) for i in range(n)]
    mesh(name, sum(rings, []), faces, mat, sub=1)


def _vent(s, y, z, w, h, p):
    # Project the lip and the dark louvres onto the same double curvature
    # as the shell. Each loop is defined by its margin and radial offset.
    def point(y, z, offset):
        ny = (y+.32)/14.35
        nz = (z-166 + ny*1.52)/13.02
        r = 12.25*(1-abs(ny)**p-abs(nz)**p)**(1/p)
        return (s*(r + offset), y, z)

    def frame(margin, offset):
        ring = []
        for a in _around(48):
            v = y + (w*.5 + margin)*_sp(cos(a), .275)
            u = z + (h*.5 + margin)*_sp(sin(a), .275)
            ring.append(point(v, u, offset))
        return ring
    _annulus("Sculpted vent lip",
             [frame(m, d) for m, d in ((-.06,-.32), (-.05,.17), (0,.61), (.07,.68),
                                         (.2,.70), (.47,.67), (.72,.46), (1.37,.03),
                                         (1.48,-.2), (.99,-.36))], "ivory")
    # Use a gridded inset instead of a planar cap on the curved shell.
    liner = material("Vent / acoustic felt", "15141b", 0, .91)
    liner.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = .04
    for name, mat, length, hgt, depth in (
        ("Air intake", liner, w+.32, h+.32, .19),
        ("Louvre", "gun", w+.28, .15, .37),
        ("Vent divider", "slate", .24, h+.26, .55),
    ):
        rings = []
        for j in np.linspace(-length/2, length/2, 19):
            ring = []
            for a in _around(12):
                v, u = y+j, z+hgt*.5*_sp(sin(a), .32)
                ring.append(point(v, u, .5*depth*(1+_sp(cos(a), .35))-.025))
            rings.append(ring)
        loft(name, rings, mat, sub=1)


def _crown():
    group("02 Helmet / crown & rim")
    # The crown and its longitudinal ribs share a superellipsoid, slightly
    # pitched forward. Keep a very small top ring for the flat closing face.
    p = 2.46
    rings = []
    for t in [0, .045, *np.linspace(.11, 1.54, 29)]:
        k = cos(t)**(2/p)
        z = 166 + 13.02*sin(t)**(2/p)
        ring = []
        for a in _around(96):
            u, v = _sp(sin(a), 2/p), _sp(cos(a), 2/p)
            ring.append((12.25*u*k, -.32-14.35*v*k, z+1.52*v*k))
        rings.append(ring)
    loft("Impact shell", rings, "ivory", sub=1)

    def rib(name, x, w, h, start, stop, mat, bevel):
        rings = []
        for t in np.linspace(start, stop, 57):
            ring = []
            for u, v in [(-1, -.36), (1, -.36), (1, .55), (.91, 1), (-.91, 1), (-1, .55)]:
                xx = x + w*u/2
                k = (1-(abs(xx)/12.25)**p)**(1/p)
                y = -.32 - (14.35*k + h*v)*_sp(cos(t), 2/p)
                z = 166+(13.02*k + h*v)*_sp(sin(t), 2/p) + 1.52*k*_sp(cos(t), 2/p)
                ring.append((xx, y, z))
            rings.append(ring)
        loft(name, rings, mat, bevel=bevel)

    rib("Signal stripe", 0, 3.98, .82, .03, pi-.03, "gold", .105)
    for s in (-1, 1):
        rib("Raised helmet rib", s*6.92, 2.05, .77, .119, pi-.015, "ivory", .14)
        rib("Gutter", s*8.1, .255, .1, .29, pi-.125, "bone", .031)

    # A continuous lower rail rises clear of the ear cups and lengthens at
    # the back. The visor peak projects farther than the shell at the front.
    def band(name, mat, section):
        rings = []
        for r, t in section:
            ring = []
            for a in _around(112):
                u, v = _sp(sin(a), .8), _sp(cos(a), .8)
                rise = 2.6*exp(-(abs(v)/.306)**6)
                z0 = 164.2 + 1.84*v + .5*max(0, v)**8 + rise
                z1 = 169.85 + 1.06*v
                y = -.34 - v*(14.55 + r + 1.25*max(0, v)**6*(1-t)**2)
                ring.append(((12.37+r)*u, y, z0*(1-t) + z1*t))
            rings.append(ring)
        _annulus(name, rings, mat)

    band("Inner gasket", "rubber", [(-2.7, -.13), (-1.3, -.15), (-.28, -.14),
                                     (-.12, -.08), (-.07, .11), (-.1, .35), (-2.65, .3)])
    band("Helmet brim", "ivory", [(-1.25, .015), (-.4, 0), (.33, 0), (.55, .045),
                                  (.65, .22), (.57, .84), (.46, .98), (.18, 1),
                                  (-.35, 1), (-1.25, .99)])
    band("Brim lip", "bone", [(-.03, -.014), (.46, -.023), (.64, .025), (.68, .18), (.51, .21), (0, .2)])
    box("Rear badge", (0, 14.56, 165.38), (9.22, 1.11, 3.8), "ivory", .31)
    for k in (-1, 1):
        box("Rear badge line", (0, 15.12, 165.31+k*.51), (5.54, .08, .165), "bone", .036)

    for s in (-1, 1):
        box("Helmet rail", (s*12.97, -.39, 169.24), (.88, 7.63, 2.6), "ivory", .24)
        box("Rail groove", (s*13.4, -.45, 169.29), (.065, 5.03, .335), "bone", .024)
        box("Ear suspension", (s*11.93, 0, 166.85), (1.74, 6.48, 1.38), "gun", .29)
        for k in (-1, 1):
            cyl("Rail fastener", (s*13.42, -.45+k*3.19, 169.27), .29, .12, "nickel", (1,0,0), .05, 10)
        _vent(s, -.91, 174.08, 5.57, 1.97, p)
        _vent(s, 7.44, 170.91, 3.49, 1.91, p)


def _headlamp():
    group("02 Helmet / headlamp")
    box("Lamp bed", (0, -15.16, 170.67), (13.2, 2.27, 3.55), "bone", .47)
    box("Lamp slide", (0, -16.28, 170.7), (12.83, 1.39, 2.94), "gold", .23)
    for s in (-1,1):
        box("Lamp bracket", (s*7.51, -13.79, 170.87), (5.25, 2.18, 2.65), "gun", .32, (0, 0, s*.44))
        box("Release button", (s*7.34, -14, 172.64), (2.74, 1.96, 1.51), "steel", .21, (0,0,s*.44))
        for k in (-1,0,1):
            box("Knurl", (s*(7.34+k*.51), -14+k*.24, 173.397), (.21, 1.32, .119), "gun", .042, (0,0,s*.44))
        cyl("Pivot pin", (s*8.11, -14.8, 170.9), .52, .34, "black", (s*.45,-1,0), .09, 10)
        cyl("Pivot bolt", (s*8.19, -14.957, 170.9), .27, .08, "steel", (s*.45,-1,0), .025, 6)
    box("Luminaire", (0, -16.59, 171.52), (7.12, 3.62, 5.86), "steel", .64)
    box("Headlight bezel", (0, -18.04, 171.52), (6.58, 1.48, 5.2), "black", .44)
    box("Reflector", (0, -18.75, 171.52), (5.79, .45, 4.51), "gold", .19)
    box("Headlight", (0, -18.91, 171.52), (5.04, .48, 3.86), "lamp", .2)


def _amber():
    # A mirrored amber coating darkens towards the brow. The ramp varies
    # with the lens geometry, leaving studio reflections to the clear coat.
    m = material("Amber / coated polycarbonate", "e79718", .36, .155)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Coat Weight"].default_value = .82
    bsdf.inputs["Coat Roughness"].default_value = .093
    tex = nodes.new("ShaderNodeTexCoord")
    tex.location = (-960, 290)
    xyz = nodes.new("ShaderNodeSeparateXYZ")
    xyz.location = (-750, 290)
    gradient = nodes.new("ShaderNodeValToRGB")
    gradient.location = (-530, 290)
    ramp = gradient.color_ramp
    ramp.elements[0].color = linear("ffbe2e")
    ramp.elements[1].color = linear("8a3707")
    ramp.elements.new(.36).color = linear("ff9904")
    ramp.elements.new(.8).color = linear("bd6205")
    links.new(tex.outputs["Generated"], xyz.inputs[0])
    links.new(xyz.outputs["Z"], gradient.inputs[0])
    links.new(gradient.outputs[0], bsdf.inputs["Base Color"])
    links.new(gradient.outputs[0], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = .25
    return m


def _visor():
    group("03 Visor")
    # Sweep from temple to temple. The bridge pushes the lower rim up
    # around the nose, and each cross section carries a convex front face.
    def shield(name, width, dy, depth, border, mat):
        rings = []
        for a in np.linspace(-pi/2, pi/2, 65):
            x = width*sin(a)
            u = abs(x)
            lift = 2.45*min(1., max(0., (3.97-u)/2.42))
            low = 158.26 + lift + 2.25*(u/width)**5 - border
            high = 165.20 - .37*(u/width)**3 + border
            cy = -14.05 + 5.22*(u/8.55)**2.55 + dy
            mid = (low+high)*.5
            h = (high-low) * (.5-.076*(u/width)**21)
            ring = []
            for t, off in ((-1, .48), (-.985, .175), (-.91, .075), (-.62, .035),
                           (-.28, 0), (0, 0), (.28, 0), (.62, .035), (.91, .075),
                           (.985, .175), (1, .48), (1, .81), (.9, 1), (-.9, 1), (-1, .81)):
                ring.append((x, cy+off*depth+.32*t*t, mid+h*t))
            rings.append(ring)
        loft(name, rings, mat, sub=1)
    shield("Goggle seal", 9.68, .89, 3.74, 1.47, "black")
    shield("Visor frame", 9.31, -.17, 1.74, .96, "gun")
    shield("Visor gasket", 8.76, -.34, 1.34, .43, "black")
    shield("Amber visor", 8.34, -.5, 1.31, 0, _amber())

    for s in (-1, 1):
        box("Trim clip", (s*8.46,-9.38,162.6), (.385, 1.05, 4.45), "nickel", .16, (0,0,-s*.52))
        box("Hinge support", (s*9.09, -6.07, 163.28), (2.32, 4.52, 4.43), "rubber", .57, (0,0,-s*.17))
        box("Hinge clasp", (s*9.48, -7.42, 163.36), (1.52, 1.22, 3.95), "slate", .28, (0,0,-s*.17))
        cyl("Hinge axle", (s*10.16, -6.19, 163.3), .81, .31, "gun", (1,0,0), .09, 10)


def _filter(s):
    # Work in the local plane of the cartridge face. The normal is canted
    # forward, keeping the grille visible in both profile and frontal views.
    axis = Vector((s*.851, -.513, -.112)).normalized()
    base = Vector((s*7.88, -11.80, 153.48))
    v = Vector((0,0,1)).cross(axis).normalized()
    w = axis.cross(v)
    rot = Matrix([v, w, axis]).transposed() @ Matrix.Rotation(radians(s*18), 3, 'Z')
    for d, r, thick, mat, n, bevel in (
        (-2.23, 3.78, 2.08, "rubber", 24, .32),
        (-1.25, 3.73, 1.41, "gun", 20, .23),
        (-.44, 3.64, .45, "black", 24, .12),
        (.31, 3.67, 1.59, "bone", 16, .19),
        (1.07, 3.23, .45, "nickel", 16, .11),
        (1.32, 2.90, .45, "rubber", 24, .11),
        (1.47, 2.59, .34, "gun", 24, .079),
        (1.66, 2.31, .17, "black", 24, .058)
    ):
        cyl("Filter cartridge", base+axis*d, r, thick, mat, axis, bevel, n)
    for h in (-1.62, -.81, 0, .81, 1.62):
        length = 2*sqrt(2.25**2-h**2)
        box("Intake grille", base+rot@Vector((0, h, 1.84)), (length, .42, .32), "slate", .13, rot)
    for i in range(3):
        angle = 2*pi*i/3
        r = rot @ Matrix.Rotation(angle, 3, 'Z')
        box("Locking lug", base+r@Vector((0,3.6,.29)), (1.16, .31, 1.09), "stone", .12, r)


def _respirator():
    group("04 Respirator")
    # The cheek plates meet in a ridge at the bridge of the nose.
    rings = []
    for z, front, back, width in (
        (148.80, -14.18, -8.93, 3.37), (149, -14.95, -7.26, 4.69),
        (150.12, -15.33, -4.86, 5.96), (152.8, -15.35, -3.85, 7.78),
        (155.14, -15.19, -3.94, 7.57), (156.37, -15, -5.63, 6.01),
        (157.15, -14.95, -6.87, 4.35), (159.82, -14.91, -8.05, 2.33),
        (160.84, -14.85, -9.51, 1.92), (161.06, -14.58, -10.92, 1.67),
    ):
        rings.append(oval(0, (front+back)/2, z, width, (back-front)/2, n=40, p=.72))
    loft("Face seal", rings, "rubber", sub=1)

    def face_panel(name, mat, rows):
        rings = []
        for z, y, w, depth in rows:
            ring = [(u*w, y + depth*f, z)
                    for u, f in ((-.53, 0), (.53, 0), (1, .65), (.97, 1), (-.97, 1), (-1, .65))]
            rings.append(ring)
        loft(name, rings, mat, smooth=False, bevel=.12)
    face_panel("Respirator shell", "gun", (
        (149.66, -15.17, 3, 3.65), (151.43, -15.88, 4.1, 3.62),
        (154.2, -15.87, 4.5, 3.53), (156.34, -15.77, 3.6, 2.95),
        (159.95, -15.36, 1.81, 1.77), (160.48, -15.1, 1.65, 1.5),
    ))
    face_panel("Nasal bridge", "steel", (
        (154.7, -16.02, 2.26, 1.65), (156.22, -16.13, 1.98, 1.76),
        (159.44, -15.73, 1.35, 1.2), (159.9, -15.34, 1.22, 1.06),
    ))
    for y, r, d, mat in ((-15.78, 2.32, 1.21, "rubber"), (-16.47, 1.97, .69, "slate"),
                          (-16.79, 1.61, .58, "black")):
        cyl("Exhaust valve", (0, y, 152.8), r, d, mat, (0,-1,0), .15, 10)
    for k in (-1,1):
        box("Exhaust grille", (0,-17.13,152.8+k*.62), (2.58, .5, .49), "steel", .15)
        _filter(k)


def build():
    _hood()
    _crown()
    _headlamp()
    _visor()
    _respirator()
