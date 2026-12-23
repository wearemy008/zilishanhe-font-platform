"""make_overview.py —— 生成交付总览页（内嵌三款字体，可离线打开）

    python tools/make_overview.py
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


def main():
    items = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'dist', '*.ttf'))):
        pid = os.path.basename(p).split('-')[0]
        preset = {}
        for pj in glob.glob(os.path.join(ROOT, 'presets', '*.json')):
            d = json.load(open(pj, encoding='utf-8'))
            if d.get('id') == pid:
                preset = d
        rep = {}
        rp = os.path.join(ROOT, 'dist', '%s-report.json' % pid)
        if os.path.exists(rp):
            rep = json.load(open(rp, encoding='utf-8'))
        qa = os.path.join(ROOT, 'dist', '%s-%s-QA.md' % (pid, preset.get('style', '')))
        qa_level = '—'
        if os.path.exists(qa):
            for line in open(qa, encoding='utf-8'):
                if line.startswith('结论'):
                    qa_level = line.split('**')[1] if '**' in line else '—'
        items.append(dict(pid=pid, preset=preset, rep=rep, qa=qa_level,
                          b64=woff2_b64(p), file=os.path.basename(p)))

    cards = []
    for i, it in enumerate(items):
        p = it['preset']
        cards.append("""
  <section class="face">
    <div class="head">
      <div>
        <div class="eyebrow">%(idx)02d · %(style)s · %(weight)s</div>
        <h2>%(cn)s</h2>
        <div class="en">%(en)s</div>
      </div>
      <div class="specs">
        <div><b>%(chars)s</b><span>字符</span></div>
        <div><b>%(kern)s</b><span>字偶</span></div>
        <div><b>%(stem)s</b><span>笔宽</span></div>
        <div><b>%(qa)s</b><span>验收</span></div>
      </div>
    </div>
    <div class="hero" style="font-family:'F%(i)d'">%(hero)s</div>
    <div class="line" style="font-family:'F%(i)d'">%(line)s</div>
    <div class="desc">%(concept)s</div>
    <div class="acts">
      <a href="specimen-%(pid)s.html">技术字样册 →</a>
      <span class="mono">dist/%(file)s</span>
    </div>
  </section>""" % dict(
            idx=i + 1, style=p.get('style', ''), weight=p.get('weight_class', ''),
            cn=p.get('family_cn', ''), en=p.get('family_en', ''), i=i,
            chars=it['rep'].get('chars', 0), kern=it['rep'].get('kerning_pairs', 0),
            stem=p.get('sv', ''), qa=it['qa'], hero=p.get('hero', 'Aa 1957'),
            line=p.get('sample', '1957 Design Center'),
            concept=p.get('concept', ''), pid=it['pid'], file=it['file']))

    faces = ''.join('@font-face{font-family:"F%d";src:url(data:font/woff2;base64,%s) format("woff2");font-display:block}\n'
                    % (i, it['b64']) for i, it in enumerate(items))

    html = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>1957 字体工坊 · 交付总览</title>
<style>
%(faces)s
:root{--bg:#F6F4F0;--ink:#131313;--muted:#79746E;--line:#E1DDD6;--accent:#B4402B}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased}
.wrap{max-width:1180px;margin:0 auto;padding:56px 40px 100px}
header.top{display:flex;justify-content:space-between;align-items:flex-end;
  border-bottom:1px solid var(--line);padding-bottom:22px;gap:30px;flex-wrap:wrap}
.eyebrow{font-size:11px;letter-spacing:.28em;text-transform:uppercase;color:var(--muted)}
h1{font-size:30px;margin:10px 0 0;font-weight:600;letter-spacing:-.01em}
.lead{max-width:520px;font-size:13.5px;line-height:1.85;color:var(--muted);margin:0}
.chain{display:flex;gap:8px;flex-wrap:wrap;margin:26px 0 44px;font-size:11.5px;color:var(--muted)}
.chain span{border:1px solid var(--line);border-radius:999px;padding:5px 12px;background:#fff}
.face{padding:44px 0;border-top:1px solid var(--line)}
.face .head{display:flex;justify-content:space-between;align-items:flex-start;gap:30px;flex-wrap:wrap}
h2{font-size:22px;margin:6px 0 2px;font-weight:600}
.en{font-size:12.5px;color:var(--muted);letter-spacing:.08em;text-transform:uppercase}
.specs{display:flex;gap:26px}
.specs div{text-align:right}
.specs b{display:block;font-size:17px;font-weight:600;font-variant-numeric:tabular-nums}
.specs span{font-size:10.5px;color:var(--muted);letter-spacing:.1em;text-transform:uppercase}
.hero{font-size:104px;line-height:.94;margin:30px 0 6px;letter-spacing:-.02em}
.line{font-size:22px;color:#2A2A2A;letter-spacing:.01em;margin-bottom:18px}
.desc{font-size:13px;line-height:1.8;color:var(--muted);max-width:560px}
.acts{margin-top:18px;display:flex;align-items:center;gap:22px;flex-wrap:wrap}
.acts a{color:var(--accent);text-decoration:none;font-size:13px;border-bottom:1px solid var(--accent)}
.mono{font-family:ui-monospace,SFMono-Regular,monospace;font-size:11.5px;color:var(--muted)}
.tools{margin-top:56px;border-top:1px solid var(--line);padding-top:36px}
.tools h3{font-size:11px;letter-spacing:.24em;text-transform:uppercase;color:var(--muted);
  margin:0 0 18px;font-weight:600}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px 18px 16px;
  text-decoration:none;color:inherit;display:block;transition:.15s}
.card:hover{border-color:var(--accent);transform:translateY(-1px)}
.card b{display:block;font-size:14px;margin-bottom:6px}
.card p{margin:0;font-size:12px;line-height:1.7;color:var(--muted)}
footer{margin-top:60px;padding-top:20px;border-top:1px solid var(--line);
  font-size:11.5px;color:var(--muted);display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}
</style></head>
<body><div class="wrap">
<header class="top">
  <div>
    <div class="eyebrow">1957 Type Workshop</div>
    <h1>字体工坊 · 交付总览</h1>
  </div>
  <p class="lead">一份规格 JSON 驱动轮廓引擎，长出可安装的 TTF；配套离线试排、工程验收与技术字样册。
  三个字重共用一套字形配方，只改笔宽、转角与圆角。</p>
</header>

<div class="chain">
  <span>规格 JSON</span><span>骨架 · 中心线+笔宽</span><span>描边 · 偏移+转角</span>
  <span>布尔 · 并/差/裁</span><span>TTF</span><span>验收</span><span>试排</span><span>字样册</span>
</div>

%(cards)s

<div class="tools">
  <h3>配套工具</h3>
  <div class="cards">
    <a class="card" href="proof.html"><b>离线试排页</b>
      <p>自由试排 / 网格校样 / 字偶对照 / 字号阶梯。内嵌三款字体，双击即可打开，不上传任何数据。</p></a>
    <a class="card" href="specimen-panshi.html"><b>技术字样册</b>
      <p>A4 横向，字符表、度量表、字号阶梯、字偶与应用样张。浏览器"打印为 PDF"即可交付。</p></a>
    <a class="card" href="../SKILL.md"><b>方法与参数手册</b>
      <p>七步流程、参数速查、光学审校清单，以及这套引擎踩过的八个坑。</p></a>
  </div>
</div>

<footer>
  <span>字体：1957 设计中心内部教学科研使用，商用需授权</span>
  <span>引擎：fontTools + skia-pathops + 自研描边</span>
</footer>
</div></body></html>""" % dict(faces=faces, cards=''.join(cards))
    out = os.path.join(ROOT, 'dist', 'index.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print('%s  %.0f KB' % (out, os.path.getsize(out) / 1024))


if __name__ == '__main__':
    main()
