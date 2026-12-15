"""Voxelize the four AI meshes, then paint them in grid coordinates."""
import sys
from pathlib import Path
from collections import Counter
import runpy
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import build

src = build.out / 'ai/results'
out = build.out / 'ai/painted'
out.mkdir(parents=True,exist_ok=True)
build.out = out
keys = ('mini','mv','base','parts')


def scan(vertices, faces):
    # Cast from three directions. A ray ending inside an open mesh has no vote.
    tree = BVHTree.FromPolygons(vertices.tolist(),faces,all_triangles=True)
    votes = Counter()
    low = np.floor(vertices.min(0)).astype(int).tolist()
    high = np.ceil(vertices.max(0)).astype(int).tolist()
    for k in range(3):
        i,j = (k+1)%3,(k+2)%3
        direction = [0,0,0]
        direction[k] = 1
        for a in range(low[i], high[i]+1):
            for b in range(low[j], high[j]+1):
                p = [0,0,0]
                p[i],p[j],p[k] = a+.00017,b+.00031,low[k]-1
                cuts = []
                while True:
                    hit = tree.ray_cast(p,direction)[0]
                    if hit is None:
                        break
                    cuts.append(round(hit[k]+.4999))
                    p[k] = hit[k]+.0001
                if len(cuts)%2:
                    continue
                p[i],p[j] = a,b
                for start,end in zip(cuts[::2],cuts[1::2]):
                    for c in range(start,end):
                        p[k] = c
                        votes[tuple(p)] += 1
    return {p for p,n in votes.items() if n>=2}


def islands(points):
    remaining = set(points)
    result = []
    while remaining:
        stack = [remaining.pop()]
        group = set(stack)
        while stack:
            for q in build.neighbors(stack.pop()):
                if q in remaining:
                    remaining.remove(q)
                    group.add(q)
                    stack.append(q)
        result.append(group)
    return sorted(result,key=len,reverse=True)


def sample(key):
    bpy.ops.wm.open_mainfile(filepath=str(src/f'{key}.blend'))
    meshes = []
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH':
            continue
        v = np.array([(obj.matrix_world @ p.co)[:] for p in obj.data.vertices])
        if key=='parts':
            v = v[:,[1,0,2]]
            v[:,0] *= -1
        meshes.append((v,[t.vertices[:] for t in obj.data.loop_triangles]))
    xyz = np.concatenate([v for v,_ in meshes])
    center = (xyz.max(0)+xyz.min(0))/2
    scale = 151.96/np.ptp(xyz[:,2])
    groups = []
    for v,faces in meshes:
        groups.append(scan((v-center)*scale+[0,0,75.5],faces))
    main,*rest = islands(set.union(*groups))
    print(key,'clusters',len(main),list(map(len,rest))[:10], 'discarded',sum(map(len,rest)))
    points = np.array(sorted(main),dtype=np.int32)
    assert np.ptp(points[:,2])==151
    np.save(out/f'{key}.npy',points)
    return points



# Measured landmarks: helmet rim, filters, collar, chest unit, belt, knee,
# trouser hem, toe cap. Map each sculpt to a common painting template.
landmarks = {
    'mini': (140,129,123,106,90,45,23,8),
    'mv': (140,130,123,106,90,45,23,8),
    'base': (137,127,121,104,87,43,20,7),
    'parts': (139,131,124,106,90,45,27,7),
}


def paint(key,xyz):
    levels = landmarks[key]
    target = (140,129,123,106,90,45,23,8)
    heights = np.interp(range(152),[0,*reversed(levels),151],[0,*reversed(target),151])
    # Longitudinal centre of the limbs and helmet, in the local grid.
    centers = {'mini':(1,-1,0,0),'mv':(-2,-4,-3,-3),
               'base':(1,0,0,-1),'parts':(6,0,1,4)}
    ys = np.interp(range(152),[15,48,100,138],centers[key])
    result = {}
    for x,y,h in xyz.tolist():
        z = round(heights[h])
        a = abs(x)
        d = round(y-ys[h])
        side = '.L' if x>=0 else '.R'
        # The two outer silhouettes narrow towards the hands in PartCrafter.
        scale = .91 if key=='parts' else 1
        u = round(a/scale)
        if z>=125 and u<=12:
            region = 'Head'
            color = 'Carbon'
            if z>=140:
                color = 'Ivory'
                if z==140: color='Slate'
                if z==141: color='Sand'
                if a<=1 and z>=142: color='Gold'
                if 144<=z<=145 and a>=9 and abs(d)<=4: color='Slate'
                if d<=-6 and 140<=z<=146:
                    if a<=4: color='Carbon'
                    if a<=3 and 142<=z<=145: color='Gold'
                    if a<=2 and 143<=z<=145: color='Light'
                    if 5<=a<=8 and z in (142,143): color='Slate'
            elif a>=8 and abs(d)<=4 and 132<=z<=139:
                r = d*d+(z-136)**2
                color = 'Rubber' if r>9 else ('Sand' if r>4 else 'Fold')
            elif d<=-4:
                color='Rubber'
                if 133<=z<=139 and a<=7 and (a>=2 or z>=135):
                    color='Glass' if z<=137 else 'Gold'
                    if x in (-5,-4) and z==138: color='Sand'
                if z<=134:
                    r=(a-6)**2+(z-129)**2
                    if r<=12: color='Sand' if r>6 else ('Steel' if z%2==0 else 'Carbon')
                    if a<=2 and 127<=z<=134:
                        color='Slate' if z>=131 else ('Steel' if z==129 else 'Carbon')
            elif z in (126,127,131) and d>3:
                color='Fold'
        elif (65<=z<=121 and d<=8 and u>=round(np.interp(z,[65,77,90,104,115,121],
                                                  [19,18,16,14,13,12]))):
            region='Arm'+side
            color='Ochre'
            tilt=z-round((u-19)*.22)
            if 102<=tilt<=105 or 89<=tilt<=92: color='Ivory'
            if 108<=tilt<=110: color='Webbing'
            if 108<=z<=117 and u>=19 and abs(d)<=6:
                color='Slate'
                if 110<=z<=115 and abs(d)<=3: color='Steel'
                if z==113 and abs(d)<=2: color='Gold'
                if z==110 and abs(d)==5: color='Sand'
            if tilt<89:
                color='Fold' if tilt>=81 else 'Carbon'
                if tilt>=85: color='Slate'
                if tilt in (79,80): color='Leather'
                if d<=-4 and 85<=tilt<=87 and 21<=u<=23: color='Steel'
                if 72<=z<=77 and u>=24: color='Sand'
                if z<=70: color='Rubber'
        elif z>=84:
            region='Torso'
            color='Fold' if a>2 else 'Canvas'
            if z>=119: color='Ivory' if z>=121 else 'Carbon'
            if d>=6 and z>=85:
                region='Pack'
                color='Slate' if z>=96 else 'Leather'
                if a>=9 or 5<=a<=6: color='Carbon'
                if z in (96,119) or (a<=6 and 112<=z<=117): color='Steel'
                if a<=3 and 114<=z<=115: color='Ivory'
                if a<=4 and 102<=z<=109: color='Ochre'
                if a<=3 and z in (104,107): color='Light'
                if 9<=a<=10 and 104<=z<=108 and d>=9: color='Light'
                if z==98 and a<=9: color='Sand'
                if 86<=z<=94 and a>=10: color='Steel'
                if 5<=a<=6 and z in (90,91): color='Sand'
            elif 87<=z<=92:
                color='Leather'
                if d<0 and a<=3:
                    color='Sand' if a==3 or z in (87,92) else 'Carbon'
                    if z==90 and a<=1: color='Steel'
            elif d<=-4 and a<=1: color='Leather'
            if d<=-3:
                strap = round(8+max(0,z-112)*.29)
                if abs(a-strap)<=2 and z>=93:
                    color='Webbing'
                    if abs(a-strap)==2: color='Slate'
                    if z in (95,99,115,119): color='Steel'
                    if z in (97,117) and abs(a-strap)<=1: color='Sand'
                    if 104<=z<=110 and abs(a-strap)<=1: color='Steel'
                    if z in (107,108) and a==strap: color='Gold'
                if 85<=z<=93 and 6<=a<=12:
                    color='Canvas' if z<90 else 'Steel'
                    if 8<=a<=9: color='Leather'
                    if 8<=a<=9 and 89<=z<=90: color='Gold'
                if 101<=z<=118 and a<=6:
                    color='Carbon'
                    if z>=113: color='Steel'
                    if z in (115,116,117) and a<=3: color='Ivory'
                    if z==116 and a<=1: color='Sand'
                    if 102<=z<=110 and a<=5: color='Ochre'
                    if 105<=z<=107 and a<=3: color='Slate'
                    if z==106 and a<=1: color='Carbon'
                    if z==109 and a<=2: color='Light'
                    if z in (104,109) and a==4: color='Steel'
        else:
            region='Leg'+side
            color='Canvas'
            b=abs(a-10)
            if z<=23:
                region='Boot'+side
                color='Carbon'
                if z<=3: color='Rubber'
                elif z==4: color='Leather'
                elif z in (21,22): color='Ochre'
                elif z in (16,17): color='Webbing'
                elif d<=-9 and z<=10: color='Steel'
                if z in (8,9) and d<=-11: color='Gold'
                if d<=-3 and z in (11,13,15,18) and b<=3: color='Slate' if z!=13 else 'Leather'
                if d<=-3 and z in (21,22) and b<=2: color='Sand'
            else:
                if z in (25,26,52,53): color='Fold'
                if 41<=z<=43 or 49<=z<=51: color='Webbing'
                if 39<=z<=52 and d<=-4 and b<=5:
                    color='Steel'
                    if 40<=z<=50 and b<=4: color='Sand'
                    if z in (49,50) and b<=3: color='Ivory'
                    if b==3 and z==47 or z==42 and b<=2: color='Leather'
                if 67<=z<=69: color='Leather'
                if d<=-4 and 67<=z<=70 and a in (9,10): color='Sand'
                if 60<=z<=74 and a>=12 and d<2:
                    color='Slate' if z<=69 else 'Steel'
                    if z==62 or 14<=a<=15 and z>=66: color='Leather'
                    if z==68 and a in (14,15): color='Gold'
                if 70<=z<=77 and 15<=a<=18 and d<=0:
                    color='Signal' if x<0 else 'Sand'
                    if z==77: color='Carbon'
        result[x,y,h]=(region,color)
    return result


def export(key,xyz):
    from collections import deque
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    build.studio(scene)
    mats=list(runpy.run_path(str(here/'palette.py'))['materials'])
    colors=paint(key,xyz)
    parts=sorted({r for r,c in colors.values()})
    cells={}
    # Keep each major body region connected. Assign boundary fragments to the
    # closest connected region, keeping their painted colour.
    for i,name in enumerate(parts):
        core,*rest=islands(p for p,(r,c) in colors.items() if r==name)
        for p in core:
            cells[p]=(i,mats.index(colors[p][1]))
    if len(cells)<len(colors):
        print('boundary',key,len(colors)-len(cells))
        queue=deque(sorted(cells))
        while queue:
            p=queue.popleft()
            for q in build.neighbors(p):
                if q in colors and q not in cells:
                    cells[q]=(cells[p][0],mats.index(colors[q][1]))
                    queue.append(q)
    assert len(cells)==len(xyz)
    for i in range(len(parts)):
        assert len(islands(p for p,(owner,_) in cells.items() if owner==i))==1
    labels=np.array([cells[tuple(p)] for p in xyz],dtype=np.int32)
    assert labels[:,1].min()>=0 and labels[:,1].max()<len(mats)
    np.savez_compressed(out/f'{key}.npz',xyz=xyz,part=labels[:,0],material=labels[:,1],
                        parts=parts,materials=mats,
                        palette=[bpy.data.materials[m].diffuse_color[:] for m in mats])
    build.surface(scene,cells,parts,mats)
    path=str(out/f'{key}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    build.verify(out/f'{key}.npz')
    print('verified',key,len(xyz),len(parts))
    if '--views' in sys.argv:
        build.preview(key,320,6)


def compare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    build.studio(scene)
    build.aim(scene.camera,(50,-520,142))
    scene.camera.data.ortho_scale=282
    scene.render.resolution_x,scene.render.resolution_y=1800,1120
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
            a.spaces.active.region_3d.view_distance=360
    for i,key in enumerate(keys):
        collection=bpy.data.collections.new(key)
        scene.collection.children.link(collection)
        with bpy.data.libraries.load(str(out/f'{key}.blend')) as (source,target):
            target.objects=[n for n in source.objects if n not in ('Camera','Key','Fill','Rim')]
        for obj in target.objects:
            assert obj.type=='MESH'
            collection.objects.link(obj)
            obj.name=key+' | '+obj.name
            obj.location.x=(i-1.5)*68
    path=str(out/'compare.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene=bpy.context.scene
    for k in keys:
        group=scene.collection.children[k]
        assert len(group.objects)==9
        with np.load(out/f'{k}.npz') as data:
            for obj in group.objects:
                assert tuple(obj.location)==((keys.index(k)-1.5)*68,0,0)
                assert np.allclose([m.diffuse_color[:] for m in obj.data.materials],data['palette'])
    scene.cycles.samples=8
    scene.render.filepath=str(out/'compare.png')
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    for key in keys:
        xyz = sample(key) if '--repaint' not in sys.argv else np.load(out/f'{key}.npy')
        export(key,xyz)
    compare()
