"""Stage 2: Whole-model solid voxelization for V5.1-motorbike (V2-ultra / V5.1 route 1).

Reads `V5.1-motorbike-source.blend`, scales by `SCALE = 152/180` (matching V5.1 worker
cell_cm = 1.1842 cm), fills closed solids via `src/v2/build.py`'s vertical raycast
sampler `inside()`, resolves overlaps by `(layer, -volume, name)`, cleans connectivity,
transfers thin outer markings/lamps via BVHTree, exports `V5.1-motorbike.npz` and
`V5.1-motorbike.blend` (per-part culled quad meshes), and verifies after reopening.
"""
import argparse
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'build/v5/motorbike'
SOURCE = OUT / 'V5.1-motorbike-source.blend'
NPZ = OUT / 'V5.1-motorbike.npz'
BLEND = OUT / 'V5.1-motorbike.blend'

# Reuse the repository's original V2 solid sampler & surface builder directly.
_spec = spec_from_file_location('v2_build', ROOT / 'src/v2/build.py')
v2 = module_from_spec(_spec)
_spec.loader.exec_module(v2)
v2.out = OUT

sys.path.insert(0, str(HERE))
from specs import CELL_CM, SCALE
import studio

# Layer priority per collection number (01..20): outer accessories win over inner supports.
# Within the same layer, smaller bounding-box volume wins (details beat bulky shells).
LAYERS = {
    1:  3,  # Front wheel (wins over nothing critical; fork beats axle overlap)
    2:  3,  # Rear wheel
    3:  0,  # Frame & cradle (innermost skeleton)
    4:  1,  # Engine & cooling
    5:  2,  # Exhaust
    6:  2,  # Swingarm & drive
    7:  2,  # Rear shocks
    8:  4,  # Kickstand
    9:  3,  # Fuel tank
    10: 3,  # Seat
    11: 4,  # Side panels
    12: 4,  # Tail & lights
    13: 4,  # Front forks & clamps (cleanly beats wheel axle overlap)
    14: 4,  # Front fender
    15: 5,  # Headlight & fairing (outermost front)
    16: 5,  # Windshield & dash
    17: 5,  # Handlebars & mirrors
    18: 5,  # Top case
    19: 5,  # Pannier L
    20: 5,  # Pannier R
}


def islands(points):
    pending = set(points)
    groups = []
    while pending:
        stack = [pending.pop()]
        group = set(stack)
        while stack:
            for q in v2.neighbors(stack.pop()):
                if q in pending:
                    pending.remove(q)
                    stack.append(q)
                    group.add(q)
        groups.append(group)
    return sorted(groups, key=lambda g: (-len(g), min(g)))


def _part_bone(part_name):
    cid = int(part_name[:2])
    return {
        1: 'front_wheel', 2: 'rear_wheel', 6: 'swingarm', 8: 'kickstand',
        13: 'steering', 14: 'steering', 15: 'steering', 16: 'steering', 17: 'steering',
        18: 'top_case', 19: 'pannier.L', 20: 'pannier.R',
    }.get(cid, 'chassis')


def connected(cells):
    """Discard tiny isolated specks; reassign cut-off part fragments to touching neighbors."""
    loose = islands(cells)[1:]
    n_loose = sum(map(len, loose))
    print('Isolated voxels:', n_loose, [len(g) for g in loose[:10]], flush=True)
    if n_loose >= 250:
        sample_pts = [(len(g), min(g), cells[min(g)]) for g in loose[:10]]
        raise AssertionError(f'Too many isolated voxels ({n_loose}): {sample_pts}')
    for grp in loose:
        for p in grp:
            del cells[p]

    fragments = []
    for part in sorted({v[0] for v in cells.values()}):
        part_islands = islands(p for p, v in cells.items() if v[0] == part)
        if len(part_islands) > 1:
            print(f'  Part fragments [{part}]: {[len(g) for g in part_islands]}', flush=True)
            fragments.extend(part_islands[1:])
    pending = set().union(*fragments) if fragments else set()
    print('Reassigned voxels:', len(pending), flush=True)
    while fragments:
        before = len(pending)
        for grp in fragments[:]:
            votes = Counter(
                cells[q][0]
                for p in grp
                for q in v2.neighbors(p)
                if q in cells and q not in pending
            )
            if votes:
                old_part = cells[next(iter(grp))][0]
                old_bone = _part_bone(old_part)
                # Prefer a touching neighbor belonging to the same V5.1 rigid segment
                # so internal frame necks never leak onto steering or removable luggage.
                same_bone = {k: v for k, v in votes.items() if _part_bone(k) == old_bone}
                pool = same_bone or votes
                winner = min(pool, key=lambda k: (-pool[k], k))
                if len(grp) >= 100:
                    print(f'    Reassigned {len(grp):>4} vox from [{old_part}] -> [{winner}]', flush=True)
                for p in grp:
                    cells[p] = (winner, cells[p][1])
                pending.difference_update(grp)
                fragments.remove(grp)
        assert len(pending) < before, f'Stuck reassigning {len(pending)} voxels'


def thin_details(cells, objects, graph):
    """Transfer thin outer decals, vents, and mirrors onto exposed surface voxels."""
    skin = [p for p in cells if any(q not in cells for q in v2.neighbors(p))]
    xyz = np.array(skin, dtype=np.float64)
    best = {}
    # Lamps handled explicitly by stamp_graphics() with crisp 1-voxel bezels.
    exact_lamps = (
        'Lamp | headlight', 'Lamp | fog', 'Lamp | aux lamp', 'Lamp | side marker',
        'Lamp | engine bar', 'Lamp | taillight', 'Lamp | rear signal',
    )
    for o in objects:
        if o.type != 'MESH':
            continue
        if o.name.startswith(exact_lamps):
            continue
        is_lamp = o.name.startswith('Lamp |')
        is_decal = o.name.startswith('Decal |')
        if not (is_lamp or is_decal):
            continue
        bm = bmesh.new()
        bm.from_object(o, graph)
        bm.transform(o.matrix_world)
        tree = BVHTree.FromBMesh(bm)
        coords = np.array([v.co[:] for v in bm.verts])
        bm.free()
        radius = 0.58 if is_lamp else 0.56
        near = ((xyz >= coords.min(0) - radius) & (xyz <= coords.max(0) + radius)).all(axis=1)
        mat_name = o.active_material.name
        bias = -0.05 if is_lamp else 0.0
        for i in np.flatnonzero(near):
            p = skin[i]
            d = tree.find_nearest(p, radius)[3]
            if d is not None:
                score = d + bias
                if score < best.get(p, 1e9):
                    best[p] = score
                    cells[p] = (cells[p][0], mat_name)


def _outer_face(cells, part_prefix, axis, sign, u_range, v_range):
    """Return dict[(u, v)] = (x, y, z) of the outermost exposed voxel in a projected patch.

    axis=0 -> face normal ±X, (u, v) = (y, z)
    axis=1 -> face normal ±Y, (u, v) = (x, z)
    axis=2 -> face normal ±Z, (u, v) = (x, y)
    """
    u0, u1 = u_range
    v0, v1 = v_range
    best = {}
    for p, (part, _) in cells.items():
        if not part.startswith(part_prefix):
            continue
        if axis == 0:
            w, u, v = p
        elif axis == 1:
            u, w, v = p
        else:
            u, v, w = p
        if u0 <= u <= u1 and v0 <= v <= v1:
            if axis == 0 and sign * w < 0:
                continue
            key = (u, v)
            prev = best.get(key)
            if prev is None or (w > prev[0] if sign > 0 else w < prev[0]):
                best[key] = (w, p)
    return {k: vp[1] for k, vp in best.items()}


def _stamp_bitmap(cells, face, u_center, v_center, rows, cmap, flip_u=False):
    """Stamp a top-down ASCII bitmap centered on (u_center, v_center) onto `face` voxels."""
    h = len(rows)
    w = len(rows[0])
    v_top = v_center + h // 2
    u_left = u_center - w // 2
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            mat = cmap.get(ch)
            if mat is None:
                continue
            cc = (w - 1 - c) if flip_u else c
            p = face.get((u_left + cc, v_top - r))
            if p is not None:
                cells[p] = (cells[p][0], mat)


def _cm_v(x_cm, y_cm, z_cm):
    return (int(round(x_cm * SCALE)), int(round(y_cm * SCALE)), int(round(z_cm * SCALE - 0.5)))


def stamp_graphics(cells):
    """Stamp razor-sharp 1-voxel LEDs, bezels, and industrial stencils without altering occupancy."""
    # 1. Headlight 2x3 LED matrix + dark gun bezel (-Y face)
    cx, _, cz = _cm_v(0.0, -66.0, 91.8)
    face = _outer_face(cells, '15 ', 1, -1, (cx - 8, cx + 8), (cz - 5, cz + 5))
    # Exact symmetric 15-wide x 9-tall headlight grid: 3 columns (4, 3, 4) x 2 rows (3, 3)
    hl = [
        'GGGGGGGGGGGGGGG',
        'GLLLLOLLLOLLLLG',
        'GLLLLOLLLOLLLLG',
        'GLLLLOLLLOLLLLG',
        'GOOOOOOOOOOOOOG',
        'GLLLLOLLLOLLLLG',
        'GLLLLOLLLOLLLLG',
        'GLLLLOLLLOLLLLG',
        'GGGGGGGGGGGGGGG',
    ]
    _stamp_bitmap(cells, face, cx, cz, hl, {'G': 'gun', 'O': 'ochre', 'L': 'lamp'})

    # 2. Front fog lamps, upper aux lamps (-Y face), and side markers (±X face)
    for s in (-1, 1):
        # Fog lamp (center x=±20.0, z=92.8)
        fx, _, fz = _cm_v(s * 20.0, -61.5, 92.8)
        ff = _outer_face(cells, '15 ', 1, -1, (fx - 3, fx + 3), (fz - 3, fz + 3))
        _stamp_bitmap(cells, ff, fx, fz, [
            'GGGGG',
            'GAAAG',
            'GAAAG',
            'GAAAG',
            'GGGGG',
        ], {'G': 'gun', 'A': 'amber'})
        # Upper aux lamp (center x=±20.0, z=102.2)
        ax, _, az = _cm_v(s * 20.0, -58.0, 102.2)
        af = _outer_face(cells, '15 ', 1, -1, (ax - 3, ax + 3), (az - 3, az + 3))
        _stamp_bitmap(cells, af, ax, az, [
            'GGGGG',
            'GAAAG',
            'GAAAG',
            'GGGGG',
        ], {'G': 'gun', 'A': 'amber'})
        # Side marker on ivory cheek pod (±X face, y=-57.5, z=88.2)
        _, my, mz = _cm_v(s * 25.0, -57.5, 88.2)
        mf = _outer_face(cells, '15 ', 0, s, (my - 3, my + 3), (mz - 3, mz + 3))
        _stamp_bitmap(cells, mf, my, mz, [
            'GGGG',
            'GAAG',
            'GAAG',
            'GGGG',
        ], {'G': 'gun', 'A': 'amber'})

    # 3. Engine dual glowing horizontal amber bars (both sides ±X, y=-10.5, z=43.5)
    for s in (-1, 1):
        _, ey, ez = _cm_v(s * 19.8, -10.5, 43.5)
        ef = _outer_face(cells, '04 ', 0, s, (ey - 7, ey + 7), (ez - 6, ez + 6))
        _stamp_bitmap(cells, ef, ey, ez, [
            'GGGGGGGGGGG',
            'GOOOOOOOOOG',
            'GLLLLLLLLLG',
            'GOOOOOOOOOG',
            'GGGGGGGGGGG',
            'GOOOOOOOOOG',
            'GLLLLLLLLLG',
            'GOOOOOOOOOG',
            'GGGGGGGGGGG',
        ], {'G': 'gun', 'O': 'ochre', 'L': 'lamp'})

    # 4. Taillight & flanking amber rear turn signals (+Y face)
    tx, _, tz = _cm_v(0.0, 102.0, 78.5)
    tf = _outer_face(cells, '12 ', 1, 1, (tx - 7, tx + 7), (tz - 4, tz + 4))
    _stamp_bitmap(cells, tf, tx, tz, [
        'GGGGGGGGGGGGG',
        'GRTTTTRTTTTRG',
        'GRTTTTRTTTTRG',
        'GRTTTTRTTTTRG',
        'GGGGGGGGGGGGG',
    ], {'G': 'gun', 'R': 'reflector', 'T': 'tail'})
    for s in (-1, 1):
        rx_v, _, rz_v = _cm_v(s * 14.8, 100.8, 76.8)
        rf = _outer_face(cells, '12 ', 1, 1, (rx_v - 3, rx_v + 3), (rz_v - 2, rz_v + 2))
        _stamp_bitmap(cells, rf, rx_v, rz_v, [
            'GGGGG',
            'GAAAG',
            'GAAAG',
            'GGGGG',
        ], {'G': 'gun', 'A': 'amber'})

    # 5. Pannier outer side faces: diagonal hazard stripes + twin-square yellow emblem
    for s, pref in ((1, '19 '), (-1, '20 ')):
        _, py, pz = _cm_v(s * 34.5, 73.0, 69.5)
        pf = _outer_face(cells, pref, 0, s, (py - 8, py + 8), (pz - 7, pz + 9))
        # Diagonal hazard bar at z = pz + 6..7
        hz = _cm_v(0.0, 73.0, 77.3)[2]
        _stamp_bitmap(cells, pf, py, hz, [
            'GYYGYYGYYGYYG',
            'YGYYGYYGYYGYY',
        ], {'G': 'gun', 'Y': 'yellow'})
        # Twin hollow square yellow emblem at z = 67.0
        ez_p = _cm_v(0.0, 73.0, 67.0)[2]
        _stamp_bitmap(cells, pf, py, ez_p, [
            'YYYYYYYYY',
            'YSSSYSSSY',
            'YSSSYSSSY',
            'YYYYYYYYY',
        ], {'Y': 'yellow', 'S': 'slate'})

        # Front (-Y) and rear (+Y) end faces: crisp yellow lid tab + yellow 'H' stencil
        px_c = _cm_v(s * 26.8, 73.0, 69.5)[0]
        for sy in (-1, 1):
            ef_p = _outer_face(cells, pref, 1, sy, (px_c - 4, px_c + 4), (pz - 8, pz + 10))
            lz_p = _cm_v(0.0, 73.0, 78.6)[2]
            _stamp_bitmap(cells, ef_p, px_c, lz_p, [
                'YYYYY',
                'YYYYY',
                'YYGYY',
            ], {'Y': 'yellow', 'G': 'gun'})
            hz_p = _cm_v(0.0, 73.0, 66.8)[2]
            _stamp_bitmap(cells, ef_p, px_c, hz_p, [
                'Y.S.Y',
                'Y.S.Y',
                'YYYYY',
                'Y.S.Y',
                'YYYYY',
            ], {'Y': 'yellow', 'S': 'gun'})

    # 6. Top case side stencil logo (±X) and rear handle (+Y)
    for s in (-1, 1):
        _, ty_c, tz_c = _cm_v(s * 21.0, 77.0, 99.8)
        tcf = _outer_face(cells, '18 ', 0, s, (ty_c - 5, ty_c + 5), (tz_c - 4, tz_c + 4))
        _stamp_bitmap(cells, tcf, ty_c, tz_c, [
            '..G..G.',
            'GGGG..G',
            '..G..G.',
            '..GGGG.',
        ], {'G': 'gun'}, flip_u=(s < 0))
    _, _, htz = _cm_v(0.0, 97.0, 99.5)
    tcb = _outer_face(cells, '18 ', 1, 1, (-6, 6), (htz - 2, htz + 2))
    _stamp_bitmap(cells, tcb, 0, htz, [
        'GGGGGGGGG',
        'GSSSSSSSG',
        '..GGGGG..',
    ], {'G': 'slate', 'S': 'gun'})

    # 7. Fuel tank side industrial stencil glyphs (±X, y=-13.8, z=89.8)
    for s in (-1, 1):
        _, ky, kz = _cm_v(s * 16.0, -13.8, 89.8)
        kf = _outer_face(cells, '09 ', 0, s, (ky - 10, ky + 10), (kz - 3, kz + 3))
        _stamp_bitmap(cells, kf, ky, kz, [
            'GG.GGG.GGG.G...GG.',
            'G..G.G.G.G.GG..G..',
            'GG.GGG..GG..G..GGG',
        ], {'G': 'gun'})


def sample():
    graph = bpy.context.evaluated_depsgraph_get()
    cells = {}
    objects = [o for o in bpy.data.collections['V5.1-motorbike'].all_objects if o.type == 'MESH']

    def order(o):
        col_id = int(o.users_collection[0].name[:2])
        is_detail = 1 if o.name.startswith(('Decal |', 'Lamp |')) else 0
        # Keep non-decal solids first so thin decals don't poke bumps before thin_details()
        return is_detail, LAYERS[col_id], -float(np.prod(o.dimensions[:])), o.name

    for obj in sorted(objects, key=order):
        if obj.name.startswith(('Decal |', 'Lamp |')):
            # Decals and exact lamps are painted onto exposed surface voxels without inflating silhouette
            continue
        col_name = obj.users_collection[0].name
        col_id = int(col_name[:2])
        if col_id in (7, 11):
            col_name += ' L' if obj.matrix_world.translation.x > 0 else ' R'
        mat = obj.active_material.name
        for p in v2.inside(obj, graph):
            cells[p] = (col_name, mat)

    # Shift so minimum z voxel center is exactly 0 (if rounding differs by ±1)
    z_min = min(p[2] for p in cells)
    if z_min != 0:
        print(f'Shifting voxel Z by {-z_min} so lowest layer center is 0', flush=True)
        cells = {(x, y, z - z_min): v for (x, y, z), v in cells.items()}

    connected(cells)
    thin_details(cells, objects, graph)
    stamp_graphics(cells)

    parts = sorted({v[0] for v in cells.values()})
    mats = sorted({v[1] for v in cells.values()})
    indexed = {p: (parts.index(k), mats.index(m)) for p, (k, m) in sorted(cells.items())}
    xyz = np.array(list(indexed), dtype=np.int32)
    labels = np.array(list(indexed.values()), dtype=np.int32)

    print(
        f'Voxel grid: {len(indexed):,} cells | min={xyz.min(0).tolist()} max={xyz.max(0).tolist()} '
        f'| span={(np.ptp(xyz, axis=0) + 1).tolist()} | {len(parts)} parts | {len(mats)} mats',
        flush=True,
    )
    assert xyz[:, 2].min() == 0, f'Expected z_min=0, got {xyz[:, 2].min()}'
    assert len(v2.components(indexed)) == 1, 'Whole bike is not 6-connected!'
    for i, pname in enumerate(parts):
        comps = v2.components(p for p, v in indexed.items() if v[0] == i)
        assert len(comps) == 1, f'Part {pname} has {len(comps)} components: {comps}'
    # Check ground contact parts
    ground_parts = sorted({parts[labels[i, 0]] for i in np.flatnonzero(xyz[:, 2] == 0)})
    print('Ground contact (z=0) parts:', ground_parts, flush=True)
    for gp in ground_parts:
        assert gp.startswith(('01 ', '02 ', '08 ')), f'Unexpected ground contact part: {gp}'

    # Per-part voxel counts
    counts = Counter(parts[i] for i in labels[:, 0])
    for pname in parts:
        print(f'  {pname:<26}: {counts[pname]:>6,}', flush=True)

    np.savez_compressed(
        NPZ,
        xyz=xyz,
        part=labels[:, 0],
        material=labels[:, 1],
        parts=parts,
        materials=mats,
        palette=[bpy.data.materials[m].diffuse_color[:] for m in mats],
        cell_cm=CELL_CM,
    )
    return indexed, parts, mats


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=SOURCE)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    OUT.mkdir(parents=True, exist_ok=True)
    os.chdir(OUT)

    bpy.ops.wm.open_mainfile(filepath=str(args.source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = 'V5.1-motorbike | Voxels'
    scene.unit_settings.scale_length = 0.01 / SCALE
    scene.unit_settings.length_unit = 'CENTIMETERS'

    for o in scene.objects:
        if not o.parent:
            o.location = o.location * SCALE - Vector((0.0, 0.0, 0.5))
        if o.type == 'LIGHT':
            o.data.energy *= SCALE ** 2
            o.data.size *= SCALE
            o.data.size_y *= SCALE
        elif o.type == 'CAMERA':
            o.data.ortho_scale *= SCALE
    # Keep studio ground shadow catcher directly at z = -0.52 (bottom face of z=0 voxels is -0.5)
    gnd = bpy.data.objects.get('Ground')
    if gnd:
        gnd.location.z = -0.48
    bpy.data.objects['V5.1-motorbike'].scale = (SCALE, SCALE, SCALE)
    bpy.context.view_layer.update()

    data = sample()
    for obj in list(scene.objects):
        if obj.type == 'EMPTY':
            bpy.data.objects.remove(obj, do_unlink=True)
    v2.surface(scene, *data)

    # Restore ground shadow catcher (v2.surface removes all mesh objects!)
    gcol = bpy.data.collections.get('Studio | Ground')
    if gcol is None:
        gcol = bpy.data.collections.new('Studio | Ground')
        scene.collection.children.link(gcol)
    gmesh = bpy.data.meshes.new('Ground')
    gmesh.from_pydata(
        [(-12000, -12000, -0.52), (12000, -12000, -0.52),
         (12000, 12000, -0.52), (-12000, 12000, -0.52)],
        [],
        [(0, 1, 2, 3)],
    )
    gmat = bpy.data.materials.get('Studio paper')
    if gmat:
        gmesh.materials.append(gmat)
    ground = bpy.data.objects.new('Ground', gmesh)
    ground.is_shadow_catcher = True
    gcol.objects.link(ground)
    ground.hide_set(True)

    # Link voxel part objects under a clean collection
    vcol = bpy.data.collections.new('V5.1-motorbike | Voxels')
    scene.collection.children.link(vcol)
    for pname in data[1]:
        ob = bpy.data.objects[pname]
        scene.collection.objects.unlink(ob)
        vcol.objects.link(ob)

    for screen in bpy.data.screens:
        for area_ui in screen.areas:
            if area_ui.type == 'VIEW_3D':
                rv = area_ui.spaces.active.region_3d
                rv.view_location = (0.0, 0.0, 68.0 * SCALE - 0.5)
                rv.view_distance = 320.0 * SCALE

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    v2.verify(NPZ)
    print('Verified V5.1-motorbike.blend & V5.1-motorbike.npz against exact quad faces!', flush=True)


if __name__ == '__main__':
    main()
