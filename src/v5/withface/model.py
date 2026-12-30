"""Create the unique integer rest grid, prior to adding joint linings."""
import sys
from pathlib import Path
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(HERE))
import arms, head, legs, torso, studio
from volume import Volume

ANIME = '--anime' in sys.argv
TITLE = studio.VERSION + ('-anime' if ANIME else '')
OUT = ROOT/'build/v5'/TITLE


def rest():
    OUT.mkdir(parents=True,exist_ok=True)
    v = Volume(ANIME)
    for section in (legs,torso,arms,head):
        section.build(v)
    d = v.export()
    print(TITLE,len(d['xyz']), d['parts'], len(d['materials']),flush=True)
    assert len(d['parts'])==18 and set(d['xyz'][:,2])==set(range(304))
    np.savez_compressed(OUT/'rest.npz',**d,cell_cm=180/304)
    return d


def render(sc, path, size, params, samples=12):
    studio.camera(sc,*params)
    sc.render.resolution_x,sc.render.resolution_y = size
    sc.cycles.samples = samples
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def stills(sc):
    studio.accelerate(sc)
    for name,angle in [('front',0),('three',34),('side',90),('right',-64)]:
        render(sc,OUT/(name+'.png'),(560,560),(angle,3,69,(0,-1,272)))
    for i,(a,e) in enumerate([(0,2),(-90,2),(180,2),(38,24)]):
        render(sc,OUT/f'view{i}.png',(540,980),(a,e,335,(0,1,152)),18)


if __name__=='__main__':
    data = rest()
    sc = studio.studio(TITLE)
    mats = studio.materials(data,anime=ANIME)
    for i,name in enumerate(data['parts'].tolist()):
        keep = data['part']==i
        studio.surface(sc.collection,name,data['xyz'][keep],data['material'][keep],mats)
    stills(sc)
