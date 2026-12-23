"""make_specimen.py —— 生成技术字样册（A4 横向，可直接打印成 PDF）

    python tools/make_specimen.py panshi
"""
import base64
import glob
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'engine'))

from fontTools.ttLib import TTFont


def woff2_b64(path):
    f = TTFont(path)
    buf = io.BytesIO()
    f.flavor = 'woff2'
    f.save(buf)
    return base64.b64encode(buf.getvalue()).decode('ascii')


def metrics_of(path):
    f = TTFont(path)
    os2, hhea = f['OS/2'], f['hhea']
    glyf = f['glyf']
    cmap = f.getBestCmap()
    out = dict(upm=f['head'].unitsPerEm, cap=getattr(os2, 'sCapHeight', 700),
               xh=getattr(os2, 'sxHeight', 500), asc=hhea.ascent, desc=hhea.descent,
               weight=os2.usWeightClass)
    if ord('H') in cmap:
        g = glyf[cmap[ord('H')]]
        out['stem'] = g.xMax - g.xMin if g.xMin == 0 else None
    # 竖笔宽：用 I 的宽度
    if ord('I') in cmap:
        g = glyf[cmap[ord('I')]]
        out['stem'] = g.xMax - g.xMin
    if ord('H') in cmap:
        g = glyf[cmap[ord('H')]]
        out['Hw'] = g.xMax - g.xMin
    if ord('O') in cmap:
        g = glyf[cmap[ord('O')]]
        out['Ow'] = g.xMax - g.xMin
    return out


def kern_pairs(path, n=24):
    f = TTFont(path)
    if 'kern' not in f or not f['kern'].kernTables:
        return []
    kt = f['kern'].kernTables[0].kernTable
    rev = {}
    for g in f.getGlyphOrder():
        if g.startswith('uni'):
            try:
                rev[g] = chr(int(g[3:], 16))
            except ValueError:
                pass
        elif g == 'space':
            rev[g] = ' '
    out = []
    for (a, b), v in sorted(kt.items(), key=lambda kv: kv[1])[:n]:
        if a in rev and b in rev:
            out.append((rev[a], rev[b], v))
    return out


def build(pid):
    ttf = None
    for p in glob.glob(os.path.join(ROOT, 'dist', '*.ttf')):
        if os.path.basename(p).startswith(pid):
            ttf = p
    if not ttf:
        raise SystemExit('找不到 %s 的字体文件' % pid)
    base = os.path.basename(ttf).split('.')[0]
    preset = None
    for pj in glob.glob(os.path.join(ROOT, 'presets', '*.json')):
        d = json.load(open(pj, encoding='utf-8'))
        if d.get('id') == pid:
            preset = d
    m = metrics_of(ttf)
    rep = {}
    rp = os.path.join(ROOT, 'dist', '%s-report.json' % pid)
    if os.path.exists(rp):
        rep = json.load(open(rp, encoding='utf-8'))
    kern = kern_pairs(ttf)
    chars = ('ABCDEFGHIJKLMNOPQRSTUVWXYZ'
             'abcdefghijklmnopqrstuvwxyz'
             '0123456789.,:;!?-_()[]{}/\\|*+=<>\'"#$%&@^~`°•…–—«»€¥£±×÷')

    b64 = woff2_b64(ttf)
    fam = "SP"
    rows = [chars[i:i + 12] for i in range(0, len(chars), 12)]
    glyph_rows = ''.join(
        '<div class="grow">%s</div>' % ''.join('<span class="gc">%s</span>' % c for c in r)
        for r in rows)
    krows = ''.join(
        '<div class="kw"><span class="kp">%s%s</span><span class="kv">%+d</span></div>' % (a, b, v)
        for a, b, v in kern)

    html = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>%(full)s · 技术字样册</title>
<style>
@page{size:A4 landscape;margin:0}
:root{--ink:#111;--muted:#6E6A66;--line:#DCD8D2;--accent:#B4402B}
*{box-sizing:border-box}
body{margin:0;background:#EDEBE7;color:var(--ink);
  font-family:-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.page{width:297mm;height:210mm;background:#fff;margin:0 auto 10mm;position:relative;
  padding:16mm 18mm;overflow:hidden;page-break-after:always}
.page:last-child{page-break-after:auto}
@media print{body{background:#fff}.page{margin:0;box-shadow:none}}
h1,h2,h3{margin:0;font-weight:400}
.spec{font-family:"%(fam)s";color:var(--ink)}
.eyebrow{font-size:8.5pt;letter-spacing:.32em;text-transform:uppercase;color:var(--muted)}
.rule{height:1px;background:var(--line);margin:6mm 0}
.cover .big{font-family:"%(fam)s";font-size:150pt;line-height:.86;letter-spacing:-.02em}
.cover .sub{font-family:"%(fam)s";font-size:22pt;margin-top:4mm;color:#333}
.cover .meta{position:absolute;right:18mm;bottom:16mm;text-align:right;
  font-size:9pt;color:var(--muted);line-height:1.9}
.cover .meta b{color:var(--ink);font-weight:600}
h2{font-size:10pt;letter-spacing:.26em;text-transform:uppercase;color:var(--muted);
  margin-bottom:8mm}
.grow{display:flex;flex-wrap:nowrap;gap:0;border-bottom:1px solid var(--line)}
.gc{font-family:"%(fam)s";font-size:26pt;width:8.33%%;text-align:center;
  line-height:1.45;border-right:1px solid #F2F0EC}
.gc:last-child{border-right:0}
.kw{display:inline-flex;flex-direction:column;align-items:center;width:20mm;
  margin:0 2mm 5mm 0;border-bottom:1px solid var(--line)}
.kp{font-family:"%(fam)s";font-size:30pt;line-height:1.25}
.kv{font-family:ui-monospace,monospace;font-size:7pt;color:var(--muted);margin-bottom:2mm}
.ramp .r{display:flex;align-items:baseline;gap:8mm;border-bottom:1px solid #F2F0EC;padding:1.2mm 0}
.ramp .s{font-family:ui-monospace,monospace;font-size:8pt;color:var(--muted);width:9mm;flex:none}
.ramp .t{font-family:"%(fam)s";white-space:nowrap}
.metrics{display:grid;grid-template-columns:1fr 1fr;gap:12mm}
table{border-collapse:collapse;font-size:10pt;width:100%%}
td{padding:2.4mm 0;border-bottom:1px solid var(--line)}
td:last-child{text-align:right;font-variant-numeric:tabular-nums}
.howl{display:flex;align-items:flex-end;gap:6mm;margin-top:4mm}
.howl div{background:#111}
.howlab{font-size:8pt;color:var(--muted);margin-top:2mm;text-align:center}
.app-h{font-family:"%(fam)s";font-size:54pt;line-height:.95;letter-spacing:-.01em}
.app-body{font-family:"%(fam)s";font-size:10.5pt;line-height:1.55;column-count:2;
  column-gap:12mm;margin-top:8mm;color:#222}
.app-num{font-family:"%(fam)s";font-size:40pt;letter-spacing:-.01em}
.two{display:grid;grid-template-columns:1.15fr .85fr;gap:14mm}
.foot{position:absolute;left:18mm;right:18mm;bottom:8mm;display:flex;
  justify-content:space-between;font-size:7.5pt;color:var(--muted)}
</style></head><body>

<section class="page cover">
  <div class="eyebrow">1957 Type Workshop · 技术字样册</div>
  <div class="rule" style="margin:10mm 0 0"></div>
  <div class="big" style="margin-top:12mm">%(aa)s</div>
  <div class="sub">%(full)s</div>
  <div class="sub" style="font-size:13pt;color:#555;margin-top:2mm">%(cn)s · %(style)s</div>
  <div style="margin-top:14mm;max-width:150mm;font-size:10pt;line-height:1.8;color:#444">
    %(concept)s
  </div>
  <div class="meta">
    字符数 <b>%(chars)d</b><br>
    字偶对 <b>%(kern)d</b><br>
    UPM <b>%(upm)d</b><br>
    %(version)s
  </div>
  <div class="foot"><span>1957 Design Center</span><span>%(date)s</span></div>
</section>

<section class="page">
  <h2>字符集 Character Set</h2>
  %(glyph_rows)s
  <div class="foot"><span>%(full)s</span><span>共 %(chars)d 字符</span></div>
</section>

<section class="page">
  <h2>度量与骨架 Metrics</h2>
  <div class="two">
    <div>
      <table>
        <tr><td>大写字高 Cap height</td><td>%(cap)d</td></tr>
        <tr><td>小写字高 x-height</td><td>%(xh)d</td></tr>
        <tr><td>上伸部 Ascender</td><td>%(asc)d</td></tr>
        <tr><td>下伸部 Descender</td><td>%(desc)d</td></tr>
        <tr><td>竖笔 Stem（I 宽）</td><td>%(stem)d</td></tr>
        <tr><td>H 字面宽</td><td>%(Hw)d</td></tr>
        <tr><td>O 字面宽</td><td>%(Ow)d</td></tr>
        <tr><td>O 上下越界 Overshoot</td><td>%(os)d</td></tr>
        <tr><td>字重级 usWeightClass</td><td>%(weight)d</td></tr>
      </table>
      <div style="margin-top:10mm;font-size:9pt;color:#555;line-height:1.75">
        笔宽与字高之比 %(ratio)s；字腔留白按"外圆内方"处理：外转角收圆、内转角留锐，
        使厚重块面在缩小后仍能分辨。数字采用等宽占位，便于价格、日期与编号对齐。
      </div>
    </div>
    <div>
      <div class="spec" style="font-size:120pt;line-height:.8;text-align:center">Hx</div>
      <div style="margin-top:6mm;display:flex;justify-content:center;gap:10mm">
        <div style="text-align:center">
          <div class="spec" style="font-size:52pt;line-height:1">O</div>
          <div class="howlab">外圆内方</div>
        </div>
        <div style="text-align:center">
          <div class="spec" style="font-size:52pt;line-height:1">g</div>
          <div class="howlab">单层字腔</div>
        </div>
        <div style="text-align:center">
          <div class="spec" style="font-size:52pt;line-height:1">5</div>
          <div class="howlab">等宽数字</div>
        </div>
      </div>
    </div>
  </div>
  <div class="foot"><span>%(full)s</span><span>度量表</span></div>
</section>

<section class="page ramp">
  <h2>字号阶梯 Size Ramp</h2>
  <div class="r"><div class="s">96</div><div class="t" style="font-size:96pt">Handgloves</div></div>
  <div class="r"><div class="s">72</div><div class="t" style="font-size:72pt">Handgloves 1957</div></div>
  <div class="r"><div class="s">56</div><div class="t" style="font-size:56pt">Handgloves 1957 设计</div></div>
  <div class="r"><div class="s">42</div><div class="t" style="font-size:42pt">Handgloves 1957 设计中心</div></div>
  <div class="r"><div class="s">30</div><div class="t" style="font-size:30pt">Handgloves 1957 设计中心 · 视觉传达</div></div>
  <div class="r"><div class="s">22</div><div class="t" style="font-size:22pt">Handgloves 1957 设计中心 · 视觉传达与公共艺术</div></div>
  <div class="r"><div class="s">16</div><div class="t" style="font-size:16pt">Handgloves 1957 设计中心 · 视觉传达与公共艺术方向</div></div>
  <div class="r"><div class="s">12</div><div class="t" style="font-size:12pt">Handgloves 1957 设计中心 · 视觉传达与公共艺术方向 · 环境设计 · 数字媒体</div></div>
  <div style="margin-top:8mm;font-size:9pt;color:#555">
    粗笔画在小字号下容易粘连，需在 12—16pt 区间单独检查字腔与字距；
    标题字号可启用更紧的字距，正文不建议负字距。
  </div>
  <div class="foot"><span>%(full)s</span><span>字号阶梯</span></div>
</section>

<section class="page">
  <h2>字偶 Kerning</h2>
  <div>%(krows)s</div>
  <div style="margin-top:6mm;font-size:9pt;color:#555;max-width:170mm">
    字偶只处理"结构上必然需要收紧"的组合（斜笔、横臂、圆字左缘），
    普通直边组合依靠边距本身解决，避免全量字偶把排版压死。
  </div>
  <div class="foot"><span>%(full)s</span><span>字偶对照</span></div>
</section>

<section class="page">
  <h2>应用样张 Application</h2>
  <div class="app-h">设计的<br>判断力</div>
  <div class="app-body">
    字体不是装饰，是判断的载体。一套字长成什么样，取决于设计者对比例、留白与
    重心的判断，而不是工具的默认值。标题需要力量，正文需要呼吸，数字需要秩序——
    同一套字要在三种需求之间找到共同的结构。
    <br><br>
    The quick brown fox jumps over the lazy dog. 0123456789.
    Pack my box with five dozen liquor jugs.
  </div>
  <div style="margin-top:6mm"><span class="app-num">1957 — 2026</span></div>
  <div class="foot"><span>%(full)s</span><span>样张</span></div>
</section>

<section class="page">
  <h2>版本与许可 Colophon</h2>
  <div style="font-size:10pt;line-height:2;max-width:180mm">
    <b>字体名称</b>　%(full)s（%(cn)s）<br>
    <b>字重</b>　%(style)s<br>
    <b>文件</b>　%(file)s<br>
    <b>字符 / 字偶</b>　%(chars)d 字符 · %(kern)d 对<br>
    <b>版权</b>　%(copyright)s<br>
    <b>许可</b>　%(license)s<br>
    <b>制作</b>　1957 设计中心 AI 工作室，参数化轮廓引擎生成 + 人工逐字审校
  </div>
  <div class="rule" style="margin:10mm 0"></div>
  <div style="font-size:9pt;color:#555;line-height:1.9;max-width:190mm">
    本册由字体文件本身生成：字符表、度量、字号阶梯与字偶全部读取自 %(file)s，
    与发布版本同源。字形由参数（笔宽、字高、转角、圆角、字宽）驱动，
    调整参数即可派生新字重，但每一档都需要重新做光学审校。
  </div>
  <div class="foot"><span>1957 Design Center</span><span>%(date)s</span></div>
</section>
</body></html>""" % dict(
        full=base.replace('-', ' '), aa='Aa',
        cn=preset.get('family_cn', ''), style=preset.get('style', ''),
        concept=preset.get('concept', ''), chars=rep.get('chars', 0),
        kern=rep.get('kerning_pairs', 0), upm=m['upm'], fam=fam,
        version='Version 1.000', date='2026', glyph_rows=glyph_rows, krows=krows,
        cap=m['cap'], xh=m['xh'], asc=m['asc'], desc=m['desc'],
        stem=m.get('stem') or 0, Hw=m.get('Hw') or 0, Ow=m.get('Ow') or 0,
        os=preset.get('os', 0), weight=m['weight'],
        ratio='%.1f%%' % ((m.get('stem') or 0) / m['xh'] * 100),
        file=os.path.basename(ttf),
        copyright=preset.get('copyright', ''),
        license=preset.get('license', ''),
    )
    # 内嵌字体
    html = html.replace('<style>',
        '<style>@font-face{font-family:"SP";src:url(data:font/woff2;base64,%s) format("woff2")}</style><style>' % b64)
    out = os.path.join(ROOT, 'dist', 'specimen-%s.html' % pid)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print('%s  %.0f KB' % (out, os.path.getsize(out) / 1024))


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else 'panshi')
