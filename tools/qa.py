"""qa.py —— 中文字族工程验收（回读真实字体）

    python tools/qa.py dist/Beigu-Display.ttf
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'engine'))

from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen

RES = []


def add(level, name, detail=''):
    RES.append((level, name, detail))


def run(path):
    RES.clear()
    f = TTFont(path)
    cmap = f.getBestCmap()
    hmtx = f['hmtx'].metrics
    gs = f.getGlyphSet()
    cjk = [cp for cp in cmap if 0x3400 <= cp <= 0x9FFF]
    latin = [cp for cp in cmap if cp < 0x3000]

    need = ['head', 'hhea', 'maxp', 'cmap', 'glyf', 'hmtx', 'name', 'OS/2', 'post']
    miss = [t for t in need if t not in f]
    add('PASS' if not miss else 'FAIL', '必需表', '齐全' if not miss else '缺 ' + ','.join(miss))
    add('INFO', '表数量', '%d 张' % len(f.keys()))

    nm = f['name']
    fam = nm.getDebugName(1) or ''
    sub = nm.getDebugName(2) or ''
    lic = nm.getDebugName(13) or ''
    add('PASS' if '1957' in fam and 'OFL' in lic else 'WARN', '命名与许可',
        '%s / %s；%s' % (fam, sub, '含 OFL 声明' if 'OFL' in lic else '缺许可声明'))

    add('PASS' if len(cjk) >= 3700 else 'FAIL', '汉字覆盖', '%d 个码位' % len(cjk))
    add('INFO', '其他码位', '%d 个（西文/数字/标点）' % len(latin))

    upm = f['head'].unitsPerEm
    add('INFO', 'UPM', str(upm))

    # 步进：汉字应全为 1000（等宽密排）
    bad_adv = [cp for cp in cjk if hmtx.get(cmap[cp], (0, 0))[0] != upm]
    add('PASS' if not bad_adv else 'WARN', '汉字步进',
        '全部 %d' % upm if not bad_adv else '%d 个不等于 %d' % (len(bad_adv), upm))

    # 空字形
    empty = []
    for cp in cjk:
        g = gs[cmap[cp]]
        bp = BoundsPen(gs)
        g.draw(bp)
        if bp.bounds is None:
            empty.append(cp)
    add('PASS' if not empty else 'FAIL', '空字形', '无' if not empty else '%d 个空' % len(empty))

    # 越界（字面框 0..1000 允许 ±40 溢出）
    over = []
    maxpt = 0
    for cp in cjk[:1200]:
        g = gs[cmap[cp]]
        bp = BoundsPen(gs)
        g.draw(bp)
        if bp.bounds is None:
            continue
        x0, y0, x1, y1 = bp.bounds
        if x0 < -60 or x1 > upm + 60 or y0 < -260 or y1 > upm + 40:
            over.append((chr(cp), [round(v) for v in bp.bounds]))
    add('PASS' if not over else 'WARN', '轮廓越界（抽检 1200 字）',
        '无' if not over else '%d 个越界：%s' % (len(over), over[:4]))

    # 轮廓点规模
    for cp in cjk[:400]:
        g = f['glyf'][cmap[cp]]
        n = len(g.getCoordinates(f['glyf'])[0]) if g.numberOfContours > 0 else 0
        maxpt = max(maxpt, n)
    add('INFO', '单字点数上限', '%d（前 400 字抽检）' % maxpt)

    add('INFO', '文件体积', '%.2f MB' % (os.path.getsize(path) / 1024 / 1024))
    return RES


def main():
    path = sys.argv[1]
    rows = run(path)
    print('# 验收报告 · %s\n' % os.path.basename(path))
    bad = [r for r in rows if r[0] == 'FAIL']
    print('结论：**%s**\n' % ('通过' if not bad else '不通过'))
    print('| 检查项 | 结果 | 说明 |')
    print('| --- | --- | --- |')
    for lv, name, d in rows:
        print('| %s | %s | %s |' % (name, lv, d))
    md = os.path.splitext(path)[0] + '-QA.md'
    if '--write' in sys.argv:
        with open(md, 'w', encoding='utf-8') as fp:
            fp.write('# 验收报告 · %s\n\n结论：**%s**\n\n' % (
                os.path.basename(path), '通过' if not bad else '不通过'))
            fp.write('| 检查项 | 结果 | 说明 |\n| --- | --- | --- |\n')
            for lv, name, d in rows:
                fp.write('| %s | %s | %s |\n' % (name, lv, d))
        print('\n-> ' + md)


if __name__ == '__main__':
    main()
