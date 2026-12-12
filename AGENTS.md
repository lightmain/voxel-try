# VoxelTry 协作说明

## 项目状态

先读 [README](README.md) 和 [V2 计划](src/v2/README.md)。用户的目标是把多视角参考图中的人物做成严格体素模型。参考图由图像模型生成，视角间有差异，优先协调形体和比例。

- V1 用简单几何体直接填充体素。当前对照场景是 [worker_v3.blend](assets/v1/worker_v3.blend)，使用 EEVEE。文件后缀 v2、v3 都指 V1 内部修订。
- V2 探索传统人物建模后体素化，尚未实现。重点是站姿、衣物褶皱、装备分层和人体轮廓。连续曲面可以自由建模，最终体素须等边、轴对齐、中心落在统一整数网格上，每个坐标只能有一个体素。
- 保留可编辑源模型与完整体素数据。显示网格可以剔除部件内部面，保留不同部件之间的接触面。隐藏点集、外部体素文件和显示网格不会自动同步。

## 文件管理

- 原图在 [assets/reference/picture.webp](assets/reference/picture.webp)。把 V1 作为对照，V2 的代码和成果使用各自的 v2 子目录。未经要求不要覆盖手工修改的场景。
- 用脚本自身的路径定位项目。构建结果写入 build/，不要把 Blender 备份、缓存或临时渲染加入 Git。
- 执行建模脚本会重置或重新打开场景。用独立的 Blender 后台进程运行，避免丢失交互窗口中未保存的工作。

## 执行环境

Blender 脚本使用 Blender 自带的 Python 和 NumPy，已验证版本为 5.3.1。重建命令见根目录 README。普通 Python 脚本默认使用 Miniconda 的 utils 环境。处理 GRIB 文件时使用 grib 环境。统一使用 conda run，不使用 conda activate。

~~~powershell
& "D:\App\Develop\miniconda\Scripts\conda.exe" run -n utils python "脚本路径.py"
& "D:\App\Develop\Blender\blender.exe" --background --factory-startup --python-exit-code 1 --python src/v1/optimize_voxels.py
~~~

缺少环境或依赖时不要自行安装。向用户说明缺少的内容并提供安装命令。

## 验证

- 修改 V1 后按 README 重建受影响的步骤。材质版基准为 88,166 个体素、17 个部件、152 格高，分部件剔除后为 46,198 个四边面。这些数值不限定 V2。
- 修改体素化逻辑后，检查整数坐标、唯一性、部件归属、材质索引和连通性。检查重新打开的场景，并把四视图与原图对照。区分几何数量变化和实测渲染性能。
- 移动文件后核对文档链接和脚本输入输出。变更生成流程时同步更新 README。

## 技术表述

使用中文和已有术语，同一概念保持同一称呼。首次用到生僻术语、缩写或必要的代码标识符时就地解释。少用自造词、对比套话和重复的防御性表述，写清楚每个步骤的主体和对象。
