"""V6.1.1 | Static expedition motorcycle. X across, -Y forward, Z up."""
from pathlib import Path
from math import sin, cos, pi, radians
from itertools import product
import sys
import os
import bpy
from mathutils import Matrix, Vector as V

root = Path(__file__).resolve().parents[3]
out = root / 'build/v6.1.1'
out.mkdir(parents=True, exist_ok=True)
os.chdir(out)
target = out / 'V6.1.1.blend'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
sc = bpy.context.scene
sc.name = 'V6.1.1 | Expedition'
sc.unit_settings.scale_length = 1.8 / 152
sc.frame_end = 1


def collection(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c


rider = collection('01 | V6.1 Rider')
bike = collection('02 | Motorcycle')
studio = collection('03 | Studio')
with bpy.data.libraries.load(str(root/'assets/v6/V6.1-parts.blend')) as (src, dst):
    dst.meshes = [n for n in src.meshes if n.startswith('Voxel | ')]
assert len(dst.meshes) == 18
parts = {}
for mesh in dst.meshes:
    obj = bpy.data.objects.new(mesh.name, mesh)
    rider.objects.link(obj)
    parts[mesh.name.split(' | ')[1]] = obj

T = Matrix.Translation


def rx(deg):
    return Matrix.Rotation(radians(deg), 4, 'X')


def pose(name, pivot, dest, rot):
    obj = parts[name]
    obj.data.transform(T(-V(pivot)))
    obj.matrix_world = T(dest) @ rot
    return obj.matrix_world @ T(-V(pivot))


def limb(name, a, b, start, end):
    rot = (V(b)-V(a)).rotation_difference(V(end)-V(start)).to_matrix().to_4x4()
    mat = pose(name, a, start, rot)
    return mat @ V(b)


pose('pelvis', (0,0,79), (0,0,78), rx(11))
for name in ('chest','pack'):
    torso = pose(name, (0,0,86), (0,-1.5,85), rx(32))
neck = (0,0,124)
pose('head', neck, torso @ V(neck), rx(6))
sides = (-1,1)
for s, suffix in zip(sides, ('.R','.L')):
    shoulder, elbow, wrist = (14*s,0,116), (19*s,2,96), (23*s,-1,79)
    e = limb('upper_arm'+suffix, shoulder, elbow, torso @ V(shoulder), (25*s,-31,96))
    w = limb('forearm'+suffix, elbow, wrist, e, (25*s,-49,94))
    pose('hand'+suffix, wrist, w, rx(-75) @ Matrix.Rotation(s*pi/2,4,'Z'))
    # Roll the finger blocks around the grip, keeping the wrist fixed.
    for vertex in parts['hand'+suffix].data.vertices:
        p = vertex.co
        if p.z < -6.5:
            angle = (-6.5-p.z)/5
            radius = 5+s*p.x
            p.x = s*(radius*cos(angle)-5)
            p.z = -6.5-radius*sin(angle)
    hip, knee, ankle = (8*s,0,79), (10*s,0,46), (10.5*s,3,12)
    k = limb('thigh'+suffix, hip, knee, (9*s,0,78), (20*s,-27,61))
    a = limb('shin'+suffix, knee, ankle, k, (20*s,-15,29))
    pose('kneepad'+suffix, knee, k, rx(-21))
    pose('foot'+suffix, ankle, a, rx(0))
    print('Elbow, wrist, knee, ankle:', e,w,k,a)

# All blocks in a component share one editable mesh. Each block is a loose part.
mats = {m.name:m for m in parts['head'].data.materials}
for key, color, metal, rough, glow in [
    ('tread',(.016,.019,.028),0,.68,0), ('sidewall',(.009,.011,.016),0,.6,0),
    ('alloy',(.32,.34,.39),.78,.3,0), ('iron',(.075,.083,.11),.72,.38,0),
    ('paint',(.99,.42,.012),.34,.32,0), ('cream',(.76,.68,.56),.28,.34,0),
    ('screen',(.045,.105,.175),.64,.19,0), ('beam',(1,.55,.055),0,.24,9),
    ('signal',(1,.25,.008),0,.3,4), ('tail',(.9,.012,.003),0,.32,4),
    ('floor',(.125,.153,.205),0,.72,0)]:
    mat = bpy.data.materials.new(key)
    mats[key] = mat
    mat.diffuse_color = (*color,1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF').inputs
    shader['Base Color'].default_value = (*color,1)
    shader['Metallic'].default_value = metal
    shader['Roughness'].default_value = rough
    shader['Emission Color'].default_value = (*color,1)
    shader['Emission Strength'].default_value = glow

verts, faces, colors = [], [], []
corners = list(product((-.5,.5), repeat=3))
quads = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]


def box(p, dims, color, angle=0):
    rot = rx(angle).to_3x3() if isinstance(angle,(int,float)) else angle
    i = len(verts)
    verts.extend(V(p) + rot @ V([x*d for x,d in zip(c,dims)]) for c in corners)
    faces.extend(tuple(i+j for j in f) for f in quads)
    colors.extend([color]*6)


def bar(a,b,width,color,depth=None):
    axis = V(b)-V(a)
    rot = V((0,0,1)).rotation_difference(axis).to_matrix()
    box((V(a)+V(b))/2,(width,depth or width,axis.length+.24),color,rot)


def finish(name, bevel=.15, group=bike):
    mesh = bpy.data.meshes.new(name)
    origin = sum(verts,V())/len(verts)
    mesh.from_pydata([p-origin for p in verts],[],faces)
    table = list(dict.fromkeys(colors))
    for key in table:
        mesh.materials.append(mats[key])
    mesh.polygons.foreach_set('material_index',[table.index(c) for c in colors])
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    obj.location = origin
    if bevel:
        mod = obj.modifiers.new('Edge highlights','BEVEL')
        mod.width = bevel
        mod.use_clamp_overlap = False
        mod.harden_normals = True
    verts.clear()
    faces.clear()
    colors.clear()
    return obj


front, rear = -84,42
for y, label in [(front,'Front'), (rear,'Rear')]:
    def radial(x,r,t,w,length,h,c):
        box((x,y-r*sin(t),29+r*cos(t)),(w,length,h),c,t*180/pi)

    for i in range(40):
        t = i*pi/20
        radial(0,24,t,14,4.35,7.4,'sidewall')
        for j in range(-2,3):
            radial(j*3.12,28-.54*j*j,t+(abs(j)%2)*.056,3.01,4.18-.14*j*j,2,'tread')
        radial(0,19.65,t,12,3.42,3.5,'paint')
        for s in sides:
            radial(s*6.45,20.65,t,1.6,3.34,1.65,'paint')
            radial(s*7,23,t,1.2,3.62,2.9,'tread')
            radial(s*7.4,10,t,1.25,1.85,2.7,'alloy')
            if i%2 == 0:
                radial(s*8.08,10,t,.22,.72,1,'iron')
    for i in range(10):
        t = i*pi/5
        radial(0,12,t,6,3.1,13,'ochre')
        radial(0,16,t,8,4,4,'paint')
        for s in sides:
            radial(s*7,6,t,2,2.5,6,'iron')
            radial(s*8.2,5,t,.7,1,1,'alloy')
    for i in range(12):
        radial(0,3,i*pi/6,19,3,5,'iron')
    box((0,y,29),(25,6,6),'gun')
    for s in sides:
        box((s*12.7,y,29),(1.5,3,3),'alloy',45)
    finish(label+' | Wheel & rotor',.105)
    for i in range(-5,6):
        t = i*.147
        radial(0,32,t,17,4.95,2,'cream' if y==front else 'iron')
        for s in sides:
            radial(s*8.5,31,t,1.7,4.9,3.2,'steel')
    finish(label+' | Fender')



# Cradle, suspension and boxer engine
box((0,-27,41),(16,43,42),'gun')
box((0,0,46),(15,29,30),'iron')
box((0,-30,14),(23,55,5),'steel')
for s in sides:
    for a,b in [((-58,72),(-45,16)),((-45,16),(1,16)),((1,16),(17,61)),
                ((17,61),(-57,72)),((0,43),(43,65))]:
        bar((5*s,*a),(5*s,*b),3,'iron')
    bar((10*s,-4,29),(10*s,42,29),7,'alloy',6)
    box((13*s,19,29),(1.2,39,2),'gun')
    for y in range(3,42,7):
        box((13.9*s,y,29),(1,2,2),'steel',45)
    bar((10*s,22,31),(10*s,35,61),3,'alloy')
    for i in range(9):
        box((10*s,24+i,36+2.3*i),(5,5,1.3),'paint',-24)
    box((18*s,-18,15.2),(15,16,2),'iron')
    for i in range(5):
        box((19*s,-24+i*3,16.42),(12,1,.65),'tread')
finish('Chassis | Swingarm & pegs')
for s in sides:
    box((12*s,-44,32),(9,19,21),'iron')
    for z in range(23,44,3):
        box((15*s,-45,z),(4,19,1.4),'steel')
    box((17*s,-44,32),(3,16,14),'alloy')
    box((19*s,-44,32),(2,12,10),'gun')
    for z in (30,34):
        box((20*s,-44,z),(1,9,1.8),'signal')
    for y in (-51,-37):
        for z in (26,38):
            box((19*s,y,z),(1.6,2,2),'iron',45)
    pts = [(13*s,-48,44),(14*s,-55,39),(14*s,-56,21),
           (14*s,-50,14),(14*s,-2,14),(14*s,12,22),(14*s,33,23)]
    for a,b in zip(pts,pts[1:]):
        bar(a,b,3.6,'alloy')
        box(a,(4.2,4.2,4.2),'nickel')
    bar(pts[-2],pts[-1],6,'steel')
    box((14*s,34,23),(5,2,5),'black')
    box((13*s,-45,51),(5,22,12),'steel')
    for z in range(48,57,3):
        box((16*s,-45,z),(2,17,1.5),'iron')
    for i in range(3):
        box((17*s,-51+i*4,52),(1,2,6),'paint',-22)
for z in range(21,59,3):
    box((0,-50,z),(22,4,1.2),'steel')
finish('Engine | Cooling fins & exhaust')
# Stepped fuel tank and two-piece saddle
for y,z,w,d,h in [(-44,63,26,29,10),(-44,70,28,27,7),
                  (-45,75,24,21,4),(-45,78,16,16,3),(-29,65,18,15,9)]:
    box((0,y,z),(w,d,h),'paint')
box((0,-45,80),(8,7,1),'alloy')
for s in sides:
    box((14*s,-45,68),(1.2,23,3),'gun')
    for j in range(3):
        box((14.8*s,-51+3*j,68),(.6,1.6,3),'cream',-22)
    box((13*s,-56,63),(4,12,7),'cream',14)
    box((11*s,3,57),(3,23,7),'paint',10)
box((0,0,64),(12,40,7),'coal')
box((0,3,69),(13,29,5),'leather')
box((0,28,65),(22,32,6),'gun')
box((0,32,69),(23,30,3),'steel')
for s in sides:
    for i in range(4):
        box((s*(13-i),-44,71+i*1.8),(2.6,23-i*2,2.7),'paint')
    for y in (-54,-36):
        box((s*14.7,y,68),(1,1.5,1.5),'alloy',45)
    box((s*10,4,47),(5,22,11),'steel')
    for i in range(5):
        box((s*12.7,-3+i*3.6,47),(1,1.7,7),'gun',-25)
    bar((s*12,-4,31),(s*12,16,56),2.5,'alloy')
    box((s*12.8,4,57),(1.4,17,3),'ochre',10)
    for y in (-3,11):
        box((s*13.6,y,57+.17*(y-4)),(1.4,2,2),'iron',45)
finish('Body | Tank & saddle',.22)

for s in sides:
    def fork(z):
        return (10*s,front+.41*(z-29),z)
    for z1,z2,w,c in [(29,49,5,'alloy'),(48,61,3.2,'iron'),(60,77,5,'steel')]:
        bar(fork(z1),fork(z2),w,c)
    for z in range(50,61,2):
        box(fork(z),(4.2,4.2,1), 'gun',-22)
    bar((12*s,-81,36),(12*s,-76,48),4,'cream',5)
    bar((14*s,-80,39),(14*s,-76,48),1.5,'paint',5)
    bar((9*s,-84,30),(9*s,-91,58),1.3,'steel')
    bar(fork(72),(8*s,-57,77),5,'iron')
    bar((4*s,-61,80),(11*s,-56,90),3,'iron')
    bar((11*s,-56,90),(22*s,-54,91),2,'alloy')
    box((25*s,-54,91),(13,3,3),'tread')
    box((32*s,-54,91),(2,3,3),'alloy')
    box((18*s,-54,92),(4,5,5),'steel')
    bar((17*s,-56,91),(21*s,-63,90),1,'iron')
    bar((21*s,-63,90),(30*s,-63,90),1,'iron')
box((0,-65,74),(23,11,9),'gun')
box((0,-60,84),(14,5,7),'steel',-30)
box((0,-57,85),(11,1,4),'screen',-30)
for s in sides:
    box((11*s,-84,29),(4,8,8),'steel',-22)
    box((13.3*s,-84,29),(1.5,4,4),'iron',45)
    box((14.2*s,-84,29),(1,2,2),'alloy')
    for z in (35,45,49):
        box((10*s,front+.41*(z-29),z),(6.4,6.4,1.6),'alloy',-22)
    for i in range(3):
        box((15*s,-81+i*1.4,39+i*3),(1,2,2.5),'gun',-22)
    bar((s*16,-55,91),(s*9,-66,75),1.1,'tread')
    bar((s*8,-66,75),(s*10,-43,56),1.1,'tread')
finish('Steering | Forks & handlebars')
box((0,-77,73),(21,15,14),'cream',-8)
box((0,-85,73),(19,3,11),'iron')
box((0,-86.4,73),(17,1,9),'ochre')
for x in (-5.6,0,5.6):
    for z in (71,75):
        box((x,-87,z),(4.65,1,3.05),'beam')
for s in sides:
    box((15*s,-76,70),(8,13,12),'cream',-18)
    box((15*s,-82,72),(6,4,6),'iron',-18)
    box((15*s,-84,73),(3,1,2),'paint',-18)
    box((15*s,-77,79),(7,6,5),'steel',-12)
    box((15*s,-80,79),(3.8,1,2.3),'signal')
    for y in (-79,-74):
        box((19*s,y,70),(1,2,2),'steel',45)
    bar((9*s,-78,79),(7*s,-65,94),1.5,'alloy')
for i in range(5):
    box((0,-77+i*2.65,81+i*3),(18-i,2,3.94),'screen',-41)
box((0,-85,63),(13,10,2),'cream')
box((0,-85,64.35),(6,9,1),'paint')
for s in sides:
    for j in range(5):
        box((s*(9.2-j*.5),-77+j*2.65,81+j*3),(1.1,2.6,4),'steel',-41)
    for j in (0,2,4):
        box((s*(8-j*.5),-78.1+j*2.65,82+j*3),(1,1,1),'alloy',-41)
    for y in (-88,-82):
        box((s*5,y,64.25),(1.3,1.3,.75),'iron')
    for z in (68,78):
        box((s*9,-86,z),(2,1.5,2),'alloy',45)
    box((s*11,-80,73),(2.5,5,4),'steel')
    box((s*11,-82.7,73),(1.5,1,2),'signal')
    for i in range(3):
        box((s*15,-82+i*1.7,67+i*.55),(6,.75,1),'steel',-18)
finish('Front | Windshield & lights')

# Reinforced cases with external rails, latches and paired chevrons
def case(x,y,z,w,d,h,base,label):
    box((x,y,z),(w,d,h),base)
    box((x,y,z+h/2),(w+1,d+1,2),'steel')
    for side in sides:
        u = x+side*w/2
        for end in sides:
            v = y+end*(d/2-3)
            box((u,v,z),(2,2.5,h+3),'gun')
            for level in sides:
                box((u,v,z+level*(h/2-1)),(3,4,4),'alloy')
                box((u+side*1.6,v,z+level*(h/2-1)),(.6,1.5,1.5),'iron')
            box((x,y+end*d/2,z+h/4),(w+1,1.4,1.7),'gun')
        box((u,y,z),(1,d-9,h-6),'iron')
        for i in (-1,1):
            box((u+side*.6,y+i*2,z),(.7,2,4),'paint',-20)
        box((x+side*w*.32,y,z+h/2+1.6),(2,d,1.5),'iron')
        for end in sides:
            box((x+side*w*.32,y+end*d/2,z),(2,1.8,h),'iron')
            box((x+side*w*.32,y+end*(d/2+1),z+h/4),(3,1.4,4),'alloy')
            box((x+side*w*.32,y+end*(d/2+1.8),z+h/4),(1.6,.6,1.5),'gun')
        box((u,y,z+h/2),(2,d*.43,2.5),'gun')
        box((u+side,y,z+h/2),(1.4,4,2),'paint')
    finish(label,.21)


for s in sides:
    bar((10*s,18,60),(18*s,40,60),3,'steel')
    box((18*s,32,59),(16,26,3),'alloy')
    box((18*s,46,52),(10,2,3),'tail')
    finish('Rack '+str(s))
    case(s*18,32,48,14,26,19,'steel','Pannier '+str(s))
case(0,35,79,32,23,16,'paint','Top case')
box((0,48,65),(20,4,6),'iron')
box((0,50,65),(16,1,3),'tail')
box((0,53,54),(14,2,9),'cream',-20)
bar((0,46,64),(0,53,54),3,'gun')
for s in sides:
    box((s*4,47,78),(2,1,5),'iron',25)
    box((s*5,55,56),(1,1,1),'steel')
    box((s*2,54.5,54),(2,1,4),'gun',-20)
finish('Tail | Brake light')


box((0,0,-1),(100000,100000,2),'floor')
finish('Ground',0,studio)
sc.world = bpy.data.worlds.new('Sky')
sc.world.use_nodes = True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value = (.41,.48,.64,1)
focus = V((0,-24,69))


def aim(obj, pos):
    obj.location = pos
    obj.rotation_euler = (focus-V(pos)).to_track_quat('-Z','Y').to_euler()


for name,pos,power,size,color in [
        ('Key',(140,-160,260),970000,155,(1,.81,.64)),
        ('Fill',(-150,-70,155),670000,120,(.55,.71,1)),
        ('Rim',(10,140,210),1200000,105,(1,.68,.39))]:
    light = bpy.data.lights.new(name,'AREA')
    light.energy, light.size, light.color = power,size,color
    obj = bpy.data.objects.new(name,light)
    studio.objects.link(obj)
    aim(obj,pos)
cam = bpy.data.objects.new('Expedition',bpy.data.cameras.new('Expedition'))
studio.objects.link(cam)
sc.camera = cam
cam.data.lens = 57
cam.data.clip_end = 100000
aim(cam,(257,-328,168))
sc.render.engine = 'CYCLES'
sc.cycles.samples = 40
sc.cycles.max_bounces = 4
sc.cycles.use_denoising = True
sc.render.resolution_x,sc.render.resolution_y = 1800,1350
sc.render.resolution_percentage = 100
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.use_nodes = True
tree = bpy.data.node_groups.new('Light bloom','CompositorNodeTree')
sc.compositing_node_group = tree
tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
glow = tree.nodes.new('CompositorNodeGlare')
glow.inputs['Type'].default_value = 'Fog Glow'
glow.inputs['Threshold'].default_value = 2
glow.inputs['Strength'].default_value = .35
glow.inputs['Size'].default_value = .23
tree.links.new(tree.nodes.new('CompositorNodeRLayers').outputs[0],glow.inputs[0])
tree.links.new(glow.outputs[0],tree.nodes.new('NodeGroupOutput').inputs[0])
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        space = area.spaces.active
        space.overlay.show_overlays = False
        space.shading.color_type = 'MATERIAL'
        space.shading.show_cavity = True
        space.region_3d.view_distance = 260
        space.region_3d.view_location = focus
        space.region_3d.view_rotation = cam.rotation_euler.to_quaternion()
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(target))
sc = bpy.context.scene
cam = sc.camera
assert sum(len(o.data.polygons) for o in bpy.data.collections['01 | V6.1 Rider'].objects)==43186
assert all(not o.animation_data for o in sc.objects)
for o in sc.objects:
    if o.type == 'MESH':
        assert not o.data.validate_material_indices()
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.refresh_devices()
if any(d.type=='OPTIX' for d in prefs.devices):
    for d in prefs.devices:
        d.use = d.type=='OPTIX'
    sc.cycles.device = 'GPU'


def render(name):
    sc.render.filepath = str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)


if 'draft' in sys.argv:
    sc.render.resolution_percentage = 48
    sc.cycles.samples = 5
render('ride')
if 'views' in sys.argv:
    cam.data.type = 'ORTHO'
    sc.render.resolution_x,sc.render.resolution_y = 960,720
    sc.render.resolution_percentage = 100
    sc.cycles.samples = 10
    sc.objects['Ground'].hide_render = True
    for name, pos, scale in [('side',(400,-22,71),245),('front',(0,-400,71),215),
                             ('back',(0,400,71),215),('above',(-220,190,390),251)]:
        aim(cam,pos)
        cam.data.ortho_scale = scale
        render(name)




