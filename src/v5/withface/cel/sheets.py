"""Assemble full-resolution portraits, model sheets and the optional turntable."""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageSequence

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[3] / 'build/v5/cel'
sys.path.insert(0, str(HERE.parent))
from report import palette, row


def sheet(layout, size=None):
    canvas = None
    for y, names in enumerate(layout):
        for x, name in enumerate(names):
            with Image.open(OUT / (name + '.png')) as source:
                image = source.convert('RGB')
            if image.width != image.height:
                raise ValueError(f'{name} is not square: {image.size}')
            if size and image.width != size:
                image = image.resize((size, size), Image.Resampling.LANCZOS)
            if canvas is None:
                width = image.width
                canvas = Image.new('RGB', (len(names)*width, len(layout)*width),
                                   image.getpixel((0, 0)))
            if image.width != width:
                raise ValueError(f'{name} does not match the other images')
            canvas.paste(image, (x*width, y*width))
    return canvas


def pair(frame):
    return sheet([[f'frames/{name}-{frame:03}' for name in ('red', 'blue')]], 560)


def orbit():
    # Sample existing pixel values from the final-sized frames, without introducing
    # additional antialiasing colours. Keep one palette throughout the rotation.
    samples = [pair(i).resize((280, 140), Image.Resampling.NEAREST)
               for i in range(0, 120, 6)]
    pal = palette(row(samples))
    colors = np.array(pal.getpalette()).reshape(-1, 3)
    background = samples[0].getpixel((0, 0))
    colors[np.argmin(np.sum((colors - background)**2, axis=1))] = background
    pal.putpalette(colors.astype('uint8').tobytes())
    # Direct palette lookup keeps broad cel-shaded areas free of moving speckles.
    indexed = [pair(i).quantize(palette=pal, dither=Image.Dither.NONE) for i in range(120)]
    path = OUT / 'orbit.gif'
    indexed[0].save(path, save_all=True, append_images=indexed[1:], duration=50,
                    loop=0, disposal=1, optimize=False)
    with Image.open(path) as gif:
        assert gif.size == (1120, 560) and gif.n_frames == 120
        assert gif.info['loop'] == 0
        assert all(frame.info['duration'] == 50 for frame in ImageSequence.Iterator(gif))
    print('Verified', path, '120 frames, 20 fps, 6 seconds', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--orbit', action='store_true', help='Also encode the 120-frame GIF')
    args = parser.parse_args()
    sheet([['red-front', 'blue-front']]).save(OUT / 'front.png')
    sheet([['red-three', 'blue-left']]).save(OUT / 'three.png')
    views = ('front', 'three', 'profile', 'back')
    sheet([[f'{name}-{view}' for view in views] for name in ('red', 'blue')],
          600).save(OUT / 'views.png')
    if args.orbit:
        orbit()


if __name__ == '__main__':
    main()
