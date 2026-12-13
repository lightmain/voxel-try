# V2-ultra

## 体素版

[Blender 体素场景](../../../assets/v2/ultra/worker.blend) · [完整数据](../../../assets/v2/ultra/worker.npz) · [四视图](../../../docs/images/v2/ultra/worker.png)

[转换脚本](voxelize.py)读取下方的网格场景，按 [V2](../build.py) 的垂直射线法填充实体，按部件剔除内部面，保留不同部件间的接触面。成品高 152 格，包含 78,632 个体素、22 个部件、24 种材质和 46,908 个四边面。显示网格与外部数据不会自动同步。

重叠处优先保留外层装备，同层优先保留包围盒体积较小的零件。脚本去掉 5 个孤立体素，把 1,495 个与所属部件断开的体素按共面接触数量重新归入相邻部件。反光带、灯条等薄层的材质按距离补到表面体素上。脚本检查整体和各部件的连通性，重新打开场景后核对整数坐标、唯一性、部件和材质编号及显示网格。

在仓库根目录运行以下命令，结果写入 `build/v2/ultra/voxels/`。省略 `-- --preview` 可跳过渲染。

~~~powershell
& 'D:\App\Develop\Blender\blender.exe' --background --factory-startup --python-exit-code 1 --python src/v2/ultra/voxelize.py -- --preview
~~~

## 原始网格版

[可编辑的 Blender 场景](../../../assets/v2/ultra/V2-ultra.blend) · [通用三维模型 GLB](../../../assets/v2/ultra/V2-ultra.glb) · [全身斜视图](../../../docs/images/v2/ultra/full.png) · [上半身特写](../../../docs/images/v2/ultra/portrait.png)

![V2-ultra 正面、侧面、背面和斜上方渲染](../../../docs/images/v2/ultra/views.png)

本次只制作静态网格。唯一的造型参考是 [picture.webp](../../../assets/reference/picture.webp)。按图中人物约 900 像素的高度，将靴底到盔顶设为 180 厘米。正面决定左右间距，侧面决定前后厚度，背面决定背包及挂件的排列，斜上方用于核对各层遮挡关系。原图中相互矛盾和遮挡的部分按同一套站姿补全。

## 在 Blender 中编辑

人物正面朝向 Y 轴负方向，Z 轴向上。场景以厘米为单位。选中名为 `V2-ultra` 的空物体可移动整个人物，空物体是只控制位置、旋转和缩放的辅助对象。它下面的 15 个空物体分别控制头部、袖子、手套、胸前设备、背包等部位。展开带数字编号的集合可以单独编辑网格。摄影棚与人物分开放置，默认隐藏灯具、相机和地面在视口里的外形，按 F12 渲染全身。

工作服的肘部和裤脚以截面变化形成褶皱，裤腰和两条裤腿共用一张连续网格。背带沿肩背弯曲，带扣保留开孔。头盔、护目镜、面罩和滤盒可以拆开调整。人物由分件网格装配而成，部件接触处允许重叠。未制作骨骼绑定、布料模拟或体素数据。

Blender 文件保留倒角和细分曲面修改器。GLB 是可在其他三维软件中导入的二进制 glTF 文件，包含应用修改器后的三角形网格、层级和基础材质。布料的细微凹凸、护目镜的颜色渐变、摄影棚和画面辉光仅保留在 Blender 文件里。

## 重建

在仓库根目录用独立的 Blender 后台进程执行。已验证 Blender 5.3.1。

~~~powershell
& 'D:\App\Develop\Blender\blender.exe' --background --factory-startup --python-exit-code 1 --python src/v2/ultra/build.py -- --glb --preview
~~~

[build.py](build.py) 将结果写到 `build/v2/ultra/`，再次运行会更新该目录的同名文件。省略 `--glb` 可以跳过 GLB 导出，省略 `--preview` 可以跳过渲染。仅重建 Blender 模型时可删掉从独立的 `--` 开始的所有参数。手工修改请另存到构建目录外。

| 脚本 | 内容 |
| --- | --- |
| [head.py](head.py) | 头套、头盔、头灯、护目镜、面罩 |
| [torso.py](torso.py) | 上衣、背带、胸前设备、腰带、背包 |
| [arms.py](arms.py) | 袖子、反光带、护肩、袖口、手套 |
| [legs.py](legs.py) | 裤装、工具袋、护膝、工靴 |
| [forge.py](forge.py) | 网格生成与基础材质 |
| [studio.py](studio.py) | 表面纹理、相机、灯光、渲染 |

脚本重新打开保存的 Blender 文件，检查修改器生效后的网格。每件检查封闭性、面朝向、退化面、非相邻面自相交和体积，再根据不同部件的表面相交关系检查是否有脱离人物的零件。结果写入 `check.json`。本次人物含 1,075 个网格对象、24 种材质，修改器生效前有 171,720 个多边形，生效后有 548,329 个多边形。
