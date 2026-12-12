"""Apollo 11 - krótki film animowany, renderowany w całości lokalnie (PIL + numpy + ffmpeg)."""
import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 720, 1280, 24
BAR = 0
OUT = sys.argv[1]
WAV = sys.argv[2]
LIMIT = float(sys.argv[3]) if len(sys.argv) > 3 else None

R = np.random.default_rng(11)
random.seed(11)
FD = '/usr/share/fonts/truetype/dejavu/'
F_TITLE = ImageFont.truetype(FD + 'DejaVuSerif-Bold.ttf', 96)
F_SUB = ImageFont.truetype(FD + 'DejaVuSerif.ttf', 34)
F_SMALL = ImageFont.truetype(FD + 'DejaVuSans.ttf', 22)
F_CAP = ImageFont.truetype(FD + 'DejaVuSans.ttf', 30)
F_CAPB = ImageFont.truetype(FD + 'DejaVuSans-Bold.ttf', 21)
F_BIG = ImageFont.truetype(FD + 'DejaVuSans-Bold.ttf', 260)
F_END = ImageFont.truetype(FD + 'DejaVuSerif.ttf', 29)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- tekstury
def vnoise(w, h, cells, seed, octaves=4):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        g = (r.random((c, c)) * 255).astype(np.uint8)
        out += np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC), float) / 255 * amp
        tot += amp
        amp *= 0.5
    return out / tot


def make_stars(n=1100, seed=3, w=W, h=H):
    r = np.random.default_rng(seed)
    img = Image.new('RGB', (w, h), 0)
    d = ImageDraw.Draw(img)
    for _ in range(n):
        x, y = r.uniform(0, w), r.uniform(0, h)
        b = int(r.uniform(70, 255) * r.uniform(0.25, 1))
        c = (b, b, min(255, int(b * 1.08)))
        if r.random() < 0.05:
            d.ellipse([x - 1.3, y - 1.3, x + 1.3, y + 1.3], fill=c)
        else:
            d.point((x, y), fill=c)
    a = np.asarray(img, np.float32)
    g = np.asarray(img.filter(ImageFilter.GaussianBlur(2)), np.float32)
    return np.clip(a + g * 2.0, 0, 255).astype(np.uint8)


def make_planet(Rd, kind, light=(-0.55, -0.35, 0.76), seed=5):
    S = 2 * Rd + 8
    c = S / 2
    yy, xx = np.mgrid[0:S, 0:S]
    nx = (xx - c + 0.5) / Rd
    ny = (yy - c + 0.5) / Rd
    rr = nx ** 2 + ny ** 2
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    L = np.array(light, float)
    L /= np.linalg.norm(L)
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    n1 = vnoise(S, S, 4, seed, 5)
    if kind == 'earth':
        n2 = vnoise(S, S, 5, seed + 7, 5)
        n3 = vnoise(S, S, 7, seed + 13, 5)
        ocean = np.array([16, 52, 128.0])
        land = np.array([62, 100, 52.0])
        desert = np.array([165, 140, 95.0])
        col = np.where((n1 > 0.54)[..., None], np.where((n2 > 0.52)[..., None], desert, land), ocean)
        cloud = np.clip((n3 - 0.52) * 4.5, 0, 0.9)[..., None]
        col = col * (1 - cloud) + 245 * cloud
        col = col * (lam * 1.15 + 0.015)[..., None]
        rim = (np.clip(1 - nz, 0, 1) ** 2.5)[..., None] * np.array([60, 120, 255.0]) * np.clip(lam + 0.3, 0, 1)[..., None]
        col = col + rim
    else:
        cr = Image.new('L', (S, S), 128)
        dc = ImageDraw.Draw(cr)
        r = np.random.default_rng(seed + 3)
        for _ in range(70):
            x, y, rad = r.uniform(0, S), r.uniform(0, S), r.uniform(2, Rd * 0.16)
            dc.ellipse([x - rad, y - rad, x + rad, y + rad], fill=int(r.uniform(85, 120)))
            dc.arc([x - rad, y - rad, x + rad, y + rad], 200, 360, fill=175, width=max(1, int(rad * 0.15)))
        crat = np.asarray(cr.filter(ImageFilter.GaussianBlur(1)), float) / 128
        maria = np.clip((vnoise(S, S, 3, seed + 9, 3) - 0.5) * 3, 0, 0.45)
        base = (n1 * 70 + 140) * crat * (1 - maria)
        col = base[..., None] * np.array([1, 0.98, 0.94])
        col = col * (lam * 1.1 + 0.02)[..., None]
    alpha = np.clip((1 - np.sqrt(rr)) * Rd, 0, 1) * 255
    rgba = np.dstack([np.clip(col, 0, 255), alpha]).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def vgrad(stops, h, w=W):
    """stops: lista (pozycja 0..1, kolor)."""
    ys = np.linspace(0, 1, h)
    out = np.zeros((h, 3))
    for ch in range(3):
        out[:, ch] = np.interp(ys, [s[0] for s in stops], [s[1][ch] for s in stops])
    return np.repeat(out[:, None, :], w, axis=1)


print('tekstury...', flush=True)
STARS = make_stars()
EARTH = make_planet(240, 'earth', seed=5)
MOON = make_planet(330, 'moon', light=(-0.8, -0.45, 0.4), seed=8)
MOON_SM = make_planet(160, 'moon', light=(-0.9, -0.2, 0.4), seed=8)
EARTH_SM = make_planet(48, 'earth', light=(0.7, -0.2, 0.68), seed=5)

# Powierzchnia Księżyca
HZ = 700


def make_ground(seed=4, rocks=False):
    r = np.random.default_rng(seed)
    h = H - HZ
    ys = np.linspace(0, 1, h)[:, None]
    base = (95 + 95 * ys ** 0.7)
    tex = vnoise(W, h, 6, seed, 5)
    g = base * (0.75 + 0.5 * tex)
    img = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), 'L').convert('RGB')
    d = ImageDraw.Draw(img, 'RGBA')
    for _ in range(140):
        y = r.uniform(4, h)
        k = (y / h) ** 1.3 + 0.03
        x = r.uniform(-50, W + 50)
        rw = r.uniform(10, 120) * k
        rh = rw * (0.18 + 0.25 * y / h)
        d.ellipse([x - rw, y - rh, x + rw, y + rh], fill=(0, 0, 0, 70))
        d.arc([x - rw, y - rh, x + rw, y + rh], 0, 180, fill=(255, 255, 255, 60), width=max(1, int(rh * 0.2)))
    if rocks:
        for _ in range(45):
            x, y = r.normal(520, 60), r.uniform(170, 290)
            s = r.uniform(4, 14) * (y / h + 0.3)
            d.ellipse([x - s, y - s * 0.7, x + s, y + s * 0.5], fill=(55, 55, 52, 255))
            d.ellipse([x - s * 0.8, y - s * 0.75, x + s * 0.3, y - s * 0.1], fill=(175, 175, 170, 255))
    sky = STARS[:HZ].copy()
    ground = np.asarray(img)
    return np.vstack([sky, ground])


GROUND = make_ground(4)
GROUND_ROCKS = make_ground(4, rocks=True)

# Świt na Przylądku: wysokie niebo (pod ruch kamery w górę)
PAD_EXTRA = 700
GROUND_Y = 1080


def make_pad_bg():
    h = H + PAD_EXTRA
    gy = GROUND_Y + PAD_EXTRA
    sky = vgrad([(0, (4, 6, 22)), (0.45, (20, 30, 75)), (gy / h * 0.93, (225, 135, 85)), (gy / h, (250, 190, 120)), (1, (250, 190, 120))], h)
    yy, xx = np.mgrid[0:h, 0:W]
    dist = np.sqrt((xx - 560) ** 2 + ((yy - gy + 15) * 1.6) ** 2)
    sky = sky + (np.exp(-dist / 180) * 160)[..., None] * np.array([1, 0.75, 0.45])
    sky = np.clip(sky, 0, 255).astype(np.uint8)
    stars = np.vstack([make_stars(500, 9, W, PAD_EXTRA + 300), np.zeros((h - PAD_EXTRA - 300, W, 3), np.uint8)])
    fade = np.clip(1 - yy / (PAD_EXTRA + 250), 0, 1)[..., None]
    sky = np.clip(sky + stars * fade * 0.8, 0, 255).astype(np.uint8)
    img = Image.fromarray(sky)
    d = ImageDraw.Draw(img)
    tree = vnoise(W, 1, 40, 2, 3)[0]
    for x in range(W):
        d.line([(x, gy - 6 - tree[x] * 16), (x, gy)], fill=(14, 16, 18))
    d.rectangle([0, gy, W, h], fill=(16, 18, 20))
    for i in range(18):  # odbicia na wodzie/bagnie
        y = gy + 12 + i * 9
        d.line([(380 - i * 8, y), (700 + i * 6, y)], fill=(60 - i * 2, 45 - i * 2, 35 - i), width=1)
    return np.asarray(img)


PAD_BG = make_pad_bg()

# Wodowanie
SEA_HZ = 750


def make_sea_bg():
    sky = vgrad([(0, (60, 110, 185)), (SEA_HZ / H, (195, 215, 232)), (SEA_HZ / H + 0.0001, (35, 80, 120)), (1, (8, 30, 60))], H)
    yy, xx = np.mgrid[0:H, 0:W]
    glow = np.exp(-np.sqrt((xx - 200) ** 2 + ((yy - 380) * 1.3) ** 2) / 220) * 90
    sky = sky + glow[..., None] * np.array([1, 0.95, 0.8])
    return np.clip(sky, 0, 255).astype(np.uint8)


SEA_BG = make_sea_bg()

GRAIN = [R.normal(0, 6.5, (H, W, 1)).astype(np.int16) for _ in range(8)]
_yy, _xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.55 * (((_xx - W / 2) / (W * 0.62)) ** 2 + ((_yy - H / 2) / (H * 0.75)) ** 2)).clip(0.25, 1).astype(np.float32)[..., None]


# ---------------------------------------------------------------- cząsteczki
class Particles:
    def __init__(self):
        self.p = []

    def add(self, x, y, vx, vy, r, gr, life, col, alpha):
        self.p.append([x, y, vx, vy, r, gr, 0.0, life, col, alpha])

    def step(self, dt, drag=0.985, grav=0.0):
        keep = []
        for q in self.p:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[2] *= drag
            q[3] = q[3] * drag + grav * dt
            q[4] += q[5] * dt
            q[6] += dt
            if q[6] < q[7]:
                keep.append(q)
        self.p = keep

    def draw(self, d, oy=0.0):
        for x, y, _, _, r, _, age, life, col, alpha in self.p:
            a = alpha * min(1, age * 4) * (1 - age / life)
            if a > 2:
                d.ellipse([x - r, y + oy - r, x + r, y + oy + r], fill=col + (int(a),))


def composite(img, layer, blur):
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')


# ---------------------------------------------------------------- obiekty
def draw_saturn(d, cx, by, u):
    body = (236, 236, 230)

    def seg(y0, y1, w0, w1, col=body):
        Y0, Y1 = by - y0 * u, by - y1 * u
        d.polygon([(cx - w0 / 2 * u, Y0), (cx + w0 / 2 * u, Y0), (cx + w1 / 2 * u, Y1), (cx - w1 / 2 * u, Y1)], fill=col)
        sh = tuple(int(c * 0.6) for c in col)
        d.polygon([(cx + w0 / 2 * u * 0.3, Y0), (cx + w0 / 2 * u, Y0), (cx + w1 / 2 * u, Y1), (cx + w1 / 2 * u * 0.3, Y1)], fill=sh)

    dark = (28, 28, 30)
    for dx in (-3.2, 0, 3.2):  # dysze F-1
        d.polygon([(cx + (dx - 1) * u, by), (cx + (dx + 1) * u, by), (cx + (dx + 1.7) * u, by + 6 * u), (cx + (dx - 1.7) * u, by + 6 * u)], fill=(55, 55, 58))
    for sx in (-1, 1):  # stateczniki
        d.polygon([(cx + sx * 5 * u, by - 12 * u), (cx + sx * 7.2 * u, by - 2 * u), (cx + sx * 7.2 * u, by + 1 * u), (cx + sx * 5 * u, by + 1 * u)], fill=(210, 210, 205) if sx < 0 else (130, 130, 128))
    seg(0, 3, 10, 10, dark)
    seg(3, 38, 10, 10)
    d.rectangle([cx - 5 * u, by - 30 * u, cx - 2.5 * u, by - 3 * u], fill=dark)  # czarne panele S-IC
    d.rectangle([cx + 2.5 * u, by - 30 * u, cx + 5 * u, by - 3 * u], fill=(18, 18, 20))
    seg(38, 42, 10, 10, dark)
    seg(42, 48, 10, 10, (205, 205, 200))
    seg(48, 72, 10, 10)
    seg(72, 74, 10, 10, dark)
    seg(74, 78, 10, 6.6)
    seg(78, 81, 6.6, 6.6, dark)
    seg(81, 96, 6.6, 6.6)
    seg(96, 97, 6.6, 6.6, (150, 150, 150))
    seg(97, 106, 6.6, 3.9)
    seg(106, 110, 3.9, 0.6, (225, 225, 220))
    d.line([(cx, by - 110 * u), (cx, by - 118 * u)], fill=(200, 200, 195), width=max(1, int(0.5 * u)))
    seg(115, 119, 0.9, 0.15, (210, 210, 205))


def draw_tower(d, cx, by, gy, u, arms=True):
    red, red_d = (165, 52, 40), (110, 35, 28)
    x0, x1 = cx - 17 * u, cx - 11 * u
    top = by - 126 * u
    w = max(1, int(0.45 * u))
    d.rectangle([x0, top, x0 + w, gy], fill=red)
    d.rectangle([x1 - w, top, x1, gy], fill=red_d)
    y = gy
    while y > top:
        y2 = y - 6 * u
        d.line([(x0, y), (x1, max(y2, top))], fill=red, width=w)
        d.line([(x1, y), (x0, max(y2, top))], fill=red_d, width=w)
        d.line([(x0, y), (x1, y)], fill=red, width=w)
        y = y2
    d.rectangle([x0 - 3 * u, top - 3 * u, x1 + 7 * u, top], fill=red)  # dźwig
    if arms:
        for m in (36, 58, 72, 86, 99):
            edge = 5 if m < 76 else 3.3
            d.rectangle([x1, by - m * u - 1.2 * u, cx - edge * u, by - m * u + 1.2 * u], fill=red_d)
    d.rectangle([cx - 30 * u, by + 6 * u, cx + 22 * u, gy + 2], fill=(52, 52, 56))  # platforma
    d.rectangle([cx - 30 * u, by + 6 * u, cx + 22 * u, by + 7.5 * u], fill=(80, 80, 85))


def draw_lm(d, cx, fy, s):
    gold, gold_d = (210, 165, 62), (150, 112, 42)
    grey, grey_d = (188, 188, 182), (118, 118, 115)
    lw = max(2, int(0.18 * s))
    for sx in (-1, 1):
        d.line([(cx + sx * 1.9 * s, fy - 2.9 * s), (cx + sx * 3.4 * s, fy - 0.2 * s)], fill=(150, 150, 148), width=lw)
        d.line([(cx + sx * 1.7 * s, fy - 2.4 * s), (cx + sx * 3.2 * s, fy - 0.8 * s)], fill=(120, 120, 118), width=max(1, lw // 2))
        d.ellipse([cx + sx * 3.4 * s - 0.55 * s, fy - 0.25 * s, cx + sx * 3.4 * s + 0.55 * s, fy + 0.06 * s], fill=(175, 175, 170))
    d.polygon([(cx - 0.5 * s, fy - 2.4 * s), (cx + 0.5 * s, fy - 2.4 * s), (cx + 0.8 * s, fy - 1.6 * s), (cx - 0.8 * s, fy - 1.6 * s)], fill=(45, 45, 45))
    d.polygon([(cx - 2.1 * s, fy - 2.3 * s), (cx + 2.1 * s, fy - 2.3 * s), (cx + 2.1 * s, fy - 3.9 * s), (cx - 2.1 * s, fy - 3.9 * s)], fill=gold)
    d.polygon([(cx + 0.7 * s, fy - 2.3 * s), (cx + 2.1 * s, fy - 2.3 * s), (cx + 2.1 * s, fy - 3.9 * s), (cx + 0.7 * s, fy - 3.9 * s)], fill=gold_d)
    d.line([(cx, fy - 2.3 * s), (cx, fy - 0.2 * s)], fill=(160, 160, 158), width=lw)
    for k in range(5):  # drabinka
        yk = fy - 0.6 * s - k * 0.33 * s
        d.line([(cx - 0.25 * s, yk), (cx + 0.25 * s, yk)], fill=(190, 190, 185), width=max(1, lw // 2))
    d.ellipse([cx - 0.55 * s, fy - 0.25 * s, cx + 0.55 * s, fy + 0.06 * s], fill=(175, 175, 170))
    pts = [(cx - 1.9 * s, fy - 3.95 * s), (cx + 1.9 * s, fy - 3.95 * s), (cx + 2.0 * s, fy - 5.2 * s), (cx + 1.2 * s, fy - 6.3 * s), (cx - 1.2 * s, fy - 6.3 * s), (cx - 2.0 * s, fy - 5.2 * s)]
    d.polygon(pts, fill=grey)
    d.polygon([(cx + 0.6 * s, fy - 3.95 * s), (cx + 1.9 * s, fy - 3.95 * s), (cx + 2.0 * s, fy - 5.2 * s), (cx + 1.2 * s, fy - 6.3 * s), (cx + 0.6 * s, fy - 6.3 * s)], fill=grey_d)
    d.polygon([(cx - 0.95 * s, fy - 5.0 * s), (cx - 0.2 * s, fy - 5.0 * s), (cx - 0.55 * s, fy - 5.75 * s)], fill=(18, 18, 26))
    d.polygon([(cx + 0.2 * s, fy - 5.0 * s), (cx + 0.95 * s, fy - 5.0 * s), (cx + 0.55 * s, fy - 5.75 * s)], fill=(18, 18, 26))
    d.rectangle([cx - 0.45 * s, fy - 4.8 * s, cx + 0.45 * s, fy - 4.0 * s], fill=(150, 150, 145))
    d.rectangle([cx - 0.5 * s, fy - 6.8 * s, cx + 0.5 * s, fy - 6.3 * s], fill=(165, 165, 160))
    d.line([(cx + 1.2 * s, fy - 6.2 * s), (cx + 1.9 * s, fy - 7.0 * s)], fill=(205, 205, 200), width=max(1, lw // 2))
    d.ellipse([cx + 1.6 * s, fy - 7.45 * s, cx + 2.35 * s, fy - 6.8 * s], outline=(225, 225, 220), width=max(1, lw // 2))


def draw_astronaut(d, cx, fy, s, phase=0.0, face=-1):
    white, shade, boot = (236, 236, 232), (172, 172, 168), (95, 95, 95)
    sw = math.sin(phase) * 0.22 * s
    for i, ox in enumerate((sw, -sw)):
        col = shade if i == 0 else white
        x0 = cx - 0.24 * s + ox if i == 0 else cx + 0.01 * s + ox
        d.rounded_rectangle([x0, fy - 0.88 * s, x0 + 0.24 * s, fy - 0.06 * s], radius=int(0.08 * s), fill=col)
        d.rectangle([x0 - 0.02 * s, fy - 0.12 * s, x0 + 0.27 * s, fy], fill=boot)
    bx = cx - face * 0.32 * s
    d.rounded_rectangle([bx - 0.2 * s, fy - 1.62 * s, bx + 0.2 * s, fy - 0.95 * s], radius=int(0.05 * s), fill=shade)
    d.rounded_rectangle([cx - 0.3 * s, fy - 1.48 * s, cx + 0.3 * s, fy - 0.8 * s], radius=int(0.1 * s), fill=white)
    d.rectangle([cx - 0.14 * s, fy - 1.32 * s, cx + 0.14 * s, fy - 1.14 * s], fill=(120, 120, 125))
    for i, side in enumerate((-1, 1)):
        a = -sw * 0.8 if i == 0 else sw * 0.8
        x = cx + side * 0.36 * s
        d.line([(x, fy - 1.38 * s), (x + a, fy - 0.95 * s)], fill=white if side == face else shade, width=int(0.17 * s))
        d.ellipse([x + a - 0.08 * s, fy - 1.02 * s, x + a + 0.08 * s, fy - 0.86 * s], fill=(220, 220, 215))
    hx, hy, hr = cx + face * 0.03 * s, fy - 1.66 * s, 0.21 * s
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=white)
    d.ellipse([hx + face * 0.05 * s - hr * 0.78, hy - hr * 0.62, hx + face * 0.05 * s + hr * 0.78, hy + hr * 0.6], fill=(205, 160, 55))
    d.ellipse([hx + face * 0.02 * s - hr * 0.35, hy - hr * 0.45, hx + face * 0.02 * s - hr * 0.05, hy - hr * 0.2], fill=(255, 230, 160))


def draw_flag(d, x, fy, s, wave=0.0):
    d.line([(x, fy), (x, fy - 2.5 * s)], fill=(210, 210, 210), width=max(2, int(0.05 * s)))
    top = fy - 2.45 * s
    fw, fh = 1.5 * s, 0.95 * s
    d.line([(x, top), (x + fw, top)], fill=(210, 210, 210), width=max(1, int(0.04 * s)))
    n = 7
    for i in range(n):
        y0 = top + i * fh / n
        col = (178, 34, 52) if i % 2 == 0 else (240, 240, 240)
        pts = []
        for k in range(13):
            xx = x + fw * k / 12
            pts.append((xx, y0 + math.sin(k * 0.9 + wave) * 0.03 * s))
        for k in range(12, -1, -1):
            xx = x + fw * k / 12
            pts.append((xx, y0 + fh / n + math.sin(k * 0.9 + wave) * 0.03 * s))
        d.polygon(pts, fill=col)
    d.rectangle([x, top, x + fw * 0.42, top + fh * 4 / 7], fill=(40, 50, 110))
    for i in range(4):
        for j in range(3):
            cx, cy = x + fw * 0.42 * (i + 0.6) / 4.2, top + fh * 4 / 7 * (j + 0.6) / 3.2
            d.ellipse([cx - 1.5, cy - 1.5, cx + 1.5, cy + 1.5], fill=(235, 235, 235))


def draw_stack(d, x, y, s):
    grey, gd = (205, 205, 200), (125, 125, 122)
    d.polygon([(x - 1.3 * s, y - 1.2 * s), (x, y - 0.5 * s), (x, y + 0.5 * s), (x - 1.3 * s, y + 1.2 * s)], fill=(70, 70, 72))
    d.rectangle([x, y - 1.95 * s, x + 7.4 * s, y + 1.95 * s], fill=grey)
    d.rectangle([x, y + 0.6 * s, x + 7.4 * s, y + 1.95 * s], fill=gd)
    d.rectangle([x + 2 * s, y - 1.95 * s, x + 2.6 * s, y + 1.95 * s], fill=(160, 160, 158))
    d.polygon([(x + 7.4 * s, y - 1.95 * s), (x + 10.6 * s, y - 0.35 * s), (x + 10.6 * s, y + 0.35 * s), (x + 7.4 * s, y + 1.95 * s)], fill=(232, 232, 228))
    d.polygon([(x + 7.4 * s, y + 0.6 * s), (x + 10.6 * s, y + 0.1 * s), (x + 10.6 * s, y + 0.35 * s), (x + 7.4 * s, y + 1.95 * s)], fill=(160, 160, 158))
    lx = x + 10.9 * s
    d.rectangle([x + 10.6 * s, y - 0.4 * s, lx, y + 0.4 * s], fill=(160, 160, 160))
    d.polygon([(lx, y - 1.6 * s), (lx + 2.6 * s, y - 2.0 * s), (lx + 2.6 * s, y + 2.0 * s), (lx, y + 1.6 * s)], fill=(188, 188, 182))
    d.rectangle([lx + 2.6 * s, y - 2.1 * s, lx + 4.3 * s, y + 2.1 * s], fill=(210, 165, 62))
    d.rectangle([lx + 2.6 * s, y + 0.5 * s, lx + 4.3 * s, y + 2.1 * s], fill=(150, 112, 42))
    for sy in (-1, 1):
        d.line([(lx + 4.3 * s, y + sy * 2.1 * s), (lx + 3.0 * s, y + sy * 3.0 * s)], fill=(160, 160, 158), width=max(1, int(0.25 * s)))


def draw_capsule(d, cx, by, s, chutes=1.0, sway=0.0):
    apex = (cx, by - 3.3 * s)
    if chutes > 0:
        a = int(255 * chutes)
        for k, (dx, dy) in enumerate(((-4.2, -11.5), (0, -13.2), (4.2, -11.5))):
            px, py = cx + (dx + sway) * s, by + dy * s - (1 - chutes) * -3 * s
            r = 3.0 * s
            for seg in range(8):
                col = (205, 55, 45, a) if seg % 2 == 0 else (240, 240, 235, a)
                d.pieslice([px - r, py - r * 0.75, px + r, py + r * 0.75], 180 + seg * 22.5, 180 + (seg + 1) * 22.5, fill=col)
            for ex in (-r, -r * 0.4, r * 0.4, r):
                d.line([(px + ex, py), apex], fill=(230, 230, 230, int(a * 0.7)), width=1)
    d.polygon([(cx - 1.95 * s, by), (cx + 1.95 * s, by), (cx + 0.35 * s, by - 3.0 * s), (cx - 0.35 * s, by - 3.0 * s)], fill=(215, 215, 210, 255))
    d.polygon([(cx + 0.6 * s, by), (cx + 1.95 * s, by), (cx + 0.35 * s, by - 3.0 * s), (cx + 0.1 * s, by - 3.0 * s)], fill=(140, 140, 136, 255))
    d.rectangle([cx - 0.35 * s, by - 3.3 * s, cx + 0.35 * s, by - 3.0 * s], fill=(120, 120, 118, 255))
    d.rectangle([cx - 1.95 * s, by - 0.2 * s, cx + 1.95 * s, by + 0.1 * s], fill=(90, 70, 50, 255))


# ---------------------------------------------------------------- sceny
def sc_title(t, dur, st):
    img = Image.fromarray(np.roll(STARS, int(t * 5), axis=1))
    rise = ease(t / dur) * 60
    img.paste(MOON, (int(W - 560), int(H - 640 - rise)), MOON)
    d = ImageDraw.Draw(img, 'RGBA')
    a1 = ease((t - 0.2) / 1.0)
    a2 = ease((t - 0.9) / 0.9)

    def center(txt, y, font, col, a):
        bb = d.textbbox((0, 0), txt, font=font)
        x = (W - (bb[2] - bb[0])) / 2
        d.text((x + 3, y + 3), txt, font=font, fill=(0, 0, 0, int(170 * a)))
        d.text((x, y), txt, font=font, fill=col + (int(255 * a),))

    center('APOLLO 11', 330, F_TITLE, (245, 240, 225), a1)
    center('16 – 24 lipca 1969', 460, F_SUB, (230, 190, 110), a2)
    center('Pierwsi ludzie na Księżycu', 515, F_SMALL, (205, 205, 210), a2)
    return img


def sc_pad(t, dur, st):
    k = ease(t / dur)
    u = lerp(5.0, 5.4, k)
    cx = 410
    gy = GROUND_Y
    by = gy - 6 * u - 7.5 * u
    img = Image.fromarray(PAD_BG[PAD_EXTRA:PAD_EXTRA + H])
    d = ImageDraw.Draw(img)
    draw_tower(d, cx, by, gy, u)
    draw_saturn(d, cx, by, u)
    ps = st.setdefault('vap', Particles())
    if random.random() < 0.7:
        m = random.choice((72, 80, 96))
        side = random.choice((-1, 1))
        ps.add(cx + side * 4 * u, by - m * u, side * random.uniform(8, 25) + 10, random.uniform(-6, 10), 5, 12, random.uniform(2, 3.5), (245, 245, 250), 150)
    ps.step(1 / FPS)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ps.draw(ImageDraw.Draw(lay))
    return composite(img, lay, 3)


T_IGN, T_REL = 3.0, 5.0


def sc_launch(t, dur, st):
    u = 5.4
    cx = 410
    rise = 0.0 if t < T_REL else 0.5 * 46 * (t - T_REL) ** 2
    cam = min(PAD_EXTRA - 5, max(0.0, rise - 200) * 0.85)
    gy = GROUND_Y + cam
    by0 = GROUND_Y - 13.5 * u
    by = by0 - rise + cam
    img = Image.fromarray(PAD_BG[int(PAD_EXTRA - cam):int(PAD_EXTRA - cam) + H])
    d = ImageDraw.Draw(img)
    ps = st.setdefault('smoke', Particles())
    k = ease((t - T_IGN) / 1.3) if t > T_IGN else 0
    ne = by + 6 * u
    if t > T_IGN:
        lf = (130 + 230 * k + min(rise, 300) * 0.6) * random.uniform(0.9, 1.1)
        sy = min(ne + lf * 0.7, GROUND_Y - 2) if rise < 350 else ne + lf * 0.8 - cam
        for _ in range(int(6 + 14 * k)):
            if rise < 350:
                side = random.choice((-1, 1))
                ps.add(cx + random.uniform(-25, 25), sy, side * random.uniform(60, 300), -random.uniform(5, 80), random.uniform(16, 30), random.uniform(22, 50), random.uniform(3.5, 6), (random.randint(205, 240),) * 3, 165)
            else:
                ps.add(cx + random.uniform(-15, 15), sy, random.uniform(-25, 25), random.uniform(10, 60), random.uniform(10, 18), random.uniform(12, 26), random.uniform(3, 5), (random.randint(215, 245),) * 3, 150)
    ps.step(1 / FPS, drag=0.975)
    draw_tower(d, cx, by0 + cam, gy, u, arms=t < 1.5)
    draw_saturn(d, cx, by, u)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    if t > T_IGN:
        lf = (130 + 230 * k + min(rise, 400) * 0.7) * random.uniform(0.88, 1.12)
        ld.ellipse([cx - 40 * u, ne - 20 * u, cx + 40 * u, ne + lf + 20 * u], fill=(255, 140, 50, int(55 * k)))
        ld.ellipse([cx - 7.5 * u, ne - 8, cx + 7.5 * u, ne + lf], fill=(255, 125, 35, int(215 * k)))
        ld.ellipse([cx - 5 * u, ne - 4, cx + 5 * u, ne + lf * 0.78], fill=(255, 215, 110, int(235 * k)))
        ld.ellipse([cx - 3 * u, ne, cx + 3 * u, ne + lf * 0.45], fill=(255, 252, 235, int(250 * k)))
    img = composite(img, lay, 7)
    lay2 = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ps.draw(ImageDraw.Draw(lay2), oy=cam)
    img = composite(img, lay2, 3)
    if t < T_IGN:
        n = 3 - int(t)
        a = 1 - (t % 1)
        d2 = ImageDraw.Draw(img, 'RGBA')
        s = str(n)
        bb = d2.textbbox((0, 0), s, font=F_BIG)
        d2.text((W * 0.74 - (bb[2] - bb[0]) / 2, 420), s, font=F_BIG, fill=(255, 255, 255, int(210 * a)))
    if T_IGN < t < T_REL + 4:
        amp = 5 * k * (1 - clamp((t - T_REL - 1) / 3))
        arr = np.asarray(img)
        arr = np.roll(arr, (int(R.normal() * amp), int(R.normal() * amp)), axis=(0, 1))
        img = Image.fromarray(arr)
    return img


def sc_space(t, dur, st):
    k = t / dur
    img = Image.fromarray(np.roll(STARS, int(-t * 8), axis=0))
    e = EARTH.resize((int(EARTH.width * lerp(1.15, 0.8, k)),) * 2, Image.BILINEAR)
    img.paste(e, (int(300 - e.width / 2), int(1000 - e.height / 2 + t * 12)), e)
    m = MOON_SM.resize((int(MOON_SM.width * lerp(0.35, 0.7, k)),) * 2, Image.BILINEAR)
    img.paste(m, (int(520 - m.width / 2), int(330 - m.height / 2)), m)
    d = ImageDraw.Draw(img)
    draw_stack(d, lerp(150, 330, k), lerp(720, 600, k), 8.5)
    return img


T_TOUCH = 7.0
TD_Y = 960


def sc_descent(t, dur, st):
    img = Image.fromarray(GROUND_ROCKS.copy())
    img.paste(EARTH_SM, (90, 380), EARTH_SM)
    d = ImageDraw.Draw(img, 'RGBA')
    p = clamp(t / T_TOUCH)
    fy = lerp(380, TD_Y, 1 - (1 - p) ** 1.6)
    cx = lerp(520, 300, ease(clamp((t - 1.5) / 5)))
    alt = TD_Y - fy
    s = 26
    sh = max(0.15, 1 - alt / 500)
    d.ellipse([cx + alt * 0.25 - 100 * sh, TD_Y - 14 * sh, cx + alt * 0.25 + 100 * sh, TD_Y + 14 * sh], fill=(0, 0, 0, int(140 * sh)))
    ps = st.setdefault('dust', Particles())
    if t < T_TOUCH and alt < 190:
        f = 1 - alt / 190
        for _ in range(int(10 * f) + 1):
            side = random.choice((-1, 1))
            ps.add(cx + side * random.uniform(5, 35), TD_Y + random.uniform(-6, 8), side * random.uniform(200, 550), random.uniform(-15, 5), random.uniform(3, 8), random.uniform(10, 30), random.uniform(0.6, 1.4), (190, 188, 180), int(140 * f))
    ps.step(1 / FPS, drag=0.96)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ps.draw(ld)
    if t < T_TOUCH:
        g = random.uniform(0.7, 1)
        ld.ellipse([cx - 1.2 * s, fy - 1.9 * s, cx + 1.2 * s, fy + 1.0 * s], fill=(255, 220, 170, int(120 * g)))
    img = composite(img, lay, 2)
    draw_lm(ImageDraw.Draw(img), cx, fy, s)
    return img


def sc_walk(t, dur, st):
    img = Image.fromarray(GROUND.copy())
    img.paste(EARTH_SM, (520, 380), EARTH_SM)
    d = ImageDraw.Draw(img, 'RGBA')
    draw_lm(d, 560, 860, 17)
    wk = clamp(t / 5.0)
    ax = lerp(500, 330, wk)
    hop = abs(math.sin(t * 3.4)) * 12 * (1 if wk < 1 else 0)
    for i in range(int(wk * 12)):
        fx = 500 - i * 170 / 12
        fyy = 1002 + (6 if i % 2 else -3)
        d.ellipse([fx - 9, fyy - 4, fx + 9, fyy + 4], fill=(40, 40, 40, 150))
    draw_flag(d, 175, 1000, 90, wave=0.0)
    d.ellipse([ax - 60, 994, ax + 55, 1010], fill=(0, 0, 0, 110))
    draw_astronaut(d, ax, 1000 - hop, 90, phase=t * 6.8 if wk < 1 else 0.0, face=-1)
    z = lerp(1.0, 1.1, ease(t / dur))
    if z > 1.001:
        cw, ch = W / z, H / z
        x0, y0 = (W - cw) * 0.45, (H - ch) * 0.7
        img = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
    return img


T_SPLASH = 5.5
SP_Y = 930


def sc_splash(t, dur, st):
    img = Image.fromarray(SEA_BG.copy())
    d = ImageDraw.Draw(img, 'RGBA')
    for i in range(54):
        y = SEA_HZ + 4 + (i / 54) ** 1.6 * (H - SEA_HZ)
        amp = 1 + 7 * (y - SEA_HZ) / (H - SEA_HZ)
        pts = [(x, y + math.sin(x / (30 + i * 3) + t * 1.5 + i) * amp) for x in range(0, W + 20, 20)]
        d.line(pts, fill=(170, 200, 225, 40 + i), width=1)
    p = clamp(t / T_SPLASH)
    by = lerp(420, SP_Y, p) if t < T_SPLASH else SP_Y + math.sin((t - T_SPLASH) * 2.2) * 3
    sway = math.sin(t * 1.1) * 0.4
    chu = 1.0 if t < T_SPLASH else clamp(1 - (t - T_SPLASH) / 1.5)
    s = 26
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    draw_capsule(ld, 380, by, s, chutes=chu, sway=sway)
    ps = st.setdefault('spray', Particles())
    if T_SPLASH <= t < T_SPLASH + 0.25:
        for _ in range(30):
            ps.add(380 + random.uniform(-50, 50), SP_Y, random.uniform(-180, 180), -random.uniform(140, 420), random.uniform(4, 9), random.uniform(5, 15), random.uniform(0.8, 1.6), (245, 250, 255), 220)
    ps.step(1 / FPS, drag=0.98, grav=420)
    ps.draw(ld)
    if t > T_SPLASH:
        rr = (t - T_SPLASH) * 120
        a = int(160 * clamp(1 - (t - T_SPLASH) / 3))
        ld.ellipse([380 - rr, SP_Y - rr * 0.12, 380 + rr, SP_Y + rr * 0.12], outline=(240, 245, 255, a), width=3)
    return composite(img, lay, 0)


def sc_end(t, dur, st):
    img = Image.fromarray((STARS * 0.4).astype(np.uint8))
    d = ImageDraw.Draw(img, 'RGBA')
    lines = ['„Tutaj ludzie z planety Ziemia', 'po raz pierwszy postawili stopę', 'na Księżycu. Lipiec 1969 r. n.e.',
             'Przybyliśmy w pokoju', 'w imieniu całej ludzkości.”']
    a = ease((t - 0.3) / 1.2)
    for i, ln in enumerate(lines):
        bb = d.textbbox((0, 0), ln, font=F_END)
        d.text(((W - (bb[2] - bb[0])) / 2, 400 + i * 52), ln, font=F_END, fill=(240, 235, 220, int(255 * a)))
    a2 = ease((t - 1.6) / 1.0)
    for i, s in enumerate(('— tablica pozostawiona na Księżycu', 'przez załogę Apollo 11')):
        bb = d.textbbox((0, 0), s, font=F_SMALL)
        d.text(((W - (bb[2] - bb[0])) / 2, 690 + i * 32), s, font=F_SMALL, fill=(230, 190, 110, int(230 * a2)))
    return img


SCENES = [
    (sc_title, 3.0, []),
    (sc_pad, 6.0, [(0.4, 6.0, '16 LIPCA 1969 · FLORYDA', 'Saturn V – najpotężniejsza rakieta, jaką kiedykolwiek zbudowano. 111 metrów, prawie 3000 ton.')]),
    (sc_launch, 11.0, [(3.2, 11.0, 'START', 'Na pokładzie: Neil Armstrong, Buzz Aldrin i Michael Collins.')]),
    (sc_space, 6.0, [(0.4, 6.0, 'W DRODZE NA KSIĘŻYC', 'Trzy dni podróży – blisko 400 tysięcy kilometrów.')]),
    (sc_descent, 10.0, [(0.4, 6.8, '20 LIPCA 1969 · LĄDOWNIK EAGLE', 'Alarmy komputera, kończy się paliwo. Armstrong przejmuje stery i omija pole głazów.'),
                        (7.2, 10.0, 'MORZE SPOKOJU', '„Houston, tu Baza Spokoju. Orzeł wylądował.”')]),
    (sc_walk, 9.0, [(0.6, 9.0, 'KILKA GODZIN PÓŹNIEJ', '„To jest mały krok człowieka, ale wielki skok dla ludzkości.”\n– Neil Armstrong')]),
    (sc_splash, 8.0, [(0.4, 8.0, '24 LIPCA 1969 · PACYFIK', 'Kapsuła Columbia wodowała bezpiecznie. Misja zakończona.')]),
    (sc_end, 5.5, []),
]


def wrap(d, text, font, maxw):
    out = []
    for para in text.split('\n'):
        cur = ''
        for w in para.split(' '):
            trial = (cur + ' ' + w).strip()
            if d.textlength(trial, font=font) <= maxw or not cur:
                cur = trial
            else:
                out.append(cur)
                cur = w
        out.append(cur)
    return out


def draw_caption(img, top, main, a):
    if a <= 0.01:
        return
    d = ImageDraw.Draw(img, 'RGBA')
    lines = wrap(d, main, F_CAP, W - 110)
    lh = 42
    y = 150
    hgt = 36 + lh * len(lines) + 26
    d.rounded_rectangle([30, y - 20, W - 30, y - 20 + hgt], radius=18, fill=(0, 0, 0, int(120 * a)))
    bb = d.textbbox((0, 0), top, font=F_CAPB)
    d.text(((W - (bb[2] - bb[0])) / 2, y), top, font=F_CAPB, fill=(235, 195, 115, int(255 * a)))
    for i, ln in enumerate(lines):
        bb = d.textbbox((0, 0), ln, font=F_CAP)
        x = (W - (bb[2] - bb[0])) / 2
        yy = y + 36 + i * lh
        d.text((x + 2, yy + 2), ln, font=F_CAP, fill=(0, 0, 0, int(190 * a)))
        d.text((x, yy), ln, font=F_CAP, fill=(255, 255, 255, int(255 * a)))


# ---------------------------------------------------------------- dźwięk
def synth_audio(path, total):
    sr = 44100
    n = int(total * sr) + sr
    t = np.arange(n) / sr
    L = np.zeros(n)
    Rr = np.zeros(n)
    chords = [
        (110, 220, 261.63, 329.63), (87.31, 174.61, 220, 261.63), (130.81, 196, 261.63, 329.63),
        (110, 220, 246.94, 329.63), (82.41, 164.81, 196, 246.94), (130.81, 261.63, 329.63, 392),
        (87.31, 174.61, 220, 349.23), (65.41, 130.81, 196, 261.63, 329.63)]
    starts = np.cumsum([0] + [s[1] for s in SCENES])
    for i, ch in enumerate(chords):
        a, b = starts[i], starts[i + 1] + 1.5
        i0, i1 = int(a * sr), min(n, int(b * sr))
        tt = t[i0:i1] - a
        env = np.clip(tt / 1.5, 0, 1) * np.clip((b - a - tt) / 1.5, 0, 1)
        trem = 1 + 0.12 * np.sin(2 * np.pi * 0.25 * tt)
        for f in ch:
            for out, det in ((L, 0.998), (Rr, 1.002)):
                ph = 2 * np.pi * f * det * tt
                out[i0:i1] += (np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph)) * env * trem * 0.045
    rng = np.random.default_rng(1)

    def smooth_noise(dur, k):
        m = int(dur * sr)
        w = rng.normal(0, 1, m + k)
        c = np.cumsum(w)
        return (c[k:] - c[:-k])[:m] / math.sqrt(k)

    def brown(dur):
        sr2 = 2205
        m = int(dur * sr2) + 1
        c = np.cumsum(rng.normal(0, 1, m))
        k = 60
        cc = np.cumsum(np.concatenate([[0], c]))
        ma = np.convolve(c, np.ones(k) / k, mode='same')
        x = c - ma
        x /= np.abs(x).max() + 1e-9
        return np.interp(np.arange(int(dur * sr)) / sr, np.arange(m) / sr2, x)

    def add(start, sig, gain):
        i0 = int(start * sr)
        i1 = min(n, i0 + len(sig))
        L[i0:i1] += sig[:i1 - i0] * gain
        Rr[i0:i1] += sig[:i1 - i0] * gain

    def tone(f, dur):
        tt = np.arange(int(dur * sr)) / sr
        return np.sin(2 * np.pi * f * tt) * np.clip(tt / 0.005, 0, 1) * np.clip((dur - tt) / 0.005, 0, 1)

    T_launch = starts[2]
    for k in range(3):
        add(T_launch + k, tone(880, 0.12), 0.18)
    rum_d = SCENES[2][1] - T_IGN + 2.5
    rum = brown(rum_d) * 0.7 + smooth_noise(rum_d, 12) * 0.12
    tt = np.arange(len(rum)) / sr
    rum *= np.clip(tt / 1.4, 0, 1) * np.clip((rum_d - tt) / 3.0, 0, 1)
    add(T_launch + T_IGN, rum, 0.85)
    T_desc = starts[4]
    for q in (T_desc + 0.4, T_desc + T_TOUCH + 0.2, starts[5] + 0.6):
        add(q, tone(2525, 0.25), 0.1)
    hiss = smooth_noise(T_TOUCH, 8)
    tt = np.arange(len(hiss)) / sr
    add(T_desc, hiss * np.clip(tt / 1.0, 0, 1) * (0.4 + 0.6 * tt / T_TOUCH), 0.06)
    T_sp = starts[6] + T_SPLASH
    sp = smooth_noise(2.0, 6) * 0.6 + brown(2.0) * 0.6
    tt = np.arange(len(sp)) / sr
    add(T_sp, sp * np.exp(-tt * 2.2), 0.5)
    mix = np.stack([L, Rr], 1)[:int(total * sr)]
    fade = np.clip((total - np.arange(len(mix)) / sr) / 2.5, 0, 1)
    mix *= fade[:, None]
    mix *= np.clip(np.arange(len(mix)) / sr / 1.0, 0, 1)[:, None]
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.85
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((mix * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- render
def main():
    total = sum(s[1] for s in SCENES)
    if LIMIT:
        total = min(total, LIMIT)
    print('audio...', flush=True)
    synth_audio(WAV, total)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', WAV, '-vf', 'scale=1080:1920:flags=lanczos', '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    fi = 0
    t0 = 0.0
    for idx, (fn, dur, caps) in enumerate(SCENES):
        st = {}
        nfr = int(round(dur * FPS))
        for f in range(nfr):
            gt = t0 + f / FPS
            if LIMIT and gt >= LIMIT:
                break
            t = f / FPS
            img = fn(t, dur, st)
            arr = np.asarray(img, np.float32) * VIG
            arr = np.clip(arr.astype(np.int16) + GRAIN[fi % 8], 0, 255).astype(np.uint8)
            img = Image.fromarray(arr)
            for c0, c1, top, main_t in caps:
                a = ease((t - c0) / 0.6) * (1 - ease((t - (c1 - 0.5)) / 0.5))
                draw_caption(img, top, main_t, a)
            arr = np.asarray(img).copy()
            arr[:BAR] = 0
            arr[H - BAR:] = 0
            fin = 1.0 if idx == 0 else 0.5
            fade = ease(t / fin) * ease((dur - t) / 0.5)
            if fade < 0.999:
                arr = (arr * fade).astype(np.uint8)
            ff.stdin.write(arr.tobytes())
            fi += 1
        t0 += dur
        print(f'scena {idx + 1}/{len(SCENES)} gotowa ({fi} klatek)', flush=True)
    ff.stdin.close()
    ff.wait()
    print('OK', OUT)


main()
