"""Render actual quad borders on the two trunk segments, before and after."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from greedy import SOURCE, OUT, node
from render import sheet, studio


def outline(mesh):
    vertices = np.empty((len(mesh.vertices), 3), 'f')
    loops = np.empty(len(mesh.loops), 'i4')
    mesh.vertices.foreach_get('co', vertices.ravel())
    mesh.loops.foreach_get('vertex_index', loops)
    p = vertices[loops].reshape(-1, 4, 3)
    sizes = np.linalg.norm(p[:, [1, 3]]-p[:, :1], axis=2)
    d = np.tile(sizes, (1, 2))[:, None, :] * np.array(
        [[0,0,1,1], [1,0,0,1], [1,1,0,0], [0,1,1,0]], 'f')
    attr = mesh.color_attributes.new(name='Wire', type='FLOAT_COLOR', domain='CORNER')
    attr.data.foreach_set('color', d.ravel())


def draw_edges(mat):
    tree = mat.node_tree
    link = tree.links.new
    attr = node(tree, 'VertexColor', -1100)
    attr.layer_name = 'Wire'
    rgb = node(tree, 'SeparateColor', -900)
    link(attr.outputs[0], rgb.inputs[0])
    d = rgb.outputs[0]
    for other in (rgb.outputs[1], rgb.outputs[2], attr.outputs[1]):
        minimum = node(tree, 'Math', -700)
        minimum.operation = 'MINIMUM'
        link(d, minimum.inputs[0])
        link(other, minimum.inputs[1])
        d = minimum.outputs[0]
    gate = node(tree, 'MapRange', -300)
    gate.inputs[1].default_value = .025
    gate.inputs[2].default_value = .065
    gate.inputs[3].default_value = .025
    link(d, gate.inputs[0])
    bs = tree.nodes.get('Principled BSDF')
    multiply = node(tree, 'VectorMath', -50)
    multiply.operation = 'SCALE'
    multiply.inputs[0].default_value = mat.diffuse_color[:3]
    link(gate.outputs[0], multiply.inputs['Scale'])
    link(multiply.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Metallic'].default_value = 0
    bs.inputs['Roughness'].default_value = .8


def render():
    stem = 'V5.4-motorbike-ultra-64'
    paths = []
    for folder, suffix in [(SOURCE, ''), (OUT, '-greedy')]:
        bpy.ops.wm.open_mainfile(filepath=str(folder/(stem+suffix+'.blend')))
        sc = bpy.context.scene
        sc.frame_set(1)
        studio.accelerate()
        cases = [sc.objects['trunk.'+side] for side in 'LR']
        for obj in sc.objects:
            if obj.type == 'MESH' and obj not in cases and obj.parent_type == 'BONE':
                obj.hide_render = True
        for obj in cases:
            outline(obj.data)
        for mat in {m for obj in cases for m in obj.data.materials}:
            draw_edges(mat)
        camera = sc.objects['Overhead']
        center = sum((obj.matrix_world @ Vector(p) for obj in cases for p in obj.bound_box), Vector())/16
        camera.location = center + camera.rotation_euler.to_matrix() @ Vector((0, 0, 450))
        camera.data.ortho_scale = 66
        print('Trunk quads', sum(len(obj.data.polygons) for obj in cases))
        sc.render.resolution_percentage = 100
        paths.append(OUT/('trunk'+suffix+'.png'))
        studio.render(paths[-1], 'Overhead', 1050, 840, 20)
    sheet(paths, OUT/'topology.png')


if __name__ == '__main__':
    render()
