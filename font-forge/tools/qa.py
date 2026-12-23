"""qa.py —— 工程验收（真实字体回读，不看源数据）

    python tools/qa.py dist/panshi-Heavy.ttf
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'engine'))

from fontTools.ttLib import TTFont
import geom

RESULT = []


def add(level, name, detail=''):
    RESULT.append(dict(level=level, name=name, detail=detail))


def area(pts):
    return geom.signed_area(pts)


def run(path, spec=None):
    RESULT.clear()
    f = TTFont(path)
    upm = f['head'].unitsPerEm
    glyf = f['glyf']
    hmtx = f['hmtx']
    cmap = f.getBestCmap()
    order = f.getGlyphOrder()

    # 1 表完整性
    need = ['cmap', 'glyf', 'hmtx', 'head', 'hhea', 'maxp', 'name', 'OS/2', 'post']
    miss = [t for t in need if t not in f]
    add('FAIL' if miss else 'PASS', '必需表齐全', ','.join(miss) or '全部存在')

    # 2 命名
    fam = f['name'].getDebugName(1) or ''
    sub = f['name'].getDebugName(2) or ''
    ps = f['name'].getDebugName(6) or ''
    add('PASS' if fam and sub and ps else 'FAIL', '命名表', '%s / %s / %s' % (fam, sub, ps))
    lic = f['name'].getDebugName(13) or ''
    add('PASS' if lic else 'WARN', '许可说明', (lic[:40] + '…') if len(lic) > 40 else lic or '缺失')

    # 3 字符覆盖
    n_cmap = len(cmap)
    add('PASS' if n_cmap >= 90 else 'WARN', '字符映射', '%d 个码位' % n_cmap)

    # 4 轮廓健康
    bad, empty, total_pts, max_pts = [], 0, 0, 0
    min_area = 1e9
    for g in order:
        gl = glyf[g]
        if gl.numberOfContours == 0:
            if g != 'space':
                empty += 1
            continue
        co = gl.getCoordinates(glyf)[0]
        ends = gl.endPtsOfContours
        start = 0
        pts_all = []
        for e in ends:
            pts = list(co[start:e + 1])
            pts_all.extend(pts)
            if len(pts) < 3:
                bad.append('%s 轮廓点过少(%d)' % (g, len(pts)))
            else:
                a = abs(area([(p[0], p[1]) for p in pts]))
                if a < 0.5:
                    bad.append('%s 零面积轮廓' % g)
                min_area = min(min_area, a)
            start = e + 1
        total_pts += len(pts_all)
        max_pts = max(max_pts, len(pts_all))
        for p in pts_all:
            if abs(p[0]) > 1600 or abs(p[1]) > 1600:
                bad.append('%s 坐标越界 %s' % (g, p))
                break
    add('FAIL' if bad else 'PASS', '轮廓几何',
        '%d 点，单字最多 %d 点；%s' % (total_pts, max_pts, '；'.join(bad[:4]) if bad else '无退化'))
    add('WARN' if empty > 1 else 'PASS', '空字形', '%d 个（space 除外）' % empty)

    # 5 度量对齐
    esp = {}
    for ch, key in [('H', 'cap'), ('x', 'xh'), ('O', 'cap')]:
        if ord(ch) in cmap:
            gl = glyf[cmap[ord(ch)]]
            if gl.numberOfContours:
                esp[ch] = (gl.yMin, gl.yMax)
    if spec:
        ok = True
        d = []
        if 'H' in esp:
            d.append('H顶部 %d / 目标 %d' % (esp['H'][1], spec['cap']))
            ok &= abs(esp['H'][1] - spec['cap']) <= 6
        if 'x' in esp:
            d.append('x顶部 %d / 目标 %d' % (esp['x'][1], spec['xh']))
            ok &= abs(esp['x'][1] - spec['xh']) <= 6
        if 'O' in esp:
            d.append('O 超界 %+d' % (esp['O'][1] - spec['cap']))
        add('PASS' if ok else 'WARN', '度量对齐', '，'.join(d))
    else:
        add('INFO', '度量实测', '，'.join('%s %s' % (k, v) for k, v in esp.items()))

    # 6 字距
    nk = 0
    pair_val = {}
    if 'kern' in f and f['kern'].kernTables:
        kt = f['kern'].kernTables[0].kernTable
        nk = len(kt)
        for (a, b), v in kt.items():
            pair_val[(a, b)] = v
    add('PASS' if nk >= 20 else 'WARN', '字偶表', '%d 对' % nk)

    def gname(ch):
        return cmap.get(ord(ch))

    probes = [('A', 'V'), ('T', 'o'), ('Y', 'o'), ('L', 'T'), ('H', 'H')]
    rows = []
    for a, b in probes:
        ga, gb = gname(a), gname(b)
        v = pair_val.get((ga, gb))
        rows.append('%s%s=%s' % (a, b, v if v is not None else '·'))
    av = pair_val.get((gname('A'), gname('V')))
    ok = (av is None) or av < 0
    add('PASS' if ok else 'FAIL', '字偶抽检', ' '.join(rows))

    # 7 步进宽度
    advs = [hmtx[n][0] for n in order if n != '.notdef']
    zero = [n for n in order if n != '.notdef' and hmtx[n][0] <= 0]
    add('FAIL' if zero else 'PASS', '步进宽度',
        '%d..%d，零宽 %d 个' % (min(advs), max(advs), len(zero)))

    # 8 文件
    add('INFO', '文件体积', '%.1f KB' % (os.path.getsize(path) / 1024))
    add('INFO', 'UPM', str(upm))

    # 汇总
    rank = {'FAIL': 3, 'WARN': 2, 'PASS': 1, 'INFO': 0}
    worst = max(RESULT, key=lambda r: rank[r['level']])
    return worst['level'], RESULT


def report(path, spec=None, out_md=None):
    level, rows = run(path, spec)
    name = os.path.basename(path)
    lines = ['# 验收报告 · %s' % name, '',
             '结论：**%s**' % {'PASS': '通过', 'WARN': '有需要人工确认的项',
                              'FAIL': '存在必须修复的问题'}[level], '',
             '| 检查项 | 结果 | 说明 |', '| --- | --- | --- |']
    for r in rows:
        lines.append('| %s | %s | %s |' % (r['name'], r['level'], r['detail'].replace('|', '/')))
    md = '\n'.join(lines) + '\n'
    if out_md:
        with open(out_md, 'w', encoding='utf-8') as fh:
            fh.write(md)
    return level, md


if __name__ == '__main__':
    import build as B
    ttf = sys.argv[1]
    spec = None
    pid = os.path.basename(ttf).split('-')[0]
    for pj in os.listdir(os.path.join(ROOT, 'presets')):
        d = json.load(open(os.path.join(ROOT, 'presets', pj), encoding='utf-8'))
        if d.get('id') == pid:
            spec = d
    lvl, md = report(ttf, spec, os.path.splitext(ttf)[0] + '-QA.md')
    print(md)
