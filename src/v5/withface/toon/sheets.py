"""Compose the two portrait stills, four-view sheet and optional acting loop."""
import argparse
from io import BytesIO
from pathlib import Path
import sys
from zlib import crc32

import numpy as np
from PIL import GifImagePlugin, Image, ImageSequence

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from report import palette, row

OUT = HERE.parents[3] / 'build/v5/toon'
FRAME_SIZE = (1280, 640)
FRAME_COUNT = 120
FRAME_MS = 50


def read(path, size):
    with Image.open(path) as src:
        if src.size != size:
            raise ValueError(f'{path} has dimensions {src.size}, expected {size}')
        return src.convert('RGB')


def photos():
    views = ('front', 'three', 'profile', 'back')
    panels = {f'{color}-{angle}': read(OUT / f'{color}-{angle}.png', (1200, 1200))
              for color in ('red', 'blue') for angle in (*views, 'left')}
    row([panels['red-front'], panels['blue-front']]).save(OUT / 'front.png')
    row([panels['red-left'], panels['blue-three']]).save(OUT / 'three.png')
    image = Image.new('RGB', (2400, 1200))
    for y, color in enumerate(('red', 'blue')):
        for x, angle in enumerate(views):
            small = panels[f'{color}-{angle}'].resize((600, 600), Image.Resampling.LANCZOS)
            image.paste(small, (600*x, 600*y))
    image.save(OUT / 'views.png')
    for name in ('front', 'three', 'views'):
        with Image.open(OUT / f'{name}.png') as saved:
            assert saved.size == image.size
            saved.verify()


def normals():
    study = Image.new('RGB', (1472, 1472))
    for y, color in enumerate(('red', 'blue')):
        strip = row([read(OUT / f'{color}-{suffix}.png', (736, 736))
                     for suffix in ('natural', 'adjusted')])
        strip.save(OUT / f'{color}-normals.png')
        study.paste(strip, (0, 736*y))
    study.save(OUT / 'normals.png')


def take(number):
    return read(OUT / 'frames' / f'take-{number:03}.png', FRAME_SIZE)


def shared_palette():
    # Draw extra samples from each eye band. Nearest-neighbour sampling keeps
    # small iris colours and catchlights intact instead of averaging them out.
    samples = []
    for number in range(1, FRAME_COUNT+1, 6):
        frame = take(number)
        samples.append(frame.resize((320, 160), Image.Resampling.NEAREST))
        for center in (320, 960):
            eyes = frame.crop((center-160, 160, center+160, 360))
            samples.append(eyes.resize((256, 160), Image.Resampling.NEAREST))
    pal = palette(row(samples))
    colors = np.array(pal.getpalette()).reshape(-1, 3)
    for target in (samples[0].getpixel((0, 0)), (255, 255, 255)):
        colors[np.argmin(np.sum((colors-target)**2, axis=1))] = target
    pal.putpalette(colors.astype('uint8').tobytes())
    return pal


def motion():
    pal = shared_palette()
    stream = BytesIO()
    expected = []
    previous = None
    for number in range(1, FRAME_COUNT+1):
        frame = take(number).quantize(palette=pal, dither=Image.Dither.NONE)
        expected.append(crc32(frame.convert('RGB').tobytes()))
        indices = np.asarray(frame)
        if previous is None:
            header, _ = GifImagePlugin.getheader(frame, info={'loop': 0, 'optimize': False})
            stream.writelines(header)
            bounds = (0, 0, *FRAME_SIZE)
        else:
            # Keep held poses as individual frames. A one-pixel update is
            # sufficient if the two consecutive quantized images are identical.
            changed = Image.fromarray((indices != previous).astype('uint8'))
            bounds = changed.getbbox() or (0, 0, 1, 1)
        stream.writelines(GifImagePlugin.getdata(frame.crop(bounds), offset=bounds[:2],
                                                 duration=FRAME_MS, disposal=1))
        previous = indices
    stream.write(b';')
    stream.seek(0)
    # Check every decoded frame against its quantized source before replacing a GIF.
    with Image.open(stream) as animation:
        assert animation.size == FRAME_SIZE and animation.n_frames == FRAME_COUNT
        assert animation.info['loop'] == 0
        for i, frame in enumerate(ImageSequence.Iterator(animation)):
            assert frame.info['duration'] == FRAME_MS, i+1
            assert crc32(frame.convert('RGB').tobytes()) == expected[i], i+1
    path = OUT / 'acting.gif'
    path.write_bytes(stream.getbuffer())
    print('Verified', path, FRAME_SIZE, FRAME_COUNT, 'frames, 20 fps, 6 seconds', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--motion', action='store_true', help='Also encode the acting loop')
    mode.add_argument('--motion-only', action='store_true', help='Only encode the acting loop')
    parser.add_argument('--normals', action='store_true', help='Include comparison from check.py')
    args = parser.parse_args()
    if args.normals:
        normals()
    if not args.motion_only:
        photos()
    if args.motion or args.motion_only:
        motion()
