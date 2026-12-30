"""Three-band EEVEE lighting and local-space normals for the toon portraits."""
import bpy
import numpy as np
from mathutils import Vector

from geom import mat, rgba, xyz
from ink import viewport_color


def _node(tree, kind, x, y, label=''):
    node = tree.nodes.new(kind)
    node.location = x, y
    node.label = label
    return node


def stage(sc):
    """Use a dark environment for shading and a light card for the camera."""
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = 32
    sc.eevee.taa_samples = 16
    sc.render.dither_intensity = 0
    sc.render.filter_size = 1.25
    sc.view_settings.view_transform = 'Standard'
    nt = sc.world.node_tree
    nt.nodes.clear()
    ray = _node(nt, 'ShaderNodeLightPath', -450, 80)
    bg = _node(nt, 'ShaderNodeBackground', -160, 80)
    bg.inputs['Color'].default_value = rgba('EBEFF5')
    nt.links.new(ray.outputs['Is Camera Ray'], bg.inputs['Strength'])
    dst = _node(nt, 'ShaderNodeOutputWorld', 85, 80)
    nt.links.new(bg.outputs[0], dst.inputs[0])
    for name, direction, strength in [
        ('Key | Studio', (-.49, -.70, .52), 3.14),
        ('Rim | Studio', (.73, .62, .26), .67),
    ]:
        lamp = bpy.data.lights.new(name, 'SUN')
        lamp.use_shadow = False
        lamp.energy = strength
        obj = bpy.data.objects.new(name, lamp)
        sc.collection.objects.link(obj)
        obj.location = Vector(direction)*500 + Vector((0,0,200))
        obj.rotation_euler = Vector(direction).to_track_quat('Z','Y').to_euler()
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            sh = area.spaces.active.shading
            sh.use_scene_lights = sh.use_scene_world = True


def _shader(m, blue):
    tree = m.node_tree
    tree.nodes.clear()
    link = tree.links.new
    n = m.name
    base = np.array(m.diffuse_color)
    emission = _node(tree, 'ShaderNodeEmission', 520, 0)
    dst = _node(tree, 'ShaderNodeOutputMaterial', 735, 0)
    link(emission.outputs[0], dst.inputs[0])
    paint = n.startswith('Paint |')
    if paint:
        pigment = _node(tree, 'ShaderNodeVertexColor', -65, 210)
        pigment.layer_name = 'Pigment'
        if not n.startswith('Paint | Face'):
            link(pigment.outputs[0], emission.inputs[0])
            return
    elif n.startswith(('Flat |','Gleam |','Ink |','Line |')):
        emission.inputs[0].default_value = base
        return

    # A white diffuse response measures the actual scene lights. Keep
    # the albedo out of this part so dark fabric has the same terminator.
    diffuse = _node(tree, 'ShaderNodeBsdfDiffuse', -745, -95)
    diffuse.inputs[0].default_value = (1,1,1,1)
    probe = _node(tree, 'ShaderNodeShaderToRGB', -515, -95, 'EEVEE illuminance')
    value = _node(tree, 'ShaderNodeRGBToBW', -290, -95)
    link(diffuse.outputs[0], probe.inputs[0])
    link(probe.outputs[0], value.inputs[0])
    ramp = _node(tree, 'ShaderNodeValToRGB', -70, -95, 'Shadow / base / light')
    link(value.outputs[0], ramp.inputs[0])
    if paint:
        low, high = .16, .81
        shadow = [.90,.56,.57,1] if blue else [.90,.57,.52,1]
        base = np.ones(4)
        light = [1.02,1.04,1.045,1]
    elif n.startswith('Hair |'):
        low, high = .27, .79
        shadow = base*([.46,.46,.62,1] if blue else [.60,.39,.50,1])
        light = base*([1.19,1.19,1.24,1] if blue else [1.10,1.18,1.16,1])
    else:
        low, high = .19, .77
        shadow = base*[.54,.55,.68,1]
        if n.startswith('Skin |'):
            shadow = rgba('EEA79B' if blue else 'ECA38D')
        elif base[0]>.6 and base[2]<.2:
            shadow = base*[.84,.56,.48,1]
        light = base*[1.08,1.1,1.14,1]
        if m.metallic>.2:
            light = base*.4+[.57,.6,.6,.6]
    colors = ramp.color_ramp.elements
    colors[0].position, colors[0].color = low-.008, shadow
    colors[1].position, colors[1].color = low+.008, base
    colors.new(high-.008).color = base
    colors.new(high+.008).color = light if paint else np.minimum(light,1)
    result = ramp.outputs[0]
    if paint:
        mix = _node(tree, 'ShaderNodeMixRGB', 290, 0, 'Blush and fringe')
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1
        link(pigment.outputs[0], mix.inputs[1])
        link(result, mix.inputs[2])
        result = mix.outputs[0]
    link(result, emission.inputs[0])


def _normal_group(face):
    """Blend evaluated surface normals with a local-space guide field."""
    name = 'Normals | Face' if face else 'Normals | Hair'
    g = bpy.data.node_groups.new(name,'GeometryNodeTree')
    g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    blend = g.interface.new_socket(name='Influence',in_out='INPUT',socket_type='NodeSocketFloat')
    blend.min_value, blend.max_value = 0, 1
    blend.default_value = .94 if face else .63
    link = g.links.new
    src = _node(g,'NodeGroupInput',-750,320)
    dst = _node(g,'NodeGroupOutput',655,320)
    if face:
        guide = _node(g,'GeometryNodeInputNamedAttribute',-460,-180)
        guide.data_type = 'FLOAT_VECTOR'
        guide.inputs['Name'].default_value = 'Cheek normals'
    else:
        position = _node(g,'GeometryNodeInputPosition',-740,-140)
        center = _node(g,'GeometryNodeInputNamedAttribute',-740,-260)
        center.data_type = 'FLOAT_VECTOR'
        center.inputs['Name'].default_value = 'Skull center'
        guide = _node(g,'ShaderNodeVectorMath',-465,-170,'Out from the skull')
        guide.operation = 'SUBTRACT'
        link(position.outputs[0],guide.inputs[0])
        link(center.outputs[0],guide.inputs[1])
    unit = _node(g,'ShaderNodeVectorMath',-250,-170)
    unit.operation = 'NORMALIZE'
    link(guide.outputs[0],unit.inputs[0])
    normal = _node(g,'GeometryNodeInputNormal',-260,55)
    mix = _node(g,'ShaderNodeMix',-45,88,'Preserve local form')
    mix.data_type = 'VECTOR'
    link(src.outputs['Influence'],mix.inputs[0])
    link(normal.outputs[0],mix.inputs[4])
    link(unit.outputs[0],mix.inputs[5])
    result = _node(g,'ShaderNodeVectorMath',175,88)
    result.operation = 'NORMALIZE'
    link(mix.outputs[1],result.inputs[0])
    write = _node(g,'GeometryNodeSetMeshNormal',385,320)
    write.mode, write.domain = 'FREE','POINT'
    link(src.outputs['Geometry'],write.inputs['Mesh'])
    link(result.outputs[0],write.inputs['Custom Normal'])
    link(write.outputs[0],dst.inputs['Geometry'])
    return g


def _face_field(obj):
    """Reduce small eyelid and lip shadows while keeping the jaw readable."""
    mesh = obj.data
    p = np.empty(len(mesh.vertices)*3,'f')
    mesh.vertices.foreach_get('co',p)
    world = np.asarray(obj.matrix_world)
    x,d,z = (p.reshape(-1,3)@world[:3,:3].T+world[:3,3]).T
    h = 567-z
    radius = np.interp(h,[298,347,384,399,417,431,445],[54,65,63,57,42,26,5])
    guide = np.stack((x*np.clip(abs(x)/radius,.16,1)**1.8, d-2, (z-192)*.19),axis=1)
    guide[d>=0,2] *= 3
    guide = guide@world[:3,:3]
    guide /= np.maximum(np.linalg.norm(guide,axis=1,keepdims=True),.001)
    attr = mesh.attributes.new('Cheek normals','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',guide.astype('f').ravel())
    # Suppress the inverted shell at the edges of the eye and mouth holes.
    eye = np.hypot((abs(x)-29)/24, (h-374)/16)
    mouth = np.hypot(x/19, (h-419)/13)
    t = np.clip((eye-1)*1.6,0,1)
    # Keep part of the profile stroke at the lips, suppress only the inner edge.
    t = np.minimum(t,np.clip(.39+mouth*.76,0,1))
    weights = np.rint(np.where(d>-23, 1, t*t*(3-2*t))*48).astype(int)
    edge = obj.vertex_groups.new(name='Face outline')
    for weight in np.unique(weights):
        if weight:
            edge.add(np.flatnonzero(weights==weight).tolist(),weight/48,'REPLACE')
    return edge.name


def style(sc,blue):
    bpy.context.view_layer.update()
    outlines = [mat('Line | '+name, color) for name,color in [
        ('Face','593648' if blue else '723D42'), ('Hair','17152F' if blue else '532127'),
        ('Uniform','232239' if blue else '382C37')]]
    for m in outlines:
        m.use_backface_culling = True
    meshes = [o for o in sc.objects if o.type=='MESH' and o.active_material]
    mats = {m for o in meshes for m in o.data.materials if m}
    for m in mats.union(outlines):
        _shader(m,blue)
    face_nodes, hair_nodes = _normal_group(True), _normal_group(False)
    for obj in meshes:
        n = obj.name
        material = obj.active_material.name
        viewport_color(obj)
        if n.startswith(('Detail |','Ink |','Glint |')) or material.startswith(('Gleam |','Ink |')):
            continue
        mask = None
        if n.startswith(('Face |','Neck |','Ear |')):
            line,width = outlines[0],.75
            if n.startswith('Face |'):
                mask = _face_field(obj)
                obj.modifiers.new('Cheek normals','NODES').node_group = face_nodes
        elif material.startswith('Hair |') or n.startswith('Lock |'):
            line,width = outlines[1],.67
            mod = obj.modifiers.new('Crown normals','NODES')
            mod.node_group = hair_nodes
            center = obj.matrix_world.inverted() @ xyz((0,5,353))
            attr = obj.data.attributes.new('Skull center','FLOAT_VECTOR','POINT')
            attr.data.foreach_set('vector',np.tile(np.array(center,'f'),len(obj.data.vertices)))
        elif material.startswith(('Flat |','Paint |','Skin |')):
            continue
        elif max(obj.dimensions)<5 or min(obj.dimensions)<.45:
            continue
        else:
            line,width = outlines[2],.55 if max(obj.dimensions)<40 else .82
        obj.data.materials.append(line)
        shell = obj.modifiers.new('Ink outline','SOLIDIFY')
        shell.thickness, shell.offset = -width, -1
        shell.use_rim = False
        shell.material_offset = len(obj.data.materials)-1
        shell.use_flip_normals = True
        if mask:
            shell.vertex_group = mask
            shell.thickness_vertex_group = 0
