# V5.4 · 每 0.5 米 64、32 和 16 个体素的骑行对照

32 档后续的手工修饰版见 [V5.5 主力模型](../v55/README.md)。本页保留三档直接体素化的结果，其他分支见[版本表](../VERSIONS.md)。

[三档同步骑行视频](../../../../docs/images/v5/motorbike-ultra/v54/compare-64.mp4) · [64 档高清图](../../../../docs/images/v5/motorbike-ultra/v54/ride-64.png) · [32 和 16 档视频](../../../../docs/images/v5/motorbike-ultra/v54/compare.mp4) · [32 和 16 档图片](../../../../docs/images/v5/motorbike-ultra/v54/compare.png) · [原版骑行场景](../README.md#分部件材质版)

![从左到右每格 64、32、16 等分](../../../../docs/images/v5/motorbike-ultra/v54/compare-64.png)

| 每个游戏格的边长 | 体素边长 | Blender 动画 | 完整体素与逐帧动作 | 四视图 |
| --- | ---: | --- | --- | --- |
| 64 个体素 | 0.78125 cm | [V5.4-motorbike-ultra-64](../../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-64.blend) | [64 档数据](../../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-64.npz) | [64 档四视图](../../../../docs/images/v5/motorbike-ultra/v54/views-64.png) |
| 32 个体素 | 1.5625 cm | [V5.4-motorbike-ultra-32](../../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-32.blend) | [32 档数据](../../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-32.npz) | [32 档四视图](../../../../docs/images/v5/motorbike-ultra/v54/views-32.png) |
| 16 个体素 | 3.125 cm | [V5.4-motorbike-ultra-16](../../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-16.blend) | [16 档数据](../../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-16.npz) | [16 档四视图](../../../../docs/images/v5/motorbike-ultra/v54/views-16.png) |

打开场景后按空格播放。第 35 和 107 帧适合看车把向两侧转到 16° 时的手臂，第 41 和 113 帧的车身侧倾达到 14°。按 F12 查看材质和灯光。三个场景均保留原地骑行的 6 秒循环，每秒 24 帧，前后轮各转两圈。

## 贪心网格合并版

[合并后三档对照](../../../../docs/images/v5/motorbike-ultra/v54/greedy/compare-64.png) · [合并与检查脚本](greedy.py) · [尾箱网格对照脚本](preview_edges.py)

以下数据来自重新打开的合并版场景。每个矩形计两个三角面。人物和摩托车两列均为合并后的三角面数。

| Blender 动画 | 原合计 | 人物 | 摩托车 | 新合计 | 降幅 | 四视图 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [64 档](../../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-64-greedy.blend) | 742,612 | 71,630 | 126,980 | 198,610 | 73.26% | [查看](../../../../docs/images/v5/motorbike-ultra/v54/greedy/views-64.png) |
| [32 档](../../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-32-greedy.blend) | 175,368 | 19,736 | 40,138 | 59,874 | 65.86% | [查看](../../../../docs/images/v5/motorbike-ultra/v54/greedy/views-32.png) |
| [16 档](../../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-16-greedy.blend) | 41,064 | 5,492 | 12,922 | 18,414 | 55.16% | [查看](../../../../docs/images/v5/motorbike-ultra/v54/greedy/views-16.png) |

![64 档尾箱，左侧合并前，右侧合并后](../../../../docs/images/v5/motorbike-ultra/v54/greedy/topology.png)

图中用深色线标出真实四边面边界。64 档两个尾箱共从 18,304 个四边面减到 1,502 个。正式场景保留原材质。每个分段分别沿六个方向提取表面，同一平面中相同材质的方格先横向连成一行，再向下扩展成矩形。分段之间的接触面保留。每个原始方格在场景内置的贴图中占一个像素，四个通道分别记录四侧是否有相邻体素，让高光仍能沿凸边出现。

合并只改变显示网格。完整体素和动作继续使用本页上方同档的原始数组文件。脚本重新打开场景，逐个矩形还原单位面，按位置、朝向和材质核对覆盖范围及四侧边缘信息，并对照原始数组检查 144 帧动作及循环。矩形长边可能与多个短边相接，导出到其他引擎时应检查接缝和材质。面数降幅不代表实测帧率增幅。

### 内部面的检查范围

同一运动分段内，两个相邻实体体素互相贴合的面已经剔除。各分段可以相对运动，所以分段间的接触面仍保留。

另有一些空格被实体包围，沿上下、左右、前后六个方向都找不到通向外界的路径。早期检查把候选范围初始化成了实体本身，漏掉了这些空格。[修正后的检查](checks.py)会从外界逐步排除所有可以到达的空格。下表按运动分段分别统计，面数按合并前的体素正方形面计算。检查把透明材质也视为实体，所以这些面不能一概判定为不可见。模型保留了这些面。

| 档位 | 封闭的空气格 | 朝向这些空气格的正方形面 |
| --- | ---: | ---: |
| 64 | 431 | 1,250 |
| 32 | 64 | 276 |
| 16 | 11 | 56 |

## 原版尺寸和数量

游戏格边长固定为 50 cm。把每条边分成 64、32 或 16 份，就得到三种体素边长。三档保持源模型和骨骼的物理尺寸。方块必须完整地落在网格中，表面的实际位置会受取整影响。例如 180 cm 相当于 230.4、115.2 或 57.6 个体素边长，站姿分别占 230、115 和 58 层。

| 测量项 | 64 档 | 32 档 | 16 档 |
| --- | ---: | ---: | ---: |
| 站姿高度 | 179.6875 cm | 179.6875 cm | 181.25 cm |
| 车辆静止时的宽、长、高（体素数） | 113 × 269 × 175 | 57 × 135 × 87 | 29 × 67 × 44 |
| 车辆静止时的宽、长、高（cm） | 88.28125 × 210.15625 × 136.71875 | 89.0625 × 210.9375 × 135.9375 | 90.625 × 209.375 × 137.5 |
| 车辆体素 | 836,704 | 106,361 | 13,561 |
| 人物主体体素 | 273,242 | 34,219 | 4,277 |
| 额外的关节内衬体素 | 17,957 | 2,248 | 277 |
| 人车体素记录合计 | 1,127,903 | 142,828 | 18,115 |
| 保留的正方形面 | 371,306 | 87,684 | 20,532 |
| 使用的材质条目 | 134 | 131 | 118 |

64 档能分辨前轮胎纹、手套指节、尾箱提把和侧箱上的斜纹。32 档保留了主要轮廓，侧箱斜纹和油箱标记开始合并。16 档仍能看清主要部件和动作，部分指尖、提把、灯条和扣件会合并或消失。手套与握把、腿部与座垫之间仍允许小范围重叠。

64 档的体素记录数是 32 档的 7.90 倍。剔除分段内部相邻体素之间的面后，保留的正方形面数是 32 档的 4.23 倍。实际游戏帧率还取决于渲染方式和硬件，这里没有测量游戏帧率。

## 模型与动画

- [车辆采样](bike_sampling.py) 直接读取[原摩托车网格](../../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-source.blend)。每个目标体素内均匀检查 3 × 3 × 3 个点。普通部件通常至少覆盖其中 12 个点才保留这个体素，线缆、灯具、握把等薄件使用较低门槛。按覆盖点数和外露程度选材质，恢复被采样间隔切断的细杆时只使用原网格实际覆盖的位置。
- [人物采样](rider_sampling.py) 直接读取[原人物网格](../../../../assets/v2/ultra/V2-ultra.blend)，根据格心是否位于实体内填充体素。对面罩、反光带和灯具，在相同部件的外表面补回薄件的材质。按原骨骼的实际位置划分肢体，重新生成关节内衬，减少弯曲时的缝隙。
- [场景生成](resample.py) 复用 [V5.1 分部件材质版](../../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride-materials.blend) 的骨骼、骑姿、材质、相机和灯光。车辆 10 个分段和骑手 18 个分段分别使用新生成的体素。根据各档的胎块最低角点，逐帧重新计算车架高度、俯仰角和轮轴位置。各段可自由旋转，运动中不强制每个体素回到世界坐标的整数位置。
- [检查脚本](checks.py) 检查静止坐标、部件连通性、材质编号及所有外露面。保存后重新打开场景，验证 144 帧和第 145 帧的循环衔接，对照原版每段相对车架的动作，并检查车轮接地和手掌与握把的接触。

## 在游戏里读取

压缩数组文件 `.npz` 中的 `tile_cm` 是游戏格边长，`cell_cm` 是体素边长，`voxels_per_tile` 是两者的比值。在 Blender 中，场景沿用原骨骼坐标单位，每个网格对象的缩放已包含上述尺寸换算。导出的数组已统一为新版体素单位，无须再乘 Blender 对象缩放。

每行 `xyz` 是一个静止体素中心的整数坐标。`part`、`bone`、`material` 分别指向 `parts`、`bones`、`materials` 三张名称表。`palette` 按材质编号保存底色和透明度，完整材质效果在 Blender 场景内。人物与车辆各自使用独立的静止坐标，每个分段内坐标唯一。`cap` 为真的体素属于关节内衬，允许与其他分段重叠。

例如读取第 35 帧的第 i 个体素，先用 `bone[i]` 找到分段，再用 `matrices[34, bone[i]]` 将体素中心从静止位置变换到骑行位置。以下代码返回以地面为零高度、长度单位为米的坐标。若要还原方块的朝向，还要使用该矩阵左上角的 3 × 3 旋转矩阵。

~~~python
import numpy as np

with np.load("V5.4-motorbike-ultra-64.npz") as data:
    i = 0
    matrix = data["matrices"][34, data["bone"][i]]
    point = matrix[:3, :3] @ data["xyz"][i] + matrix[:3, 3]
    meters = (point + [0, 0, 0.5]) * data["cell_cm"] / 100
~~~

静止时最底层体素的中心高度为 0，地面高度为 −0.5，所以换算时先加半格高度。`joints` 记录各帧的关节位置，`fps` 记录帧率。手工改动 Blender 动画后，数组不会自动更新。

## 重建

在仓库根目录用 Blender 5.3.1 独立后台进程运行。先在 PowerShell 中设置以下两个变量。

~~~powershell
$blender = (Get-Command blender.exe).Source
$base = @('--background', '--factory-startup', '--python-exit-code', '1', '--python')
~~~

生成合并版时直接读取仓库内三档原版场景和数组。以下命令将合并版和预览写入 `build/v5/motorbike-ultra/v54/greedy/`。在第一条命令后添加 `-- --levels 64` 可以只生成 64 档，添加 `-- --check-only` 可以单独复查构建目录中的三档文件。

~~~powershell
& $blender @base src/v5/motorbike-ultra/v54/greedy.py
& $blender @base src/v5/motorbike-ultra/v54/preview.py -- --greedy --stills --with-64 --height 1040 --samples 32
& $blender @base src/v5/motorbike-ultra/v54/preview_edges.py
~~~

从源模型重新生成原版时使用以下命令。原版脚本读取上述两个源网格、原材质版场景及同名数组，并从 [V5.1 人物数据](../../../../assets/v5/V5.1-parts.npz) 取部件、骨骼和原色名称。输出只写入 `build/v5/motorbike-ultra/v54/`。

~~~powershell
& $blender @base src/v5/motorbike-ultra/v54/resample.py -- --levels 64 32 16
& $blender @base src/v5/motorbike-ultra/v54/preview.py -- --stills --with-64 --height 1040 --samples 32
& $blender @base src/v5/motorbike-ultra/v54/preview.py -- --video --with-64 --height 900 --samples 12
~~~

单独生成 64 档时，将第一条命令的参数改为 `-- --levels 64`。使用 `-- --check-only --levels 64 32 16` 可以重新检查构建目录中的三个版本。省略 `--levels` 时默认生成 32 和 16 档。

[预览脚本](preview.py) 逐档渲染，再同步并排合成，避免车辆互相投影。省略 `--with-64` 时只对比 32 和 16 档。若构建目录中已有相同渲染设置的 32 和 16 档图片，可在 `--with-64` 后加 `--reuse-lower` 复用。脚本会检查图片数量、尺寸和修改时间。视频中间帧留在构建目录中。
