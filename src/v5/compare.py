"""Synchronised V4/V5 playback, pose counts, voxel sizes and detail views."""
from functools import lru_cache
from pathlib import Path
import argparse
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'build'
FPS = 24
VERSIONS = (
    ('V4.3', '逐帧体素化', 'v4/voxels'),
    ('V4.4', '跨帧稳定', 'v4/stable'),
    ('V5.1', '自由旋转', 'v5/free'),
    ('V5.1', '整数网格', 'v5/rigid'),
    ('V5.2', '关节重采样', 'v5/hybrid'),
)
RESOLUTIONS = tuple(
    (f'{height} 格', f'边长 {180 / height:.2f} cm',
     'v5/hybrid' if height == 152 else f'v5/resolution/{height}')
    for height in (152, 96, 64, 40)
)
POSES = (8, 12, 24)
WIDTH, TOP, HEIGHT = 560, 76, 1080
INK, GOLD, WHITE = '#1b2029', '#ffc258', '#f9f8f6'


def encode(folder, name, columns):
    """Blender VSE, one strip of lossless stills. Hold each pose without blending."""
    import bpy

    scene = bpy.context.scene
    r = scene.render
    r.resolution_x = WIDTH * (len(POSES) if name == 'poses' else columns)
    r.resolution_y, r.resolution_percentage = HEIGHT, 100
    r.fps, r.fps_base = FPS, 1
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    r.use_sequencer = True
    r.image_settings.media_type = 'VIDEO'
    r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.audio_codec = 'MPEG4', 'H264', 'NONE'
    r.ffmpeg.constant_rate_factor = 'CUSTOM'
    r.ffmpeg.custom_constant_rate_factor = 15
    r.ffmpeg.gopsize = FPS
    r.filepath = str(folder / f'{name}.mp4')
    r.use_file_extension = False
    order = []
    for view in 'ab':
        cycle = [f'{view}{i:02}.png' for i in range(1, FPS + 1)]
        order.extend([p for p in cycle for _ in range(4)] if name == 'detail' else cycle * 4)
    scene.frame_start, scene.frame_end = 1, len(order)
    strips = scene.sequence_editor_create().strips
    strip = strips.new_image(name, str(folder / name / order[0]), 1, 1)
    for path in order[1:]:
        strip.elements.append(path)
    assert strip.duration == scene.frame_end
    bpy.ops.render.render(animation=True)
    strips.remove(strip)
    saved = bpy.data.movieclips.load(r.filepath)
    assert tuple(saved.size) == (r.resolution_x, r.resolution_y)
    assert saved.frame_duration == len(order) and saved.fps == FPS
    bpy.data.movieclips.remove(saved)


@lru_cache
def font(size):
    from PIL import ImageFont

    return ImageFont.truetype('msyhbd.ttc', size)


def layout(name, view, i, versions):
    from PIL import Image, ImageDraw

    counts = name == 'poses'
    labels = ([(str(n), '个姿势 / 秒') for n in POSES] if counts else
              [(version, label) for version, label, _ in versions])
    image = Image.new('RGB', (WIDTH * len(labels), HEIGHT), INK)
    draw = ImageDraw.Draw(image)
    for j, (number, label) in enumerate(labels):
        a, b = draw.textlength(number, font(40)), draw.textlength(label, font(33))
        left = round((j + .5) * WIDTH - (a + b + 20) / 2)
        draw.text((left, 36), number, GOLD, font(40), anchor='lm')
        draw.text((left + a + 20, 37), label, WHITE, font(33), anchor='lm')

    angle = '前斜面' if view == 'a' else '侧面'
    note = 'V4.5     取自 V4.4     ' if counts else ''
    if versions == RESOLUTIONS:
        note = 'V5.2     站姿身高 180 cm     '
    speed = '0.25×' if name == 'detail' else '1×'
    draw.text((30, 1057), f'{note}{angle}     {speed}', WHITE, font(22), anchor='lm')
    draw.text((image.width - 30, 1057), f'{i + 1:02}  /  24', WHITE, font(22), anchor='rm')
    for k in range(FPS):
        x = image.width // 2 + (k - FPS // 2) * 30
        draw.rectangle((x, 1056, x + 24, 1061), GOLD if k <= i else '#505865')
    return image


def panel(image, name):
    from PIL import Image, ImageDraw

    if image.size != (600, 960):
        raise ValueError(f'Expected a 600 × 960 render, got {image.size}')
    if name != 'detail':
        return image.crop((20, 0, 580, 960))

    # Identical, stationary crops for every pose and variant. No motion tracking.
    result = Image.new('RGB', (WIDTH, 960))
    draw = ImageDraw.Draw(result)
    y = 0
    for box, h in [((150, 24, 430, 204), 360),     # helmet
                   ((113, 222, 505, 432), 300),    # elbow
                   ((95, 510, 515, 735), 300)]:    # knees
        # Nearest samples at fractional scales would add shimmer of their own.
        method = Image.Resampling.NEAREST if y == 0 else Image.Resampling.LANCZOS
        region = image.crop(box).resize((WIDTH, h), method)
        result.paste(region, (0, y))
        if y:
            draw.line((0, y, WIDTH, y), fill=WHITE, width=4)
        y += h
    return result


def save_gif(stills, path):
    from PIL import Image

    # Common palette to avoid introducing independent quantisation flashes.
    sample = Image.new('RGB', (stills[0].width // 4, FPS * 135))
    for i, frame in enumerate(stills):
        sample.paste(frame.resize((sample.width, 135), Image.Resampling.NEAREST), (0, i * 135))
    palette = sample.quantize(colors=256)
    frames = [x.quantize(palette=palette, dither=Image.Dither.NONE) for x in stills]
    times = [10 * round(i * 100 / FPS) for i in range(FPS + 1)]
    frames[0].save(path, save_all=True, append_images=frames[1:], loop=0,
                   duration=[b-a for a, b in zip(times, times[1:])], optimize=False)


def compose(folder, versions, names):
    from PIL import Image, ImageDraw

    sources = [BUILD / path / 'preview/frames' for _, _, path in versions]
    for name in names:
        (folder / name).mkdir(parents=True, exist_ok=True)
    gif = []
    for view in 'ab':
        for i in range(FPS):
            frame = f'{view}{i+1:02}.png'
            cache = {}
            for name in names:
                out = layout(name, view, i, versions)
                # 8 or 12 unique poses in a 24 fps loop, always starting on contact.
                paths = ([sources[1] / f'{view}{i-i%(FPS//n)+1:02}.png' for n in POSES]
                         if name == 'poses' else [src / frame for src in sources])
                for j, path in enumerate(paths):
                    if path not in cache:
                        with Image.open(path) as image:
                            cache[path] = image.convert('RGB')
                    out.paste(panel(cache[path], name), (j * WIDTH, TOP))
                    if j:
                        ImageDraw.Draw(out).line((j*WIDTH, TOP, j*WIDTH, TOP+959), WHITE, 4)
                out.save(folder / name / frame, compress_level=1)
                if name == 'walk' and view == 'a':
                    gif.append(out.resize((out.width // 2, HEIGHT // 2), Image.Resampling.LANCZOS))
    if gif:
        save_gif(gif, folder / 'walk.gif')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    parser.add_argument('--blender', type=Path, default=Path(r'D:\App\Develop\Blender\blender.exe'))
    parser.add_argument('--only', choices=('walk', 'poses', 'detail'))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--grid-only', action='store_true', help='omit unconstrained rotation')
    mode.add_argument('--resolution', action='store_true', help='compare V5.2 at 152/96/64/40 cells')
    args = parser.parse_args()
    if args.resolution:
        if args.only == 'poses':
            parser.error('The pose count comparison uses V4.4, not --resolution')
        versions = RESOLUTIONS
        names = ['walk', 'detail']
        default = BUILD / 'v5/resolution/comparison'
    else:
        versions = [v for v in VERSIONS if not args.grid_only or v[2] != 'v5/free']
        names = ['walk', 'poses', 'detail']
        default = BUILD / 'v5/comparison'
    folder = (args.output or default).resolve()
    if args.only:
        names = [args.only]
    compose(folder, versions, names)
    with (folder / 'encode.log').open('w', encoding='utf-8') as log:
        subprocess.run([str(args.blender), '--background', '--factory-startup',
                        '--python-exit-code', '1', '--python', str(Path(__file__).resolve()),
                        '--', str(folder), str(len(versions)), *names], check=True, cwd=folder,
                       stdout=log, stderr=subprocess.STDOUT)
    for name in names:
        print(folder / f'{name}.mp4')


if __name__ == '__main__':
    if 'bpy' in sys.modules:
        directory, count, *clips = sys.argv[sys.argv.index('--') + 1:]
        for clip in clips:
            encode(Path(directory), clip, int(count))
    else:
        main()
