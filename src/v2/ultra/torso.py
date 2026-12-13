"""Jacket, collar, support harness, belt, chest unit and backpack.

The path of a shoulder strap is specified by its centre line in a side view.
The second coordinate in a strap frame points out from the body.
"""
from forge import *
from mathutils import Euler


def section(w, h, cut):
    a, b = w/2, h/2
    return [(-a+cut,-b),(a-cut,-b),(a,-b+cut),(a,b-cut),
            (a-cut,b),(-a+cut,b),(-a,b-cut),(-a,-b+cut)]


def plate(name, loc, size, mat, cut, bevel, rot=(0,0,0)):
    """Clipped corner panel, with its large face in the local XZ plane."""
    w,d,h = size
    frame = Euler(rot).to_matrix()
    rows = [[Vector(loc)+frame@Vector((x,y,z)) for x,z in section(w,h,cut)]
            for y in (-d/2, d/2)]
    return loft(name,rows,mat,False,bevel)


def hoop(name, rings, mat, sub=1):
    n, m = len(rings[0]), len(rings)
    faces = [(i*n+j, i*n+(j+1)%n, (i+1)%m*n+(j+1)%n, (i+1)%m*n+j)
             for i in range(m) for j in range(n)]
    return mesh(name, [v for ring in rings for v in ring], faces, mat, sub=sub)


def frame(name, pos, width, height, depth, bar, mat, rot=(0,0,0)):
    # The buckle is an actual frame, so the strap remains visible through it.
    r = Euler(rot).to_matrix()
    rings = []
    for b, d in [(0,-depth/2), (0,depth/2), (bar,depth/2), (bar,-depth/2)]:
        rings.append([Vector(pos) + r@Vector((x,d,z))
                      for x,z in section(width-2*b,height-2*b,bar*(.6 if b else 1.25))])
    obj = hoop(name, rings, mat, 0)
    for f in obj.data.polygons:
        f.use_smooth = False
    bevel = obj.modifiers.new('Rolled corners','BEVEL')
    bevel.width, bevel.segments = bar*.24, 3
    return obj


def sweep(points, div=4):
    pts = [Vector(v) for v in points]
    curve = []
    for i in range(len(pts)-1):
        a,b,c,d = pts[max(0,i-1)],pts[i],pts[i+1],pts[min(i+2,len(pts)-1)]
        for j in range(div):
            t = j/div
            curve.append((2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*(b-c)+d-a)*t**3)*.5)
    return curve+[pts[-1]]


def bolt(x,y,z, radius=.28, side=-1, mat='nickel'):
    cyl('Recess', (x,y,z),radius*1.3,.09,'rubber',(0,side,0),.02,16)
    cyl('Fastener', (x,y+side*.065,z),radius,.12,mat,(0,side,0),.026,12)
    cyl('Hex socket', (x,y+side*.131,z),radius*.47,.018,'coal',(0,side,0),0,6)


def jacket():
    group('05 Jacket & high collar')
    # Padded shell with a narrow hem below the belt and a sloping shoulder line.
    table = [(99.6,14.4,10.45,.1), (100,15.45,10.8,.1), (101,15.7,11.12,.1),
             (103,15.25,10.45,0), (105,14.15,10.0,0), (110,14.1,9.85,0),
             (112,14.6,10,0),(115,14.85,10.3,0),(119,14.55,10.2,0),
             (123,15.15,10.55,-.1),(128,15.62,10.92,-.24),(133,16.32,11.23,-.32),
             (137,16.62,10.92,-.21),(141,16.86,9.91,-.06),(143,16.9,8.92,.14),
             (144.8,15.4,7.56,.36),(146.4,11.1,7.4,.25),(147,8.3,6.55,.15)]
    def point(t,z,pad=0):
        rx,ry,cy = [np.interp(z,[r[0] for r in table],col) for col in list(zip(*table))[1:]]
        a,b = (math.copysign(abs(q)**.78,q) for q in (sin(t),cos(t)))
        g = lambda u: exp(-u*u)
        scale = .14*sin(t*6+.13*z) + .09*cos(t*11-z*.27)
        for mid,slope,k,amp in [(102,1.4,.85,.36),(111.6,.9,.66,.43),
                                 (117,2,1.1,.37),(121.8,-2.8,1.24,.38),
                                 (129,-2,1.5,.29),(138.8,2,1.35,.3)]:
            u = (z-mid-slope*sin(t*2+.4)) / k
            scale += amp*(g(u)-.85*g(u-1.38))*(.36+.65*abs(a))
        scale += pad
        return Vector(((rx+scale)*a,cy-(ry+scale)*b,z))
    def ring(z,pad=0):
        return [point(i*pi/40,z,pad) for i in range(80)]
    loft('Utility jacket',[ring(z) for z in np.linspace(99.6,147,76)],'coal',sub=1)
    for z in (100.5,101):
        tube('Hem piping',ring(z,.027),.095,'seam',True,8)
    # Contrasting fabric under the arm openings and two woven side stripes.
    for s in (-1,1):
        for lo,hi,mat,pad in [(114,142,'gold',.08),(120.5,124.2,'bone',.21)]:
            rows = []
            for z in np.linspace(lo,hi,int(hi-lo)*2+4):
                edge = .78-.10*cos(.25*z)
                rows.append([point(s*(pi/2+a*edge), z, h)
                             for h,seq in [(pad,np.linspace(-1,1,33)),(-.32,np.linspace(1,-1,33))]
                             for a in seq])
            # Each end is a crescent. Bridge the inner and outer arcs
            # with quads so subdivision keeps the strip's thickness.
            n = len(rows[0])
            verts = [p for row in rows for p in row]
            faces = [(i+j,i+(j+1)%n,i+n+(j+1)%n,i+n+j)
                     for i in range(0,len(verts)-n,n) for j in range(n)]
            for end in (0,len(verts)-n):
                faces.extend((end+j,end+j+1,end+n-2-j,end+n-1-j)
                             for j in range(n//2-1))
            mesh('Underarm inset',verts,faces,mat,sub=1)
        for t in (.66,2.54):
            tube('Princess seam',[point(t*s,z,.018) for z in np.linspace(102,143,64)],
                 .09,'web')
    # A double storm flap and its inset tape.
    for s in (-1,1):
        rows = []
        for z in np.linspace(100,142,64):
            y = point(0,z)[1]
            rows.append([(s*(.84+u),y+v-.13,z) for u,v in section(1.61,.64,.17)])
        loft('Storm flap',rows,'leather',sub=1)
        tube('Topstitch',[(1.26*s,point(0,z)[1]-.404,z) for z in np.linspace(101,141,56)],
             .052,'stone',n=6)
    # Collar turns up at the nape and opens into two shaped lapels.
    def collar(t,r,v):
        c = cos(t)
        z = 141.0 - 1.6*c + (7.9-2.95*c**3 - 2.3*max(0,c)**6)*v
        return ((9.9+r-.55*v)*sin(t), -.34-(9.94+r-.89*v)*c, z)
    for name,mat,cross in [
        ('Fleece lining','rubber',[(-2,0),(.75,0),(.8,.88),(.37,1.04),(-.6,1.08),(-1.9,1.04)]),
        ('Collar facing','bone',[(-.7,0),(1.28,0),(1.31,.12),(1.5,.69),(1.15,.97),(.44,1.05),(-.72,1.04)]),
        ('Collar welt','leather',[(1.1,.33),(1.66,.34),(1.62,.48),(1.1,.49)])]:
        loft(name,[[collar(t,r,v) for r,v in cross] for t in np.linspace(.46,2*pi-.46,78)],mat,sub=2)
    for s in (-1,1):
        tube('Turned collar edge', [collar(s*t,.84,1) for t in np.linspace(.5,pi,40)],
             .18,'ivory')


def harness():
    group('06 Load harness & buckles')
    # Complete lower belt, set above the utility belt.
    hoop('Kidney strap',[oval(0,0,z,14.66+d,10.3+d,72,.77) for z,d in
         [(112.5,-1.2),(112.44,1),(112.62,1.7),(113,1.9),(117.7,1.82),
          (118.2,1.54),(118.35,.95),(118.26,-1.2)]],'web')
    # Open a more articulated path over the shoulders than a simple torus.
    profile = [(9.15,-9.3,109.6),(9.1,-10.05,114.5),(9.6,-10.16,119),
               (10.15,-10.46,125),(10.35,-10.67,131),(10.65,-10.59,136),
               (11.6,-9.65,141.0),(12.9,-7.45,144.92),(13.52,-4.1,146.44),
               (13.56,0,146.91),(13.44,4.5,146.39),(12.4,8.15,144.95),
               (11.45,10.3,141.3),(10.65,10.35,136.1),(10.53,10.13,125),
               (10.7,9.3,115)]
    for s in (-1,1):
        pts = sweep([(s*x,y,z) for x,y,z in profile],5)
        def at(i,u,v):
            t = (pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            normal = Vector((1,0,0)).cross(t).normalized()
            width = t.cross(normal)
            camber = s*(.32-.245*exp(-((i-45)/14)**2))
            return pts[i]+(width*cos(camber)-normal*sin(camber))*u + (
                width*sin(camber)+normal*cos(camber))*v
        def strap(name,start,end,w,d,lift,mat):
            rows = []
            for i in range(start,end+1):
                rows.append([at(i,u,v+lift) for u,v in section(w,d,min(.52,d*.39))])
            loft(name,rows,mat,sub=1)
        strap('Shoulder pad',0,len(pts)-1,6.55,2.4,-.39,'rubber')
        strap('Binding',1,len(pts)-2,5.89,1.08,.77,'web')
        strap('Load strap',2,len(pts)-3,4.16,.48,1.37,'coal')
        for side in (-1,1):
            for u,v,rad,mat in [(2.67,1.12,.09,'slate'),(1.85,1.57,.06,'leather')]:
                tube('Bound edge',[at(i,side*u,v) for i in range(3,len(pts)-2)],rad,mat,n=7)
        for i in (12,14,25,28,31,35,38,41,46,52,56):
            rows = [[at(j,u,v) for u,v in [(-2.26,1.39),(-2.23,1.98),(2.23,1.98),(2.26,1.39)]]
                    for j in (i,i+1)]
            loft('Webbing keeper',rows,'seam' if i!=41 else 'gun',False,.133)
        for i,rot in [(6,(.03,s*.05,s*.31)),(29,(-.38,s*.24,s*.26)),(54,(.41,s*.19,-s*.33))]:
            c = at(i,0,1.72)
            frame('Ladder lock', c, 5.0, 5.6, .73,.59,'nickel',rot)
            box('Slide',c,(4.62,.84,.65),'silver',.16,rot)
            p = c+Euler(rot).to_matrix()@Vector((0,-.17 if i<40 else .17,1.27))
            box('Retention loop',p,(3.7,.76,1.15),'leather',.24,rot)
        # Side adjuster below the arm.
        box('Side pull', (s*14.45,-5.5,115.65), (4.35,3.18,4.9),'seam',.63,(0,0,s*.86))
        frame('Side pull buckle',(s*15.67,-6.8,115.6),3.65,4.71,.55,.43,'gun',(0,0,s*.86))


def chest():
    group('07 Chest unit')
    # High horizontal clasp across the upper chest.
    plate('Clasp webbing',(0,-11.02,139.18),(20.26,2.46,4.87),'web',.75,.34)
    plate('Clasp liner',(0,-12,139.18),(13.5,1.1,5.6),'leather',.58,.16)
    plate('Clasp',(0,-12.79,139.18),(8.16,1.33,5.15),'bone',.49,.23)
    plate('Clasp face',(0,-13.51,139.18),(6.63,.44,3.64),'ivory',.25,.12)
    box('Clasp catch',(0,-13.88,139.33),(4.23,.42,1.27),'stone',.13)
    box('Clasp ridge',(0,-14.09,139.41),(4.02,.19,.61),'ivory',.08)
    for s in (-1,1):
        x = s*7.33
        box('Clasp guide',(x,-12.31,139.15),(1.58,1.14,5.5),'stone',.17)
        box('Clasp loop',(x,-12.84,139.15),(.89,.74,2.42),'silver',.18)
        bolt(s*5.41,-12.57,139.21,.263)
    # Casing, neoprene isolator and the high-visibility removable face.
    plate('Mount',(0,-11.41,129.17),(21.13,2.22,12.42),'rubber',1.25,.49)
    plate('Backing',(0,-12.31,129.28),(17.73,2.27,13.65),'gun',1,.31)
    plate('Case rim',(0,-13.66,129.07),(13.19,2.87,12.44),'slate',.83,.33)
    plate('Weather seal',(0,-15.03,129.09),(12.2,.53,11.44),'black',.53,.12)
    plate('Shell lip',(0,-15.53,128.55),(11.99,1.31,11.55),'ochre',.66,.23)
    plate('Front panel',(0,-16.05,129.11),(11.8,1.63,10.09),'gold',.7,.26)
    plate('Signal recess',(0,-16.93,131.82),(4.82,.32,1.97),'ochre',.28,.06)
    plate('Status lamp',(0,-17.13,131.86),(3.73,.21,1.32),'lamp',.2,.065)
    plate('Connector gasket',(.38,-16.97,128.95),(8.16,.85,3.84),'leather',.38,.13)
    plate('Connector',(.42,-17.39,128.96),(7.55,1.25,3.18),'gun',.36,.19)
    box('Bridge',(.2,-18.09,128.92),(4.23,.62,2.45),'steel',.22)
    for z in (128.62,129.19):
        box('Bridge grip',(.2,-18.39,z),(3.33,.14,.17),'slate',.047)
    box('Guide',(-4.12,-17.04,128.53),(.45,.46,4.02),'nickel',.145)
    for s in (-1,1):
        bolt(3.4*s+.38,-18.01,129.02,.32)
        for z in (125.27,132.9):
            bolt(4.56*s,-16.87,z,.28,-1,'steel')
        plate('Side slide',(s*7.08,-13.85,129.39),(1.84,2.01,10.66),'coal',.48,.20)
        # The two side fittings on the original are deliberately asymmetric.
        x = s*10.14
        rot = (0,s*.012,s*.21)
        plate('Strap module',(x,-12.52,128.46),(4.39,2.58,11.07),'slate',.48,.20,rot)
        plate('Runner',(x,-13.79,128.46),(3.91,.82,10.22),'steel',.35,.18,rot)
        if s>0:
            for z in (124.6,127.4,130.18):
                box('Insulating block',(x,-14.25,z),(3.67,.79,2.39),'stone',.19,rot)
            box('Pull switch',(x,-14.88,129.31),(1.64,.91,3.61),'yellow',.18,rot)
            box('Pull switch hinge',(x,-15.32,129.1),(1.86,.27,.59),'brass',.12,rot)
        else:
            box('Socket',(x,-14.34,129.72),(2.28,.67,5.65),'slate',.28,rot)
            for z in (128.3,131.2):
                bolt(x,-14.68,z,.48,-1,'steel')
            box('Key',(x,-14.54,126.27),(1.33,.58,2.21),'gun',.15,rot)
        box('Swivel clip',(x,-12.61,135.01),(1.76,1.83,2.09),'nickel',.35,rot)
        cyl('Pin',(x,-13.68,135.01),.48,2.31,'brass',(0,0,1),.085)


def belt():
    group('08 Utility belt & pouches')
    hoop('Belt lining',[oval(0,0,z,14.65+d,10.47+d,80,.784) for z,d in
         [(103.89,-1.4),(103.83,.5),(104,.93),(110.76,.96),(111.35,.69),(111.3,-1.4)]],'rubber')
    hoop('Belt',[oval(0,0,z,14.65+d,10.47+d,80,.784) for z,d in
         [(104.71,.19),(104.72,1.43),(104.85,1.63),(110.4,1.62),(110.62,1.45),(110.63,.2)]],'leather')
    for z in (105.28,109.99):
        tube('Belt seam',oval(0,0,z,16.25,12.07,80,.784),.052,'stone',True,6)
    plate('Buckle underlay',(0,-12.18,107.69),(8.62,1.13,6.72),'rubber',.36,.25)
    frame('Centre buckle',(0,-13.07,107.69),7.36,6.48,1.11,.9,'silver')
    box('Retainer',(-1.97,-12.92,107.65),(1.13,.87,4.58),'leather',.11)
    box('Tongue',(-1.0,-13.42,107.72),(4.74,.61,.67),'nickel',.16)
    cyl('Rivet',(1.54,-12.93,107.69),.41,.64,'steel',(0,-1,0),.11)
    for s in (-1,1):
        x = 10.92*s
        angle = s*.47
        rot = (0,0,angle)
        def pos(x0,y,z):
            return (x+x0*cos(angle)-y*sin(angle),-10.61+x0*sin(angle)+y*cos(angle),z)
        for u in (-3.69*s,3.44*s):
            box('Belt loop',pos(u,1.37,107.62),(1.11,1.9,6.23),'web',.22,rot)
        plate('Kit pouch',pos(0,0,107.44),(6.64,4.38,9.44),'web',.7,.44,rot)
        plate('Kit front',pos(0,-1.52,107.25),(6.41,2.19,8.06),'cloth',.45,.18,rot)
        plate('Pocket flap',pos(0,-2.22,109.15),(6.32,1.64,5.12),'steel',.42,.17,rot)
        box('Tab',pos(0,-3.09,106.83),(1.97,.89,5.23),'leather',.28,rot)
        box('Tab tip',pos(0,-3.51,105.45),(1.88,.38,1.61),'nickel',.15,rot)
        box('Brass latch',pos(0,-3.53,108.11),(1.53,.64,2.05),'brass',.15,rot)
        box('Latch face',pos(0,-3.86,108.11),(1.05,.19,1.64),'gold',.09,rot)
        box('Side pocket',(s*16.26,-.6,107.56),(3.76,6.21,7.2),'web',.66)
        box('Side flap',(s*17.71,-.6,108.42),(1.69,6.18,4.06),'leather',.35)
        box('Catch',(s*18.41,-.6,107.32),(.86,1.81,2.63),'nickel',.2)
        # Offset canisters behind the belt. They clear the side of the thigh.
        x,y = s*13.77,11.9
        box('Canister loop',(s*13.4,8.65,105),(5.71,5.33,6.66),'rubber',.73)
        for z,r,h,m in [(102.74,3.02,13.64,'stone'),(102.77,3.21,7.84,'bone'),
                         (109.2,2.84,2.71,'gun'),(110.72,1.45,1.67,'steel'),
                         (111.43,1.09,.45,'brass'),(96.24,2.91,.98,'steel')]:
            cyl('Canister',(x,y,z),r,h,m,bevel=.21)
        for z in (97.49,106.08):
            cyl('Canister band',(x,y,z),3.37,1.25,'leather',bevel=.16)
            box('Band clasp',(x,y+3.27,z),(1.51,.51,1.27),'nickel',.14)
    # Soft lumbar roll, with two retaining straps and quick-release fittings.
    plate('Rear satchel',(0,13.25,105.75),(21.64,8.79,13.38),'leather',1.15,.48)
    plate('Expansion fold',(0,15.84,104.41),(21.68,5.68,7.29),'web',.59,.24)
    plate('Satchel cover',(0,15.66,108.52),(21.83,6.83,6.51),'leather',.78,.66)
    box('Fold seam',(0,18.64,103.05),(19.63,.33,.45),'coal',.10)
    for s in (-1,1):
        x = 6.83*s
        box('Satchel strap',(x,18.81,105.7),(2.27,1.68,13.24),'web',.43)
        box('Strap return',(x,15.58,112.02),(2.47,7.34,1.11),'web',.31)
        frame('Rear slider',(x,19.79,106.54),3.0,2.67,.8,.43,'brass')
        box('Rear slide stop',(x,19.75,106.54),(2.53,.66,.53),'nickel',.12)


def pack():
    group('09 Backpack | chassis')
    # Recess the inner chassis into a padded back panel.
    plate('Back pad',(0,10.64,128.83),(25.17,4.27,30.33),'web',2.86,1.18)
    plate('Suspension',(0,12.43,129.06),(27.45,2.89,29.26),'gun',2.45,.59)
    plate('Hardcase',(0,16.13,128.95),(26.26,7.54,29.95),'coal',1.87,.76)
    plate('Compression seal',(0,19.26,129.06),(25.54,1.94,29.02),'black',1.61,.46)
    plate('Outer shell',(0,20.44,129.36),(22.77,3.83,27.81),'slate',1.83,.57)
    plate('Crown plate',(0,17.59,143.1),(15.88,9.44,3.09),'stone',.83,.36)
    plate('Top cap',(0,17.45,144.63),(10.4,5.9,1.84),'gun',.65,.18)
    box('Top locator',(0,17.45,145.61),(6.34,3.4,.65),'gold',.2)
    box('Locator lamp',(0,17.45,146),(4.95,1.41,.19),'lamp',.09)
    # One moulded carrying handle with chamfered shoulders, set across the top.
    handle = [(-7,145),(-7,147.64),(-5.3,149.54),(5.3,149.54),(7.0,147.64),
              (7,145),(5.37,145),(5.37,147),(4.58,147.82),(-4.58,147.82),
              (-5.37,147),(-5.37,145)]
    loft('Handle', [[(x,y,z) for x,z in handle] for y in (15.26,20.2)],
         'gun',False,.25)
    box('Carry grip',(0,17.72,148.84),(8.64,5.48,2.33),'rubber',.63)
    for s in (-1,1):
        box('Handle socket',(s*6.21,17.72,144.71),(3.34,6.76,2.41),'steel',.38)
        plate('Side bumper',(s*12.04,16.14,129.76),(5.38,8.78,27.08),'gun',1.28,.6)
        for z in (116.27,138.45):
            box('Case wing',(s*13.22,15.47,z),(4.47,7.94,4.65),'slate',.71)
            box('Wing pad',(s*15.42,15.47,z),(1.04,5.06,3.28),'rubber',.49)
            cyl('Wing pin',(s*15.94,15.47,z),.63,.26,'steel',(s,0,0),.06,12)
        # Latches on the sides of the upper enclosure.
        box('Side buckle',(s*14.01,19.57,138.06),(3.46,3.63,5.02),'steel',.36)
        frame('Buckle',(s*15.73,19.52,138.29),3.24,4.37,.78,.56,'gun',(0,0,pi/2))
        cyl('Latch pivot',(s*15.96,19.55,138.11),.63,.63,'nickel',(s,0,0),.07)
        cyl('Latch inset',(s*16.29,19.55,138.11),.29,.08,'rubber',(s,0,0),.02,6)
        plate('Latch slider',(s*12.12,20.91,137.15),(3.19,2.23,8.28),'web',.88,.3)
        for z in (134.84,139.16):
            bolt(s*12.19,22.05,z,.41,1,'nickel')
    group('10 Backpack | modules & conduit')
    # Upper equipment cover.
    plate('Service bay',(0,22.06,136.91),(16.7,3.05,10.01),'steel',.73,.34)
    plate('Service cover',(0,23.39,137.27),(15.61,1.1,7.73),'stone',.57,.25)
    plate('Spring clamp',(0,24.05,137.85),(8.53,.84,3.64),'bone',.34,.16)
    box('Thumb lift',(0,24.48,137.32),(7.18,.86,1.17),'ivory',.15)
    box('Return',(0,24.09,135.54),(5.01,.57,1.05),'leather',.12)
    for s in (-1,1):
        for z in (134.49,140.11):
            bolt(s*6.74,23.96,z,.31,1,'nickel')
        box('Case strap',(s*5.43,23.86,137.42),(1.39,.73,7.35),'web',.18)
        box('Case strap tail',(s*5.43,24.32,139.82),(1.74,.44,1.36),'nickel',.11)
    # Twin signal lamps recessed between protective aluminium rails.
    plate('Backlight seal',(0,22.23,126.4),(14.58,2.92,11.28),'rubber',.68,.39)
    plate('Backlight bezel',(0,23.4,126.51),(12.58,1.79,10.77),'ochre',.7,.24)
    plate('Backlight surround',(0,24.09,126.58),(11.95,.83,9.91),'gold',.53,.16)
    for z in (124.36,128.02):
        plate('Insulator',(0,24.49,z),(8.63,.34,2.17),'ochre',.19,.08)
        plate('Rear beacon',(0,24.73,z),(7.8,.32,1.53),'lamp',.2,.07)
    box('Lower recess',(0,22.41,119.21),(10.35,1.13,3.09),'black',.33)
    for z in (118.39,119.2,120.01):
        box('Cooling fin',(0,23.01,z),(9.61,.41,.28),'gun',.098)
    # Keep the bend radius larger than the tube radius at both elbows.
    left = [(-12.31,118.6),(-12.31,117.15)]
    left.extend((-10.21-2.10*cos(t),116.11-2.10*sin(t))
                for t in np.linspace(0,pi/2,16))
    bar = left + [(x,114.01) for x in np.linspace(-10.21,10.21,25)[1:-1]]
    bar.extend((-x,z) for x,z in reversed(left))
    tube('Protection bar',[(x,22.76-1.27*(x/12.31)**2,z) for x,z in bar],
         1.08,'nickel',n=20)
    for s in (-1,1):
        x = s*6.1
        plate('Guard rail',(x,23.33,123.27),(2.38,2.29,19.72),'steel',.48,.27)
        for z in (114.6,121.97,131.12):
            box('Rail clamp',(x,24.02,z),(2.54,1.64,2.45),'slate',.28)
            bolt(x,24.84,z,.41,1,'brass' if z==114.6 else 'nickel')
        box('Rail foot',(x,21.69,114.93),(2.54,4.48,2.58),'stone',.28)
        x = s*12.57
        plate('Beacon housing',(x,19.69,126.72),(5.71,6.89,13.39),'slate',.73,.51)
        plate('Side bumper',(x,22.49,126.75),(5.26,2.26,11.54),'steel',.53,.35)
        for turn in (0,s*pi/2):
            dx,dy = sin(turn),cos(turn)
            p = (x+2.89*dx,20.98+2.7*dy,126.83)
            box('Window bezel',p,(2.47,.51,6.44),'gun',.19,(0,0,turn))
            p = (p[0]+dx*.33,p[1]+dy*.33,p[2])
            box('Amber window',p,(1.96,.39,5.72),'gold',.14,(0,0,turn))
            p = (p[0]+dx*.21,p[1]+dy*.21,p[2])
            box('Position light',p,(1.48,.24,4.97),'lamp',.11,(0,0,turn))
        for z in (122.62,131.05):
            bolt(x,23.62,z,.32,1)
        for z,r,h,m in [(120.05,1.82,1.77,'rubber'),(118.45,1.23,1.97,'steel'),
                        (117.08,1.65,1.21,'leather')]:
            cyl('Gland',(x,21.41,z),r,h,m,bevel=.16,n=16)
        # External cable descends in a slack loop from the power connector.
        path = [(12.48,17.93,116.77),(12.48,17.93,110.5),(12.82,18.44,108.24),
                (13.3,20.28,107.34),(13.5,22.52,107.94),(13.46,23.54,110.75),
                (13.3,23.7,115.77),(13.23,23.34,117.67),(13.18,22.11,118.93),
                (13.01,21.2,119.69)]
        tube('Power lead',sweep([(s*u,v,w) for u,v,w in path],6),.76,'rubber',n=14)
        for i in range(5):
            cyl('Strain relief',(s*12.49,17.93,113.42+i*.55),.96,.36,'gun',bevel=.07,n=16)


def build():
    jacket()
    harness()
    chest()
    belt()
    pack()
