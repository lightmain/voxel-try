"""V7.2 precision flat-shaded voxel-flavored low-poly geometry & palette library.

Every dimension is in centimetres (1 Blender unit = 1 cm), matched to
assets/reference/person.webp normalized to height = 180 cm (z in [0, 180], front = -Y).
"""
import math
from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np

# Rich multi-tone flat palette sampled directly from person.webp.
# Subtle adjacent tonal chips keep pure flat-color surfaces rich and legible
# without relying on noisy procedural bump or image textures.
PAINTS = {
    # Helmet / light neutral armor (warm ivory -> warm stone)
    'ivory_lt': ('ece5dc', 0.04, 0.40),
    'ivory':    ('dfd6cb', 0.05, 0.43),
    'ivory_dk': ('cabfb2', 0.06, 0.47),
    'stone_lt': ('bfb3a6', 0.07, 0.48),
    'stone':    ('a6988b', 0.08, 0.52),
    'stone_dk': ('8a7d71', 0.08, 0.56),

    # Knee pads / glove knuckle / canister / collar (warm bone sand)
    'bone_lt':  ('dcd0c1', 0.05, 0.44),
    'bone':     ('cbbba9', 0.06, 0.48),
    'bone_dk':  ('b2a08e', 0.07, 0.52),

    # Reflective sleeve bands (slightly cool-warm silver white)
    'white_lt': ('e2ded9', 0.05, 0.42),
    'white':    ('d0cbc5', 0.06, 0.46),
    'white_dk': ('b9b4ae', 0.06, 0.50),

    # Jacket / helmet stripe / chest box / boot trim (warm ochre-gold)
    'gold_lt':  ('f5ba2e', 0.06, 0.42),
    'gold':     ('e29e12', 0.06, 0.46),
    'gold_dk':  ('be7d0a', 0.08, 0.50),
    'yellow':   ('ffbe1e', 0.09, 0.36),

    # Goggle lens (rich glossy amber)
    'visor_lt': ('f2b028', 0.14, 0.14),
    'visor':    ('dc8b12', 0.16, 0.16),
    'visor_dk': ('a85f08', 0.18, 0.22),

    # Exposed skin (cheek under goggles, nape, sliver of wrist)
    'skin':     ('8c5a46', 0.00, 0.66),
    'skin_dk':  ('6d4233', 0.00, 0.70),

    # Right-thigh tool accents (burnt safety orange-red)
    'red_lt':   ('d45224', 0.08, 0.38),
    'red':      ('b93f18', 0.08, 0.42),
    'red_dk':   ('8a2c10', 0.10, 0.48),

    # Dark rubber / vents / boot tread / visor frame
    'black':    ('1a191e', 0.02, 0.52),
    'rubber':   ('27262c', 0.03, 0.56),
    'rubber_lt':('343239', 0.04, 0.58),

    # Trousers / dark workwear (warm charcoal with subtle tonal steps)
    'coal':     ('38353b', 0.02, 0.64),
    'cloth_lt': ('524d53', 0.00, 0.72),
    'cloth':    ('464247', 0.00, 0.74),
    'cloth_dk': ('3a363b', 0.00, 0.76),

    # Leather straps / belt / rear utility bag (warm taupe-brown)
    'leather_lt':('756252', 0.02, 0.56),
    'leather':  ('5f4e41', 0.02, 0.60),
    'leather_dk':('47392f', 0.02, 0.64),
    'taupe_lt': ('8a7e75', 0.03, 0.58),
    'taupe':    ('70665e', 0.04, 0.62),
    'taupe_dk': ('58504a', 0.04, 0.66),

    # Tactical armor plates / pouches / pack chassis (cool industrial slate-grey)
    'steel_lt': ('6f727d', 0.36, 0.38),
    'steel':    ('595c66', 0.38, 0.40),
    'steel_dk': ('454852', 0.34, 0.44),
    'slate':    ('3e404a', 0.24, 0.46),

    # Metallic buckles / clips / tubes / rivets
    'silver':   ('c8c2bc', 0.68, 0.28),
    'nickel':   ('a9a098', 0.60, 0.34),
    'brass':    ('b88b4a', 0.54, 0.36),

    # Self-illuminated lamps (headlamp, chest box strip, pack bars)
    'lamp':     ('ffe084', 0.00, 0.20, 7.8),
    'lamp_warm':('f5b324', 0.00, 0.24, 3.6),
}

_collection = None
_root_empty = None
_DEFAULT_CHAMFER = 0.16


def srgb_to_linear(hexcolor):
    def f(c):
        x = c / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return tuple(f(x) for x in bytes.fromhex(hexcolor.lstrip('#'))) + (1.0,)


def material(name, hexcolor, metal=0.0, rough=0.5, glow=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = srgb_to_linear(hexcolor)
    mat.metallic = metal
    mat.roughness = rough
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    if glow:
        bsdf.inputs['Base Color'].default_value = mat.diffuse_color
        bsdf.inputs['Emission Color'].default_value = mat.diffuse_color
        bsdf.inputs['Emission Strength'].default_value = glow
    else:
        # Subtle short-range AO in crevices enhances stepped flat-color paneling
        # without adding any noisy grain or texture maps.
        ao = nodes.new('ShaderNodeAmbientOcclusion')
        ao.samples = 8
        ao.inputs['Distance'].default_value = 3.2
        ao.inputs['Color'].default_value = mat.diffuse_color
        ao_pow = nodes.new('ShaderNodeMath')
        ao_pow.operation = 'POWER'
        ao_pow.inputs[1].default_value = 1.6
        mix = nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 0.42
        mix.inputs[6].default_value = mat.diffuse_color
        links.new(ao.outputs['AO'], ao_pow.inputs[0])
        links.new(ao_pow.outputs['Value'], mix.inputs[7])
        links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    return mat


def surface(mat):
    if not isinstance(mat, str):
        return mat
    return bpy.data.materials.get(mat) or material(mat, *PAINTS[mat])


def init_root(name='V7 | LowPoly'):
    global _root_empty
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    _root_empty = bpy.data.objects.new(name, None)
    _root_empty.empty_display_size = 10
    col.objects.link(_root_empty)
    return col, _root_empty


def group(name, parent_col=None):
    global _collection
    if name in bpy.data.collections:
        _collection = bpy.data.collections[name]
        return _collection
    _collection = bpy.data.collections.new(name)
    if parent_col is not None:
        parent_col.children.link(_collection)
    elif _root_empty is not None and _root_empty.users_collection:
        _root_empty.users_collection[0].children.link(_collection)
    else:
        bpy.context.scene.collection.children.link(_collection)
    return _collection


def create_mesh(name, bm, mat, parent_to_root=True):
    """Finalize a world-space bmesh into a flat-shaded Blender object centered at its bbox."""
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces:
        f.smooth = False
    coords = np.array([v.co[:] for v in bm.verts], dtype=np.float64)
    origin = (coords.max(axis=0) + coords.min(axis=0)) * 0.5
    offset = Vector(origin)
    for v in bm.verts:
        v.co -= offset
    data = bpy.data.meshes.new(name)
    bm.to_mesh(data)
    bm.free()
    data.update()
    data.materials.append(surface(mat))
    obj = bpy.data.objects.new(name, data)
    obj.location = offset
    _collection.objects.link(obj)
    if parent_to_root and _root_empty is not None:
        obj.parent = _root_empty
    return obj


def _orient_matrix(rot):
    if rot is None:
        return Matrix.Identity(4)
    if isinstance(rot, Matrix):
        return rot.to_4x4()
    return Euler(rot).to_matrix().to_4x4()


def _safe_bevel(bm, edges, width):
    if width <= 1e-4 or not edges:
        return
    bmesh.ops.bevel(
        bm,
        geom=list(edges),
        offset=width,
        offset_type='OFFSET',
        segments=1,
        profile=0.5,
        affect='EDGES',
        clamp_overlap=True,
    )
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)


def box(name, center, size, mat, chamfer=_DEFAULT_CHAMFER, rot=None):
    """Crisp flat-shaded box with optional tight 1-segment 45-deg edge catch bevel."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = [float(v) for v in size]
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    if chamfer > 0:
        w = min(chamfer, min(sx, sy, sz) * 0.34)
        _safe_bevel(bm, bm.edges, w)
    xf = Matrix.Translation(Vector(center)) @ _orient_matrix(rot)
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts[:])
    return create_mesh(name, bm, mat)


def taper_box(name, center, size_bot, size_top, height, mat, chamfer=_DEFAULT_CHAMFER,
              rot=None, top_shift=(0.0, 0.0)):
    """Flat-shaded frustum/trapezoid block (great for angled pouches, pouches, visors, shields)."""
    bx, by = size_bot[0] * 0.5, size_bot[1] * 0.5
    tx, ty = size_top[0] * 0.5, size_top[1] * 0.5
    dx, dy = top_shift
    hz = height * 0.5
    pts = [
        (-bx, -by, -hz), (bx, -by, -hz), (bx, by, -hz), (-bx, by, -hz),
        (-tx + dx, -ty + dy, hz), (tx + dx, -ty + dy, hz), (tx + dx, ty + dy, hz), (-tx + dx, ty + dy, hz),
    ]
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new((vs[3], vs[2], vs[1], vs[0]))
    bm.faces.new((vs[4], vs[5], vs[6], vs[7]))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vs[i], vs[j], vs[j + 4], vs[i + 4]))
    if chamfer > 0:
        w = min(chamfer, min(size_bot[0], size_bot[1], size_top[0], size_top[1], height) * 0.30)
        _safe_bevel(bm, bm.edges, w)
    xf = Matrix.Translation(Vector(center)) @ _orient_matrix(rot)
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts[:])
    return create_mesh(name, bm, mat)


def prism(name, center, radius, height, mat, sides=8, chamfer=0.14, axis=(0, 0, 1),
          top_scale=1.0, rot_local=0.0):
    """Flat-shaded polygonal prism aligned with flat faces to axes by default."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=sides,
        radius1=radius,
        radius2=radius * top_scale,
        depth=height,
    )
    bmesh.ops.rotate(
        bm, verts=bm.verts[:], cent=(0, 0, 0),
        matrix=Matrix.Rotation(pi / sides + rot_local, 3, 'Z'),
    )
    if chamfer > 0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        w = min(chamfer, height * 0.28, min(radius, radius * top_scale) * 0.28)
        _safe_bevel(bm, cap_edges, w)
    ax = Vector(axis).normalized()
    q = Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()
    xf = Matrix.Translation(Vector(center)) @ q
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts[:])
    return create_mesh(name, bm, mat)


def oct_ring(cx, cy, z, rx, ry, sides=12, rot_z=0.0, front_scale=1.0, back_scale=1.0,
             left_scale=1.0, right_scale=1.0, squareness=0.82, tilt_y=0.0, tilt_x=0.0):
    """Axis-aligned superellipse ring with crisp voxel-faceted flatness.

    squareness < 1 pulls corners slightly toward a chamfered rectangle (super blocky & clean).
    """
    pts = []
    phase = pi / sides + rot_z
    for i in range(sides):
        a = 2.0 * pi * i / sides + phase
        ca, sa = cos(a), sin(a)
        ux = math.copysign(abs(ca) ** squareness, ca)
        uy = math.copysign(abs(sa) ** squareness, sa)
        dx = ux * rx * (right_scale if ux >= 0 else left_scale)
        dy = uy * ry * (front_scale if uy < 0 else back_scale)
        dz = dy * tilt_y + dx * tilt_x
        pts.append((cx + dx, cy + dy, z + dz))
    return pts


def loft(name, rings, mat, caps=True):
    """Flat-shaded closed loft through equal-length rings."""
    n = len(rings[0])
    assert all(len(r) == n for r in rings), name
    bm = bmesh.new()
    v_rings = [[bm.verts.new(p) for p in r] for r in rings]
    for r0, r1 in zip(v_rings, v_rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if caps:
        bm.faces.new(list(reversed(v_rings[0])))
        bm.faces.new(list(v_rings[-1]))
    return create_mesh(name, bm, mat)


def strap_ring(name, inner_lo, inner_hi, thick, mat, inset=0.15):
    """Closed flat-shaded band wrapping tightly around a limb/waist from two rings."""
    n = len(inner_lo)
    c_lo = sum((Vector(p) for p in inner_lo), Vector()) / n
    c_hi = sum((Vector(p) for p in inner_hi), Vector()) / n

    def offset_ring(ring, center, delta):
        out = []
        for p in ring:
            v = Vector(p)
            d = Vector((v.x - center.x, v.y - center.y, 0.0))
            if d.length > 1e-6:
                d.normalize()
            out.append(tuple(v + d * delta))
        return out

    il_p = offset_ring(inner_lo, c_lo, -inset)
    ih_p = offset_ring(inner_hi, c_hi, -inset)
    ol_p = offset_ring(inner_lo, c_lo, thick)
    oh_p = offset_ring(inner_hi, c_hi, thick)

    bm = bmesh.new()
    il = [bm.verts.new(p) for p in il_p]
    ih = [bm.verts.new(p) for p in ih_p]
    ol = [bm.verts.new(p) for p in ol_p]
    oh = [bm.verts.new(p) for p in oh_p]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ol[i], ol[j], oh[j], oh[i]))
        bm.faces.new((ih[i], ih[j], il[j], il[i]))
        bm.faces.new((oh[i], oh[j], ih[j], ih[i]))
        bm.faces.new((il[i], il[j], ol[j], ol[i]))
    return create_mesh(name, bm, mat)


def curved_plate(name, center, radius, arc_deg, height, thick, mat, segs=6,
                 facing=(0, -1, 0), tilt_x=0.0):
    """Flat-shaded segmented curved armor plate (great for visor, kneepads, helmet bands)."""
    bm = bmesh.new()
    a0 = -radians(arc_deg) * 0.5
    a1 = radians(arc_deg) * 0.5
    r_in = radius - thick * 0.5
    r_out = radius + thick * 0.5
    hz = height * 0.5

    il, ih, ol, oh = [], [], [], []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * i / segs
        sa, ca = sin(a), -cos(a)  # centered facing -Y
        il.append(bm.verts.new((sa * r_in, ca * r_in, -hz)))
        ih.append(bm.verts.new((sa * r_in, ca * r_in, hz)))
        ol.append(bm.verts.new((sa * r_out, ca * r_out, -hz)))
        oh.append(bm.verts.new((sa * r_out, ca * r_out, hz)))
    for i in range(segs):
        bm.faces.new((ol[i], ol[i + 1], oh[i + 1], oh[i]))
        bm.faces.new((ih[i], ih[i + 1], il[i + 1], il[i]))
        bm.faces.new((oh[i], oh[i + 1], ih[i + 1], ih[i]))
        bm.faces.new((il[i], il[i + 1], ol[i + 1], ol[i]))
    bm.faces.new((il[0], ih[0], oh[0], ol[0]))
    bm.faces.new((ol[-1], oh[-1], ih[-1], il[-1]))

    q = Vector((0, -1, 0)).rotation_difference(Vector(facing).normalized()).to_matrix().to_4x4()
    xf = Matrix.Translation(Vector(center)) @ q @ Matrix.Rotation(tilt_x, 4, 'X')
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts[:])
    return create_mesh(name, bm, mat)


def buckle(name, center, w, h, depth, bar, mat, rot=None, pin=False, tongue=False):
    """True hollow rectangular metallic buckle (4 rails + optional center crossbar/pin)."""
    m = _orient_matrix(rot)
    c = Vector(center)
    def place(suffix, lp, sz, b_mat=mat):
        box(f'{name} | {suffix}', c + (m.to_3x3() @ Vector(lp)), sz, b_mat, chamfer=min(bar * 0.22, 0.12), rot=m)
    hw, hh = (w - bar) * 0.5, (h - bar) * 0.5
    place('L', (-hw, 0, 0), (bar, depth, h))
    place('R', (hw, 0, 0), (bar, depth, h))
    place('T', (0, 0, hh), (w, depth, bar))
    place('B', (0, 0, -hh), (w, depth, bar))
    if pin:
        place('pin', (0, 0, 0), (bar * 0.75, depth * 0.85, h - bar * 0.5))
    if tongue:
        place('tongue', (w * 0.14, -depth * 0.18, 0), (w * 0.52, bar * 0.65, bar * 0.75))


def tube(name, points, radius, mat, sides=6, cyclic=False):
    """Flat-shaded polygonal pipe along a 3D polyline."""
    pts = [Vector(p) for p in points]
    rings = []
    m = len(pts)
    for i, p in enumerate(pts):
        if cyclic:
            t = (pts[(i + 1) % m] - pts[(i - 1) % m]).normalized()
        elif i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == m - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(ref).normalized()
        v = t.cross(u).normalized()
        rings.append([
            tuple(p + (u * cos(2 * pi * k / sides + pi / sides) +
                       v * sin(2 * pi * k / sides + pi / sides)) * radius)
            for k in range(sides)
        ])
    if cyclic:
        bm = bmesh.new()
        vr = [[bm.verts.new(p) for p in r] for r in rings]
        for i in range(m):
            r0, r1 = vr[i], vr[(i + 1) % m]
            for k in range(sides):
                j = (k + 1) % sides
                bm.faces.new((r0[k], r0[j], r1[j], r1[k]))
        return create_mesh(name, bm, mat)
    return loft(name, rings, mat, caps=True)


def ribbed_hose(name, points, radius, mat, ring_count=14, sides=8):
    """Voxel-flavored corrugated black/dark hose with raised collars along a polyline."""
    pts = [Vector(p) for p in points]
    tube(f'{name} | core', pts, radius * 0.72, mat, sides=sides)
    seg_lens = [(b - a).length for a, b in zip(pts, pts[1:])]
    total = sum(seg_lens)
    if total < 1e-5:
        return
    for k in range(ring_count):
        dist = total * (k + 0.5) / ring_count
        acc = 0.0
        for a, b, sl in zip(pts, pts[1:], seg_lens):
            if acc + sl >= dist or sl < 1e-6:
                t = 0.0 if sl < 1e-6 else (dist - acc) / sl
                pos = a.lerp(b, t)
                axis = (b - a).normalized()
                prism(f'{name} | rib {k}', pos, radius, (total / ring_count) * 0.58,
                      mat, sides=sides, chamfer=0.10, axis=axis)
                break
            acc += sl


def pouch(name, center, size, mat_body, mat_flap, mat_buckle='yellow', rot=None,
          strap_mat='leather_dk', front_pocket=False):
    """Detailed blocky tactical pouch: chamfered body, stepped flap, webbing strip, buckle."""
    m = _orient_matrix(rot)
    c = Vector(center)
    sx, sy, sz = size

    def pl(suf, lp, sz_, mat_, ch=0.18):
        box(f'{name} | {suf}', c + (m.to_3x3() @ Vector(lp)), sz_, mat_, chamfer=ch, rot=m)

    pl('body', (0, 0, 0), (sx, sy, sz), mat_body, ch=0.22)
    # Recessed lower seam & side edge rib
    pl('base_cap', (0, 0, -sz * 0.44), (sx + 0.25, sy + 0.2, sz * 0.14), mat_body, ch=0.12)
    # Top stepped flap wrapping over front face
    flap_h = sz * 0.34
    pl('flap_top', (0, -0.25, sz * 0.5 - flap_h * 0.22), (sx + 0.35, sy + 0.75, flap_h * 0.55), mat_flap, ch=0.18)
    pl('flap_front', (0, -sy * 0.5 - 0.32, sz * 0.5 - flap_h * 0.58), (sx + 0.2, 0.78, flap_h * 0.72), mat_flap, ch=0.15)
    # Center vertical webbing + latch buckle
    if strap_mat:
        pl('strap', (0, -sy * 0.5 - 0.58, sz * 0.14), (max(1.2, sx * 0.22), 0.55, sz * 0.62), strap_mat, ch=0.08)
    if mat_buckle:
        pl('latch', (0, -sy * 0.5 - 0.78, sz * 0.04), (max(1.5, sx * 0.28), 0.72, max(1.6, sz * 0.18)), mat_buckle, ch=0.10)
        pl('latch_dot', (0, -sy * 0.5 - 1.05, sz * 0.04), (max(0.7, sx * 0.12), 0.35, max(0.7, sz * 0.08)), 'coal', ch=0.04)
    if front_pocket:
        pl('sub', (0, -sy * 0.5 - 0.85, -sz * 0.16), (sx * 0.78, 1.7, sz * 0.52), mat_flap, ch=0.16)


class Local:
    """Mirrored local frame helper for symmetric or asymmetric left/right placement."""
    def __init__(self, side, origin, rot=(0.0, 0.0, 0.0)):
        self.side = side
        self.o = Vector((side * origin[0], origin[1], origin[2]))
        self.r = Matrix.Diagonal((side, 1.0, 1.0)) @ Euler(rot).to_matrix()

    def pt(self, p):
        return self.o + self.r @ Vector(p)

    def mat3(self, rot=(0.0, 0.0, 0.0)):
        return self.r @ Euler(rot).to_matrix() @ Matrix.Diagonal((self.side, 1.0, 1.0))

    def box(self, name, p, size, mat, chamfer=_DEFAULT_CHAMFER, rot=(0.0, 0.0, 0.0)):
        return box(name, self.pt(p), size, mat, chamfer=chamfer, rot=self.mat3(rot))

    def taper_box(self, name, p, sb, st, h, mat, chamfer=_DEFAULT_CHAMFER, rot=(0.0, 0.0, 0.0), top_shift=(0.0, 0.0)):
        return taper_box(name, self.pt(p), sb, st, h, mat, chamfer=chamfer, rot=self.mat3(rot), top_shift=top_shift)

    def prism(self, name, p, radius, height, mat, sides=8, chamfer=0.14, axis=(0, -1, 0), top_scale=1.0, rot_local=0.0):
        ax = self.r @ Vector(axis)
        return prism(name, self.pt(p), radius, height, mat, sides=sides, chamfer=chamfer,
                     axis=ax, top_scale=top_scale, rot_local=rot_local)

    def buckle(self, name, p, w, h, depth, bar, mat, rot=(0.0, 0.0, 0.0), pin=False, tongue=False):
        return buckle(name, self.pt(p), w, h, depth, bar, mat, rot=self.mat3(rot), pin=pin, tongue=tongue)

    def pouch(self, name, p, size, mb, mf, mk='yellow', rot=(0.0, 0.0, 0.0), strap_mat='leather_dk', front_pocket=False):
        return pouch(name, self.pt(p), size, mb, mf, mat_buckle=mk, rot=self.mat3(rot),
                     strap_mat=strap_mat, front_pocket=front_pocket)
