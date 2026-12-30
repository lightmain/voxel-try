# V5.1-motorbike-ultra · 重型越野摩托车

[当前主力模型 · V5.5 手工修饰版](v55/README.md) · [全部摩托车版本和文件位置](VERSIONS.md)

同一对源模型按游戏格尺寸重新体素化的版本见 [V5.4 骑行对照](v54/README.md)。每 0.5 米分别容纳 64、32 和 16 个体素边长，提供三套独立的动画和体素数据。

[打开体素模型](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra.blend) · [前斜视图](../../../docs/images/v5/motorbike-ultra/front.png) · [后斜视图](../../../docs/images/v5/motorbike-ultra/rear.png) · [参考图](../../../assets/reference/motorbike.jpeg)

![摩托车正面、左侧、背面和斜上方](../../../docs/images/v5/motorbike-ultra/voxels.png)

## 分部件材质版

[Blender 骑行动画](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride-materials.blend) · [双视角视频](../../../docs/images/v5/motorbike-ultra/ride-materials.mp4) · [转弯后视图](../../../docs/images/v5/motorbike-ultra/ride-materials-rear.png) · [材质参数对照表](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride-materials.csv) · [完整体素与动画数据](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride-materials.npz)

![分部件材质版骑行预览](../../../docs/images/v5/motorbike-ultra/ride-materials.png)

打开场景按空格播放。默认实体视图适合看动作，主要显示底色。按 F12 渲染当前帧可以看到完整的表面反光、织纹、透明风挡和灯光。三组近景均采用相同的机位、灯光和第 1 帧姿势，左图为原版，右图为新版。

[前轮、前叉和排气管](../../../docs/images/v5/motorbike-ultra/compare-wheel.png) · [油箱、袖口和护膝](../../../docs/images/v5/motorbike-ultra/compare-tank.png) · [头盔、面罩和背带](../../../docs/images/v5/motorbike-ultra/compare-gear.png)

### 每格体素如何选材质

原骑行场景包含摩托车和骑手各 24 个材质条目。每格体素通过一个编号引用共享材质，所有保留下来的面都用这个材质。同一分段内部相互贴合的面已经省去，独立运动的分段之间保留接触面。摩托车大多按原色分配参数，方块边缘有细暗线，灯具、镜子和风挡单独处理。骑手原本已有细微凹凸、布料光泽和琥珀色面罩渐变。原版中同一种颜色可能同时用于不同部件，例如深灰色的夹克、背包外壳和靴面。

新版用 37 类表面用途，结合车辆或骑手、原色，得到 134 个共享材质条目。摩托车占 83 个，骑手占 51 个。例如原来的 `Bike / yellow` 在油箱上变成 `Bike / paint / yellow`，在尾箱上变成 `Bike / case / yellow`。名称末尾保留原色名称，以便查找原版对应条目。实际底色也做了调整，详见参数对照表。

粗糙度越低，反光越集中。金属度越接近 1，表面越接近金属的反射方式。下表列出基础粗糙度，细纹会使局部数值略有变化。

| 原来共用的材质 | 原粗糙度 | 新用途与粗糙度 |
| --- | ---: | --- |
| 车辆黄色 `yellow` | 0.32 | 油箱车漆 0.24，金色轮圈 0.28，尾箱硬塑料 0.59 |
| 车辆橡胶色 `rubber` | 0.57 | 胎块 0.82，握把 0.70，座垫上的皮革凸条 0.43 |
| 车辆银色 `silver` | 0.34 | 镀铬前叉 0.15，制动盘 0.24，拉丝金属件 0.29 |
| 骑手深灰色 `coal` | 0.61 | 夹克 0.80，背包硬壳 0.59，靴面与手套皮革 0.47，护膝硬壳 0.39 |

油箱和头盔带透明亮层，铸造壳体带细颗粒，金属扣件带方向明确的拉丝，织带和工装布使用不同间距的纹理。纹理以各分段自身的坐标计算，随车轮和肢体转动。外露棱边的窄高光由材质改变反光方向产生，立方体顶点保持原位。面罩保留不透明的琥珀色渐变，风挡保留原版的透光处理。前灯、指示灯和尾灯分别控制亮度。袖口反光带用浅色和光泽近似，未模拟真实反光带将光反射回光源的效果。

[材质脚本](materials.py) 按原先的体素生成顺序查回[车辆源部件](bike_finishes.py)，逐格核对坐标和原色。[骑手规则和材质参数](finishes.py) 根据人物部件、原色和站姿下的靴子高度分类。小件用途有少量近似，例如同高度的同色靴扣与饰条可能共用材质。[纹理脚本](surface_nodes.py) 生成 Blender 材质。脚本不修改原版，重新打开新版后逐面核对 157,118 个显示面的材质，核对 323,501 条体素记录的坐标和分段归属，并检查 28 个分段的全部 144 帧和循环衔接。

在新版 `.npz` 中，体素行号 `i` 对应的材质编号是 `material[i]`，用这个编号查询 `materials`、`palette` 或对照表的第一列即可。编号从 0 开始。调色板保存线性颜色与透明度，对照表将底色换成常用的十六进制颜色写法。材质的完整计算过程保存在 `.blend` 文件里。手工改材质后，外部数组和对照表不会自动更新。

## 人物骑行

[双视角视频](../../../docs/images/v5/motorbike-ultra/ride.mp4) · [Blender 骑行动画](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride.blend) · [人车体素和逐帧变换](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride.npz) · [侧面](../../../docs/images/v5/motorbike-ultra/ride-side.png) · [后斜方转弯](../../../docs/images/v5/motorbike-ultra/ride-rear.png)

![V5.1 骑手和 Ultra 摩托车](../../../docs/images/v5/motorbike-ultra/ride.png)

打开骑行动画后按空格播放，左右方向键逐帧检查。骑手沿用 [V5.1 自由旋转版人物](../../../assets/v5/V5.1-parts.blend) 的 18 个部件、材质和骨骼。车辆沿用下方 6 秒的转向与侧倾测试。第 35 帧车把左转，骑手左肘弯曲，右臂伸展。第 107 帧两臂的动作对调。骑手跟随车身倾斜，头盔朝转弯方向转动，倾角小于车身。

[骑姿脚本](ride.py) 将人物骨骼挂在车架上，固定骨盆和双脚相对车架的位置。脚本根据每帧握把位置、肩膀位置和两段手臂的长度计算肘部位置，再将姿势写成关键帧。手套和握把、大腿和油箱及坐垫之间允许局部重叠。手套整体跟随握把，手指没有单独动画。手工修改转向动作后需要重新计算骑手关键帧。

脚本重新打开场景，逐帧对照原车动作，检查骑手各段未拉伸、双手相对握把和双脚相对车架没有滑动，并核对首尾衔接。骑行数据包含摩托车的 10 个分段和人物的 18 个分段，名称分别以 `Bike /`、`Rider /` 开头。两者的静止坐标各自保留，使用对应分段每帧的变换矩阵才能得到同一场景中的位置。

## 转向与侧倾测试

[双视角视频](../../../docs/images/v5/motorbike-ultra/motion.mp4) · [可编辑的 Blender 动画](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-motion.blend) · [逐帧变换数据](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-motion.npz)

打开动画后按空格播放。整车原地循环 6 秒，每秒 24 帧。视频左侧从斜前方看车轮和车把，右侧从正面看倾角。边撑已收起。前后轮各向前转两圈，每帧转 5°。

| 观察动作 | 向骑手左侧 | 向骑手右侧 |
| --- | --- | --- |
| 车把绕转向轴转至 16° | 第 35 帧 | 第 107 帧 |
| 车身侧倾至 14° | 第 41 帧 | 第 113 帧 |

沿用 V5.1 自由旋转方案。车把和前叉绕转向轴一起转动，前轮在跟随前叉的同时绕轮轴滚动。10 个分段始终保留原有体素，不逐帧对齐整数网格。脚本按每帧轮胎方块的最低角点确定地面接触位置，平滑车身高度和俯仰角后，分别微调两个轮轴的高度，最大调整量为 0.32 格。第 145 帧用于核对循环衔接，播放和导出只用第 1 至 144 帧。

这段动画用于检查部件运动，未模拟行进路线、链条传动或悬挂受力。原有分段之间没有碰撞约束。检查极限转向时，可在第 35 帧和第 107 帧观察车头侧罩与油箱的局部重叠。前轮刹车、后轮链条和边撑铰接处也有局部重叠。

动画数据中的 `matrices` 保存每帧每个分段从静止位置到当前姿势的变换矩阵，`joints` 保存对应骨骼的起点。手工编辑动画后，外部数组不会自动更新。

## 选择场景

| 场景 | 用途 | 数据 |
| --- | --- | --- |
| [源模型](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-source.blend) | 修改油箱截面、叉管、座垫、箱扣和胎块等造型 | [源模型四视图](../../../docs/images/v5/motorbike-ultra/source.png) |
| [体素模型](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra.blend) | 查看和选择 25 个部件，保留部件之间的接触面 | [完整体素数据](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra.npz) |
| [骨骼分段模型](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-parts.blend) | 用骨骼整体移动或转动 10 个分段 | [体素和骨骼数据](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-parts.npz) |

源模型以厘米为单位。车头朝 Y 轴负方向，骑手左侧朝 X 轴正方向，Z 轴向上。按参考图侧面确定直径 65 厘米的轮胎和 145 厘米的轴距，再按正面调整车把和边箱宽度。源模型宽 88、长 210、高 136.45 厘米。斜上方参考图能看到两只黄色顶箱，后视图的顶箱呈一整块。这里采用双箱并保留窄缝，两个顶箱可以分别移动。油箱上的 PX4 为本版设计的标记。

## 体素和骨骼

体素边长沿用 V5.1 人物的 180 ÷ 152 厘米。源模型中坐标为 `(i, j, k + 0.5) × 边长` 的采样点，对应体素模型中中心坐标为 `(i, j, k)` 的立方体。例如最底层中心的高度为 0，地面高度为 −0.5。前后轮和边撑都落在这一层。

两个体素场景都包含 235,051 个体素，宽、长、高分别为 75、177、115 格，共 24 种材质。每个整数坐标只有一个体素。显示网格省去同一部件或同一分段内的接触面，分别保留 124,736 和 113,202 个正方形面。方块边缘的细线由材质绘制。

两份 `.npz` 是压缩的 NumPy 数组。每行 `xyz` 是一个体素的中心坐标，`part` 和 `material` 分别指向部件名称表 `parts` 和材质名称表 `materials`。调色板 `palette` 按材质顺序保存线性红、绿、蓝和透明度。发光与风挡的透明效果保存在 Blender 材质中。骨骼数据另含分段索引 `bone`、骨骼名称 `bones`、关节位置 `joints` 和静止姿势的变换矩阵 `matrices`。关节保留封闭接触面，没有额外叠放内衬体素，兼容字段 `cap` 全为假。

分段场景只包含静止姿势。要试转车头，在大纲视图选中 `Ultra | Controls`，用视图右上角的双圆按钮打开叠加层，进入姿态模式，选择 `steering`，按 R、Y、Y 绕骨骼自身的 Y 轴旋转。前轮会随车头转动。前后轮分别由 `front_wheel` 和 `rear_wheel` 控制。边撑由 `kickstand` 控制。链条与后悬挂随摇臂整体移动，未模拟链条传动、弹簧伸缩或碰撞。转动分段后，方块会随分段旋转，只有静止姿势保证整车共用同一整数网格。

## 重建

使用 Blender 5.3.1 自带的 Python 和 NumPy，在仓库根目录用 PowerShell 启动独立后台进程。以下命令使用系统路径中的 Blender。构建写入 `build/v5/motorbike-ultra/`，重复运行会更新该目录的同名文件。正式场景和预览图分别放在 `assets/v5/motorbike-ultra/` 和 `docs/images/v5/motorbike-ultra/`，不会被脚本覆盖。

~~~powershell
$blender = (Get-Command blender.exe).Source
$base = @('--background', '--factory-startup', '--python-exit-code', '1', '--python')
~~~

重建分部件材质版时，直接读取正式目录中的摩托车源模型、原骑行场景和原骑行体素数据。第一条命令输出 `-ride-materials.blend`、同名体素数据和参数对照表。去掉 `-- --preview` 可跳过预览和对照图。第二条命令生成 `ride-materials.mp4`。

~~~powershell
& $blender @base src/v5/motorbike-ultra/materials.py -- --preview
& $blender @base src/v5/motorbike-ultra/preview_motion.py -- --materials --height 900 --samples 12
~~~

重建原版人物骑行时，直接读取正式目录中的 V5.1 人物和摩托车转向动画，无需重建静态场景。第一条命令生成骑行动画、逐帧数据和三张预览图，去掉 `-- --preview` 可跳过图片。第二条命令在构建目录生成 `ride.mp4`。

~~~powershell
& $blender @base src/v5/motorbike-ultra/ride.py -- --preview
& $blender @base src/v5/motorbike-ultra/preview_motion.py -- --ride --height 900 --samples 12
~~~

只重建动画和双视角视频时，运行下面两条命令。[动画脚本](motion.py) 直接读取正式目录中的静态分段场景和同名体素数据，输出到构建目录，文件名以 `-motion.blend` 和 `-motion.npz` 结尾。脚本重新打开动画，逐帧检查旋转角、地面接触、分段形状和循环衔接。[视频脚本](preview_motion.py) 生成 `motion.mp4`，再读回视频检查帧数、帧率和画面尺寸。

~~~powershell
& $blender @base src/v5/motorbike-ultra/motion.py
& $blender @base src/v5/motorbike-ultra/preview_motion.py -- --height 800 --samples 12
~~~

重建静态场景和预览图时，运行以下命令。

~~~powershell
& $blender @base src/v5/motorbike-ultra/build.py
& $blender @base src/v5/motorbike-ultra/render.py -- voxels --height 960 --samples 48
& $blender @base src/v5/motorbike-ultra/render.py -- source --height 800 --samples 40
& $blender @base src/v5/motorbike-ultra/render.py -- voxels --views Overhead RearIso --height 1280 --samples 64
~~~

四视图位于构建目录的 `preview/voxels.png` 和 `preview/source.png`。最后一条单独渲染的 `voxels-Overhead.png` 和 `voxels-RearIso.png` 分别对应正式预览中的 `front.png` 和 `rear.png`。

手工修改时将源模型另存到构建目录之外。保留主集合和各网格的 `part` 属性，每个网格使用单一材质、保持封闭。下面命令可将输入路径换成编辑过的副本。显示网格和压缩数组需要重新生成才能反映修改。

~~~powershell
& $blender @base src/v5/motorbike-ultra/build.py -- --source assets/v5/motorbike-ultra/V5.1-motorbike-ultra-source.blend
~~~

[入口脚本](build.py) 组合[车轮和传动](running.py)、[车架和发动机](motor.py)、[转向和灯具](helm.py)、[车身和箱包](coachwork.py)。几何辅助函数和摄影棚复用旧版的 [forge.py](../motorbike/forge.py) 和 [studio.py](../motorbike/studio.py)。[体素化脚本](grid.py) 复用 [V2](../../v2/build.py) 的实心采样和表面生成函数。

源模型在重新打开后检查封闭性、自相交和各网格之间的接触。体素化时按部件顺序处理重叠，在同一部件内优先保留小件，自定义属性 `priority` 较大的对象优先。若重叠把某个分段切断，脚本会把断开的小块归给共用面最多的相邻分段，保留原坐标和材质。脚本随后检查整车、各部件和各分段都能通过共用面连通，重新打开两个体素场景，逐面核对坐标、法线、面积和材质，并在内存中试转骨骼。
