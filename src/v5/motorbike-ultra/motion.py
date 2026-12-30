"""Animate the original Ultra rigid assemblies in Blender, without revoxelizing."""
from math import radians, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / 'assets/v5/motorbike-ultra'
OUT = ROOT / 'build/v5/motorbike-ultra'
PARTS = ASSETS / 'V5.1-motorbike-ultra-parts.blend'
MOTION = OUT / 'V5.1-motorbike-ultra-motion.blend'
FPS = 24
FRAMES = 6 * FPS
TURNS = 2
STEER = 16
LEAN = 14
WHEELS = ('front_wheel', 'rear_wheel')
RIG = 'Ultra | Controls'
GROUND = -.5


def curves(rig):
    action = rig.animation_data.action
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                yield from bag.fcurves


def animate(rig):
    """Angles are around local Y, along each joint's actual rotation axis."""
    bones = rig.pose.bones
    # Root Y is the longitudinal axis. Pitch is applied after lean.
    for bone in bones:
        bone.rotation_mode = 'XYZ'
    bones['root'].rotation_mode = 'YXZ'
    bones['kickstand'].rotation_euler.y = radians(82)

    def rotate(name, frame, angle):
        b = bones[name]
        b.rotation_euler.y = angle
        b.keyframe_insert('rotation_euler', index=1, frame=frame, group=name)

    # Start and end upright. Lead each lean with the steering by six frames.
    for name, amplitude, delay in [('steering', STEER, 0), ('root', LEAN, 6)]:
        for frame, amount in [(1,0), (9+delay,0), (35+delay,1),
                              (107+delay,-1), (135+delay,0), (FRAMES+1,0)]:
            rotate(name, frame, radians(amplitude * amount))
    for name in WHEELS:
        rotate(name, 1, 0)
        rotate(name, FRAMES+1, TURNS*tau)
    rig.animation_data.action.name = 'Ultra | Slalom'
    for curve in curves(rig):
        if any(name in curve.data_path for name in WHEELS):
            for k in curve.keyframe_points:
                k.interpolation = 'LINEAR'
        else:
            for k in curve.keyframe_points:
                k.interpolation = 'BEZIER'
                k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
        curve.update()


def bottom(points, matrix):
    """Exact lowest corner of a set of unit cubes under a rigid transform."""
    row = np.asarray(matrix[2][:])
    return (points @ row[:3]).min() + row[3] - .5*np.abs(row[:3]).sum()


def smooth_loop(values):
    # Filter out the rapid height variation from individual tread blocks.
    k = np.arange(-6, 7)
    weights = np.exp(-.5 * (k / 2.4)**2)
    return sum(w*np.roll(values, i, axis=0) for w,i in zip(weights/weights.sum(), k))


def contact(scene, rig, tires):
    """Pitch and lift the chassis, letting each axle take up the residual travel."""
    root = rig.pose.bones['root']
    wheels = [scene.objects[name] for name in WHEELS]
    supports = []
    for frame in range(1, FRAMES+1):
        scene.frame_set(frame)
        # Find the small pitch which puts both lowest corners at the same height.
        pitch = 0.
        for _ in range(3):
            tilt = Matrix.Rotation(pitch, 4, 'X')
            front, rear = [bottom(tires[obj.name], tilt @ obj.matrix_world) for obj in wheels]
            span = rig.pose.bones['rear_wheel'].head.y - rig.pose.bones['front_wheel'].head.y
            pitch += (front - rear) / span
        supports.append((pitch, GROUND - .5*(front+rear)))
    track = smooth_loop(np.array(supports))
    for i,(pitch,lift) in enumerate(np.vstack((track, track[:1])), 1):
        root.rotation_euler.x = pitch
        root.location.z = lift
        root.keyframe_insert('rotation_euler', index=0, frame=i, group=root.name)
        root.keyframe_insert('location', index=2, frame=i, group=root.name)

    # Compute the residual before inserting any translation keys. A wheel's
    # location is expressed in its unspun local basis, after parent motion.
    travel = []
    for frame in range(1, FRAMES+1):
        scene.frame_set(frame)
        offsets = []
        for obj in wheels:
            b = rig.pose.bones[obj.name]
            dz = GROUND - bottom(tires[obj.name], obj.matrix_world)
            basis = b.matrix.to_3x3() @ b.rotation_euler.to_matrix().transposed()
            offsets.append(basis.transposed() @ Vector((0,0,dz)))
        travel.append(offsets)
    for frame,offsets in enumerate(travel + travel[:1], 1):
        for name,offset in zip(WHEELS, offsets):
            b = rig.pose.bones[name]
            b.location = offset
            b.keyframe_insert('location', frame=frame, group=name)
    print('Chassis pitch and lift range:', track.min(0), track.max(0))
    print('Maximum axle travel in cells:', np.linalg.norm(travel, axis=2).max(0))


def sample(scene, names, tires):
    """Check ground contact, binding and the seam in the actual evaluated poses."""
    rig = scene.objects[RIG]
    bones = rig.pose.bones
    matrices, joints, angles = [], [], []
    errors = []
    for frame in range(1, FRAMES+2):
        scene.frame_set(frame)
        pose = np.array([np.array(scene.objects[n].matrix_world) for n in names])
        heads = np.array([bones[n].head[:] for n in names])
        matrices.append(pose)
        joints.append(heads)
        angles.append([bones[n].rotation_euler.y for n in (*WHEELS, 'steering', 'root')])
        for name in WHEELS:
            obj = scene.objects[name]
            errors.append(abs(bottom(tires[name], obj.matrix_world) - GROUND))
            # Wheel centre follows the steered or stationary axle, even while spinning.
            assert (obj.matrix_world @ bones[name].bone.head_local - bones[name].head).length < 1e-4
            assert bones[name].location.length < 1.0
        for name, m in zip(names, pose):
            obj = scene.objects[name]
            assert obj.parent == rig and obj.parent_bone == name
            r = m[:3,:3]
            assert np.allclose(r.T @ r, np.eye(3), atol=1e-5)
            assert np.isclose(np.linalg.det(r), 1, atol=1e-5)
            if name not in WHEELS:
                assert min((obj.matrix_world @ Vector(p)).z for p in obj.bound_box) > GROUND
    assert np.allclose(matrices[-1], matrices[0], atol=1e-4)
    assert np.allclose(joints[-1], joints[0], atol=1e-4)
    a = np.degrees(angles)
    assert np.allclose(np.diff(a[:,:2], axis=0), 360*TURNS/FRAMES, atol=1e-4)
    assert np.allclose(a[:,2:].max(0), [STEER, LEAN], atol=1e-4)
    assert np.allclose(a[:,2:].min(0), [-STEER, -LEAN], atol=1e-4)
    print('Maximum contact error in cells:', max(errors))
    assert max(errors) < 1e-4
    return np.array(matrices[:-1]), np.array(joints[:-1])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with np.load(PARTS.with_suffix('.npz')) as data:
        static = {k:data[k] for k in data if k not in ('matrices','joints','fps')}
    names = static['bones'].tolist()
    tires = {n:static['xyz'][static['bone']==names.index(n)].astype(float) for n in WHEELS}
    bpy.ops.wm.open_mainfile(filepath=str(PARTS))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = 'V5.1-motorbike-ultra | Motion'
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.render.fps, scene.render.fps_base = FPS, 1
    scene.sync_mode = 'NONE'
    scene.render.filepath = '//frames/ultra-'
    rig = scene.objects[RIG]
    assert rig.animation_data is None
    animate(rig)
    contact(scene, rig, tires)
    for frame,label in [(1,'Straight'),(35,'Steer L'),(41,'Lean L'),
                        (107,'Steer R'),(113,'Lean R')]:
        scene.timeline_markers.new(label, frame=frame)
    scene.camera = scene.objects['Overhead']
    scene.camera.data.ortho_scale *= 1.10
    scene.objects['Front'].data.ortho_scale *= 1.10
    scene.objects['Back'].data.ortho_scale *= 1.10
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_distance *= 1.09
    matrices, joints = sample(scene, names, tires)
    np.savez_compressed(MOTION.with_suffix('.npz'), **static, matrices=matrices,
                        joints=joints, fps=FPS)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(MOTION), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(MOTION))
    scene = bpy.context.scene
    assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, FRAMES, FPS)
    pose, centres = sample(scene, names, tires)
    with np.load(MOTION.with_suffix('.npz')) as data:
        assert np.allclose(data['matrices'], pose, atol=1e-5)
        assert np.allclose(data['joints'], centres, atol=1e-5)
    print('Verified', FRAMES, 'frames,', len(names), 'rigid segments and a seamless loop.')


if __name__ == '__main__':
    main()
