"""Sample closed solids in the pixel coordinates of the two model sheets."""
import numpy as np

PITCH = 3.75
ORIGIN = np.array([402., 0., 1395.625])
STEP = np.array([PITCH, PITCH, -PITCH])
COLORS = dict(ivory='F4EEDF', cream='DDD5C4', white='FFFDF3', taupe='B3A995',
              gold='F6BA35', ochre='C78723', lemon='FFDA65', teal='147E7D',
              aqua='42B8AE', pine='145253', leather='67564A', brown='483D37',
              tan='937960', rubber='393639', graphite='484D51', steel='80888B',
              silver='B2B9B9', shine='D6DFDD', skin='F2BC9E', shade='CD8871', orange='FA892F')
UNIFORM = dict(ivory='EFEEEA', cream='D6D5D3', white='FFFEF9', taupe='A6A6A8',
               gold='434C75', ochre='313754', lemon='626C91', teal='384267',
               aqua='536790', pine='232A47', leather='534F4E', brown='353337',
               tan='817A72', rubber='2C2C3D', graphite='3E445B', steel='798294',
               silver='AEB6C4', shine='D5DFE8')


def coords(u, d, h):
    return (np.array([u, d, h])-ORIGIN)/STEP


def rgb(hexcode):
    rgb = np.array(list(bytes.fromhex(hexcode.lstrip('#'))))/255.
    return (*np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4), 1.)


class Volume:
    def __init__(self, anime=False):
        self.anime = anime
        self.palette = COLORS | (UNIFORM if anime else {})
        self.materials = [None]
        self.parts = [None]
        self.start = np.array([-80, -68, 0])
        self.bone = np.zeros((161, 137, 304), 'u1')
        self.mat = np.zeros(self.bone.shape, 'u1')
        self.axes = [ORIGIN[i]+STEP[i]*(np.arange(n)+self.start[i])
                     for i,n in enumerate(self.bone.shape)]

    def use(self, bone):
        if bone not in self.parts:
            self.parts.append(bone)
        self.active = self.parts.index(bone)

    def color(self, name):
        if name not in self.materials:
            assert name.startswith('#') or name in self.palette, name
            self.materials.append(name)
        return self.materials.index(name)

    def fill(self, low, high, color, test=None, under=False, *, paint=False, only=None):
        bounds = (np.array((low, high))-ORIGIN)/STEP - self.start
        a = np.maximum(0, np.ceil(bounds.min(0)-1e-7).astype(int))
        b = np.minimum(self.bone.shape, np.floor(bounds.max(0)+1e-7).astype(int)+1)
        if np.any(a >= b):
            return
        sl = tuple(map(slice, a, b))
        bone, mat = self.bone[sl], self.mat[sl]
        take = (bone == self.active) if paint else ((bone == 0) if under else np.ones_like(bone, bool))
        if test is not None:
            take &= test(*np.ix_(*(axis[s] for axis,s in zip(self.axes,sl))))
        if only is not None:
            names = [only] if isinstance(only,str) else only
            take &= np.isin(mat, [self.color(x) for x in names])
        mat[take] = self.color(color)
        bone[take] = self.active if color else 0

    def paint(self, low, high, color, test=None, only=None):
        self.fill(low, high, color, test, paint=True, only=only)

    def _solid(self, center, radius, color, test, rot, under):
        x,y,z = np.radians(rot)
        a,b,c = np.cos((x,y,z))
        i,j,k = np.sin((x,y,z))
        R = np.array([[b*c, i*j*c-a*k, a*j*c+i*k],
                      [b*k, i*j*k+a*c, a*j*k-i*c], [-j, i*b, a*b]])
        extent = abs(R) @ radius
        def sample(u,d,h):
            U,D,H = u-center[0],d-center[1],h-center[2]
            return test(*(abs(p*U+q*D+t*H) for p,q,t in R.T))
        self.fill(center-extent, center+extent, color, sample, under)

    def box(self, center, size, color, r=0, rot=(0,0,0), under=False):
        half = np.array(size)*.5
        r = min(r, *half)
        def sample(*args):
            return sum(np.maximum(0, x-y+r)**2 for x,y in zip(args,half)) <= r*r+1e-7
        self._solid(center, half, color, sample, rot, under)

    def oval(self, center, radius, color, p=2, rot=(0,0,0), under=False):
        def sample(*args):
            return sum((x/y)**p for x,y in zip(args,radius)) <= 1
        self._solid(center, radius, color, sample, rot, under)

    def tube(self, a, b, radius, color, end=None, under=False):
        if end is None:
            end = radius
        diff = np.subtract(b, a)
        def sample(*args):
            delta = [x-y for x,y in zip(args,a)]
            t = np.clip(sum(x*y for x,y in zip(delta,diff))/max(1e-8,diff@diff),0,1)
            return sum((x-t*y)**2 for x,y in zip(delta,diff)) <= (radius+t*(end-radius))**2
        r = max(radius,end)
        self.fill(np.minimum(a,b)-r, np.maximum(a,b)+r, color, sample, under)

    def loft(self, rings, color, p=2, under=False):
        z,x,y,w,t = np.array(sorted(rings)).T
        def sample(u,d,h):
            cx,cy,rx,ry = (np.interp(h,z,a) for a in (x,y,w,t))
            return (abs(u-cx)/np.maximum(.001,rx))**p+(abs(d-cy)/np.maximum(.001,ry))**p <= 1
        self.fill(((x-w).min(), (y-t).min(), z[0]), ((x+w).max(), (y+t).max(), z[-1]),
                  color, sample, under)

    def export(self):
        i = np.nonzero(self.bone)
        names = self.materials[1:]
        return dict(xyz=(np.stack(i,axis=1)+self.start).astype('i2'),
                    part=self.bone[i]-1, material=self.mat[i]-1,
                    materials=np.array(names), parts=np.array(self.parts[1:]),
                    palette=np.array([rgb(self.palette.get(n,n)) for n in names], 'f'))
