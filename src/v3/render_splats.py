"""Render fitted 3D Gaussians directly at four camera directions, without voxels."""
import json
import numpy as np
from PIL import Image
from experiment import OUT,camera,project,W,H


def render(model,matrix,scale=3):
    w,h=W*scale,H*scale
    p=project(model['center'],matrix)
    xy=(p[:,:2]+.5)*scale-.5
    radius=model['sigma']*scale
    rgb=model['rgb']
    alpha=model['opacity']
    # Front-to-back alpha compositing over a finite, three-sigma footprint.
    buf=np.zeros((h,w,3),np.float32)
    trans=np.ones((h,w),np.float32)
    for i in np.argsort(-p[:,2]):
        x,y=xy[i]
        r=radius[i]
        x0,x1=max(0,int(x-3*r)),min(w,int(x+3*r)+1)
        y0,y1=max(0,int(y-3*r)),min(h,int(y+3*r)+1)
        yy,xx=np.ogrid[y0:y1,x0:x1]
        weight=alpha[i]*np.exp(-((xx-x)**2+(yy-y)**2)/(2*r*r))
        t=trans[y0:y1,x0:x1]
        buf[y0:y1,x0:x1]+=(weight*t)[:,:,None]*rgb[i]
        t*=1-weight
    return buf+trans[:,:,None]*np.array([.95,.94,.93])


if __name__=='__main__':
    model=dict(np.load(OUT/'gaussians.npz'))
    views=json.loads((OUT/'cameras.json').read_text())
    sheet=np.hstack([render(model,camera(v['az'],v['el'])) for v in views])
    Image.fromarray(np.uint8(sheet.clip(0,1)*255)).save(OUT/'native.png')
