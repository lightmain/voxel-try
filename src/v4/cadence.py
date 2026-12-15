"""V4.5: keep every third or second V4.4 pose, preserving one second per loop."""
from pathlib import Path

import numpy as np


OUT = Path(__file__).resolve().parents[2] / 'build/v4'


def main():
    with np.load(OUT / 'stable/walk.npz') as data:
        fps = int(data['fps'])
        offsets = data['offsets']
        arrays = {k: data[k] for k in ('xyz', 'part', 'material')}
        metadata = {k: data[k] for k in ('parts', 'materials', 'palette', 'cell_cm')}
    if fps != 24 or len(offsets) != 25:
        raise ValueError('Expected 24 source poses at 24 fps')
    for rate in (8, 12):
        selected = np.arange(0, fps, fps // rate)
        # Hold each sampled pose until the next. Do not append another first pose.
        slices = [slice(offsets[i], offsets[i+1]) for i in selected]
        result = {k: np.concatenate([v[s] for s in slices]) for k, v in arrays.items()}
        destination = OUT / f'poses{rate}' / 'walk.npz'
        destination.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(destination, **metadata, **result, fps=rate,
                            offsets=np.cumsum(np.r_[0, np.diff(offsets)[selected]]))
        print(destination, 'source frames', selected + 1)


if __name__ == '__main__':
    main()
