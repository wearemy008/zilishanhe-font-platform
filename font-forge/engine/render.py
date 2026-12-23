"""render.py —— 把字体渲染成图，用于目视审查

    python engine/render.py <ttf> <out.png> [preset.json]
"""
import sys
import os

from PIL import Image, ImageDraw, ImageFont


def render(ttf_path, out_png, lines=None, size=96, grid=False, chars=None):
    lines = lines or [
        'HAMBURGEFONSTIV',
        'ABCDEFGHIJKLM',
        'NOPQRSTUVWXYZ',
        'abcdefghijklm',
        'nopqrstuvwxyz',
        '0123456789 &@%$#',
        'The quick brown fox jumps',
        'over the lazy dog. 1957',
    ]
    pad = 40
    imgs = []
    fonts = {}
    for sz in (size, int(size * 0.62), int(size * 0.42)):
        fonts[sz] = ImageFont.truetype(ttf_path, sz)
        h = int(sz * 1.6)
        w = 1600
        im = Image.new('RGB', (w, h * len(lines) + pad * 2), 'white')
        d = ImageDraw.Draw(im)
        y = pad
        for ln in lines:
            d.text((pad, y), ln, font=fonts[sz], fill=(20, 20, 20))
            y += h
        imgs.append(im)

    if grid and chars:
        cols = 8
        cell_w, cell_h = 268, 300
        rows = (len(chars) + cols - 1) // cols
        canvas_w = cols * cell_w
        im = Image.new('RGB', (canvas_w, rows * cell_h), 'white')
        d = ImageDraw.Draw(im)
        f_big = ImageFont.truetype(ttf_path, 168)
        f_lab = ImageFont.truetype(ttf_path, 26)
        for i, ch in enumerate(chars):
            cx = (i % cols) * cell_w
            cy = (i // cols) * cell_h
            d.rectangle([cx, cy, cx + cell_w - 1, cy + cell_h - 1], outline=(228, 228, 232))
            base = cy + cell_h - 54
            d.line([cx, base, cx + cell_w, base], fill=(210, 70, 70), width=1)
            d.line([cx, base - 168, cx + cell_w, base - 168], fill=(120, 160, 220), width=1)
            d.text((cx + 16, cy + 8), ch, font=f_lab, fill=(160, 160, 168))
            bb = d.textbbox((0, 0), ch, font=f_big, anchor='ls')
            d.text((cx + cell_w / 2, base), ch, font=f_big, fill=(24, 24, 26), anchor='ms')
        imgs.append(im)

    total_h = sum(i.height for i in imgs)
    width = max(i.width for i in imgs)
    out = Image.new('RGB', (width, total_h), 'white')
    y = 0
    for i in imgs:
        out.paste(i, (0, y))
        y += i.height
    out.save(out_png)
    print(out_png, out.size)


if __name__ == '__main__':
    ttf = sys.argv[1]
    png = sys.argv[2]
    grid = '--grid' in sys.argv
    chars = None
    if grid:
        chars = ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
                 '0123456789.,:;!?-_()[]{}/*+=\'"%$#@&')
    render(ttf, png, grid=grid, chars=chars)
