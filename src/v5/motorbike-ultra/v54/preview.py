"""Render the V5.4 riding comparison in matched, independently lit studios."""
import argparse
from pathlib import Path
import struct
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import OUT, studio
from preview_motion import movie
from render import sheet

DIRECTORY = OUT / 'v54'
LEVELS = (32, 16)
VIEWS = {'Front': .68, 'Side': 1.3, 'Back': .68, 'Overhead': 1.1}


def cached_png(path, width, height, since):
    """Reject stale, incomplete or differently sized renders without decoding 288 frames."""
    try:
        if path.stat().st_mtime_ns < since:
            return False
        with path.open('rb') as f:
            header = f.read(24)
            if header != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + struct.pack('>II', width, height):
                return False
            f.seek(-12, 2)
            return f.read() == b'\x00\x00\x00\x00IEND\xaeB\x60\x82'
    except OSError:
        return False


def render_level(level, args, frames, size):
    """Leave the studio intact and render the whole cycle before switching scenes."""
    suffix = '-greedy' if args.greedy else ''
    path = DIRECTORY / f'V5.4-motorbike-ultra-{level}{suffix}.blend'
    folder = DIRECTORY / ('movie' if args.video else 'still') / str(level)
    shots = [folder / f'{frame:04d}.png' for frame in frames]
    if args.reuse_lower and level in LEVELS:
        since = path.stat().st_mtime_ns if path.exists() else 0
        valid = all(cached_png(p, size, size, since) for p in shots)
        if args.stills:
            width = sum(round(size * aspect) for aspect in VIEWS.values())
            valid = valid and cached_png(DIRECTORY / f'views-{level}.png', width, size, since)
        if valid:
            print('Reusing', level, 'at', size, 'px:', len(shots), 'frames', flush=True)
            return shots
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc = bpy.context.scene
    assert (sc.frame_start, sc.frame_end, sc.render.fps, sc.render.fps_base) == (1, 144, 24, 1)
    studio.accelerate()
    sc.frame_set(1)
    sc.cycles.samples = args.samples or (12 if args.video else 28)
    if args.video or args.frames:
        sc.cycles.max_bounces, sc.cycles.glossy_bounces = 3, 2
    r = sc.render
    r.use_persistent_data = True
    r.image_settings.file_format = 'PNG'
    r.image_settings.compression = 10
    r.resolution_percentage = 100
    folder.mkdir(parents=True, exist_ok=True)
    if args.stills:
        paths = []
        for view, aspect in VIEWS.items():
            paths.append(folder / f'{view}.png')
            studio.render(paths[-1], view, round(size * aspect), size, sc.cycles.samples)
        sheet(paths, DIRECTORY / f'views-{level}.png')
        # Keep a standalone image where the finer tread and trim survive zooming.
        if level == 64:
            studio.render(DIRECTORY / 'ride-64.png', 'Overhead', 2*size, 2*size, sc.cycles.samples)

    sc.camera = sc.objects['Overhead']
    r.resolution_x = r.resolution_y = size
    if args.video:
        r.filepath = str(folder / '####.png')
        bpy.ops.render.render(animation=True)
    else:
        for frame, shot in zip(frames, shots):
            sc.frame_set(frame)
            studio.render(shot, 'Overhead', size, size, sc.cycles.samples)
    assert all(path.is_file() for path in shots)
    return shots


def compose(args, frames, size, shots):
    """Decode the rendered PNGs with a neutral display transform, then label them."""
    levels = (64, *LEVELS) if args.with_64 else LEVELS
    count = len(levels)
    stem = 'compare-64' if args.with_64 else 'compare'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    r = sc.render
    r.use_sequencer = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = size*count, size, 100
    r.fps, r.fps_base = 24, 1
    sc.frame_start, sc.frame_end = 1, len(frames)
    strips = sc.sequence_editor_create().strips
    font_path = Path('C:/Windows/Fonts/msyhbd.ttc')
    font = bpy.data.fonts.load(str(font_path)) if font_path.exists() else None
    for i, (level, files) in enumerate(zip(levels, shots, strict=True)):
        panel = strips.new_image(str(level), str(files[0]), i+1, 1)
        for path in files[1:]:
            panel.elements.append(path.name)
        panel.blend_type = 'ALPHA_OVER'
        panel.transform.offset_x = size * (i + .5 - count/2)
        assert panel.duration == len(frames)
        label = strips.new_effect(f'Pitch {level}', 'TEXT', i+count+1, 1, length=len(frames))
        if font:
            label.font = font
            label.text = f'每格 {level} 等分   /   体素边长 {50/level:g} cm'
        else:
            label.text = f'{level} voxels per tile   /   {50/level:g} cm'
        label.font_size = size * .031
        label.location = ((i + .5)/count, .956)
        label.color = (.14, .17, .20, 1)
    if args.video:
        movie(sc, DIRECTORY / f'{stem}.mp4')
    else:
        for i, frame in enumerate(frames, 1):
            name = f'{stem}.png' if args.stills else f'{stem}-{frame:03d}.png'
            sc.frame_set(i)
            r.filepath = str(DIRECTORY / name)
            bpy.ops.render.render(write_still=True)


def main():
    global DIRECTORY
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--stills', action='store_true')
    mode.add_argument('--video', action='store_true')
    mode.add_argument('--frames', type=int, nargs='+', help='Sample the comparison at these frames')
    parser.add_argument('--height', type=int, help='Even height of a single square panel')
    parser.add_argument('--samples', type=int)
    parser.add_argument('--with-64', action='store_true', help='Compare 64, 32 and 16 left to right')
    parser.add_argument('--greedy', action='store_true', help='Use merged scenes and separate output folder')
    parser.add_argument('--reuse-lower', action='store_true',
                        help='Reuse complete matching 32/16 PNG sequences in the three-way comparison')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if args.greedy:
        DIRECTORY = OUT / 'v54' / 'greedy'
    if args.reuse_lower and not args.with_64:
        parser.error('--reuse-lower requires --with-64')
    size = args.height or (1080 if args.stills else 900)
    frames = range(1, 145) if args.video else args.frames or [1]
    if size < 2 or size % 2 or any(f < 1 or f > 144 for f in frames):
        parser.error('Expected a positive even height and frames in 1..144.')
    levels = (64, *LEVELS) if args.with_64 else LEVELS
    shots = [render_level(level, args, frames, size) for level in levels]
    compose(args, frames, size, shots)


if __name__ == '__main__':
    main()
