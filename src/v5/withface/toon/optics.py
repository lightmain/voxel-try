"""Inset whites and irises independently occluded by the eyelid geometry."""
import numpy as np
from anatomy import points, sheet, suffix
from face import curve, smooth, mix
from geom import group, rgba
from gaze import iris_colors
from portrait import flat, paint


def orb(head,s):
    side=suffix(s)
    blue=head.blue
    # The iris has a complete outline even when part of it is under the lid.
    u=np.linspace(-1,1,108)[None,:]
    v=np.linspace(-1,1,108)[:,None]
    a=u*np.sqrt(1-v*v*.5)
    b=v*np.sqrt(1-u*u*.5)
    rx,ry=(10.65,11.35) if blue else (11.4,12.45)
    cx=head.cx-(1.8 if blue else 1.4)
    h0=head.mid-1.22
    shifts={'LookLeft'+side:(-4.6,0),'LookRight'+side:(4.6,0),
            'LookUp'+side:(0,-3.65),'LookDown'+side:(0,3.65)}
    def iris(k):
        dx,dy=shifts.get(k,(0,0))
        x=cx*s+a*rx+dx
        h=h0+b*ry+dy
        return points(x,head.bed(x,h)-.37,h)
    col=iris_colors(blue,a,b)
    sheet('Iris | '+('Amber' if blue else 'Lagoon')+side,iris,shifts,
          paint('Iris','B36039' if blue else '206A95'),col)

    u=np.linspace(-1.065,1.065,74)[None,:]
    x=s*(head.cx+head.rx*u)
    h=head.mid+np.linspace(-14,13,70)[:,None]
    v=(h-head.eye(np.clip(u,-1,1),False,False))
    shade=smooth(5.,4.3,v-.74*u*u)
    c=mix(np.array(rgba('FFFFFE')),'C8C2D8',shade)
    c=mix(c,'F5AFBB',smooth(.73,1.05,abs(u))*.62)
    sheet('Sclera | '+side,lambda _:points(x,head.bed(x,h),h),[],paint('White','FFFCF8'),c,s)


def eye_lines(head,s):
    blue=head.blue
    side=suffix(s)
    blink='Blink'+side
    brow='BrowUp'+side
    black=flat('Lash','1F172C' if blue else '391D2E')
    soft=flat('Soft lash','592C45' if blue else '77363D')
    crease=flat('Crease','D89289' if blue else 'D98777')
    brown=flat('Brows','322038' if blue else '79362D')
    v=np.linspace(0,1,6)[:,None]

    def stripe(name,knots,shut,tone,off=.55,eyebrow=False):
        def fn(k):
            path=shut if k else knots
            x,h,w=curve(np.linspace(0,len(path)-1,48),[(i,*p) for i,p in enumerate(path)])
            z=h+(v-.5)*w
            d=head.depth(x,z)-off
            if not eyebrow:
                d=np.minimum(d,head.rim(x,z)-off)
            return points(s*x,d,z)
        sheet('Detail | '+name+side,fn,[brow if eyebrow else blink],tone,sign=s)

    def arc(t,lower,closed):
        x=head.cx+t*head.rx
        h=head.eye(t,lower,closed)
        return x,h

    def upper(k):
        closed=k==blink
        t=np.sin(np.linspace(-1.555,1.56,112))
        x,h=arc(t,False,closed)
        w=(2.57 if blue else 2.66)+1.55*t+.94*np.exp(-((t-.66)/.31)**2)
        w*=.08+.92*smooth(-1,-.58,t)
        if closed:
            w=1.15+1.41*(1-t*t)+.86*t
        z=h+w*(v-.64)
        d=np.minimum(head.depth(x,z)-.51,head.rim(x,z)-.48)
        return points(s*x,d,z)
    sheet('Detail | Upper lash'+side,upper,[blink],black,sign=s)

    def lower(k):
        closed=k==blink
        t=np.sin(np.linspace(-1.54,1.567,110))
        x,h=arc(t,True,closed)
        w=.26+.76*smooth(-.3,.93,t)+.24*t*t
        z=h+(v-.44)*w
        if closed:
            z-=.41
        return points(s*x,np.minimum(head.rim(x,z)-.29,head.depth(x,z)-.31),z)
    sheet('Detail | Lower lash'+side,lower,[blink],soft,sign=s)

    def fold(k):
        t=np.linspace(-.78,.54,56)
        x,h=arc(t,False,k==blink)
        z=h-4.64+(v-.5)*.83*(np.sin(np.linspace(.01,3.13,len(x)))**.67)
        return points(s*x,np.minimum(head.depth(x,z)-.45,head.rim(x,z)-.24),z)
    sheet('Detail | Lid fold'+side,fold,[blink],crease,sign=s)

    a=head.cx+head.rx
    z=head.mid-head.slope
    stripe('Wing',[(a-4,z-5.7,2.25),(a-1.84,z-4.4,4.33),(a,z-3.98,4.22),
                   (a+2.67,z-5.27,2.43),(a+5.8,z-8,.035)],
                  [(a-4,z+1.92,2.14),(a-1.84,z+1.21,2.48),(a,z+.41,2.06),
                   (a+2.45,z-.38,1.16),(a+5.45,z-2.98,.026)],black,.62)
    stripe('Fork',[(a-.79,z-.82,3.54),(a+1.1,z-1.79,2.5),(a+3.93,z-3.6,.01)],
                  [(a-1,z+.9,1.88),(a+1,z+.61,1.58),(a+3.51,z+.42,.01)],black)
    stripe('Upper flick',[(a-6.,z-6.76,1.81),(a-3.62,z-8.37,1.13),(a-2.03,z-11.2,.01)],
                         [(a-6.,z+2,1.61),(a-3.42,z+.4,1.05),(a-2.25,z-1.98,.01)],black)
    for t in (.73,.865):
        def flick(k):
            x,h=arc(t,True,k)
            return [(x,h-.15,1.21),(x+1.58,h+.34,.79),(x+3.15,h+.68,.02)]
        stripe('Lower flick',flick(False),flick(True),soft)
    shape=([(11.5,356.5,.11),(17,355.2,2.2),(29,350.78,2.78),(39,349.6,1.66),(48,352.5,.05)]
           if blue else [(11.5,354,.08),(17,351.14,2.16),(29,348.55,2.97),
                         (38,349.2,1.6),(46.8,353,.03)])
    stripe('Eyebrow',shape,[(x,h-5.7+.003*(x-27)**2,w) for x,h,w in shape],
           brown,.78,True)


def build(head):
    group('02 | Eyes')
    for s in (-1,1):
        orb(head,s)
        eye_lines(head,s)
