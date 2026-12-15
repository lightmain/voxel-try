"""Import the original-sheet Hunyuan GLB and establish a common grid."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src/v2'))
from paint_ai import scan,islands
out=root/'build/v3'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(out/'seed.glb'))
obj,=[o for o in bpy.context.scene.objects if o.type=='MESH']
v=np.array([(obj.matrix_world @ p.co)[:] for p in obj.data.vertices])
v=(v-(v.max(0)+v.min(0))/2)*(151.99/np.ptp(v[:,2]))+[0,0,75.5]
faces=[t.vertices[:] for t in obj.data.loop_triangles]
main,*rest=islands(scan(v,faces))
xyz=np.array(sorted(main),np.int32)
print("grid",len(xyz),xyz.min(0),xyz.max(0),"islands",list(map(len,rest))[:10])
for h in range(5,152,10):
    r=xyz[xyz[:,2]==h,:2]
    print(h,r.min(0),r.max(0))
obj.matrix_world=Matrix.Identity(4)
obj.data.vertices.foreach_set("co",v.astype("f").ravel())
obj.data.update()
np.savez_compressed(out/'seed.npz',xyz=xyz,vertices=v,faces=faces)
bpy.context.preferences.filepaths.save_version=0
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            region = area.spaces.active.region_3d
            region.view_location = (0, 0, 75.5)
            region.view_distance = 260
bpy.ops.wm.save_as_mainfile(filepath=str(out/'seed.blend'),compress=True)
