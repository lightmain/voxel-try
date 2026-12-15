# 本地 AI 几何生成

从仓库根目录用 PowerShell 7 运行。代码、模型权重、输入样例和输出都在 build/v2/ai，Git 忽略此目录。所有命令使用独立的 voxel3d 环境。

~~~powershell
$conda = 'D:\App\Develop\miniconda\Scripts\conda.exe'
& $conda run -n voxel3d --no-capture-output python src/v2/infer.py mini --input build/v2/ai/worker-views
& $conda run -n voxel3d --no-capture-output python src/v2/infer.py mv --input build/v2/ai/worker-views
& $conda run -n voxel3d --no-capture-output python src/v2/infer.py base --input build/v2/ai/worker-views
& $conda run -n voxel3d --no-capture-output python src/v2/infer.py parts --input build/v2/ai/worker-views
~~~

输入目录放透明背景的 front.png。多视图另需 left.png、back.png。worker-views 是 V2 细化版源模型的三张透明背景渲染图，分别取自 build/v2/source_0.png 至 source_2.png。省略输入目录时使用腾讯仓库随附的样例。启动器禁止 Hugging Face 联网加载权重。

结果在 build/v2/ai/results 下，按模型简称保存为 GLB 文件，即二进制 glTF 三维场景。重复运行会覆盖同名文件，可用 `--output` 指定另一个 .glb 路径。混元默认 25 步、提取曲面时的网格分辨率为 192，用 `--steps` 和 `--resolution` 调整。混元按图像编码器、去噪模型、解码器的顺序使用显卡，其余阶段的权重放在系统内存。PartCrafter 默认运行 50 步，生成两个部件，每个部件使用 1,024 个特征向量，可用 `--parts` 和 `--tokens` 调整。

导出的几何还需检查朝向、封闭性、尺寸、部件和材质。现有 build.py 读取带部件属性的 Blender 场景，不能直接读取这些 GLB 文件。

## 本机验证

在 RTX 5060 8 GB 上，以细化版渲染图为输入。多视图使用三张，其他模型只看正面。表中显存是 PyTorch 记录的峰值分配量，不含桌面程序及驱动。四份 GLB 均在 Blender 中重新导入并渲染，预览图在 build/v2/ai/results/preview.png，顺序与表格一致。

| 模型 | 运行参数 | 三角面 | 峰值显存（MiB） |
| --- | --- | ---: | ---: |
| 混元 Mini | mini | 97,476 | 2,276 |
| 混元多视图 | mv | 102,702 | 2,787 |
| 混元标准版 | base | 99,332 | 2,540 |
| PartCrafter | parts | 43,866 | 4,925 |

PartCrafter 使用自动混合精度和方形留白，防止图像编码器裁掉人物头脚。当前分件结果在大腿处有多余连接，适合验证推理流程。预览时单独调整了 PartCrafter 的相机方向，导出文件保留各模型原始坐标系。

## 重建环境

以下命令供新机器参考，需要先有支持 CUDA 的 imagegen 环境。本机复用其中的 Python 3.12、PyTorch 2.14.1+cu130 和 torchvision 0.29.1+cu130。

~~~powershell
$conda = 'D:\App\Develop\miniconda\Scripts\conda.exe'
& $conda create -n voxel3d --clone imagegen --copy --offline -y
& $conda run -n voxel3d python -m pip install --index-url https://pypi.org/simple -r src/v2/requirements-ai.txt
& $conda run -n voxel3d python -m pip check
git clone --depth 1 https://github.com/Tencent-Hunyuan/Hunyuan3D-2.git build/v2/ai/Hunyuan3D-2
git clone --depth 1 https://github.com/wgsxm/PartCrafter.git build/v2/ai/PartCrafter
& ./src/v2/prepare_parts.ps1
& ./src/v2/download.ps1 -Models mini,mv,base,parts,background
~~~

测试使用混元源码 f8db6309 和 PartCrafter 源码 3d773bf0。prepare_parts.ps1 只修改构建目录的 PartCrafter 副本，将 torch_cluster 的导入移至使用它的点云编码函数。图像生成网格走解码路径，无需编译这个扩展。点云编码与训练不在此配置内。

下载脚本从 Hugging Face 查询修订号和文件长度，支持断点续传。加上 `-ModelScope` 可改从 ModelScope 读取混元标准版、RMBG-1.4 和 TRELLIS.2 的大文件，权重使用 Hugging Face 官方 SHA-256 校验值核对。混元只取半精度几何权重和配置。PartCrafter 使用物体版，透明背景输入无需额外抠图。

## TRELLIS.2

[官方实现](https://github.com/microsoft/TRELLIS.2) 在 Linux 上测试，要求至少 24 GB 显存。当前电脑的 RTX 5060 只有 8 GB，未在 voxel3d 中安装它的 CUDA 扩展。源码在 build/v2/ai/TRELLIS.2，模型目录为 build/v2/ai/TRELLIS.2-4B。使用 `& ./src/v2/download.ps1 -Models decoder,trellis` 下载公开权重。官方配置还需要单独取得 [DINOv3](https://huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m) 和 [RMBG-2.0](https://huggingface.co/briaai/RMBG-2.0) 的访问权限。

## 给这四个模型体素化和配色

使用 Blender 后台模式处理 build/v2/ai/results/ 中的 mini.blend、mv.blend、base.blend、parts.blend。若重新生成了 GLB，需要先在空场景导入对应文件，保持默认变换，另存为同名 Blender 文件。以下配色按本轮人物的朝向和比例手工划区。

~~~powershell
& 'D:\App\Develop\Blender\blender.exe' --background --factory-startup --python-exit-code 1 --python src/v2/paint_ai.py -- --views
~~~

[转换脚本](paint_ai.py)沿三个坐标轴扫描每个网格，至少两个方向判断为内部才保留该体素。交点数为奇数的射线不投票。脚本合并同一人物的网格，保留最大的连通区域，本轮没有丢弃孤立体素。PartCrafter 大腿之间的横条来自输入网格，转换时保留了这处连接。

脚本按头盔边缘、衣领、腰带、膝盖等位置校准颜色区域，使用[共用调色板](palette.py)。每人重分成头部、躯干、背包、左右臂、左右腿和左右靴共九个连通部件。各部件可单独隐藏。完整体素保存在 NPZ 中，表面只剔除同一部件内部的接触面。体素中心位于整数坐标，边长为 1。

输出目录为 build/v2/ai/painted/。compare.blend 为并排对比，单独的场景、完整体素数据和四视图分别以各自的模型简称命名。重复运行会覆盖这些输出。只调整配色时，可在 `--views` 后追加 `--repaint` 复用之前的坐标缓存。更改几何后必须重新扫描。

