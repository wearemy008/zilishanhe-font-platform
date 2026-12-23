"""make.py —— 一条命令产出整套交付物

    python make.py presets/panshi-block.json
"""
import os
import sys
import json
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'engine'))

import build as B
import glyphs as GL

CHARSET = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    'abcdefghijklmnopqrstuvwxyz'
    '0123456789'
    ' .,:;!?-_()[]{}/\\|*+=<>\'"#$%&@^~`\u00b0\u2022\u2026'
    '\u2013\u2014\u00ab\u00bb\u20ac\u00a5\u00a3\u00b1\u00d7\u00f7'
)


def main():
    preset_path = sys.argv[1]
    spec, meta = B.load_spec(preset_path)
    family = '%s %s' % (meta['family_en'], meta['style'])
    pid = meta['id']
    chars = [c for c in CHARSET if c in GL.GLYPHS]

    data = B.build_font(spec, chars, meta['family_en'], meta['style'], meta)
    out_dir = os.path.join(HERE, 'dist')
    os.makedirs(out_dir, exist_ok=True)
    ttf = os.path.join(out_dir, '%s-%s.ttf' % (pid, meta['style']))
    names, n_kern = B.write_font(ttf, data, spec, meta['family_en'], meta['style'], meta)
    print('TTF  %s' % ttf)
    print('字符 %d  字偶 %d' % (len(names) - 1, n_kern))

    # 报告
    total_pts = sum(len(c) for g in data.values() for c in g['contours'])
    rep = {
        'font': family,
        'file': os.path.basename(ttf),
        'chars': len(names) - 1,
        'points': total_pts,
        'kerning_pairs': n_kern,
        'size_kb': round(os.path.getsize(ttf) / 1024, 1),
        'spec': {k: v for k, v in meta.items() if k in
                 ('sv', 'sh', 'cap', 'xh', 'desc', 'corner', 'wscale', 'rc')},
    }
    rp = os.path.join(out_dir, '%s-report.json' % pid)
    with open(rp, 'w', encoding='utf-8') as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    print(json.dumps(rep, ensure_ascii=False, indent=2))

    # 预览图
    png = os.path.join(HERE, 'out', '%s-preview.png' % pid)
    subprocess.run([sys.executable, os.path.join(HERE, 'engine', 'render.py'),
                    ttf, png, '--grid'], check=False)
    return ttf


if __name__ == '__main__':
    main()
