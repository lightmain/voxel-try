"""Re-surface the saved Ultra ride without reposing or rebuilding its meshes."""
import csv
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import NAME, OUT, ROOT, save, scale_to_cells, studio
from finishes import FINISHES, rider_finish
from render import sheet
from ride import PREFIX
import bike_finishes
import grid
import surface_nodes as nodes

ASSETS = ROOT / 'assets/v5/motorbike-ultra'
RIDE = ASSETS / (NAME+'-ride.blend')
TARGET = OUT / (NAME+'-ride-materials.blend')


def classify(data):
    """Recover the winning solid before part connectivity fixes lose its name."""
    bpy.ops.wm.open_mainfile(filepath=str(ASSETS / (NAME+'-source.blend')))
    scale_to_cells()
    objects = [o for o in bpy.data.collections[NAME].all_objects if o.type == 'MESH']

    def label(obj):
        color = obj.active_material.name
        return bike_finishes.finish(int(obj['part'][:2]), obj.name, color), color

    bike = grid.sample_solids(objects, label)
    colors = [m.split(' / ')[:2] for m in data['materials'].tolist()]
    parts = [int(p.split(' / ')[1][:2]) for p in data['parts'].tolist()]
    keys = []
    for p, m, part in zip(data['xyz'].tolist(), data['material'].tolist(), data['part'].tolist()):
        assembly, color = colors[m]
        if assembly == 'Bike':
            role, original = bike.pop(tuple(p))
            assert original == color, (p, original, color)
        else:
            role = rider_finish(parts[part], color, p[2])
        keys.append((assembly, role, color))
    assert not bike
    table = sorted(set(keys))
    index = {key: i for i, key in enumerate(table)}
    return table, np.array([index[k] for k in keys], dtype=data['material'].dtype)


def segments(data):
    """Face centres are in rest space. Caps precede original cells, which win ties."""
    for i, bone in enumerate(data['bones'].tolist()):
        assembly, name = bone.split(' / ')
        obj = bpy.data.objects[(PREFIX if assembly == 'Rider' else '')+name]
        rows = np.flatnonzero(data['bone'] == i)
        cells = dict(zip(map(tuple, data['xyz'][rows].tolist()), rows.tolist()))
        mesh = obj.data
        indices = np.fromiter((cells[tuple(f.center - .5*f.normal)] for f in mesh.polygons),
                              dtype=np.int32, count=len(mesh.polygons))
        yield mesh, cells, indices


def original_materials(data, scene):
    """Use each model's own slot order, regardless of Blender's duplicate suffixes."""
    original = {}
    for assembly, name in [('Bike', 'chassis'), ('Rider', PREFIX+'head')]:
        slots = scene.objects[name].data.materials
        indices = [i for i, m in enumerate(data['materials']) if m.startswith(assembly+' / ')]
        assert len(indices) == len(slots)
        for i, mat in zip(indices, slots):
            color = data['materials'][i].split(' / ')[1]
            assert mat.name.split(' / ')[0].removesuffix('.001') == color
            original[assembly, color] = mat
    return original


def apply(data, table, ids):
    bpy.ops.wm.open_mainfile(filepath=str(RIDE))
    scene = bpy.context.scene
    scene.name = NAME+' | Ride materials'
    scene.render.filepath = '//frames/ride-materials-'
    scene.frame_set(1)
    original = original_materials(data, scene)
    old_ids = {m: i for i, m in enumerate(original.values())}
    edges = nodes.edge_normal()
    patterns = {k: nodes.grain_group(k, edges) for k in nodes.GRAIN}
    materials = [nodes.material(k, original[k[0], k[2]], edges, patterns) for k in table]
    faces = np.zeros(len(table), dtype=int)
    for mesh, cells, rows in segments(data):
        old = np.empty(len(rows), np.int32)
        mesh.polygons.foreach_get('material_index', old)
        expected = data['material'][rows]
        slots = np.array([old_ids[m] for m in mesh.materials])
        assert np.array_equal(slots[old], expected), mesh.name
        nodes.edge_distances(mesh, cells)
        used, local, counts = np.unique(ids[rows], return_inverse=True, return_counts=True)
        faces[used] += counts
        mesh.materials.clear()
        for i in used:
            mesh.materials.append(materials[i])
        mesh.polygons.foreach_set('material_index', local.astype(np.int32))
        mesh.update()
    for mat, count in zip(materials, faces):
        if not count:
            mat.use_fake_user = True
    result = dict(data, material=ids, materials=np.array([m.name for m in materials]),
                  palette=np.array([m.diffuse_color[:] for m in materials]))
    np.savez_compressed(TARGET.with_suffix('.npz'), **result)
    report(table, ids, faces, original, materials)
    save(TARGET)
    return faces


def verify(data, faces):
    with np.load(TARGET.with_suffix('.npz')) as saved:
        result = dict(saved)
    for key in data.keys() - {'material', 'materials', 'palette'}:
        assert np.array_equal(result[key], data[key]), key
    names = result['materials'].tolist()
    assert np.array_equal(np.unique(result['material']), np.arange(len(names)))
    assert np.allclose([bpy.data.materials[n].diffuse_color[:] for n in names], result['palette'])
    counts = np.zeros(len(names), dtype=int)
    for mesh, _, rows in segments(result):
        assert all(len(f.vertices) == 4 and f.area == 1 for f in mesh.polygons)
        slots = np.array([names.index(m.name) for m in mesh.materials])
        local = np.empty(len(rows), np.int32)
        mesh.polygons.foreach_get('material_index', local)
        expected = result['material'][rows]
        assert np.array_equal(slots[local], expected), mesh.name
        counts += np.bincount(expected, minlength=len(names))
        assert mesh.color_attributes[nodes.EDGE].domain == 'CORNER'
    assert np.array_equal(counts, faces)
    scene = bpy.context.scene
    objects = [scene.objects[n.replace('Bike / ', '').replace('Rider / ', PREFIX)]
               for n in result['bones'].tolist()]
    frames = result['matrices']
    assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, len(frames), result['fps'])
    for i in range(len(frames)+1):
        scene.frame_set(i+1)
        actual = np.array([np.array(o.matrix_world) for o in objects])
        assert np.allclose(actual, frames[i % len(frames)], atol=1e-4), i+1
    scene.frame_set(1)
    print('Verified cells, faces, materials, segments and frames:',
          len(result['xyz']), sum(faces), len(names), len(objects), len(frames), flush=True)


def report(table, ids, faces, original, materials):
    def hexcolor(mat):
        rgb = np.array(mat.diffuse_color[:3])
        srgb = np.where(rgb > .0031308, 1.055*rgb**(1/2.4)-.055, 12.92*rgb)
        return '#'+bytes(np.rint(np.clip(srgb, 0, 1)*255).astype(np.uint8)).hex().upper()

    with TARGET.with_suffix('.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        rows = csv.writer(stream)
        rows.writerow(['材质编号', 'Blender 材质名', '表面用途', '体素数', '显示面数',
                       '原底色', '新底色', '原金属度', '原基础粗糙度', '原自发光强度',
                       '新金属度', '新基础粗糙度', '透明亮层权重', '绒毛光泽权重', '新自发光强度', '纹理'])
        for i, (key, n, f) in enumerate(zip(table, np.bincount(ids), faces)):
            spec = FINISHES[key[1]]
            mat = original[key[0], key[2]]
            bs = mat.node_tree.nodes.get('Principled BSDF')
            before = [round(bs.inputs[p].default_value, 3)
                      for p in ('Metallic', 'Roughness', 'Emission Strength')] if bs else ['']*3
            values = [spec.metal, spec.rough, spec.coat, spec.sheen, spec.glow, spec.grain]
            if key[1] == 'glass':
                values = [''] * 5 + ['透明透射']
            rows.writerow([i, materials[i].name, spec.label, n, f, hexcolor(mat),
                           hexcolor(materials[i]), *before, *values])


def preview():
    directory = OUT / 'preview'
    directory.mkdir(exist_ok=True)
    for version, blend in [('before', RIDE), ('after', TARGET)]:
        bpy.ops.wm.open_mainfile(filepath=str(blend))
        scene = bpy.context.scene
        scene.frame_set(1)
        studio.accelerate()
        scene.render.use_persistent_data = True
        if version == 'after':
            studio.render(directory/'ride-materials.png', 'Overhead', 1440, 1320, 36)
            scene.frame_set(35)
            studio.render(directory/'ride-materials-rear.png', 'RearIso', 1440, 1320, 36)
            scene.frame_set(1)
        for name, azimuth, elevation, size, center in [
                ('gear', 48, 15, 78, (0, -2, 116)),
                ('wheel', 59, 17, 75, (0, -54, 31)),
                ('tank', 65, 25, 62, (8, -10, 71))]:
            cam = studio.camera(name, azimuth, elevation, size, center)
            studio.render(directory/f'{name}-{version}.png', cam.name, 864, 816, 36)
    for name in ('gear', 'wheel', 'tank'):
        sheet([directory/f'{name}-{v}.png' for v in ('before', 'after')],
              directory/f'compare-{name}.png')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with np.load(RIDE.with_suffix('.npz')) as saved:
        data = dict(saved)
    table, ids = classify(data)
    faces = apply(data, table, ids)
    verify(data, faces)
    if '--preview' in sys.argv:
        preview()


if __name__ == '__main__':
    main()
