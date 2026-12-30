# V5.1 双人日式动画头肩模型

[并排场景](../../../../assets/v5/withface-cel/compare.blend) · [正面](../../../../docs/images/v5/withface/cel/front.png) · [斜侧](../../../../docs/images/v5/withface/cel/three.png) · [四视图](../../../../docs/images/v5/withface/cel/views.png) · [转动展示](../../../../docs/images/v5/withface/cel/orbit.gif)

![两个头肩模型在同一角度下的转动展示](../../../../docs/images/v5/withface/cel/orbit.gif)

两人都按日式动画风格重新建模。参考图提供角色配色、服装和装备，脸型、表情与发束重新设计。原有的[头肩网格模型](../bust/README.md)和[全身体素动画](../README.md)保留在各自目录。

| 角色与独立场景 | 参考图 | 设计 |
| --- | --- | --- |
| [V5.1-withface-cel](../../../../assets/v5/withface-cel/V5.1-withface-cel.blend) | [赤铜发角色](../../../../assets/reference/person-withface.jpeg) | 外翘短发、青蓝圆眼、张口笑，黄白制服配青绿色内领 |
| [V5.1-withface-anime-cel](../../../../assets/v5/withface-cel/V5.1-withface-anime-cel.blend) | [蓝黑发角色](../../../../assets/reference/person-withface-anime.jpeg) | 侧分刘海、橙色发卡、略微上挑的琥珀色眼睛，白色制服配藏蓝肩部和橙色饰边 |

## 在 Blender 里查看

用 Blender 5.3.1 打开并排场景。每个人物都有独立的父对象，旋转父对象就可以一起转动该角色的全部部件。每个人物分成头颈、眼睛、头发、耳麦、制服五组。默认采用材质预览，按 F12 可用场景中的相机得到正式渲染。场景包含所有网格和颜色数据，不依赖外部贴图。

这两份是静态头肩模型。动图用两台同样取景的虚拟相机分别绕拍，角度在左右 93° 之间往返。两人保持各自的表情，方便对比不同方向下的轮廓。四视图的每一行依次是正面、前斜、侧面和后斜。

## 模型和着色

- [portrait.py](portrait.py) 用一圈圈截面连接成头部网格，在眼窝、脸颊、鼻尖、嘴唇和下巴处单独调整深度。脸颊红晕和刘海投影直接存成网格各顶点的颜色。手动移动刘海后，需要重新调整脸上的投影。
- [gaze.py](gaze.py) 把眼白、虹膜和睫毛做成分层的弧面。虹膜上方的暗色、下缘的反光和瞳孔高光随眼睛一起转动。
- [copper.py](copper.py) 和 [indigo.py](indigo.py) 分别生成两款发型。每束头发有独立的厚度、弧度和收尖方向。[costume.py](costume.py) 生成肩部制服、领口、肩带和徽章。
- [ink.py](ink.py) 把头发和制服的光照分为亮面、底色和暗面，形成动画常用的分色阴影。在网格外侧增加一层仅从内侧可见的薄壳，让轮廓线跟随模型转动。脸上的小笔触单独建模。

## 重建与检查

在项目根目录执行以下命令。建模运行在独立的 Blender 后台进程，排版和动图编码使用 Conda 的 `utils` 环境。脚本只写入 `build/v5/cel/`，不会覆盖发布的场景。

```powershell
& "D:\apps\office\blender\blender.exe" --background --factory-startup --python-exit-code 1 --python src/v5/withface/cel/make.py -- --orbit
& "D:\apps\develop\Anaconda\condabin\conda.bat" run -n utils python src/v5/withface/cel/sheets.py --orbit
```

[make.py](make.py) 复用上一版的网格工具、耳麦、相机和部分衣物建模函数。脚本保存并重新打开两份独立场景及并排场景，检查顶点坐标、材质索引、眼睛和袖子的数量、外部依赖，再渲染。[sheets.py](sheets.py) 拼接对照图，并检查动图的尺寸、帧数、播放速度和循环设置。两条命令都去掉 `--orbit` 即可只生成静态成果。
