"""Native pose controls for either specialist. No handlers or scripted callbacks."""
from math import cos, sin, pi, radians

import bpy
from mathutils import Matrix, Vector


# Pose axes X and Y point right and up in front view. The bone lengths are
# purely for editing. Panel travel below is in Blender units.
TRAVEL = dict(Eyes=(22, 14), Blink=(0, -15), Lid=(0, -12), Brow=(0, 12),
              Mouth=(22, -16))


def _arc(x, y, rx, ry, a=0, b=2*pi):
    return [(x+rx*cos(a+(b-a)*i/32), y+ry*sin(a+(b-a)*i/32)) for i in range(33)]


def _shape(name, paths):
    # Unlinked widget meshes travel with the armature when appended. They do
    # not show up as scene geometry or receive the character's ink modifier.
    verts, edges = [], []
    for path in paths:
        start = len(verts)
        verts.extend((x, y, 0) for x, y in path)
        edges.extend((j-1, j) for j in range(start+1, len(verts)))
    data = bpy.data.meshes.new('Guide | '+name)
    data.from_pydata(verts, edges, [])
    return bpy.data.objects.new(data.name, data)


def _rig(sc, blue):
    collection = bpy.data.collections.new('06 | Controls')
    sc.collection.children.link(collection)
    arm = bpy.data.armatures.new('Expression controls')
    rig = bpy.data.objects.new('Indigo | Pose' if blue else 'Copper | Pose', arm)
    collection.objects.link(rig)
    rig.show_in_front = True
    arm.show_names = True
    arm.display_type = 'STICK'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    x = 163 if blue else -163
    panel = {'Brow.L': (26, 69), 'Brow.R': (-26, 69),
             'Lid.L': (26, 44), 'Lid.R': (-26, 44),
             'Eyes': (-13, -1), 'Blink': (32, 6), 'Mouth': (0, -49)}
    for name, (u, v) in dict(panel, Guide=(0, 0), Head=(0, 0)).items():
        b = arm.edit_bones.new(name)
        b.head = (0, 0, 162) if name == 'Head' else (x+u, -90, 220+v)
        b.tail = b.head + Vector((0, 0, 12))
        b.use_deform = False
    bpy.ops.object.mode_set(mode='OBJECT')

    def box(u, v, w, h):
        return [(u+w*a, v+h*b) for a,b in [(-1,-1), (1,-1), (1,1), (-1,1), (-1,-1)]]

    tracks = [box(0, 6, 53, 89), box(-13, -1, 22, 14), box(0, -57, 22, 8)]
    for name, (u, v) in panel.items():
        if name not in ('Eyes','Mouth'):
            dy = TRAVEL[name.split('.')[0]][1]
            tracks += [[(u, v), (u, v+dy)], [(u-4, v+dy), (u+4, v+dy)]]
    shape = {
        'Guide': _shape('Travel', tracks),
        'Eyes': _shape('Eyes', [_arc(0, 0, 9, 5), _arc(0, 0, 3, 3)]),
        'Brow': _shape('Brow', [[(-9, -2), (-3, 2), (8, 2), (8, 0), (-3, 0), (-9, -2)]]),
        'Blink': _shape('Blink', [[(-7, 2), (0, -3), (7, 2), (-7, 2)]]),
        'Lid': _shape('Lid', [_arc(0, 0, 8, 4, 0, pi), [(-8, 0), (8, 0)]]),
        'Mouth': _shape('Mouth', [_arc(0, 0, 9, 4), [(-9, 0), (9, 0)]]),
        'Head': _shape('Head', [_arc(0, -7, 89, 45, pi*1.04, pi*1.96),
                               _arc(0, -7, 91, 47, pi*1.04, pi*1.96)])}
    for p in rig.pose.bones:
        key = p.name.split('.')[0]
        p.custom_shape = shape[key]
        p.use_custom_shape_bone_size = False
        p.custom_shape_wire_width = 1 if key == 'Guide' else 2.4
        p.rotation_mode = 'XYZ'
        p.lock_scale = (True,)*3
        p.lock_rotation = (key != 'Head',)*3
        p.lock_location = (key not in ('Eyes', 'Mouth'), key not in TRAVEL, True)
        p.bone.hide_select = key == 'Guide'
        p.bone.color.palette = ('THEME13' if key == 'Guide' else 'THEME04' if key == 'Eyes'
                                else 'THEME03' if key == 'Head' else 'THEME09')
        if key in TRAVEL:
            w, h = TRAVEL[key]
            limit = p.constraints.new('LIMIT_LOCATION')
            limit.owner_space = 'LOCAL'
            limit.use_transform_limit = True
            limit.use_min_x = limit.use_max_x = limit.use_min_y = limit.use_max_y = True
            limit.min_x, limit.max_x = -w, w
            limit.min_y, limit.max_y = ((-h, h) if key == 'Eyes' else (min(0, h), max(0, h)))
    return rig


def _drive(key, rig):
    name, _, side = key.name.partition('.')
    if name not in ('Blink','LookLeft','LookRight','LookUp','LookDown','BrowUp',
                    'Open','Smile','Round'):
        return
    driver = key.driver_add('value').driver
    driver.type = 'SCRIPTED'

    def axis(label, bone, channel=1, sign=1):
        var = driver.variables.new()
        var.name = label
        var.type = 'SINGLE_PROP'
        target = var.targets[0]
        target.id = rig
        target.data_path = f'pose.bones["{bone}"].location[{channel}]'
        travel = TRAVEL[bone.split('.')[0]][channel] * sign
        return f'{label}/{travel}'

    if name in ('Open', 'Smile', 'Round'):
        value = axis('mouth', 'Mouth', int(name == 'Open'), -1 if name == 'Round' else 1)
    elif name == 'BrowUp':
        value = axis('brow', 'Brow.'+side)
    else:
        blink = axis('both', 'Blink')+'+'+axis('lid', 'Lid.'+side)
        if name == 'Blink':
            value = blink
        else:
            value = axis('eye', 'Eyes', int(name in ('LookUp', 'LookDown')),
                         -1 if name in ('LookLeft', 'LookDown') else 1)
            driver.expression = f'min(max({value},0),1)*(1-min(max({blink},0),1)**3)'
            return
    driver.expression = f'min(max({value},0),1)'


def _bind(sc, rig):
    bone = rig.data.bones['Head']
    inverse = (rig.matrix_world @ bone.matrix_local @
               Matrix.Translation((0, bone.length, 0))).inverted()
    bpy.context.view_layer.update()
    head = {obj for c in sc.collection.children_recursive
            if c.name.startswith(('01','02','03','04')) for obj in c.all_objects}
    driven = set()
    for obj in sc.objects:
        if obj.type != 'MESH':
            continue
        if obj in head and not obj.name.startswith('Neck |'):
            world = obj.matrix_world.copy()
            obj.parent = rig
            obj.parent_type = 'BONE'
            obj.parent_bone = 'Head'
            obj.matrix_parent_inverse = inverse
            obj.matrix_basis = world
        keys = obj.data.shape_keys
        if keys and keys not in driven:
            driven.add(keys)
            for key in keys.key_blocks:
                _drive(key, rig)


def _animate(rig, blue):
    def keys(name, rows):
        p = rig.pose.bones[name]
        # Close the loop one frame beyond the playback interval.
        for frame, *v in [*rows, (121, *rows[0][1:])]:
            if name == 'Head':
                p.rotation_euler = tuple(map(radians, v))
                p.keyframe_insert('rotation_euler', frame=frame, group=name)
            else:
                w, h = TRAVEL[name.split('.')[0]]
                p.location = (w*v[0], h*v[-1], 0)
                for i in ((0,1) if w else (1,)):
                    p.keyframe_insert('location', index=i, frame=frame, group=name)

    # Pitch, yaw and roll. Eyes lead each head turn and drift back towards
    # centre as the head catches up. The two speakers take turns.
    if blue:
        keys('Head', [(1,0,0,0),(8,-1,0,1),(19,1,-17,2),(28,0,-23,4),
                      (36,4,-21,3),(43,-2,-19,2),(54,-1,-15,1),(62,2,-14,-2),
                      (70,-2,-12,-3),(79,1,-6,0),(93,2,16,2),(100,0,16,2),
                      (112,-1,1,0),(118,0,0,0)])
        keys('Eyes', [(1,0,0),(7,0,0),(10,-.64,-.06),(24,-.16,.05),
                      (32,-.17,.04),(36,-.13,.30),(42,-.22,-.06),(57,-.18,.02),
                      (59,.28,.03),(75,.16,.01),(80,.68,.1),(92,.16,-.21),
                      (99,.15,-.17),(102,-.47,.1),(114,0,0)])
        keys('Mouth', [(1,.25,0),(18,.18,0),(31,.51,0),(40,.34,.05),
                       (49,.21,0),(53,-.53,.43),(57,-.15,.62),(60,0,.04),
                       (65,.41,.75),(69,.48,.29),(73,-.42,.4),(76,.2,.06),
                       (80,.57,.38),(85,.5,0),(96,.12,0),(114,.25,0)])
        blinks = (35, 87, 104)
        brows = [(1,0,0),(23,.23,.1),(39,0,0),(55,.72,.48),(66,.22,.38),
                 (77,.45,.13),(88,0,0),(102,.18,.14),(115,0,0)]
        lids = [(1,0,0),(25,.05,.04),(46,0,0),(80,.12,.14),(93,0,0)]
    else:
        keys('Head', [(1,0,0,0),(6,-1,1,0),(15,-3,15,-3),(24,1,23,-4),
                      (34,-2,20,-3),(43,2,17,-1),(51,-1,19,1),(66,1,22,3),
                      (73,4,19,1),(79,-1,10,-1),(93,1,-17,-2),(103,0,-14,-1),
                      (115,-1,0,0),(119,0,0,0)])
        keys('Eyes', [(1,0,0),(4,.02,0),(7,.64,.12),(19,.18,-.09),(35,.25,0),
                      (43,.03,.03),(48,.42,.09),(63,.19,.04),(71,.22,.10),
                      (75,-.59,.06),(93,-.23,-.19),(99,-.21,.04),(102,.47,.13),
                      (115,0,0)])
        keys('Mouth', [(1,.65,.4),(6,.52,.18),(10,.19,.04),(15,-.68,.62),
                       (20,.05,.27),(24,.49,.81),(28,.55,.08),(32,.22,.53),
                       (35,-.48,.35),(39,.13,.05),(44,.65,.67),(49,.76,.04),
                       (59,.36,0),(70,.39,0),(77,.81,.25),(84,.54,.04),
                       (99,.32,.04),(110,.59,.27),(117,.65,.4)])
        blinks = (12, 47, 74, 106)
        brows = [(1,0,0),(12,.18,.36),(21,.68,.49),(30,.12,.06),(42,.52,.6),
                 (52,.08,0),(65,.22,.52),(76,.12,.09),(90,0,0),(113,0,0)]
        lids = [(1,0,0),(37,0,0),(46,.12,.17),(56,0,0),(75,.18,.15),(86,0,0)]
    keys('Blink', [(1,0)]+[(t+dt,v) for t in blinks for dt,v in
                           [(-2,0),(0,1),(1,1),(3,.10),(4,0)]])
    for side, i in [('.L',1),('.R',2)]:
        keys('Brow'+side, [(row[0],row[i]) for row in brows])
        keys('Lid'+side, [(row[0],row[i]) for row in lids])
    rig.animation_data.action.name = 'Listen and reply' if blue else 'Greeting'


def build(sc, blue):
    sc.frame_start, sc.frame_end = 1, 120
    sc.render.fps, sc.render.fps_base = 20, 1
    sc.frame_set(1)
    rig = _rig(sc, blue)
    _bind(sc, rig)
    _animate(rig, blue)
    sc.frame_set(1)
    rig.select_set(False)
    rig.hide_set(True)
    return rig
