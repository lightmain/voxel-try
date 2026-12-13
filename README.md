# VoxelTry

用同一张[人物参考图](assets/reference/picture.webp)探索两种建模方法。目标是保留服装、装备和自然姿态，同时让最终人物严格落在统一的立方体网格上。

**查看现有成果**　用 Blender 打开 [V1 优化场景](assets/v1/worker_v3.blend)。场景已包含材质、灯光、相机和完整体素数据，无需先运行脚本。下图是剔除内部面之前的 Cycles 渲染，另有[头部特写](docs/images/v1/detail.png)。

![V1 人物正面、侧面、背面和斜上方视图](docs/images/v1/views_v2.png)

## 两条建模路线

| 阶段 | 方法 | 进展 |
| --- | --- | --- |
| V1 | 用 Python 直接在整数坐标上填充体素，按部件生成网格 | 已完成建模、材质和内部面剔除 |
| [V2](src/v2/README.md) | 先制作传统三维人物模型，再将曲面和材质转换成体素 | 计划探索，尚未实现 |

文件名中的小写后缀是 V1 的历史修订号。比如 `worker_v2.blend` 和 `worker_v3.blend` 都属于 V1。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| [assets/reference/](assets/reference/) | 原始参考图和起始场景 1.blend |
| [assets/v1/](assets/v1/) | 保留的 Blender 场景和体素数据 |
| [docs/images/v1/](docs/images/v1/) | 初版预览、材质版四视图和特写 |
| [src/v1/](src/v1/) | 直接生成体素与剔除内部面的脚本 |
| [src/v2/](src/v2/) | 传统人物建模与体素化的实验计划 |
| build/ | 本地重建结果，Git 忽略此目录 |

## V2-ultra 网格模型

仅以[人物参考图](assets/reference/picture.webp)为造型依据，分头部、躯干与装备、双臂、下半身四部分重新建模。另用 V2 的实心采样方法生成了 152 格高的[体素场景](assets/v2/ultra/worker.blend)，配有[完整体素数据](assets/v2/ultra/worker.npz)和[体素四视图](docs/images/v2/ultra/worker.png)。

[打开 Blender 场景](assets/v2/ultra/V2-ultra.blend) · [下载 GLB 模型](assets/v2/ultra/V2-ultra.glb) · [上半身特写](docs/images/v2/ultra/portrait.png) · [编辑和重建说明](src/v2/ultra/README.md)

![V2-ultra 网格模型四视图](docs/images/v2/ultra/views.png)

## V1 的数据与几何

[初版](assets/v1/worker.blend)高 150 格。[材质版](assets/v1/worker_v2.blend)调整了头盔和装备，高 152 格，包含 88,166 个体素、17 个部件。体素中心位于整数坐标，边长为 1，Z 轴向上。每个坐标只属于一个部件。

[体素数据](assets/v1/worker_v2.npz)采用 NumPy 的压缩数组格式。每一行的坐标 xyz 对应一个颜色编号 color、一个部件编号 part 和一个材质类别 finish。前两个编号分别索引调色板 palette 和部件名称表 parts。早期的 worker.npz 不含 finish。

优化脚本对每个体素检查六个相邻位置。相邻位置属于同一部件时，省略接触面。不同部件之间保留接触面，便于拆开查看。四边面从 528,996 个减少到 46,198 个。优化场景还在隐藏集合 Voxel source | hidden 中用一个顶点记录一个体素。直接编辑表面网格不会同步修改隐藏数据或外部文件。

## 在本地重建

在仓库根目录运行以下 PowerShell 命令。已验证 Blender 5.3.1，脚本使用 Blender 内置的 Python、NumPy 和 Blender 接口。其他机器请替换可执行文件路径。

### 从保存的 EEVEE 场景重建优化版

~~~powershell
$blender = 'D:\App\Develop\Blender\blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python src/v1/optimize_voxels.py
~~~

默认读取 assets/v1/ 下配套的 worker_v2.blend 和 worker_v2.npz，写入 build/v1/worker_v3.blend。脚本重新打开结果，核对体素数据、保留面的顶点顺序、纹理坐标和材质分配。

### 从建模脚本重新生成

~~~powershell
$blender = 'D:\App\Develop\Blender\blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python src/v1/voxel_v2.py
& $blender --background --factory-startup --python-exit-code 1 --python src/v1/optimize_voxels.py -- --generated
~~~

第一步生成材质版场景、体素数据和预览图。第二步从 build/v1/ 读取刚生成的文件，写入同目录的 worker_v3_generated.blend。这条路径沿用生成脚本中的 Cycles 设置。若要复现更早的初版，单独运行 [voxel.py](src/v1/voxel.py) 即可。

重复运行会更新 build/v1/ 下的同名结果。请将需要长期保留的手动修改另存到构建目录之外。
