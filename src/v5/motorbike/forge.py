"""Shared geometry and material helpers for V5.1-motorbike.

Coordinate convention matches V2-ultra / V4 / V5.1:
- 1 Blender unit = 1 cm (scene scale_length = 0.01)
- -Y forward, +Y rear, +X rider's left, -X rider's right, +Z up
- Ground contact at z = 0
"""
import math
from math import atan2, cos, pi, radians, sin, sqrt

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

# (sRGB hex, metallic, roughness[, emission_strength])
PAINTS = {
    'yellow':    ('e8a20c', 0.08, 0.36),
    'gold':      ('c27a06', 0.20, 0.38),
    'ochre':     ('8c4e08', 0.28, 0.44),
    'ivory':     ('e6ded0', 0.06, 0.38),
    'bone':      ('c4baaa', 0.10, 0.42),
    'stone':     ('928a7d', 0.14, 0.46),
    'silver':    ('b2b7bc', 0.56, 0.34),
    'nickel':    ('838990', 0.54, 0.38),
    'steel':     ('4c555f', 0.42, 0.40),
    'slate':     ('384048', 0.30, 0.44),
    'gun':       ('272c32', 0.40, 0.42),
    'coal':      ('26292d', 0.02, 0.58),
    'rubber':    ('212327', 0.01, 0.54),
    'sidewall':  ('17191c', 0.01, 0.60),
    'black':     ('0e0f12', 0.02, 0.50),
    'bronze':    ('9e805f', 0.56, 0.38),
    'brass':     ('a67e32', 0.48, 0.38),
    'lamp':      ('ffbe14', 0.00, 0.22, 3.8),
    'amber':     ('ff5a00', 0.00, 0.24, 2.2),
    'tail':      ('d80400', 0.00, 0.24, 2.4),
    'reflector': ('a81c16', 0.08, 0.32),
    'red_btn':   ('c8281c', 0.08, 0.38),
}

_collection = None


def linear(hexcolor):
    def f(c):
        x = c / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return tuple(f(x) for x in bytes.fromhex(hexcolor.lstrip('#'))) + (1.0,)


def material(name, hexcolor, metal=0.0, rough=0.48, glow=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = linear(hexcolor)
    mat.metallic, mat.roughness = metal, rough
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    inp = bsdf.inputs
    inp['Base Color'].default_value = mat.diffuse_color
    inp['Metallic'].default_value = metal
    inp['Roughness'].default_value = rough
    if glow:
        inp['Emission Color'].default_value = mat.diffuse_color
        inp['Emission Strength'].default_value = glow
    return mat


def _special_material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    inp = bsdf.inputs
    if name == 'windshield':
        col = linear('8ca7bc')
        mat.diffuse_color = (col[0], col[1], col[2], 0.48)
        inp['Base Color'].default_value = col
        inp['Metallic'].default_value = 0.08
        inp['Roughness'].default_value = 0.08
        inp['IOR'].default_value = 1.49
        inp['Alpha'].default_value = 0.46
        if 'Transmission Weight' in inp:
            inp['Transmission Weight'].default_value = 0.18
        if 'Coat Weight' in inp:
            inp['Coat Weight'].default_value = 0.72
    elif name == 'mirror':
        col = linear('c8d8e6')
        mat.diffuse_color = col
        inp['Base Color'].default_value = col
        inp['Metallic'].default_value = 0.88
        inp['Roughness'].default_value = 0.06
        if 'Coat Weight' in inp:
            inp['Coat Weight'].default_value = 0.35
    else:
        raise KeyError(name)
    return mat


def surface(mat):
    if not isinstance(mat, str):
        return mat
    if mat in bpy.data.materials:
        return bpy.data.materials[mat]
    if mat in ('windshield', 'mirror'):
        return _special_material(mat)
    return material(mat, *PAINTS[mat])


def group(name):
    global _collection
    _collection = bpy.data.collections.get(name)
    if _collection is None:
        _collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(_collection)
    return _collection


def _finish(obj, mat, bevel=0.0, segments=2):
    obj.data.materials.append(surface(mat))
    if bevel > 0.0:
        mod = obj.modifiers.new('Edge radius', 'BEVEL')
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = 'ANGLE'
        mod.angle_limit = radians(30)
        mod.use_clamp_overlap = True
        mod.harden_normals = False
    return obj


def mesh(name, verts, faces, mat, smooth=False, bevel=0.0, *, segments=2):
    coords = np.asarray(verts, dtype=np.float64)
    origin = (coords.max(axis=0) + coords.min(axis=0)) * 0.5
    data = bpy.data.meshes.new(name)
    data.from_pydata((coords - origin).tolist(), [], faces)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    for f in bm.faces:
        f.smooth = smooth
    bm.to_mesh(data)
    bm.free()
    data.update()
    obj = bpy.data.objects.new(name, data)
    obj.location = origin
    _collection.objects.link(obj)
    return _finish(obj, mat, bevel, segments)


def _place(obj, loc, rot=None):
    obj.location = loc
    if rot is not None:
        if isinstance(rot, Matrix):
            obj.rotation_euler = rot.to_euler()
        elif isinstance(rot, Euler):
            obj.rotation_euler = rot
        else:
            obj.rotation_euler = Euler(rot)
    return obj


def rx(deg):
    return Matrix.Rotation(radians(deg), 3, 'X')


def ry(deg):
    return Matrix.Rotation(radians(deg), 3, 'Y')


def rz(deg):
    return Matrix.Rotation(radians(deg), 3, 'Z')


def box(name, loc, size, mat, bevel=0.0, rot=None, *, segments=2):
    hx, hy, hz = (0.5 * d for d in size)
    verts = [
        (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
        (-hx, -hy,  hz), (hx, -hy,  hz), (hx, hy,  hz), (-hx, hy,  hz),
    ]
    faces = [
        (3, 2, 1, 0), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    return _place(mesh(name, verts, faces, mat, False, bevel, segments=segments), loc, rot)


def oval(x, y, z, rx_r, ry_r, n=32, p=1.0, phase=0.0):
    def s(v):
        return math.copysign(abs(v) ** p, v)
    return [
        (x + rx_r * s(cos(a)), y + ry_r * s(sin(a)), z)
        for a in (phase + 2.0 * pi * j / n for j in range(n))
    ]


def loft(name, rings, mat, smooth=True, bevel=0.0, caps=True, *, segments=2):
    n = len(rings[0])
    assert all(len(r) == n for r in rings), name
    verts = [v for r in rings for v in r]
    size = len(verts)
    faces = [
        (a + j, a + (j + 1) % n, a + n + (j + 1) % n, a + n + j)
        for a in range(0, size - n, n) for j in range(n)
    ]
    if caps:
        faces += [tuple(reversed(range(n))), tuple(range(size - n, size))]
    return mesh(name, verts, faces, mat, smooth, bevel, segments=segments)


def cyl(name, loc, radius, depth, mat, axis=(0, 0, 1), bevel=0.0, n=28, *, ry_r=None):
    rr = radius if ry_r is None else ry_r
    rings = [oval(0, 0, h, radius, rr, n) for h in (-depth * 0.5, depth * 0.5)]
    obj = loft(name, rings, mat, True, bevel)
    for f in obj.data.polygons:
        if len(f.vertices) == n:
            f.use_smooth = False
    rot = Vector(axis).normalized().to_track_quat('Z', 'Y').to_matrix()
    return _place(obj, loc, rot)


def frustum(name, loc, r0, r1, depth, mat, axis=(0, 0, 1), bevel=0.0, n=28):
    rings = [oval(0, 0, -depth * 0.5, r0, r0, n), oval(0, 0, depth * 0.5, r1, r1, n)]
    obj = loft(name, rings, mat, True, bevel)
    for f in obj.data.polygons:
        if len(f.vertices) == n:
            f.use_smooth = False
    rot = Vector(axis).normalized().to_track_quat('Z', 'Y').to_matrix()
    return _place(obj, loc, rot)


def hollow_cyl(name, loc, r_in, r_out, depth, mat, axis=(1, 0, 0), n=40, phase=0.0):
    """Closed annular ring/cylinder centered at loc along axis."""
    hz = depth * 0.5
    verts = []
    for z in (-hz, hz):
        for r in (r_out, r_in):
            for j in range(n):
                a = phase + 2.0 * pi * j / n
                verts.append((r * cos(a), r * sin(a), z))
    # Ring offsets: 0=bot_out, n=bot_in, 2n=top_out, 3n=top_in
    faces = []
    for j in range(n):
        jn = (j + 1) % n
        faces.append((j, jn, 2 * n + jn, 2 * n + j))          # outer
        faces.append((n + jn, n + j, 3 * n + j, 3 * n + jn))  # inner
        faces.append((n + j, n + jn, jn, j))                  # bottom
        faces.append((2 * n + j, 2 * n + jn, 3 * n + jn, 3 * n + j))  # top
    obj = mesh(name, verts, faces, mat, smooth=False)
    rot = Vector(axis).normalized().to_track_quat('Z', 'Y').to_matrix()
    return _place(obj, loc, rot)


def revolved_ring(name, loc, profile_rz, mat, axis=(1, 0, 0), n=48):
    """Closed torus-like solid revolved from a closed 2D (r, z_axial) loop."""
    m = len(profile_rz)
    verts = []
    for j in range(n):
        a = 2.0 * pi * j / n
        ca, sa = cos(a), sin(a)
        for r, za in profile_rz:
            verts.append((r * ca, r * sa, za))
    faces = []
    for j in range(n):
        jn = (j + 1) % n
        for i in range(m):
            inext = (i + 1) % m
            faces.append((j * m + i, jn * m + i, jn * m + inext, j * m + inext))
    obj = mesh(name, verts, faces, mat, smooth=False)
    rot = Vector(axis).normalized().to_track_quat('Z', 'Y').to_matrix()
    return _place(obj, loc, rot)


def bar(name, a, b, width, depth, mat, bevel=0.0, pad=0.0):
    """Rectangular strut from point a to point b."""
    va, vb = Vector(a), Vector(b)
    diff = vb - va
    length = diff.length + pad
    assert length > 1e-4, name
    rot = diff.normalized().to_track_quat('Z', 'X').to_matrix()
    return box(name, (va + vb) * 0.5, (width, depth, length), mat, bevel=bevel, rot=rot)


def rod(name, a, b, radius, mat, n=20, bevel=0.0, pad=0.0):
    """Cylindrical strut from point a to point b."""
    va, vb = Vector(a), Vector(b)
    diff = vb - va
    length = diff.length + pad
    assert length > 1e-4, name
    return cyl(name, (va + vb) * 0.5, radius, length, mat, axis=diff, bevel=bevel, n=n)


def extrude_x(name, pts_yz, x0, x1, mat, bevel=0.0, *, segments=2):
    """Extrude a simple 2D (y, z) polygon from x0 to x1."""
    n = len(pts_yz)
    verts = [(x0, y, z) for y, z in pts_yz] + [(x1, y, z) for y, z in pts_yz]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for j in range(n):
        jn = (j + 1) % n
        faces.append((j, jn, n + jn, n + j))
    return mesh(name, verts, faces, mat, False, bevel, segments=segments)


def extrude_y(name, pts_xz, y0, y1, mat, bevel=0.0, *, segments=2):
    """Extrude a simple 2D (x, z) polygon from y0 to y1."""
    n = len(pts_xz)
    verts = [(x, y0, z) for x, z in pts_xz] + [(x, y1, z) for x, z in pts_xz]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for j in range(n):
        jn = (j + 1) % n
        faces.append((j, jn, n + jn, n + j))
    return mesh(name, verts, faces, mat, False, bevel, segments=segments)


def ball(name, loc, size, mat, rot=None, n=24):
    hx, hy, hz = (0.5 * d for d in size)
    verts = [(0.0, 0.0, -hz)]
    m = n // 2
    for k in range(1, m):
        t = pi * k / m
        verts.extend(oval(0.0, 0.0, -hz * cos(t), hx * sin(t), hy * sin(t), n))
    last = len(verts)
    verts.append((0.0, 0.0, hz))
    faces = [(0, (i + 1) % n + 1, i + 1) for i in range(n)]
    faces += [
        (a + i, a + (i + 1) % n, a + n + (i + 1) % n, a + n + i)
        for a in range(1, last - n, n) for i in range(n)
    ]
    faces += [(last - n + i, last - n + (i + 1) % n, last) for i in range(n)]
    return _place(mesh(name, verts, faces, mat, True), loc, rot)


def tube(name, points, radius, mat, n=12, ry_r=None):
    """Closed smooth swept tube along a polyline using parallel transport."""
    rr = radius if ry_r is None else ry_r
    pts = [Vector(p) for p in points]
    m = len(pts)
    assert m >= 2, name
    tangents = []
    for i, pt in enumerate(pts):
        t = Vector()
        if i > 0:
            t += (pt - pts[i - 1]).normalized()
        if i < m - 1:
            t += (pts[i + 1] - pt).normalized()
        tangents.append(t.normalized())
    ref = Vector((1, 0, 0)) if abs(tangents[0].x) < 0.8 else Vector((0, 1, 0))
    u0 = tangents[0].cross(ref).normalized()
    frames = [u0]
    for t0, t1 in zip(tangents, tangents[1:]):
        frames.append((t0.rotation_difference(t1) @ frames[-1]).normalized())
    rings = []
    for pt, t, u in zip(pts, tangents, frames):
        v = t.cross(u).normalized()
        rings.append([
            pt + u * (radius * cos(a)) + v * (rr * sin(a))
            for a in (2.0 * pi * j / n for j in range(n))
        ])
    return loft(name, rings, mat, smooth=True, caps=True)


def chamfer_box(name, loc, size, mat, chamfer=1.0, rot=None):
    """Octagonal-cornered extruded-style chamfered box along X, safe from self-intersection."""
    hx, hy, hz = (0.5 * d for d in size)
    c = min(chamfer, hx * 0.45, hy * 0.45, hz * 0.45)
    pts = [
        (-hy + c, -hz), (hy - c, -hz), (hy, -hz + c), (hy, hz - c),
        (hy - c, hz), (-hy + c, hz), (-hy, hz - c), (-hy, -hz + c),
    ]
    obj = extrude_x(name, pts, -hx, hx, mat)
    return _place(obj, loc, rot)


def beveled_case(name, loc, size, mat, c=1.4):
    """Clean 3D chamfered rectangular case (3 stacked loft rings, guaranteed manifold)."""
    hx, hy, hz = (0.5 * d for d in size)
    c = min(c, hx * 0.35, hy * 0.35, hz * 0.35)
    def ring(rx_, ry_, z_):
        return [
            (-rx_ + c * 0.5, -ry_, z_), (rx_ - c * 0.5, -ry_, z_),
            (rx_, -ry_ + c * 0.5, z_), (rx_, ry_ - c * 0.5, z_),
            (rx_ - c * 0.5, ry_, z_), (-rx_ + c * 0.5, ry_, z_),
            (-rx_, ry_ - c * 0.5, z_), (-rx_, -ry_ + c * 0.5, z_),
        ]
    rings = [
        ring(hx - c, hy - c, -hz),
        ring(hx, hy, -hz + c),
        ring(hx, hy, hz - c),
        ring(hx - c, hy - c, hz),
    ]
    return _place(loft(name, rings, mat, smooth=False, caps=True), loc)
