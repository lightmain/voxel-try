"""Blender surface and daylight studio shared by the two exports."""
import bpy
import numpy as np
from math import sin, cos, radians
from mathutils import Vector

VERSION = 'V5.1-withface'


def studio(title):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene
    sc.name = title
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = .01*180/304
    sc.render.engine = 'CYCLES'
    sc.render.resolution_percentage = 100
    sc.render.resolution_x, sc.render.resolution_y = 960,1440
    sc.render.fps = 24
    sc.cycles.samples = 32
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 1
    sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.view_settings.view_transform = 'Standard'
    sc.world = bpy.data.worlds.new('Skylight')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.78,.84,1,1)
    bg.inputs['Strength'].default_value = .29
    for name,pos,size,watts,col in [
        ('Sun',(-230,-305,492),226,3800000,(1,.887,.77)),
        ('Umbrella',(265,-269,238),300,1320000,(.75,.85,1)),
        ('Rim',(184,175,407),185,2850000,(1,.95,.87)),
        ('Bounce',(-220,220,202),270,1360000,(.81,.90,1))]:
        data = bpy.data.lights.new(name,'AREA')
        data.size, data.energy, data.color = size*1.32,watts*.35,col
        ob = bpy.data.objects.new(name,data)
        sc.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (Vector((0,0,178))-ob.location).to_track_quat('-Z','Y').to_euler()
        ob.hide_set(True)
    # A neutral paper floor also forms the backdrop at a low viewing angle.
    bpy.ops.mesh.primitive_plane_add(size=35000, location=(0,0,-.54))
    plane = bpy.context.object
    plane.name = 'Paper'
    mat = bpy.data.materials.new('Shadow')
    mat.use_nodes = True
    nt = mat.node_tree
    emit = nt.nodes.new('ShaderNodeEmission')
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = 94
    ao.inputs['Color'].default_value = (.78,.808,.823,1)
    ao.samples = 8
    nt.links.new(ao.outputs['Color'],emit.inputs['Color'])
    nt.links.new(emit.outputs[0],nt.nodes['Material Output'].inputs[0])
    plane.data.materials.append(mat)
    plane.visible_diffuse = plane.visible_glossy = False
    plane.hide_set(True)
    cam = bpy.data.objects.new('Portrait',bpy.data.cameras.new('Portrait'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.clip_end = 30000
    cam.hide_set(True)
    camera(sc,26,7,343,(0,0,149))
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space = area.spaces.active
            space.shading.color_type = 'MATERIAL'
            space.shading.show_cavity = True
            space.shading.cavity_type = 'WORLD'
            space.overlay.show_relationship_lines = False
            space.overlay.show_floor = False
            space.overlay.show_cursor = False
            space.overlay.show_axis_x = space.overlay.show_axis_y = False
            space.region_3d.view_location = (0,0,149)
            space.region_3d.view_distance = 480
            space.region_3d.view_rotation = cam.rotation_euler.to_quaternion()
            space.region_3d.view_perspective = 'ORTHO'
    return sc


def camera(scene, az, el, size, target):
    a,b = radians(az),radians(el)
    cam = scene.camera
    cam.location = Vector(target)+720*Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale = size


def materials(data, blink=False, anime=False):
    result = []
    for name,rgb in zip(data['materials'].tolist(),data['palette']):
        m = bpy.data.materials.new(name)
        m.diffuse_color = rgb
        m.use_nodes = True
        bs = m.node_tree.nodes['Principled BSDF']
        metal = name in {'graphite','silver','steel','shine'}
        eye = name.startswith('Eye.')
        bs.inputs['Roughness'].default_value = .39 if metal else .77
        bs.inputs['Metallic'].default_value = .42 if metal else 0
        bs.inputs['Specular IOR Level'].default_value = .14 if not metal else .4
        bs.inputs['Base Color'].default_value = rgb
        flesh = name in {'skin','cheek','light','blush','shade','contour','rose','lip'}
        bs.inputs['Emission Strength'].default_value = .31 if eye else (.24 if flesh else .075)
        bs.inputs['Emission Color'].default_value = rgb
        if flesh and anime:
            # Preserve the stepped profile with less shadow contrast on the anime face.
            bs.inputs['Base Color'].default_value = (*(.66*rgb[:3]),1)
            bs.inputs['Emission Strength'].default_value = .47
        if eye and blink:
            row = int(name.split('.')[1])
            line = data['palette'][data['materials'].tolist().index('Eye.0.k')]
            skin = data['palette'][data['materials'].tolist().index('cheek')]
            for frame,level in [(30,0),(31,2),(32,3),(33,3),(34,1),(35,0)]:
                color = rgb if not level or (row>level and level<3) else (line if level==row else skin)
                for key in ['Base Color','Emission Color']:
                    bs.inputs[key].default_value = color
                    bs.inputs[key].keyframe_insert('default_value',frame=frame)
                m.diffuse_color = color
                m.keyframe_insert('diffuse_color',frame=frame)
        result.append(m)
    return result


def surface(collection, name, xyz, color, mats):
    """Emit only exposed quads of this segment, sharing corner vertices."""
    low = xyz.min(axis=0)-1
    size = xyz.max(axis=0)-low+2
    loc = xyz-low
    volume = np.zeros(size,dtype=bool)
    volume[tuple(loc.T)] = True
    assert volume.sum()==len(xyz)
    indices, ids = [],[]
    for axis in range(3):
        for sign in (-1,1):
            unit = np.roll([sign,0,0],axis)
            keep = ~volume[tuple((loc+unit).T)]
            offsets = np.array([[0,0,0],[0,1,0],[0,1,1],[0,0,1]])[::sign].copy()
            offsets[:,0] = int(sign>0)
            p = loc[keep,None,:]+np.roll(offsets,axis,axis=1)
            indices.append(np.ravel_multi_index(p.transpose(2,0,1),size))
            ids.append(color[keep])
    points,loop = np.unique(np.concatenate(indices).ravel(),return_inverse=True)
    coords = np.stack(np.unravel_index(points,size),axis=1)+low-.5
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set('co',coords.astype('f').ravel())
    mesh.loops.add(len(loop))
    mesh.loops.foreach_set('vertex_index',loop.astype('i'))
    mesh.polygons.add(len(loop)//4)
    mesh.polygons.foreach_set('loop_start',np.arange(0,len(loop),4,dtype='i'))
    used,idx = np.unique(np.concatenate(ids),return_inverse=True)
    for i in used:
        mesh.materials.append(mats[i])
    mesh.polygons.foreach_set('material_index',idx.astype('i'))
    mesh.update()
    mesh.shade_flat()
    obj = bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    return obj


def accelerate(sc):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX','CUDA','METAL','HIP'):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
        except (TypeError,RuntimeError):
            continue
        if any(d.type == backend for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type==backend
            sc.cycles.device = 'GPU'
            if backend=='OPTIX':
                sc.cycles.denoiser = 'OPTIX'
            break
    sc.render.use_persistent_data = True
