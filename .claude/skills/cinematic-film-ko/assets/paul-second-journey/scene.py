"""바울의 2차 선교여행 (사도행전 15:36-18:22), 약 1분. 한국어 예제.

One camera over one map of the eastern Mediterranean, with no photographs: places, routes, verse
cards and three small drawings (a ship, a prison window, a temple front). The coastline is modern
and the inland route is approximate, because Acts names the towns and not the roads.

World units are 4K pixels at zoom 1. doc.W(line, "단어") searches the spoken text in script.json.
"""
import math

import skia

from engine import (HILITE, WHITE, BigText, Film, GeoMap, Item, PaperDoc, Route, Stamp, XMarker,
                    ease_in_out, ease_out_cubic, paint, partial_path, ramp)

K = 80000
NAVY = (30, 44, 58)
ROUTE = (150, 34, 24)
MAP = dict(sheet=(236, 226, 204), water=(122, 156, 164), land=(222, 206, 170), border=(120, 98, 66), neighbor=(200, 190, 160),
           neighbor_line=(120, 98, 66), dark=(90, 80, 60), dark_line=(60, 50, 40), frame=(90, 70, 46), relief=0.2)


class Ship(Item):
    """A small sailing ship that follows a Route while the route draws itself."""
    z = 34

    def __init__(self, route, k=1.0, t_out=None):
        super().__init__(route.t_in, t_out, None, False)
        self.r, self.k = route, k

    def bounds(self, res):
        return self.r.box.makeOutset(500, 500)

    def draw(self, c, res, t):
        a = ramp(t, self.t_in, 0.25) * self.fade(t)
        if a <= 0:
            return
        pm = skia.PathMeasure(self.r.p, False)
        u = ease_in_out(ramp(t, self.r.t_in, self.r.dur))
        pos, tan = pm.getPosTan(pm.getLength() * u)
        face = 1 if tan.x() >= 0 else -1
        c.save(); c.translate(pos.x(), pos.y() - 40 * self.k + 10 * math.sin(t * 3)); c.scale(face * self.k, self.k); c.rotate(3 * math.sin(t * 2.2))
        hull = skia.Path(); hull.moveTo(-210, 0); hull.quadTo(-160, 110, -60, 115); hull.lineTo(90, 115); hull.quadTo(190, 105, 240, -30)
        hull.quadTo(120, 30, -210, 0); hull.close()
        sail = skia.Path(); sail.moveTo(-120, -300); sail.lineTo(130, -300); sail.quadTo(215, -170, 140, -50); sail.lineTo(-130, -50)
        sail.quadTo(-50, -170, -120, -300); sail.close()
        c.save(); c.translate(10, 18); c.drawPath(hull, paint((0, 0, 0), 0.35 * a, blur=14)); c.restore()
        c.drawLine(0, 10, 0, -340, paint((74, 48, 28), a, stroke=16))
        c.drawPath(sail, paint((248, 242, 226), a)); c.drawPath(sail, paint(ROUTE, a, stroke=9))
        c.drawPath(hull, paint((92, 56, 32), a)); c.drawPath(hull, paint((48, 28, 16), a, stroke=8))
        c.restore()


class PrisonWindow(Item):
    """A barred window at night; warm light rises behind the bars at t_glow."""
    z = 14

    def __init__(self, x, y, w, t_in, t_glow, t_out=None):
        super().__init__(t_in, t_out)
        self.x, self.y, self.w, self.h, self.tg = x, y, w, w * 0.86, t_glow

    def bounds(self, res):
        return skia.Rect.MakeLTRB(self.x - self.w, self.y - self.w, self.x + self.w, self.y + self.w)

    def cues(self):
        return [("pop", self.t_in, 0.7, {})]

    def draw(self, c, res, t):
        a = ramp(t, self.t_in, 0.2) * self.fade(t)
        if a <= 0:
            return
        w, h = self.w, self.h
        c.save(); c.translate(self.x, self.y)
        o = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
        c.drawRect(o.makeOffset(14, 34), paint((0, 0, 0), 0.5 * a, blur=36))
        c.drawRect(o, paint((92, 84, 74), a))
        bh = h / 7                                               # stone courses
        for r in range(8):
            yy = -h / 2 + r * bh
            c.drawLine(-w / 2, yy, w / 2, yy, paint((62, 56, 48), a, stroke=8))
            for q in range(6):
                xx = -w / 2 + (q + (0.5 if r % 2 else 0)) * w / 5
                if r < 7 and xx < w / 2:
                    c.drawLine(xx, yy, xx, yy + bh, paint((62, 56, 48), a, stroke=8))
        win = skia.Rect.MakeXYWH(-w * 0.3, -h * 0.32, w * 0.6, h * 0.6)
        c.drawRect(win, paint((14, 18, 32), a))
        g = ease_out_cubic(ramp(t, self.tg, 1.0)) * (0.92 + 0.08 * math.sin(t * 7))
        if g > 0:
            c.save(); c.clipRect(win)
            p = skia.Paint(AntiAlias=True)
            p.setShader(skia.GradientShader.MakeRadial(skia.Point(0, h * 0.2), w * 0.45,
                                                       [skia.Color(255, 206, 110, int(245 * g * a)), skia.Color(226, 130, 40, int(150 * g * a)), skia.Color(60, 30, 20, 0)]))
            c.drawRect(win, p); c.restore()
        for i in range(5):
            x = win.left() + win.width() * (i + 0.5) / 5
            c.drawLine(x, win.top(), x, win.bottom(), paint((26, 24, 24), a, stroke=w * 0.026))
        c.drawLine(win.left(), 0, win.right(), 0, paint((26, 24, 24), a, stroke=w * 0.02))
        c.drawRect(win, paint((52, 46, 40), a, stroke=w * 0.03))
        c.restore()


class Temple(Item):
    """A Greek temple front whose lines draw on."""
    z = 14

    def __init__(self, x, y, w, t_in, t_out=None, rgb=(250, 244, 228)):
        super().__init__(t_in, t_out)
        self.x, self.y, self.w, self.rgb = x, y, w, rgb
        p = skia.Path(); h = w * 0.62
        for k, yy in enumerate((h / 2, h / 2 - w * 0.05)):
            p.moveTo(-w / 2 + k * w * 0.03, yy); p.lineTo(w / 2 - k * w * 0.03, yy)
        for i in range(6):
            x0 = -w * 0.4 + i * w * 0.16
            for d in (-0.024, 0.024):
                p.moveTo(x0 + d * w, h / 2 - w * 0.05); p.lineTo(x0 + d * w * 0.8, -h * 0.16)
        p.moveTo(-w * 0.45, -h * 0.16); p.lineTo(w * 0.45, -h * 0.16)
        p.moveTo(-w * 0.45, -h * 0.25); p.lineTo(w * 0.45, -h * 0.25); p.lineTo(0, -h / 2); p.lineTo(-w * 0.45, -h * 0.25)
        self.p = p

    def bounds(self, res):
        return skia.Rect.MakeLTRB(self.x - self.w, self.y - self.w, self.x + self.w, self.y + self.w)

    def cues(self):
        return [("pencil", self.t_in, 0.6, {"dur": 1.0})]

    def draw(self, c, res, t):
        a = self.fade(t)
        c.save(); c.translate(self.x, self.y)
        seg = partial_path(self.p, ease_out_cubic(ramp(t, self.t_in, 1.1)))
        c.save(); c.translate(8, 16); c.drawPath(seg, paint((0, 0, 0), 0.5 * a, stroke=self.w * 0.014, blur=10)); c.restore()
        c.drawPath(seg, paint(self.rgb, a, stroke=self.w * 0.012))
        c.restore()


def build_film(doc):
    L, E, W = doc.L, doc.E, doc.W
    film = Film(doc.duration, fps=30, look="wall")
    film.look.update(vignette=0.5, glow=0.12, grain=0.012)
    shot, add = film.shot, film.add

    m = add(GeoMap(doc.map("aegean"), K, look=MAP, relief_tile=7000))
    P = m.place
    ant, derbe, lystra, troas = P("안디옥"), P("더베"), P("루스드라"), P("드로아")
    nea, phil, thes, bere = P("네압볼리"), P("빌립보"), P("데살로니가"), P("베뢰아")
    ath, cor, eph, caes, tarsus = P("아덴"), P("고린도"), P("에베소"), P("가이사랴"), P("다소")
    dark = dict(label_rgb=(40, 26, 16), shadow=False)

    def mark(p, name, t, side="right", size=2.3, ls=145, **k):
        return add(XMarker(*p, name, t_in=t, side=side, size=size, label_size=ls, **{**dark, **k}))

    def go(a, b, t, dur, bend=0.12, **k):
        return add(Route(a, b, t_in=t, dur=dur, bend=bend, width=k.pop("width", 54), rgb=k.pop("rgb", ROUTE), **k))

    def region(text, x, y, t, size=430, **k):
        return add(BigText(text, x, y, size, t, font="serif", rgb=(110, 84, 54), track=0.3, shadow=False, grunge=False, z=2, **k))

    # ============================================================ 1-2 드로아의 밤, 환상
    mark(troas, "드로아", W(1, "드로아") - 0.1, side="left", size=2.6)
    verse = add(PaperDoc(1250, -4550, 3000, 1330, rot=-1.0, t_in=L(2) - 0.4, t_out=E(2) + 0.5, rows=0, z=40,
                         header=(("사도행전 16:9 (개역개정)", 120, "label"), ("“마게도냐로 건너와서", 262, "serif"), ("우리를 도우라”", 262, "serif"))))
    title_t = E(2) + 0.75
    add(BigText("바울의 2차 선교여행", 600, -2350, 900, title_t, t_out=L(3) - 0.35, rgb=WHITE, bar=NAVY, bar_h=1.12, hit=0.6, z=80))
    film.cue("boom", title_t, 0.5)
    shot(0.0, -700, -2600, 0.42, -1.0, strength=0.6)
    shot(W(1, "드로아") + 0.2, troas[0] - 200, troas[1] + 250, 0.8, -0.5, strength=0.6)
    shot(E(1) - 0.2, troas[0] - 100, troas[1] + 200, 0.84, -0.4, strength=0.6)
    shot(L(2) + 0.25, 1150, -4350, 0.86, 0.3)
    shot(E(2) + 0.2, 1250, -4330, 0.92, 0.6)
    shot(title_t + 0.3, 600, -2850, 0.44, 0.0, strength=0.45)
    shot(L(3) - 0.5, 700, -2800, 0.41, 0.0, strength=0.45)

    # ============================================================ 3-6 안디옥에서 막힌 길까지
    mark(ant, "수리아 안디옥", L(3) + 0.1, side="left", size=2.6)
    shot(L(3) + 0.9, ant[0] - 700, ant[1] + 250, 0.62, 0.4)
    shot(E(3) + 0.1, ant[0] - 800, ant[1] + 200, 0.6, 0.3)
    go(ant, tarsus, L(4) + 0.2, 1.0, 0.5)
    go(tarsus, derbe, L(4) + 1.2, 1.3, 0.12)
    mark(derbe, "더베", L(4) + 2.4, side="right", size=2.0)
    add(BigText("바울 + 실라", 9300, -1000, 420, W(4, "실라") - 0.1, t_out=L(5) - 0.2, bar=NAVY, bar_h=1.2, z=30))
    shot(W(4, "바울은"), 8900, 300, 0.52, 0.0)
    shot(E(4), 8300, 0, 0.5, -0.2)
    go(derbe, lystra, L(5) - 0.1, 0.6, 0.1)
    mark(lystra, "루스드라", L(5) + 0.2, side="left", size=2.0)
    add(BigText("+ 디모데", 6000, -1430, 420, W(5, "디모데") - 0.1, t_out=L(6) + 0.3, rgb=(30, 26, 22), bar=HILITE, bar_h=1.2, shadow=False, z=30))
    shot(L(5) + 0.6, 6100, -950, 0.62, -0.4)
    shot(E(5) + 0.1, 6000, -980, 0.68, -0.6)

    turn = (3900, -2550)                                        # somewhere in Phrygia: the text gives no town
    region("아시아", 1700, -2050, W(6, "아시아") - 0.3)
    region("비두니아", 4200, -4750, W(6, "비두니아") - 0.3)
    go(lystra, turn, L(6) + 0.1, 0.9, -0.12)
    go(turn, (2550, -2150), W(6, "아시아"), 0.7, 0.05, width=30, rgb=(120, 100, 76), t_out=L(7))
    go(turn, (4150, -4350), W(6, "비두니아"), 0.7, 0.05, width=30, rgb=(120, 100, 76), t_out=L(7))
    hit = W(6, "막으셨") - 0.05
    add(Stamp("막힘", 1500, -2950, size=560, rot=-9, t_in=hit, t_out=E(6) + 0.25))
    add(Stamp("막힘", 6150, -4850, size=560, rot=7, t_in=hit + 0.28, t_out=E(6) + 0.25))
    shot(L(6) + 1.0, 4000, -1900, 0.46, 0.0, strength=0.4)
    shot(W(6, "비두니아"), 3700, -2950, 0.42, 0.2, strength=0.35)
    shot(E(6) + 0.3, 3700, -3050, 0.44, 0.5, strength=0.4)

    # ============================================================ 7-11 바다를 건너 마게도냐와 아가야로
    go(turn, troas, E(6) + 0.35, 1.2, 0.1)
    region("마게도냐", -4900, -6020, W(7, "바울은") - 0.2, t_out=E(8))
    region("마게도냐", -4900, -6020, L(12) + 1.0)
    sea = go(troas, nea, W(7, "바울은") - 0.1, 2.0, 0.16)
    add(Ship(sea, 1.5, t_out=L(8) + 0.3))
    shot(L(7) + 0.7, -500, -3900, 0.55, 0.0)
    shot(W(7, "바울은") + 0.3, -1500, -4350, 0.6, -0.3)
    shot(E(7) + 0.2, -3000, -5150, 0.62, -0.5)
    go(nea, phil, L(8) - 0.1, 0.4, 0.0)
    mark(phil, "빌립보", L(8) + 0.1, side="right", size=2.0)
    add(PaperDoc(-1200, -7000, 2100, 1150, rot=1.4, t_in=W(8, "자색") - 0.1, t_out=E(8) + 0.15, rows=0, z=20,
                 header=(("루디아", 330, "serif"), ("두아디라의 자색 옷감 장사", 122, "label"), ("사도행전 16:14", 100, "labelm"))))
    shot(W(8, "자색") + 0.3, -1500, -6400, 0.68, 0.4)
    shot(E(8) + 0.1, -1350, -6550, 0.75, 0.7)
    add(PrisonWindow(-3900, -7850, 1900, W(9, "갇힌") - 0.5, W(9, "한밤중") - 0.1, t_out=L(12)))
    add(BigText("사도행전 16:25", -3900, -6730, 190, W(9, "찬송"), t_out=L(12), rgb=(30, 26, 22), bar=HILITE, bar_h=1.2, shadow=False, z=30))
    shot(W(9, "갇힌"), -3800, -7300, 0.68, -0.2)
    shot(E(9) + 0.1, -3880, -7380, 0.75, -0.6)
    go(phil, thes, L(10) - 0.2, 0.7, -0.08)
    go(thes, bere, L(10) + 0.7, 0.4, -0.05)
    mark(thes, "데살로니가", L(10) + 0.3, side="right", size=2.0)
    mark(bere, "베뢰아", W(10, "베뢰아"), side="left", size=2.0)
    go(bere, ath, W(10, "베뢰아") + 0.4, 1.3, 0.22)
    mark(ath, "아덴", W(10, "아덴") - 0.2, side="right", size=2.0)
    add(Temple(-1900, -2350, 1700, W(10, "철학") - 0.1, t_out=film.duration - 5.2))
    shot(L(10) + 0.5, -4600, -4750, 0.55, 0.0)
    shot(W(10, "철학") + 0.3, -3300, -2500, 0.55, 0.3)
    shot(E(10) + 0.1, -2900, -1900, 0.66, 0.4)
    go(ath, cor, L(11) - 0.1, 0.5, 0.2)
    mark(cor, "고린도", L(11) + 0.2, side="left", size=2.0)
    region("아가야", -5400, -2150, L(11) + 0.1, size=330)
    add(BigText("1년 6개월", -6300, -250, 700, W(11, "일 년") - 0.1, t_out=L(12) + 0.2, rgb=(30, 26, 22), bar=HILITE, bar_h=1.15, shadow=False, hit=0.6))
    shot(W(11, "일 년") + 0.1, -5500, -650, 0.6, -0.4)
    shot(E(11) + 0.2, -5650, -550, 0.66, -0.6)

    # ============================================================ 12-13 돌아오는 길, 전체 여정
    r1 = go(cor, eph, L(12) - 0.2, 1.3, 0.14)
    mark(eph, "에베소", L(12) + 0.6, side="right", size=2.0)
    r2 = go(eph, caes, L(12) + 1.2, 1.7, 0.12)
    mark(caes, "가이사랴", W(12, "가이사랴"), side="left", size=2.3)
    go(caes, ant, L(12) + 2.95, 1.1, 0.16)
    add(Ship(r1, 1.5, t_out=L(12) + 1.0)); add(Ship(r2, 1.8, t_out=E(12) + 0.4))
    shot(L(12) + 0.7, -900, -500, 0.42, 0.0, strength=0.35)
    shot(W(12, "가이사랴") + 0.5, 4600, 4300, 0.235, 0.1, strength=0.2)
    shot(E(12) + 0.1, 4700, 4600, 0.225, 0.0, strength=0.15)
    over = W(13, "바다를") - 0.35                                 # the sea crossing, once more in yellow
    again = add(Route(troas, nea, t_in=over, dur=1.4, bend=0.16, width=150, rgb=HILITE)); again.z = 29
    add(Ship(again, 1.7))
    shot(over, 300, -900, 0.19, 0.0, strength=0.1)
    shot(film.duration, 1950, 200, 0.148, 0.0, strength=0.05)

    film.fade_in, film.fade_out = 0.9, 1.6
    return film
