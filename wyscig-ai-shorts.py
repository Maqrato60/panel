"""Wyścig AI – pionowy Short (9:16), renderowany lokalnie. Narracja: voice.mp3 + znaczniki słów z words.py."""
import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, sys.argv[3])
from wyscig_ai_words import WORDS  # plik: wyscig-ai-words.py

W, H, FPS = 720, 1280, 30
OUT, VOICE = sys.argv[1], sys.argv[2]
D = 0.4                      # przesunięcie narracji względem obrazu
TOTAL = 49.0
random.seed(7)
R = np.random.default_rng(7)

FD = '/usr/share/fonts/truetype/dejavu/'
def F(name, size): return ImageFont.truetype(FD + name, size)
F_HUGE = F('DejaVuSans-Bold.ttf', 120)
F_H1 = F('DejaVuSans-Bold.ttf', 74)
F_H2 = F('DejaVuSans-Bold.ttf', 44)
F_LBL = F('DejaVuSans-Bold.ttf', 30)
F_TXT = F('DejaVuSans.ttf', 28)
F_SM = F('DejaVuSans.ttf', 20)
F_SUBT = F('DejaVuSans-Bold.ttf', 48)
F_CODE = F('DejaVuSansMono.ttf', 22)

BG = (7, 9, 22)
ORANGE = (235, 125, 80)
LANES = [  # nazwa, kolor, moment wymienienia w narracji
    ('OpenAI', (60, 210, 170), 6.72),
    ('Google', (80, 150, 255), 7.76),
    ('xAI', (225, 225, 235), 8.48),
    ('Meta', (150, 110, 255), 10.24),
    ('Chiny (DeepSeek i in.)', (240, 80, 80), 10.96),
    ('Anthropic', ORANGE, 12.64),
]


def T(x):  # czas narracji -> czas filmu
    return x + D


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def lerp(a, b, t): return a + (b - a) * t


# ------------------------------------------------------------------ tło
yy, xx = np.mgrid[0:H, 0:W]
BASE = np.zeros((H, W, 3), np.float32)
BASE[:] = BG
glow = np.exp(-(((xx - W / 2) / 420) ** 2 + ((yy - 560) / 300) ** 2))
BASE += glow[..., None] * np.array([40, 25, 70], np.float32)
VIG = (1 - 0.5 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)).clip(0.3, 1).astype(np.float32)[..., None]
GRAIN = [R.normal(0, 4, (H, W, 1)).astype(np.int16) for _ in range(6)]
STAR = [(random.uniform(0, W), random.uniform(0, H), random.uniform(0.3, 1.0)) for _ in range(160)]
HORIZON = 660


def background(t, speed=1.0, grid_alpha=1.0):
    img = Image.fromarray(BASE.astype(np.uint8))
    d = ImageDraw.Draw(img, 'RGBA')
    for x, y, z in STAR:  # gwiazdy / pył
        yy_ = (y + t * 30 * z * speed) % HORIZON
        a = int(150 * z)
        d.point((x, yy_), fill=(200, 210, 255, a))
    if grid_alpha > 0:  # siatka w perspektywie (podłoga)
        col = (120, 80, 255)
        for i in range(-12, 13):
            x2 = W / 2 + i * 140
            d.line([(W / 2 + i * 8, HORIZON), (x2 * 1 + (x2 - W / 2) * 2.2, H)], fill=col + (int(70 * grid_alpha),), width=1)
        ph = (t * 0.9 * speed) % 1
        for k in range(14):
            z = (k + 1 - ph)
            y = HORIZON + (H - HORIZON) * (1 / z) ** 1.0 * 0.9 if z > 0 else H
            y = HORIZON + (H - HORIZON) * (0.9 / max(z, 0.2))
            if HORIZON < y < H:
                a = int(110 * grid_alpha * clamp((y - HORIZON) / 120))
                d.line([(0, y), (W, y)], fill=col + (a,), width=1)
        d.line([(0, HORIZON), (W, HORIZON)], fill=(180, 120, 255, int(160 * grid_alpha)), width=2)
    return img


def glow_text(img, xy, text, font, col, a=1.0, anchor='mm', blur=10, strength=2):
    if a <= 0.01:
        return img
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text(xy, text, font=font, fill=col + (int(255 * a),), anchor=anchor)
    g = lay.filter(ImageFilter.GaussianBlur(blur))
    out = img.convert('RGBA')
    for _ in range(strength):
        out = Image.alpha_composite(out, g)
    out = Image.alpha_composite(out, lay)
    ImageDraw.Draw(out).text(xy, text, font=font, fill=(255, 255, 255, int(200 * a)), anchor=anchor) if col == ORANGE and False else None
    return out.convert('RGB')


def glow_layer(img, draw_fn, blur=8):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(lay))
    g = lay.filter(ImageFilter.GaussianBlur(blur))
    out = Image.alpha_composite(img.convert('RGBA'), g)
    out = Image.alpha_composite(out, lay)
    return out.convert('RGB')


# ------------------------------------------------------------------ sceny
def s_hook(t):
    img = background(t, speed=2.5)
    d = ImageDraw.Draw(img, 'RGBA')
    for i in range(26):  # smugi prędkości
        rr = random.Random(i)
        x = rr.uniform(0, W)
        y0 = ((rr.uniform(0, H) + t * rr.uniform(600, 1400)) % (H + 300)) - 300
        d.line([(x, y0), (x, y0 + rr.uniform(60, 220))], fill=(170, 150, 255, 90), width=2)
    a = eout(t / 0.6)
    s = lerp(1.6, 1.0, eout(t / 0.5))
    f = F('DejaVuSans-Bold.ttf', int(150 * s))
    img = glow_text(img, (W / 2, 420), 'WYŚCIG', f, (255, 255, 255), a, blur=12)
    img = glow_text(img, (W / 2, 560), 'O  AI', F('DejaVuSans-Bold.ttf', int(130 * s)), ORANGE, ease((t - 0.3) / 0.5), blur=14, strength=3)
    a2 = ease((t - T(3.2)) / 0.4)
    d = ImageDraw.Draw(img, 'RGBA')
    d.text((W / 2, 690), 'stawka: sztuczna inteligencja', font=F_TXT, fill=(210, 210, 230, int(255 * a2)), anchor='mm')
    return img


LANE_Y0, LANE_DY = 250, 92


def lane_progress(i, t):
    """Pozycja kulki 0..1 – udawany wyścig: wszyscy blisko siebie, prowadzenie się zmienia."""
    base = 0.08 + 0.055 * t
    wob = 0.05 * math.sin(t * 1.3 + i * 1.7) + 0.03 * math.sin(t * 2.9 + i * 0.6)
    return clamp(base + wob, 0, 0.97)


def s_lanes(t, t0):
    img = background(t, speed=1.2, grid_alpha=0.5)
    gt = t  # global time
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d2 = ImageDraw.Draw(img, 'RGBA')
    d2.text((W / 2, 175), 'NA TORZE', font=F_H2, fill=(255, 255, 255, 230), anchor='mm')
    for i, (name, col, tn) in enumerate(LANES):
        a = eout((gt - T(tn) + 0.15) / 0.4)
        if a <= 0:
            continue
        y = LANE_Y0 + i * LANE_DY
        x_off = (1 - a) * -120
        hl = name == 'Anthropic'
        if hl:
            d2.rounded_rectangle([20 + x_off, y - 38, W - 20 + x_off, y + 38], radius=16, fill=ORANGE + (int(40 * a),), outline=ORANGE + (int(200 * a),), width=2)
        d2.text((40 + x_off, y - 18), name, font=F_LBL, fill=col + (int(255 * a),), anchor='lm')
        d2.line([(40 + x_off, y + 16), (W - 40 + x_off, y + 16)], fill=(255, 255, 255, int(50 * a)), width=2)
        p = lane_progress(i, max(0, gt - T(tn)))
        bx = 40 + x_off + p * (W - 80)
        d.line([(max(40 + x_off, bx - 90), y + 16), (bx, y + 16)], fill=col + (int(150 * a),), width=4)
        d.ellipse([bx - 11, y + 5, bx + 11, y + 27], fill=col + (int(255 * a),))
    g = lay.filter(ImageFilter.GaussianBlur(7))
    out = Image.alpha_composite(img.convert('RGBA'), g)
    return Image.alpha_composite(out, lay).convert('RGB')


def s_origin(t, t0):
    img = background(t, speed=0.6, grid_alpha=0.35)
    lt = t - t0
    a = eout(lt / 0.5)
    yr = int(lerp(2015, 2021, eout(lt / 1.6)))
    img = glow_text(img, (W / 2, 260), str(yr), F_HUGE, ORANGE, a, blur=14, strength=3)
    d = ImageDraw.Draw(img, 'RGBA')
    d.text((W / 2, 350), 'powstaje Anthropic', font=F_TXT, fill=(230, 230, 240, int(255 * a)), anchor='mm')
    # OpenAI -> Anthropic
    k = ease((t - T(17.6)) / 0.6)
    if k > 0:
        for cx, name, col in ((180, 'OpenAI', LANES[0][1]), (540, 'Anthropic', ORANGE)):
            d.ellipse([cx - 80, 470 - 80, cx + 80, 470 + 80], outline=col + (int(255 * k),), width=4)
            d.text((cx, 470), name, font=F('DejaVuSans-Bold.ttf', 21), fill=col + (int(255 * k),), anchor='mm')
        ax = lerp(262, 444, ease((t - T(17.8)) / 0.8))
        if ax > 264:
            d.line([(262, 470), (ax, 470)], fill=(255, 255, 255, int(220 * k)), width=4)
            d.polygon([(ax + 14, 470), (ax - 4, 459), (ax - 4, 481)], fill=(255, 255, 255, int(220 * k)))
        d.text((W / 2, 570), 'byli pracownicy OpenAI', font=F_SM, fill=(200, 200, 215, int(255 * k)), anchor='mm')
    # tarcza – bezpieczeństwo
    s = ease((t - T(20.9)) / 0.7)
    if s > 0:
        cx, cy, r = W / 2, 720, 70 * (0.7 + 0.3 * s)
        pts = [(cx - r, cy - r * 0.9), (cx, cy - r * 1.15), (cx + r, cy - r * 0.9), (cx + r * 0.85, cy + r * 0.2), (cx, cy + r * 1.1), (cx - r * 0.85, cy + r * 0.2)]

        def dr(dd):
            dd.polygon(pts, outline=(120, 230, 160, int(255 * s)), width=5)
            dd.line([(cx - r * 0.4, cy), (cx - r * 0.08, cy + r * 0.35), (cx + r * 0.45, cy - r * 0.35)], fill=(120, 230, 160, int(255 * s)), width=7)
        img = glow_layer(img, dr, 9)
        img = glow_text(img, (W / 2, 840), 'BEZPIECZEŃSTWO', F_H2, (120, 230, 160), s, blur=10)
    return img


BARS = [('02.2026', 380, '380 mld $', 22.48), ('05.2026', 965, '965 mld $', 26.4), ('11.2026 · IPO', 1500, '~1,5 bln $', 28.4)]


def s_money(t, t0):
    img = background(t, speed=0.8, grid_alpha=0.0)
    d = ImageDraw.Draw(img, 'RGBA')
    a = eout((t - t0) / 0.4)
    d.text((W / 2, 170), 'WYCENA ANTHROPIC', font=F_H2, fill=(255, 255, 255, int(255 * a)), anchor='mm')
    d.text((W / 2, 215), 'źródła: Anthropic, AP, Yahoo Finance', font=F_SM, fill=(160, 160, 185, int(220 * a)), anchor='mm')
    base_y, maxh = 820, 500
    bw = 150
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    d.line([(60, base_y), (W - 60, base_y)], fill=(255, 255, 255, int(120 * a)), width=2)
    for i, (lbl, val, txt, tn) in enumerate(BARS):
        k = eout((t - T(tn) - 0.1) / 1.0)
        if k <= 0:
            continue
        cx = 145 + i * 215
        h = maxh * val / 1500 * k
        col = ORANGE if i == 2 else (235, 150, 110)
        ld.rounded_rectangle([cx - bw / 2, base_y - h, cx + bw / 2, base_y], radius=10, fill=col + (235,))
        d.text((cx, base_y + 34), lbl, font=F('DejaVuSans-Bold.ttf', 21), fill=(220, 220, 235, int(255 * min(1, k * 2))), anchor='mm')
        cur = val * k
        vt = txt if k > 0.98 else (f'{int(cur)} mld $' if cur < 1000 else f'{cur / 1000:.1f} bln $'.replace('.', ','))
        ld.text((cx, base_y - h - 30), vt, font=F('DejaVuSans-Bold.ttf', 30 if i < 2 else 34), fill=(255, 255, 255, 255), anchor='mm')
    g = lay.filter(ImageFilter.GaussianBlur(10))
    out = Image.alpha_composite(img.convert('RGBA'), g)
    return Image.alpha_composite(out, lay).convert('RGB')


CODE = ['def nowy_feature(api):', '    plan = claude.plan(zadanie)', '    for krok in plan:', '        kod = model.napisz(krok)',
        '        testy.uruchom(kod)', '    return "gotowe ✓"']
RANK = ['Anthropic', 'Google', 'OpenAI', 'xAI']
RANK_COL = {'Anthropic': ORANGE, 'Google': LANES[1][1], 'OpenAI': LANES[0][1], 'xAI': LANES[2][1]}
ORDERS = [['Google', 'Anthropic', 'OpenAI', 'xAI'], ['Anthropic', 'Google', 'OpenAI', 'xAI'], ['OpenAI', 'Anthropic', 'Google', 'xAI'],
          ['Anthropic', 'OpenAI', 'Google', 'xAI'], ['Google', 'OpenAI', 'Anthropic', 'xAI']]


def s_front(t, t0):
    img = background(t, speed=0.8, grid_alpha=0.0)
    d = ImageDraw.Draw(img, 'RGBA')
    a = eout((t - t0) / 0.4)
    # edytor kodu
    d.rounded_rectangle([40, 140, W - 40, 470], radius=18, fill=(18, 20, 40, int(240 * a)), outline=(90, 90, 140, int(255 * a)), width=2)
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse([66 + i * 28, 160, 82 + i * 28, 176], fill=c + (int(255 * a),))
    d.text((W - 70, 168), 'FIRMY I PROGRAMIŚCI', font=F('DejaVuSans-Bold.ttf', 18), fill=(200, 200, 230, int(230 * a)), anchor='rm')
    chars = int((t - t0) * 38)
    y = 205
    for ln in CODE:
        if chars <= 0:
            break
        show = ln[:chars]
        chars -= len(ln)
        col = (120, 220, 255) if ln.startswith('def') else (230, 230, 240)
        d.text((65, y), show, font=F_CODE, fill=col + (int(255 * a),))
        y += 40
    if int(t * 2) % 2 == 0:
        d.rectangle([65 + d.textlength(show, font=F_CODE), y - 40, 77 + d.textlength(show, font=F_CODE), y - 14], fill=(255, 255, 255, 200))
    # ranking
    k = eout((t - T(35.2)) / 0.5)
    if k > 0:
        d.text((W / 2, 545), 'RANKING MODELI', font=F_H2, fill=(255, 255, 255, int(255 * k)), anchor='mm')
        lt = max(0, t - T(35.6))
        step = lt / 0.75
        i0 = min(int(step), len(ORDERS) - 2)
        fr = ease((step - i0) * 2.5 - 1.5) if step < len(ORDERS) - 1 else 1
        o0, o1 = ORDERS[i0], ORDERS[i0 + 1]
        for name in RANK:
            p = lerp(o0.index(name), o1.index(name), fr)
            y = 620 + p * 78
            col = RANK_COL[name]
            d.rounded_rectangle([70, y - 30, W - 70, y + 30], radius=14, fill=col + (int(45 * k),), outline=col + (int(200 * k),), width=2)
            d.text((105, y), f'{int(round(p)) + 1}.', font=F_LBL, fill=(255, 255, 255, int(255 * k)), anchor='lm')
            d.text((160, y), name, font=F_LBL, fill=col + (int(255 * k),), anchor='lm')
    return img


def s_end(t, t0):
    img = background(t, speed=3.0, grid_alpha=1.0)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lt = t - t0
    for i, (name, col, _) in enumerate(LANES):  # kulki pędzą ku horyzontowi
        lane_x = lerp(-260, 260, i / 5)
        prog = ((lt * 0.22 + i * 0.07 + 0.02 * math.sin(lt * 2 + i)) % 1.0)
        z = 1 - prog
        y = HORIZON + (H - HORIZON) * z ** 1.6
        x = W / 2 + lane_x * z ** 1.6 * 1.6
        r = 4 + 16 * z ** 1.6
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (230,))
        y2 = HORIZON + (H - HORIZON) * min(1, (z + 0.06)) ** 1.6
        x2 = W / 2 + lane_x * min(1, (z + 0.06)) ** 1.6 * 1.6
        d.line([(x, y), (x2, y2)], fill=col + (120,), width=max(2, int(r * 0.8)))
    g = lay.filter(ImageFilter.GaussianBlur(8))
    img = Image.alpha_composite(Image.alpha_composite(img.convert('RGBA'), g), lay).convert('RGB')
    e = ease((t - (T(45.44) + 0.3)) / 0.6)
    s = eout((t - T(38.8)) / 0.4) * (1 - e)
    img = glow_text(img, (W / 2, 360), 'KTO', F_HUGE, (255, 255, 255), s, blur=12)
    img = glow_text(img, (W / 2, 490), 'WYGRA?', F_HUGE, ORANGE, s, blur=14, strength=3)
    e = ease((t - (T(45.44) + 0.3)) / 0.6)
    if e > 0:
        d2 = ImageDraw.Draw(img, 'RGBA')
        d2.rectangle([0, 0, W, H], fill=(5, 6, 16, int(200 * e)))
        img = glow_text(img, (W / 2, 520), 'WYŚCIG TRWA', F_H1, (255, 255, 255), e, blur=12)
        ImageDraw.Draw(img, 'RGBA').text((W / 2, 610), 'a Ty komu kibicujesz?', font=F_TXT, fill=(235, 160, 120, int(255 * e)), anchor='mm')
    return img


SCENES = [(0.0, s_hook), (T(5.76) - 0.1, s_lanes), (T(14.96) - 0.1, s_origin), (T(22.48) - 0.15, s_money), (T(32.4) - 0.1, s_front), (T(38.8) - 0.15, s_end)]


# ------------------------------------------------------------------ napisy
def chunks():
    out, cur = [], []
    for w in WORDS:
        cur.append(w)
        txt = ' '.join(x[0] for x in cur)
        if len(txt) >= 14 or w[0][-1] in '.,:?!':
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    res = []
    for i, c in enumerate(out):
        start = T(c[0][1]) - 0.05
        end = T(out[i + 1][0][1]) - 0.05 if i + 1 < len(out) else T(c[-1][2]) + 0.6
        end = min(end, T(c[-1][2]) + 0.9)
        res.append((start, end, c))
    return res


CHUNKS = chunks()
SUB_Y = 960


def draw_subs(img, t):
    for start, end, c in CHUNKS:
        if start <= t < end:
            d = ImageDraw.Draw(img, 'RGBA')
            words = [w[0] for w in c]
            full = ' '.join(words).upper()
            pop = 1 + 0.12 * (1 - eout((t - start) / 0.15))
            f = F('DejaVuSans-Bold.ttf', int(48 * pop)) if pop > 1.001 else F_SUBT
            tw = d.textlength(full, font=f)
            if tw > W - 60:
                f = F('DejaVuSans-Bold.ttf', int(48 * (W - 60) / tw * pop))
                tw = d.textlength(full, font=f)
            x = (W - tw) / 2
            for w in c:
                s = w[0].upper() + ' '
                active = T(w[1]) - 0.05 <= t
                col = (255, 210, 80) if active and T(w[2]) + 0.15 > t else (255, 255, 255)
                for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (-2, 2), (2, -2)):
                    d.text((x + ox, SUB_Y + oy), s, font=f, fill=(0, 0, 0, 255), anchor='lm')
                d.text((x, SUB_Y), s, font=f, fill=col, anchor='lm')
                x += d.textlength(s, font=f)
            return


# ------------------------------------------------------------------ muzyka
def music(path):
    sr = 44100
    n = int(TOTAL * sr)
    t = np.arange(n) / sr
    L = np.zeros(n)
    bpm = 112
    beat = 60 / bpm
    prog = [(55.0, [220, 261.63, 329.63]), (43.65, [174.61, 220, 261.63]), (65.41, [196, 261.63, 329.63]), (49.0, [196, 246.94, 293.66])]
    bar = beat * 4
    drums_on = T(5.76) - 0.1
    drums_off = T(45.44) + 0.3
    rng = np.random.default_rng(3)
    nb = int(TOTAL / bar) + 1
    for b in range(nb):
        root, chord = prog[b % 4]
        t0 = b * bar
        i0, i1 = int(t0 * sr), min(n, int((t0 + bar) * sr))
        if i0 >= n:
            break
        tt = t[i0:i1] - t0
        env = np.clip(tt / 0.3, 0, 1) * np.clip((bar - tt) / 0.3, 0, 1)
        for f in chord:
            L[i0:i1] += 0.03 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.003 * f * tt))
        for e in range(8):  # bas ósemkami
            s = t0 + e * beat / 2
            if not (drums_on <= s < drums_off):
                continue
            j0 = int(s * sr)
            m = int(beat / 2 * sr)
            j1 = min(n, j0 + m)
            ts = np.arange(j1 - j0) / sr
            f = root * (2 if e % 2 else 1)
            sig = sum(np.sin(2 * np.pi * f * h * ts) / h for h in range(1, 6))
            L[j0:j1] += 0.07 * sig * np.exp(-ts * 9)
        for q in range(4):  # stopa + hi-hat
            s = t0 + q * beat
            if not (drums_on <= s < drums_off):
                continue
            j0 = int(s * sr)
            m = int(0.35 * sr)
            j1 = min(n, j0 + m)
            ts = np.arange(j1 - j0) / sr
            ph = 2 * np.pi * np.cumsum(45 + 90 * np.exp(-ts * 30)) / sr
            L[j0:j1] += 0.35 * np.sin(ph) * np.exp(-ts * 8)
            h0 = int((s + beat / 2) * sr)
            hm = int(0.05 * sr)
            if h0 + hm < n:
                nz = rng.normal(0, 1, hm)
                nz = np.diff(np.concatenate([[0], nz]))
                L[h0:h0 + hm] += 0.05 * nz * np.exp(-np.arange(hm) / sr * 70)
    for st, _ in SCENES[1:]:  # "whoosh" na przejściach
        j0 = int((st - 0.35) * sr)
        m = int(0.6 * sr)
        nz = np.cumsum(rng.normal(0, 1, m))
        nz -= np.convolve(nz, np.ones(200) / 200, mode='same')
        env = np.sin(np.linspace(0, np.pi, m)) ** 2
        L[j0:j0 + m] += 0.012 * nz * env
    # końcowy akord
    j0 = int(drums_off * sr)
    ts = t[j0:] - drums_off
    for f in (55, 110, 220, 261.63, 329.63):
        L[j0:] += 0.06 * np.sin(2 * np.pi * f * ts) * np.exp(-ts * 0.8)
    L *= np.clip(t / 0.3, 0, 1) * np.clip((TOTAL - t) / 1.5, 0, 1)
    L = L / (np.abs(L).max() + 1e-9) * 0.8
    st = np.stack([L, L], 1)
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((st * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ render
def main():
    mus = OUT + '.music.wav'
    music(mus)
    silent = OUT + '.video.mp4'
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-vf', 'scale=1080:1920:flags=lanczos', '-c:v', 'libx264', '-preset', 'medium', '-crf', '25', '-pix_fmt', 'yuv420p', silent],
                          stdin=subprocess.PIPE)
    nfr = int(TOTAL * FPS)
    for fi in range(nfr):
        t = fi / FPS
        idx = max(i for i, (st, _) in enumerate(SCENES) if t >= st)
        st, fn = SCENES[idx]
        img = fn(t) if fn is s_hook else fn(t, st)
        # krótkie przejście: rozbłysk
        nxt = SCENES[idx + 1][0] if idx + 1 < len(SCENES) else None
        arr = np.asarray(img, np.float32) * VIG
        fl = 0.0
        if idx > 0:
            fl = max(fl, 1 - (t - st) / 0.25)
        if fl > 0:
            arr = arr + fl * 90
        arr = np.clip(arr.astype(np.int16) + GRAIN[fi % 6], 0, 255).astype(np.uint8)
        img = Image.fromarray(arr)
        draw_subs(img, t)
        arr = np.asarray(img)
        fade = clamp(t / 0.2) * clamp((TOTAL - t) / 0.6)
        if fade < 0.999:
            arr = (arr * fade).astype(np.uint8)
        ff.stdin.write(arr.tobytes())
        if fi % 300 == 0:
            print(f'{t:.0f}s', flush=True)
    ff.stdin.close(); ff.wait()
    ms = int(D * 1000)
    fc = (f"[2:a]aresample=44100,aformat=channel_layouts=stereo,adelay={ms}|{ms},apad[v];[v]asplit[vk][vm];"
          "[1:a]volume=0.45[m];[m][vk]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[duck];"
          "[duck][vm]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[out]")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-i', mus, '-i', VOICE, '-filter_complex', fc, '-map', '0:v', '-map', '[out]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], check=True)
    print('OK', OUT)


main()
