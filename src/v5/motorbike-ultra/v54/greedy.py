"""Build V5.4 greedy display meshes from the shipped volumes. Run in Blender."""
import argparse
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import resample as ride
from surface_nodes import node

SOURCE = ride.ROOT / 'assets/v5/motorbike-ultra/v54'
OUT = ride.DIRECTORY / 'greedy'
MASK = 'Voxel edge masks'
UV = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype='i4')


def rectangles(points, materials):
    """Scan each plane across columns first, then extend equal runs down rows."""
    origin = points.min(0) - 1
    ijk = points - origin
    volume = np.zeros(ijk.max(0) + 2, dtype='i4')
    volume[tuple(ijk.T)] = materials + 1
    assert np.count_nonzero(volume) == len(points)
    for axis in range(3):
        slabs = np.moveaxis(volume, axis, 0)
        row, col = [k for k in range(3) if k != axis]
        for sign in (-1, 1):
            exposed = np.where(np.roll(slabs, -sign, axis=0) == 0, slabs, 0)
            for plane, y, x in np.argwhere(exposed).tolist():
                grid = exposed[plane]
                m = grid[y, x]
                if not m:
                    continue
                right = x + 1
                while grid[y, right] == m:
                    right += 1
                end = y + 1
                while (grid[end, x:right] == m).all():
                    end += 1
                grid[y:end, x:right] = 0
                start = origin.copy()
                start[axis] += plane
                start[row] += y
                start[col] += x
                yield (*start, axis, sign, col, row, right-x, end-y, m-1)


def pack(groups):
    """Pack one texel per original face in height-sorted rows."""
    sizes = np.concatenate([g[:, 7:9] for g in groups])
    side = 1
    while side < sizes.max() or side**2 < np.prod(sizes, axis=1).sum():
        side *= 2
    order = np.argsort(-sizes[:, 1], kind='stable')
    offsets = np.empty_like(sizes)
    while True:
        x = y = bottom = 0
        for index in order:
            w, h = sizes[index]
            if x + w > side:
                x, y = 0, bottom
            offsets[index] = x, y
            bottom = max(bottom, y+h)
            x += w
        if bottom <= side:
            break
        side *= 2
    return np.zeros((side, side, 4), dtype='f'), np.split(
        offsets, np.cumsum(list(map(len, groups)))[:-1])


def expand(sizes):
    """Enumerate unit cells in each rectangle, with local column and row."""
    areas = np.prod(sizes, axis=1)
    ids = np.repeat(np.arange(len(sizes)), areas)
    offset = np.arange(len(ids)) - (np.cumsum(areas)-areas)[ids]
    y, x = np.divmod(offset, sizes[ids, 0])
    return ids, x, y


def build_mesh(obj, rect, offset, atlas, names):
    axes = np.eye(3, dtype='i4')
    normal = axes[rect[:, 3]] * rect[:, 4:5]
    u, v = axes[rect[:, 5]], axes[rect[:, 6]]
    sizes = rect[:, 7:9]
    # Use the same corner order in geometry and texture space.
    uv = sizes[:, None, :] * UV
    flip = (np.cross(u, v) * normal).sum(1) < 0
    uv[flip] = uv[flip, ::-1]
    base = rect[:, :3] + .5*(normal-u-v)
    corners = (base[:, None] + u[:, None]*uv[:, :, :1] + v[:, None]*uv[:, :, 1:])
    verts, ids = np.unique(corners.reshape(-1, 3), axis=0, return_inverse=True)
    mesh = bpy.data.meshes.new('Greedy | '+obj.name)
    mesh.from_pydata(verts.tolist(), [], ids.reshape(-1, 4).tolist())
    slots, indices = np.unique(rect[:, 9], return_inverse=True)
    for m in slots:
        mesh.materials.append(bpy.data.materials[names[m]])
    mesh.polygons.foreach_set('material_index', indices.astype('i4'))
    coords = (uv+offset[:, None])/len(atlas)
    mesh.uv_layers.new(name='Cell').uv.foreach_set('vector', coords.astype('f').ravel())
    mesh.update()
    old = obj.data
    obj.data = mesh
    if not old.users:
        bpy.data.meshes.remove(old)

    # The old edge shader used four corner attributes per unit face.
    # A side is convex iff the adjacent voxel in that direction is absent.
    face, x, y = expand(sizes)
    p = rect[face, :3] + u[face]*x[:, None] + v[face]*y[:, None]
    tx, ty = offset[face].T
    return p, u[face], v[face], tx+x, ty+y


def paint(atlas, points, p, u, v, tx, ty):
    origin = points.min(0)-1
    q = points-origin
    occupied = np.zeros(q.max(0)+2, bool)
    occupied[tuple(q.T)] = True
    for channel, step in enumerate((-u, u, -v, v)):
        atlas[ty, tx, channel] = occupied[tuple((p-origin+step).T)]


def tile_coords(tree, coord, side):
    link = tree.links.new
    scale = node(tree, 'VectorMath', -2200)
    scale.operation = 'SCALE'
    scale.inputs['Scale'].default_value = side
    link(coord, scale.inputs[0])
    fract = node(tree, 'VectorMath', -1980)
    fract.operation = 'FRACTION'
    link(scale.outputs[0], fract.inputs[0])
    return fract.outputs[0]


def shaders(atlas):
    image = bpy.data.images.new(MASK, width=len(atlas), height=len(atlas), alpha=True)
    image.colorspace_settings.name = 'Non-Color'
    image.alpha_mode = 'CHANNEL_PACKED'
    image.pixels.foreach_set(atlas.ravel())
    image.update()
    image.pack()
    cell = bpy.data.node_groups['Cell edge']
    coord = next(n for n in cell.nodes if n.type == 'TEX_COORD')
    coord.location.x = -2450
    target = coord.outputs['UV'].links[0].to_socket
    cell.links.new(tile_coords(cell, coord.outputs['UV'], len(atlas)), target)

    tree = bpy.data.node_groups['Outer edges']
    link = tree.links.new
    curve = next(n for n in tree.nodes if n.type == 'MAP_RANGE')
    for n in list(tree.nodes):
        if n.type in ('VERTEX_COLOR', 'SEPARATE_COLOR', 'MATH'):
            tree.nodes.remove(n)
    uv = node(tree, 'TexCoord', -2450)
    tex = node(tree, 'TexImage', -2020, -300)
    tex.image = image
    tex.interpolation = 'Closest'
    link(uv.outputs['UV'], tex.inputs[0])
    masks = node(tree, 'SeparateColor', -1660, -360)
    link(tex.outputs[0], masks.inputs[0])
    split = node(tree, 'SeparateXYZ', -1720, 220)
    link(tile_coords(tree, uv.outputs['UV'], len(atlas)), split.inputs[0])

    def math(op, a, b, x, y):
        n = node(tree, 'Math', x, y)
        n.operation = op
        if a is None:
            n.inputs[0].default_value = 1.
        else:
            link(a, n.inputs[0])
        link(b, n.inputs[1])
        return n.outputs[0]

    distances = []
    for k, mask in enumerate([*masks.outputs[:3], tex.outputs['Alpha']]):
        d = split.outputs[k//2]
        y = 440-280*k
        if k % 2:
            d = math('SUBTRACT', None, d, -1430, y)
        distances.append(math('MAXIMUM', mask, d, -1190, y))
    a, b, c, d = distances
    du = math('MINIMUM', a, b, -960, 260)
    dv = math('MINIMUM', c, d, -960, -260)
    link(math('MINIMUM', du, dv, -720, 0), curve.inputs[0])


def verify_mesh(obj, points, materials, atlas, names):
    """Expand the saved geometry back onto the grid and match every exposed face."""
    mesh = obj.data
    n = len(mesh.polygons)
    mesh.calc_loop_triangles()
    assert len(mesh.loop_triangles) == 2*n and len(mesh.loops) == 4*n
    assert all(len(f.vertices) == 4 for f in mesh.polygons)
    verts = np.empty((len(mesh.vertices), 3), 'f')
    loops = np.empty(4*n, 'i4')
    slots = np.empty(n, 'i4')
    uv = np.empty((n, 4, 2), 'f')
    mesh.vertices.foreach_get('co', verts.ravel())
    mesh.loops.foreach_get('vertex_index', loops)
    mesh.polygons.foreach_get('material_index', slots)
    mesh.uv_layers['Cell'].uv.foreach_get('vector', uv.ravel())
    uv *= len(atlas)
    assert np.all(uv == np.rint(uv))
    uv = uv.astype('i4')
    faces = verts[loops].reshape(n, 4, 3)
    normal = np.cross(faces[:, 1]-faces[:, 0], faces[:, 3]-faces[:, 0])
    offset = uv.min(1)
    sizes = np.ptp(uv, axis=1)
    assert np.all(sizes > 0) and np.all(np.abs(normal).sum(1) == sizes.prod(1))
    normal = np.sign(normal).astype('i4')
    order = np.arange(n)
    def at(x, y):
        mask = ((uv-offset[:, None]) == sizes[:, None]*[x, y]).all(2)
        assert np.all(mask.sum(1) == 1)
        return faces[order, mask.argmax(1)]
    base = at(0, 0)
    u = (at(1, 0)-base)/sizes[:, :1]
    v = (at(0, 1)-base)/sizes[:, 1:]
    assert np.array_equal(at(1, 1), base+u*sizes[:, :1]+v*sizes[:, 1:])
    assert np.all((abs(u).sum(1)==1) & (abs(v).sum(1)==1))
    face, x, y = expand(sizes)
    centers = base[face]+u[face]*(x[:, None]+.5)+v[face]*(y[:, None]+.5)
    p = centers-.5*normal[face]
    assert np.all(p == np.rint(p))
    origin = points.min(0)-1
    q = points-origin
    vol = np.zeros(q.max(0)+2, 'i4')
    vol[tuple(q.T)] = materials+1
    p = p.astype('i4')-origin
    assert np.all(p > 0) and np.all(p < np.array(vol.shape)-1)
    ids = np.array([names.index(m.name) for m in mesh.materials])[slots[face]]
    assert np.array_equal(vol[tuple(p.T)], ids+1)
    assert not vol[tuple((p+normal[face]).T)].any()
    keys = np.ravel_multi_index(tuple(p.T), vol.shape)*6
    keys += 2*abs(normal[face]).argmax(1)+(normal[face].sum(1)>0)
    count = sum(np.count_nonzero(np.diff(vol != 0, axis=k)) for k in range(3))
    assert len(keys) == len(np.unique(keys)) == count
    tx, ty = offset[face].T
    masks = atlas[ty+y, tx+x]
    for k, step in enumerate((-u, u, -v, v)):
        assert np.array_equal(masks[:, k], vol[tuple((p+step[face].astype(int)).T)] != 0), (obj.name, k)
    return np.array([count, n, len(mesh.loop_triangles)])


def merge_scene(data, path):
    """Replace unit faces in an open, unmerged scene, then save and reopen."""
    names = data['materials'].tolist()
    groups = [np.asarray(list(rectangles(p, m)), dtype='i4')
              for obj, p, m in ride.segments(data)]
    atlas, offsets = pack(groups)
    for (obj, p, _), rect, offset in zip(ride.segments(data), groups, offsets, strict=True):
        paint(atlas, p, *build_mesh(obj, rect, offset, atlas, names))
    shaders(atlas)
    scene = bpy.context.scene
    scene.name = path.stem
    scene.render.filepath = '//frames/'+path.stem+'-'
    ride.save(path)


def verify_scene(data, path):
    names = data['materials'].tolist()
    cavities = ride.checks.cavities(data)
    print('Sealed air cells / unit faces:', cavities, 'total',
          tuple(map(sum, zip(*cavities.values()))) if cavities else (0, 0))

    image = bpy.data.images[MASK]
    assert image.packed_file
    atlas = np.empty((*image.size, 4), 'f')
    image.pixels.foreach_get(atlas.ravel())
    stats = {k:np.zeros(3, 'i8') for k in ('Bike', 'Rider')}
    for name, (obj, p, m) in zip(data['bones'], ride.segments(data), strict=True):
        stats[name.split(' / ')[0]] += verify_mesh(obj, p, m, atlas, names)
    print(int(data['voxels_per_tile']), 'unit faces / merged faces / triangles:', stats, 'total', sum(stats.values()), flush=True)
    for key, value in ride.animation(data).items():
        assert np.allclose(value, data[key], atol=1e-5, rtol=0), key
    ride.checks.check_motion(data, ride.TEMPLATE, np.array(ride.basis(data['cell_cm'])))
    print('Verified', path.name, flush=True)
    return stats


def process(level, check_only):
    stem = f'V5.4-motorbike-ultra-{level}'
    path = OUT/(stem+'-greedy.blend')
    with np.load(SOURCE/(stem+'.npz')) as saved:
        data = dict(saved)
    if check_only:
        bpy.ops.wm.open_mainfile(filepath=str(path))
    else:
        bpy.ops.wm.open_mainfile(filepath=str(SOURCE/(stem+'.blend')))
        merge_scene(data, path)
    verify_scene(data, path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--levels', type=int, nargs='+', default=(64, 32, 16), choices=(64, 32, 16))
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    OUT.mkdir(parents=True, exist_ok=True)
    for level in args.levels:
        process(level, args.check_only)
