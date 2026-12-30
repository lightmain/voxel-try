"""Render four-view sheet, rear 3/4, closeups, and reference comparison for V5.1-motorbike."""
import argparse
import os
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'build/v5/motorbike'
REF = ROOT / 'assets/reference/motorbike.jpeg'
sys.path.insert(0, str(HERE))
import studio


def load_rgb(path):
    im = bpy.data.images.load(str(path), check_existing=False)
    w, h = im.size
    px = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(h, w, 4)[:, :, :3]


def save_rgb(arr, path):
    h, w, _ = arr.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(arr, 0.0, 1.0)
    im = bpy.data.images.new(Path(path).stem, w, h, alpha=False)
    im.pixels.foreach_set(rgba.ravel())
    im.file_format = 'PNG'
    im.filepath_raw = str(Path(path).resolve())
    im.save()
    bpy.data.images.remove(im)


def assemble_sheet(tiles, out_path):
    """Horizontally concatenate RGB tiles of identical height (bottom-up Blender pixel layout)."""
    sheet = np.concatenate(tiles, axis=1)
    save_rgb(sheet, out_path)


def render_suite(blend_path, prefix, samples=24, closeups=False):
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    sc = bpy.context.scene
    studio.accelerate()
    # Hide armature in renders just in case (armatures don't render in Cycles anyway)
    rig = bpy.data.objects.get('V5.1 | Motorbike')
    if rig:
        rig.hide_viewport = True

    prev = OUT / 'preview'
    prev.mkdir(parents=True, exist_ok=True)
    # Match turnaround proportions: Front/Back narrow, Side wide, Overhead medium-wide
    layout = [
        ('Front',    520, 760),
        ('Side',    1100, 760),
        ('Back',     520, 760),
        ('Overhead', 920, 760),
    ]
    tiles = []
    for name, w, h in layout:
        p = prev / f'{prefix}_{name.lower()}.png'
        studio.render(p, name, w, h, samples=samples)
        tiles.append(load_rgb(p))
    assemble_sheet(tiles, prev / f'{prefix}_views.png')
    print('Saved', prev / f'{prefix}_views.png', flush=True)

    if closeups:
        for name, w, h in [
            ('RearIso',     960, 760),
            ('CloseFront',  720, 720),
            ('CloseEngine', 840, 700),
            ('CloseRear',   840, 720),
        ]:
            studio.render(prev / f'{prefix}_{name.lower()}.png', name, w, h, samples=samples + 8)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--samples', type=int, default=24)
    parser.add_argument('--closeups', action='store_true')
    parser.add_argument('--source', action='store_true')
    parser.add_argument('--parts', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    os.chdir(OUT)
    if args.source:
        render_suite(OUT / 'V5.1-motorbike-source.blend', 'source', samples=args.samples)
    if args.parts:
        render_suite(OUT / 'V5.1-motorbike-parts.blend', 'parts', samples=args.samples)
    if not args.source and not args.parts:
        render_suite(OUT / 'V5.1-motorbike.blend', 'voxels', samples=args.samples, closeups=args.closeups)


if __name__ == '__main__':
    main()
