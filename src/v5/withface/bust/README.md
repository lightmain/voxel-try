# V5.1 两款头肩网格模型

[并排查看两人](../../../../assets/v5/withface-bust/compare.blend) · [正面](../../../../docs/images/v5/withface/bust/front.png) · [斜侧](../../../../docs/images/v5/withface/bust/three.png) · [侧面](../../../../docs/images/v5/withface/bust/profile.png) · [面部六视图](../../../../docs/images/v5/withface/bust/faces.png)

![原版与日式版的头肩模型](../../../../docs/images/v5/withface/bust/three.png)

| 角色 | 原图 | 独立模型 | 正面、斜侧、侧面和后斜视图 |
| --- | --- | --- | --- |
| V5.1-withface | [红棕短发](../../../../assets/reference/person-withface.jpeg) | [Blender](../../../../assets/v5/withface-bust/V5.1-withface-bust.blend) | [四视图](../../../../docs/images/v5/withface/bust/copper.png) |
| V5.1-withface-anime | [深蓝短发](../../../../assets/reference/person-withface-anime.jpeg) | [Blender](../../../../assets/v5/withface-bust/V5.1-withface-anime-bust.blend) | [四视图](../../../../docs/images/v5/withface/bust/indigo.png) |

## 比较脸型

[正面对照](../../../../docs/images/v5/withface/bust/compare-front.png) · [斜侧对照](../../../../docs/images/v5/withface/bust/compare-three.png) · [侧面对照](../../../../docs/images/v5/withface/bust/compare-profile.png)

每张对照图左列是原有站姿体素模型，右列是新建网格。两列使用一致的相机角度、取景范围和灯光，各自保留模型材质。新模型重新设计了五官比例、发束和肩部服装，因此对照中也包含造型变化。

![两款胸像的环绕展示](../../../../docs/images/v5/withface/bust/orbit.gif)

两个模型均为静态胸像。动图展示相机从不同角度观察模型的效果。并排场景中，分别选中以版本命名的空对象即可整体移动或旋转对应胸像。每个空对象只控制所属模型的变换。

## 编辑和重建

[面部](face.py)以不同高度的头部截面控制头颅、面颊和下颌，鼻子和嘴唇的起伏直接建在同一张面部网格上。[眼睛](eyes.py)由贴合眼窝的多片曲面组成，眼白、虹膜、眼睑和睫毛可以独立编辑。眼睛和肤色的颜色渐变记录在网格顶点的 `Pigment` 颜色属性中。发束、制服和耳麦分别由 [hair.py](hair.py)、[uniform.py](uniform.py) 和 [comms.py](comms.py) 生成。场景没有绑定表情骨骼，眼部曲面没有按可动眼球设计。

在仓库根目录执行以下命令。前两条使用独立 Blender 后台进程，第三条使用 utils 环境中的 NumPy 和 Pillow 排版。结果保存在 `build/v5/bust/`。第一条和第三条都省略 `--orbit` 时可跳过环绕动图。制作体素对照图需要保留上一级说明中的两份站姿文件。

~~~powershell
blender --background --factory-startup --python-exit-code 1 --python src/v5/withface/bust/build.py -- --orbit
blender --background --factory-startup --python-exit-code 1 --python src/v5/withface/bust/pair.py
& "D:\apps\develop\Anaconda\condabin\conda.bat" run -n utils python src/v5/withface/bust/sheets.py --orbit
~~~
