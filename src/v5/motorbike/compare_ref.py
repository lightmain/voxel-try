"""Compose a stacked comparison sheet: reference turnaround on top, render on bottom."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
PREV = ROOT / 'build/v5/motorbike/preview'
REF = ROOT / 'assets/reference/motorbike.jpeg'


def compose(render_name='voxels_views.png', out_name='compare_ref.png'):
    ref = Image.open(REF).convert('RGB')
    # Crop just the 4-view vehicle strip from motorbike.jpeg (y=500..1200, x=60..2660)
    ref_strip = ref.crop((60, 505, 2665, 1195))
    ren = Image.open(PREV / render_name).convert('RGB')
    W = 2400
    rh = round(ref_strip.height * W / ref_strip.width)
    nh = round(ren.height * W / ren.width)
    ref_r = ref_strip.resize((W, rh), Image.Resampling.LANCZOS)
    ren_r = ren.resize((W, nh), Image.Resampling.LANCZOS)
    gap = 12
    canvas = Image.new('RGB', (W, rh + gap + nh), (210, 206, 198))
    canvas.paste(ref_r, (0, 0))
    canvas.paste(ren_r, (0, rh + gap))
    out = PREV / out_name
    canvas.save(out)
    print('Saved', out, canvas.size)


if __name__ == '__main__':
    compose(*(sys.argv[1:]))
