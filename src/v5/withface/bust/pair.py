"""Open the two locally built models side by side, with an independent pivot for each."""
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import OUT, LOOK, studio, view, xyz, accelerate
from geom import group


def pair():
    sc = studio('V5.1 | Bust comparison')
    objects = 0
    for title,offset in [('V5.1-withface',-164),('V5.1-withface-anime',164)]:
        parent = group(title)
        root = bpy.data.objects.new(title,None)
        parent.objects.link(root)
        root.empty_display_type = 'PLAIN_AXES'
        root.empty_display_size = 15
        root.location.x = offset
        with bpy.data.libraries.load(str(OUT/(title+'-bust.blend')),link=False) as (source,target):
            target.collections = [n for n in source.collections if n[:2].isnumeric()]
        assert len(target.collections)==5
        for collection in target.collections:
            parent.children.link(collection)
            for obj in collection.objects:
                obj.parent = root
                objects += 1
    view(sc,0,2,682,xyz(LOOK))
    sc.render.resolution_x,sc.render.resolution_y = 2048,1080
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            v = area.spaces.active.region_3d
            v.view_rotation = sc.camera.rotation_euler.to_quaternion()
            v.view_distance = 565
            v.view_location = xyz(LOOK)
    path = OUT/'compare.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc = bpy.context.scene
    assert not bpy.data.libraries
    assert sum(o.type=='MESH' for o in sc.objects)==objects
    for root in (sc.objects['V5.1-withface'],sc.objects['V5.1-withface-anime']):
        assert len(root.children)>200
    print('Verified models:',objects,flush=True)
    accelerate(sc)
    sc.cycles.samples = 12
    sc.render.resolution_percentage = 55
    sc.render.filepath = str(OUT/'joint-check.png')
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    pair()
