"""Standalone verification of V5.1-motorbike.npz and V5.1-motorbike-parts.npz.

Runs with pure NumPy (no SciPy required), matching the repository's `measure.py`
integrity checks for static integer-grid and V5.1 articulated-parts datasets.
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'build/v5/motorbike'
VOX_NPZ = OUT / 'V5.1-motorbike.npz'
PARTS_NPZ = OUT / 'V5.1-motorbike-parts.npz'
METRICS = OUT / 'metrics.json'


def check(cond, msg):
    if not cond:
        raise ValueError(msg)


def count_components(xyz):
    pts = set(map(tuple, xyz.tolist()))
    sizes = []
    while pts:
        stack = [pts.pop()]
        sz = 0
        while stack:
            x, y, z = stack.pop()
            sz += 1
            for q in ((x - 1, y, z), (x + 1, y, z), (x, y - 1, z),
                      (x, y + 1, z), (x, y, z - 1), (x, y, z + 1)):
                if q in pts:
                    pts.remove(q)
                    stack.append(q)
        sizes.append(sz)
    return sorted(sizes, reverse=True)


def verify():
    with np.load(VOX_NPZ, allow_pickle=False) as d:
        xyz = d['xyz']
        part = d['part']
        mat = d['material']
        parts = d['parts'].tolist()
        mats = d['materials'].tolist()
        palette = d['palette']
        cell_cm = float(d['cell_cm'])

    check(xyz.ndim == 2 and xyz.shape[1] == 3 and xyz.dtype.kind in 'iu', 'xyz must be integer Nx3')
    check(len(np.unique(xyz, axis=0)) == len(xyz), 'duplicate integer voxel coordinates')
    check(np.isfinite(cell_cm) and abs(cell_cm - 180.0 / 152.0) < 1e-6, f'unexpected cell_cm {cell_cm}')
    check(part.min() >= 0 and part.max() < len(parts), 'part index out of range')
    check(mat.min() >= 0 and mat.max() < len(mats), 'material index out of range')
    check(palette.shape == (len(mats), 4) and np.isfinite(palette).all(), 'invalid palette')
    check(int(xyz[:, 2].min()) == 0, f'expected z_min=0, got {xyz[:, 2].min()}')

    comps = count_components(xyz)
    check(len(comps) == 1, f'full bike has {len(comps)} 6-connected components: {comps[:10]}')
    part_stats = {}
    for i, name in enumerate(parts):
        sub = xyz[part == i]
        check(len(sub) > 0, f'empty part {name}')
        pc = count_components(sub)
        check(len(pc) == 1, f'part {name} disconnected: {pc}')
        part_stats[name] = int(len(sub))

    ground_idx = np.flatnonzero(xyz[:, 2] == 0)
    ground_counts = {
        parts[i]: int(np.count_nonzero(part[ground_idx] == i))
        for i in range(len(parts))
        if np.any(part[ground_idx] == i)
    }

    # Count per-part culled quads
    grid = np.zeros(np.ptp(xyz, axis=0) + 3, dtype=np.int32)
    origin = xyz.min(axis=0) - 1
    idx = tuple((xyz - origin).T)
    grid[idx] = part + 1
    culled_quads = 0
    exposed_quads = 0
    for axis in range(3):
        for step in (-1, 1):
            shifted = np.roll(grid, step, axis=axis)[idx]
            culled_quads += int(np.count_nonzero(shifted != (part + 1)))
            exposed_quads += int(np.count_nonzero(shifted == 0))

    # Verify V5.1-motorbike-parts.npz
    with np.load(PARTS_NPZ, allow_pickle=False) as pd:
        req = {'parts', 'materials', 'palette', 'xyz', 'part', 'material', 'cap',
               'bones', 'bone', 'matrices', 'joints', 'cell_cm', 'fps'}
        check(req.issubset(set(pd.files)), f'missing keys in parts npz: {req - set(pd.files)}')
        pxyz, pcap, pbone = pd['xyz'], pd['cap'], pd['bone']
        bones = pd['bones'].tolist()
        matrices = pd['matrices']
        joints = pd['joints']
        check(pd['parts'].tolist() == parts, 'parts list mismatch')
        check(pd['materials'].tolist() == mats, 'materials list mismatch')
        check(np.allclose(pd['palette'], palette), 'palette mismatch')
        check(matrices.shape == (1, len(bones), 4, 4), f'unexpected matrices shape {matrices.shape}')
        check(joints.shape == (1, len(bones), 3), f'unexpected joints shape {joints.shape}')
        check(np.allclose(matrices[0], np.eye(4)[None, :, :], atol=1e-4), 'rest matrices not identity')
        orig_xyz = pxyz[~pcap]
        check(len(orig_xyz) == len(xyz) and np.array_equal(orig_xyz, xyz), 'non-cap voxels differ from unified grid')
        bone_stats = {}
        for i, bname in enumerate(bones):
            m = pbone == i
            bone_stats[bname] = dict(
                voxels=int(np.count_nonzero(m & (~pcap))),
                caps=int(np.count_nonzero(m & pcap)),
            )

    span = (np.ptp(xyz, axis=0) + 1).tolist()
    report = dict(
        voxels=int(len(xyz)),
        raw_quads=int(len(xyz) * 6),
        culled_quads_per_part=culled_quads,
        exposed_outer_quads=exposed_quads,
        parts_count=len(parts),
        materials_count=len(mats),
        bones_count=len(bones),
        cell_cm=cell_cm,
        min_xyz=xyz.min(axis=0).tolist(),
        max_xyz=xyz.max(axis=0).tolist(),
        span_xyz=span,
        span_cm=[round(s * cell_cm, 2) for s in span],
        ground_contacts=ground_counts,
        cap_voxels_total=int(np.count_nonzero(pcap)),
        parts=part_stats,
        bones=bone_stats,
    )
    METRICS.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    print(json.dumps({k: v for k, v in report.items() if k != 'parts'}, indent=2, ensure_ascii=False))
    print('All V5.1-motorbike checks PASSED!')


if __name__ == '__main__':
    verify()
