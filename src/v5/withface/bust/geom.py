"""Common Blender mesh helpers for the two portrait studies."""
from math import cos, sin, pi, radians
import bpy
import bmesh
import numpy as np
from mathutils import Vector

active = None


def group(name):
    global active
    active = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(active)
    return active


def xyz(p):
    return Vector((p[0],p[1],567-p[2]))


def rgba(hexcode):
    c = np.array(list(bytes.fromhex(hexcode.lstrip('#'))))/255
    return (*np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4),1.)


def mat(name,hexcode,rough=.48,metal=0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgba(hexcode)
    m.roughness,m.metallic = rough,metal
    m.use_nodes = True
    bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = m.diffuse_color
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Specular IOR Level'].default_value = .3 if metal<.1 else .48
    return m


def mesh(name,verts,faces,material,smooth=True,sub=0,bevel=0):
    points = np.array(verts,dtype=float)
    assert np.isfinite(points).all(),name
    points[:,2] = 567-points[:,2]
    middle = .5*(points.max(0)+points.min(0))
    data = bpy.data.meshes.new(name)
    data.from_pydata((points-middle).tolist(),[],list(faces))
    bm = bmesh.new()
    bm.from_mesh(data)
    if all(e.is_manifold for e in bm.edges):
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    if smooth:
        data.shade_smooth()
    else:
        data.shade_flat()
    data.update()
    obj = bpy.data.objects.new(name,data)
    obj.location = middle
    (active or bpy.context.scene.collection).objects.link(obj)
    if material:
        data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new('Rolled edge','BEVEL')
        mod.width,mod.segments,mod.limit_method = bevel,5,'ANGLE'
        mod.angle_limit = radians(29)
        mod.harden_normals = True
        obj.modifiers.new('Panel normals','WEIGHTED_NORMAL').keep_sharp = True
    if sub:
        mod = obj.modifiers.new('Subdivision','SUBSURF')
        mod.levels = mod.render_levels = sub
    return obj


def box(name,center,size,material,r=0,rot=(0,0,0)):
    v = np.array([[x,y,z] for z in [-1,1] for y in [-1,1] for x in [-1,1]])*size/2+center
    f = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(1,5,7,3),(3,7,6,2),(2,6,4,0)]
    obj = mesh(name,v,f,material,smooth=bool(r),bevel=r)
    obj.rotation_euler = tuple(map(radians,rot))
    return obj


def grid_faces(m,n,wrap=False,caps=False):
    f = [(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
         for i in range(m-1) for j in range(n if wrap else n-1)]
    if caps:
        f.extend([tuple(reversed(range(n))),tuple(range((m-1)*n,m*n))])
    return f


def oval(name,center,radii,material,rot=(0,0,0)):
    n = 40
    phis = np.linspace(-pi/2+.016,pi/2-.016,25)
    pts = [[cos(a)*cos(b),sin(a)*cos(b),sin(b)] for b in phis for a in np.arange(n)*2*pi/n]
    obj = mesh(name,np.array(pts)*radii+center,grid_faces(len(phis),n,True,True),material)
    obj.rotation_euler = tuple(map(radians,rot))
    return obj


def tube(name,points,radius,material):
    p = np.array(points,dtype=float)
    radii = np.broadcast_to(radius,(len(p),))
    t = np.gradient(p,axis=0)
    t /= np.linalg.norm(t,axis=1,keepdims=True)
    side = np.eye(3)[np.argmin(abs(t[0]))]
    rings = []
    angles = np.arange(12)*pi/6
    for pos,axis,r in zip(p,t,radii):
        side = side-axis*np.dot(axis,side)
        side /= np.linalg.norm(side)
        cross = np.cross(axis,side)
        rings.append(pos+max(.001,r)*(np.outer(np.cos(angles),side)+np.outer(np.sin(angles),cross)))
    return mesh(name,np.vstack(rings),grid_faces(len(p),12,True,True),material)
