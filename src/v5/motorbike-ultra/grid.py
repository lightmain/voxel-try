"""Sample closed solids using the V2 sampler, then build both V5.1 displays."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import bpy
import numpy as np

from coachwork import CELL

spec = spec_from_file_location('v2', Path(__file__).resolve().parents[2]/'v2/build.py')
v2 = module_from_spec(spec)
spec.loader.exec_module(v2)

# Axles and chain pass through neighbouring assemblies. Claim their cells last.
LAYERS = [11, 4, 5, 3, 12, 14, 15, 13, 7, 8, 1, 2, 9, 10, 6, 16, 17, 18, 19]


def islands(points):
    pending = set(points)
    result = []
    while pending:
        stack = [pending.pop()]
        group = []
        while stack:
            p = stack.pop()
            group.append(p)
            for q in v2.neighbors(p):
                if q in pending:
                    pending.remove(q)
                    stack.append(q)
        result.append(group)
    return sorted(result,key=len,reverse=True)


def sample_solids(objects, label):
    """Resolve overlaps once in the same order for colours and surface roles."""
    def priority(obj):
        return (obj.get('priority',0),LAYERS.index(int(obj['part'][:2])),
                -float(np.prod(obj.dimensions[:])),obj.name)

    graph = bpy.context.evaluated_depsgraph_get()
    cells = {}
    for obj in sorted(objects,key=priority):
        value = label(obj)
        cells.update(dict.fromkeys(v2.inside(obj,graph),value))
    return cells


def sample(objects,bone):
    cells = sample_solids(objects, lambda obj: (obj['part'],obj.active_material.name))
    entire = islands(cells)
    assert len(entire)==1, [(len(c),c[0]) for c in entire][:25]
    # If a pivot cuts off frame cells, attach those to the moving assembly
    # touching the most faces. Never change their colour or coordinates.
    segments = defaultdict(list)
    for p,(name,_) in cells.items():
        segments[bone[int(name[:2])]].append(p)
    fixed = {}
    loose = []
    for points in segments.values():
        main,*fragments = islands(points)
        fixed.update((p,cells[p][0]) for p in main)
        loose.extend(fragments)
    print('Joint fragments (cells):',sum(map(len,loose)),flush=True)
    attach(fixed,loose)
    # Keep distinct panels and pipes separate where larger solids divide them.
    parts = defaultdict(list)
    for p,name in fixed.items():
        parts[name].append(p)
    assigned = {}
    small = defaultdict(list)
    for name,points in sorted(parts.items()):
        for i,chunk in enumerate(islands(points)):
            if i and len(chunk)<40:
                small[bone[int(name[:2])]].append(chunk)
                continue
            key = name if not i else name+f' / {i+1}'
            assigned.update(dict.fromkeys(chunk,key))
    # Reassign small fragments within the same rigid assembly only.
    by_bone = defaultdict(dict)
    for p,name in assigned.items():
        by_bone[bone[int(name[:2])]][p] = name
    for key,group in by_bone.items():
        attach(group,small[key])
        assigned.update(group)
    assert assigned.keys()==cells.keys()
    names = sorted(set(assigned.values()))
    mats = sorted({v[1] for v in cells.values()})
    assert {int(n[:2]) for n in names}==set(bone)
    order = sorted(cells)
    xyz = np.array(order,dtype=np.int32)
    part = np.array([names.index(assigned[p]) for p in order],dtype=np.int32)
    color = np.array([mats.index(cells[p][1]) for p in order],dtype=np.int32)
    ground = {int(names[i][:2]) for i in part[xyz[:,2]==0]}
    assert xyz[:,2].min()==0 and ground=={6,7,8}, ground
    print('Grid:',len(xyz),np.ptp(xyz,axis=0)+1,len(names),'parts',len(mats),'materials',flush=True)
    return dict(xyz=xyz,part=part,material=color,parts=names,materials=mats,
                palette=[bpy.data.materials[m].diffuse_color[:] for m in mats],cell_cm=CELL)


def attach(owners,chunks):
    while chunks:
        left = []
        for chunk in chunks:
            votes = Counter(owners[q] for p in chunk for q in v2.neighbors(p) if q in owners)
            if votes:
                winner = min(votes,key=lambda name:(-votes[name],name))
                owners.update(dict.fromkeys(chunk,winner))
            else:
                left.append(chunk)
        assert len(left)<len(chunks), 'Isolated voxel cluster'
        chunks = left


def tile_finish(names):
    """A narrow line on each square face. The geometry remains exactly cubic."""
    tree = bpy.data.node_groups.new('Cell edge','ShaderNodeTree')
    tree.interface.new_socket(name='Value',in_out='OUTPUT',socket_type='NodeSocketFloat')
    def node(kind,x,y=0):
        n = tree.nodes.new(kind)
        n.location = x,y
        return n
    link = tree.links.new
    coord = node('ShaderNodeTexCoord',-1000)
    delta = node('ShaderNodeVectorMath',-780)
    delta.operation = 'SUBTRACT'
    delta.inputs[1].default_value = (.5,.5,0)
    link(coord.outputs['UV'],delta.inputs[0])
    dist = node('ShaderNodeVectorMath',-560)
    dist.operation = 'ABSOLUTE'
    link(delta.outputs[0],dist.inputs[0])
    split = node('ShaderNodeSeparateXYZ',-340)
    link(dist.outputs[0],split.inputs[0])
    edge = node('ShaderNodeMath',-120)
    edge.operation = 'MAXIMUM'
    for i in (0,1):
        link(split.outputs[i],edge.inputs[i])
    ramp = node('ShaderNodeMapRange',90)
    for i,v in enumerate((.464,.5,1,.72),1):
        ramp.inputs[i].default_value = v
    link(edge.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],node('NodeGroupOutput',320).inputs[0])
    for name in names:
        mat = bpy.data.materials[name]
        nt = mat.node_tree
        bs = nt.nodes.get('Principled BSDF')
        if name in ('mirror','windshield') or not bs or bs.inputs['Emission Strength'].default_value:
            continue
        group = nt.nodes.new('ShaderNodeGroup')
        group.node_tree = tree
        group.location = (-650,300)
        multiply = nt.nodes.new('ShaderNodeVectorMath')
        multiply.operation = 'SCALE'
        multiply.location = (-400,300)
        multiply.inputs[0].default_value = mat.diffuse_color[:3]
        nt.links.new(group.outputs[0],multiply.inputs['Scale'])
        nt.links.new(multiply.outputs[0],bs.inputs['Base Color'])


def display(data,ids,names,collection):
    # Generate in a separate scene. v2.surface clears the scene passed to it.
    scratch = bpy.data.scenes.new('Surface')
    cells = dict(zip(map(tuple,data['xyz'].tolist()),zip(ids.tolist(),data['material'].tolist())))
    v2.surface(scratch,cells,names,data['materials'])
    for obj in list(scratch.objects):
        scratch.collection.objects.unlink(obj)
        collection.objects.link(obj)
        mesh = obj.data
        uv = mesh.uv_layers.new(name='Cell')
        coords = np.tile(np.array([0,0,1,0,1,1,0,1],dtype='f'),len(mesh.polygons))
        uv.uv.foreach_set('vector',coords)
    bpy.data.scenes.remove(scratch)


def armature(joints,collection):
    from mathutils import Matrix,Vector
    rig = bpy.data.objects.new('Ultra | Controls',bpy.data.armatures.new('Ultra'))
    collection.objects.link(rig)
    rig.data.display_type = 'STICK'
    rig.show_in_front = True
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bones = rig.data.edit_bones
    root = bones.new('root')
    root.head,root.tail,root.use_deform = (0,0,0),(0,15,0),False
    for name,(parent,head,tail,_) in joints.items():
        b = bones.new(name)
        b.head = Vector(head)/CELL-Vector((0,0,.5))
        b.tail = Vector(tail)/CELL-Vector((0,0,.5))
        b.parent = bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.select_set(False)
    for name in joints:
        obj = collection.objects[name]
        b = rig.data.bones[name]
        obj.parent = rig
        obj.parent_type = 'BONE'
        obj.parent_bone = name
        obj.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0,b.length,0))).inverted()
    bpy.context.view_layer.update()
    return rig


def check(path,rigged=False):
    """Read back the data and verify every exposed face in the reopened file."""
    scene = bpy.context.scene
    with np.load(path) as data:
        xyz = data['xyz']
        assert xyz.dtype.kind=='i' and len(xyz)==len(np.unique(xyz,axis=0))
        assert data['cell_cm']==CELL and len(islands(map(tuple,xyz.tolist())))==1
        for field in ('material','part','bone') if rigged else ('material','part'):
            assert data[field].dtype.kind=='i' and data[field].shape==(len(xyz),)
            assert set(np.unique(data[field]))==set(range(len(data[field+'s'])))
        names = data['bones' if rigged else 'parts'].tolist()
        ids = data['bone' if rigged else 'part']
        cells = dict(zip(map(tuple,xyz.tolist()),zip(ids.tolist(),data['material'].tolist())))
        mats = data['materials'].tolist()
        assert np.allclose([bpy.data.materials[m].diffuse_color[:] for m in mats],data['palette'])
        for i,name in enumerate(names):
            obj = scene.objects[name]
            assert np.allclose(obj.matrix_world,np.eye(4),atol=1e-4)
            assert [m.name for m in obj.data.materials]==mats
            points = list(map(tuple,xyz[ids==i].tolist()))
            assert len(islands(points))==1,name
            expected = {(p,d):cells[p][1] for p in points
                        for d,q in zip(v2.dirs,v2.neighbors(p)) if cells.get(q,(-1,))[0]!=i}
            for f in obj.data.polygons:
                assert len(f.vertices)==4 and f.area==1
                key = (tuple(f.center-.5*f.normal),tuple(f.normal))
                assert expected.pop(key)==f.material_index
            assert not expected
        if rigged:
            assert not np.any(data['cap'])
            rig = scene.objects['Ultra | Controls']
            for i,name in enumerate(names):
                ob = scene.objects[name]
                assert ob.parent==rig and ob.parent_type=='BONE' and ob.parent_bone==name
                assert np.allclose(data['joints'][0,i],rig.pose.bones[name].head)
                assert np.allclose(data['matrices'][0,i],ob.matrix_world)
            moving = {'steering','front_wheel','swingarm','rear_wheel','kickstand'}
            for name in moving:
                pb = rig.pose.bones[name]
                pb.rotation_mode = 'XYZ'
                pb.rotation_euler.y = .22
            bpy.context.view_layer.update()
            for name in names:
                m = np.array(scene.objects[name].matrix_world)
                assert np.allclose(m[:3,:3].T@m[:3,:3],np.eye(3),atol=1e-5)
                assert np.allclose(m,np.eye(4),atol=1e-4)==(name not in moving)
    print('Verified:',path,flush=True)


def export(data,joints,bone,name,out,save):
    scene = bpy.context.scene
    scene.name = name+' | Cells'
    scene.frame_start = scene.frame_end = 1
    model = bpy.data.collections[name]
    for obj in list(model.all_objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    for c in list(model.children):
        bpy.data.collections.remove(c)
    tile_finish(data['materials'])
    display(data,data['part'],data['parts'],model)
    path = out/(name+'.npz')
    np.savez_compressed(path,**data)
    save(path.with_suffix('.blend'))
    check(path)

    model = bpy.data.collections[name]
    for obj in list(model.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    bpy.context.scene.name = name+' | Parts'
    names = list(joints)
    index = np.array([names.index(bone[int(p[:2])]) for p in data['parts']],dtype=np.int32)
    ids = index[data['part']]
    display(data,ids,names,model)
    rig = armature(joints,model)
    path = out/(name+'-parts.npz')
    np.savez_compressed(path,**data,bones=names,bone=ids,cap=np.zeros(len(ids),dtype=bool),
                        matrices=np.array([[model.objects[n].matrix_world[:] for n in names]],'f'),
                        joints=np.array([[rig.pose.bones[n].head[:] for n in names]]),fps=24)
    save(path.with_suffix('.blend'))
    check(path,True)
