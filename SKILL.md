---
name: cjk-forge
description: 从 OFL 开源骨架参数化派生中文字族并输出可安装 TTF。当任务涉及"做一套中文字/字体设计/品牌标准字/招牌字库/中文衍生字体/加载字体做样张"时使用。含 skia-pathops 形态学改造全套踩坑与九项字体工程验收。
---

# cjk-forge · 中文字族参数化生成

一句话：**合规骨架 → 静态实例 → 形态学改造 → 组装 TTF → 九项验收 → 样张与报告**。

## 何时用

- 要给一个品牌/机构做「标准字」「招牌字」「片名专用字」
- 要把现有开源中文字改造成另一种性格（更粗、更瘦、更圆、镂空、倾斜、截锋）
- 要产出可安装、可交付客户、可商用的 TTF（而不是只做几张图）

**不要用**：只做一次性的字标字形（直接矢量化画更快）；需要完整 6763+ 字且要求字字精修的项目（工程量大，需人工介入）。

## 标准流程

1. **确定性格**：先问 3 件事 —— 用在哪（招牌/包装/影视/游戏/正文）、要多粗、要不要特殊处理（镂空/倾斜/圆角）。性格定不下来就别开参数。
2. **选源**：`sans` 走 Noto Sans SC，`serif` 走 Noto Serif SC，`src_weight` 100–900。细字用 Serif 打底才有横细竖粗的基因。
3. **调参**：先 `--test` 只渲 140 个样例字，快速看效果，改 `presets/*.json`。
4. **全量**：`python make.py presets/xxx.json`（3755 字）；需要二级字加 `--level 2`。
5. **验收**：`python tools/qa.py dist/xxx.ttf --write`，九项必须「通过」。
6. **应用**：`python tools/make_samples.py` 出六场景样张，逐屏截图目检。
7. **交付**：README 里写清参数表、使用规范（最小尺寸/字距/搭配）、OFL 合规声明。

## 核心公式：方向相关粗细

```python
# weight_modulate(path, k, r, m)
path = path.transform(1/k, 0, 0, m, 0, 0)     # 压 x、放 y
path = dilate(path, r)                        # 各向同性膨胀
path = path.transform(k, 0, 0, 1/m, 0, 0)     # 还原
# 净效果：竖 +2kr，横 +2r/m
```

`k=1.0` 即等粗（黑体基因）；`k=2.6, m=4.0` 可得到近似宋体的横细竖粗对比。

## skia-pathops 八个坑（全部实测踩过）

1. **`Path.stroke()` 是就地修改，返回 `None`**。想做"复制一份再描边"，必须先 `q.addPath(path)` 再 `q.stroke(...)`。
2. **`Path.transform()` 返回新 Path，不就地**。所有 `path.transform(...)` 必须写成 `path = path.transform(...)`，否则字形毫无变化 —— 这个 bug 表现为「跑完流程出图和原字一模一样」，极难从报错发现。
3. **圆角描边产生 CONIC 段**，后续 `op()` 抛 `UnsupportedVerbError: CONIC`。描边后立刻 `q.convertConicsToQuads(0.25)`。
4. **`LineCap` / `LineJoin` 枚举未导出**，只能传 int：cap `butt=0, round=1, square=2`；join `miter=0, round=1, bevel=2`。传字符串报 `TypeError: an integer is required`。
5. **`pathops.op(a, b, op, out)` 签名不接受关键字**。正确写法：`pathops.op(a, b, operator, fix_winding=True, clockwise=True)`，返回新 Path。
6. **`transform()` 要解包 6 个位置参数**：`path.transform(sx, 0, 0, sy, tx, ty)`。传矩阵元组会报 `'float' object is not iterable`。
7. **变量字体实例化前必须建目录**：`instantiateVariableFont` 写缓存路径前 `os.makedirs(..., exist_ok=True)`，否则 `FileNotFoundError`。
8. **不搬 GSUB/GPOS**：显示字体只留 `cmap/glyf/hmtx/name/OS2/post/head/hhea/maxp`。搬了会把源字体的特性表带进来，在缺字时产生意外的连字行为。

## 参数经验值

| 目标 | k | m | grow | 其他 |
|---|---|---|---|---|
| 招牌（碑刻感） | 2.6 | 4.0 | 8 | `cut 2.5`, `width .86` |
| 包装（等粗圆润） | 1.0 | 1.0 | 5 | `soften 12` |
| 画册（宋体细横） | — | — | — | `src_kind serif, weight 300, width 1.04` |
| 游戏（速度感） | 1.8 | 2.4 | 6 | `slant 8`, `cut 3.0` |
| 影视副标（镂空） | 1.0 | 1.0 | 5 | `hollow 18`，**别叠 k/m** |

镂空字特别提醒：`k`/`m` 各向异性会把字面撑到 1500+ 宽，镂空内缝被自己填死，字族格子里看起来就是一个黑方块。要镂空就老老实实 `k=1, m=1`。

## 验收九项（`tools/qa.py`）

必需表齐全 / 表数量 / 命名与 OFL 声明 / 汉字覆盖 ≥3700 / 其他码位 / UPM=1000 / 汉字步进全 1000 / 无空字形 / 轮廓越界抽检 / 单字点数上限 / 体积。

**越界**是最容易被忽略的一项：膨胀或倾斜会把字形推出 em 框，在排版时表现为字与字粘连或裁切。`ops.py` 里 `refit` 负责把字面拉回网格。

## 合规（不可省）

- 源必须是 OFL / Apache 等允许衍生的许可，**绝不碰商业字库字形**。
- 衍生必须**改名**，`name` 表写入原许可与来源声明，`achVendID` 换成自家标识。
- 对外文档写明：派生自 Noto Sans SC / Noto Serif SC（SIL OFL 1.1），已改名并保留声明。

## 诚实边界

引擎保证结构正确（能装、能排、能出片），不保证审美。字写得好不好，仍要人看。
参数能生一百个变体，选哪一个 —— 是设计师的活，不是脚本的活。
