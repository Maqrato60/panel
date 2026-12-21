"""Silnik "Draw My Life": pionowy Short w stylu rysowania flamastrem, renderowany lokalnie.
Użycie w pliku filmu: from dml_core import *; ...; run('NAZWA', SCENES)"""
import json, math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 720, 1280, 30
OUT, VOICE, WORDS_JSON = sys.argv[1], sys.argv[2], sys.argv[3]
D = 0.3
WORDS = [(w['text'], w['start'] + D, w['end'] + D) for w in json.load(open(WORDS_JSON)) if w.get('type') == 'word']
TOTAL = WORDS[-1][2] + 1.8
random.seed(4)
FD = '/usr/share/fonts/truetype/dejavu/'
def F(n, s): return ImageFont.truetype(FD + n, s)
F_HDR_S = F('DejaVuSans.ttf', 20)
F_HDR = F('DejaVuSans-Bold.ttf', 30)
F_YEAR = F('DejaVuSans-Bold.ttf', 64)
F_LBL = F('DejaVuSans-Bold.ttf', 34)
F_TXT = F('DejaVuSans-Bold.ttf', 28)
F_SM = F('DejaVuSans.ttf', 22)
F_SUB = F('DejaVuSans-Bold.ttf', 48)
SUB_Y = 985  # nad paskiem tytułu/opisu Shorts i TikToka (dolne ~20% zasłania UI)
F_TITLE = F('DejaVuSans-Bold.ttf', 110)

INK = (22, 22, 24)
RED = (210, 40, 40)
GREEN = (60, 165, 70)
DROID = (61, 220, 132)
YEL = (250, 215, 70)


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def lerp(a, b, t): return a + (b - a) * t


def wt(word, nth=0):
    """Czas początku słowa (n-te wystąpienie, po prefiksie)."""
    c = 0
    for w, s, e in WORDS:
        if w.lower().strip('.,:?!').startswith(word.lower()):
            if c == nth:
                return s
            c += 1
    raise KeyError(word)


# ------------------------------------------------------------ papier
yy, xx = np.mgrid[0:H, 0:W]
rng = np.random.default_rng(1)
noise = np.asarray(Image.fromarray((rng.random((H // 4, W // 4)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
PAPER = np.dstack([247 - 10 * noise, 243 - 10 * noise, 232 - 12 * noise])
PAPER -= (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2)[..., None] * 40
PAPER = PAPER.clip(0, 255).astype(np.uint8)


# ------------------------------------------------------------ rysowanie kreską
def wob(pts, amp=2.0, seed=0, step=18):
    r = random.Random(seed)
    out = []
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(n):
            t = k / n
            out.append((x0 + (x1 - x0) * t + r.uniform(-amp, amp), y0 + (y1 - y0) * t + r.uniform(-amp, amp)))
    out.append(pts[-1])
    return out


def circle(cx, cy, r, a0=0, a1=360, n=40, ry=None):
    ry = ry or r
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def plen(p):
    return sum(math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]) for i in range(1, len(p)))


def partial(pts, frac):
    if frac >= 1:
        return pts
    tgt = plen(pts) * frac
    out = [pts[0]]
    acc = 0
    for i in range(1, len(pts)):
        s = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
        if acc + s >= tgt:
            t = (tgt - acc) / s if s else 0
            out.append((pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t))
            return out
        acc += s
        out.append(pts[i])
    return out


class Drawing:
    """Lista elementów; każdy ma czas startu i długość rysowania."""

    def __init__(self):
        self.items = []

    def line(self, pts, t0, dur=0.5, w=6, col=INK, wobble=True, seed=None):
        p = wob(pts, 1.6, seed if seed is not None else len(self.items)) if wobble else pts
        self.items.append(('line', p, t0, dur, max(1, int(round(w))), col))
        return t0 + dur

    def fill(self, poly, t0, col, dur=0.3):
        self.items.append(('fill', poly, t0, dur, 0, col))

    def text(self, xy, s, font, t0, col=INK, dur=0.4, anchor='mm', hl=None):
        self.items.append(('text', (xy, s, font, anchor, hl), t0, dur, 0, col))

    def pen_at(self, t):
        best = None
        for kind, p, t0, dur, w, col in self.items:
            if t0 <= t < t0 + dur:
                k = (t - t0) / dur
                if kind == 'line':
                    best = partial(p, k)[-1]
                elif kind == 'text':
                    (x, y), s, font, anchor, hl = p
                    tw = font.getlength(s)
                    x0 = x - tw / 2 if anchor[0] == 'm' else x
                    best = (x0 + tw * k, y + font.size * 0.35)
        return best

    def render(self, img, t, instant=0.0):
        d = ImageDraw.Draw(img, 'RGBA')
        for kind, p, t0, dur, w, col in self.items:
            if t < t0 and t0 >= instant:
                continue
            k = 1.0 if t0 < instant else clamp((t - t0) / dur)
            if kind == 'fill':
                d.polygon(p, fill=col + (int(255 * k),))
            elif kind == 'line':
                q = partial(p, k)
                if len(q) > 1:
                    d.line(q, fill=col, width=w, joint='curve')
                    for e in (q[0], q[-1]):
                        d.ellipse([e[0] - w / 2, e[1] - w / 2, e[0] + w / 2, e[1] + w / 2], fill=col)
            elif kind == 'text':
                (x, y), s, font, anchor, hl = p
                tw = font.getlength(s)
                x0 = x - tw / 2 if anchor[0] == 'm' else x
                if hl:
                    hk = clamp(k * 1.6)
                    hh = font.size * 0.62
                    d.rounded_rectangle([x0 - 10, y - hh / 2 + 4, x0 - 10 + (tw + 20) * hk, y + hh / 2 + 6], radius=10, fill=hl + (230,))
                lay = Image.new('L', img.size, 0)
                ImageDraw.Draw(lay).text((x, y), s, font=font, fill=255, anchor=anchor)
                if k < 1:
                    m = np.asarray(lay).copy()
                    m[:, int(x0 + tw * k):] = 0
                    lay = Image.fromarray(m)
                img.paste(Image.new('RGB', img.size, col), (0, 0), lay)
                d = ImageDraw.Draw(img, 'RGBA')


def draw_marker(img, x, y):
    """Flamaster z czerwonym paskiem, czubek w (x, y)."""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ang = math.radians(-58)
    ux, uy = math.cos(ang), math.sin(ang)
    px, py = -uy, ux

    def P(a, b): return (x + ux * a + px * b, y + uy * a + py * b)
    d.polygon([P(0, -3), P(0, 3), P(26, 12), P(26, -12)], fill=(30, 30, 32))
    d.polygon([P(26, -15), P(26, 15), P(250, 17), P(250, -17)], fill=(28, 28, 30))
    d.polygon([P(70, -15.5), P(70, 15.5), P(105, 16), P(105, -16)], fill=(238, 238, 238))
    d.polygon([P(84, -16), P(84, 16), P(91, 16), P(91, -16)], fill=RED)
    d.line([P(40, -10), P(240, -12)], fill=(90, 90, 95), width=3)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(px_ + 18, py_ + 22) for px_, py_ in [P(0, -3), P(26, -12), P(250, -17), P(250, 17), P(26, 12)]], fill=(0, 0, 0, 60))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    out = Image.alpha_composite(img.convert('RGBA'), sh)
    return Image.alpha_composite(out, lay).convert('RGB')


# ------------------------------------------------------------ elementy rysunkowe
def stick(dr, cx, cy, t0, s=1.0, col=INK):
    t = t0
    t = dr.line(circle(cx, cy - 70 * s, 18 * s), t, 0.25, 5, col)
    t = dr.line([(cx, cy - 52 * s), (cx, cy + 5 * s)], t, 0.15, 5, col)
    t = dr.line([(cx - 28 * s, cy - 30 * s), (cx, cy - 40 * s), (cx + 28 * s, cy - 30 * s)], t, 0.15, 5, col)
    t = dr.line([(cx - 22 * s, cy + 50 * s), (cx, cy + 5 * s), (cx + 22 * s, cy + 50 * s)], t, 0.15, 5, col)
    return t


def droid(dr, cx, cy, s, t0, dur=1.0):
    """Prosty zielony robocik (na podstawie robota Androida, CC BY 3.0 Google)."""
    t = t0
    head = circle(cx, cy, 70 * s, 180, 360, 30) + [(cx - 70 * s, cy)]
    dr.fill(head, t + dur * 0.5, DROID, 0.25)
    t = dr.line(head, t, dur * 0.35, 6)
    t = dr.line([(cx - 38 * s, cy - 58 * s), (cx - 55 * s, cy - 88 * s)], t, dur * 0.08, 6)
    t = dr.line([(cx + 38 * s, cy - 58 * s), (cx + 55 * s, cy - 88 * s)], t, dur * 0.08, 6)
    body = rect(cx - 70 * s, cy + 10 * s, cx + 70 * s, cy + 120 * s)
    dr.fill(body, t + 0.1, DROID, 0.25)
    t = dr.line(body, t, dur * 0.3, 6)
    dr.fill(circle(cx - 28 * s, cy - 30 * s, 7 * s, n=12), t, (255, 255, 255), 0.1)
    dr.fill(circle(cx + 28 * s, cy - 30 * s, 7 * s, n=12), t, (255, 255, 255), 0.1)
    return t


def phone(dr, x0, y0, w, h, t0, dur=0.6):
    t = dr.line(rect(x0, y0, x0 + w, y0 + h), t0, dur * 0.6, 6)
    t = dr.line(rect(x0 + 10, y0 + 24, x0 + w - 10, y0 + h - 30), t, dur * 0.3, 3)
    t = dr.line(circle(x0 + w / 2, y0 + h - 15, 6, n=10), t, dur * 0.1, 3)
    return t


def money_bag(dr, cx, cy, t0):
    body = circle(cx, cy + 20, 85, 0, 360, 30, ry=70)
    dr.fill(body, t0 + 0.4, YEL, 0.3)
    t = dr.line(body, t0, 0.45, 6)
    t = dr.line([(cx - 30, cy - 50), (cx, cy - 30), (cx + 30, cy - 50)], t, 0.15, 6)
    dr.text((cx, cy + 22), '$', F('DejaVuSans-Bold.ttf', 70), t, INK, 0.2)
    return t + 0.2


def heart(cx, cy, s):
    pts = []
    for i in range(41):
        a = i / 40 * 2 * math.pi
        x = 16 * math.sin(a) ** 3
        y = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
        pts.append((cx + x * s, cy + y * s))
    return pts


def star(cx, cy, r):
    pts = []
    for i in range(11):
        a = math.radians(-90 + i * 36)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def car(dr, x, y, w, t0, col=(200, 30, 30), sport=True):
    """Auto z boku; (x, y) = lewy dolny róg nadwozia."""
    h = w * (0.22 if sport else 0.3)
    body = [(x, y), (x, y - h * 0.55), (x + w * 0.25, y - h * 0.6), (x + w * 0.42, y - h), (x + w * 0.68, y - h),
            (x + w * 0.85, y - h * 0.55), (x + w, y - h * 0.45), (x + w, y), (x, y)]
    dr.fill(body, t0 + 0.4, col, 0.2)
    dr.line(body, t0, 0.45, 6)
    for cx in (x + w * 0.2, x + w * 0.8):
        dr.fill(circle(cx, y, w * 0.09, n=16), t0 + 0.5, (40, 40, 40), 0.15)
        dr.line(circle(cx, y, w * 0.09), t0 + 0.45, 0.2, 5)
    dr.line([(x + w * 0.45, y - h * 0.92), (x + w * 0.66, y - h * 0.92), (x + w * 0.78, y - h * 0.58), (x + w * 0.33, y - h * 0.58), (x + w * 0.45, y - h * 0.92)],
            t0 + 0.55, 0.2, 4)


def globe(dr, cx, cy, r, t0, col=(60, 130, 200)):
    dr.fill(circle(cx, cy, r, n=36), t0 + 0.35, (190, 225, 245), 0.2)
    dr.line(circle(cx, cy, r), t0, 0.4, 6)
    dr.line(circle(cx, cy, r * 0.45, 0, 360, 24, ry=r) , t0 + 0.4, 0.25, 3, col)
    dr.line([(cx - r, cy), (cx + r, cy)], t0 + 0.55, 0.12, 3, col)
    dr.line(circle(cx, cy, r * 0.8, 200, 340, 12, ry=r * 0.35), t0 + 0.6, 0.12, 3, col)


def gamepad(dr, cx, cy, s, t0, col=(60, 60, 70)):
    pts = [(cx - 110 * s, cy - 40 * s), (cx + 110 * s, cy - 40 * s), (cx + 140 * s, cy + 50 * s), (cx + 100 * s, cy + 70 * s),
           (cx + 60 * s, cy + 30 * s), (cx - 60 * s, cy + 30 * s), (cx - 100 * s, cy + 70 * s), (cx - 140 * s, cy + 50 * s), (cx - 110 * s, cy - 40 * s)]
    dr.fill(pts, t0 + 0.4, col, 0.2)
    dr.line(pts, t0, 0.45, 6)
    dr.line([(cx - 85 * s, cy), (cx - 45 * s, cy)], t0 + 0.55, 0.08, 6, (255, 255, 255))
    dr.line([(cx - 65 * s, cy - 20 * s), (cx - 65 * s, cy + 20 * s)], t0 + 0.6, 0.08, 6, (255, 255, 255))
    for i, (dx, dy) in enumerate(((55, -12), (80, 8))):
        dr.fill(circle(cx + dx * s, cy + dy * s, 10 * s, n=10), t0 + 0.65 + i * 0.05, RED, 0.1)


def brick(dr, x, y, w, t0, col=(215, 25, 25), studs=4):
    h = w * 0.45
    b = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    dr.fill(b, t0 + 0.3, col, 0.2)
    dr.line(b + [b[0]], t0, 0.35, 5)
    sw = w / studs
    for i in range(studs):
        st = [(x + sw * i + sw * 0.2, y), (x + sw * i + sw * 0.2, y - h * 0.25), (x + sw * i + sw * 0.8, y - h * 0.25), (x + sw * i + sw * 0.8, y)]
        dr.fill(st, t0 + 0.4 + i * 0.04, col, 0.1)
        dr.line(st, t0 + 0.35 + i * 0.04, 0.08, 4)


def garage(dr, x, y, w, h, t0):
    dr.line([(x, y + h), (x, y + h * 0.3), (x + w / 2, y), (x + w, y + h * 0.3), (x + w, y + h)], t0, 0.45, 6)
    dr.line(rect(x + w * 0.15, y + h * 0.45, x + w * 0.85, y + h), t0 + 0.45, 0.25, 5)
    for i in range(1, 4):
        yy = y + h * 0.45 + (h * 0.55) * i / 4
        dr.line([(x + w * 0.15, yy), (x + w * 0.85, yy)], t0 + 0.65 + i * 0.05, 0.06, 3)


def books(dr, x, y, t0, n=4):
    cols = [(200, 60, 60), (60, 120, 200), (230, 180, 50), (70, 160, 90), (150, 90, 180)]
    for i in range(n):
        b = [(x + (i % 2) * 10, y - i * 40), (x + 180 + (i % 2) * 10, y - i * 40), (x + 180 + (i % 2) * 10, y - i * 40 - 36), (x + (i % 2) * 10, y - i * 40 - 36)]
        dr.fill(b, t0 + 0.15 + i * 0.12, cols[i % 5], 0.12)
        dr.line(b + [b[0]], t0 + i * 0.12, 0.15, 5)


def hook_text(dr, lines, col=INK):
    """Duży napis od pierwszej klatki (haczyk). lines: [(tekst, rozmiar, kolor|None)]"""
    y = 215
    for i, (s, size, c) in enumerate(lines):
        dr.text((W / 2, y), s, F('DejaVuSans-Bold.ttf', size), 0.0 + i * 0.25, c or col, 0.3)
        y += size + 14
    return y


def title_scene(name, sub, col, size=100, under=RED):
    dr = Drawing()
    t = wt(os.environ.get('DML_KW_TITLE','Jestem')) - 0.2
    while F('DejaVuSans-Bold.ttf', size).getlength(name) > W - 80:
        size -= 4
    dr.text((W / 2, 560), name, F('DejaVuSans-Bold.ttf', size), t, col, 0.7)
    dr.line([(140, 640), (580, 646)], t + 0.75, 0.3, 9, under)
    dr.text((W / 2, 730), sub, F_TXT, wt(os.environ.get('DML_KW_DRAW','Narysuję')), INK, 0.5, hl=YEL)
    return dr


def year(dr, s, t):
    dr.text((140, 210), s, F_YEAR, t - 0.1, INK, 0.4, hl=YEL)


def build(name, hook, title, scenes):
    """scenes: [(fn, słowo, n)] - scena startuje tuż przed n-tym wystąpieniem słowa."""
    lst = [(0.0, hook(), False), (wt(os.environ.get('DML_KW_TITLE','Jestem')) - 0.35, title(), False)]
    for fn, w_, n in scenes:
        lst.append((wt(w_, n) - 0.35, fn(), True))
    run(name, lst)


# ------------------------------------------------------------ napisy
def chunks():
    out, cur = [], []
    for w in WORDS:
        cur.append(w)
        if len(' '.join(x[0] for x in cur)) >= 16 or w[0][-1] in '.,:?!':
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    res = []
    for i, c in enumerate(out):
        end = out[i + 1][0][1] if i + 1 < len(out) else c[-1][2] + 1.0
        res.append((c[0][1] - 0.05, min(end, c[-1][2] + 0.8), c))
    return res


CH = []
NAME = ''
SCENES = []


def subs(img, t):
    """Duże napisy z podświetlanym słowem, wyżej niż interfejs Shorts/TikToka."""
    for s, e, c in CH:
        if s <= t < e:
            d = ImageDraw.Draw(img, 'RGBA')
            words = [w[0] for w in c]
            font = F_SUB
            while font.getlength(' '.join(words)) > W - 70 and font.size > 30:
                font = F('DejaVuSans-Bold.ttf', font.size - 2)
            sp = font.getlength(' ')
            tw = font.getlength(' '.join(words))
            x = (W - tw) / 2
            y = SUB_Y
            hh = font.size * 0.72
            d.rounded_rectangle([x - 18, y - hh, x + tw + 18, y + hh], radius=18, fill=(255, 255, 255, 215))
            for w, ws, we in c:
                wl = font.getlength(w)
                if ws - 0.05 <= t < we + 0.1:
                    d.rounded_rectangle([x - 7, y - hh + 7, x + wl + 7, y + hh - 7], radius=10, fill=YEL + (255,))
                d.text((x, y), w, font=font, fill=INK, anchor='lm')
                x += wl + sp
            return


def header(img, a):
    d = ImageDraw.Draw(img, 'RGBA')
    d.text((W / 2, 58), 'draw my life:', font=F_HDR_S, fill=(60, 60, 60, int(255 * a)), anchor='mm')
    d.text((W / 2, 92), NAME, font=F_HDR, fill=INK + (int(255 * a),), anchor='mm')
    tw = F_HDR.getlength(NAME)
    d.line([(W / 2 - tw / 2, 112), (W / 2 + tw / 2, 112)], fill=INK + (int(255 * a),), width=3)


# ------------------------------------------------------------ dźwięk
def music(path):
    sr = 44100
    n = int(TOTAL * sr)
    t = np.arange(n) / sr
    L = np.zeros(n)
    bpm = 96
    beat = 60 / bpm
    prog = [(261.63, 329.63, 392.0), (220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66)]
    k = 0
    tt0 = 0.0
    while tt0 < TOTAL:
        ch = prog[(k // 4) % 4]
        for j, f in enumerate(ch if k % 2 == 0 else ch[::-1]):  # lekkie arpeggio "pluck"
            s = tt0 + j * beat / 3
            i0 = int(s * sr); m = int(0.5 * sr)
            if i0 >= n:
                break
            i1 = min(n, i0 + m)
            ts = np.arange(i1 - i0) / sr
            L[i0:i1] += 0.05 * (np.sin(2 * np.pi * f * ts) + 0.4 * np.sin(4 * np.pi * f * ts)) * np.exp(-ts * 7)
        i0 = int(tt0 * sr); m = int(beat * sr); i1 = min(n, i0 + m)
        ts = np.arange(i1 - i0) / sr
        L[i0:i1] += 0.05 * np.sin(2 * np.pi * ch[0] / 4 * ts) * np.exp(-ts * 2)
        k += 1
        tt0 += beat
    # skrobanie flamastra
    rng2 = np.random.default_rng(9)
    for _, dr, _ in SCENES:
        for kind, p, t0, dur, w, col in dr.items:
            if kind in ('line', 'text') and t0 < TOTAL:
                i0 = int(t0 * sr); m = int(min(dur, 1.0) * sr); i1 = min(n, i0 + m)
                z = np.diff(np.concatenate([[0], rng2.normal(0, 1, i1 - i0)]))
                env = np.clip(np.arange(i1 - i0) / (0.01 * sr), 0, 1) * np.clip((i1 - i0 - np.arange(i1 - i0)) / (0.02 * sr), 0, 1)
                L[i0:i1] += 0.025 * z * env
    L *= np.clip(t / 0.3, 0, 1) * np.clip((TOTAL - t) / 1.2, 0, 1)
    L = L / (np.abs(L).max() + 1e-9) * 0.8
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((np.stack([L, L], 1) * 32767).astype(np.int16).tobytes())


def run(name, scenes):
    global NAME, SCENES, CH
    NAME, SCENES, CH = name, scenes, chunks()
    mus = OUT + '.music.wav'
    vid = OUT + '.video.mp4'
    src_audio = os.environ.get('DML_AUDIO')  # przerender obrazu: dźwięk bierzemy z gotowego filmu
    if not src_audio:
        music(mus)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-vf', 'scale=1080:1920:flags=lanczos', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', vid],
                          stdin=subprocess.PIPE)
    for fi in range(int(TOTAL * FPS)):
        t = fi / FPS
        idx = max(i for i, (s, _, _) in enumerate(SCENES) if t >= s)
        st, dr, hdr = SCENES[idx]
        img = Image.fromarray(PAPER.copy())
        if hdr:
            header(img, 1.0)
        dr.render(img, t, 0.8 if idx == 0 else 0.0)  # haczyk widoczny od 1. klatki
        p = dr.pen_at(t) if (idx > 0 or t >= 0.8) else None
        if p is None:  # pisak spoczywa obok
            p = (W - 120 + 6 * math.sin(t * 2), 560 + 8 * math.sin(t * 1.3))
        # przejście: nowa kartka wjeżdża z prawej
        if idx > 0 and t - st < 0.3:
            prev_st, prev_dr, prev_h = SCENES[idx - 1]
            old = Image.fromarray(PAPER.copy())
            if prev_h:
                header(old, 1.0)
            prev_dr.render(old, t, 0.8 if idx == 1 else 0.0)
            k = eout((t - st) / 0.3)
            off = int(W * k)
            canvas = Image.new('RGB', (W, H))
            canvas.paste(old, (-off, 0))
            canvas.paste(img, (W - off, 0))
            img = canvas
        else:
            img = draw_marker(img, *p)
        subs(img, t)
        arr = np.asarray(img)
        ff.stdin.write(np.ascontiguousarray(arr).tobytes())
    ff.stdin.close(); ff.wait()
    if src_audio:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', vid, '-i', src_audio, '-map', '0:v', '-map', '1:a',
                        '-c', 'copy', '-shortest', '-movflags', '+faststart', OUT], check=True)
        os.remove(vid)
        print('OK', OUT, TOTAL)
        return
    ms = int(D * 1000)
    fc = (f"[2:a]aresample=44100,aformat=channel_layouts=stereo,adelay={ms}|{ms},apad[v];[v]asplit[vk][vm];"
          "[1:a]volume=0.5[m];[m][vk]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[duck];"
          "[duck][vm]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[out]")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', vid, '-i', mus, '-i', VOICE, '-filter_complex', fc, '-map', '0:v', '-map', '[out]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], check=True)
    os.remove(mus); os.remove(vid)
    print('OK', OUT, TOTAL)
