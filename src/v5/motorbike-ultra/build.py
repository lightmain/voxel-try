"""Generate the three Ultra scenes from the reference proportions, in Blender."""
import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'build/v5/motorbike-ultra'
NAME = 'V5.1-motorbike-ultra'
sys.path[:0] = [str(HERE), str(HERE.parent / 'motorbike')]

import forge
import studio
import coachwork
import helm
import motor
import running
from coachwork import CELL

# Independent closed assemblies, in parent-first order. Bone Y follows the axle.
JOINTS = {
    'chassis': ('root', (0,0,38), (0,0,73), [3,4,5,11,12,13,14,15]),
    'steering': ('chassis', (0,-46,79), (0,-35.77,101), [1,2]),
    'front_wheel': ('steering', (0,-72.5,32.5), (15,-72.5,32.5), [7]),
    'swingarm': ('chassis', (0,22,43), (18,22,43), [9,10]),
    'rear_wheel': ('swingarm', (0,72.5,32.5), (18,72.5,32.5), [8]),
    'kickstand': ('chassis', (17,17,25), (25,17,25), [6]),
    'pannier.L': ('chassis', (21,73,68), (39,73,68), [16]),
    'pannier.R': ('chassis', (-21,73,68), (-39,73,68), [17]),
    'trunk.L': ('chassis', (11,76.5,88), (11,76.5,111), [18]),
    'trunk.R': ('chassis', (-11,76.5,88), (-11,76.5,111), [19]),
}
BONE = {part:name for name, (*_, ids) in JOINTS.items() for part in ids}


def save(path):
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.view_layer.update()


def screen_glass():
    """Tint rays consistently through stepped faces, without a second refracted image."""
    mat = bpy.data.materials['windshield']
    nt = mat.node_tree
    nt.nodes.clear()
    tint = nt.nodes.new('ShaderNodeBsdfTransparent')
    tint.inputs[0].default_value = (.76,.835,.90,1)
    tint.location = (-440,100)
    # A faint cool reflection only on camera rays, not a light source.
    path = nt.nodes.new('ShaderNodeLightPath')
    path.location = (-690,-110)
    highlight = nt.nodes.new('ShaderNodeEmission')
    highlight.inputs[0].default_value = (.068,.093,.127,1)
    highlight.location = (-440,-110)
    nt.links.new(path.outputs['Is Camera Ray'],highlight.inputs[1])
    combine = nt.nodes.new('ShaderNodeAddShader')
    combine.location = (-170,100)
    nt.links.new(tint.outputs[0],combine.inputs[0])
    nt.links.new(highlight.outputs[0],combine.inputs[1])
    nt.links.new(combine.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])


def source():
    sc = studio.reset()
    sc.name = NAME + ' | Source'
    forge.PAINTS.update({
        'yellow': ('ffba12', .19, .32), 'gold': ('da9210', .28, .35),
        'steel': ('535f70', .45, .36), 'slate': ('3f4958', .34, .42),
        'rubber': ('303137', .01, .57), 'sidewall': ('202126', .01, .59),
        'ivory': ('fff8e9', .12, .34), 'lamp': ('ffcd26', 0, .21, 12.0),
    })
    for assembly in (running, motor, helm, coachwork):
        assembly.build()
    screen_glass()
    model = forge.group(NAME)
    for col in list(sc.collection.children):
        if col == model:
            continue
        assert int(col.name[:2]) in BONE
        model.children.link(col)
        sc.collection.children.unlink(col)
        for obj in col.objects:
            obj['part'] = col.name
    studio.VIEWS.update({
        'Front': (0,1.2,160,(0,0,68)),
        'Side': (90,1.2,234,(0,0,68)),
        'Back': (180,1.2,160,(0,0,68)),
        'Overhead': (48,22,225,(0,0,62)),
        'RearIso': (-137,22,232,(0,0,66)),
        'CloseFront': (32,12,105,(0,-52,93)),
        'CloseEngine': (78,8,107,(7,-1,54)),
    })
    studio.setup()
    print_tree = bpy.data.node_groups['V5.1-motorbike | Print']
    print_tree.name = NAME + ' | Print'
    glow = next(n for n in print_tree.nodes if n.type=='GLARE')
    glow.inputs['Threshold'].default_value = 2.6
    glow.inputs['Strength'].default_value = 1.25
    glow.inputs['Size'].default_value = .41
    # Keep a continuous backdrop behind the translucent windscreen. Limit
    # the bright paper colour to the camera so the softboxes still model the paint.
    sc.render.film_transparent = False
    nt = sc.world.node_tree
    path = nt.nodes.new('ShaderNodeLightPath')
    path.location = (-700,0)
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.location = (-390,0)
    mix.inputs[1].default_value = (.225,.248,.29,1)
    mix.inputs[2].default_value = (2.86,2.72,2.43,1)
    nt.links.new(path.outputs['Is Camera Ray'],mix.inputs[0])
    bg = nt.nodes['Background']
    bg.inputs['Strength'].default_value = 1
    nt.links.new(mix.outputs[0],bg.inputs[0])
    sc.render.resolution_x, sc.render.resolution_y = 1600,1280
    sc.cycles.transparent_max_bounces = 24
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.region_3d.view_distance = 274
    save(OUT/(NAME+'-source.blend'))


def check_source(objects):
    """Check each evaluated solid and find disconnected groups before sampling."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    deps = bpy.context.evaluated_depsgraph_get()
    bounds, trees, errors = [], [], []
    for obj in objects:
        assert len(obj.data.materials)==1 and obj.active_material, obj.name
        bm = bmesh.new()
        bm.from_object(obj,deps)
        bm.transform(obj.matrix_world)
        bm.faces.ensure_lookup_table()
        tree = BVHTree.FromBMesh(bm)
        coords = np.array([v.co[:] for v in bm.verts])
        bounds.append([coords.min(0),coords.max(0)])
        trees.append(tree)
        if (not np.isfinite(coords).all() or bm.calc_volume(signed=True)<=0
            or any(not e.is_manifold or not e.is_contiguous for e in bm.edges)
            or any(f.calc_area()<1e-8 for f in bm.faces)
            or any(i<j and set(bm.faces[i].verts).isdisjoint(bm.faces[j].verts)
                   for i,j in tree.overlap(tree))):
            errors.append(obj.name)
        bm.free()
    low, high = np.array(bounds).transpose(1,0,2)
    links = [set() for ob in objects]
    for i, tree in enumerate(trees):
        touch = ((low[:i]<=high[i]+.001) & (high[:i]>=low[i]-.001)).all(1)
        for j in np.flatnonzero(touch):
            if tree.overlap(trees[j]):
                links[i].add(j)
                links[j].add(i)
    pending = set(range(len(objects)))
    groups = []
    while pending:
        stack = [pending.pop()]
        names = []
        while stack:
            i = stack.pop()
            names.append(objects[i].name)
            stack.extend(links[i] & pending)
            pending.difference_update(links[i])
        groups.append(names)
    groups.sort(key=len,reverse=True)
    result = dict(objects=len(objects), dimensions_cm=(high.max(0)-low.min(0)).round(3).tolist(),
                  errors=errors, isolated=groups[1:])
    print('Source:',result,flush=True)
    (OUT/'check.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    return result


def scale_to_cells():
    for obj in bpy.context.scene.objects:
        if obj.parent:
            continue
        obj.location = obj.location/CELL - Vector((0,0,.5))
        if obj.type=='MESH':
            obj.scale /= CELL
        elif obj.type=='LIGHT':
            obj.data.energy /= CELL**2
            obj.data.size /= CELL
            obj.data.size_y /= CELL
        elif obj.type=='CAMERA':
            obj.data.ortho_scale /= CELL
    bpy.context.scene.unit_settings.scale_length = .01*CELL
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            rv = area.spaces.active.region_3d
            rv.view_distance = 274/CELL
            rv.view_location = (0,0,68/CELL-.5)
    bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,help='Resample an edited source scene')
    parser.add_argument('--source-only',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    OUT.mkdir(parents=True,exist_ok=True)
    if args.source:
        bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()))
    else:
        source()
    objects = [o for o in bpy.data.collections[NAME].all_objects if o.type=='MESH']
    check = check_source(objects)
    assert not check['errors'] and not check['isolated'], 'Check source report'
    if args.source_only:
        return
    import grid
    scale_to_cells()
    data = grid.sample(objects,BONE)
    grid.export(data,JOINTS,BONE,NAME,OUT,save)


if __name__=='__main__':
    main()
