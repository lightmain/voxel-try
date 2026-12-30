"""Wind-swept copper crop for the cel portrait. All heights point down."""
import numpy as np

from geom import grid_faces, mat, mesh


def _path(keys):
    """Interpolate each lock's spine, width and depth together."""
    k = np.asarray(keys, dtype=float)
    a = np.concatenate(([2*k[0]-k[1]], k, [2*k[-1]-k[-2]]))
    t = np.linspace(0, 1, 9, endpoint=False)[:, None]
    sections = [q+.5*t*((r-p)+t*(2*p-5*q+4*r-s+t*(3*(q-r)+s-p)))
                for p,q,r,s in zip(a, a[1:], a[2:], a[3:])]
    return np.vstack((*sections, k[-1]))


def _normal(x):
    return x/np.maximum(.0001,np.linalg.norm(x,axis=-1,keepdims=True))


def _solid(name, points, material):
    m,n,_ = points.shape
    return mesh(name, points.reshape(-1,3), grid_faces(m,n,True,True), material)


def _base(color):
    # An uninterrupted dark cap behind the drawn locks. Cut back both sides
    # for the ear and fold the lower edge inside the skull.
    a = np.linspace(-np.pi,np.pi,120,endpoint=False)
    end = np.radians(np.interp(abs(np.degrees(a)),
                   [0,22,44,65,80,92,106,117,137,180],
                   [68,69,79,96,92,95,112,126,139,146]))
    t = np.linspace(.01,1,52)[:,None]*end
    r = np.sin(t)
    q = np.cos(a)
    d = 4-87*r*np.sign(q)*np.abs(q)**.86
    x = 75*r*np.sign(a)*np.abs(np.sin(a))**.88
    h = 350-94*np.cos(t)
    rings = np.stack([x,d,h],axis=-1)
    center = np.array([0, 2, 354])
    returns = [center+(rings[-1]-center)*k for k in (.95,.72,.5,.24,.02)]
    _solid('Lock | Undercut',np.vstack((rings,returns)),color)


def _lock(name, keys, color, shades, *, shine=False, ink=0, plane=None):
    # Use a lens-shaped section. A lock has a broad face, a lightly bowed
    # back and a fine edge; its tip narrows in the plane of the motion.
    rows = _path(keys)
    center = rows[:,:3]
    tangent = _normal(np.gradient(center,axis=0))
    normal = center-[0,6,350]
    normal[:,2] = np.minimum(0,normal[:,2])
    if plane is not None:
        normal[:] = plane
    side = _normal(np.cross(tangent,normal))
    out = _normal(np.cross(side,tangent))
    width = side*np.maximum(rows[:,3:4],.095)
    depth = out*np.maximum(rows[:,4:5],.07)
    phase = np.arange(32)*np.pi/16
    u = np.sin(phase)
    v = np.cos(phase)*(1-.36*u*u)
    verts = center[:,None]+width[:,None]*u[None,:,None]+depth[:,None]*v[None,:,None]
    _solid('Lock | '+name,verts,shades[color])

    def accent(index, offsets, radius, material):
        # Surface position and outside normal of the front of the lock.
        p = np.clip(offsets,-.93,.93)[:,None]
        arc = np.sqrt(1-p*p)*(1-.36*p*p)
        surface = center[index]+width[index]*p+depth[index]*arc
        n = out[index]
        path = surface+n*.12
        cross = _normal(np.cross(n,np.gradient(path,axis=0)))
        angles = np.arange(8)*np.pi/4
        shoulders = np.maximum(.026,radius)[:,None,None]*np.cos(angles)[None,:,None]
        strokes = (path[:,None]+cross[:,None]*shoulders+
                   n[:,None]*np.sin(angles)[None,:,None]*.12)
        _solid('Detail | '+name,strokes,material)

    if ink:
        idx = np.arange(len(rows)//4,int(.94*len(rows)))
        t = np.linspace(0,1,len(idx))
        accent(idx,ink*(.56+.25*np.cos(np.pi*t)),.43*np.sin(np.pi*t),shades[6])
    if shine:
        # Broken wedges of warm light trace the crown. Offset the cut
        # along the spine for each side of a diagonally swept lock.
        height = 305+abs(center[:,0])*.13
        k = np.argmin(abs(center[:,2]-height))
        dz = np.gradient(center[:,2])[k]
        skew = -.74*width[k,2]/max(1,dz)
        strokes = [(-.71,-.38,2.45,.14),(-.32,.12,3.8,0),(.21,.47,2.35,-.23),(.59,.74,1.2,.38)]
        if name=='Feather':
            # Fade out towards the unlit back, breaking the bright band
            # into unequal slivers instead of outlining every sector.
            if center[k,1]>55:
                strokes = [(-.30,.28,1.4,0),(.38,.58,.8,-.2)] if ink>0 else []
            else:
                strokes = [(-.43,.36,2,0)]
        elif name=='Around ear':
            strokes = [(-.5,-.24,1.35,0),(-.18,.31,2.1,0)]
        elif name=='Main sweep':
            strokes = [(-.84,-.51,1.55,.2),(-.43,-.15,3.1,.2),(-.09,.38,4.4,0),(.45,.72,2.2,0)]
        for lo, hi, scale, bias in strokes:
            t = np.linspace(0,1,31)
            p = lo+t*(hi-lo)
            rake = .54*(t-.5) if name!='Feather' else 0
            loc = np.clip(k+skew*p+bias+rake,.05,len(rows)-1.05)
            f = loc.astype(int)
            ratio = (loc-f)[:,None]
            def interpolate(a):
                return a[f]+ratio*(a[f+1]-a[f])
            arc = np.sqrt(1-p*p)*(1-.36*p*p)
            n = _normal(interpolate(out))
            path = (interpolate(center)+interpolate(width)*p[:,None]+
                    interpolate(depth)*arc[:,None]+n*.17)
            cross = _normal(np.cross(n,np.gradient(path,axis=0)))
            a = np.arange(10)*np.pi/5
            shape = np.interp(t,[0,.23,.44,.59,.82,1],[.02,.71,.54,1,.55,.02])
            shape *= scale
            strip = (path[:,None]+cross[:,None]*shape[:,None,None]*np.cos(a)[None,:,None]+
                     n[:,None]*.13*np.sin(a)[None,:,None])
            _solid('Detail | Crown glint',strip,shades[5 if name=='Feather' else 7])


def _nape(draw):
    for i, angle in enumerate([109,132,154,178,201,225,250]):
        def p(turn, r, h, w, t):
            a = np.radians(angle+turn)
            return (r*np.sin(a), 5-1.14*r*np.cos(a), h, w, t)
        s = 1 if i<3 else -1
        end = [422,434,428,438,433,427,424][i]
        draw('Nape',1+i%2,[
            p(0,46,309,10,5),p(-4,68,350,23,9),p(-4,68,388,21,7),
            p(-3,60,end-18,12,4),p(7*s,48,end,.1,.08)])
        tip = [403,396,408,402,392,405,399][i]
        draw('Feather',3+i%2,[
            (12,0,263,5,4),p(-13,35,264,16,7),p(-8,65,292,21,9),
            p(1,77,329,23,7),p(5,80,360,18,6),p(7,76,tip-12,10,4),
            p(18,86,tip,.1,.1)],shine=True,ink=s)
        draw('Splayed end',2+i%2,[
            p(-14,64,340,8,3),p(-9,75,370,13,5),p(-6,75,393,10,3),
            p(1,80,tip+13,4,1.7),p(11,92,tip+17,.1,.1)])
    for s in [-1,1]:
        draw('Kicked bob',3,[
            (45*s,32,290,9,6),(65*s,43,320,19,8),(76*s,39,357,18,7),
            (71*s,37,386,13,6),(78*s,33,401,7,3),(95*s,23,407,.1,.1)],ink=s)
        draw('Nape wing',2,[
            (57*s,32,345,11,4),(65*s,27,388,18,6),
            (62*s,24,411,10,5),(71*s,11,427,.1,.1)])


def _temples(draw):
    for s in (-1,1):
        draw('Around ear',3,[
            (16,3,261,7,4),(46*s,2,276,20,8),(70*s,9,305,22,8),
            (79*s,12,336,20,7),(82*s,12,357,10,5),(89*s,24,369,.1,.1)],
            shine=True,ink=-s)
        draw('Wing',4,[
            (24*s,-17,270,14,6),(54*s,-23,286,20,10),
            (73*s,-17,316,18,7),(79*s,-15,338,12,5),(94*s,-3,354,.1,.1)],
            shine=True)
        draw('Tuck',1,[
            (49*s,-42,300,11,4),(62*s,-43,348,19,6),(63*s,-29,383,12,5),
            (55*s,-22,411,.1,.1)])
        draw('Sideburn',3,[
            (46*s,-53,306,9,4),(59*s,-57,333,14,5),(62*s,-52,367,12,4),
            (56*s,-47,398,6,2),(58*s,-38,410 if s>0 else 420,.1,.1)],ink=s)
        draw('Cheek wisp',4,[
            (54*s,-58,326,5,2),(55*s,-59,357,4,2),(55*s,-53,385,3,1.3),
            (49*s,-51,401,.1,.1)])


def _front(draw):
    draw('Right part',4,[
        (12,4,260,7,3),(30,-36,269,19,8),(48,-61,298,22,9),
        (62,-63,331,16,6),(73,-52,355,8,4),(86,-41,363,.1,.1)],
        shine=True,ink=1)
    draw('Brow curl',4,[
        (21,-39,274,6,3),(30,-67,295,13,6),(39,-77,319,11,5),
        (45,-73,338,5,2),(55,-68,348,.1,.1)],ink=-1)
    draw('Peek',3,[
        (22,-43,278,3,2),(21,-72,304,9,4),(20,-80,326,5,2),
        (24,-79,342,.1,.1)])
    draw('Shadow fringe',2,[
        (15,-32,275,10,5),(-1,-69,304,23,10),(-26,-74,330,19,6),
        (-51,-60,352,12,5),(-70,-44,368,.1,.1)])
    draw('Split bang',4,[
        (18,-15,267,7,5),(18,-56,281,17,9),(10,-82,307,17,7),
        (-2,-86,330,12,5),(-10,-80,348,5,2),(-9,-75,360,.1,.1)],
        shine=True,ink=1)
    draw('Needle',5,[
        (13,-73,300,4,2),(10,-88,324,5,2),(3,-84,346,.1,.1)])
    draw('Banner',3,[
        (16,-5,260,6,4),(-17,-25,264,21,10),(-48,-48,287,25,9),
        (-67,-48,317,23,7),(-76,-42,342,14,5),(-94,-32,353,.1,.1)],
        shine=True,ink=-1)
    draw('Main sweep',4,[
        (18,-6,259,9,5),(6,-43,263,20,9),(-10,-75,283,25,10),
        (-32,-83,309,23,8),(-54,-74,334,15,6),(-73,-60,357,6,3),
        (-85,-46,360,.1,.1)],shine=True,ink=-1)
    draw('Broken point',4,[
        (-7,-76,294,8,3),(-24,-87,321,12,5),(-44,-77,345,6,2),
        (-51,-67,361,.1,.1)],ink=-1)
    draw('Flyaway',5,[
        (-32,-82,305,3,1.3),(-57,-79,326,3,1.3),
        (-80,-62,342,1.6,.85),(-93,-46,343,.1,.08)])
    draw('Temple split',4,[
        (40,-62,303,4,2),(57,-71,324,6,2),(65,-66,349,2.6,1.4),
        (77,-57,363,.1,.1)])
    draw('Flick',4,[
        (18,-20,266,3,2),(4,-18,248,4,2),(-17,-14,240,3.5,1.5),
        (-34,-18,244,2,1),(-42,-25,253,.11,.07)],plane=(0,-1,0))


def build():
    palette = [mat(('Hair | ' if i<7 else 'Gleam | ')+name,color)
               for i, (name,color) in enumerate([
                   ('Root','7C2C2E'),('Wine','902F2D'),('Auburn','AC3928'),
                   ('Copper','C7472D'),('Vermilion','E15C35'),('Amber','EF733E'),
                   ('Ink','782D2B'),('Apricot','FFB370')])]

    def draw(name, color, keys, **opts):
        _lock(name, keys, color, palette, **opts)

    _base(palette[1])
    _nape(draw)
    _temples(draw)
    _front(draw)
