"""build.py —— 组装中文衍生字体（TTF）

要点：
  * 只保留 cmap / glyf / hmtx / name / OS2 / post / head / hhea / maxp，
    不搬运源字体的 GSUB/GPOS（显示字体不需要复杂排版特性，体积也小一半）。
  * name 表写入衍生说明与 OFL 声明，满足许可证"改名 + 保留声明"的要求。
  * 全角汉字统一 1000 步进，保证密排；标点与西文沿用源字体步进。
"""
import os
import sys

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import src as SRC
import ops as OPS

OFL_NOTICE = (
    'Copyright 2026 1957 Design Center. '
    'Derived from Noto Sans SC (Copyright Google Inc.), '
    'licensed under the SIL Open Font License, Version 1.1. '
    'This derivative is renamed as required by the OFL and is also '
    'distributed under the SIL Open Font License, Version 1.1.'
)
OFL_URL = 'https://scripts.sil.org/OFL'


def is_cjk(cp):
    return (0x3400 <= cp <= 0x9FFF) or (0xF900 <= cp <= 0xFAFF) or (0x20000 <= cp <= 0x2FFFF)


def build(spec, out_path, charsets, source_weight=None, verbose=True):
    weight = source_weight or spec['src_weight']
    cache = os.path.join(HERE, 'out', '_src_%s_%d.ttf' % (spec.get('src_kind', 'sans'), weight))
    f = SRC.open_static(spec.get('src_kind', 'sans'), weight, cache=cache)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    src_hmtx = f['hmtx'].metrics

    cjk_spec = spec['cjk']
    lat_spec = spec.get('lat', {})

    order, glyphs, metrics, cmap_out = ['.notdef'], {'.notdef': TTGlyphPen(None).glyph()}, {}, {}
    seen = set()
    t_cjk = t_lat = 0
    for ch in charsets:
        cp = ord(ch)
        name = cmap.get(cp)
        if not name or name in seen:
            continue
        seen.add(name)
        gname = 'uni%04X' % cp
        try:
            p = OPS.glyph_to_path(gs[name], gs)
        except Exception as e:
            print('skip', ch, e)
            continue
        use = cjk_spec if is_cjk(cp) else (lat_spec or {})
        if use:
            try:
                p = OPS.transform(p, use)
            except Exception as e:
                print('xfail', ch, e)
                continue
        try:
            g = OPS.path_to_glyph(p, gs)
        except Exception as e:
            print('gfail', ch, e)
            continue
        adv = src_hmtx.get(name, (1000, 0))[0]
        if is_cjk(cp):
            adv = 1000
        glyphs[gname] = g
        metrics[gname] = (adv, 0)
        cmap_out[cp] = gname
        order.append(gname)
        if is_cjk(cp):
            t_cjk += 1
        else:
            t_lat += 1

    metrics['.notdef'] = (500, 0)
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap_out)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    asc, desc = 880, -120
    fb.setupHorizontalHeader(ascent=asc, descent=desc, lineGap=0)
    meta = spec['meta']
    fb.setupNameTable({
        'familyName': meta['family'],
        'styleName': meta['style'],
        'uniqueFontIdentifier': '%s;%s;2026' % (meta['family'], meta['style']),
        'fullName': '%s %s' % (meta['family'], meta['style']),
        'version': 'Version 1.000',
        'copyright': OFL_NOTICE,
        'licenseDescription': OFL_NOTICE,
        'licenseInfoURL': OFL_URL,
        'designer': '1957 Design Center AI Studio',
        'manufacturer': '1957 Design Center',
        'sampleText': '1957 设计中心 中国最美汉字',
    })
    fb.setupOS2(sTypoAscender=asc, sTypoDescender=desc, sTypoLineGap=0,
                usWinAscent=asc, usWinDescent=-desc,
                sxHeight=int(spec.get('xheight', 500)), sCapHeight=int(spec.get('capheight', 700)),
                achVendID='1957', fsType=0,
                ulUnicodeRange1=0x80000001, ulCodePageRange1=0x00000001 | (1 << 18))
    fb.setupPost()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fb.save(out_path)
    if verbose:
        kb = os.path.getsize(out_path) / 1024
        print('  %s  %.1f KB  汉字 %d / 西文符号 %d' % (os.path.basename(out_path), kb, t_cjk, t_lat))
    return out_path
