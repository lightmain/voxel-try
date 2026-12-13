"""Build the editable V2-ultra character with Blender's bundled Python."""
import argparse
import json
import os
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'build' / 'v2' / 'ultra'
BLEND = OUT / 'V2-ultra.blend'
sys.path.insert(0, str(HERE))

import arms
import head
import legs
import studio
import torso


def organize(scene):
    """Give the assemblies local pivots, separate from the studio."""
    def empty(title, parent, pos, collection):
        obj = bpy.data.objects.new(title, None)
        collection.objects.link(obj)
        obj.parent = parent
        obj.location = pos
        obj.empty_display_size = 2.0
        obj.empty_display_type = 'PLAIN_AXES'
        return obj

    model = bpy.data.collections.new('V2-ultra')
    scene.collection.children.link(model)
    master = empty('V2-ultra',None,(0,0,0),model)
    master.empty_display_size = 9
    groups = [
        ('Head', [1,2,3,4], (0,-.5,149)),
        ('Jacket', [5], (0,0,108)),
        ('Harness', [6], (0,0,132)),
        ('Chest unit', [7], (0,-11,130)),
        ('Utility belt', [8], (0,0,107)),
        ('Backpack', [9,10], (0,10,131)),
        ('Left sleeve', [11], (16,0,138)),
        ('Left glove', [12], (27,-2,94)),
        ('Right sleeve', [13], (-16,0,138)),
        ('Right glove', [14], (-27,-2,94)),
        ('Trousers', [15], (0,0,103)),
        ('Tools', [16], (0,0,83)),
        ('Knee protectors', [17], (0,0,55)),
        ('Right boot', [18], (-12.5,3.4,23)),
        ('Left boot', [19], (12.5,3.4,23)),
    ]
    original = sorted(scene.collection.children, key=lambda c:c.name)
    for title, ids, pos in groups:
        pivot = empty(title,master,pos,model)
        for col in original:
            if col == model or int(col.name[:2]) not in ids:
                continue
            model.children.link(col)
            scene.collection.children.unlink(col)
            for obj in col.objects:
                obj.parent = pivot
                obj.location -= Vector(pos)
    bpy.context.view_layer.update()


def check():
    """Inspect evaluated mesh geometry and detect any floating components."""
    objects = [o for o in bpy.data.collections['V2-ultra'].all_objects if o.type == 'MESH']
    deps = bpy.context.evaluated_depsgraph_get()
    bvhs, bounds, errors, materials = [], [], {}, set()
    raw = evaluated = vertices = 0
    for obj in objects:
        raw += len(obj.data.polygons)
        if not obj.active_material:
            raise ValueError(f'Missing material on {obj.name}')
        materials.add(obj.active_material.name)
        bm = bmesh.new()
        bm.from_object(obj,deps)
        bm.transform(obj.matrix_world)
        bm.faces.ensure_lookup_table()
        evaluated += len(bm.faces)
        vertices += len(bm.verts)
        coords = np.array([v.co[:] for v in bm.verts])
        bounds.append((coords.min(axis=0), coords.max(axis=0)))
        tree = BVHTree.FromBMesh(bm)
        bvhs.append(tree)
        problems = []
        if not np.isfinite(coords).all() or bm.calc_volume(signed=True) <= 0:
            problems.append('invalid volume or coordinates')
        if any(not e.is_manifold or not e.is_contiguous for e in bm.edges):
            problems.append('open or inconsistent surface')
        if any(f.calc_area() < 1e-8 for f in bm.faces):
            problems.append('degenerate faces')
        if any(i<j and set(bm.faces[i].verts).isdisjoint(bm.faces[j].verts)
               for i,j in tree.overlap(tree)):
            problems.append('self-intersection')
        if problems:
            errors[obj.name] = problems
        bm.free()
    low, high = np.array(bounds).transpose((1,0,2))
    links = [set() for _ in objects]
    for i, tree in enumerate(bvhs):
        candidates = ((low[:i] <= high[i]) & (high[:i] >= low[i])).all(axis=1)
        for j in np.flatnonzero(candidates):
            if tree.overlap(bvhs[j]):
                links[i].add(j)
                links[j].add(i)
    remaining = set(range(len(objects)))
    components = []
    while remaining:
        stack = [remaining.pop()]
        names = []
        while stack:
            index = stack.pop()
            names.append(objects[index].name)
            for j in links[index] & remaining:
                remaining.remove(j)
                stack.append(j)
        components.append(names)
    dimensions = high.max(axis=0) - low.min(axis=0)
    report = dict(meshes=len(objects), materials=len(materials), dimensions_cm=dimensions.tolist(),
                  original_polygons=raw, evaluated_vertices=vertices, evaluated_polygons=evaluated,
                  contact_groups=sorted([len(c) for c in components], reverse=True), errors=errors)
    print('V2-ultra', report, flush=True)
    (OUT/'check.json').write_text(json.dumps(report,indent=2), encoding='utf8')
    if errors or len(components)!=1 or abs(dimensions[2]-180)>.1:
        raise ValueError((errors, sorted(components,key=len,reverse=True)[1:]))


def portable():
    """Simplify Blender-only node graphs in memory for the optional GLB copy."""
    model = bpy.data.collections['V2-ultra']
    bpy.ops.object.select_all(action='DESELECT')
    for obj in model.all_objects:
        obj.select_set(True)
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        shader = mat.node_tree.nodes.get('Principled BSDF')
        if not shader:
            continue
        for key in ('Base Color','Normal','Roughness','Emission Color'):
            for link in list(shader.inputs[key].links):
                mat.node_tree.links.remove(link)
        if mat.name.startswith('Amber /'):
            shader.inputs['Emission Color'].default_value = mat.diffuse_color
    # glTF uses metres. Scale the master, retaining local pivots and object names.
    bpy.context.scene.unit_settings.scale_length = 1
    bpy.data.objects['V2-ultra'].scale = (.01,)*3
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=str(OUT/'V2-ultra.glb'), export_format='GLB',
                              use_selection=True, export_apply=True, export_animations=False,
                              export_lights=False, export_cameras=False)


def proof():
    """Render the four reference angles and assemble the sheet from their pixels."""
    studio.accelerate()
    w,h = 720,1600
    names = ('Front','Side','Back','Overhead')
    for name in names:
        studio.render(OUT/(name+'.png'),name,w,h,28)
    sheet_from_views(names,w,h)
    studio.render(OUT/'portrait.png','Portrait',1360,1560,40)
    studio.render(OUT/'full.png','Full',1100,1800,32)


def sheet_from_views(names,w,h):
    # Keep the same 8-bit sRGB encoding as the rendered files.
    sheet = np.empty((h,w*4,4),np.float32)
    for k, name in enumerate(names):
        im = bpy.data.images.load(str(OUT/(name+'.png')))
        tile = np.empty((h,w,4),np.float32)
        im.pixels.foreach_get(tile.ravel())
        sheet[:,w*k:w*(k+1),:] = tile
        bpy.data.images.remove(im)
    image = bpy.data.images.new('V2-ultra views',width=w*4,height=h,float_buffer=False,alpha=False)
    image.pixels.foreach_set(sheet.ravel())
    image.file_format = 'PNG'
    image.filepath_raw = str(OUT/'views.png')
    image.save()
    bpy.data.images.remove(image)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--preview',action='store_true')
    parser.add_argument('--glb',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    OUT.mkdir(parents=True,exist_ok=True)
    os.chdir(OUT)
    scene = studio.reset()
    head.build()
    arms.build()
    legs.build()
    torso.build()
    organize(scene)
    studio.finishes()
    studio.setup()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    check()
    if args.glb:
        portable()
        bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    if args.preview:
        proof()


if __name__ == '__main__':
    main()
