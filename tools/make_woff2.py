"""make_woff2.py —— 把 dist/ 的 5 款 TTF 转成全字符 WOFF2（供造字台按需加载）

    python tools/make_woff2.py

不做子集：造字台要能排任意汉字，必须保留全部 3755 字。
WOFF2 约为 TTF 的 40–60%，一个款首次加载几百 KB，之后走浏览器缓存。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))

from fontTools.ttLib import TTFont

DIST = os.path.join(ROOT, 'dist')
OUT = os.path.join(DIST, 'woff2')
FONTS = [
    'Beigu-Display.ttf',
    'Fangcun-Bold.ttf',
    'Yunjian-Light.ttf',
    'Xiefeng-Italic.ttf',
    'Jie-Outline.ttf',
]


def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for fn in FONTS:
        src = os.path.join(DIST, fn)
        dst = os.path.join(OUT, fn.replace('.ttf', '.woff2'))
        f = TTFont(src)
        f.flavor = 'woff2'
        f.save(dst)
        a, b = os.path.getsize(src), os.path.getsize(dst)
        total += b
        print('  %-22s %6.2f MB → %6.2f MB（%.0f%%）' % (fn, a / 1e6, b / 1e6, b / a * 100))
    print('  合计 %.2f MB' % (total / 1e6))


if __name__ == '__main__':
    main()
