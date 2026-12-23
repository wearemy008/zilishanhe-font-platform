"""make_proof.py —— 生成「试排样」校样册 dist/proof.html

    python tools/make_proof.py

字符集直接从模板里抽取（所有中文 + 完整 ASCII），保证页面里任何一处
用自定义字体渲染的字都不会掉回系统字。
"""
import base64
import io
import os
import re
import string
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


def collect_chars(html):
    """模板里出现的所有中文 + 完整 ASCII 可打印字符"""
    cjk = set(re.findall(r'[\u3400-\u9fff\u3000-\u303f\uff00-\uffef]', html))
    return ''.join(sorted(cjk)) + ''.join(c for c in string.printable if c.isprintable())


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
    src = open(os.path.join(HERE, 'proof_tpl.html'), encoding='utf-8').read()
    chars = collect_chars(src)
    print('  字符集 %d 个字位' % len(chars))

    faces = []
    for key, fn in FONTS:
        b64, n = woff2_b64(os.path.join(DIST, fn), chars)
        faces.append((key, b64))
        print('  %-18s %5.1f KB' % (fn, n / 1024))

    css = '\n'.join(
        "@font-face{font-family:'F_%s';src:url(data:font/woff2;base64,%s) format('woff2');"
        "font-display:block}" % (k, b) for k, b in faces)

    html = src.replace('/*FONTCSS*/', css)
    for k, _ in faces:
        html = html.replace('{%s}' % k, 'F_%s' % k)

    out = os.path.join(DIST, 'proof.html')
    open(out, 'w', encoding='utf-8').write(html)
    print('  -> %s  %.0f KB' % (out, os.path.getsize(out) / 1024))


if __name__ == '__main__':
    main()
