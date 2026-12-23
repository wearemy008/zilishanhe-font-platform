"""make_samples.py —— 生成六大场景应用样张（单文件 HTML，内嵌字体子集）

    python tools/make_samples.py
"""
import base64
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'engine'))

from fontTools.ttLib import TTFont
from fontTools import subset

DIST = os.path.join(ROOT, 'dist')
FONTS = [
    ('beigu', 'Beigu-Display.ttf', '碑骨'),
    ('fangcun', 'Fangcun-Bold.ttf', '方寸'),
    ('yunjian', 'Yunjian-Light.ttf', '云笺'),
    ('xiefeng', 'Xiefeng-Italic.ttf', '斜锋'),
    ('jie', 'Jie-Outline.ttf', '界'),
]

TEXTS = """
1957 设计中心 AI 设计工作室 文创 空间 影像 以字为骨 以墨为韵 一方一字 皆有山河
山河印 一叶知秋 茶 净含量 100g 中国 武汉 生产 保质期 十八个月
长夜将尽 山河故人 2026 全国公映 导演 摄影 美术 出品 电影 片名 字幕
战境 破阵 关卡 生命 伤害 攻击 防御 装备 技能 冷却 连击 排行榜 开始 继续 退出
汉字美学研究展 字里山河 前言 策展 学术主持 开幕 2026 12 20 武汉 美术馆 一层 展厅
永龙福书中美设招牌春夏秋冬风山水墨纸砚诗书礼乐仁义智信
店铺 营业 时间 上午 十点 至 晚上 十一 欢迎 光临 新店 开业 咖啡 面包 花艺 书店
包装 品牌 商业 设计 招牌 影视 游戏 画册 海报 标准字 字库 家族
0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz
，。、；：？！“”‘’（）《》【】—…·／｜
"""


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
    chars = ''.join(sorted(set(TEXTS)))
    faces = []
    for key, fn, zh in FONTS:
        b64, n = woff2_b64(os.path.join(DIST, fn), chars)
        faces.append((key, zh, b64))
        print('  %-8s %5.1f KB' % (zh, n / 1024))

    css = '\n'.join(
        "@font-face{font-family:'F_%s';src:url(data:font/woff2;base64,%s) format('woff2');"
        "font-display:block}" % (k, b) for k, _, b in faces)
    fam = {k: "F_%s" % k for k, _, _ in faces}

    html = open(os.path.join(HERE, 'samples_tpl.html'), encoding='utf-8').read()
    html = html.replace('/*FONTCSS*/', css)
    for k in fam:
        html = html.replace('{%s}' % k, fam[k])
    out = os.path.join(DIST, 'samples.html')
    open(out, 'w', encoding='utf-8').write(html)
    print('  -> %s  %.0f KB' % (out, os.path.getsize(out) / 1024))


if __name__ == '__main__':
    main()
