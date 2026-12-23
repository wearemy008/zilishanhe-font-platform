"""ops.py —— 汉字轮廓的参数化算子

一条字形改造流水线：
    glyf 轮廓 ──draw──> pathops.Path（二次曲线原样保留）
        │
        ├─ 1 坐标系变换：字面率 / 宽窄 / 重心
        ├─ 2 粗细调制：各向异性膨胀（横细竖粗）
        ├─ 3 表面处理：硬朗化（miter）或圆角化（closing with round）
        └─ 4 回写 glyf（cubic → quad 由 Cu2QuPen 负责）

为什么不直接改轮廓点：
    汉字笔画数是 1~30 笔，逐点改写无法保证"横细竖粗"这类**方向相关的粗细**；
    而形态学（膨胀/腐蚀）是各向同性的，只要先在坐标轴上做压缩，
    就能把"各向同性"变成"方向相关的粗细差"——这是本引擎的核心技巧。
"""
import math

import pathops
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)

# skia 的 LineCap / LineJoin 枚举（pathops 没导出常量，只能传 int）
CAP = {'butt': 0, 'round': 1, 'square': 2}
JOIN = {'miter': 0, 'round': 1, 'bevel': 2}


# ------------------------------------------------------------------ 基础
def glyph_to_path(glyph, glyph_set):
    p = pathops.Path()
    glyph.draw(p.getPen(glyph_set))
    return p


def path_to_glyph(path, glyph_set, max_err=0.6):
    tt = TTGlyphPen(glyph_set)
    path.draw(Cu2QuPen(tt, max_err, reverse_direction=False))
    return tt.glyph()


def _op(a, b, operator):
    # skia 的 fillType 用非零绕向；clockwise=True 让外轮廓顺时针（TrueType 约定）
    return pathops.op(a, b, operator, fix_winding=True, clockwise=True)


def union(a, b):
    return _op(a, b, pathops.PathOp.UNION)


def diff(a, b):
    return _op(a, b, pathops.PathOp.DIFFERENCE)


def _stroke_copy(path, width, join, miter_limit):
    # skia 的 Path.stroke() 是就地修改（返回 None），所以必须先复制
    q = pathops.Path()
    q.addPath(path)
    q.stroke(width, CAP['butt'], JOIN[join], miter_limit)
    # Skia 的圆角描边会产生 CONIC 段，pathops 的绕向计算不支持，先转二次
    q.convertConicsToQuads(0.25)
    return q


def dilate(path, r, join='miter', miter_limit=6.0):
    if r <= 0:
        return path
    return union(path, _stroke_copy(path, 2 * r, join, miter_limit))


def erode(path, r, join='miter', miter_limit=6.0):
    if r <= 0:
        return path
    return diff(path, _stroke_copy(path, 2 * r, join, miter_limit))


# ------------------------------------------------------------------ 变换
def apply(path, matrix):
    return path.transform(*matrix)


def scale_about(path, sx, sy, cx=500.0, cy=500.0):
    # 注意：skia 的 transform 是「返回新 Path」，原对象不变，必须接返回值
    return path.transform(sx, 0.0, 0.0, sy, cx - sx * cx, cy - sy * cy)


def shift(path, dx, dy):
    return path.transform(1.0, 0.0, 0.0, 1.0, dx, dy)


# ------------------------------------------------------------------ 主流水线
def refit(path, params):
    """字面率 + 宽窄 + 重心
    face    : 字身框内缩放（1.0 = 原字面率，0.94 = 略微收缩留白）
    width   : 横向比例（<1 窄长，>1 扁宽）
    dy      : 重心上下位移（px，正为上）
    """
    sx = params.get('width', 1.0) * params.get('face', 1.0)
    sy = params.get('face', 1.0)
    path = scale_about(path, sx, sy, 500.0, params.get('cy', 460.0))
    if params.get('dy'):
        path = shift(path, 0.0, params['dy'])
    return path


def weight_modulate(path, k=1.0, r=0.0, m=1.0, join='miter'):
    """各向异性膨胀：竖画加 2kr，横画加 2r/m
    k : 竖向增益（压 x 轴 → 膨胀 → 还原，竖画被放大 k 倍增长）
    m : 横向抑制（压 y 轴 → 膨胀 → 还原，横画增长被压到 1/m）
    r : 膨胀半径
    这样可以把"竖加粗、横几乎不动"做成纯的横细竖粗，
    而不是"整体一变粗、横竖一起胖"。"""
    if r <= 0:
        return path
    # 压 x、**放 y** —— 放 y 是让横画在膨胀后除回去时增益被压到 1/m
    path = path.transform(1.0 / k, 0.0, 0.0, m, 0.0, 0.0)
    path = dilate(path, r, join=join)
    path = path.transform(k, 0.0, 0.0, 1.0 / m, 0.0, 0.0)
    return path


def weight_modulate_old(path, k=1.45, r=12.0, join='miter'):
    """横细竖粗：横向压缩 → 各向同性膨胀 → 横向还原
    竖画（宽度沿 x）净增 2rk，横画（宽度沿 y）净增 2r，
    所以 k>1 时竖画比横画粗，这正是汉字"横细竖粗"的视觉修正。
    """
    if r <= 0:
        return path
    inv = 1.0 / k
    scale_about(path, inv, 1.0)
    path = dilate(path, r, join=join)
    scale_about(path, k, 1.0)
    return path


def soften(path, r, cubic=True):
    """圆角化（形态学闭运算，圆盘结构元）：凹角变圆、凸角保持"""
    if r <= 0:
        return path
    return erode(dilate(path, r, join='round', miter_limit=2.0), r,
                 join='round', miter_limit=2.0)


def sharpen(path, r):
    """硬朗化：先用 miter 膨胀把尖角顶出去，再轻微腐蚀回收，得到"金石棱角" """
    if r <= 0:
        return path
    return erode(dilate(path, r, join='miter', miter_limit=10.0), r * 0.55,
                 join='miter', miter_limit=10.0)


def hollow(path, r):
    """线框化：只保留外沿一圈（厚度 r），字腔与内部全部镂空 ——
    影视/游戏标题的描边字，反白可直接压在画面上。"""
    if r <= 0:
        return path
    return diff(dilate(path, r, join='miter', miter_limit=10.0), path)


def open_morph(path, r):
    """开运算（先腐后膨）：凸角被磨钝、尖端被"截锋"，但整体不变圆 ——
    招牌字实际制作（雕刻/焊接）时尖角会崩，截锋是工艺决定的造型语言。"""
    if r <= 0:
        return path
    return dilate(erode(path, r, join='miter', miter_limit=10.0), r,
                  join='miter', miter_limit=10.0)


def slant(path, deg, y_ref=500.0):
    """整体倾斜（招牌/影视常用右倾 6~9°）"""
    t = math.tan(math.radians(deg))
    return path.transform(1.0, 0.0, t, 1.0, -t * y_ref, 0.0)


def transform(path, spec):
    """按设计规格跑完整流水线"""
    path = refit(path, spec)
    if spec.get('slant'):
        path = slant(path, spec['slant'])
    if spec.get('grow'):
        path = weight_modulate(path, spec.get('k', 1.0), spec['grow'],
                               spec.get('m', 1.0), join=spec.get('join', 'miter'))
    if spec.get('soften'):
        path = soften(path, spec['soften'])
    if spec.get('sharpen'):
        path = sharpen(path, spec['sharpen'])
    if spec.get('hollow'):
        path = hollow(path, spec['hollow'])
    if spec.get('cut'):
        path = open_morph(path, spec['cut'])
    if spec.get('post_grow'):
        path = dilate(path, spec['post_grow'], join=spec.get('join', 'miter'))
    return path


def bounds(path):
    return path.bounds
