"""Render the Ultra scenes in a separate Blender process."""
import argparse
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import NAME, OUT, studio

VIEWS = ['Front','Side','Back','Overhead']


def sheet(paths, output):
    # Keep the RGB values after Blender's display transform when joining panels.
    panels = []
    for path in paths:
        im = bpy.data.images.load(str(path),check_existing=False)
        im.colorspace_settings.name = 'Non-Color'
        w,h = im.size
        pixels = np.empty(h*w*4,'f')
        im.pixels.foreach_get(pixels)
        panels.append(pixels.reshape(h,w,4))
        bpy.data.images.remove(im)
    pixels = np.concatenate(panels,axis=1)
    h,w,_ = pixels.shape
    im = bpy.data.images.new('Views',w,h,alpha=False,float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(pixels.ravel())
    im.filepath_raw = str(output)
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('version',choices=['source','voxels','parts'])
    parser.add_argument('--samples',type=int,default=24)
    parser.add_argument('--height',type=int,default=800)
    parser.add_argument('--views',nargs='+',choices=studio.VIEWS,default=VIEWS)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    preview = OUT/'preview'
    preview.mkdir(exist_ok=True)
    prefix = args.version
    suffix = '' if prefix=='voxels' else '-'+prefix
    bpy.ops.wm.open_mainfile(filepath=str(OUT/(NAME+suffix+'.blend')))
    studio.accelerate()
    paths = []
    for view in args.views:
        h = args.height
        w = round(h*{'Front':.675,'Side':1.4625,'Back':.675,'Overhead':1.25,
                     'RearIso':1.25}.get(view,1.25))
        path = preview/(prefix+'-'+view+'.png')
        studio.render(path,view,w,h,args.samples)
        paths.append(path)
    if args.views==VIEWS:
        sheet(paths,preview/(prefix+'.png'))


if __name__=='__main__':
    main()
