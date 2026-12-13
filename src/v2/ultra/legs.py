"""V2-ultra. Continuous trouser shell, fitted equipment, boots. Units in cm."""
from bisect import bisect
from math import cos, sin, pi, exp, radians
from mathutils import Vector, Euler, Matrix
from forge import group, box, cyl, tube, mesh, loft, oval

T = 2*pi
N = 64
# Height, distance from middle, centre depth, half width, front and back radii.
PROFILE = [
    (26.6,12.4,3.8,5.3,6.0,6.2), (28,12.4,3.7,6.1,6.7,6.8),
    (29.4,12.5,3.4,7.8,7.9,8.1), (31.9,12.55,3.3,8.35,8.7,8.8),
    (34.9,12.5,3.5,8.55,8.5,9.0), (37,12.5,3.3,7.35,7.5,8.6),
    (40,12.5,3.0,7.6,7.9,9.1), (44,12.4,2.5,8.15,8.5,10.15),
    (48,12.25,1.9,8,8.6,9.45), (52.4,12.05,.85,7.65,8.3,8.75),
    (55,11.95,.25,7.1,8.45,7.85), (57.5,11.8,-.25,6.95,8.5,7.7),
    (60,11.65,-.4,7.15,8.6,7.8), (63.6,11.5,-.65,7.95,8.7,8.55),
    (67.5,11.15,-.6,8,9.1,8.9), (73,10.6,-.3,8.55,9.6,9.4),
    (79.5,10,0,8.7,9.85,10.4), (82,9.55,.15,8.75,10,10.6),
    (84,9.1,.25,9,10.15,10.85), (87,8.9,.3,9.1,10,11.1),
]


def interp(table, z):
    i = max(0, min(len(table)-2, bisect([r[0] for r in table], z)-1))
    a,b = table[i:i+2]
    k = max(0, min(1, (z-a[0])/(b[0]-a[0])))
    left, right = table[max(i-1,0)], table[min(i+2,len(table)-1)]
    def mix(v,x,y,w):
        m = (y-v)*(b[0]-a[0])/(b[0]-left[0])
        n = (w-x)*(b[0]-a[0])/(right[0]-a[0])
        return (1-k)**2*((1+2*k)*x+k*m)+k*k*((3-2*k)*y+(k-1)*n)
    return [mix(*vs) for vs in list(zip(left,a,b,right))[1:]]


def gauss(x):
    return exp(-x*x)


def pleats(s,t,z):
    # Local ridges with compressed valleys. Shift their phase between the two legs.
    def fold(height,slope,width,amplitude,phase,spread):
        z0 = height + slope*sin(t-phase+.3*s) + .62*sin(2*t+phase+s)
        d = (z-z0)/width
        weight = exp(spread*(cos(t-phase)-1))
        return amplitude*weight*(gauss(d)-.78*gauss((d-1.32)*1.27))
    return (
        fold(30.3,1.45,1.12,1.22,.0,.65) + fold(31.5,-1.2,1.2,.93,3.5,1.25)
        + fold(34.0,-2,1.05,1.21,1.45,.78) + fold(35.4,2.5,1.25,1.29,-.88,1.4)
        + fold(37.8,-2.7,1.4,.91,3.35,1.3) + fold(41,3.6,1.95,.69,0,2)
        + fold(43.7,-4.65,1.7,.46,.07,1.63)
        + fold(48,-4,1.6,.66,-1.1,1.85) + fold(53.3,1.6,1,.82,3,1.2)
        + fold(59.8,-1.4,1.1,1.24,3.5,1.1) + fold(61.7,2.2,1.05,1.25,1.86,1.6)
        + fold(63.6,-3.6,1.28,1.22,.24,1.4) + fold(65.6,2.6,1.1,.93,4.35,1.45)
        + fold(69.1,4.1,1.6,.58,.6,2.2) + fold(78.3,-2.3,1.07,.52,0,1.8)
        + fold(84,-3.4,1.1,.6,1.4,1.4)
        + (.19*sin(5*t+z*.16+s)+.15*sin(8*t-z*.22)+.087*sin(12*t+z*.21+s))
    )


def leg(s,t,z,pad=0):
    x,y,rx,rf,rb = interp(PROFILE,z)
    w = min(1, max(0,(z-26.6)/2),max(0,(84.5-z)/3.5))
    # Webbing compression damps the cloth relief underneath each tensioned strap.
    for mid,half in ((82.35+1.65*sin(t),1.8), (58.6+.47*sin(t),2.12),
                     (50.65+.58*cos(t),1.55)):
        w *= min(1, max(.065,(abs(z-mid)-half)/1.25))
    offset = pad + w*pleats(s,t,z)
    return Vector((s*(x + (rx+offset)*sin(t)), y-((rf if cos(t)>0 else rb)+offset)*cos(t), z))


def quad(rows,wrap=False):
    return [(a[i-1],a[i],b[i],b[i-1]) for a,b in zip(rows,rows[1:])
            for i in range(0 if wrap else 1,len(a))]


def grid(rows,wrap=False):
    v = [p for line in rows for p in line]
    n = len(rows[0])
    return v,quad([list(range(i,i+n)) for i in range(0,len(v),n)],wrap)


def trousers():
    # Share exactly one edge chain from fly to seat. The two leg loops continue
    # upwards as a single waist loop above the span across the crotch.
    verts, faces, seam = [], [], {}
    def vertex(pos,key=None):
        if key is not None and key in seam:
            return seam[key]
        idx = len(verts)
        verts.append(pos)
        if key is not None:
            seam[key] = idx
        return idx

    for s in (-1,1):
        loop = []
        for j in range(91):
            z = 26.6 + j*(84.5-26.6)/90
            row = []
            for i in range(-8,56):
                t = i*T/N
                p = leg(s,t,z)
                # Fan into a low U around the inseam.
                u = ((i-48+32)%64-32)/8
                k = max(0, min(1,(z-79)/5.5))**2
                if abs(u)<=1:
                    target = Vector((0,.4-7*u,84.5+2.5*u*u))
                else:
                    target = leg(s,t,84.5)
                    target.x *= min(1,(abs(u)-1)*1.28)
                    target.z += 2.5
                p += k*(target-leg(s,t,84.5))
                row.append(vertex(p,('U',i) if j==90 and abs(u)<=1 else None))
            loop.append(row)
        faces.append(tuple(reversed(loop[0])))
        faces.extend(quad(loop,True))
        waist = [loop[-1][:49]]
        for z,rx,rf,rb,k in [
            (87.8,17.95,10.2,11.65,.21), (89,17.9,10.27,12,.42),
            (91,17.65,10.3,12.4,.65), (93,17.3,10.45,12.45,.85),
            (95.5,16.85,10.6,12.15,.95), (98.5,16.15,10.7,11.4,1),
            (101,15.4,10.5,10.7,1), (104,14.65,10.15,10.3,1),
            (106,14.5,9.95,10.15,1), (106.5,14.4,9.85,10.1,1),
        ]:
            row = []
            for j,idx in enumerate(waist[0]):
                p = verts[idx]
                t = j*pi/48
                x = s*rx*sin(t)**.84
                y = .26-(rf if t<pi/2 else rb)*cos(t)*(1+.15*sin(t)**2)
                y += .62*gauss(x/1.15)*gauss((z-92)/7)*cos(t)
                y += .4*gauss((z-89-abs(x)*.39)/1.2)*cos(t)
                pos = (p.x+(x-p.x)*k,p.y+(y-p.y)*k,z)
                row.append(vertex(pos, (z,j) if j in (0,48) else None))
            waist.append(row)
        faces.extend(quad(waist))
        rear = [[verts[line[j]] for j in range(30,44)] for line in waist[3:9]]
        pocket = [[Vector(p) + Vector((s*.12,.2,0)) for p in layer[::s]] for layer in rear]
        skin('Rear patch pocket',pocket,'cloth',.41,.09)
        skin('Welt',[[p+Vector((s*.12,.17,0)) for p in layer] for layer in pocket[-3:-1]],
             'web',.31,.08)
        tube('Pocket binding',[p+Vector((s*.03,.055,.03)) for p in pocket[0]],.085,'seam')
        if s<0:
            rim = waist[-1]
        else:
            faces.append(tuple(rim+waist[-1][-2:0:-1]))
    mesh('Coverall | continuous legs & seat',verts,faces,'cloth',sub=1)
    fly = [(-9.05,90.8,.15),(-9.3,91.3,.75),(-9.89,93,1.22),(-10.35,96,1.35),
           (-10.53,98,1.35),(-10.32,101,1.35),(-10,104.8,1.35)]
    skin('Fly placket',[[Vector((x,y,z)) for x in (-.66,0,w)] for y,z,w in fly],
         'cloth',.5,.11)
    tube('Fly | bound edge',[(-.62,y-.04,z) for y,z,w in fly],.083,'seam')


def skin(name,rows,mat,thick=.32,bevel=.06):
    """Add a closed underside along the local normals of a tailored panel."""
    verts, faces = grid(rows)
    n = len(rows[0])
    m = len(verts)
    for i,row in enumerate(rows):
        for j,p in enumerate(row):
            a = row[min(j+1,n-1)]-row[max(j-1,0)]
            b = rows[min(i+1,len(rows)-1)][j]-rows[max(i-1,0)][j]
            verts.append(p - a.cross(b).normalized()*thick)
    faces += [tuple(k+m for k in reversed(face)) for face in faces]
    rim = list(range(n))+list(range(2*n-1,m,n))+list(range(m-2,m-n-1,-1))+list(range(m-2*n,0,-n))
    faces.extend((i,j,j+m,i+m) for i,j in zip(rim,rim[-1:]+rim[:-1]))
    return mesh(name,verts,faces,mat,bevel=bevel)


class Local:
    """Local coordinates to mount hardware on tilted surfaces and mirrored legs."""
    def __init__(self,side,origin,rot=(0,0,0)):
        self.side = side
        self.o = Vector((side*origin[0],origin[1],origin[2]))
        self.r = Matrix.Diagonal((side,1,1)) @ Euler(rot).to_matrix()

    def __call__(self,p):
        return self.o+self.r@Vector(p)

    def block(self,name,p,size,mat,edge=.1,rot=(0,0,0)):
        orient = self.r@Euler(rot).to_matrix()@Matrix.Diagonal((self.side,1,1))
        return box(name,self(p),size,mat,edge,orient)

    def pin(self,name,p,r,h,mat,axis=(0,-1,0),edge=.05,n=24):
        return cyl(name,self(p),r,h,mat,self.r@Vector(axis),edge,n)

    def line(self,name,points,r,mat,closed=False):
        return tube(name,[self(p) for p in points],r,mat,cyclic=closed,n=8)

    def plate(self,name,outline,y0,y1,mat,edge=.12,taper=0):
        rings = [[self((x*(1-i*taper),y,z*(1-i*taper))) for x,z in outline]
                 for i,y in enumerate((y0,y1))]
        return loft(name,rings,mat,bevel=edge)

    def clasp(self,x,y,z,w,h,mat='nickel'):
        for k in (-1,1):
            self.block('Buckle | rail',(x+k*w*.5,y,z),(.42,.46,h+.25),mat,.1)
            self.block('Buckle | crossbar',(x,y,z+k*h*.5),(w,.46,.37),mat,.095)
        self.block('Buckle | tongue',(x+.28,y-.07,z),(w-.27,.4,.34),mat,.1)


def band(name,calc,lo,hi,depth,mat,n=64,edge=.08):
    # Four concentric edge loops form a single watertight annulus.
    rows = [[calc(T*i/n,z,r) for i in range(n)]
            for z,r in ((lo,0),(hi,0),(hi,-depth),(lo,-depth))]
    v, f = grid(rows,True)
    f += quad([list(range(3*n,4*n)),list(range(n))],True)
    return mesh(name,v,f,mat,bevel=edge)


def tailor(s):
    def patch(label,start,end,a,b,mat,bulge=.19):
        rows = []
        nz = round((end-start)*2)
        for i in range(nz+1):
            row = []
            for j in range(21):
                t = a+(b-a)*j/20
                z = start+(end-start)*i/nz + .5*(j/10-1)**2
                row.append(leg(s,t,z,bulge))
            rows.append(row[::s])
        skin(label,rows,mat,.42,.065)
        for j in (0,-1):
            tube('Double knee | seam',[row[j] for row in rows],.079,'seam',n=6)

    patch('Twill | reinforced thighs',65.8,81.8,-.57,.86,'cloth',.165)
    patch('Twill | shin panel',39.5,53.4,-.69,.73,'cloth',.18)
    for t in (1.76,4.11):
        tube('Felled seam',[leg(s,t+.05*sin(.13*i),27.7+.4*i,.035) for i in range(142)],
             .089,'seam',n=6)
    tube('Cuffed hem',[leg(s,T*i/N,29.6+.42*cos(T*i/N),.04) for i in range(N)],.12,'seam',cyclic=True)
    def thigh(t,h,r):
        return leg(s,t,82.35+1.65*sin(t)+h,.54+r)
    band('Suspension | thigh webbing',thigh,-1.8,1.8,.78,'leather')
    for j in (-1,1):
        tube('Webbing | selvedge',[thigh(T*i/N,1.49*j,.014) for i in range(N)],.066,'seam',cyclic=True,n=6)
    for rear in (False,True):
        if rear:
            q = Local(s,(8.1,11.05,82),(0,-.15,pi+.23))
        else:
            q = Local(s,(8,-10.11,82),(0,-.18,-.21))
        q.block('Strap return',(-1,-.02,0),(5.1,.62,3.35),'leather',.17)
        q.block('Belt keeper',(-2.23,-.32,0),(1,.5,3.54),'web',.12)
        q.clasp(.36,-.51,0,2.3,3.49,'brass')


def tools(s):
    q = Local(s,(15.53,-8.69,80.3),(-.03,-.114,.56))
    # A rigid dropped tool carrier and second bellows pouch around the outer seam.
    q.block('Holster | stiffener',(0,.85,1),(6.55,2.45,19),'gun',.5)
    q.block('Holster | panel',(0,-.6,-.53),(6.6,3.65,16.55),'slate',.57)
    q.block('Holster | draw flap',(0,-2.54,3.85),(6.66,1.07,6.23),'steel',.35)
    q.block('Holster | lower binding',(0,-2.43,-6.11),(6.29,.47,1.14),'gun',.15)
    q.block('Holster | pull tab',(0,-2.84,-.44),(2.3,.76,7.23),'web',.24)
    q.block('Holster | catch',(0,-3.27,.29),(1.94,.48,2.79),'brass',.19)
    q.block('Holster | thumb rest',(0,-3.56,.66),(1.25,.39,1.17),'gold',.15)
    for j in (-1,1):
        q.pin('Drain eyelet',(j*1.95,-2.48,-7.49),.24,.28,'black')
        q.line('Holster | binding',[(j*2.77,-2.408,z) for z in (-7.85,5.31)],.075,'gun')
    # Small cylindrical tools protrude above the reinforced openings.
    if s>0:
        q.pin('Inspection light | body',(-1.24,-.37,9.25),1.32,8.72,'nickel',(0,0,1),.12)
        for z,m in ((7,'gun'),(8.03,'gun'),(11.21,'brass'),(12.88,'stone')):
            q.pin('Inspection light | collar',(-1.24,-.37,z),1.41,.63,m,(0,0,1),.08)
        q.pin('Inspection light | lens',(-1.24,-.37,13.63),.94,.11,'rubber',(0,0,1),.03)
        q.block('Inspection light | slide',(-1.24,-1.71,9.7),(.93,.34,1.82),'gun',.12)
        q.block('Chalk case',(1.58,-.43,7.15),(2.49,2.61,10.01),'bone',.41)
        q.block('Chalk case | clip',(1.58,-1.8,8.21),(1.17,.38,3.57),'brass',.1)
    else:
        q.block('Square-shaft tool',(0,-1.57,7.27),(2.27,2.18,12.8),'nickel',.32)
        q.block('Grip',(0,-2.11,6.21),(2.91,2.36,7.21),'red',.31)
        q.block('Grip | sheath',(0,-3.17,4.6),(4.06,1.53,5.94),'red',.36)
        q.block('Grip | insert',(0,-4.01,4.64),(1.41,.29,4.74),'coal',.14)
        q.block('Grip | insert',(0,-3.31,8.54),(1.44,.33,1.48),'gun',.11)
        q.block('Tool end',(0,-1.51,12.28),(1.57,2.91,2.35),'black',.19)
    side = Local(s,(19.01,1.56,79.77),(.045,-.075,1.53))
    side.block('Utility pouch | gusset',(0,.76,0),(9.76,3.77,15.88),'gun',.59)
    side.block('Utility pouch | front',(0,-.67,0),(8.95,2.28,14.8),'slate',.48)
    side.block('Utility pouch | flap',(0,-1.59,5.56),(9.46,1.47,6),'steel',.37)
    side.block('Utility pouch | tape',(0,-2.02,-.74),(2.57,.72,9.17),'web',.15)
    side.block('Utility pouch | tab',(0,-2.4,1.44),(2,.5,3.01),'brass',.16)
    side.pin('Retaining stud',(0,-2.71,1.52),.56,.2,'gun')
    for j in (-1,1):
        side.line('Pouch | trim',[(j*3.78,-1.78,z) for z in (-6.15,3.6)],.093,'gun')
    rear = Local(s,(17.48,6.03,80.08),(.07,-.071,2.12))
    if s<0:
        rear.pin('Socket torch | barrel',(0,-1,1.5),1.98,21.7,'rubber',(0,0,1),.25)
        rear.pin('Socket torch | cap',(0,-1,9.27),2.19,6.81,'red',(0,0,1),.34)
        rear.pin('Socket torch | switch',(0,-1,12.79),1.31,.45,'coal',(0,0,1))
        for z,m in ((-6,'gun'),(-3,'web'),(3.27,'red'),(5.6,'red'),(10.49,'red')):
            rear.pin('Socket torch | ring',(0,-1,z),2.24,.68,m,(0,0,1),.1)
        rear.block('Socket torch | clip',(0,-3,8.16),(1.56,.79,4.42),'ochre',.22)
    else:
        rear.block('Cover | socket',(0,-.16,.1),(5.33,3.85,14.6),'gun',.42)
        rear.block('Cover | flap',(0,-1.76,4.61),(5.64,1.82,5.23),'slate',.36)
        rear.block('Cover | tab',(0,-2.24,1.45),(1.8,.66,4.93),'leather',.18)
        rear.pin('Cover | stud',(0,-2.61,1.19),.51,.16,'brass')
    # Hanging mount sits inside both the holster and the waist belt.
    d = Local(s,(12.44,-8.12,96),(-.23,-.174,.57))
    d.block('Suspension | drop strap',(0,0,0),(3.41,1.74,17.52),'web',.21)
    d.block('Suspension | strap end',(0,-.75,-2.65),(2.88,.54,5.56),'leather',.16)
    d.clasp(0,-1.01,1.12,3.58,2.75,'brass')


def knee(s):
    def calc(t,h,r):
        return leg(s,t,58.6+h+.47*sin(t),.54+r)
    band('Knee | upper strap',calc,-2.12,2.12,.83,'leather')
    def lower(t,h,r):
        return leg(s,t,50.65+h+.58*cos(t),.54+r)
    band('Knee | lower strap',lower,-1.55,1.55,.91,'web')
    q = Local(s,(12,-9.25,55.04),(.175,-.034,.086))
    q.plate('Knee | padded backing',[(-6,5),(-4.7,8.37),(4.7,8.37),(6,5),(5.79,-4.37),
            (3.89,-8.29),(-3.89,-8.29),(-5.79,-4.37)],3.19,-1.16,'gun',.56)
    q.plate('Knee | top apron',[(-3.72,9), (3.72,9),(4.47,4.7),(-4.47,4.7)],
            .21,-2.09,'bone',.22)
    q.plate('Knee | lower apron',[(-4,-4),(4,-4),(3.51,-8.7),(-3.51,-8.7)],
            .54,-2.25,'stone',.24)
    outline = [(-5.73,3.55),(-4.68,6.42),(4.68,6.42),(5.73,3.55),
               (5.28,-3.28),(3.73,-6.44),(-3.73,-6.44),(-5.28,-3.28)]
    q.plate('Knee | side flanges',outline,1.57,-2.64,'stone',.39,.073)
    q.plate('Knee | impact shield',[(-4.56,2.33),(-3.52,4.75),(3.52,4.75),(4.56,2.33),
            (4.3,-2.13),(3.56,-3.98),(-3.56,-3.98),(-4.3,-2.13)],-2.19,-3.75,'bone',.44,.14)
    for j in (-1,1):
        q.pin('Knee | upper washer',(j*2.78,-2.71,5.38),.48,.2,'leather')
        q.pin('Knee | upper rivet',(j*2.78,-2.89,5.38),.27,.17,'nickel')
        q.pin('Knee | lower rivet',(j*3.18,-2.7,-4.65),.286,.15,'leather')
        q.block('Knee | relief notch',(j*4.71,-2.52,-1.25),(.44,.45,1.62),'leather',.15)
    q.block('Knee | edge rail',(0,-2.66,-5.15),(4.3,.51,.46),'stone',.144)
    tab = Local(s,(19.26,-.81,58.91),(.13,.014,1.45))
    tab.block('Knee | strap tab',(0,-.12,0),(6.21,1,4.04),'web',.32)
    tab.clasp(0,-.77,0,3.33,3.93,'nickel')
    box_ = Local(s,(20.02,2.17,50.73),(.057,.04,1.68))
    box_.block('Calf | accessory case',(0,.31,0),(7.83,3.27,8.88),'gun',.45)
    box_.block('Calf | lid',(0,-.99,1.92),(8.03,1.49,4.87),'slate',.33)
    box_.block('Calf | latch',(-1.85,-1.79,.37),(1.65,.8,2.66),'gold',.16)
    box_.block('Calf | tape',(1.46,-1.61,0),(1.7,.62,6.34),'web',.17)
    box_.pin('Calf | stud',(1.46,-2,.23),.43,.34,'brass')


def boot(s):
    f = Local(s,(12.52,3.68,0),(0,0,radians(5.6)))
    # Outsole with a narrower waist between heel and forefoot.
    shape = [(-4.89,-21.39),(4.04,-21.39),(6.1,-20.65),(7.4,-18.47),
             (7.71,-12),(7.51,-8.54),(6.92,-2.27),(7.11,2.18),(7.18,7.38),
             (6.28,9.64),(4.42,10.61),(-4.59,10.61),(-6.49,9.58),(-7.19,7.58),
             (-7,1.23),(-6.7,-1.58),(-7.8,-8.76),(-7.94,-16.1),(-7.6,-19.21),
             (-6.72,-20.49)]
    def sole(scale,z):
        return [f((x*scale,(y+5)*scale-5,z)) for x,y in shape]
    loft('Boot | outsole',[sole(1,2.21),sole(1,4.12),sole(.974,4.49)],'rubber',bevel=.22)
    loft('Boot | welt',[sole(.971,4.39),sole(.962,5.14)],'leather',bevel=.12)
    loft('Boot | rand',[sole(.958,5.01),sole(.958,6.21),sole(.93,6.47)],'coal',bevel=.18)
    # Raised arch with separate front and rear blocks and staggered traction lugs.
    f.block('Boot | forefoot tread',(0,-12.58,1.89),(13.03,15.35,2.07),'black',.56)
    f.block('Boot | heel tread',(0,4.76,1.76),(11.72,9.72,2.25),'black',.49)
    for j in (-1,1):
        for y,w,depth in [(-19.75,6.03,2.67),(-16.37,7.62,2.36),(-13.07,7.69,2.51),
                          (-9.83,7.61,2.54),(-6.48,7.34,2.83),(1.58,6.94,2.91),
                          (5.13,7.08,2.8),(8.74,6.21,3.12)]:
            f.block('Boot | tread lug',(j*(w-2.24),y,1.31),(4.5,depth,2.62),'rubber',.19,
                    (0,0,j*(.19 if y<0 else -.13)))
    for y in (-19.74,-14.56,-9.74,-5.74,2.1,7.97):
        f.block('Boot | tread spine',(0,y,1.26),(3.17,3.36,2.52),'black',.22)
    # Boot upper. Horizontal contours roll over the toe and recede to the ankle.
    # (z, front, rear, half width, exponent of the superellipse)
    last = [
        (4.71,-20.42,9.8,7.15,.58), (5.96,-20.36,9.61,7.22,.59),
        (7.22,-20.05,9.52,7.11,.61), (8.96,-19.48,9.26,6.93,.65),
        (9.81,-18.74,9.08,6.5,.68), (10.66,-16.38,8.91,6.22,.69),
        (11.37,-12.32,8.42,6.22,.71), (12.42,-10.04,8.2,6.17,.75),
        (14.35,-7.48,7.68,5.96,.84), (16.72,-6.13,7.13,5.96,.88),
        (19.26,-6.35,7.18,5.89,.87), (22.63,-6.62,7.34,5.87,.86),
        (25.36,-6.83,7.55,6.04,.82), (27.43,-6.86,7.58,6.28,.83),
        (29.28,-6.76,7.64,6.41,.81), (29.62,-6.58,7.44,6.14,.82)]
    rings = []
    for z,front,back,w,p in last:
        points = oval(0,(front+back)/2,z,w,(back-front)/2,n=48,p=p)
        rings.append([f((x*(1-.068*gauss(y/5)),y,z)) for x,y,z in points])
    loft('Boot | leather upper',rings,'coal',sub=1)
    # Toe reinforcement. The cap is swept through custom arch sections.
    def vamp(section):
        y,w,h,z = section
        pts = [(w*cos(t),y,z+h*sin(t)**.61) for t in [i*pi/24 for i in range(25)]]
        return [f((x,y,z)) for x,y,z in pts]
    cap = [(-20.92,4.52,2.92,5.94),(-20.64,5.43,3.54,5.84),
           (-19.49,6.47,4.16,5.68),(-17.9,7.03,4.71,5.66),
           (-15.28,7.14,5.26,5.68),(-13.54,7.15,5.74,5.69)]
    loft('Boot | toe cap',[vamp(row) for row in cap],'gun',bevel=.24)
    loft('Boot | toe stripe',[vamp(row) for row in
            [(-15.76,7.28,5.84,5.58),(-12.26,7.26,6.43,5.55)]],'gold',bevel=.22)
    loft('Boot | toe binding',[vamp(row) for row in
            [(-12.71,7.3,6.58,5.69),(-11.78,7.15,6.64,5.73)]],'web',bevel=.13)
    f.block('Boot | scuff plate',(0,-20.61,7.43),(9.91,1.69,3.91),'coal',.5,(.12,0,0))
    f.block('Boot | front reflector',(0,-20.58,9.33),(6.62,1.66,1.34),'stone',.29,(-.28,0,0))
    # A separate tongue follows the vamp. The padded edge stands proud of each eyelet.
    throat = [(-12.02,11.55,3.66),(-10.44,12.77,3.69),(-8.26,14.21,3.77),
              (-6.93,16.89,3.67),(-6.97,19.35,3.71),(-7.1,23.34,3.85),(-7.29,26.68,3.89)]
    tongue = [[f((x*w,y+.93*x*x,z-.35*x*x)) for x in (-1,-.73,-.39,0,.39,.73,1)][::s]
              for y,z,w in throat]
    skin('Boot | tongue',tongue,'web',1.45,.17)
    for i in (0,1,2,3,4):
        y,z,w = throat[i]
        ny,nz,nw = throat[i+1]
        tilt = (-.7,-.6,-.51,-.15,0)[i]
        f.block('Boot | lace keeper',(0,(y+ny)*.5-.11,(z+nz)*.5+.22),
                (3.82,1.26,1.18),'gold',.19,(tilt,0,0))
    for j in (-1,1):
        f.line('Boot | eyestay',[(j*w,y+.88,z-.36) for y,z,w in throat],.69,'rubber')
        f.line('Boot | eyestay piping',[(j*(w+.41),y+.47,z-.14) for y,z,w in throat],.127,'leather')
    for i,(y,z,w) in enumerate(throat[1:4]):
        for j in (-1,1):
            axis = (j*.48,-.6,.63) if i<2 else (j*.61,-.8,.27)
            f.pin('Boot | eyelet',(w*j,y+.45,z-.02),.67,.54,'brass',axis,.105)
            f.pin('Boot | grommet',(w*j,y+.25,z+.13),.4,.56,'black',axis,.07)
        f.line('Boot | lace',[(-w,y-.12,z+.24),(-w*.74,y-.4,z+.59),(0,y-.74,z+.7),
                              (w*.74,y-.4,z+.59),(w,y-.12,z+.24)],.48,'rubber')
    # Sculpted rear counter including wrap-around edge and a back pull.
    def heel(t,k):
        return ((7.42-.86*k)*sin(t),1.01+(9.77-.71*k)*cos(t),5.75+k*(7.84-3.23*sin(t)**2))
    skin('Boot | counter',[[f(heel(j*.097,i/4)) for j in range(-17,18)][::-s]
                           for i in range(5)],'web',1.13,.25)
    f.line('Boot | counter piping',[heel(j*.097,1) for j in range(-17,18)],.29,'gun')
    f.block('Boot | loop',(0,7.89,15.18),(3.65,2.01,6.03),'rubber',.52,(.28,0,0))
    f.block('Boot | loop tab',(0,8.33,17.01),(2.94,.72,.61),'gold',.14,(.28,0,0))
    f.block('Boot | heel reflector',(0,10.21,5.71),(8.59,1.18,2.01),'gold',.24)
    for j in (-1,1):
        f.block('Boot | rubber welt insert',(j*7.07,-6.08,5.52),(1.08,6.41,1.64),'stone',.22,
                (0,0,j*.088))
        f.block('Boot | heel brace',(j*6.1,-2.28,12.31),(1.36,9.15,2.17),'stone',.35,(-.49,0,0))
        f.pin('Boot | pivot washer',(j*6.44,.98,10.55),1.64,1.21,'stone',(j,0,0),.16)
        f.pin('Boot | pivot',(j*7.09,.98,10.55),.66,.29,'gun',(j,0,0))
        f.pin('Boot | pivot pin',(j*7.26,.98,10.55),.32,.12,'nickel',(j,0,0))
        f.pin('Boot | ratchet',(j*5.86,-5.84,14.35),1.46,2.38,'gold',(j,0,0),.18)
        f.pin('Boot | ratchet pin',(j*7.01,-5.84,14.35),.66,.35,'gun',(j,0,0),.12)
    def strap(t,z,r):
        return f(((6.45+r)*sin(t),.13-(7.68+r)*cos(t),z))
    band('Boot | gaiter band',strap,19.36,22.81,1.56,'rubber')
    for h in (19.74,22.44):
        tube('Boot | gaiter seam',[strap(i*T/48,h,0) for i in range(48)],.074,'web',cyclic=True,n=6)
    f.block('Boot | lock',(0,-7.44,21.05),(8.08,1.63,3.5),'gun',.51)
    f.block('Boot | lock tab',(0,-8.28,21),(4.11,.63,1.31),'gold',.2)
    for j in (-1,1):
        f.block('Boot | keeper',(j*4.25,-5.89,21.07),(1.54,1.6,3.81),'steel',.27,(0,0,j*.6))
        f.pin('Boot | band stud',(j*6.25,-1.83,21.06),.52,.53,'brass',(j,0,0))
    def collar(t,z,r):
        return f(((6.76+r)*sin(t),.21-(7.92+r)*cos(t),z))
    band('Boot | cuff trim',collar,24.56,25.21,1.11,'rubber')
    band('Boot | high visibility cuff',collar,25.05,28.06,1.08,'gold',edge=.16)
    f.block('Boot | cuff tab',(0,-7.44,26.92),(7.86,2.21,3.7),'gun',.49)
    f.block('Boot | cuff guard',(0,-8.62,27.64),(6.62,1.5,2.79),'bone',.32)


def build():
    group('15 Trousers')
    trousers()
    for s in (-1,1):
        tailor(s)
    group('16 Tool carriers')
    for s in (-1,1):
        tools(s)
    group('17 Knee pads')
    for s in (-1,1):
        knee(s)
    for s,side in ((-1,'18 Boot R'),(1,'19 Boot L')):
        group(side)
        boot(s)
