"""Render the moving motorcycle from two angles without changing its saved scene."""
import argparse
from math import cos, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import CELL, NAME, OUT, studio


def two_views(scene, ride=False):
    # The second bike instances the very same animated collection. Both bikes
    # share an orthographic camera, ground and lights and stay in exact sync.
    angle = radians(56)
    right = Vector((cos(angle), sin(angle), 0))
    front = bpy.data.objects.new('Front view', None)
    front.instance_type = 'COLLECTION'
    front.instance_collection = bpy.data.collections[NAME]
    front.rotation_euler.z = angle
    front.location = right * (180 / CELL)
    scene.collection.objects.link(front)

    # The rider needs headroom above the mirrors and room to lean on both sides.
    offset, height, width = (78, 82, 388) if ride else (73, 63, 380)
    target = right * (offset / CELL) + Vector((0, 0, height / CELL - .5))
    scene.camera = studio.camera('Motion', 56, 13, width / CELL, target)
    # Centre the softboxes over both bikes and spread them to soften shadows.
    for lamp in bpy.data.collections['Studio | Softboxes'].objects:
        lamp.location += front.location * .5
        if ride:
            lamp.location.z += 18 / CELL
        lamp.data.size *= 1.35
        lamp.data.energy *= 1.16


def movie(scene, path):
    r = scene.render
    r.image_settings.media_type = 'VIDEO'
    r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.audio_codec = 'MPEG4', 'H264', 'NONE'
    r.ffmpeg.constant_rate_factor = 'CUSTOM'
    r.ffmpeg.custom_constant_rate_factor = 15
    r.ffmpeg.gopsize = r.fps
    r.filepath = str(path)
    r.use_file_extension = False
    bpy.ops.render.render(animation=True)
    clip = bpy.data.movieclips.load(str(path))
    assert tuple(clip.size) == (r.resolution_x, r.resolution_y)
    assert clip.frame_duration == scene.frame_end - scene.frame_start + 1
    assert clip.fps == r.fps
    print('Verified', path, tuple(clip.size), clip.frame_duration, clip.fps, flush=True)
    bpy.data.movieclips.remove(clip)


def main():
    parser = argparse.ArgumentParser()
    version = parser.add_mutually_exclusive_group()
    version.add_argument('--ride', action='store_true', help='Frame the motorcycle and rider together')
    version.add_argument('--materials', action='store_true', help='Render the re-surfaced ride')
    parser.add_argument('--source', type=Path)
    parser.add_argument('--height', type=int, default=720)
    parser.add_argument('--samples', type=int, default=6)
    test = parser.add_mutually_exclusive_group()
    test.add_argument('--frames', type=int, nargs='+', help='Only render selected stills')
    test.add_argument('--test-length', type=int, help='Encode a short test clip')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    directory = OUT / 'preview-test' if args.frames or args.test_length else OUT
    directory.mkdir(parents=True, exist_ok=True)
    ride = args.ride or args.materials
    stem = 'ride-materials' if args.materials else 'ride' if ride else 'motion'
    source = args.source or OUT / f'{NAME}-{stem}.blend'
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
    scene = bpy.context.scene
    two_views(scene, ride)
    studio.accelerate()
    scene.cycles.samples = args.samples
    scene.cycles.max_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_denoising = True
    r = scene.render
    r.use_persistent_data = True
    width = 2 * round(args.height * 8 / 9) if ride else args.height * 2
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, args.height, 100
    r.fps, r.fps_base = 24, 1
    if args.frames:
        for frame in args.frames:
            scene.frame_set(frame)
            r.filepath = str(directory / f'{stem}-{frame:03d}.png')
            bpy.ops.render.render(write_still=True)
    else:
        if args.test_length:
            scene.frame_end = scene.frame_start + args.test_length - 1
        movie(scene, directory / f'{stem}.mp4')


if __name__ == '__main__':
    main()
