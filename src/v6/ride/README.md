# V6.1.1 静态骑行

[打开 Blender 场景](../../../assets/v6/V6.1.1.blend) · [建模脚本](build.py)

![骑手与摩托](../../../docs/images/v6/ride/ride.png)

| 正面 | 侧面 |
| --- | --- |
| ![正面](../../../docs/images/v6/ride/front.png) | ![侧面](../../../docs/images/v6/ride/side.png) |
| 背面 | 斜上方 |
| ![背面](../../../docs/images/v6/ride/back.png) | ![斜上方](../../../docs/images/v6/ride/above.png) |

脚本从 [V6.1](../../../assets/v6/V6.1-parts.blend) 读取 18 个人物部件的网格和材质，按骑姿旋转部件，再将手套末端绕握把弯曲。场景没有骨骼和行走动画。人物、摩托和摄影棚分属三个集合。摩托的轮胎、轮圈和挡泥板沿圆弧排列，前叉、车架和风挡按各自的角度拼装。在编辑模式下把鼠标移到方块上按 L 可选中该方块。

座垫、握把、脚踏和腿部接触处允许局部重叠。场景保留可编辑网格，没有将整车重新采样到整数网格。

在仓库根目录用 PowerShell 运行以下命令。脚本使用 Blender 5.3.1 自带的 Python，保存并重新打开场景，检查人物面数、材质索引和动画状态，再渲染预览。

~~~powershell
& 'D:\App\Develop\Blender\blender.exe' --background --factory-startup --python-exit-code 1 --python src/v6/ride/build.py -- views
~~~

输出写入 `build/v6.1.1/`。省略 `-- views` 可跳过四视图，只生成场景和主图。重建不会覆盖上方链接中的场景。
