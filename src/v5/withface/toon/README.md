# V5.1 可动头肩模型

[双人动画场景](../../../../assets/v5/withface-toon/compare.blend) · [动作 GIF](../../../../docs/images/v5/withface/toon/acting.gif) · [正面](../../../../docs/images/v5/withface/toon/front.png) · [斜侧面](../../../../docs/images/v5/withface/toon/three.png) · [四视图](../../../../docs/images/v5/withface/toon/views.png) · [法线对照](../../../../docs/images/v5/withface/toon/normals.png)

![两人交替转头、眨眼、微笑和说话](../../../../docs/images/v5/withface/toon/acting.gif)

两名角色沿用[上一版](../cel/README.md)的发型、制服、配色和耳麦，重新制作面部网格和控制器。借鉴 [Astra](https://github.com/xxxxxxur/GPT_Astra_--_blender--) 的面部受光、头发受光和表情联动思路。生成脚本不读取 Astra 工程，不使用其网格、贴图或骨架。

| 角色 | 独立场景 | 动画 |
| --- | --- | --- |
| 赤铜发 | [V5.1-withface-toon.blend](../../../../assets/v5/withface-toon/V5.1-withface-toon.blend) | 先转向蓝黑发角色开口，随后倾听、点头 |
| 蓝黑发 | [V5.1-withface-anime-toon.blend](../../../../assets/v5/withface-toon/V5.1-withface-anime-toon.blend) | 先看向对方，停顿、点头后回应 |

## 播放和编辑

在 Blender 5.3.1 打开上述任一场景，按空格播放。动画从第 1 帧到第 120 帧，每秒 20 帧。第 121 帧的姿势与第 1 帧相同，放在播放区间之外。镜头固定，动作由模型骨架和面部变形产生。按 F12 渲染当前帧。材质依赖 EEVEE 对灯光的实时计算，预览时请保留场景灯光和场景世界。

双人文件的两套控制器互相独立。展开对应人物的 `06 | Controls` 集合，点开 `Copper | Pose` 或 `Indigo | Pose` 旁的眼睛，选中骨架后按 Ctrl+Tab 进入姿态模式。按数字键盘 1 切到正面。控制板位于人物外侧，滚轮缩小视图即可看到全貌。选择控制器后按 G 移动，调整后按 I 插入关键帧。

| 选择的控制器 | 操作 |
| --- | --- |
| `Head` | 按 R、Z 左右转头，按 R、X 点头 |
| `Eyes` | 上下左右移动视线 |
| `Blink` | 下拉使双眼闭合 |
| `Lid.L`、`Lid.R` | 下拉对应的一只眼睑 |
| `Brow.L`、`Brow.R` | 上移对应的眉毛 |
| `Mouth` | 向右微笑、向左圆唇、向下张口。水平和垂直移动可以叠加 |

## 建模与着色

[anatomy.py](anatomy.py) 将头部网格在眼眶和口部留出三个开口，再由多圈四边形连接脸颊、眼睑和嘴唇。每个头部的主体网格有 17,823 个顶点、17,640 个四边形，不含眼睛、眉睫、口内结构、耳朵及描边外壳。口腔内侧、牙齿和舌面由独立曲面表现。嘴形按表演节奏设置，不对应录音或特定台词。

[optics.py](optics.py) 给虹膜保留完整弧面，移动视线时由眼睑遮挡虹膜。[controls.py](controls.py) 用骨骼位置控制形态键。形态键保存同一组网格顶点在另一种姿势下的位置。睫毛随眼睑移动，视线偏移按闭眼程度的三次方逐渐减弱，完全闭眼时归零。发束和耳麦随头骨一起转动，肩膀和衣领固定。

[lighting.py](lighting.py) 使用 EEVEE 的 Shader to RGB 节点读取场景灯照到表面的亮度，将其分为暗部、底色和亮面。法线是着色时用来表示表面朝向的方向。面部在表情变形后混合平滑的预设法线，头发将原法线与从头部中心指向发束的方向混合。两个效果都随头部旋转，修改器中的 `Influence` 可以调节混合强度。腮红和刘海投影保存在顶点颜色中，手工改动刘海后需要更新相应的投影。

下图使用同一个侧光方向，左列关闭面部和头发的自定义法线，右列开启。观察鼻梁、眼窝、下巴和头顶的明暗变化。

![同一侧光下两人关闭和开启自定义法线的结果](../../../../docs/images/v5/withface/toon/normals.png)

## 重建与检查

从项目根目录运行以下命令。生成文件写到 `build/v5/toon/`。建模与检查各自使用一个独立的 Blender 后台进程。

```powershell
& "D:\apps\office\blender\blender.exe" --background --factory-startup --python-exit-code 1 --python src/v5/withface/toon/make.py -- --motion
& "D:\apps\office\blender\blender.exe" --background --factory-startup --python-exit-code 1 --python src/v5/withface/toon/check.py
& "D:\apps\develop\Anaconda\condabin\conda.bat" run -n utils python src/v5/withface/toon/sheets.py --motion --normals
```

- [make.py](make.py) 保存并重开三个场景，检查材质、驱动器归属、法线、动作和循环衔接。已有双人场景时可以将 `--motion` 改为 `--frames-only`，只渲染动画。
- [check.py](check.py) 逐帧比较面部主体每个四边形拆出的两个三角形的朝向，并在 11 个姿势检查不共享顶点的面之间的相交。检查范围是描边之前的主体网格，不涵盖所有配件之间的接触。随后渲染受光对照，不改写模型。
- [sheets.py](sheets.py) 拼接静态视图，用全片共用的调色板编码 GIF，再逐帧解码，核对图像、播放速度和循环标志。
