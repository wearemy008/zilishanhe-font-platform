"""make_overview.py —— 生成字族交付总览页 dist/index.html（单文件，内嵌子集字体）

    python tools/make_overview.py
"""
import base64
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'engine'))

from fontTools.ttLib import TTFont
from fontTools import subset

DIST = os.path.join(ROOT, 'dist')
FONTS = [
    ('beigu', 'Beigu-Display.ttf'),
    ('fangcun', 'Fangcun-Bold.ttf'),
    ('yunjian', 'Yunjian-Light.ttf'),
    ('xiefeng', 'Xiefeng-Italic.ttf'),
    ('jie', 'Jie-Outline.ttf'),
]

# 总览页里所有用自定义字体渲染的字（含标题、样字、序号字、印章字）
TEXTS = """
字里山河五款六个场景交付物使用规范碑骨方寸云笺斜锋界
一二三四五六七八九十款条场景汉字美学研究报告应用样张工程验收份
山河为骨方寸之间斜锋破阵故人设计中心一叶知秋长夜将尽战境新店开业
1957 0123456789
"""


def woff2_b64(path, chars):
    f = TTFont(path)
    opts = subset.Options()
    opts.flavor = 'woff2'
    opts.desubroutinize = False
    opts.drop_tables += ['GSUB', 'GPOS', 'GDEF', 'BASE', 'vhea', 'vmtx', 'VORG']
    opts.layout_features = []
    opts.name_IDs = ['*']
    opts.notdef_outline = True
    sub = subset.Subsetter(options=opts)
    sub.populate(text=chars)
    sub.subset(f)
    buf = io.BytesIO()
    f.save(buf)
    return base64.b64encode(buf.getvalue()).decode('ascii'), len(buf.getvalue())


def main():
    chars = ''.join(sorted(set(TEXTS)))
    faces = []
    for key, fn in FONTS:
        b64, n = woff2_b64(os.path.join(DIST, fn), chars)
        faces.append((key, b64))
        print('  %-18s %5.1f KB' % (fn, n / 1024))

    css = '\n'.join(
        "@font-face{font-family:'F_%s';src:url(data:font/woff2;base64,%s) format('woff2');"
        "font-display:block}" % (k, b) for k, b in faces)

    html = open(os.path.join(HERE, 'overview_tpl.html'), encoding='utf-8').read()
    html = html.replace('/*FONTCSS*/', css)
    for k, _ in faces:
        html = html.replace('{%s}' % k, 'F_%s' % k)
    out = os.path.join(DIST, 'index.html')
    open(out, 'w', encoding='utf-8').write(html)
    print('  -> %s  %.0f KB' % (out, os.path.getsize(out) / 1024))


if __name__ == '__main__':
    main()
