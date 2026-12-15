"""Separate the four training samples in the original reference sheet."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd

root=Path(__file__).resolve().parents[2]
out=root/'build/v3/views'
out.mkdir(parents=True,exist_ok=True)
sheet=np.asarray(Image.open(root/'assets/reference/picture.webp').convert('RGB'))
for name,x1,x2 in [('front',0,382),('left',382,705),('back',705,1058),('high',1058,1536)]:
    rgb=sheet[:,x1:x2]
    # Low contrast grey floor shadows lie outside the garment and shoe edges.
    mask=(rgb.min(2)<211)|(np.ptp(rgb,axis=2)>22)
    mask[854 if name!='high' else 700:] &= rgb[854 if name!='high' else 700:].min(2)<138
    labels,n=nd.label(nd.binary_closing(mask,iterations=2))
    fg=labels==np.argmax(np.bincount(labels.ravel())[1:])+1
    # Fill small highlight holes without closing arm and leg gaps.
    holes,n=nd.label(~fg)
    fg |= np.bincount(holes.ravel())[holes]<1800
    image=Image.fromarray(np.dstack([rgb,fg.astype('uint8')*255]))
    print(name,image.getbbox())
    image.save(out/f'{name}.png')
