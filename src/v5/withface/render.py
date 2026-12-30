"""Render the saved scenes. Camera tracking is confined to the previews."""
from pathlib import Path
import sys
from math import sin, pi, atan2, degrees

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import OUT, TITLE, render
import studio


def frames(grid):
    suffix = 'walk' if grid else 'parts'
    bpy.ops.wm.open_mainfile(filepath=str(OUT/(TITLE+'-'+suffix+'.blend')))
    sc = bpy.context.scene
    studio.accelerate(sc)
    folder = OUT/'frames'
    folder.mkdir(exist_ok=True)
    for f in range(1,sc.frame_end+1):
        sc.frame_set(f)
        if grid:
            render(sc,folder/f'grid{f:02}.png',(578,944),(-53,6,338,(0,0,150)),14)
        else:
            render(sc,folder/f'walk{f:02}.png',(618,1024),(28,6,334,(0,0,150)),20)
            for half in (0,1):
                sc.frame_set(f,subframe=half/2)
                head = sc.objects['head'].matrix_world
                center = head @ Vector((0,0,271))
                phase = (f-1+half/2)*2*pi/sc.frame_end+.16
                az = degrees(atan2(head[1][0],head[0][0]))+90*sin(phase)
                number = (f-1)*2+half+1
                render(sc,folder/f'portrait{number:03}.png',(600,600),
                       (az,5+4*sin(phase*2),73,center),24)


if __name__=='__main__':
    frames('--grid' in sys.argv)
