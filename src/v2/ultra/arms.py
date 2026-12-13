"""Work jacket, upper arm guards, gauntlets and individually curled fingers.

The common parameter for shell and tapes is the height along the sleeve.
The cross sections lean with the wearer's elbow, then level off at the shoulder.
All dimensions are in centimetres.
"""

from bisect import bisect_right
from math import copysign

from forge import *


def _profile(table, z):
    """Cubic Hermite interpolation with unevenly spaced section heights."""
    i = max(0, min(len(table) - 2, bisect_right(table, (z, float('inf'))) - 1))
    a, b, c, d = table[max(0, i-1)], table[i], table[i+1], table[min(i+2, len(table)-1)]
    h = c[0] - b[0]
    u = min(1, max(0, (z - b[0]) / h))
    k = u*u*(3 - 2*u)
    l = h*u*(1-u)**2 / (c[0] - a[0])
    m = -h*u*u*(1-u) / (d[0] - b[0])
    return tuple((1-k)*b[j] + k*c[j] + l*(c[j]-a[j]) + m*(d[j]-b[j])
                 for j in range(1, len(b)))


def _power(x, p):
    return copysign(abs(x)**p, x)


def _bell(x):
    return exp(-x*x)


def _loops(f, heights, n):
    return [[f(z, 2*pi*i/n) for i in range(n)] for z in heights]


def _band(name, point, center, width, depth, mat, n=56, edge=.08):
    """Solid tape with rounded over edges, following garment contours."""
    a, b = center-width/2, center+width/2
    e = min(width*.14, depth*.40, edge)
    profile = [(a, -.16), (a, depth-e), (a+.3*e, depth-.3*e), (a+e, depth)]
    steps = max(2, int(width/.56))
    for i in range(1, steps):
        profile.append((a+width*i/steps, depth))
    profile.extend([(b-e, depth), (b-.3*e, depth-.3*e), (b, depth-e), (b, -.16)])
    for i in range(1, steps):
        profile.append((b-width*i/steps, -.16))
    verts = [point(z, 2*pi*j/n, offset) for z, offset in profile for j in range(n)]
    faces = []
    for i in range(len(profile)):
        k = i*n
        l = ((i+1) % len(profile))*n
        for j in range(n):
            jj = (j+1) % n
            faces.append((k+j, k+jj, l+jj, l+j))
    mesh(name, verts, faces, mat)


def _plate(name, frame, yz, depth, thickness, mat, bevel):
    """A contoured shell with a polygonal silhouette in side elevation."""
    profile = []
    for i, (y0, z0) in enumerate(yz):
        y1, z1 = yz[(i+1) % len(yz)]
        count = max(1, int(abs(y1-y0)/.72))
        profile.extend((y0+(y1-y0)*j/count, z0+(z1-z0)*j/count) for j in range(count))
    # Split the panel in vertical strips to avoid flat end faces across a bend.
    ys = sorted(set(round(y, 5) for y, z in profile))
    columns = []
    for y in ys:
        ends = []
        for i, (y0, z0) in enumerate(yz):
            y1, z1 = yz[(i+1) % len(yz)]
            if min(y0,y1)-1e-6 <= y <= max(y0,y1)+1e-6 and abs(y0-y1) > 1e-6:
                ends.append(z0 + (z1-z0)*(y-y0)/(y1-y0))
        lo, hi = min(ends), max(ends)
        columns.append([frame(x,y,z) for x,z in (
            (depth,lo), (depth+thickness,lo), (depth+thickness,hi), (depth,hi))])
    loft(name, columns, mat, smooth=True, bevel=bevel)


def _jacket(s):
    # z, distance from centre, depth, lateral and fore/aft radii
    stations = [
        (102, 25.81, -.05, 5.00, 5.0),
        (105, 25.36, .74, 5.58, 6.02),
        (108, 24.68, 1.52, 5.57, 6.14),
        (110, 24.07, 2.1, 5.8, 6.59),
        (113, 23.15, 2.55, 5.93, 6.66),
        (116, 22.3, 2.55, 5.84, 6.67),
        (120, 21.66, 2.17, 5.63, 6.44),
        (123, 21.02, 1.82, 5.81, 6.56),
        (127, 20.06, 1.52, 6.09, 6.89),
        (131, 18.95, 1.2, 6.20, 7.16),
        (135, 17.95, .90, 6.83, 7.75),
        (138, 16.9, .60, 6.89, 7.93),
        (140, 16.35, .47, 6.61, 7.50),
        (142, 16.0, .29, 5.93, 6.87),
        (143.5, 15.65, .12, 5.07, 5.83),
        (144.8, 15.33, .06, 3.63, 4.29),
        (145.42, 15.20, .01, 1.97, 2.33),
        (145.61, 15.18, 0, .85, 1.0),
        (145.66, 15.18, 0, .20, .24),
    ]

    def shell(z, t, offset=0):
        x, y, rx, ry = _profile(stations, z)
        a, b = cos(t), sin(t)
        # Lateral tension around the elbow. Two offset ridges taper out
        # towards the back of the arm where the cloth is stretched.
        ridge = z - 114.45 - 1.52*sin(t+.55*s) - .65*cos(2*t+.28*s)
        fold = (1-b)*.41 + .31
        dr = fold * (1.19*_bell((ridge-.95)/1.12) - 1.05*_bell((ridge+.37)/.65)
                     + .82*_bell((ridge+1.72)/1.05))
        dr += .43*_bell((z-111+1.18*cos(t-.8*s))/.89)
        dr -= .50*_bell((z-111.86+1.21*cos(t-.8*s))/.72)
        dr += .55*_bell((z-118.0-.93*sin(t-.74*s)-.41*cos(2*t))/.96)
        dr -= .48*_bell((z-117.27-.96*sin(t-.74*s)-.41*cos(2*t))/.70)
        dr += (.18*cos(5*t+.21*z) + .12*cos(8*t-.15*z)) * _bell((z-114)/5)
        dr -= .32*_bell((z-119.68-1.6*cos(t-.14*s))/.55)*max(0., -b)
        dr += .27*_bell((z-128.9-.55*a)/.94) - .29*_bell((z-131.5)/1.2)
        dr += (.15*cos(4*t+.25*z) + .11*cos(7*t-.18*z)) * _bell((z-136)/4)
        # Fabric is drawn in just above the adjustable strap.
        dr += .47*_bell((z-134.72-.7*cos(3*t+s))/1.1)*abs(b)
        dr -= .28*_bell((z-135.24-1.16*cos(3*t+s))/.87)*abs(b)
        # Fold where the sleeve meets the armpit.
        dr -= .79*_bell((z-128+2.6*b)/1.45)*max(0,-a)
        tilt = min(1, max(0, (142-z)/6))
        dx = (rx+dr+offset)*_power(a, .968)
        dy = (ry+dr+offset)*_power(b, .956)
        dz = tilt*(dx*.218 + dy*(.105 - .367/(1+exp((z-114)/1.78))))
        return Vector((s*(x+dx), y+dy, z+dz))

    heights = [102,103,104,105,106,107,108]
    heights.extend(108+i*.25 for i in range(1, 53))
    heights.extend(121+i*.5 for i in range(1,42))
    heights.extend(row[0] for row in stations if row[0] >= 142)
    canvas = material('canvas', 'eda110', rough=.69)
    loft("Sleeve | gathered canvas", _loops(shell, heights, 64), canvas, sub=1)
    for a in (.85,-1.92):
        def seam(z,t):
            return shell(z, t+.06*sin(z*.24+s), -.011)
        zs = [105+.20*i for i in range(192)] + [143.47,143.8,144.08,144.34,144.54,
                                                    144.71,144.91,145.07,145.23,145.38,
                                                    145.46,145.52,145.57,145.62]
        tube("Sleeve | felled seam", [seam(z,a) for z in zs], .057, 'ochre', n=6)
        tube("Sleeve | topstitch", [seam(z,a+.039) for z in zs], .049, 'yellow', n=6)

    _band("Bicep | reflective tape", shell, 123.73, 5.35, .148, 'ivory')
    for z in (121.23,126.22):
        _band("Bicep | tape binding", shell, z, .123, .20, 'bone')
    _band("Gauntlet | reflective tape", shell, 106.79, 4.30, .28, 'ivory')
    for z in (104.89,108.72):
        _band("Gauntlet | tape binding", shell, z, .143, .34, 'bone')
    _band("Guard | compression band", shell, 131.88, 3.57, .44, 'web')
    for z in (130.36,133.39):
        _band("Guard | strap edge", shell, z, .175, .49, 'coal')

    # The backing follows the shoulder slope. Hard shell and insert bend
    # around the arm so the silhouette remains thin in front elevation.
    def guard(d,y,z):
        return Vector((s*(25.12-.246*z-.058*y*y+d), 1.07+y, 134.12+z+.094*y))

    outer = [(-5.60,-4.30),(-4.12,-5.78),(4.12,-5.78),(5.60,-4.30),
             (5.60,4.31),(4.12,5.66),(-4.12,5.66),(-5.60,4.31)]
    _plate("Guard | perimeter gasket",guard,outer,-1.15,1.44,'rubber',.18)
    _plate("Guard | shell",guard,[(y*.96,z*.96) for y,z in outer],.17,1.46,'steel',.23)
    _plate("Guard | inset",guard, [(-3.5,-2.7),(3.5,-2.7),(3.5,2.7),(-3.5,2.7)],
           1.55, .27,'gun',.083)
    for k in (-1,1):
        dz = k*1.8
        _plate("Guard | reflective trim",guard,[(-3.06,dz-.70),(3.06,dz-.70),
               (3.06,dz+.70),(-3.06,dz+.70)],1.69,.24,'silver',.07)
        for end in (-1,1):
            y,z = 4.06*k,3.81*end
            axis = Vector((s,.117*y,.246)).normalized()
            cyl("Guard | washer",guard(1.60,y,z),.33,.17,'gun',axis,.028,20)
            cyl("Guard | hex pin",guard(1.73,y,z),.185,.11,'nickel',axis,.026,6)
    _plate("Guard | yellow ID",guard,[(-3.14,-.62),(3.14,-.62),
           (3.14,.62),(-3.14,.62)],1.66,.40,'yellow',.094)
    _keeper(s,shell,131.87,-1.16,3.90,.57)
    _keeper(s,shell,131.87,1.17,3.90,.57)


def _keeper(s, surface, z, t, height, depth):
    """Webbing keeper and its clamp, tangent to the oblique cuff."""
    u = (surface(z,t+.02)-surface(z,t-.02)).normalized()
    v = (surface(z+.04,t)-surface(z-.04,t)).normalized()
    w = s*u.cross(v).normalized()
    origin = surface(z,t,depth)
    frame = Matrix((s*u,w.cross(s*u),w)).transposed()
    box("Webbing | keeper", origin, (1.74,height,.68), 'slate', .146, frame)
    box("Webbing | ferrule", origin+.40*w, (1.13,height*.83,.19), 'nickel', .079, frame)
    box("Webbing | splice", origin+.52*w, (.63,height*.58,.18), 'web', .068, frame)


def _wrist(s):
    stations = [
        (92.85,27.43,-1.87,3.66,3.74), (94,27.35,-1.70,3.89,4.11),
        (96,27.03,-1.43,3.94,4.29), (98,26.80,-1.02,4.28,4.70),
        (100,26.25,-.52,4.73,5.10), (102,25.82,-.09,5.03,5.54),
        (104,25.5,.46,5.37,5.93), (106,25.09,1.09,5.53,6.1)
    ]
    def fore(z,t,offset=0):
        x,y,rx,ry = _profile(stations,z)
        h = .18*_bell((z-97.75+.49*sin(t)+.61*cos(2*t))/.61)
        dx = (rx+h+offset)*_power(cos(t),.905)
        dy = (ry+h+offset)*_power(sin(t),.905)
        a = min(1,max(0,(z-94)/8))
        return Vector((s*(x+dx),y+dy,z+(.08+.12*a)*dx-(.07+.16*a)*dy))
    loft("Gauntlet | undercuff", _loops(fore, [92.85+i*.4 for i in range(32)], 44), 'coal', sub=1)
    _band("Gauntlet | flared cuff",fore,102.56,4.26,.77,'gun',edge=.17)
    _band("Gauntlet | rubber welt",fore,100.55,.41,.78,'rubber')
    _band("Gauntlet | rolled rim",fore,104.62,.34,.805,'slate')
    for a in (-1.77,.84):
        tube("Gauntlet | flat seam",[fore(97.5+j*.2,a,.007) for j in range(17)],.076,'rubber',n=8)
    _keeper(s,fore,102.56,-.74,4.79,.95)
    _band("Gauntlet | wrist cinch",fore,96.16,2.84,.39,'web')
    for z in (94.97,97.32):
        _band("Gauntlet | strap binding",fore,z,.16,.45,'rubber')
    _keeper(s,fore,96.16,.82,3.14,.50)
    p = fore(96.15,-.11,.54)
    rot = (radians(3),radians(-7*s),radians(-6*s))
    box("Wrist | logo patch",p,(.39,3.46,1.74),'leather',.14,rot)
    for i in (-1,0,1):
        box("Wrist | chevron",p+Vector((s*.20,i*.60,.03)),(.167,.35,.69),'brass',.052,
            (radians(-17),radians(-7*s),radians(-6*s)))


def _finger(s, name, start, length, width, angles, spread):
    """Sweep cross sections along the three bones, easing each joint.

    Angles are measured in the plane of flexion, towards the palm. The
    finger profile tapers toward the tip and has a groove at each joint.
    """
    a, b, c = (radians(x) for x in angles)

    def step(u):
        u = min(1.,max(0.,u))
        return u*u*(3.-2.*u)

    def angle(t):
        return a+(b-a)*step((t-.292)/.246)+(c-b)*step((t-.605)/.207)

    def curve(t):
        u = angle(t)
        return Vector((-s*sin(u), spread, -cos(u))).normalized()

    p = Vector((s*start[0],start[1],start[2]))
    sections = []
    for j in range(51):
        t = j/50
        if j:
            p += length/50*curve(t-.01)
        u = angle(t)
        normal = Vector((s*cos(u),0,-sin(u)))
        tangent = s*normal.cross(curve(t))
        extent = 1-.16*t + .10*_bell((t-.09)/.14)
        extent += .07*_bell((t-.42)/.067)+.05*_bell((t-.71)/.052)
        extent -= .073*_bell((t-.46)/.021)+.076*_bell((t-.746)/.019)
        extent *= sqrt(1-min(.985,max(0.,(t-.914)/.087))**2)
        sections.append((p.copy(),normal,tangent,width*extent))

    rings = []
    for p,n,v,r in sections:
        rings.append([p+r*(1.09*n*_power(cos(t),.77)+v*_power(sin(t),.77))
                      for t in (i*pi/9 for i in range(18))])
    loft("Glove | "+name,rings,'rubber')

    # Flexible impact pads, leaving the joints free to bend.
    for start,end in [(3,17),(24,33),(39,46)]:
        pads = []
        for j in range(start,end+1):
            p,n,v,r = sections[j]
            h = .73 if j in (start,end) else 1.
            pads.append([p+n*(r*.976 + .238*h*_power(cos(t),.46))
                         +v*(.70*r*h*_power(sin(t),.54))
                         for t in (i*pi/7 for i in range(14))])
        loft("Glove | "+name+" pad",pads,'coal',sub=1)
    for side in (-1,1):
        seam = [p+.55*r*n+side*.923*r*v for p,n,v,r in sections[4:46]]
        tube("Glove | "+name+" seam",seam,.038,'web',n=6)


def _glove(s):
    palm = [
        (85.15,28.45,-2.72,1.43,3.28), (85.5,28.39,-2.62,1.96,4.32),
        (86.6,28.19,-2.54,2.19,4.68), (88.3,27.85,-2.46,2.48,4.84),
        (90,27.53,-2.27,2.64,4.76), (91.4,27.31,-2.19,2.71,4.37),
        (93.2,27.29,-2.04,2.84,3.89), (95.46,27.12,-1.72,3.30,3.69)
    ]
    def leather(z,t,offset=0):
        x,y,rx,ry = _profile(palm,z)
        dx = (rx+offset)*_power(cos(t),.70)
        dy = (ry+offset)*_power(sin(t),.70)
        # Slightly raised pinky, fingers set on a diagonal across the palm.
        dz = .039*dy+.105*max(0,dy)*_bell((z-85)/2.9)
        return Vector((s*(x+dx-.021*dy),y+dy,z+dz))
    loft("Glove | palm",_loops(leather,[85.15+i*.39 for i in range(27)],36),'coal',sub=1)
    _band("Glove | tongue",leather,93.4,1.07,.245,'leather',n=36)
    for t in (-1.68,1.82):
        tube("Glove | palm seam",[leather(86.1+.22*j,t+.10*sin(.16*j),.015)
                                  for j in range(35)],.073,'web',n=8)

    def back(d,y,z):
        return Vector((s*(30.22-.052*y*y-.079*z+d),-2.44+y+.088*z,89.53+z-.075*y))
    shell = [(-4.73,-3.04),(-3.56,-4.14),(2.94,-4.14),(4.71,-2.91),
             (4.71,1.45),(3.40,3.84),(-3.92,3.84),(-4.73,2.58)]
    _plate("Glove | padded backing",back,shell,-.85,.94,'leather',.204)
    _plate("Glove | knuckle guard",back,[(y*.967,z*.961) for y,z in shell],
           -.035,1.18,'bone',.195)
    upper = [(-3.81,-.49),(3.76,-.49),(3.76,1.21),(2.84,2.95),(-3.81,2.95)]
    _plate("Glove | top panel",back,upper,1.094,.235,'bone',.068)
    lower = [(-3.76,-2.61),(-3.13,-3.25),(2.81,-3.25),(3.77,-2.41),
             (3.77,-.86),(-3.76,-.86)]
    _plate("Glove | bottom panel",back,lower,1.094,.235,'bone',.067)
    for y,z in [(-3.10,2.36), (2.5,2.36), (-3.10,-2.43), (2.92,-2.43)]:
        axis = Vector((s,.10*y,.08)).normalized()
        cyl("Glove | stud",back(1.32,y,z),.204,.099,'nickel',axis,.039,16)
    # The thumb leaves the palm on its inner side, forming a free web space
    # between it and the index finger. It does not share the finger sweep.
    thumb = [
        (81.59,23.96,-5.31,.42,.47), (81.82,23.88,-5.45,.81,.99),
        (82.48,23.74,-5.59,1.06,1.23), (84.10,23.53,-5.69,1.11,1.26),
        (84.48,23.53,-5.75,1.07,1.18), (84.94,23.63,-5.76,1.24,1.32),
        (86.32,24.10,-5.38,1.32,1.48), (87.6,24.59,-4.99,1.42,1.61),
        (88.87,25.31,-4.40,1.75,2.04), (90.47,26.02,-3.81,1.85,2.37),
        (91.62,26.60,-3.28,1.38,2.00), (92.20,26.98,-2.94,.80,1.33)
    ]
    def thumb_leather(z,t):
        x,y,rx,ry = _profile(thumb,z)
        return Vector((s*(x+rx*_power(cos(t),.79)),y+ry*_power(sin(t),.79),z))
    loft("Glove | thumb",_loops(thumb_leather,[81.59+.24*j for j in range(45)],24),
         'rubber',sub=1)
    for a,b in ((85.08,87.7),(88.08,90.12)):
        rings = []
        for j in range(8):
            z = a+(b-a)*j/7
            x,y,rx,ry = _profile(thumb,z)
            rings.append(oval(s*x,y-ry+.094,z,rx*.88,.47,n=20,p=.60))
        loft("Glove | thumb pad",rings,'coal',sub=1)
    tube("Glove | thumb seam",[thumb_leather(82.61+j*.24,-2.55) for j in range(33)],.043,'web',n=6)
    _finger(s, "Index", (28.50,-6.00,86.8), 10.51, 1.02, (-.9,25,57), -.041)
    _finger(s, "Middle",(28.77,-3.64,86.5), 11.47, 1.09, ( 1.6,30,62), -.007)
    _finger(s, "Ring",  (28.71,-1.28,86.8), 10.99, 1.04, ( 3.7,37,70), .001)
    _finger(s, "Little",(28.23,  .95,87.4),  9.43,  .96, ( 5.8,42,69), .052)


def build():
    for s,side,idx in ((1,'L',11),(-1,'R',13)):
        group(f"{idx} Sleeve and guard | {side}")
        _jacket(s)
        _wrist(s)
        group(f"{idx+1} Glove | {side}")
        _glove(s)
