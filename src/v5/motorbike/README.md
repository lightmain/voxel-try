# V5.1-motorbike 静态体素摩托车

依据[摩托车四视图参考图](../../../assets/reference/motorbike.jpeg)，完整沿用 **V5.1 技术路线（路线一）** 构建的静态越野/工业摩托模型：先程序化生成可编辑封闭连续网格（`V2-ultra` 阶段），再在统一整数网格上整体实心体素化并剔除部件内部面（`voxelize.py` 阶段），最后在体素空间按运动关节点切分为 9 个刚性段、补充内部关节内衬并绑定静态骨架（`parts.py` 阶段）。

> 所有构建产物写入 `build/v5/motorbike/`（被 Git 忽略），不改动或覆盖 `assets/` 中已有场景。如需长期保留手工修改，请另存到构建目录之外。

## 尺度与坐标系

与 V5.1 人物（身高 `180 cm`、高 `152` 格）保持完全一致的体素物理尺度与坐标系：

- 体素边长：`180 / 152 ≈ 1.1842 cm/格`（体素场景中 1 个 Blender 单位 = 1 格，`scale_length = 0.01 * 180 / 152`）。
- 方向约定：`-Y` 为车头朝向，`+Y` 为车尾，`+X` 为骑手左侧，`-X` 为骑手右侧，`+Z` 向上。
- 接地基准：源模型最低点位于 `z = 0.0 cm`；体素底层中心位于 `z = 0`（底面 `z = -0.5`）。
- 最终尺寸：源模型 `84.8 × 211.35 × 138.0 cm`；体素网格 `71 × 179 × 117` 格（约 `84.08 × 211.97 × 138.55 cm`），`xyz` 范围 `[-35, -88, 0]` 至 `[35, 90, 116]`。

## 参考图多视角差异协调

参考图由图像模型生成，正/背/侧三视图比例一致（宽高比 `0.623` / `0.621` / `1.516`），局部细节存在两处跨视角差异，已按三视图一致原则统一：

1. **尾箱数量**：正面、侧面与背面均为单只宽体黄色顶箱，45° 斜视图拆分为左右并排双箱。模型采用与三视图一致的**单只宽体黄色顶箱**。
2. **排气走向**：背面可见右侧（`-X`）单出八角形粗消声器，侧面与 45° 斜视图可见左侧（`+X`）车头下方弯曲的铜色排气管头段。模型统一为**二合一排气**：左右前头段在底护板下方汇入跨接集气管，沿右侧下方后延接至右侧上翘消声器。

## 三阶段构建流程与产物

| 阶段 | 脚本 | 产物（位于 `build/v5/motorbike/`） | 说明 |
| --- | --- | --- | --- |
| 1. 源模型 | [build.py](build.py) | `V5.1-motorbike-source.blend`、`check.json` | 20 个编号集合、987 个封闭流形网格（`0` 错误、单一接触连通块）、24 种材质，挂在主空物体 `V5.1-motorbike` 与 9 个局部枢轴空物体下 |
| 2. 整体体素化 | [voxelize.py](voxelize.py) | `V5.1-motorbike.blend`、`V5.1-motorbike.npz` | 复用 [src/v2/build.py](../../v2/build.py) 的垂直射线实心填充 `inside()` 与表面构建 `surface()`，按 `(层优先级, -包围盒体积, 名称)` 覆盖，清理孤立体素（`0` 格）与部件碎块（优先同骨骼归并，避免车架颈管串入转向段），再用 `thin_details()` 与 `stamp_graphics()` 补绘灯面、灯框、斑马纹、徽标与油箱字标 |
| 3. 刚性分段与绑定 | [parts.py](parts.py) | `V5.1-motorbike-parts.blend`、`V5.1-motorbike-parts.npz` | 按部件在体素空间拆为 9 个刚性段，在前后车轴、转向柱、后摇臂枢轴与边撑枢轴内部加入 `cap=True` 内衬体素（共 1,082 格，同段内原体素覆盖内衬），以 `parent_type='BONE'` 绑定至骨架 `V5.1 \| Motorbike`（静止第 1 帧，无动画） |
| 校验与预览 | [verify.py](verify.py)、[render.py](render.py)、[compare_ref.py](compare_ref.py) | `metrics.json`、`preview/*.png` | 独立校验体素坐标唯一性、6-连通性、接地与分段数组结构；输出四视图、后斜视图、局部特写及与原图的上下对照图 `preview/compare_ref.png` |

> 隐藏/外部体素数据 `.npz` 与 Blender 显示网格之间不会自动同步。

## 关键统计与骨骼分段

- **统一整数网格体素**：`242,513` 格、`22` 个部件（后减震与侧板按左右拆为 `L`/`R`）、`24` 种材质；原始六面共 `1,455,078` 个四边面，分部件剔除内部面（保留不同部件接触面）后为 `126,120` 个四边面，对外暴露面为 `103,462` 个四边面。
- **接地检查（`z = 0`）**：仅包含 `01 Front wheel`（`49` 格）、`02 Rear wheel`（`49` 格）与 `08 Kickstand`（`42` 格）。
- **刚性骨骼分段**（骨架 `V5.1 | Motorbike`，`root` 非变形根骨；各子骨局部 `+Y` 对齐主旋转轴）：

| 骨骼 | 父骨骼 | 归属体素 | 内部内衬 (`cap`) | 包含部件 |
| --- | --- | ---: | ---: | --- |
| `chassis` | `root` | 116,629 | 0 | 车架、发动机与散热、排气、后减震、油箱、座垫、侧板、车尾与灯具 |
| `steering` | `chassis` | 21,325 | 232 | 前叉与联板、前挡泥板、大灯与导流罩、风挡与仪表、车把与后视镜 |
| `front_wheel` | `steering` | 22,662 | 210 | 前轮（越野胎、轮圈、辐条、轮毂、双刹车盘） |
| `swingarm` | `chassis` | 5,666 | 378 | 后摇臂、链条护罩、驱动链条、后卡钳 |
| `rear_wheel` | `swingarm` | 25,930 | 230 | 后轮（加宽越野胎、轮圈、辐条、后牙盘、后刹车盘） |
| `kickstand` | `chassis` | 299 | 32 | 左侧边撑 |
| `top_case` | `chassis` | 25,696 | 0 | 黄色宽体顶箱 |
| `pannier.L` | `chassis` | 12,153 | 0 | 左侧灰色边箱 |
| `pannier.R` | `chassis` | 12,153 | 0 | 右侧灰色边箱 |

## 重建与预览命令

在仓库根目录运行（使用独立 Blender 5.3.1 后台进程与 `conda run -n utils`，请按本机实际路径调整参数；如仅需验证数据，去掉 `-Preview`）：

~~~powershell
& .\src\v5\motorbike\rebuild.ps1 -Preview
~~~

若需分步执行：

~~~powershell
$blender = 'D:\apps\office\blender\blender.exe'
$conda   = 'D:\apps\develop\Anaconda\Scripts\conda.exe'

& $blender --background --factory-startup --python-exit-code 1 --python src/v5/motorbike/build.py
& $blender --background --factory-startup --python-exit-code 1 --python src/v5/motorbike/voxelize.py
& $blender --background --factory-startup --python-exit-code 1 --python src/v5/motorbike/parts.py
& $conda run -n utils python src/v5/motorbike/verify.py
& $blender --background --factory-startup --python-exit-code 1 --python src/v5/motorbike/render.py -- --samples 32 --closeups
& $conda run -n utils python src/v5/motorbike/compare_ref.py
~~~
