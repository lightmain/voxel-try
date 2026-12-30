r"""Compose synchronised V5.1 vs V5.3 comparison GIFs and MP4s.

Columns:
  1. V5.1 自由旋转
  2. V5.3 自由旋转
  3. V5.1 整数网格
  4. V5.3 整数网格

Run with Python (Pillow) after rendering the 4 clips' 24-frame walk previews:
    conda run -n base python -s src/v5/v53/compare.py --blender D:\apps\office\blender\blender.exe
"""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
BUILD = ROOT / 'build'
OUT = BUILD / 'v5/v53/comparison'

sys.path.insert(0, str(ROOT / 'src/v5'))
import compare as v5_compare

VERSIONS = (
    ('V5.1', '自由旋转', 'v5/v53/preview/v51_parts'),
    ('V5.3', '自由旋转', 'v5/v53/preview/v53_parts'),
    ('V5.1', '整数网格', 'v5/v53/preview/v51_walk'),
    ('V5.3', '整数网格', 'v5/v53/preview/v53_walk'),
)


def compose_with_detail_gif(folder, versions, names):
    from PIL import Image, ImageDraw

    sources = [BUILD / path / 'frames' for _, _, path in versions]
    for name in names:
        (folder / name).mkdir(parents=True, exist_ok=True)
    walk_gif, detail_gif = [], []
    for view in 'ab':
        for i in range(v5_compare.FPS):
            frame = f'{view}{i + 1:02}.png'
            cache = {}
            for name in names:
                out = v5_compare.layout(name, view, i, versions)
                for j, src in enumerate(sources):
                    path = src / frame
                    if path not in cache:
                        with Image.open(path) as image:
                            cache[path] = image.convert('RGB')
                    out.paste(v5_compare.panel(cache[path], name), (j * v5_compare.WIDTH, v5_compare.TOP))
                    if j:
                        ImageDraw.Draw(out).line(
                            (j * v5_compare.WIDTH, v5_compare.TOP, j * v5_compare.WIDTH, v5_compare.TOP + 959),
                            v5_compare.WHITE,
                            4,
                        )
                out.save(folder / name / frame, compress_level=1)
                if view == 'a':
                    resized = out.resize((out.width // 2, v5_compare.HEIGHT // 2), Image.Resampling.LANCZOS)
                    if name == 'walk':
                        walk_gif.append(resized)
                    elif name == 'detail':
                        detail_gif.append(resized)
    if walk_gif:
        v5_compare.save_gif(walk_gif, folder / 'walk.gif')
    if detail_gif:
        # 0.25x slow-motion detail GIF (each pose held 4x longer).
        from PIL import Image
        sample = Image.new('RGB', (detail_gif[0].width // 4, v5_compare.FPS * 135))
        for i, frame in enumerate(detail_gif):
            sample.paste(frame.resize((sample.width, 135), Image.Resampling.NEAREST), (0, i * 135))
        palette = sample.quantize(colors=256)
        frames = [x.quantize(palette=palette, dither=Image.Dither.NONE) for x in detail_gif]
        times = [10 * round(i * 400 / v5_compare.FPS) for i in range(v5_compare.FPS + 1)]
        frames[0].save(
            folder / 'detail.gif',
            save_all=True,
            append_images=frames[1:],
            loop=0,
            duration=[b - a for a, b in zip(times, times[1:])],
            optimize=False,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--blender', type=Path, default=Path(r'D:\apps\office\blender\blender.exe'))
    parser.add_argument('--no-mp4', action='store_true')
    args = parser.parse_args()

    folder = args.output.resolve()
    names = ['walk', 'detail']
    compose_with_detail_gif(folder, VERSIONS, names)
    for gif_name in ('walk.gif', 'detail.gif'):
        p = folder / gif_name
        if p.exists():
            print(p, p.stat().st_size, 'bytes')

    if not args.no_mp4:
        with (folder / 'encode.log').open('w', encoding='utf-8') as log:
            subprocess.run(
                [
                    str(args.blender), '--background', '--factory-startup',
                    '--python-exit-code', '1', '--python', str(Path(v5_compare.__file__).resolve()),
                    '--', str(folder), str(len(VERSIONS)), *names,
                ],
                check=True,
                cwd=folder,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        for name in names:
            p = folder / f'{name}.mp4'
            print(p, p.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
