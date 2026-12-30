"""V5.3 (Route 2): split V2-ultra meshes into 18 segments, voxelize each
independently, bind to the V4.2 walking armature, and export the free-rotation
scene and data.

Run via Blender in background mode:
    blender --background --factory-startup --python-exit-code 1 \
        --python src/v5/v53/split_voxelize.py [-- --save-meshes] [--no-caps]
"""
import argparse
from collections import Counter
from itertools import product
import json
import os
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'build/v5/v53'

sys.path.insert(0, str(ROOT / 'src/v4'))
sys.path.insert(0, str(ROOT / 'src/v5'))
import parts as v5_parts
import voxels as v4_voxels

v2 = v4_voxels.ultra.v2
LAYERS = [0, 1, 4, 3, 4, 1, 4, 5, 5, 3, 4, 2, 3, 2, 3, 0, 4, 4, 3, 3]
THIN_PREFIXES = (
    'Air intake', 'Guard | reflective trim', 'Guard | yellow ID',
    'Guard | compression band', 'Suspension | thigh webbing',
    'Knee | upper strap', 'Knee | lower strap', 'Boot | toe stripe',
    'Status lamp', 'Position light', 'Topstitch', 'Clasp catch',
)
X_MID = 0.0001


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save-meshes', action='store_true',
                        help='Save split & capped meshes to build/v5/v53/split_meshes.blend')
    parser.add_argument('--no-caps', action='store_true',
                        help='Omit joint_caps() linings for an unlined comparison build')
    parser.add_argument('--tag', default='',
                        help='Optional suffix for output filenames (e.g. nocaps)')
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    return parser.parse_args(argv)


def segment_rules(col_id, tx):
    """Return list of (segment_name, planes) for a source object.

    Each plane is (plane_co, plane_no) where plane_no points toward the kept side.
    """
    if 0 <= col_id <= 4:
        return [('head', ())]
    if 5 <= col_id <= 7:
        return [('chest', ())]
    if col_id == 8:
        return [('pelvis', ())]
    if col_id in (9, 10):
        return [('pack', ())]
    if col_id == 11:
        return [
            ('upper_arm.L', (((0.0, 0.0, 95.5), (0.0, 0.0, 1.0)),)),
            ('forearm.L', (((0.0, 0.0, 95.5), (0.0, 0.0, -1.0)),)),
        ]
    if col_id == 12:
        return [('hand.L', ())]
    if col_id == 13:
        return [
            ('upper_arm.R', (((0.0, 0.0, 95.5), (0.0, 0.0, 1.0)),)),
            ('forearm.R', (((0.0, 0.0, 95.5), (0.0, 0.0, -1.0)),)),
        ]
    if col_id == 14:
        return [('hand.R', ())]
    if col_id == 15:
        return [
            ('pelvis', (((0.0, 0.0, 77.5), (0.0, 0.0, 1.0)),)),
            ('thigh.L', (
                ((X_MID, 0.0, 0.0), (1.0, 0.0, 0.0)),
                ((0.0, 0.0, 45.5), (0.0, 0.0, 1.0)),
                ((0.0, 0.0, 77.5), (0.0, 0.0, -1.0)),
            )),
            ('thigh.R', (
                ((X_MID, 0.0, 0.0), (-1.0, 0.0, 0.0)),
                ((0.0, 0.0, 45.5), (0.0, 0.0, 1.0)),
                ((0.0, 0.0, 77.5), (0.0, 0.0, -1.0)),
            )),
            ('shin.L', (
                ((X_MID, 0.0, 0.0), (1.0, 0.0, 0.0)),
                ((0.0, 0.0, 45.5), (0.0, 0.0, -1.0)),
            )),
            ('shin.R', (
                ((X_MID, 0.0, 0.0), (-1.0, 0.0, 0.0)),
                ((0.0, 0.0, 45.5), (0.0, 0.0, -1.0)),
            )),
        ]
    if col_id == 16:
        return [('thigh.L' if tx > 0 else 'thigh.R', ())]
    if col_id == 17:
        return [('kneepad.L' if tx > 0 else 'kneepad.R', ())]
    if col_id == 18:
        return [
            ('shin.R', (((0.0, 0.0, 15.5), (0.0, 0.0, 1.0)),)),
            ('foot.R', (((0.0, 0.0, 15.5), (0.0, 0.0, -1.0)),)),
        ]
    if col_id == 19:
        return [
            ('shin.L', (((0.0, 0.0, 15.5), (0.0, 0.0, 1.0)),)),
            ('foot.L', (((0.0, 0.0, 15.5), (0.0, 0.0, -1.0)),)),
        ]
    raise ValueError(f'Unexpected collection id {col_id}')


def is_thin_detail(obj_name):
    return 'reflective tape' in obj_name or obj_name.startswith(THIN_PREFIXES)


def clip_bmesh_once(src_bm, planes, shift=0.0):
    """Clip a copy of src_bm against all planes, cap, triangulate, and check manifold."""
    bm = src_bm.copy()
    cut_applied = False
    for plane_co, plane_no in planes:
        no = Vector(plane_no)
        co = Vector(plane_co) + no * shift
        dists = [(v.co - co).dot(no) for v in bm.verts]
        if not dists or max(dists) <= 1e-6:
            bm.free()
            return None, True
        if min(dists) >= -1e-6:
            continue
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(
            bm,
            geom=geom,
            dist=1e-5,
            plane_co=co,
            plane_no=no,
            use_snap_center=False,
            clear_inner=True,
            clear_outer=False,
        )
        # Cap open boundary loops created on the cut plane.
        boundary_edges = [e for e in bm.edges if e.is_boundary]
        if boundary_edges:
            bmesh.ops.edgeloop_fill(bm, edges=boundary_edges)
            remaining = [e for e in bm.edges if e.is_boundary]
            if remaining:
                bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=remaining)
        cut_applied = True
        if not bm.faces:
            bm.free()
            return None, True

    if not bm.faces:
        bm.free()
        return None, True

    if cut_applied:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    bm.edges.ensure_lookup_table()
    manifold = bool(bm.faces) and all(e.is_manifold for e in bm.edges)
    return bm, manifold


def clip_bmesh(src_bm, planes, obj_name, seg_name, retries_log):
    if not planes:
        bm = src_bm.copy()
        assert bm.faces and all(e.is_manifold for e in bm.edges), obj_name
        return bm

    for shift in (0.0, 0.001, -0.001, 0.002, -0.002, 0.005, -0.005):
        bm, ok = clip_bmesh_once(src_bm, planes, shift=shift)
        if ok:
            if shift != 0.0:
                retries_log.append((obj_name, seg_name, shift))
            return bm
        if bm is not None:
            bm.free()
    raise RuntimeError(f'Non-manifold mesh after plane clip: {obj_name} -> {seg_name}')


def inside_bmesh(bm, name):
    """Pair successive intersections of vertical rays with a closed world-space bmesh."""
    assert bm.faces and all(e.is_manifold for e in bm.edges), name
    tree = BVHTree.FromBMesh(bm)
    coords = np.array([v.co[:] for v in bm.verts])
    low = np.floor(coords.min(axis=0)).astype(int)
    high = np.ceil(coords.max(axis=0)).astype(int)
    for x, y in product(range(low[0], high[0] + 1), range(low[1], high[1] + 1)):
        for dx, dy in ((0.00017, 0.00031), (-0.00037, 0.00011), (0.00061, -0.00043)):
            z = low[2] - 1
            hits = []
            while True:
                hit = tree.ray_cast((x + dx, y + dy, z), (0, 0, 1))[0]
                if hit is None:
                    break
                hits.append(int(np.ceil(hit.z - 0.0001)))
                z = hit.z + 0.00005
            if len(hits) % 2 == 0:
                break
        assert len(hits) % 2 == 0, (name, x, y, hits)
        for a, b in zip(hits[::2], hits[1::2]):
            for k in range(a, b):
                yield int(x), int(y), k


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


def clean_segment_connectivity(seg_name, cells):
    """Clean isolated specks and reassign disconnected fragments within one segment."""
    loose = islands(cells)[1:]
    dropped = sum(map(len, loose))
    for group in loose:
        for p in group:
            del cells[p]
    fragments = []
    for part in sorted({v[0] for v in cells.values()}):
        fragments.extend(islands(p for p, v in cells.items() if v[0] == part)[1:])
    pending = set().union(*fragments)
    reassigned = len(pending)
    while fragments:
        count = len(pending)
        for group in fragments[:]:
            votes = Counter(
                cells[q][0]
                for p in group
                for q in v2.neighbors(p)
                if q in cells and q not in pending
            )
            if votes:
                part = min(votes, key=lambda k: (-votes[k], k))
                for p in group:
                    cells[p] = (part, cells[p][1])
                pending.difference_update(group)
                fragments.remove(group)
        assert len(pending) < count, f'Unable to reassign fragments in {seg_name}'
    assert len(islands(cells)) == 1, f'Segment {seg_name} is not 6-connected'
    return dropped, reassigned


def apply_segment_thin_details(cells, thin_items):
    """Transfer thin outer markings from this segment's clipped meshes onto its skin."""
    if not thin_items or not cells:
        return 0
    skin = [p for p in cells if any(q not in cells for q in v2.neighbors(p))]
    if not skin:
        return 0
    xyz = np.array(skin)
    best = {}
    recolored = 0
    for obj_name, mat_name, bm in thin_items:
        tree = BVHTree.FromBMesh(bm)
        coords = np.array([v.co[:] for v in bm.verts])
        radius = 0.84 if ('lamp' in obj_name or 'light' in obj_name) else 0.74
        near = ((xyz >= coords.min(0) - radius) & (xyz <= coords.max(0) + radius)).all(axis=1)
        for i in np.flatnonzero(near):
            p = skin[i]
            d = tree.find_nearest(p, radius)[3]
            if d is not None and d < best.get(p, radius):
                if p not in best:
                    recolored += 1
                best[p] = d
                cells[p] = (cells[p][0], mat_name)
    return recolored


def voxelize_segments(save_meshes=False):
    """Open V2-ultra.blend, scale to voxel grid, split into 18 segments, voxelize each."""
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'assets/v2/ultra/V2-ultra.blend'))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scale = 152 / 180
    scene.unit_settings.scale_length = 0.01 / scale
    for o in scene.objects:
        if not o.parent:
            o.location = o.location * scale - Vector((0, 0, 0.5))
        if o.type == 'LIGHT':
            o.data.energy *= scale ** 2
            o.data.size *= scale
            o.data.size_y *= scale
        if o.type == 'CAMERA':
            o.data.ortho_scale *= scale
    bpy.data.objects['V2-ultra'].scale = (scale,) * 3
    bpy.context.view_layer.update()

    graph = bpy.context.evaluated_depsgraph_get()
    objects = [o for o in bpy.data.collections['V2-ultra'].all_objects if o.type == 'MESH']

    def sort_key(o):
        col_id = int(o.users_collection[0].name[:2])
        return LAYERS[col_id], -float(np.prod(o.dimensions[:])), o.name

    segments = {}
    thin_by_seg = {}
    saved_meshes = {} if save_meshes else None
    retries_log = []

    for obj in sorted(objects, key=sort_key):
        col_name = obj.users_collection[0].name
        col_id = int(col_name[:2])
        tx = obj.matrix_world.translation.x
        part_name = col_name
        if col_name.startswith(('16 ', '17 ')):
            part_name += ' L' if tx > 0 else ' R'
        mat_name = obj.active_material.name

        src_bm = bmesh.new()
        src_bm.from_object(obj, graph)
        src_bm.transform(obj.matrix_world)

        rules = segment_rules(col_id, tx)
        for seg_name, planes in rules:
            clipped = clip_bmesh(src_bm, planes, obj.name, seg_name, retries_log)
            if clipped is None:
                continue
            seg_cells = segments.setdefault(seg_name, {})
            for p in inside_bmesh(clipped, f'{obj.name}@{seg_name}'):
                seg_cells[p] = (part_name, mat_name)
            if is_thin_detail(obj.name):
                thin_by_seg.setdefault(seg_name, []).append((obj.name, mat_name, clipped))
            elif save_meshes:
                saved_meshes.setdefault(seg_name, []).append((obj.name, mat_name, clipped))
            else:
                clipped.free()
            if save_meshes and is_thin_detail(obj.name):
                # Keep a reference in saved_meshes too; free after both uses.
                saved_meshes.setdefault(seg_name, []).append((obj.name, mat_name, clipped))

        src_bm.free()

    print(f'Split complete: {len(segments)} segments, {len(retries_log)} plane-shift retries')
    for item in retries_log:
        print('  retry:', item)

    seg_stats = {}
    for seg_name in sorted(segments):
        cells = segments[seg_name]
        dropped, reassigned = clean_segment_connectivity(seg_name, cells)
        recolored = apply_segment_thin_details(cells, thin_by_seg.get(seg_name, []))
        seg_stats[seg_name] = dict(
            raw_cells=len(cells),
            dropped=dropped,
            reassigned=reassigned,
            thin_recolored=recolored,
        )
        print(f'  {seg_name:<12} cells={len(cells):5} dropped={dropped:2} '
              f'reassigned={reassigned:2} thin={recolored:3}')

    if save_meshes:
        export_split_meshes(saved_meshes)

    # Free all remaining bmeshes.
    freed = set()
    for items in thin_by_seg.values():
        for _, _, bm in items:
            if id(bm) not in freed:
                freed.add(id(bm))
                bm.free()
    if saved_meshes is not None:
        for items in saved_meshes.values():
            for _, _, bm in items:
                if id(bm) not in freed:
                    freed.add(id(bm))
                    bm.free()

    return segments, seg_stats, retries_log


def export_split_meshes(saved_meshes):
    """Save the 18 groups of clipped & capped meshes for manual inspection."""
    scene = bpy.context.scene
    root_col = bpy.data.collections.new('V5.3 | Split meshes')
    scene.collection.children.link(root_col)
    # Remove original V2-ultra hierarchy so only split meshes remain.
    orig = bpy.data.collections['V2-ultra']
    for ob in list(orig.all_objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for col in list(orig.children):
        bpy.data.collections.remove(col)
    bpy.data.collections.remove(orig)

    for seg_name in sorted(saved_meshes):
        seg_col = bpy.data.collections.new(seg_name)
        root_col.children.link(seg_col)
        for obj_name, mat_name, bm in saved_meshes[seg_name]:
            mesh = bpy.data.meshes.new(f'{seg_name} | {obj_name}')
            bm.to_mesh(mesh)
            if mat_name in bpy.data.materials:
                mesh.materials.append(bpy.data.materials[mat_name])
            ob = bpy.data.objects.new(f'{seg_name} | {obj_name}', mesh)
            seg_col.objects.link(ob)

    path = OUT / 'split_meshes.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    print('Saved split meshes:', path)


def build_template_arrays(segments, use_caps=True):
    """Convert segment dicts into V5.1-compatible template arrays with unique per-segment cells."""
    with np.load(ROOT / 'assets/v5/V5.1-parts.npz') as ref:
        parts_list = ref['parts'].tolist()
        mats_list = ref['materials'].tolist()
        palette = ref['palette'].copy()
        ref_bones = ref['bones'].tolist()
        ref_xyz = ref['xyz']
        ref_bone = ref['bone']
        ref_cap = ref['cap']

    assert sorted(segments.keys()) == sorted(ref_bones), (
        sorted(segments.keys()), sorted(ref_bones)
    )

    cap_by_bone = {}
    if use_caps:
        for bone, p, label, color in v5_parts.joint_caps(mats_list):
            d = cap_by_bone.setdefault(bone, {})
            for coord in p.tolist():
                d[tuple(coord)] = (int(label), int(color))

    xyz_chunks, part_chunks, mat_chunks, bone_chunks, cap_chunks = [], [], [], [], []
    diff_table = {}

    for bone_idx, bone_name in enumerate(ref_bones):
        # Start with caps (cap=True), then let original segment voxels overwrite (cap=False).
        merged = {}
        for coord, (pid, mid) in cap_by_bone.get(bone_name, {}).items():
            merged[coord] = (pid, mid, True)
        for coord, (pname, mname) in segments[bone_name].items():
            pid = parts_list.index(pname)
            mid = mats_list.index(mname)
            merged[coord] = (pid, mid, False)

        coords = sorted(merged.keys())
        arr_xyz = np.array(coords, dtype='i')
        arr_part = np.array([merged[c][0] for c in coords], dtype='i')
        arr_mat = np.array([merged[c][1] for c in coords], dtype='i')
        arr_cap = np.array([merged[c][2] for c in coords], dtype=bool)
        arr_bone = np.full(len(coords), bone_idx, dtype='i')

        xyz_chunks.append(arr_xyz)
        part_chunks.append(arr_part)
        mat_chunks.append(arr_mat)
        bone_chunks.append(arr_bone)
        cap_chunks.append(arr_cap)

        # Compare against V5.1 unique coordinates for this segment.
        ref_sel = ref_bone == bone_idx
        ref_orig_coords = set(map(tuple, ref_xyz[ref_sel & ~ref_cap].tolist()))
        ref_all_coords = set(map(tuple, ref_xyz[ref_sel].tolist()))
        v53_orig_coords = set(segments[bone_name].keys())
        v53_all_coords = set(coords)
        diff_table[bone_name] = dict(
            v51_orig=len(ref_orig_coords),
            v53_orig=len(v53_orig_coords),
            delta_orig=len(v53_orig_coords) - len(ref_orig_coords),
            added_orig=len(v53_orig_coords - ref_orig_coords),
            removed_orig=len(ref_orig_coords - v53_orig_coords),
            v51_total=len(ref_all_coords),
            v53_total=len(v53_all_coords),
            delta_total=len(v53_all_coords) - len(ref_all_coords),
            caps_kept=int(arr_cap.sum()),
        )

    # Also compute total cross-segment overlap cells in rest pose.
    all_orig_counts = Counter()
    for seg_cells in segments.values():
        for coord in seg_cells:
            all_orig_counts[coord] += 1
    overlap_positions = sum(1 for c in all_orig_counts.values() if c > 1)
    overlap_extra_voxels = sum(c - 1 for c in all_orig_counts.values() if c > 1)

    print('\nSegment voxel count comparison vs V5.1 (unique cells per segment):')
    print(f'{"segment":<12} {"v51_orig":>8} {"v53_orig":>8} {"delta":>7} {"+add":>6} {"-rem":>6} {"v53_tot":>8} {"caps":>5}')
    for bone_name in ref_bones:
        r = diff_table[bone_name]
        print(f'{bone_name:<12} {r["v51_orig"]:8d} {r["v53_orig"]:8d} {r["delta_orig"]:+7d} '
              f'{r["added_orig"]:6d} {r["removed_orig"]:6d} {r["v53_total"]:8d} {r["caps_kept"]:5d}')
    print(f'Rest-pose cross-segment overlap (orig): {overlap_positions} positions, '
          f'+{overlap_extra_voxels} overlapping voxels')

    data = dict(
        parts=np.array(parts_list),
        materials=np.array(mats_list),
        palette=palette,
        xyz=np.concatenate(xyz_chunks),
        part=np.concatenate(part_chunks),
        material=np.concatenate(mat_chunks),
        cap=np.concatenate(cap_chunks),
        bones=np.array(ref_bones),
        bone=np.concatenate(bone_chunks),
    )
    overlap_info = dict(
        rest_overlap_positions=overlap_positions,
        rest_overlap_extra_voxels=overlap_extra_voxels,
        segments=diff_table,
    )
    return data, overlap_info


def assemble_and_export(data, tag=''):
    """Bind the 18 segment voxel meshes to V4.2 armature, ground feet, save & verify."""
    suffix = f'-{tag}' if tag else ''
    blend_path = OUT / f'V5.3{suffix}-parts.blend'
    npz_path = OUT / f'V5.3{suffix}-parts.npz'

    os.chdir(OUT)
    scene = v4_voxels.source()
    rig = bpy.data.objects['V4 | Worker']
    model = bpy.data.collections['V2-ultra']
    for ob in list(model.all_objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for col in list(model.children):
        bpy.data.collections.remove(col)
    model.name = f'V5.3{suffix} | Articulated voxels'
    scene.name = f'V5.3{suffix} | Rigid voxel parts'
    scene.unit_settings.scale_length = 0.01 / v4_voxels.scale
    for o in scene.objects:
        if o != rig:
            o.location = o.location * v4_voxels.scale - Vector((0, 0, 0.5))
            if o.type == 'LIGHT':
                o.data.energy *= v4_voxels.scale ** 2
                o.data.size *= v4_voxels.scale
                o.data.size_y *= v4_voxels.scale
            elif o.type == 'CAMERA':
                o.data.ortho_scale *= v4_voxels.scale

    scratch = bpy.data.scenes.new('Segment')
    scene.frame_set(1)
    objects = []
    for i, name in enumerate(data['bones'].tolist()):
        take = data['bone'] == i
        cells = {
            tuple(p): (0, c)
            for p, c in zip(data['xyz'][take].tolist(), data['material'][take].tolist())
        }
        v2.surface(scratch, cells, ['Voxel | ' + name], data['materials'].tolist())
        obj, = scratch.objects
        scratch.collection.objects.unlink(obj)
        model.objects.link(obj)
        b = rig.data.bones[name]
        obj.parent = rig
        obj.parent_type = 'BONE'
        obj.parent_bone = name
        obj.matrix_parent_inverse = (
            rig.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
        ).inverted()
        objects.append(obj)
    bpy.data.scenes.remove(scratch)

    scene.frame_set(1)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active.region_3d
            view.view_location = (0, 0, 74)
            view.view_distance = 242
    rig.select_set(False)

    for f in range(1, 26):
        scene.frame_set(f)
        for i, obj in enumerate(objects):
            if not obj.parent_bone.startswith('foot'):
                continue
            phase = (f - 1 + (12 if obj.parent_bone.endswith('R') else 0)) % 24
            obj.location = (0, 0, 0)
            bpy.context.view_layer.update()
            transform = np.array(obj.matrix_world)
            z = transform[2, :3]
            bottom = (data['xyz'][data['bone'] == i] @ z).min() + transform[2, 3] - 0.5 * np.abs(z).sum()
            target = -0.5 if phase <= 14 else max(-0.5, bottom)
            obj.location = Vector(z) * (target - bottom)
            obj.keyframe_insert('location', frame=f)

    matrices, joints = [], []
    for f in range(1, 26):
        scene.frame_set(f)
        matrices.append([np.array(obj.matrix_world) for obj in objects])
        joints.append([
            (rig.matrix_world @ rig.pose.bones[obj.parent_bone].head)[:]
            for obj in objects
        ])
    assert np.allclose(matrices[0], matrices[-1], atol=1e-4), 'Loop seam mismatch'

    np.savez_compressed(
        npz_path,
        **data,
        matrices=matrices[:-1],
        joints=joints[:-1],
        cell_cm=1 / v4_voxels.scale,
        fps=24,
    )
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)

    # Re-open and verify rigid matrices, orthogonality, and bone parenting.
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    for f, expected in enumerate(matrices, 1):
        scene.frame_set(f)
        for name, m in zip(data['bones'].tolist(), expected):
            obj = scene.objects['Voxel | ' + name]
            assert obj.parent_bone == name
            assert np.allclose(obj.matrix_world, m, atol=1e-4)
            assert np.allclose(m[:3, :3].T @ m[:3, :3], np.eye(3), atol=1e-5)
    print(f'Verified {blend_path.name} and {npz_path.name} ({len(data["bones"])} segments, 25 frames)')


def main():
    args = parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    os.chdir(OUT)

    segments, seg_stats, retries_log = voxelize_segments(save_meshes=args.save_meshes)
    use_caps = not args.no_caps
    tag = args.tag or ('nocaps' if args.no_caps else '')
    data, overlap_info = build_template_arrays(segments, use_caps=use_caps)

    summary_path = OUT / (f'split_summary-{tag}.json' if tag else 'split_summary.json')
    summary_path.write_text(
        json.dumps(
            dict(
                use_caps=use_caps,
                retries=[dict(obj=o, segment=s, shift=sh) for o, s, sh in retries_log],
                segment_voxelize=seg_stats,
                comparison_vs_v51=overlap_info,
            ),
            ensure_ascii=False,
            indent=2,
        ) + '\n',
        encoding='utf-8',
    )
    assemble_and_export(data, tag=tag)


if __name__ == '__main__':
    main()
