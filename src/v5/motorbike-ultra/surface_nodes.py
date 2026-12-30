"""Cycles surfaces in object space, with highlights confined to convex edges."""
import bpy
import numpy as np

from build import forge
from finishes import FINISHES, TINTS

EDGE = 'Edge distances'


def edge_distances(mesh, occupied):
    """Four distance fields per square, one per edge. 1 disables a hidden edge."""
    # The two corners on an exposed edge have distance 0, the opposite pair 1.
    # Interpolation across the face gives the distance in units of one cell.
    n = len(mesh.polygons)
    verts = np.empty((len(mesh.vertices), 3), np.float32)
    loops = np.empty(4*n, np.int32)
    normals = np.empty((n, 3), np.float32)
    mesh.vertices.foreach_get('co', verts.ravel())
    mesh.loops.foreach_get('vertex_index', loops)
    mesh.polygons.foreach_get('normal', normals.ravel())
    corners = verts[loops].reshape(n, 4, 3)
    centers = corners.mean(axis=1)
    cells = centers - .5*normals
    steps = corners + np.roll(corners, -1, axis=1) - 2*centers[:, None]
    adjacent = (cells[:, None] + steps).astype(np.int32)
    distances = np.ones((n, 4, 4), np.float32)
    for i in range(4):
        inside = [tuple(p) in occupied for p in adjacent[:, i].tolist()]
        distances[:, i, i] = distances[:, (i+1) % 4, i] = inside
    attr = mesh.color_attributes.new(name=EDGE, type='BYTE_COLOR', domain='CORNER')
    attr.data.foreach_set('color', distances.ravel())


def node(tree, kind, x, y=0):
    result = tree.nodes.new(kind if kind == 'NodeGroupOutput' else 'ShaderNode'+kind)
    result.location = x, y
    return result


def edge_normal():
    """Shape only the reflected light. No geometry modifier or per-frame sampling."""
    tree = bpy.data.node_groups.new('Outer edges', 'ShaderNodeTree')
    tree.interface.new_socket(name='Normal', in_out='OUTPUT', socket_type='NodeSocketVector')
    link = tree.links.new
    attr = node(tree, 'VertexColor', -1100)
    attr.layer_name = EDGE
    channels = node(tree, 'SeparateColor', -900)
    link(attr.outputs['Color'], channels.inputs[0])

    def minimum(a, b, x, y):
        op = node(tree, 'Math', x, y)
        op.operation = 'MINIMUM'
        link(a, op.inputs[0])
        link(b, op.inputs[1])
        return op.outputs[0]

    rg = minimum(channels.outputs[0], channels.outputs[1], -690, 130)
    ba = minimum(channels.outputs[2], attr.outputs['Alpha'], -690, -90)
    nearest = minimum(rg, ba, -480, 0)
    curve = node(tree, 'MapRange', -280)
    curve.interpolation_type = 'SMOOTHSTEP'
    curve.inputs['From Max'].default_value = .135
    link(nearest, curve.inputs[0])
    bump = node(tree, 'Bump', -70)
    bump.inputs['Distance'].default_value = .058
    link(curve.outputs[0], bump.inputs['Height'])
    link(bump.outputs[0], node(tree, 'NodeGroupOutput', 160).inputs[0])
    return tree


# Noise scale, distance for bump shading (cells), tone and roughness variation.
GRAIN = {
    'powder': (4.8, .013, .09, .08),
    'sand':   (3.1, .044, .22, .15),
    'rubber': (3.8, .050, .25, .12),
    'hide':   (2.5, .042, .30, .19),
    'brush':  (1.0, .014, .20, .18),
    'rib':    (1.5, .018, .16, .10),
    'twill':  (1.2, .019, .15, .07),
}


def grain_group(kind, edges):
    """Build each pattern once. The object's rest coordinates follow its bone."""
    scale, relief, tone, spread = GRAIN[kind]
    tree = bpy.data.node_groups.new('Texture / '+kind, 'ShaderNodeTree')
    for name, socket in [('Normal', 'Vector'), ('Tone', 'Float'), ('Roughness offset', 'Float')]:
        tree.interface.new_socket(name=name, in_out='OUTPUT', socket_type='NodeSocket'+socket)
    link = tree.links.new
    output = node(tree, 'NodeGroupOutput', 310)
    coords = node(tree, 'TexCoord', -1100).outputs['Object']
    if kind == 'brush':
        stretch = node(tree, 'VectorMath', -875)
        stretch.operation = 'MULTIPLY'
        stretch.inputs[1].default_value = (1.6, .36, 6.5)
        link(coords, stretch.inputs[0])
        coords = stretch.outputs[0]
    if kind in ('twill', 'rib'):
        tex = node(tree, 'TexWave', -625)
        tex.bands_direction = 'DIAGONAL'
        tex.inputs['Distortion'].default_value = .85 if kind == 'twill' else .24
    else:
        tex = node(tree, 'TexNoise', -625)
    tex.inputs['Scale'].default_value = scale
    tex.inputs['Detail'].default_value = 2
    link(coords, tex.inputs['Vector'])
    base = node(tree, 'Group', -415, 210)
    base.node_tree = edges
    bump = node(tree, 'Bump', -135, 240)
    bump.inputs['Distance'].default_value = relief
    link(base.outputs[0], bump.inputs['Normal'])
    link(tex.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs[0], output.inputs['Normal'])
    for i, (center, delta) in enumerate(((1, tone), (0, spread))):
        shift = node(tree, 'MapRange', -135, -40 - i*300)
        shift.inputs['To Min'].default_value = center - delta
        shift.inputs['To Max'].default_value = center + delta
        link(tex.outputs['Fac'], shift.inputs[0])
        link(shift.outputs[0], output.inputs[i+1])
    return tree


def material(key, origin, edges, patterns):
    assembly, role, color = key
    spec = FINISHES[role]
    name = ' / '.join(key)
    if role in ('glass', 'visor'):
        # Keep the transparent windshield and the original height ramp of the visor.
        mat = origin.copy()
        mat.name = name
        if role == 'glass':
            return mat
    else:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        tint = TINTS.get(role, {}).get(color)
        mat.diffuse_color = forge.linear(tint) if tint else origin.diffuse_color[:]
    mat.metallic, mat.roughness = spec.metal, spec.rough
    tree = mat.node_tree
    link = tree.links.new
    bs = tree.nodes['Principled BSDF']
    bs.label = spec.label
    inputs = bs.inputs
    inputs['Base Color'].default_value = mat.diffuse_color
    inputs['Metallic'].default_value = spec.metal
    inputs['Roughness'].default_value = spec.rough
    inputs['Coat Weight'].default_value = spec.coat
    inputs['Coat Roughness'].default_value = .12 if spec.coat > .5 else .24
    inputs['Sheen Weight'].default_value = spec.sheen
    inputs['Emission Color'].default_value = mat.diffuse_color
    inputs['Emission Strength'].default_value = spec.glow
    if role == 'visor':
        ramp = next(n for n in tree.nodes if n.type == 'VALTORGB').color_ramp
        for e, z, rgb in zip(ramp.elements, (.36, .47, .57, .68),
                             ('ffca42', 'ff8707', 'b74806', '511809')):
            e.position, e.color = z, forge.linear(rgb)
        return mat

    pattern = node(tree, 'Group', -835, -65)
    pattern.node_tree = patterns.get(spec.grain, edges)
    link(pattern.outputs[0], inputs['Normal'])
    if spec.coat:
        link(pattern.outputs[0], inputs['Coat Normal'])
    factor = None
    if assembly == 'Bike' and not spec.glow and role != 'mirror':
        grid = node(tree, 'Group', -835, 190)
        grid.node_tree = bpy.data.node_groups['Cell edge']
        factor = grid.outputs[0]
    if spec.grain:
        rough = node(tree, 'Math', -410, -110)
        rough.operation = 'ADD'
        rough.inputs[0].default_value = spec.rough
        link(pattern.outputs['Roughness offset'], rough.inputs[1])
        link(rough.outputs[0], inputs['Roughness'])
        tone = pattern.outputs['Tone']
        if factor:
            multiply = node(tree, 'Math', -640, 185)
            multiply.operation = 'MULTIPLY'
            link(factor, multiply.inputs[0])
            link(tone, multiply.inputs[1])
            tone = multiply.outputs[0]
        factor = tone
    if factor:
        tint = node(tree, 'VectorMath', -410, 185)
        tint.operation = 'SCALE'
        tint.inputs[0].default_value = mat.diffuse_color[:3]
        link(factor, tint.inputs['Scale'])
        link(tint.outputs[0], inputs['Base Color'])
    return mat
