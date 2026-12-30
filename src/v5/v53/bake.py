"""Bake V5.3 rigid segments onto the integer walk grid and compare against V5.1.

Run with Miniconda's utils environment:
    conda run -n utils python src/v5/v53/bake.py [--tag nocaps]
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'build/v5/v53'

sys.path.insert(0, str(ROOT / 'src/v5'))
import grid
import measure


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag', default='', help='Optional suffix (e.g. nocaps)')
    return parser.parse_args()


def save_walk(path, frames, d):
    path.parent.mkdir(exist_ok=True, parents=True)
    metadata = {k: d[k] for k in ('parts', 'materials', 'palette', 'cell_cm', 'fps')}
    np.savez_compressed(
        path,
        **metadata,
        offsets=np.cumsum([0] + [len(x[0]) for x in frames]),
        **{k: np.concatenate(v) for k, v in zip(('xyz', 'part', 'material'), zip(*frames))},
    )


def frame_diff(base_path, test_path):
    """Compare same-frame voxel occupancy and labels between V5.1 and V5.3."""
    with np.load(base_path, allow_pickle=False) as a, np.load(test_path, allow_pickle=False) as b:
        assert np.array_equal(a['parts'], b['parts'])
        assert np.array_equal(a['materials'], b['materials'])
        assert int(a['fps']) == int(b['fps'])
        fps = int(a['fps'])
        rows = []
        for f in range(fps):
            sa = slice(int(a['offsets'][f]), int(a['offsets'][f + 1]))
            sb = slice(int(b['offsets'][f]), int(b['offsets'][f + 1]))
            da = {
                tuple(p): (int(pt), int(mt))
                for p, pt, mt in zip(a['xyz'][sa].tolist(), a['part'][sa].tolist(), a['material'][sa].tolist())
            }
            db = {
                tuple(p): (int(pt), int(mt))
                for p, pt, mt in zip(b['xyz'][sb].tolist(), b['part'][sb].tolist(), b['material'][sb].tolist())
            }
            ka, kb = set(da), set(db)
            common = ka & kb
            added = len(kb - ka)
            removed = len(ka - kb)
            part_changed = sum(1 for k in common if da[k][0] != db[k][0])
            mat_changed = sum(1 for k in common if da[k][1] != db[k][1])
            rows.append(dict(
                frame=f + 1,
                v51_cells=len(da),
                v53_cells=len(db),
                delta_cells=len(db) - len(da),
                added=added,
                removed=removed,
                part_changed=part_changed,
                mat_changed=mat_changed,
            ))
    summary = dict(
        avg_v51_cells=float(np.mean([r['v51_cells'] for r in rows])),
        avg_v53_cells=float(np.mean([r['v53_cells'] for r in rows])),
        avg_delta_cells=float(np.mean([r['delta_cells'] for r in rows])),
        avg_added=float(np.mean([r['added'] for r in rows])),
        avg_removed=float(np.mean([r['removed'] for r in rows])),
        avg_part_changed=float(np.mean([r['part_changed'] for r in rows])),
        avg_mat_changed=float(np.mean([r['mat_changed'] for r in rows])),
        max_added=max(r['added'] for r in rows),
        max_removed=max(r['removed'] for r in rows),
    )
    return summary, rows


def main():
    args = parse_args()
    suffix = f'-{args.tag}' if args.tag else ''
    parts_path = OUT / f'V5.3{suffix}-parts.npz'
    walk_path = OUT / f'V5.3{suffix}-walk.npz'
    v51_walk_path = ROOT / 'assets/v5/V5.1-walk.npz'
    summary_path = OUT / (f'split_summary-{args.tag}.json' if args.tag else 'split_summary.json')
    metrics_path = OUT / (f'metrics-{args.tag}.json' if args.tag else 'metrics.json')

    with np.load(parts_path) as data:
        d = dict(data)
    with np.load(ROOT / 'assets/v4/walk.npz') as data:
        source = dict(data)

    print(f'Baking {parts_path.name} -> {walk_path.name}')
    rigid, _ = grid.bake(d, source)
    save_walk(walk_path, rigid, d)
    print('Saved:', walk_path)

    print('\nMeasuring V5.1 vs V5.3:')
    m_v51 = measure.measure(v51_walk_path)
    m_v53 = measure.measure(walk_path)

    diff_summary, diff_frames = frame_diff(v51_walk_path, walk_path)
    print(
        f'\nSame-frame diff (V5.3 vs V5.1): '
        f'avg delta {diff_summary["avg_delta_cells"]:+.1f} '
        f'(+{diff_summary["avg_added"]:.1f} added, -{diff_summary["avg_removed"]:.1f} removed, '
        f'{diff_summary["avg_part_changed"]:.1f} part changed, {diff_summary["avg_mat_changed"]:.1f} mat changed)'
    )

    payload = dict(
        v51=m_v51,
        v53=m_v53,
        same_frame_diff=dict(summary=diff_summary, frames=diff_frames),
    )
    if summary_path.exists():
        payload['split_summary'] = json.loads(summary_path.read_text(encoding='utf-8'))

    metrics_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Wrote metrics:', metrics_path)


if __name__ == '__main__':
    main()
