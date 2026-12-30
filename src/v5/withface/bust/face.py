"""Facial contours and feature surfaces, evaluated in the coordinates of the model sheet."""
import numpy as np
from numpy import exp, sqrt, sin, cos, pi
from geom import mesh, mat, tube, oval, grid_faces, rgba, group


def smooth(a,b,x):
    t = np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def curve(t, knots):
    """Cubic Hermite interpolation, with secants weighted by the shorter interval."""
    k,*values = np.array(knots,dtype=float).T
    j = np.clip(np.searchsorted(k,t)-1,0,len(k)-2)
    d = k[j+1]-k[j]
    u = np.clip((t-k[j])/d,0,1)
    for v in values:
        slopes = np.gradient(v,k)
        yield v[j]+(v[j+1]-v[j])*u*u*(3-2*u)+u*(1-u)*d*((1-u)*slopes[j]-u*slopes[j+1])


def painted(name, base, rough=.54, glow=0):
    m = mat(name,base,rough)
    nt = m.node_tree
    shader = nt.nodes['Principled BSDF']
    color = nt.nodes.new('ShaderNodeVertexColor')
    color.layer_name = 'Pigment'
    color.location = (-390,180)
    nt.links.new(color.outputs['Color'],shader.inputs['Base Color'])
    if glow:
        nt.links.new(color.outputs['Color'],shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value = glow
    return m


def colorize(obj, colors):
    attr = obj.data.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='POINT')
    attr.data.foreach_set('color',np.asarray(colors,dtype='f').ravel())
    obj.data.color_attributes.active_color = attr


def mix(color, tone, f):
    if isinstance(tone,str):
        tone = rgba(tone)
    return color+(np.asarray(tone)-color)*np.clip(f,0,1)[...,None]


def gauss(x,z,cx,cz,rx,rz):
    return exp(-((x-cx)/rx)**2-((z-cz)/rz)**2)


class Portrait:
    def __init__(self, anime):
        self.anime = anime
        self.skin_color = 'FFDBC6' if anime else 'F2BF9F'
        self.center = 24 if anime else 24.7
        self.span = 15.1 if anime else 12.9
        self.line = 366.5 if anime else 366
        self.mouth = 14.5 if anime else 17.8
        self.skin = mat('Complexion',self.skin_color,.57)
        self.lash = mat('Lash line','1C142C' if anime else '311B19',.58)
        self.rim = mat('Waterline','E9AA94' if anime else 'CF8C77',.52)
        self.shadow = mat('Lid crease','C9877C' if anime else 'AB6651',.59)
        self.brow = mat('Brows','2C1F39' if anime else '763F2D',.64)
        self.shell = painted('Face | complexion',self.skin_color,.55,.105 if anime else .038)
        self.whites = painted('Eye | porcelain','FFF8F0',.38,.11)
        self.iris = painted('Eye | iris','945435' if anime else '36707B',.47,.20)
        for m in (self.shell,self.skin):
            bs = m.node_tree.nodes['Principled BSDF']
            bs.inputs['Subsurface Weight'].default_value = .075
            bs.inputs['Subsurface Scale'].default_value = 2.5
            bs.inputs['Specular IOR Level'].default_value = .22
        self.profile = [
            (272,2,0,8),(275,18,-22,32),(290,41,-48,53),(310,52,-64,65),
            (330,56,-71,70),(345,57,-71,71),(357,56,-68.8,70),
            (368,55.6,-67.5,67),(382,55,-68.4,60),(393,52,-68.6,49),
            (402,48.2,-69.4,39),(412,43.4,-69.6,28),(420,38,-69.2,17),
            (428,31,-67.9,3),(436,23,-67.5,-15),(442,16,-64.6,-32),
            (445.5,10,-59.8,-44),(447,1,-53.5,-51)]
        if anime:
            self.profile[-9:] = [(393,52.5,-68.8,48),(402,48.5,-69,39),
                      (412,43,-69,26),(420,37,-68.2,16),(428,30,-67,0),
                      (436,21,-66.8,-18),(442,13,-63.4,-36),
                      (445,7,-58.7,-46),(446,1,-54,-51)]
        self.nose = ([(338,0,9),(353,1.2,7),(368,2.2,6),(381,4.7,5.6),
                      (388,8.1,6.2),(392,10.6,6.4),(395,10.2,6.5),(399,5.1,5.5),
                      (402,1.9,4),(408,0,6)] if anime else
                     [(338,0,10),(353,1.8,8),(366,4.4,7.2),(380,8.9,6.85),
                      (387,12.5,7.2),(392,14.25,7.7),(395,13.5,7.8),
                      (399,7.2,6.3),(402,2.4,4.2),(408,0,5)])

    def lips(self,x,h):
        t = abs(x)/self.mouth
        fullness = np.maximum(0,1-t*t)**.84
        seam = 416.1 - 2.65*t**2 + .35*np.cos(2*pi*t)*fullness
        upper = (3.65+1.0*exp(-((t-.28)/.16)**2))*fullness
        lower = 5.2*fullness
        if self.anime:
            seam = 416.8-1.75*t*t+.22*np.cos(2*pi*t)
            upper *= .64
            lower *= .72
        return h-seam,fullness,upper,lower

    def cheek(self,x,h):
        # Displacements toward the viewer. Lid rims and nose wings join the same skin.
        a = abs(x)
        g = lambda u,v,w,t:gauss(a,h,u,v,w,t)
        lift = 2.3*g(24,349,21,7) - (2.2 if self.anime else 4.1)*g(25,364,19,10)
        lift += 2.65*g(31,382,18,14) + 1.9*g(41,367,10,12)
        lift -= 1.35*g(47,354,8,16)
        height,width = curve(h,self.nose)
        lift += height*exp(-(x/width)**2)
        nose = .55 if self.anime else 1
        lift += nose*(5.0*g(7.1,396,4.4,4.1) - 1.15*g(11.4,398,2.1,3.5)
                      - 1.8*g(5.9,398.5,2.55,1.3) + .9*g(3.1,405,1.8,5))
        lift += 1.5*g(0,412,20,13) + 1.15*g(0,435,13,6) - .85*g(0,425,10,4.5)
        d,t,u,l = self.lips(x,h)
        lift += t*(.60 if self.anime else .85)*(
            3.1*exp(-((d+u*.51)/(2.15*t+1.45))**2)+
            3.3*exp(-((d-l*.48)/(2.2*t+1.18))**2)-2.1*exp(-(d/.92)**2))
        lift -= 1.2*g(self.mouth-1,414.5,3.4,3.4)
        return lift

    def depth(self,x,h):
        radius,front,back = curve(h,self.profile)
        p = 2.08+(.31 if self.anime else .14)*exp(-((h-369)/35)**2)
        arch = np.maximum(0,1-(abs(x)/radius)**p)**(1/p)
        return (front+back)*.5 - (back-front)*.5*arch-self.cheek(x,h)*smooth(.99,.80,abs(x)/radius)

    def skin_tone(self,x,h):
        a = abs(x)
        g = lambda u,v,w,t:gauss(a,h,u,v,w,t)
        base = np.array(rgba(self.skin_color))
        c = mix(base,'F0807A' if self.anime else 'DB7764',(.48 if self.anime else .36)*g(34,386,15,9.8))
        c = mix(c,'B96D61',.23*g(26,364,18,10)+.11*g(32,371,24,13))
        c = mix(c,'E78172',.25*g(0,396,11,8))
        c = mix(c,'FFF6DD',.15*g(0,389,2.5,8)+.14*g(26,381,8,3))
        amount = .31 if self.anime else .86
        c = mix(c,'732C28',amount*g(6,398.7,2.6,1.1))
        d,t,upper,lower = self.lips(x,h)
        c = mix(c,'F1A38D',.25*t*exp(-(d/7)**2))
        c = mix(c,'C7585C',(.58 if self.anime else .83)*smooth(-upper-1.4,-upper+.4,d)*smooth(.8,-.2,d)*smooth(0,.45,t))
        c = mix(c,'F28C83' if self.anime else 'E77670',.86*smooth(lower+1,lower-.55,d)*smooth(-.5,.75,d)*smooth(0,.6,t))
        c = mix(c,'FFD5B9',.38*g(3,419.55,5,.8))
        c = mix(c,'682B2C',exp(-(d/.84)**2)*smooth(0,.3,t))
        return c

    def head(self):
        group('01 | Face and neck')
        # Dense sampling across the lips and eyes. All rings share the same seam at the back.
        h = np.unique(np.r_[np.linspace(272,338,35),np.linspace(338,401,100),
                            np.linspace(401,425,65),np.linspace(425,self.profile[-1][0],36)])[:,None]
        a = np.linspace(-pi,pi,320,endpoint=False)[None,:]
        r,f,b = curve(h,self.profile)
        x = r*sin(a)
        front = self.depth(x,h)
        y = np.where(cos(a)>0,front,(b+f)/2-(b-f)*cos(a)/2)
        z = np.broadcast_to(h,x.shape)
        colors = mix(self.skin_tone(x,h),self.skin_color,smooth(.68,.12,cos(a)))
        obj = mesh('Head | cheek, jaw and profile',np.stack((x,y,z),-1).reshape(-1,3),
                   grid_faces(*x.shape,True,True),self.shell)
        colorize(obj,colors)
        for s in (-1,1):
            self.ear(s)
        levels = [(388,28,27,9),(403,32,30,7),(419,30,31,5),(437,28,31,3),
                  (453,29,32,1),(470,35,35,1),(486,43,38,2)]
        points = [(rx*cos(t),d+ry*sin(t),z) for z,rx,ry,d in levels for t in np.arange(64)*2*pi/64]
        mesh('Neck',points,grid_faces(len(levels),64,True,True),self.skin,sub=2)
        # Thin dark edge of the mouth, nested in the lip groove.
        x = np.linspace(-self.mouth+.35,self.mouth-.35,90)
        d,t,_,_ = self.lips(x,0)
        y = self.depth(x,-d)
        tube('Mouth | separation',np.stack((x,y-.12,-d),1),.34*t**.45,
             mat('Lip line','884348' if self.anime else '76322F',.73))

    def ear(self,s):
        oval('Ear | lobe',(s*56.5,1,376),(7.7,12.5,18.4),self.skin,rot=(10,0,0))
        oval('Ear | concha',(s*63,1.5,375.8),(1.62,7.1,10.6),mat('Ear blush','DC9278'))
        t = np.linspace(-1.04,4.22,36)
        tube('Ear | helix',np.stack((s*(61.+.46*cos(t)),1+8.5*sin(t),375-13.6*cos(t)),1),
             2.1*(.52+.48*sin(np.linspace(0,pi,len(t)))),self.skin)
        t = np.linspace(-.7,2.7,25)
        tube('Ear | antihelix',np.stack((s*(64.3+0*t),.1+4.6*sin(t),376-8.0*cos(t)),1),
             1.4*(.2+.8*sin(np.linspace(0,pi,len(t)))),self.skin)
