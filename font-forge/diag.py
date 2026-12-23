"""diag.py —— 逐字放大诊断（直接渲染真实字体）

    python diag.py A B C ...        PRESET=xxx 指定预设
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'engine'))

from PIL import Image, ImageDraw, ImageFont


def main():
    preset = os.environ.get('PRESET', 'panshi-block')
    STYLE = os.environ.get('STYLE', 'Heavy')
    ttf = os.path.join(HERE, 'dist', preset.split('-')[0] + '-' + STYLE + '.ttf')
    chars = sys.argv[1:] or list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
    size = 190
    cell = 230
    cols = min(7, len(chars))
    rows = (len(chars) + cols - 1) // cols
    im = Image.new('RGB', (cols * cell, rows * cell), 'white')
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(ttf, size)
    lab = ImageFont.load_default()
    for i, ch in enumerate(chars):
        cx = (i % cols) * cell
        cy = (i // cols) * cell
        d.rectangle([cx, cy, cx + cell - 1, cy + cell - 1], outline=(232, 232, 236))
        base = cy + cell - 44
        d.line([cx, base, cx + cell, base], fill=(225, 100, 100), width=1)
        d.text((cx + 8, cy + 6), ch, fill=(160, 160, 170), font=lab)
        d.text((cx + cell / 2, base), ch, font=font, fill=(26, 26, 30), anchor='ms')
    out = os.path.join(HERE, 'out', 'diag.png')
    im.save(out)
    print(out, im.size)


if __name__ == '__main__':
    main()
