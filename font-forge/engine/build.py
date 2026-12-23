"""build.py —— 规格 JSON → 可安装字体

用法:
    python engine/build.py presets/xxx.json
"""
import json
import os
import sys
import math
import datetime

sys.path.insert(0, os.path.dirname(__file__))

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools import subset

import geom
import shapes
import glyphs as GL
from glyphs import Spec, draw, GLYPHS, width_of


ROUND_LEFT = set('OCGQSUDocegs03689')
DIAG_LEFT = set('AVWYvwxyAKMN47')


def _bbox(contours):
    xs = [p[0] for c in contours for p in c]
    ys = [p[1] for c in contours for p in c]
    return min(xs), min(ys), max(xs), max(ys)


def _offset(contours, dx, dy=0.0):
    return [[(p[0] + dx, p[1] + dy) for p in c] for c in contours]


def build_font(spec, chars, family, style, meta=None):
    meta = meta or {}
    bs = max(0.42 * spec.sv, 26)          # 直边边距
    br = bs * 0.72                        # 圆边边距
    bd = bs * 0.60                        # 斜边边距

    glyph_data = {}
    for ch in chars:
        cs = draw(ch, spec)
        if not cs:
            glyph_data[ch] = dict(contours=[], adv=int(round(width_of(ch, spec) + 2 * bs)),
                                  lsb=int(round(bs)), aw=0)
            continue
        x0, y0, x1, y1 = _bbox(cs)
        cs = _offset(cs, -x0)             # 墨迹左缘归零
        w = x1 - x0
        if ch in ROUND_LEFT:
            l = br
        elif ch in DIAG_LEFT:
            l = bd
        else:
            l = bs
        r = l
        if ch in 'ilI':
            l = r = bs * 0.9
        adv = w + l + r
        glyph_data[ch] = dict(contours=cs, adv=int(round(adv)),
                              lsb=int(round(l)), aw=int(round(w)))

    # 数字等宽
    digits = [c for c in chars if c.isdigit() and len(glyph_data[c]['contours'])]
    if digits:
        advs = [glyph_data[c]['adv'] for c in digits]
        target = max(advs)
        for c in digits:
            g = glyph_data[c]
            extra = target - g['aw']
            g['lsb'] = int(round(extra / 2))
            g['adv'] = target

    # 变位后重新落位
    for ch, g in glyph_data.items():
        g['contours'] = _offset(g['contours'], g['lsb'])

    return glyph_data


def make_ttf(glyph_data, spec, family, style, meta=None):
    meta = meta or {}
    order = ['.notdef'] + list(glyph_data.keys())
    names = {}
    cmap = {}
    for ch in order:
        if ch == '.notdef':
            names[ch] = '.notdef'
            continue
        names[ch] = 'space' if ch == ' ' else 'uni%04X' % ord(ch)
        cmap[ord(ch)] = names[ch]

    fb = FontBuilder(spec.upm, isTTF=True)
    fb.setupGlyphOrder([names[c] for c in order])
    fb.setupCharacterMap(cmap)

    ttglyphs = {}
    metrics = {}
    for ch in order:
        gname = names[ch]
        pen = TTGlyphPen(None)
        if ch != '.notdef' and ch in glyph_data:
            gd = glyph_data[ch]
            for c in gd['contours']:
                if len(c) < 3:
                    continue
                pen.moveTo((round(c[0][0]), round(c[0][1])))
                for p in c[1:]:
                    pen.lineTo((round(p[0]), round(p[1])))
                pen.closePath()
            metrics[gname] = (gd['adv'], gd['lsb'])
        else:
            metrics[gname] = (spec.sv * 3, 0)
        ttglyphs[gname] = pen.glyph()

    fb.setupGlyf(ttglyphs)
    fb.setupHorizontalMetrics(metrics)
    asc = spec.asc + int(meta.get('typo_extra', 0))
    desc = spec.desc
    fb.setupHorizontalHeader(ascent=int(round(spec.asc)), descent=int(round(desc)),
                             lineGap=int(round((spec.upm - (spec.asc - spec.desc)) * 0.15)))
    fb.setupNameTable({
        'familyName': family,
        'styleName': style,
        'uniqueFontIdentifier': '%s-%s' % (family, style),
        'fullName': '%s %s' % (family, style),
        'psName': ('%s-%s' % (family, style)).replace(' ', ''),
        'version': meta.get('version', 'Version 1.000'),
        'copyright': meta.get('copyright',
                              'Copyright (c) %d 1957 Design Center. All rights reserved.' % datetime.date.today().year),
        'manufacturer': meta.get('foundry', '1957 Design Center'),
        'designer': meta.get('designer', ''),
        'licenseDescription': meta.get('license',
                                       'Free for personal and academic use; commercial use requires permission from the copyright holder.'),
        'sampleText': meta.get('sample', 'Hamburgefonstiv 1957'),
        'typographicFamily': family,
        'typographicSubfamily': style,
    })
    fb.setupOS2(
        sTypoAscender=int(round(spec.asc)),
        sTypoDescender=int(round(desc)),
        sTypoLineGap=int(round((spec.upm - (spec.asc - desc)) * 0.15)),
        usWinAscent=int(round(spec.asc)),
        usWinDescent=int(round(-desc)),
        sxHeight=int(round(spec.xh)),
        sCapHeight=int(round(spec.cap)),
        usWeightClass=int(meta.get('weight_class',
                                   min(900, max(100, round(spec.sv / 150 * 800 / 50) * 50)))),
        fsType=0,
    )
    fb.setupPost()
    return fb.font, names


def ink_profile(contours, bands):
    """返回每个高度带的 (minx, maxx)，无墨迹为 None"""
    prof = []
    for (ya, yb) in bands:
        xs = []
        for c in contours:
            n = len(c)
            for i in range(n):
                p, q = c[i], c[(i + 1) % n]
                for yy in (ya, yb):
                    if (p[1] - yy) * (q[1] - yy) <= 0 and abs(q[1] - p[1]) > 1e-9:
                        t = (yy - p[1]) / (q[1] - p[1])
                        xs.append(p[0] + (q[0] - p[0]) * t)
                for pt in (p,):
                    if ya <= pt[1] <= yb:
                        xs.append(pt[0])
        if xs:
            prof.append((min(xs), max(xs)))
        else:
            prof.append(None)
    return prof


def compute_kerning(glyph_data, spec, bands_n=42):
    chars = [c for c in glyph_data if glyph_data[c]['contours']]
    y0 = min(spec.desc, -200)
    y1 = spec.asc
    bands = [(y0 + (y1 - y0) * i / bands_n, y0 + (y1 - y0) * (i + 1) / bands_n)
             for i in range(bands_n)]
    prof = {c: ink_profile(glyph_data[c]['contours'], bands) for c in chars}
    bs = max(0.42 * spec.sv, 26)
    target = 1.15 * bs
    kern = {}
    for a in chars:
        pa = prof[a]
        for b in chars:
            if a == b:
                continue
            pb = prof[b]
            l_a = glyph_data[a]['lsb']
            l_b = glyph_data[b]['lsb']
            adv_a = glyph_data[a]['adv']
            min_gap = None
            for i in range(bands_n):
                if pa[i] is None or pb[i] is None:
                    continue
                gap = (adv_a + pb[i][0]) - pa[i][1]
                if min_gap is None or gap < min_gap:
                    min_gap = gap
            if min_gap is None:
                continue
            # 只做"碰撞保护"：两字已经贴太近时略微推开，
            # 真正的收紧由 KERN_CLASS 的设计类表负责（斜笔无法用水平间距推导）
            if min_gap < 0.26 * bs:
                kern[(a, b)] = int(round(0.30 * bs - min_gap))
    return kern


KERN_CLASS = {
    # 右侧窄、上部有横臂的字，与圆形字左缘相靠
    ('T', 'o'): -0.26, ('T', 'a'): -0.26, ('T', 'e'): -0.26, ('T', 'u'): -0.22,
    ('T', 'y'): -0.16, ('T', 'w'): -0.18, ('T', 'c'): -0.24, ('T', 's'): -0.24,
    ('T', 'g'): -0.20, ('T', 'q'): -0.20, ('T', 'd'): -0.16, ('T', '.'): -0.30,
    ('T', ','): -0.30, ('T', 'i'): -0.10, ('T', 'r'): -0.20,
    ('Y', 'o'): -0.26, ('Y', 'a'): -0.28, ('Y', 'e'): -0.26, ('Y', 'u'): -0.22,
    ('Y', 'c'): -0.24, ('Y', 's'): -0.22, ('Y', '.'): -0.34, ('Y', ','): -0.34,
    ('Y', 'A'): -0.20, ('Y', 'g'): -0.18,
    ('A', 'V'): -0.12, ('A', 'W'): -0.10, ('A', 'Y'): -0.14, ('A', 'T'): -0.16,
    ('A', 'v'): -0.12, ('A', 'w'): -0.10, ('A', 'y'): -0.12, ('A', 'o'): -0.06,
    ('V', 'o'): -0.24, ('V', 'e'): -0.22, ('V', 'a'): -0.22, ('V', 'u'): -0.18,
    ('V', '.'): -0.34, ('V', ','): -0.34, ('V', 'A'): -0.14,
    ('W', 'o'): -0.20, ('W', 'e'): -0.18, ('W', 'a'): -0.20, ('W', '.'): -0.30,
    ('L', 'T'): -0.22, ('L', 'V'): -0.22, ('L', 'Y'): -0.26, ('L', 'y'): -0.20,
    ('L', 'o'): -0.06,
    ('P', 'o'): -0.12, ('P', 'e'): -0.10, ('P', 'a'): -0.10, ('P', '.'): -0.22,
    ('P', ','): -0.24,
    ('F', 'o'): -0.12, ('F', 'a'): -0.10, ('F', 'e'): -0.10, ('F', '.'): -0.22,
    ('R', 'o'): -0.10, ('R', 'e'): -0.10, ('R', 'a'): -0.08, ('R', '.'): -0.18,
    ('K', 'o'): -0.10, ('K', 'e'): -0.10, ('K', 'a'): -0.10, ('K', 'v'): -0.10,
    ('r', '.'): -0.24, ('r', ','): -0.26, ('r', 'a'): 0.0,
    ('f', "'"): 0.10, ('f', '"'): 0.10,
    ('v', '.'): -0.16, ('v', ','): -0.18, ('w', '.'): -0.14, ('w', ','): -0.16,
    ('y', '.'): -0.16, ('y', ','): -0.18,
    ('1', '.'): -0.20, ('1', ','): -0.22,
    ('7', '.'): -0.24, ('7', ','): -0.26,
    ('6', '.'): -0.08, ('9', '.'): -0.08,
}


def add_kerning(fb_font, names, base_kern, spec):
    from fontTools.ttLib import newTable
    pairs = {}
    for (a, b), v in base_kern.items():
        pairs[(a, b)] = v
    for (a, b), f in KERN_CLASS.items():
        if a not in names or b not in names:
            continue
        v = int(round(f * spec.sv))
        key = (a, b)
        # 与自动结果取较紧者（不叠加）
        if key in pairs:
            pairs[key] = min(pairs[key], v) if v < 0 else pairs[key] + v
        else:
            pairs[key] = v
    fmt_pairs = []
    for (a, b), v in pairs.items():
        if abs(v) < 2:
            continue
        fmt_pairs.append(((names[a], names[b]), v))
    if not fmt_pairs:
        return 0
    kern = newTable('kern')
    kern.version = 0
    sub = newTable('kern')
    from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0
    st = KernTable_format_0()
    st.coverage = 1
    st.version = 0
    st.format = 0
    st.kernTable = {k: v for k, v in fmt_pairs}
    kern.kernTables = [st]
    fb_font['kern'] = kern
    return len(fmt_pairs)


def write_font(path, glyphs_data, spec, family, style, meta):
    font, names = make_ttf(glyphs_data, spec, family, style, meta)
    base_kern = compute_kerning(glyphs_data, spec)
    n_kern = add_kerning(font, names, base_kern, spec)
    font.save(path)
    return names, n_kern


def load_spec(path):
    with open(path, 'r', encoding='utf-8') as f:
        d = json.load(f)
    float_keys = {'upm', 'cap', 'xh', 'asc', 'desc', 'sv', 'sh', 'sd', 'rc', 'os',
                  'corner', 'wscale', 'ri_min', 'ro'}
    kw = {k: v for k, v in d.items() if k in float_keys}
    return Spec(**kw), d
