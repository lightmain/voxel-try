"""Measure orthographic face visibility on the V2 reference grid, without training."""
from collections import deque
from itertools import product
from math import cos, sin, radians
from pathlib import Path
import json

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[2]
out = root / "build/v3"
out.mkdir(parents=True, exist_ok=True)
axes = [tuple(sign if j == i else 0 for j in range(3))
        for i in range(3) for sign in (-1, 1)]


def exterior(grid):
    # Flood the outside air, ignoring both enclosed voids and part seams.
    low = grid.min(0) - 1
    occupied = np.zeros(tuple(grid.max(0) - low + 2), bool)
    occupied[tuple((grid-low).T)] = True
    seen = np.zeros_like(occupied)
    seen[0,0,0] = True
    queue = deque([(0,0,0)])
    while queue:
        x,y,z = queue.popleft()
        for i,j,k in axes:
            a,b,c = x+i,y+j,z+k
            if not (0 <= a < seen.shape[0] and 0 <= b < seen.shape[1] and 0 <= c < seen.shape[2]):
                continue
            if occupied[a,b,c]:
                yield Vector((a,b,c))+Vector(low), Vector((-i,-j,-k))
            elif not seen[a,b,c]:
                seen[a,b,c] = True
                queue.append((a,b,c))


def cameras():
    # First four directions exactly match the V2 orthographic cameras.
    views = [(0,-400,0),(-400,0,0),(0,400,0),(275,-365,245)]
    for el,az in product((0,28,-28),range(0,360,45)):
        if (el==0 and az in (0,180,270)) or (el==28 and az==45):
            continue
        e,a = radians(el),radians(az)
        views.append((cos(e)*sin(a),-cos(e)*cos(a),sin(e)))
    return [Vector(v).normalized() for v in views]


def measure():
    with np.load(root/'assets/v2/refined/worker.npz') as data:
        xyz = data['xyz']
    verts,faces,centers = [],[],[]
    for p,n in exterior(xyz):
        mid = p + .5*n
        u = Vector((n.z,n.x,n.y))
        v = n.cross(u)
        start = len(verts)
        verts.extend(mid+.5*(a*u+b*v) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)])
        faces.append(tuple(range(start,start+4)))
        centers.append((mid,n))
    tree = BVHTree.FromPolygons(verts,faces)
    views = cameras()
    assert len(views)==24 and len(xyz)==80598
    # Use four diagonal views from the same 24, two above and two below.
    diagonal = [v for v in views if min(abs(v.x),abs(v.y))>.35 and v.x*v.y*v.z<0]
    assert len(diagonal)==4
    counts = np.zeros(len(faces),dtype=np.uint8)
    summary = {}
    series = {}
    for idx,direction in enumerate(views+diagonal,1):
        if idx==25:
            counts.fill(0)
        for j,(p,n) in enumerate(centers):
            if n.dot(direction)>1e-6 and tree.ray_cast(p+n*.001,direction)[0] is None:
                counts[j] += 1
        if idx in (4,24,28):
            label = {4:'original',24:'orbit',28:'diagonal'}[idx]
            series[label] = counts.copy()
            summary[label] = dict(total=len(faces), unseen=int((counts==0).sum()),
                                once=int((counts==1).sum()), twice_or_more=int((counts>=2).sum()))
    assert all(np.all(series['orbit']>=series[k]) for k in ('original','diagonal'))
    print('Coverage',summary)
    (out/'coverage.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    return verts,faces,series


def render(verts,faces,series):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.samples=6
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y=1920,748
    scene.render.resolution_percentage=100
    scene.render.film_transparent=True
    scene.world=bpy.data.worlds.new('Ambient')
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.55,.55,.55,1)
    def place(data,pos):
        ob=bpy.data.objects.new(data.name,data)
        scene.collection.objects.link(ob)
        ob.location=pos
        ob.rotation_euler=(Vector((0,0,75))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        return ob
    cam=bpy.data.cameras.new('Orthographic')
    cam.type='ORTHO'
    cam.ortho_scale=438
    cam.clip_end=1500
    scene.camera=place(cam,(0,-500,127))
    for x in (-180,180):
        light=bpy.data.lights.new('Softbox','AREA')
        light.energy,light.size=400000,200
        place(light,(x,-170,270))
    mats=[]
    for name,rgb in [('Unseen',(.84,.036,.022)),('One',(.95,.46,.03)),('Multiple',(.027,.38,.42))]:
        mat=bpy.data.materials.new(name)
        assert mat.node_tree
        mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*rgb,1)
        mats.append(mat)
    for idx,offset in [('original',-148),('diagonal',0),('orbit',148)]:
        mesh=bpy.data.meshes.new(str(idx))
        mesh.from_pydata(verts,[],faces)
        for mat in mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',np.minimum(series[idx],2).astype('i'))
        for angle,dx in ((32,-34),(148,34)):
            obj=bpy.data.objects.new(str(idx),mesh)
            scene.collection.objects.link(obj)
            obj.rotation_euler.z=radians(angle)
            obj.location.x=dx+offset
    scene.render.filepath=str(out/'coverage.png')
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    render(*measure())
