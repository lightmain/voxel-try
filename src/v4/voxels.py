"""Sample V4.2 on a stationary grid and assemble voxel playback at any cell size."""
from pathlib import Path
import argparse
import sys
import os

import bpy
import numpy as np
from mathutils import Vector

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0,str(here.parent/'v2/ultra'))
import voxelize as ultra

out = root/'build/v4/voxels'
raw = out/'samples'
raw.mkdir(exist_ok=True,parents=True)
os.chdir(out)
scale = 152/180
frames = range(1,25)
scene_file = out/'V4.3-walk.blend'


def frame_path(i):
    return raw/f'{i:02}.npz'


def source():
    bpy.ops.wm.open_mainfile(filepath=str(root/'assets/v4/V4.2-walk.blend'))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    rig = bpy.data.objects['V4 | Worker']
    assert rig.animation_data.action.name == 'Walk | In place'
    rig.scale = (scale,)*3
    rig.location.z = -.5
    return scene


def sample(batch, workers):
    scene = source()
    for f in list(frames)[batch::workers]:
        print('Frame',f,flush=True)
        scene.frame_set(f)
        ultra.sample(frame_path=frame_path(f))


def display(obj, frame):
    for f in sorted({1,max(frame-1,1),frame,frame+1}):
        obj.hide_render = obj.hide_viewport = f != frame
        obj.keyframe_insert('hide_render',frame=f)
        obj.keyframe_insert('hide_viewport',frame=f)


def headlight(xyz, owners, colors, parts, mats):
    """Project the thin LED onto the foremost lamp housing cells in each column."""
    lamp = bpy.data.objects['Headlight']
    center = lamp.matrix_world.translation
    width, _, height = lamp.dimensions
    ids = np.flatnonzero(owners==parts.index('02 Helmet / headlamp'))
    front = {}
    for i in ids:
        x,y,z = xyz[i]
        if abs(x-center.x)<=width/2 and abs(z-center.z)<=height/2:
            key = (x,z)
            if key not in front or y<xyz[front[key],1]:
                front[key] = i
    assert 12 <= len(front) <= 20, len(front)
    colors[list(front.values())] = mats.index(lamp.active_material.name)


def collect_samples():
    scene = source()
    offsets = [0]
    arrays = {k:[] for k in ('xyz','part','material')}
    for f in frames:
        scene.frame_set(f)
        with np.load(frame_path(f)) as data:
            if f==1:
                parts = data['parts'].tolist()
                mats = data['materials'].tolist()
                palette = data['palette']
            assert parts==data['parts'].tolist() and mats==data['materials'].tolist()
            for k in arrays:
                arrays[k].append(data[k])
            headlight(arrays['xyz'][-1], arrays['part'][-1], arrays['material'][-1], parts, mats)
            offsets.append(offsets[-1]+len(arrays['xyz'][-1]))
    np.savez_compressed(out/'walk.npz',fps=24,offsets=offsets,parts=parts,materials=mats,
                        palette=palette,cell_cm=1/scale,
                        **{k:np.concatenate(v) for k,v in arrays.items()})


def assemble(path=out/'walk.npz', version='V4.3'):
    """Build playback for a one-second clip. Material IDs already include LEDs."""
    os.chdir(path.parent)
    scene = source()
    scene.name = version+' | Voxel walk'
    with np.load(path) as data:
        xyz,ids,colors = (data[k] for k in ('xyz','part','material'))
        offsets = data['offsets']
        parts = data['parts'].tolist()
        mats = data['materials'].tolist()
        fps = int(data['fps'])
        cell_cm = float(data['cell_cm'])
        assert len(offsets)==fps+1 and np.isfinite(cell_cm) and cell_cm > 0
    # Keep voxels one Blender unit wide. Convert the studio from centimetres
    # to this clip's grid, with the bottom face of layer zero at z = -0.5.
    cells_per_cm = 1/cell_cm
    scene.unit_settings.scale_length = .01*cell_cm
    scene.frame_end = scene.render.fps = fps
    for marker in list(scene.timeline_markers):
        marker.frame = 1+round((marker.frame-1)*fps/24)
    model = bpy.data.collections['V2-ultra']
    for ob in list(model.all_objects)+[bpy.data.objects['V4 | Worker']]:
        bpy.data.objects.remove(ob,do_unlink=True)
    for col in list(model.children):
        bpy.data.collections.remove(col)
    model.name = version+' | Frames'
    for o in scene.objects:
        o.location = o.location*cells_per_cm - Vector((0,0,.5))
        if o.type=='LIGHT':
            o.data.energy *= cells_per_cm**2
            o.data.size *= cells_per_cm
            o.data.size_y *= cells_per_cm
        elif o.type=='CAMERA':
            o.data.ortho_scale *= cells_per_cm
    viewport_ratio = cells_per_cm/scale
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            rv = area.spaces.active.region_3d
            rv.view_location = (0,0,74.5*viewport_ratio-.5)
            rv.view_distance = 242*viewport_ratio
    # Use a scratch scene so V2's surface builder only clears the current frame.
    scratch = bpy.data.scenes.new('Sampling')
    for f in range(1,fps+1):
        sl = slice(*offsets[f-1:f+1])
        cells = dict(zip(map(tuple,xyz[sl].tolist()),zip(ids[sl].tolist(),colors[sl].tolist())))
        ultra.v2.surface(scratch,cells,parts,mats)
        col = bpy.data.collections.new(f'Frame {f:02}')
        model.children.link(col)
        for obj in list(scratch.objects):
            scratch.collection.objects.unlink(obj)
            col.objects.link(obj)
            obj.name = f'{f:02} | '+obj.name
            display(obj,f)
        print('Built',f,flush=True)
    bpy.data.scenes.remove(scratch)
    scene.frame_set(1)
    target = path.with_name(version+'-walk.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    verify(target,path,version)


def verify(target=scene_file,path=out/'walk.npz',version='V4.3'):
    bpy.ops.wm.open_mainfile(filepath=str(target))
    scene = bpy.context.scene
    objs = bpy.data.collections[version+' | Frames'].all_objects
    with np.load(path) as data:
        xyz,ids,colors = (data[k] for k in ('xyz','part','material'))
        assert xyz.dtype.kind=='i'
        offsets = data['offsets']
        parts = data['parts'].tolist()
        mats = data['materials'].tolist()
        assert scene.frame_end==scene.render.fps==int(data['fps'])
        assert np.isclose(scene.unit_settings.scale_length*100, data['cell_cm'])
    for f in range(1,scene.frame_end+1):
        scene.frame_set(f)
        visible = [o for o in objs if not o.hide_render]
        assert len(visible)==len(parts) and all(o.hide_render==o.hide_viewport for o in objs)
        sl = slice(*offsets[f-1:f+1])
        pts = xyz[sl]
        assert len(np.unique(pts,axis=0))==len(pts)
        grid = np.full(np.ptp(pts,axis=0)+3,-1,dtype='i')
        loc = pts-pts.min(0)+1
        grid[tuple(loc.T)] = ids[sl]
        for i,name in enumerate(parts):
            obj = scene.objects[f'{f:02} | '+name]
            assert not obj.hide_render
            mesh = obj.data
            assert [m.name for m in mesh.materials]==mats
            subset = np.where(ids[sl]==i)[0]
            expected = {(tuple(p),d):int(c) for d in ultra.v2.dirs
                        for j in subset[grid[tuple((loc[subset]+d).T)]!=i]
                        for p,c in [(pts[j].tolist(),colors[sl][j])]}
            for face in mesh.polygons:
                p = tuple(face.center-.5*face.normal)
                assert face.area==1 and len(face.vertices)==4
                assert expected.pop((p,tuple(face.normal)))==face.material_index
            assert not expected
    print('Verified',len(xyz),'total cells',np.diff(offsets).min(),np.diff(offsets).max())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--batch',nargs=2,type=int,default=(0,1))
    parser.add_argument('--assemble',action='store_true')
    parser.add_argument('--clip',nargs=2,metavar=('VERSION','NPZ'))
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if args.clip:
        return assemble(root/args.clip[1],args.clip[0])
    if not args.assemble:
        sample(*args.batch)
    if args.assemble or args.batch[1]==1:
        collect_samples()
        assemble()


if __name__=='__main__':
    main()
