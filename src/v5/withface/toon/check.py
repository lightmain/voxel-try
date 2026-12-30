"""Check the deforming surface before the normal and ink modifiers.
Render lighting studies in memory without overwriting any of the saved scenes.
"""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from make import OUT,TITLES,view,xyz


def inspect(sc,face):
    # For a rigidly parented head, all shape-key offsets are in the same
    # coordinate system. Test the actual evaluated vertices with no ink shell.
    for m in face.modifiers:
        m.show_viewport=False
    mesh=face.data
    faces=np.empty(4*len(mesh.polygons),'i')
    mesh.loops.foreach_get('vertex_index',faces)
    faces=faces.reshape(-1,4)
    quads=faces.tolist()
    xyzs=np.empty(3*len(mesh.vertices),'f')
    count=0
    for frame in range(1,121):
        sc.frame_set(frame)
        evaluated=face.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        evaluated.vertices.foreach_get('co',xyzs)
        p=xyzs.reshape(-1,3)
        a,b,c,d=p[faces].transpose(1,0,2)
        # Check the two triangle normals of every quad against each other.
        dots=(np.cross(b-a,d-a)*np.cross(d-c,b-c)).sum(axis=1)
        assert dots.min()>0,(face.name,frame,np.flatnonzero(dots<=0))
        if frame in (1,11,12,14,15,24,35,47,65,87,93):
            tree=BVHTree.FromPolygons(p.tolist(),quads)
            hits=[(u,v) for u,v in tree.overlap(tree) if u<v and
                  not set(quads[u]).intersection(quads[v])]
            assert not hits,(face.name,frame,hits[:3])
            count+=1
    for m in face.modifiers:
        m.show_viewport=True
    sc.frame_set(1)
    print('Passed',sc.name,'120 poses,',count,'intersection checks',flush=True)


def study(sc,tag):
    view(sc,0,1,189,xyz((0,0,376)))
    sc.render.resolution_x=sc.render.resolution_y=736
    sc.eevee.taa_render_samples=22
    def render(name):
        sc.render.filepath=str(OUT/(tag+'-'+name+'.png'))
        bpy.ops.render.render(write_still=True)
    # One off-axis light exposes the eye sockets and lip corners.
    sc.objects['Key | Studio'].rotation_euler=Vector((-.764,-.456,.456)).to_track_quat('Z','Y').to_euler()
    for state in (False,True):
        for ob in sc.objects:
            for mod in ob.modifiers:
                if mod.name in ('Cheek normals','Crown normals'):
                    mod.show_render=state
        render('adjusted' if state else 'natural')


if __name__=='__main__':
    for tag,title in zip(['red','blue'],TITLES):
        bpy.ops.wm.open_mainfile(filepath=str(OUT/(title+'.blend')))
        sc=bpy.context.scene
        inspect(sc,sc.objects['Face | Surface'])
        study(sc,tag)
