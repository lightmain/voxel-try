"""Blender background script. Read worker_v2.blend and its matching NPZ, write a new scene."""
from pathlib import Path
import json
import bpy
import numpy as np

import sys

repo = Path(__file__).resolve().parents[2]
output = repo / 'build' / 'v1'
output.mkdir(parents=True, exist_ok=True)
generated = '--' in sys.argv and '--generated' in sys.argv[sys.argv.index('--') + 1:]
root = output if generated else repo / 'assets' / 'v1'
source = root / 'worker_v2.blend'
target = output / ('worker_v3_generated.blend' if generated else 'worker_v3.blend')
if not source.is_file() or not (root / 'worker_v2.npz').is_file():
    raise FileNotFoundError(f'Missing worker_v2.blend or worker_v2.npz in {root}')
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
engine = scene.render.engine
with np.load(root / 'worker_v2.npz', allow_pickle=False) as data:
    xyz = data['xyz'].astype(np.int32)
    parts = data['parts'].tolist()
    colors = data['palette'].tolist()
    finishes, finish_ids = np.unique(data['finish'], return_inverse=True)
    finishes = finishes.tolist()
    ids = dict(part_id=data['part'], color_id=data['color'], finish_id=finish_ids)
assert len(np.unique(xyz, axis=0)) == len(xyz)
palette = [m.name for m in bpy.data.materials]
mat_ids = np.empty(len(xyz), dtype=np.int32)

def read(items, prop, width, dtype=np.float32):
    values = np.empty(len(items)*width, dtype=dtype)
    items.foreach_get(prop, values)
    return values.reshape(len(items), width)

def surface(mesh):
    verts = read(mesh.vertices, 'co', 3)
    loops = read(mesh.loops, 'vertex_index', 1, np.int32).reshape(-1,4)
    uv = read(mesh.uv_layers.active.uv, 'vector', 2).reshape(-1,4,2)
    mi = read(mesh.polygons, 'material_index', 1, np.int32).ravel()
    return verts[loops], uv, mi, [m.name for m in mesh.materials]

# Select the original oriented quads so each face keeps the exact UV winding.
expected = {}
before = after = 0
for index, name in enumerate(parts):
    obj = scene.objects[name]
    assert obj.matrix_world == obj.matrix_world.Identity(4) and not obj.modifiers
    old = obj.data
    quads, uv, mi, slots = surface(old)
    mask = ids['part_id'] == index
    cells = xyz[mask]
    assert len(quads) == 6*len(cells)
    before += len(quads)
    assert np.all(mi.reshape(-1,6) == mi[::6,None])
    mat_ids[mask] = np.array([palette.index(m) for m in slots])[mi[::6]]
    delta = quads.reshape(-1,6,4,3) - cells[:,None,None,:]
    assert np.all(np.abs(delta)==0.5)
    directions = (2*delta.mean(axis=2)).astype(np.int32)
    assert (np.abs(directions).sum(axis=2)==1).all()
    assert np.all(directions==directions[0]) and len(np.unique(directions[0],axis=0))==6
    # One-cell padding permits all six neighbour tests including boundary cells.
    pos = cells - cells.min(axis=0) + 1
    solid = np.zeros(np.ptp(cells,axis=0)+3, dtype=bool)
    solid[tuple(pos.T)] = True
    keep = ~solid[tuple((pos[:,None,:]+directions).reshape(-1,3).T)]
    faces = quads[keep]
    coords, indices = np.unique(faces.reshape(-1,3), axis=0, return_inverse=True)
    mesh = bpy.data.meshes.new(name+' | Surface')
    mesh.from_pydata(coords.tolist(), [], indices.reshape(-1,4).tolist())
    for m in old.materials:
        mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',mi[keep])
    layer = mesh.uv_layers.new(name=old.uv_layers.active.name,do_init=False)
    layer.uv.foreach_set('vector',uv[keep].ravel())
    mesh.update()
    assert not mesh.validate()
    obj.data = mesh
    if not old.users:
        bpy.data.meshes.remove(old)
    expected[name] = faces, uv[keep], mi[keep], slots
    after += len(faces)

ids['material_id'] = mat_ids
tables = dict(parts=parts, colors=colors, finishes=finishes, materials=palette)
hidden = bpy.data.collections.new('Voxel source | hidden')
scene.collection.children.link(hidden)
points = bpy.data.meshes.new('Voxel centers')
points.from_pydata(xyz.tolist(), [], [])
for key, values in ids.items():
    attr = points.attributes.new(key,'INT','POINT')
    attr.data.foreach_set('value',values.astype(np.int32))
points.update()
raw = bpy.data.objects.new('Voxel data | one vertex per cell', points)
hidden.objects.link(raw)
raw['lookup_json'] = json.dumps(tables)
raw['unit'] = 1
raw['note'] = 'Static source. Point order matches worker_v2.npz. Mesh edits do not update this copy.'
hidden.hide_render = hidden.hide_viewport = True
raw.hide_render = raw.hide_viewport = True
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(target))
scene = bpy.context.scene
assert scene.render.engine == engine
raw = scene.objects['Voxel data | one vertex per cell']
assert raw.hide_render and raw.hide_viewport and json.loads(raw['lookup_json'])==tables
assert np.array_equal(read(raw.data.vertices,'co',3),xyz)
for key, values in ids.items():
    assert np.array_equal(read(raw.data.attributes[key].data,'value',1,np.int32).ravel(),values)
count = 0
for name, original in expected.items():
    mesh = scene.objects[name].data
    count += len(mesh.vertices)
    for actual, reference in zip(surface(mesh),original):
        assert np.array_equal(actual,reference), name
    assert not any(p.use_smooth for p in mesh.polygons)
print('Verified',engine,len(parts),'parts',len(xyz),'voxels',before,'->',after,'quads',count,'surface vertices')
print('Bytes',source.stat().st_size,'->',target.stat().st_size)
