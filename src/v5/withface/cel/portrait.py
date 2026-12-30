"""Head volumes for two illustrated characters. X is lateral, D is depth, H increases downwards."""
import numpy as np
from mathutils.bvhtree import BVHTree
from geom import group,mesh,mat,grid_faces,oval,tube,rgba
from face import smooth,curve,mix,colorize


def paint(label,color):
    return mat('Paint | '+label,color)


def flat(label,color):
    return mat('Flat | '+label,color)


def surface(name,x,d,h,m,colors=None,sign=1):
    x,d,h = np.broadcast_arrays(x,d,h)
    f = grid_faces(*x.shape)
    if sign==1:
        f = [r[::-1] for r in f]
    obj = mesh(name,np.stack((x,d,h),-1).reshape(-1,3),f,m)
    if colors is not None:
        colorize(obj,colors)
    return obj


def fringe_shadow(objects,pts):
    # Paint a narrow cast shadow from the actual fringe. The result is fixed to
    # the character so the shapes stay clean at every camera angle.
    vert,polys = [],[]
    for ob in objects:
        if ob.type!='MESH' or ob.name.startswith(('Detail','Ink','Glint')):
            continue
        count = len(vert)
        vert += [ob.matrix_world @ v.co for v in ob.data.vertices]
        polys.extend(tuple(count+j for j in f.vertices) for f in ob.data.polygons)
    if not vert:
        return np.zeros(pts.shape[:2])
    tree = BVHTree.FromPolygons(vert,polys)
    result = np.zeros(pts.shape[:2])
    for i,j in np.argwhere((pts[:,:,1]<-26)&(pts[:,:,2]<395)):
        x,d,h = pts[i,j]
        if tree.ray_cast((x,d-.12,567-h),(-.29,-1,.62),45)[0] is not None:
            result[i,j] = 1
    return result


class Head:
    def __init__(self,blue):
        self.blue = blue
        self.skin = 'FFF1E7' if blue else 'FFE8D9'
        self.red = 'DC8584' if blue else 'D87A6A'
        self.lines = '56283C' if blue else '753942'
        self.profile = [(266,1,0,7),(277,38,-38,43),(300,56,-62,65),
                        (330,64,-73,74),(355,65,-72,75),(376,63,-70,71),
                        (390,60.5,-69.7,63),(400,56,-69,53),(410,49,-68,36),
                        (419,40,-66.5,22),(428,29.5,-65,3),(436,18.5,-63,-16),
                        (441,11,-60,-34),(444,5,-57,-44),(444.8,1,-54,-51)]
        if blue:
            self.profile[-8:] = [(400,55,-69,51),(410,47,-68,34),
                                 (419,37.5,-67.3,19),(428,26.5,-66,0),(436,16,-64,-21),
                                 (442,8.5,-59,-39),(445,4,-55,-49),(445.7,1,-53,-51)]
        self.main = paint('Face',self.skin)
        self.edge = flat('Facial strokes',self.lines)
        self.highlight = flat('Light','FFFCF6')

    def depth(self,x,h):
        r,f,b = curve(h,self.profile)
        t = abs(x)/r
        power = 2.0+.59*np.exp(-((h-366)/47)**2)
        arch = np.maximum(0,1-t**power)**(1/power)
        # A shallow saddle under the brows, round cheeks, compact nose and lips.
        g = lambda a,z,w,d:np.exp(-((abs(x)-a)/w)**2-((h-z)/d)**2)
        disp = 2.15*g(35,389,19,11)-2.4*g(30,373,18,12)+1.2*g(26,350,26,8)
        nose,spread = curve(h,[(356,0,9),(374,1.3,6),(385,3.6,6),(393,7.2,5.8),
                               (397,10.3,5.6),(398.5,9.5,5.5),(402,3,4.8),(406,0,5)])
        disp += nose*np.exp(-(x/spread)**2)*(.94 if not self.blue else 1.)
        disp += 2.15*g(0,416,14,5)+1.35*g(0,421,11,3)-.42*g(0,425,10,3)+1.7*g(0,435,13,6)
        return .5*(f+b)-.5*(b-f)*arch-disp*smooth(1,.78,t)

    def line(self,name,x,h,w,material,offset=.24):
        x,h = np.broadcast_arrays(x,h)
        return tube('Detail | '+name,np.stack((x,self.depth(x,h)-offset,h),1),w,material)

    def build(self,hair):
        group('01 | Head')
        h = np.unique(np.r_[np.linspace(266,312,30),np.linspace(312,388,154),
                           np.linspace(388,427,89),np.linspace(427,self.profile[-1][0],32)])[:,None]
        r,f,b = curve(h,self.profile)
        # Densify the cheeks and forehead where the fringe casts its shadow.
        a = np.linspace(-np.pi,np.pi,416,endpoint=False)[None,:]
        a = a-.48*np.sin(a)
        x = np.sin(a)*r
        d = np.where(np.cos(a)>0,self.depth(x,h),.5*(b+f)-.5*(b-f)*np.cos(a))
        pts = np.stack((x,d,h+0*x),-1)
        ob = mesh('Face | profile',pts.reshape(-1,3),grid_faces(*x.shape,True,True),self.main)
        ca = np.cos(a)
        skin = np.array(rgba(self.skin))
        g = lambda u,z,rx,rz: np.exp(-((abs(x)-u)/rx)**2-((h-z)/rz)**2)
        tone = mix(skin,'FFA3A3' if self.blue else 'FF978E',.58*g(37,395,16,8.5)+.25*g(0,397,9,5))
        tone = mix(tone,'F99692',.21*g(30,368,23,14)+.18*g(47,382,12,27))
        tone = mix(tone,'FFF9DA',.48*g(0,367,10,37))
        # Clean painted shadow shapes, independent of the face's tessellation.
        shade = smooth(1.06,1.085,a+.12*np.cos((h-379)*.102))
        shade = np.maximum(shade,smooth(-1.33,-1.36,a+.064*np.sin((h-397)/7)))
        shade = np.maximum(shade,fringe_shadow(hair,pts)*smooth(394,365,h))
        shade = np.maximum(shade,smooth(442,443,h)*smooth(-48,-40,d))
        tone = mix(tone,'EFA69C' if self.blue else 'ECA08A',shade*.70)
        tone = mix(tone,'EDA28D',.62*g(1.4,400.4,2.7,1.8))
        colorize(ob,tone)
        self.neck()
        self.accents()
        self.mouth()

    def neck(self):
        neck = [(395,30,30,6),(411,26,29,6),(434,22,25,4),(451,23,26,4),
                (465,26,30,4),(483,36,34,5)]
        angles = np.arange(112)*np.pi/56
        h = np.linspace(395,483,95)[:,None]
        rx,ry,d = curve(h,neck)
        x,y = rx*np.sin(angles), d-ry*np.cos(angles)
        neckpoints = np.stack((x,y,h+0*y),-1)
        collar = mesh('Neck | nape',neckpoints.reshape(-1,3),grid_faces(*x.shape,True,True),self.main)
        shade = smooth(448+9*np.cos(angles+.9),446+9*np.cos(angles+.9),h)
        colorize(collar,mix(np.array(rgba(self.skin)),'E99D91' if self.blue else 'E39880',shade))
        flesh = mat('Skin | ears',self.skin)
        for s in (-1,1):
            oval('Ear | shell',(s*61,1,384),(8.5,11.5,16),flesh,rot=(13,0,0))
            oval('Detail | concha',(s*68,0,383),(2.1,7.2,10.8),flat('Ear inside','ECA290'))
            a = np.linspace(-.95,2.83,24)
            path = np.stack((s*(69.3+.42*np.cos(a)),4.35*np.sin(a),383-6.4*np.cos(a)),1)
            tube('Detail | helix',path,1.35*np.sin(np.linspace(.01,3.13,len(a))),flesh)

    def accents(self):
        t = np.linspace(0,1,22)
        taper = np.sin(t*np.pi)**.64
        for s in [-1,1]:
            for i in range(4):
                x = 32+i*3.24
                self.line('Blush',s*(x+2.1*t),395-3.2*t+.4*np.cos(i),taper*.275,
                          flat('Cheek','EF9390' if self.blue else 'E98B7C'))
            self.line('Cheek sparkle',s*(37+3.3*t),390.6-.56*t,.65*taper,self.highlight)
        self.line('Nose stroke',.1+2.2*t,399.2+1.3*t,taper*.44,flat('Nose line','BD7165'),.31)
        self.line('Nose light',-1.6-.32*t,394.6+1.6*t,taper*.61,self.highlight,.3)

    def mouth(self):
        # The corner lines are separated at centre in the quiet expression.
        t = np.linspace(-1,1,83)
        v = np.linspace(0,1,19)[:,None]
        if self.blue:
            for s in [-1,1]:
                q = (t+1)*.5
                x = s*(.9+10.8*q)
                h = 419.1-1.22*q**2-.14*np.sin(q*2*np.pi)
                self.line('Smile',x,h,.48*(.3+.7*np.sin(q*np.pi)**.45),self.edge)
            self.line('Lower lip',t*3.6,422.8-.35*t*t,.44*(1-t*t),flat('Lip tint','F5B3A6'))
        else:
            x = 14*t
            top = 416.8-1.58*t*t+.12*np.sin(t*np.pi)
            gap = 6.55*(1-t*t)**1.28
            h = top+v*gap
            shade = mix(np.array(rgba('853E46')),'F67D77',smooth(.49,.57,v-.45*t*t))
            shade = mix(shade,'FFF6ED',smooth(.272,.232,v+.23*t*t))
            surface('Detail | smile',x,self.depth(x,h)-.29,h,paint('Smile','A95557'),shade)
            self.line('Smile line',x,top,.39*(.57+.43*(1-t*t)),self.edge,.47)
            self.line('Lower lip',x,top+gap,.34*(1-.85*t*t),flat('Lip shade','BF685F'),.47)
        self.line('Lip light',t*2.1-1.4,424.1+.1*t,.34*(1-t*t),self.highlight)
