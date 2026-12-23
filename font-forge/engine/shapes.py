"""shapes.py —— 布尔运算与轮廓互转（基于 skia-pathops）

字体轮廓的真源是"黑色面积"与"挖空面积"两组多轮廓：
先把黑色并集、挖空并集，再做差集，最后 simplify 掉自交，
得到干净的、可直接写进 glyf/CFF 的轮廓。

顺时针(clockwise=True) 让外轮廓呈 TrueType 约定方向，洞自动反向。
"""
import pathops


def contour_path(c, clockwise=False):
    p = pathops.Path()
    pen = p.getPen()
    pts = [tuple(pt) for pt in c]
    if len(pts) < 3:
        return None
    if clockwise:
        pts = list(reversed(pts))
    pen.moveTo(pts[0])
    for pt in pts[1:]:
        pen.lineTo(pt)
    pen.closePath()
    return p


def _rect(x0, y0, x1, y1):
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo((x0, y0))
    pen.lineTo((x1, y0))
    pen.lineTo((x1, y1))
    pen.lineTo((x0, y1))
    pen.closePath()
    return p


def _union_all(paths):
    if not paths:
        return None
    cur = paths[0]
    for q in paths[1:]:
        cur = pathops.op(cur, q, pathops.PathOp.UNION)
    return cur


def to_paths(contours):
    return [p for p in (contour_path(c) for c in contours or []) if p is not None]


def from_path(path):
    """把 pathops.Path 拆回轮廓点列表（本工程只用直线段）"""
    out, cur = [], []
    for verb, pts in path.segments:
        if verb == 'moveTo':
            if len(cur) >= 3:
                out.append(cur)
            cur = [tuple(pts[0])]
        elif verb in ('lineTo', 'qLineTo'):
            cur.append(tuple(pts[0]))
        elif verb in ('curveTo', 'qCurveTo', 'conicTo'):
            cur.append(tuple(pts[-1]))
        elif verb in ('closePath', 'endPath'):
            if len(cur) >= 3:
                out.append(cur)
            cur = []
    if len(cur) >= 3:
        out.append(cur)
    return out


def build_glyph(blacks, holes=None, cuts=None):
    """黑色并集 − 挖空并集 − 裁切并集 → 干净轮廓"""
    bp = _union_all(to_paths(blacks))
    if bp is None:
        return []
    subs = []
    hp = _union_all(to_paths(holes))
    if hp is not None:
        subs.append(hp)
    cp = _union_all(to_paths(cuts))
    if cp is not None:
        subs.append(cp)
    for s in subs:
        bp = pathops.op(bp, s, pathops.PathOp.DIFFERENCE)
    bp = pathops.op(bp, pathops.Path(), pathops.PathOp.UNION, clockwise=True)
    bp.simplify()
    return from_path(bp)


def to_path_exact(contours):
    """按原方向拼成一个 Path，保留洞的绕向"""
    p = pathops.Path()
    pen = p.getPen()
    for c in contours or []:
        if len(c) < 3:
            continue
        pen.moveTo(tuple(c[0]))
        for pt in c[1:]:
            pen.lineTo(tuple(pt))
        pen.closePath()
    return p


def merge(base, extra):
    """把 extra 并到 base 上，保留 base 里的洞"""
    a = to_path_exact(base)
    b = to_path_exact(extra)
    res = pathops.op(a, b, pathops.PathOp.UNION)
    res.simplify()
    return from_path(res)


def clip(contours, x0, y0, x1, y1):
    """裁剪到矩形内，保留原有的洞"""
    if not contours:
        return []
    a = to_path_exact(contours)
    r = _rect(x0, y0, x1, y1)
    res = pathops.op(a, r, pathops.PathOp.INTERSECTION)
    res.simplify()
    return from_path(res)


def clamp_bbox(contours, x0, y0, x1, y1):
    return clip(contours, x0, y0, x1, y1)
