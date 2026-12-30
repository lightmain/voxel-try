"""Fit the rigid V5.1 rider to the Ultra bike and bake one steering cycle."""
from math import radians, sqrt
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import NAME, OUT, ROOT, CELL, studio

PERSON = ROOT / 'assets/v5/V5.1-parts.blend'
BIKE = PERSON.parent / 'motorbike-ultra' / (NAME + '-motion.blend')
TARGET = OUT / (NAME + '-ride.blend')
RIG = 'Rider | V5.1'
PREFIX = 'Rider | '
SIDES = [(1, '.L'), (-1, '.R')]
SEAT = (0, 24.8, 78.65)
T = Matrix.Translation
V = Vector


def rot(axis, degrees):
    return Matrix.Rotation(radians(degrees), 4, axis)


def place(pivot, target, rotation):
    return T(target) @ rotation @ T(-V(pivot))


def bend(a, b, c, start, end, pole):
    """Intersect two spheres, choosing the knee/elbow towards the pole vector."""
    upper, lower = (b-a).length, (c-b).length
    line = end - start
    span = line.length
    assert abs(upper-lower) < span < upper+lower, (start[:], end[:], span, upper+lower)
    axis = line.normalized()
    along = (span**2 + upper**2 - lower**2) / (2*span)
    outward = (pole - axis*axis.dot(pole)).normalized()
    joint = start + axis*along + outward*sqrt(upper**2 - along**2)

    def limb(p, q, u, v):
        r = (q-p).rotation_difference(v-u).to_matrix().to_4x4()
        return place(p, u, r)
    return limb(a, b, start, joint), limb(b, c, joint, end), joint


def load_rider(scene, names):
    # Bring over the actual V5.1 rest meshes and skeleton, excluding walk keys,
    # foot offsets, settings and studio objects from the walking scene.
    with bpy.data.libraries.load(str(PERSON)) as (src, dst):
        dst.meshes = ['Voxel | '+n for n in names]
        assert len(src.armatures) == 1
        dst.armatures = src.armatures
    collection = bpy.data.collections.new('V5.1 | Rider')
    bpy.data.collections[NAME].children.link(collection)
    arm = dst.armatures[0]
    arm.transform(T((0, 0, -.5)) @ Matrix.Scale(1/CELL, 4))
    rig = bpy.data.objects.new(RIG, arm)
    collection.objects.link(rig)
    rig.parent = scene.objects['chassis']
    rig.show_in_front = True
    for name, mesh in zip(names, dst.meshes):
        assert mesh.name == 'Voxel | '+name
        obj = bpy.data.objects.new(PREFIX+name, mesh)
        collection.objects.link(obj)
        obj.parent = rig
        obj.parent_type = 'BONE'
        obj.parent_bone = name
        bone = arm.bones[name]
        obj.matrix_parent_inverse = (bone.matrix_local @ T((0, bone.length, 0))).inverted()
    bpy.context.view_layer.update()
    return rig


def glove(s, wrist, steer):
    # The palm stays over the grip, with the fingers pointing towards the lever.
    grip = V((s*29, -25.3, 96.9))
    turn = rot('X', -55) @ rot('Z', -90*s)
    anchor = wrist + V((-.8*s, -.4, -7.7))
    return steer @ place(anchor, grip + V((0, 0, 1.35)), turn)


def pose(rest, steer, yaw, lean):
    """All transforms here are relative to the animated chassis."""
    pelvis = place(rest['pelvis'], SEAT, rot('X', 13))
    waist = rest['spine']
    torso_rot = rot('Y', .14*lean) @ rot('X', 36) @ rot('Z', .65*yaw)
    chest = place(waist, pelvis @ waist, torso_rot)
    neck = rest['neck']
    head_rot = rot('Y', -.48*lean) @ rot('Z', .92*yaw) @ rot('X', 6)
    head = place(neck, chest @ neck, head_rot)
    transforms = dict(root=Matrix.Identity(4), pelvis=pelvis, spine=chest,
                      chest=chest, pack=chest, neck=head, head=head)
    for s, suffix in SIDES:
        shoulder, elbow, wrist = [rest[n+suffix] for n in ('upper_arm','forearm','hand')]
        hand = glove(s, wrist, steer)
        upper, lower, _ = bend(shoulder, elbow, wrist, chest @ shoulder, hand @ wrist,
                               V((s*.94, .15, -1)))
        hip, knee, ankle = [rest[n+suffix] for n in ('thigh','shin','foot')]
        foot = place(ankle, (s*25.5, 23, ankle.z+29), rot('Z', 4*s))
        thigh, shin, joint = bend(hip, knee, ankle, V((s*11.1, *SEAT[1:])),
                                  foot @ ankle, V((.34*s, -1, 0)))
        pad_rot = thigh.to_quaternion().slerp(shin.to_quaternion(), .49)
        pad = place(knee, joint, pad_rot.to_matrix().to_4x4())
        for name, m in [('hand', hand), ('upper_arm', upper), ('forearm', lower),
                        ('foot', foot), ('thigh', thigh), ('shin', shin), ('kneepad', pad)]:
            transforms[name+suffix] = m
    return transforms


def animate(scene, rig):
    machine = scene.objects['Ultra | Controls']
    rest = {b.name:b.head_local.copy() for b in rig.data.bones}
    previous = {}
    for frame in range(1, scene.frame_end+2):
        scene.frame_set(frame)
        relative = scene.objects['chassis'].matrix_world.inverted() @ scene.objects['steering'].matrix_world
        yaw, lean = [np.degrees(machine.pose.bones[n].rotation_euler.y) for n in ('steering','root')]
        transforms = pose(rest, relative, yaw, lean)
        for pb in rig.pose.bones:
            n = pb.name
            parent = transforms[pb.parent.name] if pb.parent else Matrix.Identity(4)
            basis = pb.bone.matrix_local
            local = basis.inverted() @ parent.inverted() @ transforms[n] @ basis
            if n in ('root','chest','pack','head') or (frame > 1 and n.startswith(
                    ('pelvis','thigh','shin','kneepad','foot'))):
                continue
            q = local.to_quaternion()
            if n in previous and previous[n].dot(q) < 0:
                q.negate()
            previous[n] = q
            pb.rotation_quaternion = q
            if not pb.bone.use_connect:
                pb.location = local.translation
                pb.keyframe_insert('location', frame=frame, group=n)
            pb.keyframe_insert('rotation_quaternion', frame=frame, group=n)
    rig.animation_data.action.name = 'V5.1 | Ride'
    scene.frame_set(1)


def cameras(scene):
    # A taller composition leaves room for the helmet at full lean.
    for name, scale, height in [('Overhead', 230, 81), ('Front', 212, 87),
                                ('Back', 212, 87), ('Side', 254, 87), ('RearIso', 252, 85)]:
        cam = scene.objects[name]
        cam.data.ortho_scale = scale/CELL
        target = V((0, 0, height/CELL-.5))
        cam.location = target + cam.rotation_euler.to_matrix() @ V((0,0,500))
    scene.camera = scene.objects['Overhead']
    scene.render.resolution_x, scene.render.resolution_y = 1440, 1320
    scene.render.filepath = '//frames/ride-'
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            rv = area.spaces.active.region_3d
            rv.view_location = (0,0,72)
            rv.view_distance = 254
            rv.view_rotation = scene.camera.rotation_euler.to_quaternion()


def verify(scene, names):
    """Measure the reopened motion in world coordinates, including the loop key."""
    rig = scene.objects[RIG]
    rider = [scene.objects[PREFIX+n] for n in names]
    assert len(rider) == 18 and all(o.parent == rig and o.parent_bone == n
                                    for o,n in zip(rider, names))
    frames = scene.frame_end
    assert (scene.frame_start, frames, scene.render.fps) == (1, 144, 24)
    poses, heads, contacts = [], [], []
    with np.load(BIKE.with_suffix('.npz')) as bike:
        vehicle = [scene.objects[n] for n in bike['bones'].tolist()]
        expected = bike['matrices']
    for f in range(1, frames+2):
        scene.frame_set(f)
        original = np.array([np.array(o.matrix_world) for o in vehicle])
        assert np.allclose(original, expected[(f-1) % frames], atol=1e-4)
        poses.append([np.array(o.matrix_world) for o in rider])
        heads.append([(rig.matrix_world @ rig.pose.bones[n].head)[:] for n in names])
        relative = []
        for n in ('hand.L','hand.R','foot.L','foot.R','pelvis'):
            base = scene.objects['steering' if n.startswith('hand') else 'chassis']
            relative.append(np.array(base.matrix_world.inverted() @ scene.objects[PREFIX+n].matrix_world))
        contacts.append(relative)

    poses, heads, contacts = map(np.asarray, (poses, heads, contacts))
    rotation = poses[:,:,:3,:3]
    assert np.allclose(rotation.swapaxes(-1,-2) @ rotation, np.eye(3), atol=1e-5)
    assert np.allclose(np.linalg.det(rotation), 1, atol=1e-5)
    assert np.allclose(poses[-1], poses[0], atol=1e-4)
    assert np.allclose(heads[-1], heads[0], atol=1e-4)
    # Use the pivot of each hand, sole and pelvis to test for drift in the
    # appropriate moving reference frame, not against the stationary ground.
    anchors = np.array([(*rig.data.bones[n].head_local, 1) for n in
                        ('hand.L','hand.R','foot.L','foot.R','pelvis')])
    tracked = (contacts @ anchors[...,None])[...,0]
    drift = np.linalg.norm(tracked-tracked[:1], axis=-1).max(axis=0)
    assert np.allclose(contacts, contacts[:1], atol=2e-4) and drift.max() < 2e-4
    print('Maximum relative drift (cells), hands / feet / pelvis:', drift)
    scene.frame_set(1)
    return poses[:-1], heads[:-1]


def export(poses, heads):
    """Combine the original rest volumes. Each assembly retains its own basis."""
    data = {}
    with np.load(BIKE.with_suffix('.npz')) as bike, np.load(PERSON.with_suffix('.npz')) as person:
        assert np.isclose(bike['cell_cm'], person['cell_cm'])
        for key in ('xyz','cap','palette'):
            data[key] = np.concatenate((bike[key], person[key]))
        for key in ('part','bone','material'):
            table = key+'s'
            data[table] = ['Bike / '+n for n in bike[table]] + ['Rider / '+n for n in person[table]]
            data[key] = np.concatenate((bike[key], person[key]+len(bike[table])))
            assert data[key].min() == 0 and data[key].max() < len(data[table])
        data['matrices'] = np.concatenate((bike['matrices'], poses), axis=1)
        data['joints'] = np.concatenate((bike['joints'], heads), axis=1)
        np.savez_compressed(TARGET.with_suffix('.npz'), **data, fps=bike['fps'], cell_cm=CELL)
    with np.load(TARGET.with_suffix('.npz')) as saved:
        assert saved['matrices'].shape == (144,28,4,4)
        assert np.array_equal(saved['matrices'][:,10:], poses)
        assert np.array_equal(saved['joints'][:,10:], heads)
        print('Verified 144 frames, 28 rigid segments, loop and contact transforms.')


def preview(scene):
    studio.accelerate()
    scene.render.use_persistent_data = True
    folder = OUT / 'preview'
    folder.mkdir(exist_ok=True)
    for frame, view, file in [(1, 'Overhead', 'ride'), (1, 'Side', 'ride-side'),
                              (35, 'RearIso', 'ride-rear')]:
        scene.frame_set(frame)
        studio.render(folder/(file+'.png'), view, 1440, 1320, 36)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with np.load(PERSON.with_suffix('.npz')) as data:
        assert np.isclose(data['cell_cm'], CELL)
        names = data['bones'].tolist()
    bpy.ops.wm.open_mainfile(filepath=str(BIKE))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = NAME + ' | Rider'
    rig = load_rider(scene, names)
    animate(scene, rig)
    cameras(scene)
    bpy.ops.wm.save_as_mainfile(filepath=str(TARGET), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(TARGET))
    export(*verify(bpy.context.scene, names))
    if '--preview' in sys.argv:
        preview(bpy.context.scene)


if __name__ == '__main__':
    main()
