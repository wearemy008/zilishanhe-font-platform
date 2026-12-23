"""glyphs.py —— 字形配方库

每个字形 = 若干"黑色积木" + 若干"挖空积木" (+ 可选裁切)。
所有配方只吃 spec 里的参数（笔宽、字高、转角半径…），
所以同一套配方能长出一整族字重/风格。

坐标：基线 y=0，向上为正。每字从左墨缘 x=0 开始画。
"""
import math
from geom import Path, stroke, rrect, ring, left_normal, unit, sub, add, mul
import shapes


class Spec:
    """字体族参数（由 presets/*.json 填充）"""

    def __init__(self, **kw):
        self.upm = kw.get('upm', 1000)
        self.cap = kw.get('cap', 700)
        self.xh = kw.get('xh', 500)
        self.asc = kw.get('asc', 730)
        self.desc = kw.get('desc', -210)
        self.sv = kw.get('sv', 130)          # 竖笔宽
        self.sh = kw.get('sh', 118)          # 横笔宽
        self.sd = kw.get('sd', 124)          # 斜笔宽
        self.rc = kw.get('rc', 18)           # 端头圆角
        self.os = kw.get('os', 9)            # 圆字形上下越界
        self.corner = kw.get('corner', 0.5)  # 转角圆滑度 0..1
        self.wscale = kw.get('wscale', 1.0)  # 整体字宽缩放
        self.ri_min = kw.get('ri_min', 0.0)  # 内圆角下限
        self.ro = kw.get('ro', 42)           # 圆字母外圆角基准

    # 派生的常用量
    @property
    def h(self):
        return self.sv / 2


S = None  # 由 build 注入


class G:
    """一个字的积木容器"""

    def __init__(self, spec):
        self.s = spec
        self.black = []
        self.hole = []
        self.cut = []
        self.top = []      # 挖空之后再叠加的"岛"（如 @ 里的 a）

    # ---- 积木
    def bar(self, x0, y0, x1, y1, r=None):
        r = self.s.rc if r is None else r
        self.black.append(rrect(x0, y0, x1, y1, r))

    def rect(self, x0, y0, x1, y1):
        self.black.append(rrect(x0, y0, x1, y1, 0))

    def vstem(self, x0, y0, y1, w=None):
        w = self.s.sv if w is None else w
        self.bar(x0, y0, x0 + w, y1, min(self.s.rc, w * 0.4))

    def hbar(self, x0, x1, yc, t=None):
        t = self.s.sh if t is None else t
        self.bar(x0, yc - t / 2, x1, yc + t / 2, min(self.s.rc, t * 0.45))

    def ring(self, x0, y0, x1, y1, t=None, ro=None, ri=None):
        s = self.s
        t = s.sv if t is None else t
        if ro is None:
            ro = min(s.ro, (x1 - x0) / 2 * 0.55, (y1 - y0) / 2 * 0.55)
        if ri is None:
            ri = max(s.ri_min, ro - t)
        o, i = ring_pts(x0, y0, x1, y1, t, ro, ri)
        self.black.append(o)
        self.hole.append(i)

    def spine(self, path, w=None, cap='flat', closed=None, corner=None):
        w = self.s.sv if w is None else w
        c = self.s.corner if corner is None else corner
        cs = stroke(path, w, closed=closed, corner=c, cap=cap)
        for c in cs:
            self.black.append(c)

    def arch(self, path, y_spring, y_top, x_end, w=None, n=14):
        """n 形肩：左四分之一椭圆 + 平顶 + 右四分之一椭圆"""
        w = self.s.sv if w is None else w
        x0 = path.pts[-1][0]
        ry = y_top - y_spring
        rx = min(ry * 1.05, abs(x_end - x0) * 0.48)
        cx1 = x0 + rx
        for i in range(1, n + 1):
            th = math.radians(180 - 90 * i / n)
            path.line(cx1 + rx * math.cos(th), y_spring + ry * math.sin(th))
        cx2 = x_end - rx
        if cx2 > cx1:
            path.line(cx2, y_top)
        for i in range(1, n + 1):
            th = math.radians(90 - 90 * i / n)
            path.line(cx2 + rx * math.cos(th), y_spring + ry * math.sin(th))
        return path

    def to_contours(self):
        cs = shapes.build_glyph(self.black, self.hole, self.cut)
        if self.top:
            for t in self.top:
                cs = shapes.merge(cs, t)
        return cs


def ring_pts(x0, y0, x1, y1, t, ro, ri):
    o = rrect(x0, y0, x1, y1, ro)
    i = rrect(x0 + t, y0 + t, x1 - t, y1 - t, max(0.0, ri))
    return o, list(reversed(i))


# ================================================================ 大写
def _H(g, W):
    s = g.s
    g.vstem(0, 0, s.cap)
    g.vstem(W - s.sv, 0, s.cap)
    g.hbar(s.sv * 0.62, W - s.sv * 0.62, s.cap * 0.5)


def _I(g, W):
    s = g.s
    g.vstem(W / 2 - s.sv / 2, 0, s.cap)


def _J(g, W):
    s = g.s
    # 右侧竖笔 + 底部开顶碗形
    g.black.append(rrect(0, 0, W, s.cap * 0.52, s.ro))
    g.hole.append(list(reversed(rrect(s.sv, s.sv, W - s.sv, s.cap * 0.52 + 40,
                                     max(0.0, s.ro - s.sv)))))
    g.vstem(W - s.sv, s.cap * 0.30, s.cap)


def _L(g, W):
    s = g.s
    g.vstem(0, 0, s.cap)
    g.hbar(0, W, s.sh / 2)


def _E(g, W):
    s = g.s
    g.vstem(0, 0, s.cap)
    g.hbar(0, W, s.cap - s.sh / 2)
    g.hbar(0, W * 0.93, s.cap * 0.5)
    g.hbar(0, W, s.sh / 2)


def _F(g, W):
    s = g.s
    g.vstem(0, 0, s.cap)
    g.hbar(0, W, s.cap - s.sh / 2)
    g.hbar(0, W * 0.88, s.cap * 0.5)


def _T(g, W):
    s = g.s
    g.hbar(0, W, s.cap - s.sh / 2)
    g.vstem(W / 2 - s.sv / 2, 0, s.cap)


def _P(g, W):
    s = g.s
    y0 = s.cap * 0.44
    g.vstem(0, 0, s.cap)
    r = min(s.ro, (s.cap - y0) * 0.52)
    g.black.append(rrect(0, y0, W, s.cap, (0, r, r, 0)))
    g.hole.append(list(reversed(rrect(s.sv, y0 + s.sv, W - s.sv, s.cap - s.sv,
                                     max(0.0, s.ro - s.sv)))))


def _B(g, W):
    s = g.s
    ymid = s.cap * 0.475
    g.vstem(0, 0, s.cap)
    rb = min(s.ro, s.cap * 0.14)
    g.black.append(rrect(0, ymid, W * 0.95, s.cap, (0, rb, rb, 0)))
    g.hole.append(list(reversed(rrect(s.sv, ymid + s.sh, W * 0.95 - s.sv,
                                     s.cap - s.sv, max(0.0, s.ro - s.sv)))))
    g.black.append(rrect(0, 0, W, ymid + s.sh * 0.5, (0, min(s.ro, s.cap * 0.16),
                                                      min(s.ro, s.cap * 0.16), 0)))
    g.hole.append(list(reversed(rrect(s.sv, s.sv, W - s.sv, ymid - s.sh * 0.5,
                                     max(0.0, s.ro - s.sv)))))


def _R(g, W):
    _P(g, W * 0.97)
    s = g.s
    p = Path(W * 0.60, s.cap * 0.44)
    p.line(W - s.sd * 0.05, 0)
    g.spine(p, s.sd)


def _D(g, W):
    s = g.s
    g.vstem(0, 0, s.cap)
    rd = min(s.ro, s.cap * 0.30)
    g.black.append(rrect(0, 0, W, s.cap, (0, rd, rd, 0)))
    g.hole.append(list(reversed(rrect(s.sv, s.sv, W - s.sv, s.cap - s.sv,
                                     max(0.0, s.ro - s.sv)))))


def _O(g, W):
    s = g.s
    g.ring(0, -s.os, W, s.cap + s.os)
    _o_done(g)


def _o_done(g):
    """圆字母在基线/字高处略微加重的视觉补偿已由 overshoot 承担，此处留白"""


def _cshape(g, W, ybot, ytop):
    """C / c / G 共用：外框左边大圆角、右边小圆角 + 内圈 + 向右张开的楔形开口
    右边不做大圆角，端头才是干净的斜切面而不是带钩的"喙"。"""
    s = g.s
    th = ytop - ybot
    rl = min(s.ro, th * 0.28)
    rs = s.sv * 0.30
    ri = max(0.0, rl - s.sv)
    g.black.append(rrect(0, ybot, W, ytop, (rl, rs, rs, rl)))
    g.hole.append(list(reversed(rrect(s.sv, ybot + s.sv, W - s.sv, ytop - s.sv,
                                     (ri, rs, rs, ri)))))
    rx = W - max(s.sv * 1.6, W * 0.26)     # 切口要够深，否则只是"咬一口"不是开口
    g.cut.append([(rx, ybot + th * 0.330), (W + 90, ybot + th * 0.180),
                  (W + 90, ybot + th * 0.820), (rx, ybot + th * 0.670)])


def _C(g, W):
    s = g.s
    _cshape(g, W, -s.os, s.cap + s.os)


def _G(g, W):
    """G = 闭合的 O + 右侧横刺（spur）。
    开口式 G 在轻字重下只剩一条缝、在重字重下横杠又被字腔吃掉，闭环+刺最稳。"""
    s = g.s
    ybar = s.cap * 0.455
    g.ring(0, -s.os, W, s.cap + s.os)
    g.top.append([rrect(W * 0.44, ybar - s.sh / 2, W, ybar + s.sh / 2,
                        min(s.rc * 0.6, s.sh * 0.22))])


def _S(g, W):
    s = g.s
    _s_shape(g, W, s.cap, 0.0)


def _s_shape(g, W, top, bot):
    """S 骨架：上碗 CCW 29→250，下碗 CW 70→-160，中间斜笔连接"""
    s = g.s
    h = top - bot
    ry = h / 4
    rx = W / 2 - s.sv * 0.5
    cx = W / 2
    cu = top - ry
    cl = bot + ry
    p = Path(cx + rx * math.cos(math.radians(29)),
             cu + ry * math.sin(math.radians(29)))
    p.e_arc(cx, cu, rx, ry, 29, 250, err=0.4)
    p.line(cx + rx * math.cos(math.radians(70)),
           cl + ry * math.sin(math.radians(70)))
    p.e_arc(cx, cl, rx, ry, 70, -160, err=0.4)
    g.spine(p, s.sv)


def _U(g, W):
    s = g.s
    g.black.append(rrect(0, 0, W, s.cap, min(s.ro, s.cap * 0.28)))
    g.hole.append(list(reversed(rrect(s.sv, s.sv, W - s.sv, s.cap + 50,
                                     max(0.0, s.ro - s.sv)))))


def _Q(g, W):
    s = g.s
    _O(g, W)
    # 尾笔从碗底右上沿伸出，短而干脆（起点压在环上，避免在字腔里留下黑块）
    p = Path(W * 0.54, s.cap * 0.13)
    p.line(W * 1.00, -s.os - s.sd * 0.34)
    g.spine(p, s.sd)


def _M(g, W):
    s = g.s
    g.vstem(0, 0, s.cap)
    g.vstem(W - s.sv, 0, s.cap)
    p = Path(0, s.cap)
    p.line(W / 2, 0)
    p.line(W, s.cap)
    g.spine(p, s.sd, corner=0.0)
    g._clip = (0, 0, W, s.cap)


def _N(g, W):
    s = g.s
    g.vstem(0, 0, s.cap)
    g.vstem(W - s.sv, 0, s.cap)
    p = Path(0, s.cap)
    p.line(W, 0)
    g.spine(p, s.sd, corner=0.0)
    g._clip = (0, 0, W, s.cap)


def _A(g, W):
    """显式多边形：两根斜腿 + 横笔 + 上部三角字腔"""
    s = g.s
    t = s.sd * 0.95
    a = s.sd * 0.10
    cap = s.cap
    yb = cap * 0.275
    tb = s.sh
    ytop, ybot = yb + tb / 2, yb - tb / 2
    k = (W - 2 * t) / (2 * (W / 2 - a))
    apex_in = k * cap

    def xl(y):
        return t + (W / 2 - a) * (y / cap)

    def xr(y):
        return (W - t) - (W / 2 - a) * (y / cap)

    g.black.append([
        (0, 0), (W / 2 - a, cap), (W / 2 + a, cap), (W, 0),
        (W - t, 0), (xr(ybot), ybot), (xl(ybot), ybot), (t, 0),
    ])
    g.black.append([
        (xl(ytop) - 8, ybot - 8), (xr(ytop) + 8, ybot - 8),
        (xr(ytop) + 8, ytop), (xl(ytop) - 8, ytop),
    ])
    g.cut.append(list(reversed([(xl(ytop) + 2, ytop - 2), (xr(ytop) - 2, ytop - 2),
                               (W / 2, apex_in + 4)])))


def _V(g, W):
    s = g.s
    p = Path(0, s.cap + s.sd)
    p.line(W / 2, 0)
    p.line(W, s.cap + s.sd)
    g.spine(p, s.sd, corner=0.0)
    g._clip = (0, 0, W, s.cap)


def _W(g, W):
    s = g.s
    p = Path(0, s.cap + s.sd)
    p.line(W * 0.28, 0)
    p.line(W * 0.5, s.cap * 0.62)
    p.line(W * 0.72, 0)
    p.line(W, s.cap + s.sd)
    g.spine(p, s.sd, corner=0.0)
    g._clip = (0, 0, W, s.cap)


def _X(g, W):
    s = g.s
    p = Path(0, s.cap + s.sd * 0.4)
    p.line(W, 0)
    g.spine(p, s.sd, corner=0.0)
    p2 = Path(0, -s.sd * 0.4)
    p2.line(W, s.cap + s.sd * 0.4)
    g.spine(p2, s.sd, corner=0.0)
    g._clip = (0, 0, W, s.cap)


def _Y(g, W):
    s = g.s
    p = Path(0, s.cap + s.sd * 0.4)
    p.line(W / 2, s.cap * 0.30)
    p.line(W, s.cap + s.sd * 0.4)
    g.spine(p, s.sd, corner=0.0)
    g.vstem(W / 2 - s.sv / 2, 0, s.cap * 0.36)
    g._clip = (0, 0, W, s.cap)


def _K(g, W):
    s = g.s
    g.vstem(0, 0, s.cap)
    p = Path(s.sv * 0.62, s.cap * 0.44)
    p.line(W, s.cap + s.sd * 0.35)
    g.spine(p, s.sd, corner=0.0)
    p2 = Path(s.sv * 0.62, s.cap * 0.44)
    p2.line(W, -s.sd * 0.35)
    g.spine(p2, s.sd, corner=0.0)
    g._clip = (0, 0, W, s.cap)


def _Z(g, W):
    s = g.s
    g.hbar(0, W, s.cap - s.sh / 2)
    g.hbar(0, W, s.sh / 2)
    p = Path(W, s.cap - s.sh * 0.4)
    p.line(0, s.sh * 0.4)
    g.spine(p, s.sd, corner=0.0)


# ================================================================ 小写
def _bowl(g, W, top, desc=0.0, cut_right=0.0, cut_left=False):
    """通用碗形：外圆角矩形 − 内圆角矩形（可向右开口）"""
    s = g.s
    t = s.sv
    y0 = desc
    y1 = top
    g.black.append(rrect(0, y0, W, y1, min(s.ro, (y1 - y0) / 2 * 0.5)))
    hi = y1 - t
    lo = y0 + t
    x0i = t
    x1i = W - t
    if cut_right:
        x1i = W + 60
    if cut_left:
        x0i = -60
    g.hole.append(list(reversed(rrect(x0i, lo, x1i, hi, max(0.0, s.ro - t)))))


def _n(g, W):
    s = g.s
    p = Path(s.sv / 2, 0)
    p.line(s.sv / 2, s.xh * 0.46)
    g.arch(p, s.xh * 0.46, s.xh - s.sv / 2, W - s.sv / 2)
    p.line(W - s.sv / 2, 0)
    g.spine(p, s.sv)


def _m(g, W):
    s = g.s
    p = Path(s.sv / 2, 0)
    p.line(s.sv / 2, s.xh * 0.44)
    g.arch(p, s.xh * 0.44, s.xh - s.sv / 2, W / 2, n=20)
    g.spine(p, s.sv)
    p2 = Path(W / 2, 0)
    p2.line(W / 2, s.xh * 0.44)
    g.arch(p2, s.xh * 0.44, s.xh - s.sv / 2, W - s.sv / 2, n=20)
    p2.line(W - s.sv / 2, 0)
    g.spine(p2, s.sv)

def _h(g, W):
    s = g.s
    g.vstem(0, 0, s.asc)
    p = Path(s.sv / 2, s.xh * 0.46)
    g.arch(p, s.xh * 0.46, s.xh - s.sv / 2, W - s.sv / 2)
    p.line(W - s.sv / 2, 0)
    g.spine(p, s.sv)


def _u(g, W):
    s = g.s
    g.black.append(rrect(0, 0, W, s.xh, min(s.ro, s.xh * 0.45)))
    g.hole.append(list(reversed(rrect(s.sv, s.sv, W - s.sv, s.xh + 60,
                                     max(0.0, s.ro - s.sv)))))


def _o(g, W):
    s = g.s
    g.ring(0, -s.os, W, s.xh + s.os)


def _bowl(g, W, ybot, ytop, side='right'):
    """碗形（a b d p q g 用）：带竖笔的一侧做方角，另一侧圆角。
    竖笔和碗壁重合时不要另外再画一根 vstem——轻字重会多出一条毛边。"""
    t = g.s.sv
    ro = min(g.s.ro, (ytop - ybot) * 0.275, W * 0.275)
    ri = max(g.s.ri_min, ro - t)
    if side == 'right':
        o_rad, i_rad = (ro, 0.0, 0.0, ro), (ri, 0.0, 0.0, ri)
    else:
        o_rad, i_rad = (0.0, ro, ro, 0.0), (0.0, ri, ri, 0.0)
    g.black.append(rrect(0, ybot, W, ytop, o_rad))
    g.hole.append(list(reversed(rrect(t, ybot + t, W - t, ytop - t, i_rad))))


def _a(g, W):
    s = g.s
    _bowl(g, W, -s.os, s.xh + s.os, 'right')


def _b(g, W):
    s = g.s
    g.vstem(0, 0, s.asc)
    _bowl(g, W, -s.os, s.xh + s.os, 'left')


def _d(g, W):
    s = g.s
    g.vstem(W - s.sv, 0, s.asc)
    _bowl(g, W, -s.os, s.xh + s.os, 'right')


def _p(g, W):
    s = g.s
    g.vstem(0, s.desc, s.xh + s.os)
    _bowl(g, W, s.desc, s.xh + s.os, 'left')


def _q(g, W):
    s = g.s
    g.vstem(W - s.sv, s.desc, s.xh + s.os)
    _bowl(g, W, s.desc, s.xh + s.os, 'right')


def _g(g, W):
    s = g.s
    # 单层 g：碗 + 右竖尾 + 左下小钩（钩使 g 与 q/p 区分明显）
    yb = s.desc + s.sh
    g.vstem(W - s.sv, s.desc, s.xh + s.os)
    g.hbar(W * 0.45, W - s.sv * 0.5 + 2, yb - s.sh / 2, s.sh)
    _bowl(g, W, -s.os, s.xh + s.os, 'right')


def _c(g, W):
    s = g.s
    _cshape(g, W, -s.os, s.xh + s.os)


def _e(g, W):
    s = g.s
    yb = s.xh * 0.545
    tb = max(s.sh * 0.62, s.xh * 0.085)      # 横杠：不跟着字重缩到看不见
    # 外圆角限幅：留出一段直墙，横杠才挂得住（否则轻字重会变成月牙）
    ro = min(s.ro, s.xh * 0.30)
    g.black.append(rrect(0, -s.os, W, s.xh + s.os, ro))
    # 上碗（内圆角要按字腔自身高度限幅，否则轻字重会变成月牙缝）
    x0i, x1i = s.sv, W - s.sv
    y0u, y1u = yb + tb / 2, s.xh + s.os - s.sv
    ri_u = min(max(0.0, ro - s.sv), (y1u - y0u) * 0.45, (x1i - x0i) * 0.45)
    g.hole.append(list(reversed(rrect(x0i, y0u, x1i, y1u, ri_u))))
    # 下碗：向右贯通，形成开口
    y0d, y1d = s.sv - s.os, yb - tb / 2
    ri_d = min(max(0.0, ro - s.sv), (y1d - y0d) * 0.45, (x1i - x0i) * 0.45)
    g.hole.append(list(reversed(rrect(x0i, y0d, W + 60, y1d, ri_d))))

def _r(g, W):
    s = g.s
    g.vstem(0, 0, s.xh)
    # 只用四分之一圆弧：臂的水平端头停在字高线上（两段弧会把端头拖回半高，变成"г"）
    R = max(s.sv * 1.15, s.xh * 0.24)
    yc = s.xh - s.sv / 2
    x0 = s.sv / 2
    p = Path(x0, yc - R)
    n = 12
    for i in range(1, n + 1):
        th = math.radians(180 - 90 * i / n)
        p.line(x0 + R + R * math.cos(th), yc - R + R * math.sin(th))
    p.line(W - s.sv * 0.30, yc)
    g.spine(p, s.sv)


def _s(g, W):
    s = g.s
    _s_shape(g, W, s.xh, 0.0)


def _t(g, W):
    s = g.s
    g.vstem(W * 0.36, 0, s.asc * 0.86)     # t 的竖笔明显低于 ascender，与 f 拉开
    g.hbar(0, W, s.xh)


def _f(g, W):
    s = g.s
    g.vstem(0, 0, s.asc)
    y0 = s.asc - max(s.sv * 0.58, s.xh * 0.15)   # 钩的落差：离横杠留出白，才不闷成"Ŧ"
    p = Path(s.sv / 2, y0)
    g.arch(p, y0, s.asc, W, n=14)
    g.hbar(0, W * 0.86, s.xh)


def _i(g, W):
    s = g.s
    g.vstem(W / 2 - s.sv / 2, 0, s.xh)
    d = s.sv
    cx = W / 2
    y0 = max(s.xh + s.sv * 0.62, s.asc - s.sv * 1.10)   # 点上缘贴 ascender，轻字重才不会拉成长条
    g.black.append(rrect(cx - d / 2, y0, cx + d / 2, s.asc, d * 0.42))


def _j(g, W):
    s = g.s
    g.vstem(W - s.sv, s.desc * 0.55, s.xh)
    g.black.append(rrect(0, s.desc * 0.72, W, s.desc * 0.05, min(s.ro, s.sv * 0.5)))
    g.hole.append(list(reversed(rrect(s.sv, s.desc * 0.72 + s.sv, W - s.sv,
                                     s.desc * 0.05 + 30, 0))))
    d = s.sv
    cx = W - s.sv / 2          # 点对正竖笔（j 的竖笔靠右）
    y0 = max(s.xh + s.sv * 0.62, s.asc - s.sv * 1.10)   # 点上缘贴 ascender，轻字重才不会拉成长条
    g.black.append(rrect(cx - d / 2, y0, cx + d / 2, s.asc, d * 0.42))


def _l(g, W):
    s = g.s
    g.vstem(W / 2 - s.sv / 2, 0, s.asc)


def _k(g, W):
    s = g.s
    g.vstem(0, 0, s.asc)
    p = Path(s.sv * 0.6, s.xh * 0.42)
    p.line(W, s.xh + s.sd * 0.34)
    g.spine(p, s.sd)
    p2 = Path(s.sv * 0.6, s.xh * 0.46)
    p2.line(W, -s.sd * 0.30)
    g.spine(p2, s.sd)
    g._clip = (0, 0, W, s.xh)


def _v(g, W):
    s = g.s
    p = Path(0, s.xh + s.sd * 0.8)
    p.line(W / 2, 0)
    p.line(W, s.xh + s.sd * 0.8)
    g.spine(p, s.sd, corner=0.0)
    g._clip = (0, 0, W, s.xh)


def _w(g, W):
    s = g.s
    p = Path(0, s.xh + s.sd * 0.8)
    p.line(W * 0.27, 0)
    p.line(W * 0.5, s.xh * 0.60)
    p.line(W * 0.73, 0)
    p.line(W, s.xh + s.sd * 0.8)
    g.spine(p, s.sd, corner=0.0)
    g._clip = (0, 0, W, s.xh)


def _x(g, W):
    s = g.s
    p = Path(0, s.xh + s.sd * 0.3)
    p.line(W, -s.sd * 0.24)
    g.spine(p, s.sd, corner=0.0)
    p2 = Path(0, -s.sd * 0.24)
    p2.line(W, s.xh + s.sd * 0.3)
    g.spine(p2, s.sd, corner=0.0)
    g._clip = (0, 0, W, s.xh)


def _y(g, W):
    s = g.s
    # 右臂 + 尾笔连成一条（尾笔是右臂的延续，弯折平顺、重叠充足）
    jx, jy = W * 0.47, s.desc * 0.40
    p = Path(W, s.xh + s.sd * 0.7)
    p.line(jx, jy)
    p.line(W * 0.10, s.desc)
    g.spine(p, s.sd, corner=0.0)
    p2 = Path(0, s.xh + s.sd * 0.7)
    p2.line(jx, jy)
    g.spine(p2, s.sd, corner=0.0)
    g._clip = (0, s.desc, W, s.xh)


def _z(g, W):
    s = g.s
    g.hbar(0, W, s.xh - s.sh / 2)
    g.hbar(0, W, s.sh / 2)
    p = Path(W, s.xh - s.sh * 0.4)
    p.line(0, s.sh * 0.4)
    g.spine(p, s.sd, corner=0.0)


# ================================================================ 数字
def _d0(g, W):
    s = g.s
    g.ring(0, -s.os, W, s.cap + s.os)


def _d1(g, W):
    s = g.s
    cx = W / 2
    g.vstem(cx - s.sv / 2, 0, s.cap)
    p = Path(cx - s.sv * 1.5, s.cap * 0.68)
    p.line(cx - s.sv / 2 + s.sd * 0.25, s.cap)
    g.spine(p, s.sd * 0.95)
    g.hbar(cx - s.sv * 1.55, cx + s.sv * 1.55, s.sh / 2)


def _d2(g, W):
    s = g.s
    ry = s.cap * 0.26
    rx = W / 2 - s.sv * 0.4
    p = Path(W / 2 - rx * 0.55, s.cap * 0.86)
    p.arc(W / 2, s.cap - ry, rx, 155, -15, err=0.5)
    p.line(0, s.sh * 0.5)
    g.spine(p, s.sv)
    g.hbar(0, W, s.sh / 2)


def _d3(g, W):
    s = g.s
    ry = s.cap * 0.25
    rx = W / 2 - s.sv * 0.5
    cu, cl = s.cap - ry, ry
    p = Path(W / 2 + rx * math.cos(math.radians(150)),
             cu + ry * math.sin(math.radians(150)))
    p.e_arc(W / 2, cu, rx, ry, 150, -58, err=0.4)
    p.line(W / 2 + rx * math.cos(math.radians(112)),
           cl + ry * math.sin(math.radians(112)))
    p.e_arc(W / 2, cl, rx, ry, 112, -152, err=0.4)
    g.spine(p, s.sv)

def _d4(g, W):
    s = g.s
    y = s.cap * 0.30
    p = Path(W * 0.80, s.cap + s.sd * 0.3)
    p.line(W * 0.04, y)
    g.spine(p, s.sd, corner=0.0)
    g.hbar(W * 0.04, W, y, s.sh)
    g.vstem(W * 0.80 - s.sv / 2, 0, s.cap)
    g._clip = (W * 0.0, 0, W, s.cap)

def _d5(g, W):
    s = g.s
    ymid = s.cap * 0.55
    g.hbar(0, W * 0.96, s.cap - s.sh / 2)
    g.vstem(0, ymid, s.cap)
    g.black.append(rrect(0, 0, W, ymid + s.sh * 0.5, min(s.ro, s.cap * 0.20)))
    g.hole.append(list(reversed(rrect(-60, s.sv, W - s.sv, ymid - s.sh * 0.5,
                                     max(0.0, s.ro - s.sv)))))
    _ = ymid


def _d6(g, W):
    s = g.s
    g.ring(0, -s.os, W, s.cap * 0.60)
    p = Path(W * 0.5 - (W * 0.46), s.cap * 0.55)
    p.e_arc(W * 0.5, s.cap * 0.55, W * 0.46, s.cap * 0.45, 180, 22, err=0.4)
    g.spine(p, s.sv)

def _d7(g, W):
    s = g.s
    g.hbar(0, W, s.cap - s.sh / 2)
    p = Path(W - s.sd * 0.2, s.cap - s.sh * 0.3)
    p.line(W * 0.18, 0)
    g.spine(p, s.sd, corner=0.0)


def _d8(g, W):
    s = g.s
    g.ring(0, -s.os, W, s.cap * 0.525, s.sv, s.ro * 0.86, max(s.ro * 0.86 - s.sv, 26))
    g.ring(0, s.cap * 0.475, W, s.cap + s.os, s.sv, s.ro * 0.86, max(s.ro * 0.86 - s.sv, 26))

def _d9(g, W):
    s = g.s
    g.ring(0, s.cap * 0.40, W, s.cap + s.os)
    p = Path(W * 0.5 + W * 0.46, s.cap * 0.45)
    p.e_arc(W * 0.5, s.cap * 0.45, W * 0.46, s.cap * 0.45, 0, -158, err=0.4)
    g.spine(p, s.sv)

def _v_ry(s):
    return s.cap * 0.25


Spec.v_ry = lambda self, s=None: self.cap * 0.25


# ================================================================ 标点
def _dot(g, W, y=None, r=None):
    s = g.s
    y = s.xh * 0.10 if y is None else y
    r = s.sv * 0.56 if r is None else r
    g.black.append(rrect(0, y - r, W, y + r, r))


def _period(g, W):
    s = g.s
    _dot(g, W, s.sv * 0.55, s.sv * 0.55)


def _comma(g, W):
    s = g.s
    _dot(g, W, s.sv * 0.55, s.sv * 0.55)
    p = Path(W * 0.72, s.sv * 0.7)
    p.line(0, -s.sv * 0.75)
    g.spine(p, s.sv * 0.62)


def _colon(g, W):
    s = g.s
    _dot(g, W, s.sv * 0.55, s.sv * 0.55)
    _dot(g, W, s.xh * 0.62, s.sv * 0.55)


def _semicolon(g, W):
    s = g.s
    _comma(g, W)
    _dot(g, W, s.xh * 0.62, s.sv * 0.55)


def _exclam(g, W):
    s = g.s
    g.vstem(0, s.xh * 0.28, s.cap)
    _dot(g, W, s.sv * 0.55, s.sv * 0.55)


def _question(g, W):
    s = g.s
    p = Path(W * 0.04, s.cap * 0.82)
    p.arc(W / 2, s.cap - s.cap * 0.20, W / 2 - s.sv * 0.5, 170, 10, err=0.5)
    p.line(W / 2, s.xh * 0.30)
    g.spine(p, s.sv)
    _dot(g, W, s.sv * 0.55, s.sv * 0.55)
    g.black[-1] = rrect(W / 2 - s.sv * 0.55, s.sv * 0.0,
                        W / 2 + s.sv * 0.55, s.sv * 1.1, s.sv * 0.55)


def _quote(g, W, double=True):
    s = g.s
    w = s.sv * 0.42
    h = s.cap * 0.22
    g.black.append(rrect(0, s.cap - h, w, s.cap, w * 0.4))
    if double:
        g.black.append(rrect(W - w, s.cap - h, W, s.cap, w * 0.4))


def _quotesingle(g, W):
    _quote(g, W, False)


def _quotedbl(g, W):
    _quote(g, W, True)


def _hyphen(g, W):
    s = g.s
    g.hbar(0, W, s.xh * 0.32)


def _endash(g, W):
    s = g.s
    g.hbar(0, W, s.xh * 0.32)


def _emdash(g, W):
    s = g.s
    g.hbar(0, W, s.xh * 0.32)


def _underscore(g, W):
    s = g.s
    g.hbar(0, W, s.desc * 0.55)


def _paren(g, W, sign=1):
    s = g.s
    cy = s.cap * 0.5
    rx = W / 0.42
    ry = (s.cap * 0.5 + s.sh * 0.6) / 0.82
    if sign > 0:
        cx, a0, a1 = rx, 126, 234
    else:
        cx, a0, a1 = W - rx, -54, 54
    p = Path(cx + rx * math.cos(math.radians(a0)), cy + ry * math.sin(math.radians(a0)))
    p.e_arc(cx, cy, rx, ry, a0, a1, err=0.5)
    g.spine(p, s.sh * 0.86)


def _parenleft(g, W):
    _paren(g, W, 1)


def _parenright(g, W):
    _paren(g, W, -1)


def _bracket(g, W, sign=1):
    s = g.s
    if sign > 0:
        g.vstem(0, -s.sh * 0.9, s.cap + s.sh * 0.9)
        g.hbar(0, W, s.cap + s.sh * 0.45, s.sh * 0.9)
        g.hbar(0, W, -s.sh * 0.45, s.sh * 0.9)
    else:
        g.vstem(W - s.sv * 0.9, -s.sh * 0.9, s.cap + s.sh * 0.9, s.sv * 0.9)
        g.hbar(0, W, s.cap + s.sh * 0.45, s.sh * 0.9)
        g.hbar(0, W, -s.sh * 0.45, s.sh * 0.9)


def _bracketleft(g, W):
    _bracket(g, W, 1)


def _bracketright(g, W):
    _bracket(g, W, -1)


def _slash(g, W):
    s = g.s
    p = Path(0, s.desc * 0.3)
    p.line(W, s.asc)
    g.spine(p, s.sd * 0.86)


def _backslash(g, W):
    s = g.s
    p = Path(W, s.desc * 0.3)
    p.line(0, s.asc)
    g.spine(p, s.sd * 0.86)


def _bar(g, W):
    s = g.s
    g.vstem(0, s.desc * 0.3, s.asc)


def _plus(g, W):
    s = g.s
    y = s.xh * 0.42
    g.hbar(0, W, y)
    g.vstem(W / 2 - s.sh / 2, y - W / 2, y + W / 2, s.sh)


def _equal(g, W):
    s = g.s
    y = s.xh * 0.42
    gap = s.sh * 1.35
    g.hbar(0, W, y - gap / 2)
    g.hbar(0, W, y + gap / 2)


def _less(g, W):
    s = g.s
    p = Path(W, s.xh * 0.62)
    p.line(0, s.xh * 0.34)
    p.line(W, s.xh * 0.06)
    g.spine(p, s.sh)


def _greater(g, W):
    s = g.s
    p = Path(0, s.xh * 0.62)
    p.line(W, s.xh * 0.34)
    p.line(0, s.xh * 0.06)
    g.spine(p, s.sh)


def _asterisk(g, W):
    s = g.s
    cy = s.cap * 0.80
    cx = W / 2
    r = W * 0.5
    for a in (90, 210, 330):
        th = math.radians(a)
        p = Path(cx, cy)
        p.line(cx + r * math.cos(th), cy + r * math.sin(th))
        g.spine(p, s.sh * 0.8)
    for a in (30, 150, 270):
        th = math.radians(a)
        p = Path(cx, cy)
        p.line(cx + r * math.cos(th), cy + r * math.sin(th))
        g.spine(p, s.sh * 0.8)


def _hash(g, W):
    s = g.s
    t = s.sh * 1.02
    p1 = Path(W * 0.20, s.cap * 0.10)
    p1.line(W * 0.36, s.cap * 0.92)
    g.spine(p1, t)
    p2 = Path(W * 0.64, s.cap * 0.10)
    p2.line(W * 0.80, s.cap * 0.92)
    g.spine(p2, t)
    g.hbar(0, W, s.cap * 0.62, t * 0.92)
    g.hbar(0, W, s.cap * 0.34, t * 0.92)


def _percent(g, W):
    s = g.s
    d = s.cap * 0.33
    t = s.sh * 0.62
    o = rrect(0, s.cap - d, d, s.cap, d * 0.5)
    i = list(reversed(rrect(t, s.cap - d + t, d - t, s.cap - t, max((d / 2 - t), 2))))
    g.black.append(o)
    g.hole.append(i)
    o2 = rrect(W - d, 0, W, d, d * 0.5)
    i2 = list(reversed(rrect(W - d + t, t, W - t, d - t, max((d / 2 - t), 2))))
    g.black.append(o2)
    g.hole.append(i2)
    p = Path(d * 0.55, 0)
    p.line(W - d * 0.55, s.cap)
    g.spine(p, s.sd * 0.62)


def _at(g, W):
    s = g.s
    t = s.sh * 0.78
    R = min(s.ro, s.cap * 0.46)
    g.black.append(rrect(0, 0, W, s.cap, R))
    g.hole.append(list(reversed(rrect(t, t, W - t, s.cap - t, max(0.0, R - t)))))
    # 内圈 a：先单独算成轮廓，再作为"岛"叠回去
    at = G(s)
    ax0, ax1 = W * 0.29, W * 0.71
    ay0, ay1 = s.cap * 0.20, s.cap * 0.60
    ta = s.sh * 0.52
    at.black.append(rrect(ax0, ay0, ax1, ay1, s.cap * 0.12))
    at.hole.append(list(reversed(rrect(ax0 + ta, ay0 + ta,
                                      ax1 - ta, ay1 - ta, s.cap * 0.05))))
    at.black.append(rrect(ax1 - ta, ay0, ax1, ay1 * 0.97, ta * 0.4))
    g.top.append(at.to_contours())


def _amp(g, W):
    s = g.s
    tw = s.sv * 0.86
    # 上环
    g.black.append(rrect(W * 0.06, s.cap * 0.56, W * 0.66, s.cap, s.cap * 0.14))
    g.hole.append(list(reversed(rrect(W * 0.06 + tw, s.cap * 0.56 + tw,
                                      W * 0.66 - tw, s.cap - tw, s.cap * 0.06))))
    # 下环（右上开口）
    g.black.append(rrect(W * 0.04, 0, W * 0.78, s.cap * 0.52, s.cap * 0.16))
    g.hole.append(list(reversed(rrect(W * 0.04 + tw, tw, W * 0.78 + 40,
                                      s.cap * 0.52 - tw, s.cap * 0.08))))
    # 撇出的尾巴
    p = Path(W * 0.52, s.cap * 0.44)
    p.line(W, -s.os)
    g.spine(p, s.sd * 0.9)
    g._clip = (0, -s.os - 40, W, s.cap)


def _dollar(g, W):
    s = g.s
    _S(g, W)
    g.vstem(W / 2 - s.sv * 0.32, s.desc * 0.55, s.cap + s.sh * 0.7, s.sv * 0.64)


def _degree(g, W):
    s = g.s
    c = s.cap * 0.16
    g.ring(W / 2 - c, s.cap - 2 * c, W / 2 + c, s.cap, s.sv * 0.42, c * 0.9, c * 0.5)


def _bullet(g, W):
    s = g.s
    r = s.xh * 0.14
    g.black.append(rrect(W / 2 - r, s.xh * 0.36, W / 2 + r, s.xh * 0.36 + 2 * r, r))


def _ellipsis(g, W):
    s = g.s
    r = s.sv * 0.5
    for i in range(3):
        x = i * (W - 2 * r) / 2
        g.black.append(rrect(x, s.sv * 0.55 - r, x + 2 * r, s.sv * 0.55 + r, r))


def _guillemet(g, W, sign=1):
    s = g.s
    y = s.xh * 0.34
    hh = s.xh * 0.26
    if sign > 0:
        p = Path(W * 0.52, y + hh)
        p.line(W * 0.06, y)
        p.line(W * 0.52, y - hh)
        g.spine(p, s.sh * 0.95)
        p2 = Path(W, y + hh)
        p2.line(W * 0.54, y)
        p2.line(W, y - hh)
        g.spine(p2, s.sh * 0.95)
    else:
        p = Path(W * 0.48, y + hh)
        p.line(W * 0.94, y)
        p.line(W * 0.48, y - hh)
        g.spine(p, s.sh * 0.95)
        p2 = Path(0, y + hh)
        p2.line(W * 0.46, y)
        p2.line(0, y - hh)
        g.spine(p2, s.sh * 0.95)


def _guillemotleft(g, W):
    _guillemet(g, W, 1)


def _guillemotright(g, W):
    _guillemet(g, W, -1)


def _euro(g, W):
    s = g.s
    y0 = s.cap * 0.40
    y1 = s.cap * 0.62
    g.black.append(rrect(W * 0.10, -s.os, W, s.cap + s.os,
                         min(s.ro, (s.cap + 2 * s.os) / 2 * 0.5)))
    g.hole.append(list(reversed(rrect(W * 0.10 + s.sv, s.sv - s.os, W - s.sv,
                                     s.cap - s.sv + s.os,
                                     max(0.0, s.ro - s.sv)))))
    g.cut.append(rrect(W - s.sv - 2, s.cap * 0.26, W + 40, s.cap * 0.74, 0))
    g.top.append([rrect(0, y1 - s.sh * 0.41, W * 0.74, y1 + s.sh * 0.41, s.sh * 0.4)])
    g.top.append([rrect(0, y0 - s.sh * 0.41, W * 0.62, y0 + s.sh * 0.41, s.sh * 0.4)])


def _yen(g, W):
    s = g.s
    p = Path(0, s.cap + s.sd * 0.3)
    p.line(W / 2, s.cap * 0.34)
    p.line(W, s.cap + s.sd * 0.3)
    g.spine(p, s.sd)
    g.vstem(W / 2 - s.sv / 2, 0, s.cap * 0.40)
    g.hbar(0, W, s.cap * 0.30)
    g.hbar(0, W, s.cap * 0.12)


def _sterling(g, W):
    s = g.s
    p = Path(W * 0.86, s.cap * 0.86)
    p.arc(W * 0.50, s.cap * 0.86, s.cap * 0.18, 10, 150, err=0.5)
    p.line(0, s.cap * 0.30)
    g.spine(p, s.sv)
    g.hbar(0, W, s.cap * 0.46)
    g.hbar(0, W, s.sh / 2)


def _plusminus(g, W):
    s = g.s
    y = s.xh * 0.52
    g.hbar(0, W, y)
    g.vstem(W / 2 - s.sh / 2, y - W / 2, y + W / 2, s.sh)
    g.hbar(0, W, s.xh * 0.14)


def _multiply(g, W):
    s = g.s
    m = W / 2
    y = s.xh * 0.40
    p1 = Path(0, y - m)
    p1.line(W, y + m)
    g.spine(p1, s.sh)
    p2 = Path(0, y + m)
    p2.line(W, y - m)
    g.spine(p2, s.sh)


def _divide(g, W):
    s = g.s
    y = s.xh * 0.40
    r = s.sv * 0.42
    dy = W * 0.26
    g.hbar(0, W, y)
    g.black.append(rrect(W / 2 - r, y + dy - r, W / 2 + r, y + dy + r, r))
    g.black.append(rrect(W / 2 - r, y - dy - r, W / 2 + r, y - dy + r, r))


# ---------------------------------------------------------------- 注册
GLYPHS = {
    'H': (_H, 620), 'I': (_I, 152), 'J': (_J, 452), 'L': (_L, 545),
    'E': (_E, 588), 'F': (_F, 566), 'T': (_T, 620), 'P': (_P, 598),
    'B': (_B, 618), 'R': (_R, 630), 'D': (_D, 660), 'O': (_O, 668),
    'C': (_C, 642), 'G': (_G, 664), 'S': (_S, 604), 'U': (_U, 646),
    'Q': (_Q, 668), 'M': (_M, 792), 'N': (_N, 648), 'A': (_A, 664),
    'V': (_V, 660), 'W': (_W, 872), 'X': (_X, 644), 'Y': (_Y, 644),
    'K': (_K, 636), 'Z': (_Z, 594),

    'n': (_n, 502), 'm': (_m, 764), 'h': (_h, 502), 'u': (_u, 500),
    'o': (_o, 520), 'a': (_a, 512), 'b': (_b, 512), 'd': (_d, 512),
    'p': (_p, 512), 'q': (_q, 512), 'g': (_g, 512), 'c': (_c, 474),
    'e': (_e, 496), 'r': (_r, 360), 's': (_s, 436), 't': (_t, 352),
    'f': (_f, 344), 'i': (_i, 158), 'j': (_j, 190), 'l': (_l, 152),
    'k': (_k, 474), 'v': (_v, 466), 'w': (_w, 682), 'x': (_x, 472),
    'y': (_y, 466), 'z': (_z, 426),

    '0': (_d0, 560), '1': (_d1, 560), '2': (_d2, 560), '3': (_d3, 560),
    '4': (_d4, 560), '5': (_d5, 560), '6': (_d6, 560), '7': (_d7, 560),
    '8': (_d8, 560), '9': (_d9, 560),

    '.': (_period, 150), ',': (_comma, 150), ':': (_colon, 150),
    ';': (_semicolon, 170), '!': (_exclam, 160), '?': (_question, 470),
    "'": (_quotesingle, 150), '"': (_quotedbl, 300),
    '-': (_hyphen, 300), '\u2013': (_endash, 500), '\u2014': (_emdash, 700),
    '_': (_underscore, 500),
    '(': (_parenleft, 220), ')': (_parenright, 220),
    '[': (_bracketleft, 240), ']': (_bracketright, 240),
    '/': (_slash, 420), '\\': (_backslash, 420), '|': (_bar, 150),
    '+': (_plus, 520), '=': (_equal, 480),
    '<': (_less, 420), '>': (_greater, 420),
    '*': (_asterisk, 380), '#': (_hash, 560), '%': (_percent, 620),
    '@': (_at, 700), '&': (_amp, 620), '$': (_dollar, 610),
    '\u00b0': (_degree, 300), '\u2022': (_bullet, 300),
    '\u2026': (_ellipsis, 560), '\u00ab': (_guillemotleft, 480),
    '\u00bb': (_guillemotright, 480),
    '\u20ac': (_euro, 600), '\u00a5': (_yen, 600), '\u00a3': (_sterling, 590),
    '\u00b1': (_plusminus, 520), '\u00d7': (_multiply, 500),
    '\u00f7': (_divide, 500),
    ' ': (None, 260),
}

SPECIAL_WIDTHS = {'I': 0, 'i': 0, 'l': 0}


def width_of(ch, spec):
    fn, w = GLYPHS[ch]
    if w:
        return w * spec.wscale
    base = {'I': spec.sv, 'i': spec.sv, 'l': spec.sv}
    return base[ch]


def draw(ch, spec):
    """返回该字符的轮廓（已按字体宽度缩放）"""
    fn, _ = GLYPHS[ch]
    if fn is None:
        return []
    W = width_of(ch, spec)
    g = G(spec)
    fn(g, W)
    clip_box = getattr(g, '_clip', None)
    cs = g.to_contours()
    if clip_box:
        cs = shapes.clip(cs, *clip_box)
    return cs
