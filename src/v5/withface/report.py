"""Assemble synchronized previews of the two Blender exports in the utils environment."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageSequence
import numpy as np

OUT = Path(__file__).resolve().parents[3]/'build/v5'
TITLES = ['V5.1-withface','V5.1-withface-anime']
REPORT = OUT/'withface'
INK = '#2E3544'


def row(panels):
    canvas = Image.new('RGB',(sum(p.width for p in panels),panels[0].height))
    left = 0
    for panel in panels:
        canvas.paste(panel,(left,0))
        left += panel.width
    return canvas


def caption(width):
    result = Image.new('RGB',(width*2,42),'#F7F8F9')
    draw = ImageDraw.Draw(result)
    try:
        font = ImageFont.truetype('segoeuib.ttf',16)
    except OSError:
        font = ImageFont.load_default(size=16)
    for i,(title,swatch) in enumerate(zip(TITLES,('#12847F','#464976'))):
        x = int((i+.5)*width-draw.textlength(title,font)/2)
        draw.rectangle((x-16,16,x-6,26),fill=swatch)
        draw.text((x+6,20),title,font=font,fill=INK,anchor='lm')
    return result


def frame(name,f,size,footer):
    number = f'{f:03}' if name=='portrait' else f'{f:02}'
    panels = []
    for title in TITLES:
        with Image.open(OUT/title/'frames'/(name+number+'.png')) as im:
            panels.append(im.convert('RGB').resize(size,Image.Resampling.LANCZOS))
    w,h = size
    im = Image.new('RGB',(2*w,h+footer.height))
    im.paste(row(panels))
    im.paste(footer,(0,h))
    ImageDraw.Draw(im).line((w,0,w,im.height),fill='#D2D6DA')
    return im


def palette(samples):
    # Bin near-identical antialiasing samples. Give rare saturated colours
    # (lips, badges, iris highlights) enough weight next to the neutral floor.
    rgb = np.asarray(samples).reshape(-1,3).astype('i')
    bins = (rgb//8) @ [1024,32,1]
    keys, counts = np.unique(bins,return_counts=True)
    colors = np.stack([np.bincount(bins,weights=c)[keys] for c in rgb.T],axis=1)/counts[:,None]
    weights = counts**.60*(1+np.ptp(colors,axis=1)/95.)
    # Weighted farthest-first seeding followed by Lloyd iterations.
    centers = np.empty((256,3))
    distance = np.full(len(colors),np.inf)
    for center in centers:
        center[:] = colors[np.argmax(distance*weights**.5)]
        distance = np.minimum(distance,np.sum((colors-center)**2,axis=1))
    for _ in range(6):
        dist = np.sum(centers**2,axis=1)-2*(colors @ centers.T)
        near = dist.argmin(1)
        total = np.bincount(near,weights=weights,minlength=256)
        for channel in range(3):
            value = np.bincount(near,weights=weights*colors[:,channel],minlength=256)
            np.divide(value,total,out=centers[:,channel],where=total>0)
    result = Image.new('P',(1,1))
    result.putpalette(np.rint(centers).astype('u1').tobytes())
    return result


def animation(name,n,size):
    footer = caption(size[0])
    pictures = [frame(name,f,size,footer) for f in range(1,n+1)]
    # One palette across the loop prevents colour changes on static materials.
    samples = row([im.resize((280,round(im.height*280/im.width))) for im in pictures[::max(n//16,1)]])
    pal = palette(samples)
    indexed = [pic.quantize(palette=pal,dither=Image.Dither.NONE) for pic in pictures]
    path = REPORT/(name+'.gif')
    times = np.rint(np.arange(n+1)*100/24).astype(int)
    indexed[0].save(path,save_all=True,append_images=indexed[1:],loop=0,optimize=False,
                    duration=(np.diff(times)*10).tolist(),disposal=1)
    with Image.open(path) as im:
        assert im.n_frames==n and im.info['loop']==0
        length = sum(f.info['duration'] for f in ImageSequence.Iterator(im))
        assert length==n*1000//24
        im.seek(0)
        im.convert('RGB').save(REPORT/(name+'-first.png'))
        print(name,im.size,im.n_frames,length,'ms',path.stat().st_size,flush=True)


def main():
    REPORT.mkdir(exist_ok=True)
    for title in TITLES:
        folder = OUT/title
        for output,inputs in [('views',[f'view{i}' for i in range(4)]),
                              ('heads',['right','front','three','side'])]:
            row([Image.open(folder/(name+'.png')).convert('RGB') for name in inputs]).save(folder/(output+'.png'))
    animation('walk',72,(432,716))
    animation('portrait',144,(416,416))
    animation('grid',24,(392,640))


if __name__=='__main__':
    main()
