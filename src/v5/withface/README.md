# V5.1-withface 和 V5.1-withface-anime

[查看两款独立的头肩网格模型和同角度体素对照](bust/README.md)

两张参考图分别给出了[红棕短发的生物农业专员](../../../assets/reference/person-withface.jpeg)和[深蓝短发的日式造型](../../../assets/reference/person-withface-anime.jpeg)。以下动图均为左边原版、右边日式版。打开表中的自由旋转场景，按空格即可播放。时间轴上的第 25 帧和第 44 帧分别对应向左看和向右看，第 33 帧是闭眼。

![两版同步行走，右手拎平板，左臂自然摆动](../../../docs/images/v5/withface/walk.gif)

| 版本 | 可编辑站姿 | 自由旋转，3 秒 | 整数网格，1 秒 |
| --- | --- | --- | --- |
| V5.1-withface | [场景](../../../assets/v5/V5.1-withface/V5.1-withface-rest.blend) · [数据](../../../assets/v5/V5.1-withface/rest.npz) | [骨骼动画](../../../assets/v5/V5.1-withface/V5.1-withface-parts.blend) · [部件与动作](../../../assets/v5/V5.1-withface/parts.npz) | [动画](../../../assets/v5/V5.1-withface/V5.1-withface-walk.blend) · [逐帧数据](../../../assets/v5/V5.1-withface/walk.npz) |
| V5.1-withface-anime | [场景](../../../assets/v5/V5.1-withface-anime/V5.1-withface-anime-rest.blend) · [数据](../../../assets/v5/V5.1-withface-anime/rest.npz) | [骨骼动画](../../../assets/v5/V5.1-withface-anime/V5.1-withface-anime-parts.blend) · [部件与动作](../../../assets/v5/V5.1-withface-anime/parts.npz) | [动画](../../../assets/v5/V5.1-withface-anime/V5.1-withface-anime-walk.blend) · [逐帧数据](../../../assets/v5/V5.1-withface-anime/walk.npz) |

## 脸型与服装

下图用相机绕头部从一侧转到另一侧，以半速播放。人物实际转头幅度约为向左 22 度、向右 13 度。可以对照[原版头部四个角度](../../../docs/images/v5/withface/V5.1-withface-heads.png)和[日式版头部四个角度](../../../docs/images/v5/withface/V5.1-withface-anime-heads.png)。

![两版面部半速特写，展示正面、左右侧面和眨眼](../../../docs/images/v5/withface/portrait.gif)

[头部脚本](head.py)用横截面确定每一层的宽度和前后轮廓，再分别调整眼窝、颧骨、鼻梁、鼻尖、嘴唇和下巴的深度。脚本沿弯曲的脸部表面寻找每列最前方的体素，给眼白、虹膜和高光分配颜色，眉毛和上眼线再突出一格。眨眼通过逐行改变眼部体素的材质来表现，眼皮没有单独的骨骼。

原版采用蓝绿色眼睛、红棕色短发、黄白外套和青绿高领。日式版收窄下巴和鼻梁，眼睛向两侧延伸，虹膜改为暖棕色。侧发垂到衣领，在人物右侧留出耳朵，左侧连接耳机和麦克风。服装用深蓝肩片、橙色腰线和徽章，左腕有独立外形的终端。两版的平板都与右手一起运动。

| 原版站姿 | 日式版站姿 |
| --- | --- |
| ![原版四视图](../../../docs/images/v5/withface/V5.1-withface-views.png) | ![日式版四视图](../../../docs/images/v5/withface/V5.1-withface-anime-views.png) |

## 动作和数据

沿用 [V5.1 分部件行走](../README.md#生成方法)的两种运动方式。新人物从参考图重新测量比例，用[体素采样脚本](volume.py)对[躯干](torso.py)、[手臂](arms.py)、[下半身](legs.py)和头部直接采样。以参考图正面横坐标 402 为身体中心，以侧面横坐标 1039 为前后坐标的零点。正面朝向 Y 轴负方向，Z 轴向上。站姿高度从 V5.1 的 152 格增加到 304 格，以便表现五官。全身使用同一边长，按 180 厘米换算，每格约 5.92 毫米。

- [自由旋转](walk.py)把 18 个部件分别绑定到骨骼。每个部件保持形状，关节内侧补上圆钝的体素内衬。弯曲时相邻部件允许局部重叠。脚本复用 [V4 的步态节奏](../../v4/motion.py)，用鞋底体素的最低角点确定接触高度，再按大腿和小腿长度求出膝盖的位置。右臂摆幅略小，减少手持平板与腿部相交的机会。
- [整数网格](integer.py)取前 24 帧的步态。手和上身保持各自的朝向，四肢的前后摆角按 3 度取整，再将旋转分为三次整行移动。重叠时优先保留原有体素。失去连接的小块归入接触的部件，脱离整个身体的孤立格会删除。每格都只属于一个部件。这个版本保留行走，省去转头和眨眼。

![两版整数网格行走，展示手持平板的一侧](../../../docs/images/v5/withface/grid.gif)

| 版本 | 站姿体素 | 自由旋转部件含内衬 | 整数网格每帧体素范围 |
| --- | ---: | ---: | ---: |
| V5.1-withface | 473,296 | 521,268 | 468,623 至 470,923 |
| V5.1-withface-anime | 478,567 | 526,592 | 473,895 至 476,185 |

三个压缩数组文件都用 `xyz` 记录格心的整数坐标，用 `part` 和 `material` 分别索引部件表 `parts` 和材质表 `materials`。调色板 `palette` 为线性红、绿、蓝和透明度。站姿数据不含内衬。自由旋转数据另存骨骼编号 `bone`、内衬标记 `cap`、每帧的部件变换矩阵 `matrices` 和关节位置 `joints`，眨眼关键帧保存在 Blender 材质中。整数网格用 `offsets` 标记各帧的起止位置，例如第 1 帧的坐标为 `xyz[offsets[0]:offsets[1]]`。Blender 中的编辑不会自动回写这些文件。

## 重建和检查

从仓库根目录运行。已使用 Blender 5.3.1 和 Anaconda 的 utils 环境验证。场景构建只需要 Blender 自带的 Python 和 NumPy。生成 GIF 时另用 utils 中的 NumPy 和 Pillow。

~~~powershell
& .\src\v5\withface\rebuild.ps1 -Preview
blender --background --factory-startup --python-exit-code 1 --python src/v5/withface/verify.py
~~~

省略 `-Preview` 可跳过预览。可用 `-Blender` 和 `-Conda` 指定可执行文件。重建结果分别写入 `build/v5/V5.1-withface/` 和 `build/v5/V5.1-withface-anime/`，对照动图写入 `build/v5/withface/`。每次运行都在独立的 Blender 后台进程中处理，保留 assets 下的文件。

[检查脚本](verify.py)重新打开场景，将每个四边面与对应部件的体素核对，检查面积、位置、朝向、材质和内部面剔除。站姿与整数网格逐帧检查坐标唯一性和连通性。两个体素共用一个面时视为直接相连。自由旋转版检查部件变换、循环衔接、眨眼和鞋底接地。命令末尾加 `-- --assets` 可以直接检查已交付的场景。
