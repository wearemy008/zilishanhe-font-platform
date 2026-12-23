"""geom.py —— 骨架描边引擎

核心思路：字形 = 中心线骨架(Path) + 笔宽(weight)。
把骨架按笔宽向外/向内偏移，生成闭合轮廓。

设计约定
--------
* 坐标 y 向上，单位 = 字体单位(UPM 1000 时 1 单位 = 1/1000 em)。
* Path 每个节点带一个笔宽倍数 w，沿段落线性插值 → 可做渐细。
* corner 旋钮 q∈[0,1]：外转角用二次贝塞尔逼近，q=0 尖锐、q=1 完全顺接。
  实现方式是把控制点放在 P + (M-P)*q（M 为尖角交点），端点固定在偏移点，
  由此曲线在端点处始终与两侧偏移线相切，不会出现豁口。
* 内转角一律取偏移线交点（锐边），符合"外圆内方"的常规字面逻辑。
"""
import math

EPS = 1e-9


# ---------------------------------------------------------------- 向量工具
def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def mul(a, k):
    return (a[0] * k, a[1] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def crs(a, b):
    return a[0] * b[1] - a[1] * b[0]


def norm(a):
    return math.hypot(a[0], a[1])


def unit(a):
    L = norm(a)
    return (a[0] / L, a[1] / L) if L > EPS else (0.0, 0.0)


def left_normal(d):
    """方向 d 的左法线（y 向上，逆时针 90°）"""
    return (-d[1], d[0])


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def intersect(p1, d1, p2, d2):
    """两条直线 p1+t*d1 与 p2+s*d2 的交点；平行返回 None"""
    den = crs(d1, d2)
    if abs(den) < 1e-9:
        return None
    t = crs(sub(p2, p1), d2) / den
    return (p1[0] + d1[0] * t, p1[1] + d1[1] * t)


def signed_area(pts):
    n = len(pts)
    s = 0.0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s * 0.5


def point_in_poly(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xi > x:
                inside = not inside
    return inside


# ---------------------------------------------------------------- 骨架
class Path:
    """中心线骨架。节点 = (x, y, w)，w 为笔宽倍数。"""

    def __init__(self, x, y, w=1.0):
        self.pts = [(float(x), float(y), float(w))]
        self.closed = False

    # -- 基本段
    def line(self, x, y, w=None):
        if w is None:
            w = self.pts[-1][2]
        self.pts.append((float(x), float(y), float(w)))
        return self

    def arc(self, cx, cy, r, a0, a1, w=None, w_end=None, err=0.4):
        """圆弧：角度制，从 a0 扫到 a1（逆时针为正）。
        err 为弦高误差（字体单位），用来决定分段数。"""
        if w is None:
            w = self.pts[-1][2]
        if w_end is None:
            w_end = w
        sweep = math.radians(a1 - a0)
        if abs(r) < 1e-6 or abs(sweep) < 1e-6:
            self.line(cx + r * math.cos(math.radians(a0)),
                      cy + r * math.sin(math.radians(a0)), w_end)
            return self
        # 分段数：由弦高误差决定，单段角度 <= 2*acos(1-err/|r|)
        if abs(r) > err:
            step = 2 * math.acos(max(-1.0, min(1.0, 1 - err / abs(r))))
        else:
            step = math.pi / 4
        step = max(step, math.radians(3))
        n = max(2, int(math.ceil(abs(sweep) / step)))
        for i in range(1, n + 1):
            t = i / n
            a = math.radians(a0 + (a1 - a0) * t)
            self.pts.append((cx + r * math.cos(a), cy + r * math.sin(a),
                             w + (w_end - w) * t))
        return self

    def e_arc(self, cx, cy, rx, ry, a0, a1, w=None, w_end=None, err=0.4):
        """椭圆弧：角度制，从 a0 扫到 a1（逆时针为正）"""
        if w is None:
            w = self.pts[-1][2]
        if w_end is None:
            w_end = w
        sweep = math.radians(a1 - a0)
        rmin = max(abs(rx), abs(ry))
        if rmin > err:
            step = 2 * math.acos(max(-1.0, min(1.0, 1 - err / rmin)))
        else:
            step = math.pi / 4
        step = max(step, math.radians(3))
        n = max(2, int(math.ceil(abs(sweep) / step)))
        for i in range(1, n + 1):
            t = i / n
            a = math.radians(a0 + (a1 - a0) * t)
            self.pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a),
                             w + (w_end - w) * t))
        return self

    def cubic(self, c1, c2, p3, w=None, w_end=None, n=16):
        if w is None:
            w = self.pts[-1][2]
        if w_end is None:
            w_end = w
        p0 = (self.pts[-1][0], self.pts[-1][1])
        for i in range(1, n + 1):
            t = i / n
            mt = 1 - t
            x = (mt ** 3 * p0[0] + 3 * mt * mt * t * c1[0]
                 + 3 * mt * t * t * c2[0] + t ** 3 * p3[0])
            y = (mt ** 3 * p0[1] + 3 * mt * mt * t * c1[1]
                 + 3 * mt * t * t * c2[1] + t ** 3 * p3[1])
            self.pts.append((x, y, w + (w_end - w) * t))
        return self

    def quad(self, c1, p2, w=None, w_end=None, n=14):
        return self.cubic(
            (self.pts[-1][0] + 2.0 / 3 * (c1[0] - self.pts[-1][0]),
             self.pts[-1][1] + 2.0 / 3 * (c1[1] - self.pts[-1][1])),
            (p2[0] + 2.0 / 3 * (c1[0] - p2[0]), p2[1] + 2.0 / 3 * (c1[1] - p2[1])),
            p2, w=w, w_end=w_end, n=n)

    def close(self):
        self.closed = True
        return self


# ---------------------------------------------------------------- 描边
def _clean(pts, closed):
    out = []
    for p in pts:
        if not out or dist((out[-1][0], out[-1][1]), (p[0], p[1])) > 1e-7:
            out.append(p)
    if closed and len(out) > 1 and dist(out[0][:2], out[-1][:2]) < 1e-7:
        out.pop()
    return out


def _corner_points(p, a, b, h, q, na, nb, samples=10):
    """外转角：返回从 na 到 nb 的曲线点（含两端，不含首端重复）。"""
    m = intersect(na, a, nb, b)
    if m is None:
        return [nb]
    # 近似折返时尖角会飞出很远，退化成倒角，避免炸刺
    if dist(p, m) > 4 * max(h, 1.0):
        return [nb]
    if q <= 0.001:
        return [m, nb]
    # 控制点从顶点 P 拉向尖角交点 M，q 越大转角越圆
    c = lerp(p, m, q)
    out = []
    for i in range(1, samples + 1):
        t = i / samples
        mt = 1 - t
        x = mt * mt * na[0] + 2 * mt * t * c[0] + t * t * nb[0]
        y = mt * mt * na[1] + 2 * mt * t * c[1] + t * t * nb[1]
        out.append((x, y))
    return out


def _side(pts, segs, side, halfw, closed, corner):
    """生成一侧的偏移点序列。side=+1 左, -1 右。"""
    n = len(pts)
    out = []
    for i in range(n):
        p = (pts[i][0], pts[i][1])
        h = halfw[i]
        if closed:
            ip, inx = (i - 1) % n, i % n
        else:
            ip = i - 1 if i > 0 else None
            inx = i if i < n - 1 else None
        na = nb = None
        if ip is not None:
            d = segs[ip][0]
            nn = left_normal(d)
            na = (p[0] + nn[0] * side * h, p[1] + nn[1] * side * h)
        if inx is not None:
            d = segs[inx][0]
            nn = left_normal(d)
            nb = (p[0] + nn[0] * side * h, p[1] + nn[1] * side * h)
        if na is None:
            out.append(nb)
        elif nb is None:
            out.append(na)
        else:
            a = segs[ip][0]
            b = segs[inx][0]
            turn = crs(a, b) * side
            if abs(crs(a, b)) < 1e-7:
                out.append(nb)
            elif turn < 0:  # 内侧：取交点保持锐边
                m = intersect(na, a, nb, b)
                if m is not None and dist(p, m) <= 4 * max(h, 1.0):
                    out.append(m)
                else:
                    out.extend([na, nb])   # 近折返：退化为倒角，避免长针
            else:           # 外侧：转角曲线
                out.extend(_corner_points(p, a, b, h, corner, na, nb))
    return out


def stroke(path, weight, closed=None, corner=0.55, cap='flat', miter_limit=8.0):
    """把骨架描成轮廓。返回 [contour, ...]，轮廓自动规整方向（外正内负）。"""
    closed = path.closed if closed is None else closed
    pts = _clean(path.pts, closed)
    if len(pts) < 2:
        return []
    halfw = [max(weight * p[2] * 0.5, 0.0) for p in pts]
    n = len(pts)

    # 段方向
    segs = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        a = pts[i]
        b = pts[(i + 1) % n]
        d = unit(sub((b[0], b[1]), (a[0], a[1])))
        if norm(d) < EPS:
            d = (1.0, 0.0)
        segs.append((d, i))
    if not segs:
        return []

    L = _side(pts, segs, +1, halfw, closed, corner)
    R = _side(pts, segs, -1, halfw, closed, corner)

    if closed:
        c1 = L
        c2 = list(reversed(R))
        out = []
        for c in (c1, c2):
            if len(c) >= 3:
                out.append(c)
        # 面积大者为外轮廓
        if len(out) == 2:
            if abs(signed_area(out[0])) >= abs(signed_area(out[1])):
                outer, inner = out[0], out[1]
            else:
                outer, inner = out[1], out[0]
            # 外轮廓逆时针(正)，内轮廓顺时针(负)
            if signed_area(outer) < 0:
                outer = list(reversed(outer))
            if signed_area(inner) > 0:
                inner = list(reversed(inner))
            return [outer, inner]
        return out

    # ---- 开放路径：拼端帽
    h0 = halfw[0]
    h1 = halfw[-1]
    d0 = segs[0][0]
    d1 = segs[-1][0]
    Lp, Rp = list(L), list(R)

    def cap_pts(end=True):
        """返回端帽附加点（从左侧走到右侧）"""
        if cap == 'flat':
            return []
        hh = h1 if end else h0
        p = pts[-1] if end else pts[0]
        p = (p[0], p[1])
        d = d1 if end else d0
        if cap == 'square':
            off = mul(d, hh if end else -hh)
            return []  # 已在下方处理
        # round
        aL = Lp[-1] if end else Rp[0]
        aR = Rp[-1] if end else Lp[0]
        ang0 = math.atan2(aL[1] - p[1], aL[0] - p[0])
        ang1 = math.atan2(aR[1] - p[1], aR[0] - p[0])
        # 取远离路径的一侧
        if end:
            want = math.atan2(d[1], d[0])
        else:
            want = math.atan2(-d[1], -d[0])
        # 选顺时针或逆时针，使弧中点朝向 want
        def sweep(a0, a1, ccw):
            if ccw:
                while a1 <= a0:
                    a1 += 2 * math.pi
            else:
                while a1 >= a0:
                    a1 -= 2 * math.pi
            mid = (a0 + a1) / 2
            return a1, mid
        cands = []
        for ccw in (True, False):
            a1, mid = sweep(ang0, ang1, ccw)
            cands.append((abs(((mid - want + math.pi) % (2 * math.pi)) - math.pi), a1, ccw))
        cands.sort()
        _, a1, ccw = cands[0]
        n_seg = max(4, int(abs(a1 - ang0) / math.radians(8)))
        r = hh
        res = []
        for i in range(1, n_seg):
            a = ang0 + (a1 - ang0) * i / n_seg
            res.append((p[0] + r * math.cos(a), p[1] + r * math.sin(a)))
        return res

    if cap == 'square':
        Lp[-1] = add(Lp[-1], mul(d1, h1))
        Rp[-1] = add(Rp[-1], mul(d1, h1))
        Lp[0] = add(Lp[0], mul(d0, -h0))
        Rp[0] = add(Rp[0], mul(d0, -h0))
        contour = Lp + list(reversed(Rp))
    elif cap == 'round':
        end_cap = cap_pts(True)
        start_cap = list(reversed(cap_pts(False)))
        contour = Lp + end_cap + list(reversed(Rp)) + start_cap
    else:
        contour = Lp + list(reversed(Rp))

    if len(contour) < 3:
        return []
    if signed_area(contour) < 0:
        contour = list(reversed(contour))
    return [contour]


# ---------------------------------------------------------------- 形状积木
def rrect(x0, y0, x1, y1, radii, err=0.4):
    """圆角矩形轮廓。radii: 单值 或 (r_tl, r_tr, r_br, r_bl)"""
    if isinstance(radii, (int, float)):
        rtl = rtr = rbr = rbl = float(radii)
    else:
        rtl, rtr, rbr, rbl = [float(r) for r in radii]
    w = x1 - x0
    h = y1 - y0
    lim = min(w, h) / 2
    rtl, rtr, rbr, rbl = [max(0.0, min(r, lim)) for r in (rtl, rtr, rbr, rbl)]
    p = Path(x0 + rbl, y0)
    if x1 - rbr > x0 + rbl:
        p.line(x1 - rbr, y0)
    if rbr > 0:
        p.arc(x1 - rbr, y0 + rbr, rbr, -90, 0, err=err)
    if y1 - rtr > y0 + rbr:
        p.line(x1, y1 - rtr)
    if rtr > 0:
        p.arc(x1 - rtr, y1 - rtr, rtr, 0, 90, err=err)
    if x1 - rtr > x0 + rtl:
        p.line(x0 + rtl, y1)
    if rtl > 0:
        p.arc(x0 + rtl, y1 - rtl, rtl, 90, 180, err=err)
    if y1 - rtl > y0 + rbl:
        p.line(x0, y0 + rbl)
    if rbl > 0:
        p.arc(x0 + rbl, y0 + rbl, rbl, 180, 270, err=err)
    p.close()
    # 直接返回轮廓点，不需要描边（已闭合的填充形状）
    return _clean(p.pts, True)


def ring(x0, y0, x1, y1, thickness, r_out, r_in=None):
    """环：外轮廓 + 内轮廓（洞）。返回 (外轮廓, 内轮廓)"""
    outer = rrect(x0, y0, x1, y1, r_out)
    if r_in is None:
        r_in = max(0.0, r_out - thickness)
    inner = rrect(x0 + thickness, y0 + thickness,
                  x1 - thickness, y1 - thickness, r_in)
    return outer, list(reversed(inner))


# ---------------------------------------------------------------- 轮廓规整
def normalize_directions(contours):
    """按嵌套深度决定方向：偶数层逆时针(正)，奇数层顺时针(负)。"""
    if not contours:
        return []
    res = []
    for i, c in enumerate(contours):
        pt = c[0]
        depth = 0
        for j, o in enumerate(contours):
            if i == j:
                continue
            if point_in_poly(pt, o):
                depth += 1
        area = signed_area(c)
        want_positive = (depth % 2 == 0)
        if (area > 0) != want_positive:
            c = list(reversed(c))
        res.append(c)
    return res
