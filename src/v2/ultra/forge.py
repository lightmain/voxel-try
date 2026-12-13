"""Shared geometry and surface library. One Blender unit is one centimetre."""
import math
from math import atan2, cos, exp, pi, radians, sin, sqrt

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

# sRGB paint chips, metallic weight, roughness. All maps are generated in the file.
PAINTS = {
    'ivory':  ('e0d6ca', .09, .34), 'stone':  ('ac9788', .12, .48),
    'bone':   ('cabbab', .13, .42), 'gold':   ('eda90e', .09, .42),
    'yellow': ('ffba18', .16, .32), 'ochre':  ('a65b0b', .19, .49),
    'red':    ('bf461e', .11, .42), 'black':  ('19181d', .01, .47),
    'rubber': ('26252b', .01, .52), 'coal':   ('343137', .04, .61),
    'cloth':  ('474348', .0, .69),  'seam':   ('322f34', .0, .65),
    'web':    ('393638', .0, .65),  'leather':('58493f', .0, .55),
    'steel':  ('575965', .50, .34), 'slate':  ('40424e', .29, .39),
    'gun':    ('343540', .43, .36), 'nickel': ('ab9c90', .63, .35),
    'silver': ('c5bdb5', .71, .29), 'brass':  ('ac793c', .56, .35),
    'lamp':   ('ffd472', .03, .26, 13.0),
}


def linear(hexcolor):
    def f(c):
        x = c / 255
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055)**2.4
    return tuple(f(x) for x in bytes.fromhex(hexcolor.lstrip('#'))) + (1.,)


def material(name, hexcolor, metal=0, rough=.48, glow=0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = linear(hexcolor)
    mat.metallic, mat.roughness = metal, rough
    nodes = mat.node_tree.nodes
    shader = nodes.get('Principled BSDF')
    values = shader.inputs
    values['Base Color'].default_value = mat.diffuse_color
    values['Metallic'].default_value = metal
    values['Roughness'].default_value = rough
    if glow:
        values['Emission Color'].default_value = mat.diffuse_color
        values['Emission Strength'].default_value = glow
    return mat


def surface(mat):
    if not isinstance(mat, str):
        return mat
    return bpy.data.materials.get(mat) or material(mat, *PAINTS[mat])


def group(name):
    global _collection
    _collection = bpy.data.collections.get(name)
    if _collection is None:
        _collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(_collection)
    return _collection


def _finish(obj, mat, bevel, sub, segments=3):
    obj.data.materials.append(surface(mat))
    if bevel:
        mod = obj.modifiers.new('Edge radius', 'BEVEL')
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = 'ANGLE'
        mod.angle_limit = radians(28)
        mod.harden_normals = True
        if not sub:
            mod = obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
            mod.keep_sharp = True
    if sub:
        mod = obj.modifiers.new('Surface', 'SUBSURF')
        mod.levels = mod.render_levels = sub
    return obj


def mesh(name, verts, faces, mat, smooth=True, bevel=0, sub=0, *, segments=3):
    # Store the mesh in local coordinates so every component pivots about its own centre.
    coords = np.asarray(verts, dtype=np.float64)
    origin = (coords.max(axis=0) + coords.min(axis=0)) * .5
    data = bpy.data.meshes.new(name)
    data.from_pydata((coords - origin).tolist(), [], faces)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces:
        f.smooth = smooth
    bm.to_mesh(data)
    bm.free()
    data.update()
    obj = bpy.data.objects.new(name, data)
    obj.location = origin
    _collection.objects.link(obj)
    return _finish(obj, mat, bevel, sub, segments)


def oval(x, y, z, rx, ry, n=48, p=1):
    def s(v):
        return math.copysign(abs(v)**p, v)
    return [(x + rx*s(cos(a)), y + ry*s(sin(a)), z) for a in (2*pi*j/n for j in range(n))]


def loft(name, rings, mat, smooth=True, bevel=0, sub=0, caps=True, *, segments=3):
    n = len(rings[0])
    assert all(len(row) == n for row in rings), name
    verts = [v for row in rings for v in row]
    size = len(verts)
    faces = [(a+j, a+(j+1)%n, a+n+(j+1)%n, a+n+j)
             for a in range(0, size-n, n) for j in range(n)]
    if caps:
        faces += [tuple(reversed(range(n))), tuple(range(size-n, size))]
    return mesh(name, verts, faces, mat, smooth, bevel, sub, segments=segments)


def _place(obj, loc, rot=None):
    obj.location = loc
    if rot is not None:
        obj.rotation_euler = rot.to_euler() if isinstance(rot, Matrix) else Euler(rot)
    return obj


def box(name, loc, size, mat, bevel=0, rot=None, segments=3):
    x, y, z = (.5*d for d in size)
    rings = [[(-x,-y,h),(x,-y,h),(x,y,h),(-x,y,h)] for h in (-z,z)]
    obj = loft(name, rings, mat, False, bevel, segments=segments)
    return _place(obj, loc, rot)


def cyl(name, loc, radius, depth, mat, axis=(0,0,1), bevel=0, n=32):
    rings = [oval(0,0,h,radius,radius,n) for h in (-depth/2, depth/2)]
    obj = loft(name, rings, mat, True, bevel)
    for f in obj.data.polygons:
        if len(f.vertices) == n:
            f.use_smooth = False
    return _place(obj, loc, Vector(axis).to_track_quat('Z','Y').to_matrix())


def ball(name, loc, size, mat, rot=None, n=32):
    x, y, z = (.5*d for d in size)
    verts = [(0,0,-z)]
    m = n//2
    for k in range(1,m):
        t = pi*k/m
        verts.extend(oval(0,0,-z*cos(t),x*sin(t),y*sin(t),n))
    last = len(verts)
    verts.append((0,0,z))
    faces = [(0, (i+1)%n+1, i+1) for i in range(n)]
    faces += [(a+i, a+(i+1)%n, a+n+(i+1)%n, a+n+i)
              for a in range(1,last-n,n) for i in range(n)]
    faces += [(last-n+i, last-n+(i+1)%n, last) for i in range(n)]
    return _place(mesh(name, verts, faces, mat), loc, rot)


def tube(name, points, radius, mat, cyclic=False, n=10):
    # Parallel transport keeps the profile from twisting as the path crosses a pole.
    pts = [Vector(p) for p in points]
    if cyclic and (pts[0]-pts[-1]).length < 1e-5:
        pts.pop()
    m = len(pts)
    tangents = []
    for i, pt in enumerate(pts):
        t = Vector()
        if i or cyclic:
            t += (pt-pts[i-1]).normalized()
        if i<m-1 or cyclic:
            t += (pts[(i+1)%m]-pt).normalized()
        tangents.append(t.normalized())
    frames = [tangents[0].orthogonal().normalized()]
    for t0,t in zip(tangents, tangents[1:]):
        frames.append(t0.rotation_difference(t) @ frames[-1])
    twist = 0
    if cyclic:
        end = tangents[-1].rotation_difference(tangents[0]) @ frames[-1]
        twist = atan2(end.cross(frames[0]).dot(tangents[0]), end.dot(frames[0]))
    rings = []
    for i, (pt,t,u) in enumerate(zip(pts,tangents,frames)):
        v = t.cross(u)
        rings.append([pt + radius*(u*cos(a)+v*sin(a))
                      for a in (j*2*pi/n + twist*i/m for j in range(n))])
    if not cyclic:
        return loft(name, rings, mat)
    faces = [(i*n+j, i*n+(j+1)%n, (i+1)%m*n+(j+1)%n, (i+1)%m*n+j)
             for i in range(m) for j in range(n)]
    return mesh(name, [v for row in rings for v in row], faces, mat)
