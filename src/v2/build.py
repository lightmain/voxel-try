"""Build the source, or resample an edited copy with -- --source FILE."""
import argparse
from pathlib import Path
import runpy
import sys
from itertools import product

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
out = here.parents[1] / 'build/v2'
out.mkdir(parents=True, exist_ok=True)
parser = argparse.ArgumentParser()
parser.add_argument('--source', type=Path)
parser.add_argument('--preview', action='store_true')
if __name__ == '__main__':
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
bpy.context.preferences.filepaths.save_version = 0


def aim(obj, pos):
    obj.location = pos
    obj.rotation_euler = (Vector((0,0,75))-Vector(pos)).to_track_quat('-Z','Y').to_euler()


def studio(scene):
    cam = bpy.data.cameras.new('Orthographic')
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', 168, 2000
    scene.camera = bpy.data.objects.new('Camera',cam)
    scene.collection.objects.link(scene.camera)
    aim(scene.camera,(205,-385,210))
    for name,pos,power,size,tint in [
            ('Key',(-100,-150,260),540000,135,(1,.87,.75)),
            ('Fill',(150,-90,160),270000,115,(.78,.86,1)),
            ('Rim',(30,110,220),520000,100,(1,.88,.7))]:
        lamp = bpy.data.lights.new(name,'AREA')
        lamp.energy, lamp.size, lamp.color = power,size,tint
        obj = bpy.data.objects.new(name,lamp)
        scene.collection.objects.link(obj)
        aim(obj,pos)
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.36,.35,.38,1)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 640, 960
    scene.render.resolution_percentage = 100
    scene.view_settings.look = 'AgX - Medium High Contrast'
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.shading.color_type = 'MATERIAL'
            space.shading.show_cavity = True
            space.shading.cavity_type = 'WORLD'
            space.region_3d.view_location = (0,0,75)
            space.region_3d.view_distance = 225
            space.region_3d.view_rotation = scene.camera.rotation_euler.to_quaternion()
            space.region_3d.view_perspective = 'ORTHO'


def preview(name, w=520, samples=14):
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = w, 2*w
    scene.render.film_transparent = True
    scene.cycles.samples = samples
    sheet = np.empty((2*w,4*w,4),'f')
    for i,pos in enumerate([(0,-400,75),(-400,0,75),(0,400,75),(275,-365,320)]):
        aim(scene.camera,pos)
        scene.render.filepath = str(out/f'{name}_{i}.png')
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(scene.render.filepath,check_existing=False)
        pixels = np.empty(w*w*8,'f')
        im.pixels.foreach_get(pixels)
        sheet[:,i*w:(i+1)*w] = pixels.reshape(2*w,w,4)
        bpy.data.images.remove(im)
    sheet[:,:,:3] = sheet[:,:,:3]*sheet[:,:,3:] + np.array([.95,.94,.93])*(1-sheet[:,:,3:])
    sheet[:,:,3] = 1
    im = bpy.data.images.new(name,4*w,2*w,alpha=True)
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw = str(out/f'{name}.png')
    im.file_format = 'PNG'
    im.save()


def inside(obj, graph):
    """Pair successive intersections of vertical rays with a closed solid."""
    bm = bmesh.new()
    bm.from_object(obj,graph)
    bm.transform(obj.matrix_world)
    assert bm.faces and all(e.is_manifold for e in bm.edges), obj.name
    tree = BVHTree.FromBMesh(bm)
    coords = np.array([v.co[:] for v in bm.verts])
    bm.free()
    low = np.floor(coords.min(axis=0)).astype(int)
    high = np.ceil(coords.max(axis=0)).astype(int)
    for x,y in product(range(low[0],high[0]+1),range(low[1],high[1]+1)):
        # Small fixed bias avoids casting exactly along a vertical face.
        # Retry near tangencies of thin, animated shells with sub-grid offsets.
        for dx,dy in ((.00017,.00031),(-.00037,.00011),(.00061,-.00043)):
            z = low[2]-1
            hits = []
            while True:
                hit = tree.ray_cast((x+dx,y+dy,z),(0,0,1))[0]
                if hit is None:
                    break
                hits.append(int(np.ceil(hit.z-.0001)))
                z = hit.z+.00005
            if len(hits)%2 == 0:
                break
        assert len(hits)%2 == 0, (obj.name,x,y,hits)
        for a,b in zip(hits[::2],hits[1::2]):
            for k in range(a,b):
                yield int(x),int(y),k


dirs = [(s,0,0) for s in (-1,1)] + [(0,s,0) for s in (-1,1)] + [(0,0,s) for s in (-1,1)]


def neighbors(p):
    x,y,z = p
    for i,j,k in dirs:
        yield x+i,y+j,z+k


def components(points):
    pending = set(points)
    sizes = []
    while pending:
        stack = [pending.pop()]
        size = 0
        while stack:
            size += 1
            for q in neighbors(stack.pop()):
                if q in pending:
                    pending.remove(q)
                    stack.append(q)
        if size < 30:
            print("fragment near", (q[0],q[1],q[2]-1))
        sizes.append(size)
    return sorted(sizes,reverse=True)


def sample(scene):
    graph = bpy.context.evaluated_depsgraph_get()
    objects = sorted((o for o in scene.objects if o.type=='MESH'),
                     key=lambda o:(o['priority'],o.name))
    parts = sorted({o['part'] for o in objects})
    mats = sorted({o.active_material.name for o in objects})
    cells, trial, owners = {}, {}, {}
    for o in objects:
        assert len(o.data.materials)==1, o.name
        pts = set(inside(o,graph))
        if o['part'] in ('Sleeve.L','Shoulder.L'):
            trial.setdefault(o['part'],set()).update(pts)
        label = parts.index(o['part']), mats.index(o.active_material.name)
        owners.update(dict.fromkeys(pts,o.name))
        cells.update(dict.fromkeys(pts,label))
    for name,pts in trial.items():
        shell = sum(any(q not in pts for q in neighbors(p)) for p in pts)
        print('trial',name,len(pts),shell)
    print('overlap',len(set.intersection(*trial.values())) if trial else 0)
    missing = {o.name for o in objects} - set(owners.values())
    if missing:
        print('Occluded or missing',sorted(missing))
    if not args.source:
        assert not missing, sorted(missing)
    xyz = np.array(sorted(cells),dtype=np.int32)
    labels = np.array([cells[tuple(p)] for p in xyz],dtype=np.int32)
    print('grid',len(xyz),xyz.min(0),xyz.max(0),len(parts),len(mats),components(cells))
    disconnected = []
    for i,name in enumerate(parts):
        sizes = components(p for p,label in cells.items() if label[0]==i)
        if len(sizes)!=1:
            print('part',name,sizes)
            if not args.source:
                disconnected.append(name)
    assert not disconnected, disconnected
    if not args.source:
        assert np.ptp(xyz[:,2])==151
    assert len(components(cells))==1
    assert set(labels[:,0])==set(range(len(parts)))
    assert set(labels[:,1])==set(range(len(mats)))
    np.savez_compressed(out/'worker.npz',xyz=xyz,part=labels[:,0],material=labels[:,1],
                        parts=parts,materials=mats,
                        palette=[bpy.data.materials[m].diffuse_color[:] for m in mats])
    return cells,parts,mats


def surface(scene,cells,parts,mats):
    for o in list(scene.objects):
        if o.type=='MESH':
            bpy.data.objects.remove(o,do_unlink=True)
    for c in list(scene.collection.children):
        if not c.all_objects:
            bpy.data.collections.remove(c)
    # Store doubled corner positions so all vertex keys are integers.
    corners = []
    for d in dirs:
        normal = np.array(d)
        u = np.roll(normal,1)
        v = np.cross(normal,u)
        corners.append([tuple((normal+a*u+b*v).tolist())
                        for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
    total = 0
    for i,name in enumerate(parts):
        vertices, faces, indices = {}, [], []
        for (x,y,z),(owner,mat) in cells.items():
            if i!=owner:
                continue
            for q,offsets in zip(neighbors((x,y,z)),corners):
                if cells.get(q,(-1,))[0]==i:
                    continue
                faces.append([vertices.setdefault((2*x+a,2*y+b,2*z+c),len(vertices))
                              for a,b,c in offsets])
                indices.append(mat)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(np.array(list(vertices))*.5,[],faces)
        for m in mats:
            mesh.materials.append(bpy.data.materials[m])
        mesh.polygons.foreach_set('material_index',np.array(indices,dtype='i'))
        scene.collection.objects.link(bpy.data.objects.new(name,mesh))
        total += len(faces)
    print('quads',total)


def verify(path=None):
    with np.load(path or out/'worker.npz') as data:
        xyz, ids, colors = data['xyz'], data['part'], data['material']
        assert xyz.dtype.kind=='i' and len(np.unique(xyz,axis=0))==len(xyz)
        labels = dict(zip(map(tuple,xyz.tolist()),zip(ids.tolist(),colors.tolist())))
        for i,name in enumerate(data['parts']):
            mesh = bpy.context.scene.objects[str(name)].data
            assert [m.name for m in mesh.materials]==data['materials'].tolist()
            expected = {(p,d):mat for p,(owner,mat) in labels.items() if owner==i
                        for d,q in zip(dirs,neighbors(p)) if labels.get(q,(-1,))[0]!=i}
            for f in mesh.polygons:
                p = tuple(f.center-.5*f.normal)
                assert len(f.vertices)==4 and f.area==1
                assert expected.pop((p,tuple(f.normal)))==f.material_index
            assert not expected


if __name__ == '__main__':
    source = args.source.resolve() if args.source else out/'source.blend'
    target = out/'worker.blend'
    assert source!=target
    if not args.source:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.preferences.filepaths.save_version = 0
        runpy.run_path(str(here/'model.py'))
        studio(bpy.context.scene)
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    surface(scene,*sample(scene))
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(target))
    verify()
    print('Verified')
    if args.preview:
        preview('worker')
        bpy.ops.wm.open_mainfile(filepath=str(source))
        preview('source')
