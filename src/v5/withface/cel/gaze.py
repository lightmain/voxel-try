"""Layered curved eyes and calligraphic eyelids. No bitmap textures."""
import numpy as np

from geom import group, rgba
from face import curve, mix, smooth
from portrait import flat, paint, surface


def iris_colors(blue,x,y):
    # The painted iris is cropped by both lids. Local y points downwards.
    if blue:
        ink,top,middle,base,fire,glow = '341F32','482435','AA4530','F39939','FFE071','FFF5C3'
    else:
        ink,top,middle,base,fire,glow = '16203E','242650','185493','16BDD4','70FFE8','D1FFFF'
    r = np.hypot(x,y)
    col = mix(np.array(rgba(top)),middle,smooth(-.47,.13,y))
    col = mix(col,base,smooth(.04,.72,y))
    inner = np.hypot(x*.94,(y+.13)*1.02)
    band = smooth(.66,.58,inner)*smooth(.41,.48,inner)*smooth(.12,.5,y)
    col = mix(col,fire,.66*band)
    angle = np.arctan2(x,y)
    # Fanned brush strokes and the low rim of reflected light.
    fan = .18+.22*np.cos(21*angle+.56)**8+.45*np.cos(11*angle)**14
    col = mix(col,fire,fan*smooth(.19,.65,y)*smooth(.89,.82,r)*smooth(.46,.74,r))
    col = mix(col,glow,.64*smooth(.53,.74,y)*smooth(.89,.78,r))
    pupil = np.hypot(x/.415,(y+.04)/.52)
    col = mix(col,ink,smooth(1.03,.96,pupil))
    col = mix(col,middle,.56*smooth(.58,.27,np.hypot(x/.59,(y-.2)/.52)))
    col = mix(col,top,.42*smooth(-.15,-.29,y+.21*x*x))
    col = mix(col,ink,smooth(.86,.94,r))
    for u,v,w,h,c in [(-.57,.34,.102,.067,glow),(.52,.42,.117,.075,glow),
                       (.38,-.36,.19,.065,'C47B66' if blue else '758CD9'),
                       (-.37,-.31,.236,.167,'FFFFFF'),(-.11,-.48,.058,.047,'FFFFFF'),
                       (.55,.12,.072,.062,'FFFFFF'),(.17,.65,.057,.051,'FFFFFF')]:
        col = mix(col,c,smooth(1.15,.86,np.hypot((x-u)/w,(y-v)/h)))
    return col


def build(head):
    group('02 | Eyes')
    blue = head.blue
    lash = flat('Lash','20172C' if blue else '391D2D')
    auburn = flat('Warm line','5C3346' if blue else '733539')
    brow = flat('Brow','35233C' if blue else '853E34')
    fold = flat('Lid','DB938C' if blue else 'DC8D7C')
    centre = 29 if blue else 28.6
    radius = 18.5 if blue else 18.2
    mid = 375 if blue else 374.6
    slope = 3.65 if blue else 1.95

    def opening(t):
        arc = np.maximum(1e-8,1-t*t)
        centreline = mid-slope*t
        a = (9.7 if blue else 11.7)*arc**(.53 if blue else .59)
        b = (8.15 if blue else 9.9)*arc**.71
        return centreline-a*(1+.17*t),centreline+b*(1+.21*t)

    def bulge(x,h):
        t = (abs(x)-centre)/radius
        top,bottom = opening(t)
        q = np.maximum(0,(h-top)*(bottom-h))
        return head.depth(x,h)-.28-q*(.023 if blue else .021)

    def pen(name,knots,s,material,off=.56):
        # Stroke width and position vary independently along each curve.
        x,h,w = curve(np.linspace(0,len(knots)-1,75),[(i,*p) for i,p in enumerate(knots)])
        z = h+w*np.linspace(-.5,.5,5)[:,None]
        surface('Detail | '+name,s*x,bulge(x,z)-off,z,material,sign=s)

    for s in (-1,1):
        t = np.linspace(-.9999,.9999,132)
        x = s*(centre+radius*t)
        top,bottom = opening(t)
        v = np.linspace(0,1,54)[:,None]
        z = top+v*(bottom-top)
        shade = smooth(.257,.214,v-.055*t**2)
        col = mix(np.array(rgba('FFFEFC')),'C6BCD3',shade)
        col = mix(col,'EDA1A1',.45*smooth(.85,1,abs(t)))
        surface('Sclera | arc',x,bulge(x,z),z,paint('Sclera','FFFCF7'),col,s)

        cx = centre-(1.8 if blue else 1.6)
        cz = mid-(1.05 if blue else 1.32)
        rw,rh = (10.7,11.55) if blue else (11.65,12.95)
        u = np.linspace(-.99999,.99999,143)
        x = s*(cx+rw*u)
        top_i,bottom_i = opening((abs(x)-centre)/radius)
        spans = rh*np.sqrt(1-u*u)
        a = np.maximum(top_i,cz-spans)
        b = np.minimum(bottom_i,cz+spans)
        z = a+(b-a)*np.linspace(0,1,128)[:,None]
        col = iris_colors(blue,u*s,(z-cz)/rh)
        surface('Iris | amber' if blue else 'Iris | lagoon',x,bulge(x,z)-.16,z,
                paint('Iris','AE5F35' if blue else '247EB2'),col,s)

        # Upper lash and wing share a continuous arc with the sclera.
        w = (2.6 if blue else 2.85)+1.6*t+.85*np.exp(-((t-.68)/.27)**2)
        w *= smooth(-1,-.5,t)
        z = top+w*(np.linspace(0,1,11)[:,None]-.67)
        x = s*(centre+radius*t)
        surface('Detail | upper lashes',x,bulge(x,z)-.51,z,lash,sign=s)
        a = centre+radius
        z = mid-slope
        pen('wing',[(a-4,z-5.45,1.7),(a-1.95,z-4.3,4.4),(a,z-3.9,4.3),
                    (a+2.72,z-5.4,2.2),(a+5.15,z-8.1,.015)],s,lash,.59)
        pen('wing tip',[(a-.6,z-.5,3.7),(a+1.1,z-1.8,2.5),(a+3.8,z-3.55,.015)],s,lash)
        pen('fine lash',[(a-6.1,z-6.6,1.8),(a-3.9,z-8.19,1.12),(a-2.5,z-10.85,.01)],s,lash)
        for i,j,weight,ink in [(.26,.9998,1.1,lash),(-.58,.12,.68,auburn)]:
            t = np.linspace(i,j,66)
            x = centre+radius*t
            _,z = opening(t)
            p = np.linspace(0,1,len(x))
            w = weight*(.03+np.sin(np.pi*p*.97)**.56)+(.58*p**3 if i>0 else 0)
            z = z+w*np.linspace(-.4,.6,4)[:,None]
            surface('Detail | lower lash',s*x,bulge(x,z)-.4,z,ink,sign=s)
        t = np.linspace(.74,.88,2)
        _,under = opening(t)
        for k,h in zip(t,under):
            f = centre+radius*k
            pen('tip',[(f,h-.05,1.1),(f+1.4,h+.33,.78),(f+2.93,h+.53,.01)],s,lash)
        t = np.linspace(-.82,.47,52)
        z,_ = opening(t)
        head.line('Lid crease',s*(centre+radius*t),z-4.45,
                  .39*np.sin(np.linspace(.01,3.13,len(t)))**.6,fold)
        shape = ([(11,356,.07),(17,354.7,1.7),(29,350.4,2.5),(39,349.1,1.45),(48,351.9,.02)]
                 if blue else [(11.5,353,.06),(17,350,1.97),(29,347.4,2.7),
                               (38,348.2,1.48),(46.8,352.4,.03)])
        pen('brow',shape,s,brow,.53)
