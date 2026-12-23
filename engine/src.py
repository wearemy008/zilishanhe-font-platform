"""src.py —— 读取 OFL 开源中文骨架字库（Noto Sans/Serif SC 变量字体）

合规要点：
  * 源字体为 SIL Open Font License 1.1，允许修改与再分发（含商用），
    但衍生字体**必须改名**、不得使用原 Reserved Font Name（Noto / Source Han），
    并保留原版权与许可声明。
  * 本模块只做"读取骨架"，不做字形原创，衍生的原创部分在 ops/design 里。
"""
import os

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

CANDIDATES = {
    'sans': [
        r'C:\Windows\Fonts\NotoSansSC-VF.ttf',
        r'C:\Windows\Fonts\SourceHanSansSC-VF.ttf',
    ],
    'serif': [
        r'C:\Windows\Fonts\NotoSerifSC-VF.ttf',
        r'C:\Windows\Fonts\SourceHanSerifSC-VF.ttf',
    ],
}


def find_source(kind='sans'):
    for p in CANDIDATES[kind]:
        if os.path.exists(p):
            return p
    raise FileNotFoundError('找不到 %s 的 OFL 骨架字体，请先安装 Noto Sans/Serif SC' % kind)


def open_static(kind='sans', weight=700, cache=None):
    """取可变字体的静态实例（按 wght 轴），并缓存到本地，避免每次都实例化。"""
    path = find_source(kind)
    if cache and os.path.exists(cache):
        return TTFont(cache, lazy=False)
    f = TTFont(path)
    if 'fvar' in f:
        axes = {a.axisTag: a for a in f['fvar'].axes}
        w = max(axes['wght'].minValue, min(axes['wght'].maxValue, weight))
        f = instantiateVariableFont(f, {'wght': w}, inplace=False, updateFontNames=False)
    if cache:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        f.save(cache)
    return f


def gb2312_chars(level=1):
    """GB2312 汉字（一级 3755 / 二级 3008）。按区位枚举，无需外部字表。"""
    out = []
    if level >= 1:
        for hi in range(0xB0, 0xD8):
            for lo in range(0xA1, 0xFF):
                try:
                    out.append(bytes([hi, lo]).decode('gb2312'))
                except UnicodeDecodeError:
                    pass
    if level >= 2:
        for hi in range(0xD8, 0xF8):
            for lo in range(0xA1, 0xFF):
                try:
                    out.append(bytes([hi, lo]).decode('gb2312'))
                except UnicodeDecodeError:
                    pass
    return out


PUNCT = ('，。、；：？！“”‘’（）《》〈〉【】—…·「」『』〔〕～￥％＋－×÷＝'
         '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
         ' .,;:?!()[]{}<>/\\|@#$%^&*-_=+~`\'"')


def charset(level=1, extra=''):
    cs = gb2312_chars(level) + list(PUNCT) + list(extra)
    seen, out = set(), []
    for ch in cs:
        if ch not in seen:
            seen.add(ch)
            out.append(ch)
    return out
