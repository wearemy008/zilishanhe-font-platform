"""make_handbook.py —— 生成汉字美学研究报告（单文件 HTML，内嵌字体子集）"""
import base64
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'engine'))

from fontTools.ttLib import TTFont
from fontTools import subset
from make_samples import FONTS, DIST

TEXT = ('永龙福書山水和界中美设计中心汉字之美结体笔形视错觉书体基因'
        '招牌包装影视游戏画册商业品牌方寸云笺碑骨斜锋横细竖粗中宫'
        'abcdABCD0123456789')


def main():
    chars = ''.join(sorted(set(TEXT)))
    css = []
    fam = {}
    for key, fn, zh in FONTS:
        f = TTFont(os.path.join(DIST, fn))
        o = subset.Options(); o.flavor = 'woff2'; o.layout_features = []
        o.drop_tables += ['GSUB', 'GPOS', 'GDEF', 'BASE', 'vhea', 'vmtx', 'VORG']
        sub = subset.Subsetter(options=o); sub.populate(text=chars); sub.subset(f)
        buf = io.BytesIO(); f.save(buf)
        b = base64.b64encode(buf.getvalue()).decode()
        css.append("@font-face{font-family:'F_%s';src:url(data:font/woff2;base64,%s) "
                   "format('woff2');font-display:block}" % (key, b))
        fam[key] = 'F_%s' % key
    html = open(os.path.join(HERE, 'handbook_tpl.html'), encoding='utf-8').read()
    html = html.replace('/*FONTCSS*/', '\n'.join(css))
    for k, v in fam.items():
        html = html.replace('{%s}' % k, v)
    out = os.path.join(DIST, 'handbook.html')
    open(out, 'w', encoding='utf-8').write(html)
    print(' ->', out, os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__':
    main()
