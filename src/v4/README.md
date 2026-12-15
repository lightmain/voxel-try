# V4 人物行走动画

## V4.4 和 V4.5 表面稳定性与姿势数量

[V4.4 动画](../../assets/v4/V4.4-walk.blend) · [V4.5 每秒 8、12、24 个姿势对照](../../docs/images/v5/poses.mp4) · [与刚性体素部件同步对照](../../docs/images/v5/walk.mp4) · [完整数据、验证与重建](../v5/README.md)

[V4.4](stabilize.py) 以 V4.3 每帧采样的数据为输入，先按部件对齐，再同时考虑整个循环里同一格的占用、部件和材质。切换状态要付出额外代价，能减少一闪而过的体素。头部和背包采用较高的切换代价，四肢较低。第 24 帧回到第 1 帧也计入计算。鞋底接地层直接保留 V4.3 的数据。

[V4.5](cadence.py) 从 V4.4 第 1 帧开始，每隔 3 帧或 2 帧取一个姿势。三个版本都在一秒内走两步，每秒 24 个姿势的版本直接复用 V4.4。

## V4.3 逐帧体素化

[体素行走视频](../../docs/images/v4/voxels/walk.mp4) · [网格与体素同步对照](../../docs/images/v4/voxels/compare.mp4) · [Blender 动画](../../assets/v4/V4.3-walk.blend) · [体素数据](../../assets/v4/walk.npz)

![逐帧体素化后的行走](../../docs/images/v4/voxels/walk.gif)

打开 V4.3，按空格播放第 1 至 24 帧。每帧单独保存 22 个部件的显示网格，通过可见性关键帧切换。要修改步态，先编辑 V4.2 的原地动作，再重新采样。显示网格与外部体素数据不会自动同步。

[转换脚本](voxels.py)逐帧读取骨骼变形后的网格，沿用 V2 的实心填充、连通性检查和内部面剔除。站立时 180 厘米对应 152 格，全程共用固定网格。每帧保留 78,454 至 78,632 个体素，屈膝和起身使高度在 149 至 151 格间变化。射线擦过薄壳导致交点为奇数时，脚本略微偏移射线重试。头灯的发光面薄于一格，脚本将它投影到灯壳前表面。各帧独立采样，细带、手指和轮廓边缘会跳动。

数据文件将 24 帧依序拼接。第 i 帧从 1 开始计数，用 `offsets[i-1]:offsets[i]` 同时切取整数坐标 `xyz`、部件编号 `part` 和材质编号 `material`。部件表 `parts`、材质表 `materials` 和线性颜色表 `palette` 全程共用，`cell_cm` 表示格边长的厘米数，`fps` 表示帧率。

在仓库根目录重建，结果写入 `build/v4/voxels/`。第一条命令含采样、组装、重新打开场景和逐面验证。已有采样结果时，追加 `-- --assemble` 可跳过采样。

~~~powershell
$blender = 'D:\App\Develop\Blender\blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python src/v4/voxels.py
& $blender --background --factory-startup --python-exit-code 1 --python src/v4/render.py -- --voxels
& 'D:\App\Develop\miniconda\Scripts\conda.exe' run -n utils python src/v4/encode.py --directory build/v4/voxels/preview
~~~

## V4.1 和 V4.2 网格动画

[双视角视频](../../docs/images/v4/walk.mp4) · [V4.1 骨骼和蒙皮](../../assets/v4/V4.1-rig.blend) · [V4.2 行走动画](../../assets/v4/V4.2-walk.blend)

![V4.2 正斜面和侧面行走循环](../../docs/images/v4/walk.gif)

## 查看动作

用 Blender 打开 V4.2，鼠标移到三维视口，按空格播放。左脚跟在第 1 帧着地，右脚跟在第 13 帧着地。按左右方向键可以逐帧检查。播放范围是第 1 到第 24 帧，每秒 24 帧。第 25 帧是下一周期的起点，循环时不重复播放。

场景使用厘米，人物朝 Y 轴负方向行走。在大纲视图选择骨架 `V4 | Worker`，将时间轴区域切换为 **摄影表 → 动作编辑器**，即可选择以下动作。选择骨架后可在姿态模式下编辑骨骼。若要透过衣服看骨架，可在骨架对象的视口显示设置中启用“在前面”。

| Blender 动作 | 用法 |
| --- | --- |
| `Walk \| In place` | 默认原地循环，便于固定视角检查姿态。视频中的地面刻度只用于展示相对运动。 |
| `Walk \| Forward 126 cm` | 每周期向前移动 126 厘米，左右各迈一步。把时间轴结束帧延长至 72 即可在三维视口中观察连续三个周期。固定相机不会自动跟随。 |

## 骨骼与蒙皮

V4.1 在 [V2-ultra 源模型](../../assets/v2/ultra/V2-ultra.blend)上建立 21 根骨骼，保留静止姿势。蒙皮通过顶点权重控制多根骨骼对同一片网格的影响。裤裆、膝部、袖子和靴口等 100 个网格对象使用蒙皮，另外 975 个对象直接跟随骨骼。护膝在大腿和小腿的旋转之间取中间姿态，背包有单独的骨骼。

V4.2 用反向运动学从脚踝目标位置和腿长求出膝盖的位置。脚掌滚动时根据鞋底凸块的实际最低点调整高度。骨盆随支撑脚左右移重，胸腔反向转动，手腕和背包略微滞后。脚本将解算结果写为可编辑的逐帧骨骼关键帧，没有实时脚部控制器。衣物褶皱随蒙皮变化，手指保留原来的握姿。

## 重建和验证

在仓库根目录执行。使用独立的 Blender 5.3.1 后台进程。构建脚本写入 `build/v4/`，不会修改原始场景或覆盖 `assets/v4/` 里的模型。

~~~powershell
$blender = 'D:\App\Develop\Blender\blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python src/v4/build.py
& $blender --background --factory-startup --python-exit-code 1 --python src/v4/check_contacts.py
& $blender --background --factory-startup --python-exit-code 1 --python src/v4/check_mesh.py -- build/v4/V4.2-walk.blend --all-self
~~~

[骨架和蒙皮](rig.py)与[步态参数](motion.py)由[构建脚本](build.py)调用。构建后会重新打开场景，检查绑定、权重、脚踝轨迹和循环衔接。[鞋底检查](check_contacts.py)在前进动作中测量接地误差和滑动。[网格检查](check_mesh.py)逐帧检查脱落零件、网格自交、开口、退化面、手套与下半身的穿插以及左右靴相碰。相邻装备之间允许保留原模型的装配重叠。

[渲染脚本](render.py)在 `build/v4/frames/` 生成两组各 24 帧的图片。[编码脚本](encode.py)使用 utils 环境中的 Pillow 和 Blender 的视频序列编辑器，生成循环动图和重复六次的 MP4 视频。

~~~powershell
& $blender --background --factory-startup --python-exit-code 1 --python src/v4/render.py
& 'D:\App\Develop\miniconda\Scripts\conda.exe' run -n utils python src/v4/encode.py
~~~
