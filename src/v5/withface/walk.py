"""V5.1-style rigid binding with a new rest skeleton and measured boot support."""
import sys
from math import pi, cos, sin, sqrt, radians

import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion

from model import ROOT
from volume import coords, PITCH
sys.path.insert(0,str(ROOT/'src/v4'))
from motion import SIDES, angles, spline, step, FPS

LENGTH = FPS*3
HIP = Vector(coords(402,0,803))


def joints(s):
    def pt(x,d,h):
        return Vector(coords(402+s*x,d,h))
    return pt(53,0,803),pt(69,-2,1070),pt(77,33,1302)


def skeleton(sc):
    arm = bpy.data.armatures.new('Field suit')
    rig = bpy.data.objects.new('Walk',arm)
    sc.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    arm.display_type = 'STICK'
    bpy.ops.object.mode_set(mode='EDIT')

    def bone(name,start,end,parent=None):
        b = arm.edit_bones.new(name)
        b.head,b.tail = start,end
        if parent:
            b.parent = arm.edit_bones[parent]
            b.use_connect = (b.head-b.parent.tail).length<.001

    bone('root',(0,0,0),(0,26,0))
    waist = coords(402,0,752)
    neck = coords(402,0,427)
    bone('pelvis',HIP,waist,'root')
    bone('chest',waist,neck,'pelvis')
    bone('head',neck,coords(402,-3,280),'chest')
    bone('pack',coords(402,63,518),coords(402,95,640),'chest')
    for s,side in SIDES:
        hip,knee,ankle = joints(s)
        bone('thigh'+side,hip,knee,'pelvis')
        bone('shin'+side,knee,ankle,'thigh'+side)
        bone('foot'+side,ankle,coords(402+89*s,-65,1362),'shin'+side)
        bone('kneepad'+side,knee,coords(402+69*s,-59,1060),'thigh'+side)
        shoulder,elbow,wrist = coords(402+s*105,19,520),coords(402+s*141,42,677),coords(402+s*172,-3,813)
        bone('upper_arm'+side,shoulder,elbow,'chest')
        bone('forearm'+side,elbow,wrist,'upper_arm'+side)
        bone('hand'+side,wrist,coords(402+177*s,-9,887),'forearm'+side)
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.select_set(False)
    return rig


def liners(d):
    # Originals are unique across the whole body. Liners may overlap a different
    # bone, but must never replace cells already assigned to the same bone.
    names = d['parts'].tolist()
    colors = d['materials'].tolist()
    xyz = [d['xyz']]
    part = [d['part']]
    material = [d['material']]
    def add(name, color, center, radius):
        r = np.array(radius)/PITCH
        c = coords(*center)
        lo = np.ceil(c-r).astype(int)
        p = np.indices(np.floor(c+r).astype(int)-lo+1).reshape(3,-1).T+lo
        p = p[np.sum(((p-c)/r)**2,axis=1)<=1]
        xyz.append(p.astype('i2'))
        part.append(np.full(len(p),names.index(name),'u1'))
        material.append(np.full(len(p),colors.index(color),'u1'))
    add('chest','ivory',(402,0,747),(73,60,37))
    add('head','skin',(402,0,421),(29,29,30))
    for s,side in SIDES:
        add('pelvis','ivory',(402+s*46,0,802),(51,65,54))
        add('thigh'+side,'ivory',(402+s*52,0,806),(44,61,49))
        add('shin'+side,'graphite',(402+s*69,7,1070),(33,43,36))
        add('thigh'+side,'graphite',(402+s*69,7,1070),(31,41,31))
        add('kneepad'+side,'graphite',(402+s*69,-34,1070),(25,20,36))
        add('foot'+side,'cream',(402+s*77,33,1302),(23,28,28))
        add('upper_arm'+side,'gold',(402+s*99,18,522),(28,31,32))
        add('forearm'+side,'graphite',(402+s*141,42,677),(24,25,23))
        add('hand'+side,'brown',(402+s*172,-3,813),(18,19,18))
    p,i,m = map(np.concatenate,(xyz,part,material))
    key = np.ravel_multi_index((i,*(p-p.min(0)).T),(len(names),*(p.max(0)-p.min(0)+1)))
    keep = np.sort(np.unique(key,return_index=True)[1])
    return dict(d,xyz=p[keep],part=i[keep],material=m[keep],bone=i[keep],
                bones=d['parts'],cap=keep>=len(xyz[0]))


def feet(d):
    # Use V4's roll timing, with the floor height derived from our own cubes.
    paths = {}
    for s,side in SIDES:
        ankle = joints(s)[2]
        p = d['xyz'][d['part']==d['parts'].tolist().index('foot'+side)]-np.array(ankle)
        for t in range(24):
            target,q = step(t,s,[(-21.5,-15),(10.9,-15)])
            z = np.array(q.to_matrix())[2]
            support = -(p @ z).min()+abs(z).sum()*.5-.5
            lift = spline(t,[(14,0,0),(17,4,1),(19,8,0),(21,5,-1.5),(24,0,0)]) if t>14 else 0
            xy = Vector((target.x*1.48, target.y*1.55+4, support+lift))
            paths[s,t] = xy,q
    return paths


def pose(f,paths):
    t = f%FPS
    theta = 2*pi*t/FPS
    step_side, weight = cos(theta-.06), sin(theta-.14)
    bob = spline(t%12,[(0,-5,-.8),(2.2,-6,0),(6.45,-2,0),(9,-3.2,-.63),(12,-5,-.8)])
    offset = Vector((4.15*weight,.48*sin(2*theta),bob))
    hip = angles(1.2-.8*cos(2*theta),-1.9*weight,-5*step_side)
    trunk = angles(4+.76*sin(2*theta-.6),1.7*weight,5*cos(theta-.21))
    glance = spline(f,[(0,0,0),(12,0,0),(24,22,0),(30,20,-.5),
                       (43,-13,0),(49,-12,.5),(63,0,0),(72,0,0)])
    rotations = dict(root=Quaternion(),pelvis=hip,chest=trunk,
                     head=angles(1+sin(2*theta-.8)-.085*glance,-.65*weight-.06*glance,
                                 glance+1.4*cos(theta-.56)),
                     pack=trunk @ angles(.7*cos(2*theta-.6),0,-.9*sin(theta)))
    # Lower the pelvis if the distance to either ankle exceeds the two bone lengths.
    legs = []
    for s,side in SIDES:
        h,k,a = joints(s)
        u,v = k-h,a-k
        start = HIP + hip @ (h-HIP)
        goal, foot = paths[s,(t+(12 if s==-1 else 0))%FPS]
        delta = goal-start-offset
        limit = sqrt((u.length+v.length-.18)**2-delta.x**2-delta.y**2)
        offset.z = min(offset.z,goal.z+limit-start.z)
        legs.append((s,side,start,goal,foot,u,v))
    for s,side,start,goal,foot,u,v in legs:
        delta = goal-start-offset
        D = delta.length
        axis = delta.normalized()
        along = (u.length_squared-v.length_squared+D*D)/(2*D)
        pole = Vector((.1*s,-1,0))
        bend = (pole-axis*pole.dot(axis)).normalized()
        knee = along*axis+sqrt(max(0,u.length_squared-along**2))*bend
        thigh = u.rotation_difference(knee)
        shin = v.rotation_difference(delta-knee)
        carry = .74 if s<0 else 1
        swing = s*cos(theta-.19)*carry
        trail = s*cos(theta-.54)*carry
        rotations.update({
            'thigh'+side:thigh,'shin'+side:shin,'foot'+side:foot,
            'kneepad'+side:thigh.slerp(shin,.48),
            'upper_arm'+side:angles(-.7+16*swing,-s*1.4,2.4*step_side),
            'forearm'+side:angles(-3+17*trail,-s*1.9,2.7*step_side),
            'hand'+side:angles(-1+12*s*cos(theta-.65)*carry,-s*1.4,3*step_side)})
    return rotations,offset


def animate(sc,rig,d):
    paths = feet(d)
    sc.frame_end = LENGTH
    sc.sync_mode = 'FRAME_DROP'
    rest = {b.name:b.matrix_local.to_quaternion() for b in rig.data.bones}
    for f in range(LENGTH+1):
        q,offset = pose(f,paths)
        for name,rotation in q.items():
            pb = rig.pose.bones[name]
            base = rest[name]
            if name=='pelvis':
                pb.location = base.inverted() @ offset
                pb.keyframe_insert('location',frame=f+1,group=name)
            if pb.parent:
                pb.rotation_quaternion = base.inverted() @ q[pb.parent.name].inverted() @ rotation @ base
                pb.keyframe_insert('rotation_quaternion',frame=f+1,group=name)
    rig.animation_data.action.name = 'Walk | Look around'
    for f,label in [(1,'Heel L'),(7,'Pass'),(13,'Heel R'),(25,'Look left'),(33,'Blink'),
                    (44,'Look right'),(64,'Forward')]:
        sc.timeline_markers.new(label,frame=f)
    sc.frame_set(1)


def bind(obj,rig,name):
    b = rig.data.bones[name]
    obj.parent = rig
    obj.parent_type = 'BONE'
    obj.parent_bone = name
    obj.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0,b.length,0))).inverted()
