# 1957 字体工坊

一套**参数化字体生成系统**：写一份规格 JSON，跑一条命令，得到可安装的 TTF，
外加离线试排工具、工程验收报告与技术字样册。

> 结果不是"一键出大师字库"。它把字体设计中机械、容易出错、必须反复核对的那部分
> ——轮廓闭合、度量对齐、字符覆盖、字距字偶、封装命名——交给程序；
> 把"这个字形对不对"留给人的眼睛。

## 快速开始

```bash
pip install fonttools brotli pillow skia-pathops

python make.py presets/panshi-block.json      # 生成 TTF
python tools/qa.py dist/panshi-Heavy.ttf      # 工程验收
python tools/make_proof.py                    # 试排页
python tools/make_specimen.py panshi          # 技术字样册
```

已生成的三款：

| 文件 | 中文名 | 字重 | 性格 | 用途 |
| --- | --- | --- | --- | --- |
| `dist/panshi-Heavy.ttf` | 1957 磐石 | Heavy | 厚重块面、长直边短转角 | 封面、标题、海报主视觉 |
| `dist/qingyuan-Light.ttf` | 1957 轻圆 | Light | 纤细几何、顺接转角 | 副标题、说明文字、留白型版式 |
| `dist/ruifeng-Bold.ttf` | 1957 锐锋 | Bold | 横向展开、直角切边 | 品牌标识、数字、展板 |

三款共用一套字形配方，只改参数；覆盖拉丁大小写、数字、常用标点与货币符号，共 103 字符。
数字等宽，字偶 82 对。

## 目录

```
font-forge/
├─ SKILL.md                 可复用的方法（七步流程 + 参数表 + 踩坑）
├─ make.py                  一条命令出字体
├─ presets/                 设计规格（这就是"源码"）
│   ├─ panshi-block.json
│   ├─ qingyuan-air.json
│   └─ ruifeng-edge.json
├─ engine/
│   ├─ geom.py              骨架描边：中心线 + 笔宽 → 轮廓
│   ├─ shapes.py            布尔运算（skia-pathops）
│   ├─ glyphs.py            103 个字符的参数化配方
│   ├─ build.py             TTF 组装：cmap/hmtx/kern/name/OS2
│   └─ render.py            字体渲染成图（目检用）
├─ tools/
│   ├─ qa.py                工程验收（真实文件回读）
│   ├─ make_proof.py        离线试排页（单文件、内嵌字体）
│   ├─ make_specimen.py     技术字样册（A4，可打印 PDF）
│   └─ cjk_derive.py        中文窄体衍生（开源骨架路线）
├─ dist/                    交付物
├─ out/                     过程图（预览、诊断）
└─ docs/                    设计规范模板、参数手册
```

## 一张图看懂原理

```
规格 JSON ──► 骨架(中心线+笔宽倍数) ──► 描边(偏移+转角) ──► 布尔(并/差/裁)
                                                              │
                                                    ┌─────────┴─────────┐
                                              黑 + 洞 = 字形轮廓      字符配方 _A _a _g…
                                                    │
                                              组装 TTF ──► 验收 ──► 试排 ──► 字样册
```

每个字都是**几何构造**，不是画出来的位图：
`O` = 外圆角矩形 − 内圆角矩形；`n` = 竖笔 + 四分之一椭圆肩 + 平顶；
`A` = 显式多边形 + 横笔 + 三角字腔。改 `sv` 从 150 到 40，整套字从 Heavy 变 Light。

## 怎么改出自己的一套

1. 复制一份 `presets/panshi-block.json`，改 `id` / `family_en` / `family_cn` / `style`
2. 调三个数：`sv`（笔宽）、`corner`（转角）、`ro`（圆角）——性格就定了
3. `python make.py presets/你的.json`
4. 看 `out/xxx-preview.png`，逐字对照 `SKILL.md` 第五节的审校清单
5. 不满意的字，去 `engine/glyphs.py` 找对应的 `_x` 函数改坐标

## 已知限制

- 轮廓只含直线段（圆弧按弦高误差 0.4 单位采样），文件小、渲染稳，但不是贝塞尔曲线
- 不支持可变字体、彩色字体、上下文替代
- 中文只做"开源骨架衍生"，不做逐字原创
- 逐字审美需要人工完成；本系统给的是结构正确的初稿与完整的验收工具链

## 许可

字体文件：1957 设计中心内部教学科研使用，商用需授权（见 presets 里的 `license` 字段）。
引擎代码：可自由修改。第三方依赖各自遵循其许可。
