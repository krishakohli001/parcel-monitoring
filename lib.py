"""Small drawing helpers for the overview PDF (Pillow only). Coordinates are in a 1240 x 1754 page (A4 at 150 dpi);
everything is drawn at 2x so the PDF is 300 dpi."""
import math
from PIL import Image, ImageDraw, ImageFont

S = 2
W, H = 1240, 1754
NAVY = (11, 42, 91)
BLUE = (31, 95, 191)
MID = (74, 144, 226)
SKY = (150, 196, 240)
LIGHT = (220, 235, 250)
PALE = (242, 247, 253)
INK = (25, 40, 65)
GREY = (95, 110, 135)
WHITE = (255, 255, 255)

_FONTS = {}
FDIR = "/System/Library/Fonts/Supplemental/"


def font(size, bold=False, italic=False):
    key = (size, bold, italic)
    if key not in _FONTS:
        name = "Verdana" + (" Bold" if bold else "") + (" Italic" if italic and not bold else "")
        _FONTS[key] = ImageFont.truetype(FDIR + name + ".ttf", int(size * S))
    return _FONTS[key]


def wrap(t, f, maxw):
    lines = []
    for para in t.split("\n"):
        words, cur = para.split(" "), ""
        for w in words:
            trial = (cur + " " + w).strip()
            if f.getlength(trial) <= maxw * S or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


class Pg:
    def __init__(self, bg=WHITE):
        self.im = Image.new("RGB", (W * S, H * S), bg)
        self.d = ImageDraw.Draw(self.im)

    # ---- primitives
    def sc(self, v):
        return [int(round(a * S)) for a in v]

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, w=2, r=0):
        self.d.rounded_rectangle(self.sc([x0, y0, x1, y1]), radius=r * S, fill=fill,
                                 outline=outline, width=int(w * S) if outline else 0)

    def ell(self, cx, cy, rx, ry=None, fill=None, outline=None, w=2):
        ry = rx if ry is None else ry
        self.d.ellipse(self.sc([cx - rx, cy - ry, cx + rx, cy + ry]), fill=fill,
                       outline=outline, width=int(w * S) if outline else 0)

    def poly(self, pts, fill=None, outline=None, w=2):
        self.d.polygon([(int(x * S), int(y * S)) for x, y in pts], fill=fill, outline=outline)
        if outline and w > 1:
            self.line(pts + [pts[0]], outline, w)

    def line(self, pts, fill=BLUE, w=3, dash=None):
        if not dash:
            self.d.line([(x * S, y * S) for x, y in pts], fill=fill, width=int(w * S), joint="curve")
            return
        on, off = dash
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            n = int(L // (on + off)) + 1
            for i in range(n):
                a = i * (on + off) / L
                b = min(a + on / L, 1)
                if a >= 1:
                    break
                self.d.line([((x0 + (x1 - x0) * a) * S, (y0 + (y1 - y0) * a) * S),
                             ((x0 + (x1 - x0) * b) * S, (y0 + (y1 - y0) * b) * S)], fill=fill, width=int(w * S))

    def drect(self, x0, y0, x1, y1, fill=BLUE, w=2, dash=(10, 6)):
        self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], fill, w, dash)

    def arrow(self, pts, fill=BLUE, w=4, head=16, dash=None):
        x0, y0 = pts[-2]
        x1, y1 = pts[-1]
        ang = math.atan2(y1 - y0, x1 - x0)
        bx, by = x1 - head * 0.8 * math.cos(ang), y1 - head * 0.8 * math.sin(ang)
        self.line(pts[:-1] + [(bx, by)], fill, w, dash)
        a = math.pi / 7
        self.poly([(x1, y1), (x1 - head * math.cos(ang - a), y1 - head * math.sin(ang - a)),
                   (x1 - head * math.cos(ang + a), y1 - head * math.sin(ang + a))], fill=fill)

    def text(self, x, y, t, size=22, bold=False, fill=INK, anchor="l", maxw=None, lh=1.38, italic=False):
        f = font(size, bold, italic)
        lines = wrap(t, f, maxw) if maxw else t.split("\n")
        a = {"l": "la", "c": "ma", "r": "ra"}[anchor]
        for ln in lines:
            self.d.text((x * S, y * S), ln, font=f, fill=fill, anchor=a)
            y += size * lh
        return y

    def textheight(self, t, size, maxw, lh=1.38, bold=False):
        return len(wrap(t, font(size, bold), maxw)) * size * lh

    # ---- layout pieces
    def header(self, n, title, sub, total):
        self.rect(0, 0, W, 128, fill=NAVY)
        self.rect(0, 128, W, 134, fill=MID)
        self.text(70, 30, title, 34, True, WHITE)
        self.text(70, 82, sub, 18, False, SKY)
        self.line([(70, 1690), (W - 70, 1690)], SKY, 2)
        self.text(70, 1704, "Warehouse parcel monitoring: project overview", 15, False, GREY)
        self.text(W - 70, 1704, f"Page {n} of {total}", 15, False, GREY, "r")

    def card(self, x0, y0, x1, y1, title=None, body=None, fill=PALE, outline=SKY, tsize=21, bsize=17,
             tcol=NAVY, pad=22, r=14, dash=False):
        if dash:
            self.rect(x0, y0, x1, y1, fill=WHITE, r=r)
            self.drect(x0, y0, x1, y1, BLUE, 2)
        else:
            self.rect(x0, y0, x1, y1, fill=fill, outline=outline, w=2, r=r)
        y = y0 + pad
        if title:
            y = self.text(x0 + pad, y, title, tsize, True, tcol, maxw=x1 - x0 - 2 * pad) + 6
        if body:
            y = self.text(x0 + pad, y, body, bsize, False, INK, maxw=x1 - x0 - 2 * pad)
        return y

    def pill(self, x, y, label, fill=NAVY, col=WHITE, size=15, padx=14, h=30, outline=None):
        wd = font(size, True).getlength(label) / S + 2 * padx
        self.rect(x, y, x + wd, y + h, fill=fill, outline=outline, w=2, r=h // 2)
        self.text(x + wd / 2, y + (h - size * 1.2) / 2 - 1, label, size, True, col, "c")
        return x + wd

    def num(self, cx, cy, n, r=22, fill=NAVY, col=WHITE, size=21):
        self.ell(cx, cy, r, fill=fill)
        self.text(cx, cy - size * 0.68, str(n), size, True, col, "c")

    # ---- icons (cx, cy centre; k scale)
    def camera(self, cx, cy, k=1.0, col=NAVY, flip=False):
        m = -1 if flip else 1
        def X(v): return cx + m * v * k
        def Y(v): return cy + v * k
        self.poly([(X(-40), Y(-16)), (X(26), Y(-16)), (X(26), Y(12)), (X(-40), Y(12))], fill=col)
        self.poly([(X(26), Y(-11)), (X(40), Y(-8)), (X(40), Y(4)), (X(26), Y(7))], fill=col)
        self.ell(X(40), Y(-2), 5 * k, 8 * k, fill=WHITE, outline=col, w=2)
        self.line([(X(-14), Y(12)), (X(-14), Y(26))], col, 5 * k)
        self.line([(X(-26), Y(27)), (X(0), Y(27))], col, 5 * k)

    def server(self, cx, cy, k=1.0, col=NAVY):
        for i in range(3):
            y = cy + (i - 1) * 30 * k
            self.rect(cx - 42 * k, y - 12 * k, cx + 42 * k, y + 12 * k, fill=col, r=int(5 * k))
            self.ell(cx + 28 * k, y, 3.5 * k, fill=SKY)
            self.ell(cx + 16 * k, y, 3.5 * k, fill=MID)
            self.line([(cx - 32 * k, y), (cx - 8 * k, y)], SKY, 3 * k)

    def nvr(self, cx, cy, k=1.0, col=NAVY):
        self.rect(cx - 46 * k, cy - 14 * k, cx + 46 * k, cy + 14 * k, fill=col, r=int(5 * k))
        self.ell(cx - 28 * k, cy, 7 * k, fill=SKY)
        self.ell(cx - 28 * k, cy, 2.5 * k, fill=col)
        self.line([(cx - 10 * k, cy), (cx + 22 * k, cy)], SKY, 3 * k)
        self.ell(cx + 34 * k, cy, 3.5 * k, fill=MID)

    def switch(self, cx, cy, k=1.0, col=NAVY):
        self.rect(cx - 50 * k, cy - 13 * k, cx + 50 * k, cy + 13 * k, fill=col, r=int(5 * k))
        for i in range(8):
            x = cx - 40 * k + i * 11.5 * k
            self.rect(x, cy - 5 * k, x + 7 * k, cy + 5 * k, fill=SKY)

    def monitor(self, cx, cy, k=1.0, col=NAVY, inner=LIGHT):
        self.rect(cx - 44 * k, cy - 32 * k, cx + 44 * k, cy + 24 * k, fill=col, r=int(6 * k))
        self.rect(cx - 38 * k, cy - 26 * k, cx + 38 * k, cy + 18 * k, fill=inner)
        for i in range(2):
            for j in range(3):
                self.rect(cx - 33 * k + j * 23 * k, cy - 22 * k + i * 19 * k, cx - 14 * k + j * 23 * k,
                          cy - 8 * k + i * 19 * k, fill=MID)
        self.line([(cx, cy + 24 * k), (cx, cy + 34 * k)], col, 6 * k)
        self.line([(cx - 20 * k, cy + 35 * k), (cx + 20 * k, cy + 35 * k)], col, 5 * k)

    def parcel(self, cx, cy, k=1.0, col=MID, edge=NAVY):
        f = [(cx - 22 * k, cy - 14 * k), (cx + 22 * k, cy - 14 * k), (cx + 22 * k, cy + 22 * k), (cx - 22 * k, cy + 22 * k)]
        top = [(cx - 22 * k, cy - 14 * k), (cx - 10 * k, cy - 26 * k), (cx + 34 * k, cy - 26 * k), (cx + 22 * k, cy - 14 * k)]
        side = [(cx + 22 * k, cy - 14 * k), (cx + 34 * k, cy - 26 * k), (cx + 34 * k, cy + 10 * k), (cx + 22 * k, cy + 22 * k)]
        self.poly(f, fill=col)
        self.poly(top, fill=SKY)
        self.poly(side, fill=BLUE)
        for p in (f, top, side):
            self.line(p + [p[0]], edge, 2)
        self.rect(cx - 4 * k, cy - 14 * k, cx + 4 * k, cy + 22 * k, fill=LIGHT)

    def person(self, cx, cy, k=1.0, col=NAVY, hat=True):
        self.ell(cx, cy - 32 * k, 9 * k, fill=col)
        if hat:
            self.d.pieslice(self.sc([cx - 11 * k, cy - 43 * k, cx + 11 * k, cy - 21 * k]), 180, 360, fill=MID)
        self.rect(cx - 14 * k, cy - 20 * k, cx + 14 * k, cy + 14 * k, fill=col, r=int(8 * k))
        self.line([(cx - 8 * k, cy + 12 * k), (cx - 9 * k, cy + 38 * k)], col, 8 * k)
        self.line([(cx + 8 * k, cy + 12 * k), (cx + 9 * k, cy + 38 * k)], col, 8 * k)

    def truck(self, cx, cy, k=1.0, col=NAVY):
        self.rect(cx - 52 * k, cy - 26 * k, cx + 10 * k, cy + 14 * k, fill=col, r=int(4 * k))
        self.poly([(cx + 14 * k, cy - 12 * k), (cx + 32 * k, cy - 12 * k), (cx + 46 * k, cy + 2 * k),
                   (cx + 46 * k, cy + 14 * k), (cx + 14 * k, cy + 14 * k)], fill=MID)
        for x in (-30, 28):
            self.ell(cx + x * k, cy + 18 * k, 8 * k, fill=INK)
            self.ell(cx + x * k, cy + 18 * k, 3 * k, fill=WHITE)

    def barcode(self, cx, cy, k=1.0, col=NAVY):
        self.rect(cx - 36 * k, cy - 26 * k, cx + 36 * k, cy + 26 * k, fill=WHITE, outline=col, w=3, r=int(5 * k))
        x = cx - 28 * k
        for wd in (3, 2, 5, 2, 3, 6, 2, 3, 2, 5, 3):
            self.rect(x, cy - 18 * k, x + wd * k, cy + 18 * k, fill=col)
            x += (wd + 2.2) * k
        self.line([(cx - 40 * k, cy), (cx + 40 * k, cy)], MID, 3 * k)

    def lock(self, cx, cy, k=1.0, col=NAVY):
        self.d.arc(self.sc([cx - 13 * k, cy - 32 * k, cx + 13 * k, cy - 4 * k]), 180, 360, fill=col, width=int(6 * k * S))
        self.line([(cx - 12 * k, cy - 18 * k), (cx - 12 * k, cy - 6 * k)], col, 6 * k)
        self.line([(cx + 12 * k, cy - 18 * k), (cx + 12 * k, cy - 6 * k)], col, 6 * k)
        self.rect(cx - 22 * k, cy - 6 * k, cx + 22 * k, cy + 26 * k, fill=col, r=int(5 * k))
        self.ell(cx, cy + 7 * k, 4.5 * k, fill=WHITE)
        self.line([(cx, cy + 8 * k), (cx, cy + 17 * k)], WHITE, 3.5 * k)

    def cloud(self, cx, cy, k=1.0, col=SKY):
        self.ell(cx - 22 * k, cy + 4 * k, 18 * k, fill=col)
        self.ell(cx + 4 * k, cy - 8 * k, 24 * k, fill=col)
        self.ell(cx + 28 * k, cy + 6 * k, 18 * k, fill=col)
        self.rect(cx - 22 * k, cy + 4 * k, cx + 28 * k, cy + 24 * k, fill=col)

    def tick(self, cx, cy, r=14, fill=NAVY):
        self.ell(cx, cy, r, fill=fill)
        self.line([(cx - r * .45, cy), (cx - r * .1, cy + r * .4), (cx + r * .5, cy - r * .35)], WHITE, max(3, r * .22))

    def cross(self, cx, cy, r=14, fill=BLUE):
        self.ell(cx, cy, r, fill=fill)
        self.line([(cx - r * .4, cy - r * .4), (cx + r * .4, cy + r * .4)], WHITE, max(3, r * .22))
        self.line([(cx - r * .4, cy + r * .4), (cx + r * .4, cy - r * .4)], WHITE, max(3, r * .22))

    def bell(self, cx, cy, k=1.0, col=NAVY):
        self.poly([(cx, cy - 26 * k), (cx + 24 * k, cy - 26 * k + 0), (cx + 28 * k, cy + 12 * k), (cx - 28 * k, cy + 12 * k),
                   (cx - 24 * k, cy - 26 * k)], fill=None)
        self.d.pieslice(self.sc([cx - 22 * k, cy - 34 * k, cx + 22 * k, cy + 10 * k]), 180, 360, fill=col)
        self.poly([(cx - 22 * k, cy - 12 * k), (cx + 22 * k, cy - 12 * k), (cx + 30 * k, cy + 12 * k), (cx - 30 * k, cy + 12 * k)], fill=col)
        self.ell(cx, cy + 20 * k, 6 * k, fill=col)

    def box_label(self, x0, y0, x1, y1, label, col=BLUE, w=4, size=14):
        self.rect(x0, y0, x1, y1, outline=col, w=w)
        wd = font(size, True).getlength(label) / S + 14
        self.rect(x0, y0 - 22, x0 + wd, y0, fill=col)
        self.text(x0 + 7, y0 - 20, label, size, True, WHITE)

    def save(self, path):
        self.im.save(path)
