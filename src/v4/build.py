"""Blender background entry point for V4.1 skinning and V4.2 locomotion."""
from pathlib import Path
import sys
import os
import bpy
from mathutils import Vector, Quaternion

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'build/v4'
sys.path.insert(0,str(HERE))
import rig
from motion import FPS, STRIDE, SIDES, joints, pose, step

SOURCE = ROOT/'assets/v2/ultra/V2-ultra.blend'
BOUND = OUT/'V4.1-rig.blend'
WALK = OUT/'V4.2-walk.blend'


def soles(meshes):
    graph = bpy.context.evaluated_depsgraph_get()
    points = {1:[], -1:[]}
    for o in meshes:
        if o.name.startswith('Boot | tread'):
            evaluated = o.evaluated_get(graph)
            s = 1 if evaluated.matrix_world.translation.x>0 else -1
            base = joints(s)[2]
            for v in evaluated.data.vertices:
                p = evaluated.matrix_world @ v.co - base
                points[s].append((p.y,p.z))
    assert all(points.values())
    return points


def animate(arm, points, travel):
    # For a world-space rotation D, the local rotation in a bone's rest frame
    # B is B^-1 * D_parent^-1 * D * B. Translation is confined to root and pelvis.
    clip = bpy.data.actions.new('Walk | Forward 126 cm' if travel else 'Walk | In place')
    arm.animation_data_create().action = clip
    clip.use_fake_user = True
    rest = {b.name:b.matrix_local.to_quaternion() for b in arm.data.bones}
    for frame in range(1,FPS+2):
        offset,rotations,reach = pose(frame,points)
        assert reach > .05,(frame,reach)
        rotations['root'] = Quaternion()
        for name,delta in rotations.items():
            pb = arm.pose.bones[name]
            if name in ('root','pelvis'):
                pb.location = (rest[name].inverted() @ offset if name=='pelvis' else
                               Vector((0,-STRIDE*(frame-1)/FPS if travel else 0,0)))
                pb.keyframe_insert('location',frame=frame,group=name)
            if pb.parent:
                base = rest[name]
                pb.rotation_quaternion = base.inverted() @ rotations[pb.parent.name].inverted() @ delta @ base
                pb.keyframe_insert('rotation_quaternion',frame=frame,group=name)
    for layer in clip.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = 'LINEAR'
                    repeat = curve.modifiers.new('CYCLES')
                    if travel and '["root"]' in curve.data_path:
                        repeat.mode_before = repeat.mode_after = 'REPEAT_OFFSET'
    return clip


def verify(points):
    scene = bpy.context.scene
    arm = bpy.data.objects['V4 | Worker']
    meshes = [o for o in bpy.data.collections['V2-ultra'].all_objects if o.type=='MESH']
    assert len(meshes)==1075 and all(o.parent==arm for o in meshes)
    for obj in meshes:
        if obj.parent_type=='BONE':
            assert obj.parent_bone in arm.data.bones
        else:
            assert all(abs(sum(g.weight for g in v.groups)-1)<1e-4 for v in obj.data.vertices)
    for travel in (True,False):
        arm.animation_data.action = bpy.data.actions['Walk | Forward 126 cm' if travel else 'Walk | In place']
        error = 0
        base = {}
        for frame in range(1,FPS+2):
            scene.frame_set(frame)
            advance = Vector((0,-STRIDE*(frame-1)/FPS if travel else 0,0))
            for s,side in SIDES:
                t = (frame-1+(12 if s==-1 else 0))%FPS
                target = step(t,s,points[s])[0]+advance
                error = max(error,(arm.pose.bones['foot'+side].head-target).length)
            for b in arm.pose.bones:
                if frame==1:
                    base[b.name] = b.matrix.copy()
                if frame==FPS+1:
                    end = b.matrix.copy()
                    end.translation -= advance
                    assert max(abs(u-v) for a,c in zip(base[b.name],end) for u,v in zip(a,c))<.001
        print('Travel',travel,'ankle target maximum error (cm)',error,flush=True)
        assert error<.001


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    os.chdir(OUT)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = 'V4.1 | Rig'
    scene.render.fps,scene.render.fps_base = FPS,1
    scene.frame_start, scene.frame_end = 1,FPS
    scene.sync_mode = 'FRAME_DROP'
    arm = rig.skeleton(scene)
    meshes = rig.bind(scene,arm)
    points = soles(meshes)
    arm.select_set(False)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_location = (0,0,88)
            view.region_3d.view_distance = 279
            view.shading.show_cavity = False
    bpy.ops.wm.save_as_mainfile(filepath=str(BOUND),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(BOUND))
    arm = bpy.data.objects['V4 | Worker']
    scene = bpy.context.scene
    scene.name = 'V4.2 | Walk'
    animate(arm,points,True)
    animate(arm,points,False)
    for frame,label in [(1,'L contact'),(3,'Load'),(7,'Pass'),(10,'Push'),
                        (13,'R contact'),(15,'Load'),(19,'Pass'),(22,'Push')]:
        scene.timeline_markers.new(label,frame=frame)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(WALK),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(WALK))
    verify(points)


if __name__=='__main__':
    main()
