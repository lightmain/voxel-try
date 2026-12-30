"""Generate separate editable Blender busts and aligned comparison renders."""
from pathlib import Path
import sys
from math import sin,cos,radians

import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT/'build/v5/bust'
sys.path[:0] = [str(HERE),str(HERE.parent)]
from geom import xyz, group
import hair,eyes,uniform,comms
from face import Portrait
from studio import accelerate

ANGLES = dict(front=(0,1.4), three=(33,4), profile=(-90,1.4), left=(-34,4), back=(152,9))
LOOK = (0,0,414)


def aim(o,point):
    o.rotation_euler = (Vector(point)-o.location).to_track_quat('-Z','Y').to_euler()


def view(sc,a,e,size,center):
    a,e = radians(a),radians(e)
    c = sc.camera
    c.data.ortho_scale = size
    c.location = Vector(center)+700*Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    aim(c,center)


def studio(title):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene
    sc.name = title
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.8/1140
    sc.render.engine = 'CYCLES'
    sc.render.resolution_x = sc.render.resolution_y = 1200
    sc.render.resolution_percentage = 100
    sc.cycles.samples = 64
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 2
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.world = bpy.data.worlds.new('Day')
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    bg = nt.nodes.get('Background')
    bg.inputs[0].default_value = (.83,.88,1,1)
    bg.inputs[1].default_value = .32
    ray = nt.nodes.new('ShaderNodeLightPath')
    ray.location = (-600,-140)
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.location = (80,20)
    paper = nt.nodes.new('ShaderNodeBackground')
    paper.inputs[0].default_value = (.79,.815,.83,1)
    paper.location = (-190,-190)
    nt.links.new(ray.outputs['Is Camera Ray'],mix.inputs[0])
    nt.links.new(bg.outputs[0],mix.inputs[1])
    nt.links.new(paper.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs[0])
    lights = group('Studio')
    for name,loc,width,power,color in [
        ('Softbox',(-290,-405,540),390,2590000,(1,.90,.82)),
        ('Fill',(360,-320,235),360,1070000,(.75,.86,1)),
        ('Rim',(220,245,495),290,2230000,(1,.92,.82)),
        ('Edge',(-295,175,255),220,1260000,(.72,.88,1))]:
        lamp = bpy.data.lights.new(name,'AREA')
        lamp.shape = 'DISK'
        lamp.size,lamp.energy,lamp.color = width,power,color
        obj = bpy.data.objects.new(name,lamp)
        lights.objects.link(obj)
        obj.location = loc
        aim(obj,(0,0,165))
        obj.hide_set(True)
    data = bpy.data.cameras.new('Portrait')
    data.type,data.clip_end = 'ORTHO',5000
    cam = bpy.data.objects.new('Portrait',data)
    lights.objects.link(cam)
    cam.hide_set(True)
    sc.camera = cam
    view(sc,*ANGLES['three'],355,xyz(LOOK))
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space = area.spaces.active
            space.shading.color_type = 'VERTEX'
            space.overlay.show_overlays = False
            space.region_3d.view_distance = 448
            space.region_3d.view_rotation = cam.rotation_euler.to_quaternion()
            space.region_3d.view_location = xyz(LOOK)
            space.region_3d.view_perspective = 'ORTHO'
    return sc


def build(anime):
    title = 'V5.1-withface'+('-anime' if anime else '')+'-bust'
    sc = studio(title)
    face = Portrait(anime)
    face.head()
    eyes.build(face)
    group('03 | Hair')
    hair.build(anime)
    group('04 | Communications')
    comms.build(anime)
    group('05 | Uniform')
    uniform.build(anime)
    # Make vertex colours visible immediately in Blender's solid viewport.
    for obj in sc.objects:
        if obj.type!='MESH' or obj.data.color_attributes.active_color:
            continue
        color = np.tile(np.array(obj.active_material.diffuse_color,dtype='f'),(len(obj.data.vertices),1))
        from face import colorize
        colorize(obj,color)
    path = OUT/(title+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    verify(sc)
    return sc


def verify(sc):
    graph = bpy.context.evaluated_depsgraph_get()
    counts = [0,0,0]
    for obj in sc.objects:
        if obj.type!='MESH':
            continue
        m = obj.evaluated_get(graph).data
        assert len(m.polygons) and len(m.materials) and m.color_attributes.active_color, obj.name
        pts = np.empty(3*len(m.vertices),'f')
        m.vertices.foreach_get('co',pts)
        assert np.isfinite(pts).all()
        idx = np.empty(len(m.polygons),'i')
        m.polygons.foreach_get('material_index',idx)
        assert idx.min()>=0 and idx.max()<len(m.materials)
        counts[0] += 1
        counts[1] += len(m.vertices)
        counts[2] += len(m.polygons)
    assert len([o for o in sc.objects if o.name.startswith('Iris |')])==2
    assert len([o for o in sc.objects if o.name.startswith('Shoulder cap')])==2
    assert not any(i.source=='FILE' and i.users and not i.packed_file for i in bpy.data.images)
    print('Verified', sc.name, 'objects, vertices, polygons:',counts,flush=True)


def render(sc,name,params,size,look,res,samples):
    view(sc,*params,size,look)
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.cycles.samples = samples
    sc.render.filepath = str(OUT/(name+'.png'))
    print('Rendering',name,flush=True)
    bpy.ops.render.render(write_still=True)


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    for anime,version in enumerate(['copper','indigo']):
        sc = build(bool(anime))
        if '--cpu' not in sys.argv:
            accelerate(sc)
        else:
            sc.cycles.samples = 6
            sc.cycles.use_adaptive_sampling = True
            sc.render.use_persistent_data = True
        for name,params in ANGLES.items():
            if '--draft' in sys.argv:
                if name!='back':
                    render(sc,version+'-'+name,params,352,xyz(LOOK),780,6 if '--cpu' in sys.argv else 12)
            else:
                render(sc,version+'-'+name,params,354,xyz(LOOK),1080,48)
        if '--draft' in sys.argv:
            continue
        for name in ('front','three','profile'):
            render(sc,version+'-face-'+name,ANGLES[name],239,xyz((0,0,370)),760,42)
        if '--orbit' in sys.argv:
            (OUT/'frames').mkdir(exist_ok=True)
            for i in range(120):
                angle = 2*np.pi*i/120+.30
                render(sc,f'frames/{version}-{i:03}',(91*sin(angle),3+3*cos(2*angle)),
                       360,xyz(LOOK),560,12)
        render_voxels(version,bool(anime))


def render_voxels(version,anime):
    # Reuse the actual resting meshes. Convert their grid units to sheet pixels.
    title = 'V5.1-withface'+('-anime' if anime else '')
    path = ROOT/'assets/v5'/title/(title+'-rest.blend')
    sc = studio('Voxel reference')
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.objects = [n for n in src.objects if n in
                       ('head','chest','pack','upper_arm.L','upper_arm.R')]
    for obj in dst.objects:
        sc.collection.objects.link(obj)
        obj.scale = (3.75,)*3
        obj.location.z = 567-1395.625
    if '--cpu' not in sys.argv:
        accelerate(sc)
    for name in ('front','three','profile'):
        render(sc,version+'-voxel-'+name,ANGLES[name],239,xyz((0,0,370)),760,42)


if __name__=='__main__':
    main()
