"""Emission-based cel shader and live silhouette shells. Works in Cycles and material preview."""
import bpy
import numpy as np
from geom import mat,rgba
from face import colorize


def material(m, key, shadow, bright=None, painted=False, threshold=.12):
    nt = m.node_tree
    nt.nodes.clear()
    def node(kind,x,y):
        n = nt.nodes.new('ShaderNode'+kind)
        n.location = x,y
        return n
    link = nt.links.new
    emit = node('Emission',320,0)
    out = node('OutputMaterial',540,0)
    link(emit.outputs[0],out.inputs['Surface'])
    if painted:
        color = node('VertexColor',30,0)
        color.layer_name = 'Pigment'
        link(color.outputs[0],emit.inputs[0])
    elif shadow is None:
        emit.inputs[0].default_value = key
    else:
        geo = node('NewGeometry',-700,30)
        light = node('VectorMath',-485,30)
        light.operation = 'DOT_PRODUCT'
        light.inputs[1].default_value = (-.515,-.64,.573)
        link(geo.outputs['Normal'],light.inputs[0])
        remap = node('Math',-280,40)
        remap.operation = 'MULTIPLY_ADD'
        remap.inputs[1].default_value = .5
        remap.inputs[2].default_value = .5
        link(light.outputs['Value'],remap.inputs[0])
        ramp = node('ValToRGB',-70,70)
        ramp.label = 'Shadow / base / light'
        ramp.color_ramp.interpolation = 'LINEAR'
        elements = ramp.color_ramp.elements
        elements[0].color = shadow
        elements[0].position = .5+threshold*.5-.006
        elements[1].color = key
        elements[1].position = .5+threshold*.5+.006
        if bright is not None:
            elements.new(.882).color = key
            elements.new(.89).color = bright
        link(remap.outputs[0],ramp.inputs[0])
        link(ramp.outputs[0],emit.inputs[0])


def silhouette(name,color):
    m = mat(name,color)
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    g = nt.nodes.new('ShaderNodeNewGeometry')
    g.location = (-370,280)
    ink = nt.nodes.new('ShaderNodeEmission')
    ink.inputs[0].default_value = rgba(color)
    ink.location = (-370,-20)
    clear = nt.nodes.new('ShaderNodeBsdfTransparent')
    clear.location = (-370,-165)
    mix = nt.nodes.new('ShaderNodeMixShader')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (230,0)
    nt.links.new(g.outputs['Backfacing'],mix.inputs[0])
    nt.links.new(ink.outputs[0],mix.inputs[1])
    nt.links.new(clear.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],out.inputs[0])
    return m


def viewport_color(obj):
    # In solid mode the viewport ignores shader nodes. Preserve the jacket's
    # colour blocks at the corners where two different materials meet.
    data = obj.data
    if data.color_attributes.active_color:
        return
    colors = np.array([m.diffuse_color for m in data.materials],'f')
    if len(colors)==1:
        colorize(obj,np.tile(colors,(len(data.vertices),1)))
        return
    indices = np.empty(len(data.polygons),'i')
    sizes = np.empty_like(indices)
    data.polygons.foreach_get('material_index',indices)
    data.polygons.foreach_get('loop_total',sizes)
    attr = data.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='CORNER')
    attr.data.foreach_set('color',np.repeat(colors[indices],sizes,axis=0).ravel())
    data.color_attributes.active_color = attr


def style(sc,blue):
    for m in list(bpy.data.materials):
        if not m.users or not m.use_nodes:
            continue
        n = m.name
        base = np.array(m.diffuse_color)
        if n.startswith(('Flat |','Gleam |','Ink |','Paint |')):
            material(m,base,None,painted=n.startswith('Paint |'))
        elif n.startswith('Hair |'):
            factor = [.45,.45,.60,1] if blue else [.59,.39,.50,1]
            high = [1.16,1.16,1.21,1] if blue else [1.09,1.16,1.16,1]
            material(m,base,base*factor,np.minimum(base*high,1),threshold=.25)
        else:
            shadow = base*[.54,.55,.68,1]
            if n.startswith('Skin |'):
                shadow = rgba('ECA38D' if not blue else 'EEA79B')
            elif base[0]>.6 and base[2]<.20:
                shadow = base*[.84,.56,.48,1]
            high = np.minimum(base*[1.08,1.1,1.14,1],1)
            if m.metallic>.2:
                high = base*.4+np.array([.57,.6,.6,.6])
            material(m,base,shadow,high,threshold=.17)

    contours = [silhouette('Line | Face','723D42' if not blue else '593648'),
                silhouette('Line | Hair','532127' if not blue else '17152F'),
                silhouette('Line | Uniform','382C37' if not blue else '232239')]
    for obj in sc.objects:
        if obj.type!='MESH':
            continue
        n = obj.name
        m = obj.active_material
        viewport_color(obj)
        if n.startswith(('Detail |','Ink |','Glint |')) or m.name.startswith(('Gleam |','Ink |')):
            continue
        if n.startswith(('Face |','Neck |','Ear |')):
            line,width = contours[0],.77
        elif m.name.startswith('Hair |') or n.startswith('Lock |'):
            line,width = contours[1],.69
        elif m.name.startswith(('Flat |','Paint |','Skin |')):
            continue
        elif max(obj.dimensions)<5 or min(obj.dimensions)<.45:
            continue
        else:
            line,width = contours[2],.55 if max(obj.dimensions)<40 else .82
        obj.data.materials.append(line)
        border = obj.modifiers.new('Ink outline','SOLIDIFY')
        border.thickness = -width
        border.offset = -1
        border.use_rim = False
        border.material_offset = len(obj.data.materials)-1
        border.use_flip_normals = True
