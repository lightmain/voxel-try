"""Curved sclera, iris, lashes and raised lid margins, paired with the facial relief."""
from math import pi
import numpy as np
from geom import mat, oval, mesh, tube, grid_faces, group, rgba
from face import mix, smooth, colorize


def patch(name,x,y,h,s,material,colors=None):
    x,y,h = np.broadcast_arrays(x,y,h)
    facing = grid_faces(*x.shape)
    if s>0:
        facing = [tuple(reversed(f)) for f in facing]
    obj = mesh(name,np.stack((s*x,y,h),-1).reshape(-1,3),facing,material)
    if colors is not None:
        colorize(obj,colors)
    return obj


def build(face):
    group('02 | Eyes and brows')
    anime = face.anime
    cx,rx,h = face.center,face.span,face.line
    cy = h-.88
    iris_w = 8.2 if anime else 6.15
    iris_h = 9.1 if anime else 6.25
    glint = mat('Catchlight','FFFDF8',.18)
    bs = glint.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value = rgba('FFFEFC')
    bs.inputs['Emission Strength'].default_value = 1.2

    def edges(t):
        # Outside canthus is just above the inner corner.
        axis = h+.68-(1.6 if anime else 1.02)*t
        arc = np.maximum(0,1-t*t)
        top = axis-(7.65 if anime else 5.20)*arc**(.57 if anime else .71)*(1-.06*t)
        bottom = axis+(5.8 if anime else 4.0)*arc**.83*(1+.20*t)
        return top,bottom

    def cornea(x,z):
        t = (x-cx)/rx
        top,bottom = edges(t)
        inside = np.clip((z-top)/np.maximum(.001,bottom-top),0,1)
        bulge = (.9+1.65*4*inside*(1-inside))*np.maximum(0,1-t*t)
        return face.depth(x,z)-.29-bulge

    for s in (-1,1):
        t = np.linspace(-.999,.999,97)[None,:]
        x = cx+rx*t
        up,low = edges(t)
        v = np.linspace(0,1,39)[:,None]
        z = up+(low-up)*v
        tint = mix(np.array(rgba('F3ECE5')),'965A5A',.53*abs(t)**3+.48*(1-v)**3)
        tint = mix(tint,'493843',.53*(1-v)**4)
        patch('Sclera',x,cornea(x,z),z,s,face.whites,tint)

        # Clip the pigmented disc between the two lids at every meridian.
        eye_x = cx-.62
        f = np.linspace(-.999,.999,91)[None,:]
        u = eye_x+iris_w*f
        top,btm = edges((u-cx)/rx)
        chord = iris_h*np.sqrt(1-f*f)
        a,b = np.maximum(top,cy-chord),np.minimum(btm,cy+chord)
        z = a+(b-a)*np.linspace(0,1,71)[:,None]
        dy = (z-cy)/iris_h
        dist = np.sqrt(f*f+dy*dy)
        angle = np.arctan2(dy,f)
        light = smooth(-.64,.78,dy)*(.88+.08*np.sin(angle*41)+.04*np.cos(angle*73))
        c = mix(np.array(rgba('3F2335' if anime else '122E40')),
                'C97238' if anime else '459AA2',light)
        c = mix(c,'1B1127' if anime else '102130',smooth(.78,.96,dist))
        c = mix(c,'1F152C' if anime else '0E1823',smooth(.54,.44,dist))
        c = mix(c,'190F24',.56*smooth(.0,-.68,dy))
        c = mix(c,'141015',.64*smooth(.4,.0,(z-top)/(btm-top)))
        c = mix(c,'FFD49B' if anime else '96F7E4',.75*np.exp(-((dy-.57)/.12)**2-((f-.19*s)/.31)**2))
        patch('Iris | radial fibres',u,cornea(u,z)-.115,z,s,face.iris,c)
        for i,(dx,dz,r) in enumerate([(-.34,-.29,.165),(.41,.32,.073)]):
            gx,gz = eye_x+s*dx*iris_w,cy+dz*iris_h
            yy = cornea(np.array(gx),np.array(gz))
            size = r*iris_w
            oval('Corneal reflection',(s*gx,float(yy)-.18,gz),(size,size*.6,size),glint)

        # Tuck the far edge of the lid and brow ribbons back into the head.
        for upper,edge,direction in [(True,up,-1),(False,low,1)]:
            fullness = (1-t*t)**.63
            width = (4.2 if upper else 3.5)*fullness
            z = edge+direction*v*width
            relief = (1-v)**2*(.34+.9*(1-t*t))+.48*np.sin(v*pi)*fullness-.11*v**3
            patch('Upper eyelid' if upper else 'Lower eyelid',x,face.depth(x,z)-relief,
                  z,-s if upper else s,face.shell,face.skin_tone(x,z))
            if upper:
                width = (2.6 if anime else 1.5)*fullness**.63*(1+.55*t)
                z = up+width*(.21-v)
                y = face.depth(x,z)-.54-(1-t*t)*(.99-.31*v)
                patch('Upper lashes',x,y,z,-s,face.lash)
                tail = np.linspace(0,1,26)
                for start,length,amount in ([(.72,8,1.18),(.84,6,.71),(.6,6,.65)] if anime else
                                             [(.55,4.1,.41),(.65,4.3,.43),(.75,4.4,.46),(.84,4.4,.39)]):
                    q = cx+rx*start+length*tail
                    z = edges(start)[0]-.24-3.55*tail**1.55
                    depth = face.depth(q,z)-1.35-tail*2.45
                    tube('Lash flick',np.stack((s*q,depth,z),1),amount*(1-tail)**.69,face.lash)
                crease = up-4.6*fullness-.55
                tube('Fold',np.stack((s*x[0],face.depth(x,crease)[0]-.12,crease[0]),1),
                     .18*fullness[0],face.shadow)
            else:
                y = cornea(x,low)-.075
                tube('Lower margin',np.stack((s*x[0],y[0],low[0]),1),
                     (.32+.13*t[0])*fullness[0],face.rim)
                start = 57 if anime else 66
                tube('Outer lashes',np.stack((s*x[0],y[0]-.20,low[0]),1)[start:],
                     .5*np.sin(np.linspace(0,pi,x.size-start))**.74,face.lash)

        u = np.linspace(0,1,65)[None,:]
        x = (10.8 if anime else 10.) + u*(30 if anime else 32)
        z = (349.1 if anime else 349.8)-4.0*np.sin(pi*u**1.38)+1.6*u
        width = (.85+.4*np.sin(u*pi))*(1-u**2.8)*(3.25 if anime else 3.95)
        width *= .05+.95*smooth(0,.143,u)**.48
        width += .015
        z = z+(v-.5)*width
        y = face.depth(x,z)-.36-.35*np.sin(pi*v)
        patch('Brow | arch',x,y,z,s,face.brow)
