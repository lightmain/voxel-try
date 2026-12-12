"""Build the first V1 prototype in build/v1."""
from pathlib import Path
from math import ceil, floor, radians
import bpy, numpy as np
from mathutils import Vector
root = Path(__file__).resolve().parents[2] / 'build' / 'v1'
root.mkdir(parents=True, exist_ok=True)
colors=dict(ink='22202a',rubber='32303a',coal='413d46',cloth='534e55',fold='645d61',
 steel='696674',edge='898592',silver='b5aeb1',bone='e2d6ca',white='fff1db',
 tan='ac9080',sand='d5b8a0',leather='795e4b',bronze='aa7942',ochre='bb6712',
 gold='f39c17',sun='ffbf32',lemon='ffda72',light='fff2b2',hot='fffbe8',
 rust='a3371c',red='eb5121',glass='723411',amber='d87209')
grid={}
def put(x,y,z,c):
    grid[round(x),round(y),round(z)]=(part,c)
def box(x,y,z,w,d,h,c,cut=0):
    # bottom z, horizontal centre x,y
    for i in range(w):
        for j in range(d):
            if min(i,w-i-1)+min(j,d-j-1)<cut: continue
            for k in range(h): put(floor(x-(w-1)/2+.5)+i,floor(y-(d-1)/2+.5)+j,z+k,c)
def line(a,b,c,w=1,d=1,h=1):
    n=max(1,*[abs(i-j) for i,j in zip(a,b)])
    for t in range(n+1):
        x,y,z=[round(i+(j-i)*t/n) for i,j in zip(a,b)]
        box(x,y,z,w,d,h,c)
def loft(x,y,rows,p=2.6):
    # height, radii, colour, optional offsets
    for a,b in zip(rows,rows[1:]):
        for z in range(a[0],b[0]):
            t=(z-a[0])/(b[0]-a[0])
            def mix(i):return (a[i] if len(a)>i else 0)*(1-t)+(b[i] if len(b)>i else 0)*t
            X=x+mix(4);Y=y+mix(5);u=mix(1);v=mix(2)
            for i in range(ceil(X-u),floor(X+u)+1):
                for j in range(ceil(Y-v),floor(Y+v)+1):
                    if abs((i-X)/u)**p+abs((j-Y)/v)**p<=1:put(i,j,z,a[3])
def disc(x,y,z,r,c,axis=1):
    for i in range(-r,r+1):
        for j in range(-r,r+1):
            if i*i+j*j<=(r+.22)**2:put(x+i*axis,y+i*(1-axis),z+j,c)
def buckle(x,y,z,r=2,c='silver'):
    box(x,y,z-r,2*r+1,1,2*r+1,c)
    box(x,y,z-r+1,2*r-1,1,2*r-1,'ink')
    box(x+1,y,z,2,1,1,'edge')
sides=[(-1,'R'),(1,'L')]
part='01 Suit'
loft(0,0,[(70,5,6,'coal'),(74,12,8,'cloth'),(82,14,9,'cloth'),(91,12,8,'coal'),(98,12,8,'cloth'),(109,14,9,'ochre'),(111,14,9,'silver'),(114,14,8,'gold'),(118,11,7,'rubber'),(121,7,6,'ink'),(127,6,6,'ink')])
for s,name in sides:
    part='02 Boots.'+name
    x=11*s
    loft(x,0,[(0,6.6,13,'ink',0,-4),(2,6.9,13.4,'rubber',0,-4),(4,6.7,13,'coal',0,-4),(7,6.3,12.5,'cloth',0,-4),(9,6,10,'coal',0,-2),(12,5.4,7,'rubber'),(20,5.4,6,'rubber'),(25,5,6,'ink')],3.8)
    for j in [-14,-10,-6,-2,2,6]:
        box(x,j,0,15,2,2,'rubber',0)
    for i in [-4,0,4]:box(x+i,-17,0,3,2,2,'coal')
    box(x,-14,5,11,7,3,'steel',2)
    box(x,-14,8,9,5,1,'edge',1)
    box(x,-11,9,9,2,1,'gold',1)
    for z,y in [(10,-9),(12,-7),(15,-6)]:
        box(x,y,z,9,3,2,'rubber',1)
        box(x,y-1,z+1,5,2,1,'bronze' if z==12 else 'gold')
    box(x,1,16,13,13,3,'coal',3)
    box(x+s*6,0,16,2,4,3,'edge')
    box(x,0,21,13,14,3,'gold',3)
    box(x,-7,21,6,2,2,'sand')
    box(x,6,5,9,4,2,'ochre')
    for side in (-1,1):
        line((x+side*6,-10,9),(x+side*6,-4,6),'tan',1,2,2)
        line((x+side*6,-4,6),(x+side*6,4,7),'edge',1,2,2)
        box(x+side*6,-6,8,1,3,2,'silver')
        put(x+side*6,-6,8,'rubber')
        box(x+side*6,3,6,1,3,1,'gold')
    box(x,7,14,4,2,1,'bronze')
    box(x,7,18,4,2,1,'steel')
    part='03 Legs.'+name
    loft(x,0,[(24,6,7,'rubber'),(26,8,9,'cloth'),(30,7.8,8.6,'coal'),(32,6.5,7,'cloth'),(39,7,8,'cloth'),(44,6.6,7,'coal'),(51,6,7,'rubber'),(54,7.1,8,'cloth'),(61,7,8,'cloth',-s,0),(71,7.2,8.6,'cloth',-2*s,0),(79,7,8,'coal',-4*s,0),(83,6,6,'coal',-4*s,0)])
    for z,y,w in [(27,-9,9),(32,-7,8),(36,-8,7),(56,-8,8),(60,-8,6)]:
        line((x-s*(w//2),y,z),(x+s*(w//2),y,z+1),'fold',1,2)
    for z in [41,49]:
        box(x,0,z,15,16,3,'rubber',4)
        box(x+s*7,2,z,2,4,3,'steel')
    box(x,-7,39,11,6,13,'coal',2)
    box(x,-9,40,9,5,13,'tan',1)
    box(x,-11,42,9,3,9,'sand',1)
    box(x,-12,44,7,2,6,'sand')
    box(x,-10,52,7,3,2,'bone')
    for i in [-3,3]:put(x+i,-12,50,'leather')
    box(x+7*s,0,39,3,9,8,'coal',1)
    box(x+8*s,-1,43,2,4,3,'steel')
    put(x+8*s,-1,44,'gold')
    part='04 Utility.'+name
    box(9*s,0,68,16,19,3,'leather',4)
    buckle(7*s,-10,69,1,'tan')
    box(14*s,-6,60,7,8,13,'coal',1)
    box(14*s,-10,61,6,2,11,'steel')
    box(14*s,-11,68,7,2,5,'red' if s<0 else 'edge')
    box(14*s,-12,65,2,1,5,'fold')
    put(14*s,-12,68,'gold')
    box(13*s,-8,73,3,3,6,'silver',1)
    box(13*s,-8,76,3,3,1,'bronze')
    box(17*s,0,61,4,5,12,'coal',1)
    box(17*s,0,69,4,5,8,'rust' if s<0 else 'steel',1)
    box(17*s,0,75,3,4,3,'red' if s<0 else 'silver',1)
    box(17*s,-2,73,2,1,1,'ink')

    part='05 Arms.'+name
    loft(0,0,[(78,3.4,4,'rubber',23*s,0),(82,4,4,'coal',23*s,0),(85,5,5,'rubber',22*s,0),(89,5.6,6,'silver',22*s,0),(92,5.6,6,'gold',21*s,0),(96,6,6,'ochre',21*s,0),(98,5.5,6,'gold',20*s,0),(101,5.7,6,'bone',20*s,0),(106,5.9,6,'gold',19*s,0),(113,6,7,'sun',17*s,0),(117,5,5,'gold',16*s,0),(121,2,3,'gold',15*s,0)])
    box(22*s,0,86,12,13,3,'coal',3)
    box(23*s,0,79,8,10,2,'ink',2)
    line((17*s,-5,94),(25*s,-5,96),'sun',1,2,2)
    for z in range(106,116):
        x=s*(24-(z-106)//4)
        box(x,0,z,3,11,1,'coal',1)
        box(x+s,0,z,2,9,1,'steel',1)
        if 108<=z<=113:box(x+2*s,0,z,1,7,1,'edge')
        if z==111:box(x+2*s,0,z,1,5,1,'gold')
    part='06 Gloves.'+name
    x=23*s
    box(x,0,72,7,8,7,'rubber',2)
    box(x+3*s,0,73,2,7,6,'tan')
    box(x+4*s,0,74,1,6,4,'sand')
    line((x-2*s,-3,75),(x-4*s,-4,70),'coal',2,3,2)
    box(x-4*s,-4,68,2,2,3,'rubber')
    for j in range(4):
        y=-3+2*j
        k=[65,64,65,66][j]
        line((x+2*s,y,72),(x+s,y,k+2),'coal' if j%2 else 'rubber',3,2,2)
        line((x+s,y,k+2),(x-s,y,k),'rubber',2,2,2)
        box(x+2*s,y,71,2,2,1,'fold')
part='07 Vest'
box(0,0,94,25,19,22,'rubber',4)
box(0,0,88,29,21,5,'ink',5)
box(0,0,89,29,22,3,'leather',5)
box(0,-9,81,1,2,22,'fold')
box(0,-10,92,2,2,7,'leather')
box(0,-11,89,7,2,3,'rubber')
buckle(0,-12,90,2,'silver')
for s,name in sides:
    box(9*s,-10,86,6,6,8,'coal',1)
    box(9*s,-13,90,6,2,4,'fold')
    box(9*s,-14,88,2,1,5,'leather')
    put(9*s,-14,90,'sun')
    box(s*13,1,87,5,7,7,'coal',1)
    box(s*8,-9,95,5,5,20,'coal',1)
    line((8*s,-10,112),(12*s,-6,122),'ink',5,5,2)
    box(12*s,0,119,5,14,4,'rubber',1)
    box(12*s,0,123,4,10,1,'cloth')
    line((12*s,6,122),(9*s,9,112),'coal',5,4,2)
    for z in [116,119]:box(s*11,-10 if z==116 else -9,z,4,2,1,'edge')
    line((s*10,-12,112),(s*12,-9,122),'cloth',3,2,2)
    for z,y in [(116,-12),(119,-11)]:
        box(s*11,y,z,4,2,1,'silver')
    buckle(s*9,-12,97,2,'edge')
    box(9*s,-12,103,3,3,8,'steel')
    box(9*s,-14,105,2,1,3,'gold' if s==1 else 'coal')
    put(9*s,-14,104,'silver')
box(0,-10,99,13,5,15,'ink',1)
box(0,-13,103,11,3,10,'steel')
box(0,-14,103,10,3,9,'gold')
box(0,-16,105,7,1,3,'coal')
box(0,-16,109,4,1,1,'light')
for i in [-4,4]:
    for z in [104,110]:put(i,-16,z,'bronze')
box(0,-12,114,11,4,4,'edge',1)
box(0,-14,114,7,2,4,'bone')
box(0,-15,115,4,1,1,'tan')
part='08 Life support'
box(0,11,92,23,10,28,'ink',3)
box(0,15,95,19,7,24,'coal',2)
box(0,18,97,13,4,21,'steel',1)
box(0,20,100,11,2,13,'rubber')
box(0,21,102,9,2,8,'ochre')
for z in [104,107]:
    box(0,22,z,7,1,2,'light')
box(0,20,113,9,3,5,'edge',1)
for z in [114,116]:box(0,22,z,6,1,1,'bone')
box(0,14,83,17,9,11,'cloth',2)
for z in [84,88,92]:box(0,19,z,15,1,1,'fold')
for s,name in sides:
    box(s*6,19,83,2,2,11,'leather')
    buckle(s*6,20,89,1,'bronze')
    box(10*s,14,98,5,9,18,'steel',1)
    box(10*s,18,101,4,3,12,'coal')
    box(10*s,20,103,2,1,5,'light')
    box(12*s,14,103,2,4,5,'gold')
    box(7*s,19,96,2,4,22,'edge')
    for z in [98,111,116]:box(7*s,21,z,2,2,1,'coal')
    box(10*s,14,86,4,5,9,'edge',1)
    box(10*s,14,92,4,5,1,'bronze',1)
    line((10*s,15,99),(10*s,18,95),'rubber',2,2,2)
box(0,15,118,15,6,3,'rubber',1)
box(0,14,121,6,3,1,'gold')
box(0,14,122,4,1,1,'light')
for y,z,Y,Z in [(18,102,23,98),(23,98,23,92),(23,92,21,90),(21,90,17,91),(17,91,16,96)]:
    line((-11,y,z),(-11,Y,Z),'ink',2,2,2)
part='09 Collar'
loft(0,0,[(118,9,8,'steel'),(120,10,9,'bone'),(122,9,8,'rubber'),(124,7,7,'coal')])
part='10 Respirator'
loft(0,0,[(123,6,7,'ink'),(126,8,9,'coal'),(131,9,10,'rubber'),(139,10,10,'ink')])
for s,name in sides:
    box(s*8,-3,131,3,8,7,'leather',1)
    for x,r,c in [(9,4,'ink'),(10,3,'tan'),(11,2,'coal')]:disc(x*s,-2,134,r,c,0)
    line((8*s,-4,131),(6*s,-11,127),'leather',3,3,3)
    for y,r,c in [(-10,3,'rubber'),(-11,3,'edge'),(-12,3,'silver'),(-13,2,'coal'),(-14,1,'rubber')]:
        disc(6*s,y,127,r,c)
    for i in [-1,1]:box(6*s+i,-14,126,1,1,3,'cloth')
loft(0,-10,[(123,3,3,'rubber'),(126,4,5,'coal'),(129,3,4,'cloth'),(133,1,2,'steel')])
disc(0,-15,126,2,'ink')
for z in [125,127]:box(0,-16,z,3,1,1,'steel')
for z in [126,129,132,135]:
    box(0,9,z,11,3,1,'rubber',1)
part='11 Visor'
for x in range(-8,9):
    y=-11+max(0,abs(x)-5)
    z=131+(2 if abs(x)<=1 else 0)+(1 if abs(x)>5 else 0)
    box(x,y,z,1,4,140-z,'ink')
    if abs(x)<8:
        box(x,y-1,z+1,1,2,139-z,'glass')
        if abs(x)<7:box(x,y-2,z+1,1,2,138-z,'amber' if x<3 else 'gold')
        if x in [-5,-4]:box(x,y-2,134,1,1,3,'sun')
part='12 Helmet'
loft(0,0,[(137,10,11,'ink'),(139,11,12,'steel'),(140,11,12,'silver'),(142,10.8,11.5,'bone'),(145,10,11,'bone'),(148,7.6,9,'bone'),(150,4,5,'bone')],2.35)
for (x,y,z),(obj,c) in list(grid.items()):
    if obj==part and abs(x)<=1 and z>=142:put(x,y,z,'gold')
for s,name in sides:
    box(10*s,0,140,2,10,2,'bone')
    box(9*s,0,144,2,7,1,'rubber')
    box(8*s,0,145,2,5,1,'steel')
    box(7*s,-8,141,4,5,2,'coal',1)
    box(5*s,-11,141,2,3,2,'gold')
box(0,-12,139,9,4,5,'coal',1)
box(0,-14,140,7,3,5,'bronze',1)
box(0,-15,141,5,2,3,'hot')

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
model=bpy.data.collections.new('FIELD WORKER | 150')
scene.collection.children.link(model)
def linear(h):
    return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
mats={}
for c,h in colors.items():
    m=bpy.data.materials.new(c.title())
    m.diffuse_color=linear(h)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=linear(h)
    bs.inputs['Roughness'].default_value=.58
    if c in ('light','hot'):
        bs.inputs['Emission Color'].default_value=linear(h)
        bs.inputs['Emission Strength'].default_value=4 if c=='hot' else 2
    if c not in ('hot','light'):
        nodes=m.node_tree.nodes
        def node(kind,x,y):
            n=nodes.new(kind)
            n.location=(x,y)
            return n
        link=m.node_tree.links.new
        uv=node('ShaderNodeTexCoord',-1250,0)
        sep=node('ShaderNodeSeparateXYZ',-1050,0)
        link(uv.outputs['UV'],sep.inputs[0])
        mx=node('ShaderNodeMath',-650,0)

        for i in range(2):
            dist=node('ShaderNodeMath',-850,-190*i)
            dist.operation='PINGPONG'
            dist.inputs[1].default_value=.5
            link(sep.outputs[i],dist.inputs[0])
            link(dist.outputs[0],mx.inputs[i])
        mx.operation='MINIMUM'
        ramp=node('ShaderNodeValToRGB',-440,0)
        for e,q,t in zip(ramp.color_ramp.elements,[0,.045],[.71,1]):
            e.position=q
            e.color=tuple(v*t for v in linear(h)[:3])+(1,)
        link(mx.outputs[0],ramp.inputs[0])
        link(ramp.outputs[0],bs.inputs[0])
    mats[c]=m
corners=np.array([[i&1,(i>>1)&1,i>>2] for i in range(8)],dtype='f')-.5
faces=np.array([[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]],dtype='i')
parts=sorted(set(a for a,c in grid.values()))
for part in parts:
    cells=[(p,c) for p,(a,c) in grid.items() if a==part]
    xyz=np.array([p for p,c in cells],dtype='f')
    pal=sorted(set(c for p,c in cells))
    mesh=bpy.data.meshes.new(part)
    mesh.from_pydata((xyz[:,None,:]+corners).reshape(-1,3).tolist(),[],(faces+8*np.arange(len(cells))[:,None,None]).reshape(-1,4).tolist())
    uv=mesh.uv_layers.new(name='Unit face',do_init=False)
    uv.uv.foreach_set('vector',np.tile(np.array([0,0,1,0,1,1,0,1],dtype='f'),6*len(cells)))
    for c in pal:mesh.materials.append(mats[c])
    mesh.polygons.foreach_set('material_index',np.repeat([pal.index(c) for p,c in cells],6).astype('i'))
    mesh.update()
    obj=bpy.data.objects.new(part,mesh)
    model.objects.link(obj)
    obj['voxels']=len(cells)
    obj['unit']=1
np.savez_compressed(root/'worker.npz',xyz=np.array(list(grid),dtype='i2'),palette=np.array(list(colors.values())),parts=parts,
    color=np.array([list(colors).index(c) for a,c in grid.values()],dtype='u1'),
    part=np.array([parts.index(a) for a,c in grid.values()],dtype='u1'))
studio=bpy.data.collections.new('Studio')
scene.collection.children.link(studio)
def aim(obj,loc,target=(0,0,75)):
    obj.location=loc
    obj.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.cameras.new('Orthographic')
cam.type='ORTHO'
cam.clip_end=2000
camera=bpy.data.objects.new('Portrait',cam)
studio.objects.link(camera)
scene.camera=camera
aim(camera,(205,-385,210))
cam.ortho_scale=179
for label,loc,power,size,tint in [('Key',(-100,-150,260),540000,135,(1,.87,.75)),('Fill',(150,-90,160),270000,115,(.78,.86,1)),('Rim',(30,110,220),520000,100,(1,.88,.7))]:
    lamp=bpy.data.lights.new(label,'AREA')
    lamp.energy=power
    lamp.shape='DISK'
    lamp.size=size
    lamp.color=tint
    o=bpy.data.objects.new(label,lamp)
    studio.objects.link(o)
    aim(o,loc)
world=scene.world=bpy.data.worlds.new('Soft daylight')
world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.48,.48,.56,1)
scene.render.engine='CYCLES'
scene.cycles.samples=8
scene.cycles.use_denoising=True
scene.render.resolution_x=960
scene.render.resolution_y=1280
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.filepath='//worker.png'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True
            space.shading.cavity_type='WORLD'
            space.region_3d.view_location=(0,0,75)
            space.region_3d.view_distance=245
            space.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
            space.region_3d.view_perspective='ORTHO'
bpy.context.preferences.filepaths.save_version=0
path=str(root/'worker.blend')
bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
bpy.ops.wm.open_mainfile(filepath=path)
scene=bpy.context.scene
seen=set()
for o in scene.objects:
    if o.type!='MESH':continue
    assert o.matrix_world==o.matrix_world.Identity(4)
    v=np.empty(len(o.data.vertices)*3,dtype='f')
    o.data.vertices.foreach_get('co',v)
    cubes=v.reshape(-1,8,3)
    centres=cubes.mean(axis=1)
    assert np.all(centres==centres.round()) and np.all(cubes-centres[:,None,:]==corners)
    assert len(o.data.polygons)==6*len(centres)
    for p in centres.astype(int):
        k=tuple(p)
        assert k not in seen and grid[k][0]==o.name
        seen.add(k)
assert seen==grid.keys()
print('VERIFIED',len(seen),len(parts))
while seen:
    stack=[seen.pop()]
    group=stack.copy()
    while stack:
        x,y,z=stack.pop()
        for p in [(x-1,y,z),(x+1,y,z),(x,y-1,z),(x,y+1,z),(x,y,z-1),(x,y,z+1)]:
            if p in seen:
                seen.remove(p)
                stack.append(p)
                group.append(p)
    assert len(group)==len(grid), 'Disconnected voxels'
    print('COMPONENT',len(group),np.array(group[:3]).tolist())

def previews(width=480):
    import tempfile
    scene.render.resolution_x=width
    scene.render.resolution_y=width*2
    scene.camera.data.ortho_scale=168
    scene.cycles.samples=6
    sheet=np.empty((width*2,width*4,4),dtype='f')
    with tempfile.TemporaryDirectory() as tmp:
        for i,pos in enumerate([(0,-400,75),(-400,0,75),(0,400,75),(275,-365,320)]):
            aim(scene.camera,pos)
            scene.render.filepath=str(Path(tmp)/'view.png')
            bpy.ops.render.render(write_still=True)
            im=bpy.data.images.load(scene.render.filepath,check_existing=False)
            pixels=np.empty(width*width*8,dtype='f')
            im.pixels.foreach_get(pixels)
            sheet[:,i*width:(i+1)*width]=pixels.reshape(width*2,width,4)
            bpy.data.images.remove(im)
    sheet[:,:,:3]=sheet[:,:,:3]*sheet[:,:,3:]+np.array([.94,.93,.92])*(1-sheet[:,:,3:])
    sheet[:,:,3]=1
    out=bpy.data.images.new('Views',width*4,width*2,alpha=True)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw=str(root/'views.png')
    out.file_format='PNG'
    out.save()
previews(540)
