"""Armature and material-specific binding for the original V2-ultra mesh."""
from collections import defaultdict

import bpy
from mathutils import Matrix, Vector

from motion import PELVIS, SPINE, CHEST, SIDES, joints


def skeleton(scene):
    arm = bpy.data.armatures.new("Worker skeleton")
    rig = bpy.data.objects.new("V4 | Worker",arm)
    scene.collection.objects.link(rig)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    arm.display_type = 'STICK'
    bpy.ops.object.mode_set(mode='EDIT')

    def bone(name, start, end, parent=None):
        b = arm.edit_bones.new(name)
        b.head, b.tail = start,end
        if parent:
            b.parent = arm.edit_bones[parent]
            b.use_connect = (b.head-b.parent.tail).length < .0001
        b.use_deform = name!='root'

    bone('root',(0,0,0),(0,22,0))
    bone('pelvis',PELVIS,SPINE,'root')
    bone('spine',SPINE,CHEST,'pelvis')
    bone('chest',CHEST,(0,0,142),'spine')
    bone('neck',(0,0,142),(0,-.5,150),'chest')
    bone('head',(0,-.5,150),(0,-1,174),'neck')
    bone('pack',(0,11,137),(0,18,116),'chest')
    for s,side in SIDES:
        hip,knee,ankle = joints(s)
        bone('thigh'+side,hip,knee,'pelvis')
        bone('shin'+side,knee,ankle,'thigh'+side)
        bone('foot'+side,ankle,(s*13.9,-14,5),'shin'+side)
        bone('kneepad'+side,knee,(s*12,-10,54),'thigh'+side)
        shoulder = (s*16.4,.5,138)
        elbow = (s*22.8,2.5,114.5)
        wrist = (s*27.3,-1.7,94)
        bone('upper_arm'+side,shoulder,elbow,'chest')
        bone('forearm'+side,elbow,wrist,'upper_arm'+side)
        bone('hand'+side,wrist,(s*28,-3,79),'forearm'+side)
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in arm.bones:
        b.color.palette = ('THEME04' if b.name.endswith('.L') else
                           'THEME03' if b.name.endswith('.R') else 'THEME09')
    return rig


def ramp(a,b,v):
    k = max(0,min(1,(v-a)/(b-a)))
    return k*k*(3-2*k)


def blend(a,b,k):
    return {a:1-k,b:k}


def torso(p):
    if p.z < 117:
        return blend('pelvis','spine',ramp(105,117,p.z))
    return blend('spine','chest',ramp(117,126,p.z))


def pants(p):
    x,_,z = p
    side = '.L' if x>0 else '.R'
    if z < 68:
        return blend('shin'+side,'thigh'+side,ramp(43,67,z))
    # Keep the centre seam continuous as the thighs pass each other.
    leg = (1-ramp(78,100,z)) * (1-ramp(75,84,z)*(1-ramp(0,7,abs(x))))
    return blend('pelvis','thigh'+side,leg)


def binding(obj):
    """Return a bone for rigid hardware, a weight field for continuous fabric."""
    part = int(obj.users_collection[0].name[:2])
    name = obj.name
    x,_,z = obj.matrix_world.translation
    side = '.L' if x>0 else '.R'
    if part<=4:
        if name=='Balaclava':
            return lambda p:blend('neck','head',ramp(144,154,p.z))
        return 'head'
    if part in (5,6):
        if part==5 or name.startswith(('Shoulder pad','Binding','Load strap','Bound edge')):
            return torso
        return 'chest' if z>=121 else 'spine'
    if part<=10:
        return {7:'chest',8:'pelvis',9:'pack',10:'pack'}[part]
    if part in (12,14):
        return 'hand'+side
    if part in (11,13):
        upper,lower = 'upper_arm'+side,'forearm'+side
        if name.startswith('Sleeve |'):
            def sleeve(p):
                if p.z>132:
                    return blend(upper,'chest',.52*ramp(132,146,p.z)*ramp(22,11,abs(p.x)))
                return blend(lower,upper,ramp(105,124,p.z))
            return sleeve
        return upper if z>=115 else lower
    if part==15:
        if name.startswith(('Buckle','Belt keeper','Strap return')):
            return 'thigh'+side
        return pants
    if part==16:
        if name.startswith('Suspension | drop'):
            return lambda p:blend('thigh'+side,'pelvis',ramp(87,103,p.z))
        return 'thigh'+side
    if part==17:
        if name.startswith(('Knee | upper strap','Knee | lower strap')):
            return pants
        if name.startswith('Calf'):
            return 'shin'+side
        if name.startswith(('Knee | strap tab','Buckle')):
            return 'thigh'+side
        return 'kneepad'+side
    if part in (18,19):
        if name.startswith(('Boot | leather upper','Boot | tongue','Boot | eyestay','Boot | loop')):
            return lambda p:blend('foot'+side,'shin'+side,ramp(11,23,p.z))
        return ('foot' if z<18 else 'shin')+side
    raise ValueError(name)


def bind(scene,rig):
    objects = list(bpy.data.collections['V2-ultra'].all_objects)
    meshes = [o for o in objects if o.type=='MESH']
    # Preserve the bind matrices before changing any parents.
    rest = {o:o.matrix_world.copy() for o in meshes}
    count = 0
    for obj in meshes:
        world = rest[obj]
        target = binding(obj)
        obj.parent = rig
        if isinstance(target,str):
            b = rig.data.bones[target]
            obj.parent_type = 'BONE'
            obj.parent_bone = target
            obj.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0,b.length,0))).inverted()
        else:
            count += 1
            obj.parent_type = 'OBJECT'
            obj.matrix_parent_inverse = Matrix.Identity(4)
            weights = defaultdict(list)
            for v in obj.data.vertices:
                for key,w in target(world @ v.co).items():
                    if w>0:
                        weights[key,round(w,6)].append(v.index)
            groups = {k:obj.vertex_groups.new(name=k) for k in sorted({k for k,_ in weights})}
            for (key,w),indices in weights.items():
                groups[key].add(indices,w,'REPLACE')
            mod = obj.modifiers.new('Cloth deformation','ARMATURE')
            mod.object = rig
            mod.use_deform_preserve_volume = True
        obj.matrix_basis = world
    for o in objects:
        if o.type=='EMPTY':
            bpy.data.objects.remove(o,do_unlink=True)
    bpy.context.view_layer.update()
    worst = max((max(abs(x-y) for a,b in zip(o.matrix_world,rest[o]) for x,y in zip(a,b)),o.name)
                for o in meshes)
    assert worst[0]<.001,worst
    print('Skinned',count,'rigid',len(meshes)-count,'bind error',worst,flush=True)
    return meshes
