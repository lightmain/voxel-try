"""Encode the two rendered views of the walk with Pillow and Blender 5.3."""
import argparse
from pathlib import Path
import subprocess
import sys


FPS = 24
REPEATS = 6
DEFAULT = Path(__file__).resolve().parents[2] / 'build/v4'


def frames(directory):
    for i in range(1, FPS + 1):
        yield tuple(directory / 'frames' / f'{a}{i:02d}.png' for a in 'ab')


def encode_movie(directory, width, height):
    """Executed by Blender in its own background process."""
    import bpy

    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, FPS * REPEATS
    r = scene.render
    r.fps, r.fps_base = FPS, 1
    r.resolution_x, r.resolution_y, r.resolution_percentage = width * 2, height, 100
    scene.view_settings.view_transform = 'Standard'  # Already graded by Cycles.
    scene.view_settings.look = 'None'
    r.use_sequencer = True
    r.image_settings.media_type = 'VIDEO'
    r.ffmpeg.format = 'MPEG4'
    r.ffmpeg.codec = 'H264'
    r.ffmpeg.audio_codec = 'NONE'
    r.ffmpeg.gopsize = FPS
    r.ffmpeg.constant_rate_factor = 'CUSTOM'
    r.ffmpeg.custom_constant_rate_factor = 15
    r.filepath = str(directory / 'walk.mp4')
    r.use_file_extension = False

    editor = scene.sequence_editor_create()
    views = list(zip(*frames(directory)))
    for channel, (paths, offset) in enumerate(zip(views, (-width/2, width/2)), 1):
        strip = editor.strips.new_image(paths[0].stem, str(paths[0]), channel, 1)
        for path in (paths * REPEATS)[1:]:
            strip.elements.append(path.name)
        assert strip.duration == scene.frame_end
        strip.transform.offset_x = offset
        strip.blend_type = 'ALPHA_OVER'
    bpy.ops.render.render(animation=True)


def encode_gif(directory):
    from PIL import Image

    pairs = []
    size = None
    for pair in frames(directory):
        for j, file in enumerate(pair):
            with Image.open(file) as source:
                if size is None:
                    size = source.size
                    if size[1] % 2:
                        raise ValueError('H.264 requires an even frame height')
                    width = round(size[0] * 560 / size[1])
                if source.size != size:
                    raise ValueError(f'Unexpected frame size: {file}')
                if j == 0:
                    panel = Image.new('RGB', (2 * width, 560))
                panel.paste(source.convert('RGB').resize((width, 560), Image.Resampling.LANCZOS),
                            (j * width, 0))
        pairs.append(panel)

    # A shared palette keeps the stationary background steady across frames.
    sample = Image.new('RGB', (pairs[0].width // 4, FPS * 140))
    for i, pair in enumerate(pairs):
        sample.paste(pair.resize((sample.width, 140), Image.Resampling.NEAREST), (0, i * 140))
    palette = sample.quantize(colors=256)
    anim = [pair.quantize(palette=palette, dither=Image.Dither.NONE) for pair in pairs]
    # GIF stores timing in centiseconds. Quantize endpoints to avoid drift.
    times = [10 * round(i * 100 / FPS) for i in range(FPS + 1)]
    anim[0].save(directory / 'walk.gif', save_all=True, append_images=anim[1:], loop=0,
                 duration=[b-a for a, b in zip(times, times[1:])], optimize=False)
    return size


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, default=DEFAULT)
    parser.add_argument('--blender', type=Path, default=Path(r'D:\App\Develop\Blender\blender.exe'))
    args = parser.parse_args()
    directory = args.directory.resolve()
    width, height = encode_gif(directory)
    subprocess.run([str(args.blender.resolve()), '--background', '--factory-startup',
                    '--python-exit-code', '1', '--python', str(Path(__file__).resolve()),
                    '--', str(directory), str(width), str(height)], check=True, cwd=directory)
    for file in ('walk.gif', 'walk.mp4'):
        print(directory / file, (directory / file).stat().st_size, 'bytes')


if __name__ == '__main__':
    if 'bpy' in sys.modules:
        path, w, h = sys.argv[sys.argv.index('--') + 1:]
        encode_movie(Path(path), int(w), int(h))
    else:
        main()
