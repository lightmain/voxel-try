"""Quad flow for two original anime portraits. h goes down, d points away from camera."""
import numpy as np
from geom import mesh, group, rgba, grid_faces
from face import curve, colorize, smooth, mix
from portrait import Head, fringe_shadow, paint, flat


def points(x,d,h):
    return np.stack(np.broadcast_arrays(x,d,h),axis=-1)


def targets(ob, variants):
    """Convert global modelling coordinates into local shape-key coordinates."""
    if not variants:
        return ob
    ob.shape_key_add(name='Basis',from_mix=False)
    center=np.array(ob.location)
    for name,p in variants.items():
        data=np.asarray(p,dtype=float).reshape(-1,3)
        assert len(data)==len(ob.data.vertices) and np.isfinite(data).all(),ob.name
        co=data*[1,1,-1]+[0,0,567]-center
        block=ob.shape_key_add(name=name,from_mix=False)
        block.data.foreach_set('co',co.astype('f').ravel())
    return ob


def sheet(name, fn, keys, material, colors=None, sign=1):
    p=fn('')
    f=grid_faces(*p.shape[:2])
    if sign==1:
        f=[r[::-1] for r in f]
    ob=mesh(name,p.reshape(-1,3),f,material)
    if colors is not None:
        colorize(ob,colors)
    return targets(ob,{k:fn(k) for k in keys})


def suffix(side):
    return '.L' if side>0 else '.R'


class Actor(Head):
    def __init__(self,blue):
        super().__init__(blue)
        self.profile[4:8]=[(355,65,-72,75),(376,63,-69.8,71),
                           (390,60.4,-69.9,62),(400,55.5 if blue else 57,-69.9,53)]
        self.profile[-7:]= ([(410,48,-68.4,35),(419,38,-67.1,16),(428,27,-65.3,-4),
                             (436,16.5,-62.7,-24),(441,9.3,-59,-37),(444,4,-54,-45),(444.7,.9,-51,-49)]
                            if blue else
                            [(410,50,-68.6,36),(419,41,-67.2,19),(428,29.5,-65,-1),
                             (436,19,-62.4,-19),(441,10.6,-59,-34),(443.5,5,-55,-44),(444.4,1,-52,-50)])
        self.cx=28.7 if blue else 28.35
        self.rx=18.65 if blue else 18.4
        self.mid=374.7
        self.slope=3.48 if blue else 1.74
        self.lip=11.6 if blue else 12.5

    def depth(self,x,h):
        r,f,b=curve(h,self.profile)
        t=abs(x)/r
        power=2+.55*np.exp(-((h-366)/48)**2)
        arch=np.maximum(0,1-t**power)**(1/power)
        g=lambda a,z,w,k:np.exp(-((abs(x)-a)/w)**2-((h-z)/k)**2)
        # Separate the deep eye sockets from the brow shelf and malar plane.
        disp=2.9*g(33,392,21,10)-4.35*g(30,373,19,13)+1.9*g(26,352,24,8)
        nose,width=curve(h,[(352,0,9),(371,1.4,8),(385,4.3,7.2),(393,8.3,6.4),
                            (397,11.45,5.6),(398,10.6,5.4),(402,2.8,5.6),(406,0,5)])
        disp+=nose*np.exp(-(x/width)**2)*(.97 if self.blue else .91)
        disp+=2.6*g(0,416,13,4.6)+1.9*g(0,421,10,3.2)-.6*g(0,426,10,3)+2.3*g(0,434,13,6)
        return .5*(f+b)-.5*(b-f)*arch-disp*smooth(1,.78,t)

    def eye(self,t,lower,blink):
        q=np.maximum(0,1-t*t)
        h=self.mid-self.slope*t
        a=(9.5 if self.blue else 11.55)*q**.59*(1+.16*t)
        b=(8.1 if self.blue else 9.9)*q**.68*(1+.2*t)
        if blink:
            return h+3.15*q**1.35+np.where(lower,.19,-.19)*np.sqrt(q)
        return h+np.where(lower,b,-a)

    def bed(self,x,h):
        u=abs(x)-self.cx
        return -63.55+.342*u+.016*u*u+.0105*(h-self.mid)**2

    def rim(self,x,h):
        return self.bed(x,h)-1.54

    def lips(self,t,lower,key):
        smile=float(key=='Smile')
        rounded=float(key=='Round')
        opened=float(key=='Open')
        q=np.maximum(0,1-t*t)
        x=t*(self.lip+3.7*smile-4.7*rounded+.7*opened)
        h=417.54+(.06-3.56*smile+.4*rounded)*t*t-.50*smile
        h+=np.where(lower,.22*np.sqrt(q)+8.9*opened*q**1.16+2.65*rounded*q**.82,
                         -.22*np.sqrt(q)-2.15*opened*q**.85-1.55*rounded*q**.72)
        return x,h

    def complexion(self,x,d,h,hair):
        g=lambda u,z,rx,rz: np.exp(-((abs(x)-u)/rx)**2-((h-z)/rz)**2)
        base=np.array(rgba(self.skin))
        c=mix(base,'FF9E9A' if self.blue else 'FF9385',.51*g(37,394,16,8.5)+.23*g(0,397,9,5))
        c=mix(c,'F18D8F',.24*g(29,368,25,14)+.21*g(46,382,13,27))
        c=mix(c,'FFFBD8',.38*g(0,367,10,37))
        # Supersample the fringe shadow on the coarse, deformable cage.
        offsets=np.array([[0,0,0],[-.72,0,-.72],[.72,0,-.72],[-.72,0,.72],[.72,0,.72]])
        shade=fringe_shadow(hair,points(x,d,h)[:,None,:]+offsets).mean(axis=1)*smooth(394,362,h)
        c=mix(c,'EFA99F' if self.blue else 'ECA28E',shade*.65)
        c=mix(c,'EF9896',.35*g(0,418,12,3.2))
        return mix(c,'E29182',.69*g(1.2,400.4,2.75,1.76))

    def build(self,hair):
        group('01 | Head')
        Cage(self).build(hair)
        self.neck()
        self.accents()
        oral(self)


def knots(pairs):
    return np.r_[tuple([np.linspace(a[0],b[0],a[1],endpoint=False) for a,b in zip(pairs,pairs[1:])]+[[pairs[-1][0]]])]


class Cage:
    """Cut three windows from the cranial grid, then bridge each perimeter to
    an aperture with nested rings. The last two rings turn into the socket."""
    def __init__(self,head):
        self.head=head
        self.faces=[]
        self.keys={}
        self.chunks=[]
        self.count=0

    def push(self,p):
        p=p.reshape(-1,3)
        start=self.count
        self.count+=len(p)
        self.chunks.append(p)
        return np.arange(start,self.count)

    def build(self,hair):
        head=self.head
        sr=knots([(.0,6),(.085,22),(.674,10),(.9,0)])
        pos=np.r_[np.arcsin(sr),np.linspace(np.arcsin(.9),np.pi,39)[1:]]
        a=np.r_[-pos[::-1],pos[1:-1]][None,:]
        hs=knots([(266,14),(321,12),(348,6),(354,12),(374,12),(391,6),(397,4),
                  (400,6),(406,8),(418,8),(431,9),(441,5),(head.profile[-1][0],0)])
        h=hs[:,None]
        r,f,b=curve(h,head.profile)
        x=np.sin(a)*r
        d=np.where(np.cos(a)>0,head.depth(x,h),.5*(f+b)-.5*(b-f)*np.cos(a))
        index=self.push(points(x,d,h)).reshape(x.shape)
        windows=[]
        mid=len(pos)-1
        for side in (-1,1,0):
            low,high=(354,391) if side else (406,431)
            y0,y1=np.searchsorted(hs,(low,high))
            l,r=(mid+6,mid+38) if side==1 else (mid-38,mid-6) if side==-1 else (mid-28,mid+28)
            windows.append((l,r,y0,y1,side))
        for i in range(len(hs)-1):
            for j in range(a.size):
                if any(l<=j<r and t<=i<b for l,r,t,b,s in windows):
                    continue
                k=(j+1)%a.size
                self.faces.append((index[i,j],index[i+1,j],index[i+1,k],index[i,k]))
        # Quad caps close the scalp and the underside of the chin.
        for row,flip in [(index[0],False),(index[-1],True)]:
            center=self.push(self.chunks[0][row].mean(axis=0))[0]
            for j in range(0,len(row),2):
                face=(center,row[j],row[j+1],row[(j+2)%len(row)])
                self.faces.append(face[::-1] if flip else face)
        for l,r,t,b,s in windows:
            loop=np.r_[index[t,l:r],index[t:b,r],index[b,r:l:-1],index[b:t:-1,l]]
            # Equal arc steps along each of the four sides, including corners.
            phase=np.concatenate([np.linspace(start,start+np.pi/2,n,endpoint=False)
                                  for start,n in zip(np.arange(4)*np.pi/2-.75*np.pi,
                                                     (r-l,b-t,r-l,b-t))])
            self.bridge(loop,phase,s)
        pts=np.vstack(self.chunks)
        used,ix=np.unique(np.asarray(self.faces),return_inverse=True)
        # Discard all grid vertices inside the three windows.
        obj=mesh('Face | Surface',pts[used],ix.reshape(-1,4).tolist(),head.main)
        colorize(obj,head.complexion(*pts[used].T,hair))
        variants={}
        for key,(indices,coords) in self.keys.items():
            target=pts.copy()
            target[indices]=coords
            variants[key]=target[used]
        targets(obj,variants)
        assert all(len(f.vertices)==4 for f in obj.data.polygons)

    def bridge(self,outer,phase,s):
        head=self.head
        boundary=self.chunks[0][outer]
        co=np.cos(phase)
        below=np.sin(phase)>0
        def aperture(key):
            if s:
                x=s*head.cx+head.rx*co
                h=head.eye(co*s,below,key.startswith('Blink'))
            else:
                x,h=head.lips(co,below,key)
            rings=[]
            for q in (.85,.70,.56,.43,.316,.218,.137,.075,.032,0):
                # Near each corner, let the rings leave the lid/lip radially.
                # Mapping a tiny closed slit straight to a rectangle flips quads.
                w=q*(1-q)**2
                xp=x+(boundary[:,0]-x)*(q-w)+(6 if s else 10)*co*w
                hp=h+(boundary[:,2]-h)*(q-w)+(11 if s else 13)*np.sin(phase)*w
                if key=='Smile':
                    hp-=4.55*co**2*w
                d=head.depth(xp,hp)
                if s:
                    f=smooth(.8,.0,q)
                    d+=(head.rim(xp,hp)-d)*f
                    d-=.58*np.sin(np.pi*q)
                else:
                    d-=.43*np.exp(-((q-.14)/.12)**2)*(1-co**2)
                    d-=.8*(key=='Round')*smooth(.51,0,q)
                rings.append(points(xp,d,hp))
            # A narrow inner edge protects the socket and the lip seam at oblique angles.
            for depth in ((.38,.94) if s else (.48,1.44)):
                p=rings[9].copy()
                p[:,1]+=depth
                rings.append(p)
            return np.array(rings)
        p=aperture('')
        idx=self.push(p).reshape(*p.shape[:2])
        for key in (['Blink'+suffix(s)] if s else ['Open','Smile','Round']):
            self.keys[key]=(idx.ravel(),aperture(key).reshape(-1,3))
        rows=np.vstack([outer,idx])
        for a,b in zip(rows,rows[1:]):
            self.faces.extend(zip(a,b,np.roll(b,-1),np.roll(a,-1)))


MOUTH_KEYS=('Open','Smile','Round')


def oral(head):
    """Model the recessed mouth, teeth, tongue, and the two moving lip edges."""
    u=np.linspace(-.99999,.99999,81)
    v=np.linspace(0,1,11)[:,None]
    def lining(key,kind):
        x,up=head.lips(u,False,key)
        _,down=head.lips(u,True,key)
        gap=down-up
        if kind=='Cavity':
            h=up-1.4+v*(gap+2.8)
            x=x*1.13
            d=head.depth(x,up)+3.35+1.2*(1-u*u)
        elif kind=='Teeth':
            h=up-.35+v*(.24+gap*.245*np.maximum(0,1-1.65*u*u))
            d=head.depth(x,up)+1.6
        elif kind=='Tongue':
            h=down-gap*(.40-.34*u*u)*(1-v)+.25*v
            d=head.depth(x,up)+2.37
        elif kind=='Lower':
            h=down+(.52*v-.12)*(1-u*u)
            d=head.depth(x,down)-.33-.8*(key=='Round')
        else:
            h=up+(.79*v-.43)*(.98-.45*u*u)
            d=head.depth(x,up)-.35-.8*(key=='Round')
        return points(x,d,h)
    for name,tone in [('Cavity','722F42'),('Teeth','FFF9F1'),('Tongue','F78387'),
                      ('Upper',head.lines),('Lower','BE6368' if not head.blue else 'C87580')]:
        sheet('Detail | '+name,lambda key:lining(key,name),MOUTH_KEYS,flat('Mouth '+name,tone))
