"""Compare the original rigid walk with V6.1 at identical poses and angles."""
import argparse
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageSequence

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v5 import compare


def closeups(folder, name, panels):
    """Lay out matching crops from the two sets of Blender close-ups at 1:1."""
    width, height, bar, gap = 400, 392, 58, 4
    sheet = Image.new('RGB', (3*width+2*gap, 2*(height+bar)), compare.INK)
    draw = ImageDraw.Draw(sheet)
    for row, (version, subdir) in enumerate([('V5.1','before'), ('V6.1','after')]):
        y = row*(height+bar)
        for column, (label, view, left, top) in enumerate(panels):
            x = column*(width+gap)
            draw.text((x+18,y+28), version, compare.GOLD, compare.font(27), anchor='lm')
            draw.text((x+106,y+28), label, compare.WHITE, compare.font(25), anchor='lm')
            with Image.open(compare.BUILD/'v6/details'/subdir/(view+'.png')) as im:
                assert left+width <= im.width and top+height <= im.height
                sheet.paste(im.crop((left,top,left+width,top+height)), (x,y+bar))
    sheet.save(folder/(name+'.png'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender', type=Path, default=Path(r'D:\App\Develop\Blender\blender.exe'))
    parser.add_argument('--output', type=Path, default=compare.BUILD/'v6/comparison')
    args = parser.parse_args()
    versions = (
        ('V5.1', '自由旋转原版', 'v6/original'),
        ('V6.1', '体素轮廓整理', 'v6'),
    )
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    closeups(folder, 'detail', [
        ('手肘', 'sleeve', 137, 314),
        ('护膝', 'knee', 65, 136),
        ('小腿后侧', 'calf', 156, 195),
    ])
    closeups(folder, 'more', [
        ('头盔', 'helmet', 104, 60),
        ('肩甲', 'sleeve', 60, 8),
        ('大腿后侧', 'trousers', 113, 142),
    ])
    compare.compose(folder, versions, ['walk','detail'])
    with Image.open(folder/'walk.gif') as gif:
        assert gif.n_frames == compare.FPS
        assert sum(frame.info['duration'] for frame in ImageSequence.Iterator(gif)) == 1000

    # The V5 encoder verifies the MP4 dimensions, duration and frame rate on reload.
    with (folder/'encode.log').open('w', encoding='utf-8') as log:
        subprocess.run([str(args.blender), '--background', '--factory-startup',
                        '--python-exit-code', '1', '--python', str(compare.__file__),
                        '--', str(folder), str(len(versions)), 'walk', 'detail'], cwd=folder,
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    print(folder/'walk.gif', folder/'walk.mp4', folder/'detail.mp4', sep='\n')


if __name__ == '__main__':
    main()
