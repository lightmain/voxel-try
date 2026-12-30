# 摩托车版本号与文件位置

**主力模型为 [V5.5-motorbike-ultra-32.blend](../../../assets/v5/motorbike-ultra/v55/V5.5-motorbike-ultra-32.blend)**。它包含手工修饰后的车辆和骑手、分部件材质、合并后的显示网格和 6 秒循环动画。所有路径从项目根目录算起。旧版文件保留原名和位置。

[主力模型预览](../../../docs/images/v5/motorbike-ultra/v55/after.png) · [环绕视频](../../../docs/images/v5/motorbike-ultra/v55/orbit.mp4) · [与旧版同角度对比](../../../docs/images/v5/motorbike-ultra/v55/compare.png) · [三档精度对照](../../../docs/images/v5/motorbike-ultra/v54/compare-64.png)

## V5.5 · 当前使用的 32 档

| 用途 | 位置 |
| --- | --- |
| 骑行动画，合并后共 59,974 个三角面 | [assets/v5/motorbike-ultra/v55/V5.5-motorbike-ultra-32.blend](../../../assets/v5/motorbike-ultra/v55/V5.5-motorbike-ultra-32.blend) |
| 完整体素、材质编号与逐帧动作 | [assets/v5/motorbike-ultra/v55/V5.5-motorbike-ultra-32.npz](../../../assets/v5/motorbike-ultra/v55/V5.5-motorbike-ultra-32.npz) |
| 手工修改坐标、图案与重建步骤 | [src/v5/motorbike-ultra/v55/](v55/README.md) |
| 四视图、局部对照与视频 | [docs/images/v5/motorbike-ultra/v55/](../../../docs/images/v5/motorbike-ultra/v55/) |

重建后可在 `build/v5/motorbike-ultra/v55/V5.5-motorbike-ultra-32-cells.blend` 检查合并前的单位面。这是构建中间文件。V5.5 仅修饰了 32 档，其他档位仍使用 V5.4。

## V5.4 · 同一源网格的三个精度

目录为 [assets/v5/motorbike-ultra/v54/](../../../assets/v5/motorbike-ultra/v54/)。档位指每 0.5 米包含的体素边长数。文件名带 `-greedy` 的版本把相邻、同向、共面且材质相同的单位面合并成矩形。每档的两份场景共享该档的一份体素数据。两份都包含人物和动画。

| 档位 | 体素边长（厘米） | 原版 | 贪心合并版 | 合并后三角面 | 同档数组 |
| --- | ---: | --- | --- | ---: | --- |
| 32 | 1.5625 | [V5.4-motorbike-ultra-32.blend](../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-32.blend) | [V5.4-motorbike-ultra-32-greedy.blend](../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-32-greedy.blend) | 59,874 | [数据](../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-32.npz) |
| 64 | 0.78125 | [V5.4-motorbike-ultra-64.blend](../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-64.blend) | [V5.4-motorbike-ultra-64-greedy.blend](../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-64-greedy.blend) | 198,610 | [数据](../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-64.npz) |
| 16 | 3.125 | [V5.4-motorbike-ultra-16.blend](../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-16.blend) | [V5.4-motorbike-ultra-16-greedy.blend](../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-16-greedy.blend) | 18,414 | [数据](../../../assets/v5/motorbike-ultra/v54/V5.4-motorbike-ultra-16.npz) |

对照 V5.5 的外观变化时选 **V5.4 的 32 档贪心合并版**。比较体素大小时选 V5.4 的三档，避免混入手工修改。详见[面数、动画与重建方法](v54/README.md)。

## V5.1 · Ultra 建模与动画阶段

目录为 [assets/v5/motorbike-ultra/](../../../assets/v5/motorbike-ultra/)。V5.1 原始体素边长约 1.1842 厘米，来自站姿人物 180 厘米分成 152 层。各文件的后缀表示制作阶段。

| 场景 | 用途 | 随附数据 |
| --- | --- | --- |
| [V5.1-motorbike-ultra-source.blend](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-source.blend) | 可编辑的连续网格，用于重新体素化 | — |
| [V5.1-motorbike-ultra.blend](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra.blend) | 静态体素整车 | [体素数据](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra.npz) |
| [V5.1-motorbike-ultra-parts.blend](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-parts.blend) | 按运动部件切分并绑定骨骼 | [体素数据](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-parts.npz) |
| [V5.1-motorbike-ultra-motion.blend](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-motion.blend) | 单车动画，车轮转动、转向和侧倾 | [体素数据](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-motion.npz) |
| [V5.1-motorbike-ultra-ride.blend](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride.blend) | 加入 V5.1 骑手 | [体素数据](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride.npz) |
| [V5.1-motorbike-ultra-ride-materials.blend](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride-materials.blend) | 按部件设置材质，后续版本沿用这套骑姿和材质 | [体素数据](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride-materials.npz) |

[材质参数表](../../../assets/v5/motorbike-ultra/V5.1-motorbike-ultra-ride-materials.csv) · [V5.1 制作与重建方法](README.md) · [人物源网格](../../../assets/v2/ultra/V2-ultra.blend) · [人物骨骼和部件](../../../assets/v5/V5.1-parts.blend) · [人物体素数据](../../../assets/v5/V5.1-parts.npz)

## 其他摩托车分支

| 版本 | 位置 | 用途 |
| --- | --- | --- |
| [V5.1-motorbike](../motorbike/README.md) | `build/v5/motorbike/` | 早期独立单车。目录内有 `V5.1-motorbike-source.blend`、`V5.1-motorbike.blend` 和 `V5.1-motorbike-parts.blend`。这些本机构建文件由 Git 忽略，可以从 `src/v5/motorbike/` 重建。 |
| [V6.1.1](../../v6/ride/README.md) | [assets/v6/V6.1.1.blend](../../../assets/v6/V6.1.1.blend) | 从 [V6.1 人物](../../../assets/v6/V6.1-parts.blend) 制作的独立静态骑行场景，车体沿部件角度拼装，无骑行动画。 |

`assets/` 保存正式模型，`src/` 保存制作脚本，`docs/images/` 保存预览。除早期单车外，日常打开模型时优先使用 `assets/`，以免重建时覆盖对构建文件的手工修改。
