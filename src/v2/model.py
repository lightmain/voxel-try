"""Editable closed meshes. X across shoulders, -Y forward, Z up."""
import math
import numpy as np
import bpy
from mathutils import Vector

from pathlib import Path
import runpy
materials = runpy.run_path(str(Path(__file__).with_name('palette.py')))['materials']

groups = {}


def add(obj, color):
    if part not in groups:
        groups[part] = bpy.data.collections.new(part)
        bpy.context.scene.collection.children.link(groups[part])
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    groups[part].objects.link(obj)
    obj.name = part + ' | ' + color
    obj.data.materials.append(materials[color])
    obj['part'] = part
    obj['priority'] = len(bpy.context.scene.objects)


def box(color, center, size, bevel=.45, angles=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    for v in obj.data.vertices:
        v.co = [x*d for x, d in zip(v.co, size)]
    obj.rotation_euler = tuple(map(math.radians, angles))
    mod = obj.modifiers.new('Rounded edges', 'BEVEL')
    mod.width = min(bevel, min(size)*.47)
    mod.segments = 3
    add(obj, color)


def disc(color, center, axis, radius, depth):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=depth,
                                       location=center)
    obj = bpy.context.object
    obj.rotation_euler = Vector(axis).to_track_quat('Z', 'Y').to_euler()
    mod = obj.modifiers.new('Lip', 'BEVEL')
    mod.width = .22
    mod.segments = 2
    add(obj, color)


def cloth(rows):
    """Cubic interpolation of garment profiles, with creases at flexion points."""
    data = np.array([(*row[:5],row[5] if len(row)>5 else 0) for row in rows])
    tangents = np.gradient(data,axis=0)
    samples = []
    for i,(a,b) in enumerate(zip(data,data[1:])):
        for t in np.linspace(0,1,max(5,int((b[0]-a[0])*3)),endpoint=False):
            samples.append(a+(b-a)*t*t*(3-2*t)+t*(1-t)*(
                (1-t)*tangents[i]-t*tangents[i+1]))
    return samples+[data[-1]]


def wrinkle(z, a, side, leg):
    # Each ridge has a steeper recessed edge on one side.
    creases = ([(28,1.3,1.2),(31,-1.6,.85),(34,1.4,.74),(39,-2,.45),
                (51,1.4,.84),(54,-1.7,.95),(58,1.7,.8),(64,-3,.5),(74,3,.6)]
               if leg else [(93,-1,.65),(95,1.2,.85),(98,-1.2,.95),
                            (101,1.2,.8),(107,1.6,.42),(116,-2,.48)])
    s = math.sin
    total = .18*s(7*a+.28*z)+.14*s(4*a-.31*z)
    for j,(height,slope,scale) in enumerate(creases):
        if abs(z-height)>7:
            continue
        t = z-height-slope*s(a+.7*side)-.5*s(3*a+j+side)
        total += .8*scale*(.7+.3*s(2*a+j))*(math.exp(-t*t/.95)-.74*math.exp(-(t+.99)**2/.52))
    fade = min(1,max(0,(79-z)/7)) if leg else min(1,max(0,(110-z)/6))
    if not leg:
        fade *= min(1,max(0,(z-93)/2),max(0,(102-z)/2))
    return total*fade


def loft(color, rows, power=.8, folds=0, wall=None):
    """Join cross sections (z, x, y, half width, half depth[, tilt])."""
    verts, faces = [], []
    garment = len(rows)>8 and (part.startswith("Leg.") or part.startswith("Sleeve."))
    if garment:
        rows = cloth(rows)
    n = 64 if garment else 32

    def curve(t):
        return math.copysign(abs(t)**power, t)

    for j, (z, x, y, w, d, *tilt) in enumerate(rows):
        for i in range(n):
            a = math.tau*i/n
            wave = folds*math.sin(5*a + j*.74)
            if garment:
                wave = wrinkle(z,a,1 if x>0 else -1,color=="Canvas")
            dz = tilt[0]*math.cos(a) if tilt else 0
            verts.append((x+(w+wave)*curve(math.cos(a)),
                          y+(d+wave)*curve(math.sin(a)), z+dz))
            if j:
                u, v = (j-1)*n+i, (j-1)*n+(i+1)%n
                faces.append((u, v, v+n, u+n))
    if wall:
        # Return along the inside of the band, joining the two open rims.
        assert len(rows)==2
        for j,(z,x,y,w,d,*_) in enumerate(rows):
            for a,b,c in verts[j*n:(j+1)*n]:
                verts.append((x+(a-x)*(1-wall/w),y+(b-y)*(1-wall/d),c))
        for i in range(n):
            k = (i+1)%n
            faces.extend([(2*n+i,3*n+i,3*n+k,2*n+k),
                          (i,2*n+i,2*n+k,k),(n+i,n+k,3*n+k,3*n+i)])
    else:
        faces += [tuple(reversed(range(n))), tuple(range(len(verts)-n, len(verts)))]
    mesh = bpy.data.meshes.new(color)
    origin = Vector(verts[0])
    origin.xy = rows[0][1:3]
    mesh.from_pydata([Vector(p)-origin for p in verts], [], faces)
    obj = bpy.data.objects.new(color, mesh)
    obj.location = origin
    for face in list(mesh.polygons)[:-2]:
        face.use_smooth = True
    add(obj, color)


part = 'Suit'
loft('Canvas', [(77,0,1,7,5),(83,0,0,11,7),(86,0,0,12,8),
                (90,0,0,11,8),(100,0,0,13,9),(112,0,0,13,9),
                (118,0,0,12,8),(121,0,0,8,6)], .72, .18)
box('Leather',(0,-8,97),(2,2,22))
loft('Carbon',[(116,0,0,9,8),(121,0,0,8,8),(129,0,-1,6,6)])
loft('Ivory',[(118,0,1,9,8),(121,0,1,10,9),(124,0,2,9,8)])
loft('Rubber',[(123,0,1,8,8),(128,0,0,7,7)])
part = 'Belt'
loft('Leather',[(87,0,0,13,9),(92,0,0,13,9)], .55, wall=3.6)
box('Steel',(0,-9,90),(6,3,5))
box('Carbon',(0,-10.5,90),(4,1.4,3),.2)
box('Sand',(1,-11,90),(2,1,1))

for s in (-1, 1):
    suffix = '.L' if s > 0 else '.R'
    # Shift one foot back and flex the opposite knee.
    y = 2*s
    x = 10*s
    part = 'Leg'+suffix
    loft('Canvas', [
        (23,x,y,5,5),(26,x,y,7.6,7),(29,x+.45*s,y,7.3,7.3,.6*s),
        (31,x,y,6,6,-.6*s),(33,x,y,7,7,.8*s),(38,x,y,7.2,7.4),
        (44,x,y-1,6.4,6.2),(49,x,y-2,6.1,6.4),(53,x,y-2,7,7,s),
        (55,x-s,y-1,6.4,6,-.5*s),(58,x-s,y-1,7.3,7.2,.9*s),
        (69,8.9*s,y*.65,7.45,8),(77,7*s,1,7.4,8),(83,7*s,1,6,7)
    ], .77, .36)
    loft('Fold',[(24,x,y,5.7,6),(25,x,y,6.9,7,.6*s),
                 (26.4,x,y,7.5,7.3,-.45*s),(27,x,y,7.2,7.1,-.5*s)],.76)
    part = 'Boot'+suffix
    for color,z,h,w,d in [('Rubber',1.5,3.9,14,28),('Leather',4,2,13.6,27),
                          ('Carbon',6,4,13.2,26),('Slate',8,3,12.6,24)]:
        box(color,(x+s,y-6,z),(w,d,h),1.5,(0,0,5*s))
    loft('Carbon',[(6,x,y-4,6,11),(10,x,y-4,5.9,10),
                   (15,x,y,5.2,6),(25,x,y,5,5.5)],.6)
    box('Gold',(x+2*s,y-14,9),(12,2,2),.6,(0,0,5*s))
    box('Sand',(x+2*s,y-17,8),(9,5,4),1.4,(0,0,5*s))
    box('Ochre',(x+2*s,y-15,10),(10,2,1.5),.4,(0,0,5*s))
    for z,dy in [(11,-11),(13,-8),(17,-6)]:
        box('Steel',(x+s,y+dy,z),(8,2,1.6),.4,(15,0,5*s))
    for z,c in [(17,'Webbing'),(22,'Ochre')]:
        loft(c,[(z-1.3,x,y,5.6,6.4),(z+1.3,x,y,5.6,6.4)],.65)
        box('Steel',(x+3*s,y-6,z),(3,2,2.5))
    part = 'Knee'+suffix
    for z in (42,49):
        loft('Webbing',[(z-1.6,x,y-2,7,7),(z+1.6,x,y-2,7,7)],wall=2)
    box('Steel',(x,y-8,46),(10,4,14),1.6,(6,0,3*s))
    box('Sand',(x,y-10,46),(8,3,12),1.2,(6,0,3*s))

    part = 'Pouches'+suffix
    loft('Leather',[(67,9*s,y*.65,8.15,8.9,s),(70,9*s,y*.65,8.15,8.9,s)],.75,wall=2)
    box('Steel',(10*s,y-8,69),(3,2,3))
    box('Slate',(14*s,y-5,67),(6,6,14),.9,(0,-6*s,18*s))
    box('Steel',(14*s,y-8,70),(6,2,5),.6,(0,-6*s,18*s))
    box('Leather',(14*s,y-9,68),(2,2,5))
    box('Gold',(14*s,y-10,69),(1,1,2))
    disc('Carbon',(17*s,y-2,70),(0,0,1),1.6,15)
    disc('Signal' if s<0 else 'Sand',(17*s,y-2,75),(0,0,1),1.8,5)
    part = 'Belt pouch'+suffix
    box('Canvas',(9*s,-9,90),(6,4,8),.8)
    box('Steel',(9*s,-10,91),(5,2,4))
    box('Leather',(9*s,-11,90),(2,2,5))
    box('Gold',(9*s,-12,90),(1,1,2))

    part = 'Sleeve'+suffix
    def sleeve(color, rows, wall=None):
        loft(color, [(z,s*u,v,w,w+.25,s*t) for z,u,v,w,t in rows], .88,.19,wall)
    sleeve('Ochre',[
        (90,21,-2,4,0),(94,20,-1,5,.6),(96,20,0,4.5,-.6),
        (98,20,1,5.7,.7),(100,19,1,5,-.5),(102,19,1,5.6,.8),
        (105,18,1,5,1),(112,17,0,5.3,1),(117,15,0,5.6,.5),
        (120,14,0,4.6,0),(122,14,0,2,0)])
    sleeve('Ivory',[(102,19,1,5.95,1),(106,18,1,5.7,1)])
    sleeve('Ivory',[(88,21,-2,5.2,.9),(92,21,-1,5.1,.9)])
    sleeve('Fold',[(78,23,-5,3.4,0),(83,22,-4,4.1,.6),(89,21,-2,5,.9)])
    sleeve('Slate',[(85,22,-3,5,.8),(89,21,-2,5.3,.8)])
    sleeve('Leather',[(79,23,-5,3.9,.2),(81,23,-5,4,.2)])
    part = 'Shoulder'+suffix
    sleeve('Webbing',[(108,17,0,5.9,.8),(111,17,0,5.9,.8)],2)
    box('Slate',(20*s,0,113),(5,11,10),1.2,(0,-16*s,0))
    box('Steel',(23*s,0,113),(2,7,6),.6,(0,-16*s,0))
    box('Gold',(24*s,0,113),(1.6,5,1.6),.3,(0,-16*s,0))
    part = 'Glove'+suffix
    box('Carbon',(23*s,-6,75),(6,7,8),1.7)
    box('Sand',(25*s,-6,75),(3,7,6),.8)
    for i in range(4):
        z = 69+abs(i-1.5)*.8
        box('Rubber',(23*s,-8.5+i*1.7,z),(2.9,1.65,6),.7,(0,12*s,0))
        box('Fold',(21.6*s,-8.5+i*1.7,z-2.6),(2.5,1.6,3),.6,(0,45*s,0))
    box('Canvas',(20.6*s,-9,73),(2.7,3,5),1,(15,12*s,0))


part = 'Harness'
for s in (-1, 1):
    loft('Webbing', [(92,8*s,-7,2,2),(104,8*s,-8,2,2),
                     (114,9*s,-9,2.4,2),(120,11*s,-6,2.6,3),
                     (123,11*s,0,2.6,7),(125,11*s,0,2,5)], .44)
    box('Ivory',(6*s,-6,121),(2.4,5,8),.8,(-26,18*s,0))
    box('Webbing',(8*s,-8,100),(3,3,16),.5,(5,0,0))
    box('Carbon',(11*s,5,116),(4,6,14),1,(15,0,0))
    for z in (97,117):
        box('Steel',(9*s,-10,z),(5,3,5),.6,(0,10*s,0))
        box('Webbing',(9*s,-12,z),(3,1.5,3))
        box('Sand',(9*s,-13,z),(4,1,1))
    box('Slate',(8*s,-10,107),(3,4,10))
    box('Sand',(8*s,-12,108),(2,2,5))
    box('Gold',(8*s,-13,108),(1,1,2))
box('Carbon',(0,-10,110),(14,5,16),1)
box('Steel',(0,-12,116),(12,3,5))
box('Ivory',(0,-14,116),(7,2,4))
box('Sand',(0,-15,116),(4,1,1))
box('Ochre',(0,-13,107),(10,4,9),.8)
box('Slate',(0,-15,107),(7,2,3))
box('Light',(0,-16,109),(4,1,1))
for s in (-1,1):
    box('Steel',(4*s,-15,106),(1,1,2))

part = 'Pack'
box('Carbon',(0,12,108),(22,11,26),2)
box('Slate',(0,17,108),(18,6,23),1.5)
box('Steel',(0,20,114),(14,3,7))
box('Sand',(0,22,114),(7,2,3))
box('Ochre',(0,20,105),(10,4,8))
for z in (104,107):
    box('Light',(0,22,z),(7,1.4,1.4))
box('Carbon',(0,13,96),(15,7,6))
box('Leather',(0,13,89),(17,9,10),1)
box('Canvas',(0,16,91),(17,4,5),.8)
box('Slate',(0,15,124),(7,3,2))
box('Gold',(0,15,125),(4,2,1))
for s in (-1,1):
    box('Slate',(3*s,15,121),(2,3,6))
    box('Webbing',(6*s,19,108),(2,4,23))
    box('Steel',(10*s,16,108),(4,7,14),1)
    box('Light',(11*s,19,106),(2,2,5))
    box('Webbing',(5*s,17,89),(2,4,10))
    box('Sand',(5*s,19,90),(2,1,2))
    disc('Steel',(11*s,13,88),(0,0,1),2.6,11)
    disc('Carbon',(11*s,12,94),(0,0,1),1.6,2)

part = 'Head'
loft('Carbon',[(125,0,-2,5,6),(130,0,-1,8,9),(139,0,0,9,10),
               (145,0,0,8,8)],.7)
for s in (-1,1):
    disc('Rubber',(8*s,-1,136),(s,0,0),4.4,3)
    disc('Sand',(10*s,-1,136),(s,0,0),3,2)
    disc('Fold',(11*s,-1,136),(s,0,0),2,1.3)
part = 'Visor'
box('Rubber',(0,-9,136),(17,6,9),2)
loft('Glass',[(133,0,-10,6,2.7),(135,0,-10,7.4,3.4),
              (139,0,-10,7.4,3.4),(140,0,-10,6,3)],.54)
part = 'Mask'
loft('Fold',[(125,0,-8,4,4),(127,0,-9,6,5),(131,0,-10,5,5),
             (135,0,-12,1.6,2)],.68)
disc('Rubber',(0,-15,129),(0,-1,0),2.4,2)
disc('Steel',(0,-16,129),(0,-1,0),1.3,1.3)
for s in (-1,1):
    for offset,c,r in [(0,'Carbon',3.6),(1.8,'Sand',3.2),(3,'Steel',2.7),(4,'Fold',2)]:
        disc(c,(s*(5+.65*offset),-10-.76*offset,129),(s*.65,-.76,0),r,2)
part = 'Helmet'
loft('Ivory',[(139,0,0,10,11),(142,0,0,11,12),(146,0,0,10,11),
              (149,0,0,8,9),(151,0,0,5,6)],.75)
loft('Sand',[(139,0,0,11,12),(141,0,0,11.5,12.5),(143,0,0,11,12)],.66)
loft('Gold',[(142,0,0,1.8,12.6),(146,0,0,1.8,11.6),
             (150,0,0,1.8,9),(151.4,0,0,1.8,6)],.32)
loft('Steel',[(141,0,0,11.6,12.7),(142.3,0,0,11.4,12.4)],.66,wall=1.4)
box('Slate',(0,-11,142),(19,5,2))
for s in (-1,1):
    box('Slate',(6*s,-9,145),(3,5,2),.5,(0,0,24*s))
    box('Slate',(9*s,0,145),(3,9,2))
    box('Ivory',(10*s,0,142),(3.6,11,4))
box('Carbon',(0,-13,144),(9,4,6),.8)
box('Gold',(0,-15,144),(7,2,5))
box('Light',(0,-16,144),(5,1.5,3))

# Chamfered plates drawn in the local XZ plane.
def plate(color,center,outline,depth,bevel=.25,angle=0):
    n = len(outline)
    vertices = [(x,y,z) for y in (-depth/2,depth/2) for x,z in outline]
    faces = [tuple(range(n)),tuple(reversed(range(n,2*n)))]
    for i in range(n):
        j = (i+1)%n
        faces.append((i,i+n,j+n,j))
    mesh = bpy.data.meshes.new(color)
    mesh.from_pydata(vertices,[],faces)
    obj = bpy.data.objects.new(color,mesh)
    obj.location = center
    obj.rotation_euler.z = math.radians(angle)
    mod = obj.modifiers.new('Edge radius','BEVEL')
    mod.width,mod.segments = bevel,3
    add(obj,color)


part = 'Mask'
plate('Carbon',(0,-14,131),[(-3,-2),(3,-2),(2,1),(1,4),(-1,4),(-2,1)],2)
plate('Slate',(0,-15,132),[(-2,-1),(2,-1),(1,2),(-1,2)],1.3)
for z in (128,130):
    box('Carbon',(0,-17,z),(3,1.3,1),.3)

part = 'Helmet'
box('Steel',(0,-12,140),(17,4,1.4),.55)
box('Sand',(0,-11,147),(4,3,1.5))
part = 'Harness'
plate('Slate',(0,-14,111),[(-6,-1),(6,-1),(6,1),(-6,1)],2)
box('Carbon',(0,-16,106),(5,1.5,2))
box('Steel',(0,-17,106),(3,1.25,1))
box('Steel',(0,-15,114),(8,1.5,1.3))
part = 'Pack'
box('Steel',(0,19,96),(17,2,2))
box('Carbon',(0,22,111),(10,1.4,1.4))
box('Sand',(0,23,115),(6,1.5,1))
box('Fold',(0,18,88),(9,1.4,1.4))

for s in (-1,1):
    suffix = '.L' if s>0 else '.R'
    x,y = 10*s,2*s
    part = 'Mask'
    axis = (.65*s,-.76,0)
    disc('Carbon',(8*s,-13.5,129),axis,2.45,1.45)
    for z in (128,130):
        box('Steel',(8.5*s,-14,z),(3.3,1.4,.94),.25,(0,0,40*s))
    part = 'Helmet'
    box('Carbon',(7*s,-12,143),(4,2,1.5),.4,(0,0,15*s))
    box('Steel',(5*s,-14,144),(1.5,2,3.5))
    box('Sand',(10*s,-5,143),(2,3,4))
    box('Slate',(10*s,1,140),(3.8,4,2))
    for z,dy in [(145,-10),(148,-8),(150,-5)]:
        box('Ivory',(4*s,dy,z),(2,4,2),.65,(26,0,0))
    part = 'Harness'
    # Sloping shoulder straps, metal adjusters and loops.
    box('Fold',(11*s,-4,123),(5,8,3),1,(20,0,0))
    for z,dy in [(120,-9),(122,-7)]:
        box('Steel',(10*s,dy,z),(4.5,1.7,1.2),.35,(20,12*s,0))
    for z in (95,100,113,119):
        box('Leather',(9*s,-11,z),(3.6,2,1.3),.3,(0,8*s,0))
    box('Sand',(9*s,-13,111),(1.4,3,3))
    for z in (104,110):
        disc('Steel',(4*s,-15.5,z),(0,-1,0),.76,1.5)
    part = 'Shoulder'+suffix
    plate('Steel',(21*s,-5,113),[(-2,-4),(2,-4),(2,2),(1,4),(-1,4),(-2,2)],2,.45,20*s)
    box('Slate',(21*s,-6,113),(2,1.4,4),.35,(0,-12*s,0))
    disc('Sand',(21*s,-7,112),(0,-1,0),.8,1.25)
    part = 'Sleeve'+suffix
    box('Steel',(23*s,-7,86),(3,2,4),.4,(0,-12*s,0))
    box('Carbon',(23*s,-8,86),(1.5,1.3,2))
    part = 'Glove'+suffix
    for j in range(3):
        box('Leather',(26*s,-8+j*2,74),(1.6,1.4,4),.55)
    part = 'Pack'
    box('Steel',(9*s,19,98),(2,3,6))
    box('Slate',(11*s,20,111),(2,2,2))
    for z in (85,91):
        disc('Leather',(11*s,13,z),(0,0,1),2.8,1.4)
    box('Carbon',(7*s,18,120),(3,4,3))
    box('Sand',(7*s,20,120),(2,1.4,1.4))
    for z in (100,109,116):
        box('Steel',(6*s,21,z),(2.4,1.6,1.6))
    part = 'Knee'+suffix
    plate('Sand',(x,y-11,45),[(-3,-5),(3,-5),(4,-2),(4,3),
                            (3,5),(-3,5),(-4,3),(-4,-2)],2.6,.6)
    box('Ivory',(x,y-12,50),(6,2,1.5))
    box('Leather',(x,y-12,42),(5,1.6,1.1))
    for a in (-3,3):
        disc('Steel',(x+a,y-12.5,47),(0,-1,0),.72,1.5)
    part = 'Pouches'+suffix
    box('Leather',(11*s,y-9,69),(1.5,1.5,3.4))
    box('Steel',(14*s,y-8,63),(4,1.8,1.4))
    box('Signal' if s<0 else 'Sand',(15*s,y-6,75),(2.5,3,6),.6,(0,-8*s,0))
    box('Carbon',(15*s,y-6,78),(2,2,1.4))
    part = 'Boot'+suffix
    for j in range(5):
        box('Rubber',(x+s,y-17+j*5,1),(14.8,3,2.7),.45,(0,0,5*s))
    for j in range(3):
        box('Leather',(x+s,y-12+j*2,11+j*1.3),(8,1.6,1.5),.35,
            (20,0,(-1)**j*15))
    box('Slate',(x+5*s,y-5,13),(3,8,3),.7,(-22,0,0))
    disc('Gold',(x+6*s,y-6,14),(s,0,0),1.1,2)
    box('Carbon',(x,y+5,17),(4,3,9))
    box('Sand',(x,y-6,23),(6,2,2))
