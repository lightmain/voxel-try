"""Lay out Blender renders for model-to-model and voxel-to-mesh comparisons."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageSequence
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from report import row, palette, caption

OUT = Path(__file__).resolve().parents[4]/'build/v5/bust'
VERSIONS = ['copper','indigo']


def sheet(files,width):
    result = Image.new('RGB',(len(files[0])*width,len(files)*width),'#E5E9EB')
    for y,items in enumerate(files):
        for x,stem in enumerate(items):
            with Image.open(OUT/(stem+'.png')) as source:
                image = source.convert('RGB').resize((width,width),Image.Resampling.LANCZOS)
            result.paste(image,(x*width,y*width))
    draw = ImageDraw.Draw(result)
    for y in range(width,result.height,width):
        draw.line((0,y,result.width,y),fill='#C8CFD6',width=2)
    for x in range(width,result.width,width):
        draw.line((x,0,x,result.height),fill='#C8CFD6',width=2)
    return result


def orbit():
    n,w = 120,460
    footer = caption(w)
    frames = []
    for i in range(n):
        art = sheet([[f'frames/{v}-{i:03}' for v in VERSIONS]],w)
        im = Image.new('RGB',(2*w,w+footer.height))
        im.paste(art)
        im.paste(footer,(0,w))
        frames.append(im)
    pal = palette(row([im.resize((320,175)) for im in frames[::8]]))
    frames = [f.quantize(palette=pal,dither=Image.Dither.NONE) for f in frames]
    path = OUT/'orbit.gif'
    frames[0].save(path,save_all=True,append_images=frames[1:],loop=0,optimize=False,
                   duration=50,disposal=1)
    with Image.open(path) as gif:
        assert gif.n_frames==n and gif.info['loop']==0
        assert sum(i.info['duration'] for i in ImageSequence.Iterator(gif))==6000
        gif.seek(0)
        gif.convert('RGB').save(OUT/'sample.png')
    print('Checked',path,n,'frames',path.stat().st_size,flush=True)


def main():
    for view in ['front','three','profile']:
        sheet([[v+'-'+view for v in VERSIONS]],960).save(OUT/(view+'.png'))
        sheet([[v+'-'+style+'-'+view for style in ['voxel','face']]
               for v in VERSIONS],600).save(OUT/('compare-'+view+'.png'))
    for v in VERSIONS:
        sheet([[v+'-'+view for view in ['front','three','profile','back']]],815).save(OUT/(v+'.png'))
    sheet([[v+'-face-'+view for view in ['front','three','profile']]
           for v in VERSIONS],660).save(OUT/'faces.png')
    if '--orbit' in sys.argv:
        orbit()


if __name__=='__main__':
    main()
