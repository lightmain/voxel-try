"""Measure the evaluated tread surfaces in the travelling action, in cm."""
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from motion import FPS, STRIDE, SIDES

path = HERE.parents[1] / 'build/v4/V4.2-walk.blend'
bpy.ops.wm.open_mainfile(filepath=str(path))
scene = bpy.context.scene
arm = bpy.data.objects['V4 | Worker']
assert arm.animation_data.action.name == 'Walk | In place'
arm.animation_data.action = bpy.data.actions['Walk | Forward 126 cm']


def tread(obj,deps):
    o = obj.evaluated_get(deps)
    coords = np.empty(len(o.data.vertices)*3,np.float32)
    o.data.vertices.foreach_get('co',coords)
    transform = np.asarray(o.matrix_world)
    return coords.reshape(-1,3) @ transform[:3,:3].T + transform[:3,3]


for s,side in SIDES:
    meshes = [o for o in scene.objects if o.name.startswith('Boot | tread')
              and o.parent_bone=='foot'+side]
    samples = []
    for t in range(FPS+1):
        scene.frame_set(t+1+(12 if s<0 else 0))
        deps = bpy.context.evaluated_depsgraph_get()
        samples.append(np.concatenate([tread(o,deps) for o in meshes]))
    samples = np.stack(samples)
    floor = samples[:,:,2].min(axis=1)
    assert max(abs(floor[:15]))<.002 and min(floor[15:24])>0, floor
    # For a pivoting boot, track the tread point that was lowest before each step.
    slip = []
    for i in range(14):
        j = np.argmin(samples[i if i<8 else i+1,:,2])
        slip.append(np.linalg.norm(samples[i+1,j,:2]-samples[i,j,:2]))
    drift = np.ptp(samples[3:9,:,:2],axis=0).max()
    assert drift<.001 and max(slip)<.25, (drift,slip)
    assert np.max(np.abs(samples[-1]-samples[0]+[0,STRIDE,0]))<.001
    print(side,'ground error:',max(abs(floor[:15])),'swing clearance:',max(floor),
          'flat drift:',drift,'roll drift per frame:',max(slip))
