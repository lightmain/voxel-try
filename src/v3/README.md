# V3 ｜ 高斯泼溅能保留多少人物细节？

本轮只用一张四视图。混元多视图模型用正、侧、背三图生成网格，再分别优化三维高斯和体素。两组实验都输出 152 格高的实心体素。[报告 002](../../docs/reports/002-四视图重建（高斯泼溅与可微体素）.md) 汇总五条路线及本轮两条路线的结果。

## 查看成果

[并排对比](../../assets/v3/compare.blend)从左到右依次为初始体素、高斯版、可微体素版。每版分成九个部件，使用顶点面角颜色。完整数据独立保存，修改场景不会同步更新数据。

| 内容 | Blender | 数据 |
| --- | --- | --- |
| 初始曲面 | [源网格](../../assets/v3/source.blend) | [混元原始输出](../../assets/v3/source.glb) · [归一化网格及初始坐标](../../assets/v3/source.npz) |
| 初始体素 | [场景](../../assets/v3/seed.blend) | [体素](../../assets/v3/seed.npz) |
| 高斯泼溅 | [场景](../../assets/v3/splat.blend) | [体素](../../assets/v3/splat.npz) · [高斯参数](../../assets/v3/gaussians.npz) |
| 可微体素 | [场景](../../assets/v3/voxels.blend) | [体素](../../assets/v3/voxels.npz) · [占用概率](../../assets/v3/probability.npz) |

## 复现报告 002

从项目根目录执行，使用已有的 voxel3d 环境和 [V2 的混元权重](../v2/AI.md)。已有归一化网格时，可以在第一条命令后执行 `Copy-Item assets/v3/source.npz build/v3/seed.npz`，跳过混元推理与 seed.py。

~~~powershell
$conda = 'D:\App\Develop\miniconda\Scripts\conda.exe'
$blender = 'D:\App\Develop\Blender\blender.exe'
& $conda run -n voxel3d python src/v3/prepare.py
& $conda run -n voxel3d python src/v2/infer.py mv --input build/v3/views --steps 40 --resolution 256 --output build/v3/seed.glb
& $blender --background --factory-startup --python-exit-code 1 --python src/v3/seed.py
& $conda run -n voxel3d python src/v3/experiment.py
& $conda run -n voxel3d python src/v3/finish.py
& $conda run -n voxel3d python src/v3/render_splats.py
& $conda run -n voxel3d python src/v3/experiment.py --holdout
& $conda run -n voxel3d python src/v3/finish.py --holdout
& $conda run -n voxel3d python src/v3/errors.py
& $blender --background --factory-startup --python-exit-code 1 --python src/v3/export.py
~~~

四图结果在 `build/v3/fit/`，留出实验在 `build/v3/holdout/`，误差图为 `build/v3/errors.png`。[评分汇总](../../assets/v3/metrics.json)中的 scores 为统一上色后结果，后缀为 _metrics 的各项为上色前结果。每组依次为正面、侧面、背面、斜上方，每对数字为轮廓重合度和颜色误差。留出实验只看第四对数字。

高斯路线用 PyTorch 实现球形高斯的投影与透明度合成，固定点数。根据邻近高斯的半径与不透明度加权位移，反向采样初始有符号距离场，用距离正负判断内外。可微体素路线在初始体素及外侧 3.5 格范围内优化。两者都保留最大面连通区域并填封闭空腔。下文的二维高斯和 GaussianObject 是备选方案。

## 四张图能看见多少？

![从左至右各两个人物，分别表示原四视图、四个斜向视角、二十四个环绕视角的表面可见次数](../../docs/images/v3/coverage.png)

每组显示同一个人的正斜面和背斜面。**红色**从未看到，**黄色**只看到一次，**青色**至少看到两次。

| 相机组 | 红色 | 黄色 | 青色 |
| --- | ---: | ---: | ---: |
| 左 · V2 原四视图 | 38.3% | 51.3% | 10.3% |
| 中 · 四个斜向视角，两个俯视、两个仰视 | 17.8% | 58.5% | 23.7% |
| 右 · 24 个方向，包含前两组 | 4.8% | 3.7% | 91.5% |

用 [V2 细化版体素数据](../../assets/v2/refined/worker.npz)做遮挡测试。脚本从网格外侧遍历相通的空气，找到 31,602 个接触外界的单位面。从每个面中心向相机方向发射射线，只有面朝相机且无遮挡才计一次。排除封闭空腔与部件间接触面。

斜向拍摄增加了头盔侧面和背包的可见范围。即便有 24 个方向，腋下、背带夹缝和腿间仍有盲区。正交相机沿坐标轴观察时，很多立方体侧面只有一条边可见。**表格只衡量这份体素数据的可见性**，原图相机未知，曲面重建精度需要另测。

## 选哪种高斯泼溅？

| 方法 | 在项目里的用途 | 主要限制 |
| --- | --- | --- |
| [3DGS · 三维高斯泼溅](https://repo-sam.inria.fr/fungraph/3d-gaussian-splatting/) | 用带有颜色、透明度和方向的椭球表现人物，合成新视角 | 椭球中心与不透明度没有直接给出实心物体的内外边界 |
| [2DGS · 二维高斯泼溅](https://surfsplatting.github.io/) | 在三维空间用有方向的薄圆盘贴合表面，利用深度与法线约束提取网格 | 需要足够一致的多视图，薄绑带和遮挡处可能断裂 |
| [GaussianObject](https://gaussianobject.github.io/) | 专门针对四视图，先用轮廓限制物体范围，再用生成模型修补缺失信息 | 补出的背包、手指和工具需要与参考图逐项核对，仍需提取表面 |

[原始参考图](../../assets/reference/picture.webp)的视角、装备和比例存在差异。没有准确相机参数时，先分离人物轮廓，对齐脚底、肩膀、头顶，检查左右工具和背包的位置。保留原图各视角各自的约束，标明哪些区域靠模型补全。

## 备选实验设计（二维高斯，尚未执行）

1. **先测已知几何。** 从 [V2 曲面模型](../../assets/v2/refined/source.blend)渲染 24 张带相机参数的透视图，另留 6 个中间角度做盲测。分别训练四视图和 24 视图版本。原正交图只用于上面的覆盖测试。[2DGS 的数据读取代码](https://github.com/hbb1/2d-gaussian-splatting/blob/main/scene/dataset_readers.py)支持 Blender 合成相机数据。
2. **分开测量误差。** 一路直接融合 Blender 输出的真实深度，另一路只给 2DGS 彩色图和相机参数，再融合重建深度。两路用同一套网格提取和体素化程序，区分深度估计误差与离散化误差。
3. **提取实心几何。** 用[官方实现的截断有符号距离场融合](https://github.com/hbb1/2d-gaussian-splatting#mesh-extraction)合并多张深度图。距离场记录网格点离表面有多远、位于哪一侧。提取零距离曲面，检查孔洞和漂浮碎片，再复用 [V2 三方向扫描](../v2/paint_ai.py)生成唯一整数坐标。沿用采样逻辑，另做位置对齐，避免直接套用旧模型的配色分区。
4. **单独处理颜色与部件。** 用无遮挡视角的颜色中位数减弱高光，映射到项目调色板。单独标注发光件、护目镜和装备归属。保存高斯数据、可编辑网格、完整体素数据、Blender 场景与四视图。
5. **决定是否进入原图实验。** 对齐 V2 网格，比较占用体素的交并比（两者共有的格数除以合计覆盖的格数）、表面距离、盲测轮廓和峰值显存。重点检查手臂与躯干是否粘连、两腿间是否出现横条、护肩和背包是否断裂。用同一组输入与混元多视图做对照。若几何收益有限，保留 V2 几何，单独评估高斯重建对配色的帮助。

## 本机与覆盖测试复现

RTX 5060 有 8 GB 显存。[原版 3DGS](https://github.com/graphdeco-inria/gaussian-splatting#faq)列出的 24 GB 对应论文质量训练，显存随高斯数量增长。2DGS 在本机的显存尚待实测。建议从 512 像素方图、小批量和受限的高斯数量起步，记录显存峰值再扩大规模。

下面的覆盖测试仅依赖 Blender 内置 Python 与 NumPy，不安装训练依赖。输出为 build/v3/coverage.png 和 build/v3/coverage.json。

~~~powershell
& 'D:\App\Develop\Blender\blender.exe' --background --factory-startup --python-exit-code 1 --python src/v3/coverage.py
~~~
