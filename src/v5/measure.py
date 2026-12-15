"""Validate one-second voxel walks and compare motion, including the loop seam.

For each adjacent pair, independently translate the helmet, the full backpack
and the full body to maximize the number of common cells. Rotation, deformation
and quantization all contribute to the remaining difference. An exposed face
has an empty six-neighbor in the full figure, independent of the camera.
"""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
from scipy import ndimage, signal


ROOT = Path(__file__).resolve().parents[2]
BIT_COUNT = np.array([n.bit_count() for n in range(64)], dtype=np.uint8)


def check(condition, message):
    if not condition:
        raise ValueError(message)


@dataclass
class Region:
    origin: np.ndarray
    occupied: np.ndarray
    faces: np.ndarray
    material: np.ndarray

    @classmethod
    def crop(cls, points, faces, material):
        origin = points.min(axis=0)
        shape = points.max(axis=0) - origin + 1
        index = tuple((points - origin).T)
        mask = np.zeros(shape, dtype=np.float32)
        sides = np.zeros(shape, dtype=np.uint8)
        colors = np.zeros(shape, dtype=material.dtype)
        mask[index], sides[index], colors[index] = 1, faces, material
        return cls(origin, mask, sides, colors)


def compare(a, b):
    # Full linear correlation covers all possible integer translations.
    scores = signal.correlate(a.occupied, b.occupied, mode='full', method='fft')
    delta = np.unravel_index(scores.argmax(), scores.shape) - np.array(b.occupied.shape) + 1
    lo = np.maximum(0, delta)
    hi = np.minimum(a.occupied.shape, delta + b.occupied.shape)
    ia = tuple(map(slice, lo, hi))
    ib = tuple(map(slice, lo - delta, hi - delta))
    common = int(np.count_nonzero(a.occupied[ia] * b.occupied[ib]))
    check(common == round(float(scores.max())), 'Inconsistent overlap after alignment')
    same = BIT_COUNT[a.faces[ia] & b.faces[ib]]
    return dict(
        shift=(a.origin - b.origin + delta).tolist(),  # added to frame b
        cells=int(a.occupied.sum() + b.occupied.sum()) - 2 * common,
        faces=int(BIT_COUNT[a.faces].sum() + BIT_COUNT[b.faces].sum()) - 2 * int(same.sum()),
        recolored=int(same[a.material[ia] != b.material[ib]].sum()),
    )


def frame(xyz, part, material, groups, boots, count):
    check(np.all(np.bincount(part, minlength=count) > 0), 'missing part')
    floor = xyz[:, 2] == 0
    check(xyz[:, 2].min() == 0, 'floating or below floor')
    check(np.isin(part[floor], boots).all(), 'non-boot touching floor')
    contact = [int(np.count_nonzero(part[floor] == k)) for k in boots]
    grid = np.zeros(np.ptp(xyz, axis=0) + 3, dtype=np.int32)
    indices = np.ravel_multi_index((xyz - xyz.min(axis=0) + 1).T, grid.shape)
    flat = grid.ravel()
    flat[indices] = part + 1
    check(np.count_nonzero(flat) == len(xyz), 'duplicate coordinate')
    components = ndimage.label(grid)[1]  # default 3D connectivity is six faces
    check(components == 1, f'{components} components in full body')
    fragments = [ndimage.label(grid[box] == k)[1]
                 for k, box in enumerate(ndimage.find_objects(grid), 1)]
    faces = np.zeros(len(xyz), dtype=np.uint8)
    for axis, stride in enumerate(np.array(grid.strides) // grid.itemsize):
        for sign in (-1, 1):
            bit = 2 * axis + int(sign > 0)
            faces |= (flat[indices + sign * stride] == 0).astype(np.uint8) << bit
    regions = {}
    for name, ids in groups.items():
        selected = np.isin(part, ids) if ids else slice(None)
        regions[name] = Region.crop(xyz[selected], faces[selected], material[selected])
    return dict(cells=len(xyz), height=int(xyz[:, 2].max()) + 1,
                boot_contacts=contact, components_by_part=fragments), regions


def measure(path):
    with np.load(path, allow_pickle=False) as data:
        fps, scale = data['fps'].item(), data['cell_cm'].item()
        offsets, xyz, part, material = (data[k] for k in ('offsets', 'xyz', 'part', 'material'))
        parts, materials = data['parts'].tolist(), data['materials'].tolist()
        palette = data['palette']
    check(fps in (8, 12, 24) and len(offsets) == fps + 1, 'expected a one-second walk')
    check(np.isfinite(scale) and scale > 0, 'invalid cell size')
    check(offsets.ndim == 1 and offsets.dtype.kind in 'iu' and offsets[0] == 0
          and offsets[-1] == len(xyz) and np.all(offsets[1:] > offsets[:-1]), 'invalid frame offsets')
    check(xyz.shape == (len(xyz), 3) and xyz.dtype.kind in 'iu', 'expected integer grid')
    for key, values, names in [('part', part, parts), ('material', material, materials)]:
        check(len(set(names)) == len(names) and all(names), f'invalid {key} names')
        check(values.shape == (len(xyz),) and values.dtype.kind in 'iu'
              and values.min() >= 0 and values.max() < len(names), f'invalid {key} index')
    check(palette.shape == (len(materials), 4) and np.isfinite(palette).all(), 'invalid palette')
    groups = dict(helmet=[parts.index('02 Helmet / crown & rim')],
                  backpack=[parts.index(name) for name in
                            ('09 Backpack | chassis', '10 Backpack | modules & conduit')],
                  body=[])
    boots = [parts.index('18 Boot R'), parts.index('19 Boot L')]
    stats = []
    changes = {k: [] for k in groups}
    for number, (a, b) in enumerate(zip(offsets, offsets[1:]), 1):
        try:
            row, current = frame(xyz[a:b].astype(np.int32), part[a:b].astype(np.int32),
                                 material[a:b], groups, boots, len(parts))
        except ValueError as exc:
            raise ValueError(f'{path}, frame {number}: {exc}') from exc
        stats.append(row)
        if number == 1:
            first = current
        else:
            for name in groups:
                changes[name].append(compare(previous[name], current[name]))
        previous = current

    print(f'{path}  {fps} fps | cells {min(np.diff(offsets))}..{max(np.diff(offsets))}'
          f' | 6-connected, grounded | min sole cells {min(sum(s["boot_contacts"]) for s in stats)}')
    print('region     cells/sec  avg/step  max/step  seam   faces/sec  recolored/sec')
    summary = {}
    for name, steps in changes.items():
        steps.append(compare(previous[name], first[name]))
        cells = [s['cells'] for s in steps]
        faces = sum(s['faces'] for s in steps)
        recolored = sum(s['recolored'] for s in steps)
        summary[name] = dict(cells_per_second=sum(cells), cells_per_step=sum(cells) / fps,
                             peak=max(cells), seam=cells[-1], faces_per_second=faces,
                             recolored_per_second=recolored)
        print(f'{name:<10}{sum(cells):>10}{sum(cells)/fps:10.1f}{max(cells):10}'
              f'{cells[-1]:6}{faces:12}{recolored:15}')
    source = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
    return dict(file=source, fps=fps, cell_cm=scale, parts=parts, frames=stats,
                summary=summary, steps=changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs='+')
    parser.add_argument('--json', type=Path, help='Write per-frame and per-transition diagnostics')
    args = parser.parse_args()
    results = [measure(ROOT / path) for path in args.files]
    check(all(np.isclose(item['cell_cm'], results[0]['cell_cm']) for item in results),
          'incompatible cell sizes')
    if args.json:
        destination = ROOT / args.json
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n',
                               encoding='utf-8')


if __name__ == '__main__':
    main()
