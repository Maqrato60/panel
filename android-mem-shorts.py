"""Mem 'zaznacz jedno' – wersja z Androidem. Pionowy Short, renderowany lokalnie."""
import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 720, 1280, 30
OUT = sys.argv[1]
TOTAL = 11.0
random.seed(5)
R = np.random.default_rng(5)
FD = '/usr/share/fonts/truetype/dejavu/'
def F(n, s): return ImageFont.truetype(FD + n, s)
F_OPT = F('DejaVuSans.ttf', 92)
F_TOP = F('DejaVuSans-Bold.ttf', 54)
F_CLOCK = F('DejaVuSans.ttf', 92)
F_SMALL = F('DejaVuSans.ttf', 22)

T_GLITCH = 3.6
T_REVEAL = 4.0


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def lerp(a, b, t): return a + (b - a) * t


def wobble(pts, amp, seed):
    r = random.Random(seed)
    out = []
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 25))
        for k in range(n):
            t = k / n
            out.append((x0 + (x1 - x0) * t + r.uniform(-amp, amp), y0 + (y1 - y0) * t + r.uniform(-amp, amp)))
    out.append(pts[-1])
    return out


def partial(pts, frac):
    """Pierwsza część łamanej (animacja rysowania)."""
    if frac >= 1:
        return pts
    L = [0.0]
    for i in range(1, len(pts)):
        L.append(L[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    target = L[-1] * frac
    out = [pts[0]]
    for i in range(1, len(pts)):
        if L[i] <= target:
            out.append(pts[i])
        else:
            seg = L[i] - L[i - 1]
            t = (target - L[i - 1]) / seg if seg else 0
            out.append((pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t))
            break
    return out


def stroke(d, pts, w, col=(0, 0, 0)):
    if len(pts) >= 2:
        d.line(pts, fill=col, width=w, joint='curve')
        for p in (pts[0], pts[-1]):
            d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=col)


# geometria kratek
BX, BS = 40, 250
BOX_Y = [230, 560, 900]
BOX1 = [(BX, BOX_Y[0]), (BX + BS, BOX_Y[0]), (BX + BS, BOX_Y[0] + BS), (BX, BOX_Y[0] + BS), (BX, BOX_Y[0])]
BOX2 = [(BX, BOX_Y[1]), (BX + BS, BOX_Y[1]), (BX + BS, BOX_Y[1] + BS), (BX, BOX_Y[1] + BS), (BX, BOX_Y[1])]
y3 = BOX_Y[2]
BOX3 = wobble([(BX + 5, y3 + 10), (BX + 150, y3 + 20), (BX + 270, y3 + 55), (BX + 275, y3 + 270), (BX + 8, y3 + 265), (BX + 5, y3 + 10)], 4, 3)
TY = [  # odręczne "Ty"
    wobble([(420, 960), (590, 948)], 5, 11),
    wobble([(505, 950), (498, 1100)], 5, 12),
    wobble([(560, 1010), (585, 1075), (612, 1080), (640, 1008)], 4, 13),
    wobble([(642, 1008), (630, 1130), (600, 1175), (560, 1160)], 4, 14),
]
CHECK = wobble([(95, 330), (145, 400), (270, 245)], 3, 21)
PEN_PATH = [(0.0, (640, 1200)), (1.5, (560, 1180)), (1.9, (330, 1030)), (2.25, (330, 700)), (2.55, (300, 400)), (2.75, CHECK[0])]


def pen_pos(t):
    if t < 2.75:
        for (t0, p0), (t1, p1) in zip(PEN_PATH, PEN_PATH[1:]):
            if t0 <= t <= t1:
                k = ease((t - t0) / (t1 - t0))
                return (lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k))
        return PEN_PATH[0][1]
    k = clamp((t - 2.75) / 0.45)
    pts = partial(CHECK, k)
    return pts[-1]


def draw_pen(d, x, y):
    # długopis pochylony, czubek w (x, y)
    ang = math.radians(-50)
    ux, uy = math.cos(ang), math.sin(ang)
    px, py = -uy, ux
    L, Wd = 120, 16
    tip = (x, y)
    a = (x + ux * 22 + px * Wd / 2, y + uy * 22 + py * Wd / 2)
    b = (x + ux * 22 - px * Wd / 2, y + uy * 22 - py * Wd / 2)
    c = (x + ux * L - px * Wd / 2, y + uy * L - py * Wd / 2)
    e = (x + ux * L + px * Wd / 2, y + uy * L + py * Wd / 2)
    d.polygon([tip, a, b], fill=(30, 30, 30))
    d.polygon([a, b, c, e], fill=(250, 250, 250), outline=(20, 20, 20))
    d.line([a, e], fill=(20, 20, 20), width=3)
    d.line([b, c], fill=(20, 20, 20), width=3)
    m1 = (x + ux * (L - 30) + px * Wd / 2, y + uy * (L - 30) + py * Wd / 2)
    m2 = (x + ux * (L - 30) - px * Wd / 2, y + uy * (L - 30) - py * Wd / 2)
    d.polygon([m1, m2, c, e], fill=(60, 60, 60))


PAPER = None


def paper():
    global PAPER
    if PAPER is None:
        yy, xx = np.mgrid[0:H, 0:W]
        v = 250 - 28 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2.2
        PAPER = np.repeat(v[..., None], 3, 2).clip(0, 255).astype(np.uint8)
    return Image.fromarray(PAPER)


def s_check(t):
    img = paper()
    d = ImageDraw.Draw(img)
    d.text((W / 2, 120), 'zaznacz jedno:', font=F_TOP, fill=(25, 25, 25), anchor='mm')
    k1 = eout(t / 0.25)
    if k1 > 0:
        stroke(d, partial(BOX1, k1), 10)
        if t > 0.15:
            d.text((330, BOX_Y[0] + BS / 2), 'Android', font=F_OPT, fill=(15, 15, 15), anchor='lm')
    k2 = eout((t - 0.45) / 0.25)
    if k2 > 0:
        stroke(d, partial(BOX2, k2), 10)
        if t > 0.6:
            d.text((330, BOX_Y[1] + BS / 2), 'Miłość', font=F_OPT, fill=(15, 15, 15), anchor='lm')
    k3 = clamp((t - 0.9) / 0.4)
    if k3 > 0:
        stroke(d, partial(BOX3, k3), 15)
    for i, s in enumerate(TY):
        k = clamp((t - 1.25 - i * 0.12) / 0.14)
        if k > 0:
            stroke(d, partial(s, k), 17)
    if t >= 2.75:
        stroke(d, partial(CHECK, clamp((t - 2.75) / 0.45)), 14, (10, 10, 10))
    if t > 1.35:
        x, y = pen_pos(t)
        draw_pen(d, x, y)
    return img


# ------------------------------------------------------------ odsłona telefonu
def phone_img(on):
    pw, ph = 330, 680
    im = Image.new('RGBA', (pw + 20, ph + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, pw + 10, ph + 10], radius=48, fill=(25, 27, 32), outline=(110, 115, 125), width=4)
    sx0, sy0, sx1, sy1 = 24, 24, pw - 4, ph - 4
    if on > 0:
        h = sy1 - sy0
        g = np.zeros((h, sx1 - sx0, 4), np.uint8)
        ys = np.linspace(0, 1, h)[:, None]
        g[..., 0] = (40 + 60 * ys) * on
        g[..., 1] = (60 + 150 * (1 - ys)) * on
        g[..., 2] = (170 + 60 * ys) * on
        g[..., 3] = 255
        scr = Image.fromarray(g, 'RGBA')
        mask = Image.new('L', scr.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, scr.size[0] - 1, scr.size[1] - 1], radius=38, fill=255)
        im.paste(scr, (sx0, sy0), mask)
        a = int(255 * on)
        d.text(((sx0 + sx1) / 2, 150), '12:00', font=F_CLOCK, fill=(255, 255, 255, a), anchor='mm')
        d.text(((sx0 + sx1) / 2, 215), 'sobota, 12 grudnia', font=F_SMALL, fill=(235, 240, 255, a), anchor='mm')
        cols = [(76, 175, 80), (255, 193, 7), (33, 150, 243), (244, 67, 54), (156, 39, 176), (0, 188, 212), (255, 87, 34), (139, 195, 74),
                (63, 81, 181), (233, 30, 99), (0, 150, 136), (255, 152, 0)]
        for i, c in enumerate(cols):
            cx = 70 + (i % 4) * 66
            cy = 300 + (i // 4) * 80
            k = clamp(on * 3 - 1.5 - i * 0.05)
            r = 22 * k
            if r > 1:
                d.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], radius=int(r * 0.45), fill=c + (a,))
        d.rounded_rectangle([50, ph - 80, pw - 30, ph - 30], radius=24, fill=(255, 255, 255, int(70 * on)))
        d.rounded_rectangle([sx0 + 2, sy0 + 2, sx1 - 2, sy1 - 2], radius=38, outline=(255, 255, 255, int(40 * on)), width=2)
    d.ellipse([(pw + 20) / 2 - 9, 36, (pw + 20) / 2 + 9, 54], fill=(8, 8, 10))
    return im


PHONE_OFF = phone_img(0)


def s_reveal(t):
    lt = t - T_REVEAL
    yy, xx = np.mgrid[0:H, 0:W]
    if not hasattr(s_reveal, 'bg'):
        g = np.exp(-(((xx - W / 2) / 380) ** 2 + ((yy - 640) / 420) ** 2))
        s_reveal.bg = np.dstack([14 + 60 * g, 16 + 120 * g, 22 + 80 * g])
    beat = 60 / 128
    pulse = math.exp(-((lt % beat) / beat) * 5) if lt > 0.9 else 0
    bg = np.clip(s_reveal.bg * (1 + 0.35 * pulse), 0, 255).astype(np.uint8)
    img = Image.fromarray(bg)
    d = ImageDraw.Draw(img, 'RGBA')
    # stół
    d.rectangle([0, 1030, W, H], fill=(235, 235, 238))
    d.rectangle([0, 1030, W, 1040], fill=(200, 200, 205))
    # pudełko
    bx0, bx1, by = 175, 545, 1050
    d.rectangle([bx0, by - 150, bx1, by], fill=(245, 245, 245), outline=(180, 180, 185), width=3)
    lid_up = eout(lt / 0.7) * 420
    lid_a = clamp(1 - (lt - 0.5) / 0.5)
    # telefon wyjeżdża z pudełka
    rise = eout((lt - 0.35) / 1.0)
    on = clamp((lt - 1.2) / 0.6)
    ph = phone_img(on) if on > 0 else PHONE_OFF
    ang = lerp(-12, 0, eout((lt - 0.4) / 1.2)) + (math.sin(lt * 2.2) * 1.5 if lt > 1.6 else 0)
    ph = ph.rotate(ang, resample=Image.BICUBIC, expand=True)
    cx, cy = W / 2, lerp(1260, 640, rise) - pulse * 6
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([cx - 230, cy - 380, cx + 230, cy + 380], fill=(120, 255, 170, int(110 * on)))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img = Image.alpha_composite(img.convert('RGBA'), glow)
    # przód pudełka zasłania telefon, dopóki nie wyjedzie
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    lay.alpha_composite(ph, (int(cx - ph.width / 2), int(cy - ph.height / 2)))
    la = np.asarray(lay).copy()
    la[by - 150:, :, 3] = 0
    img = Image.alpha_composite(img, Image.fromarray(la, 'RGBA'))
    d = ImageDraw.Draw(img, 'RGBA')
    if True:
        d.rectangle([bx0, by - 150, bx1, by], fill=(245, 245, 245, 255), outline=(180, 180, 185), width=3)
        d.text((W / 2, by - 75), 'NOWY TELEFON', font=F('DejaVuSans-Bold.ttf', 34), fill=(60, 60, 65, 255), anchor='mm')
    if lid_a > 0:
        d.rectangle([bx0 - 8, by - 170 - lid_up, bx1 + 8, by - 140 - lid_up], fill=(250, 250, 250, int(255 * lid_a)), outline=(180, 180, 185, int(255 * lid_a)), width=3)
    # podpis
    k = eout((lt - 1.4) / 0.3)
    if k > 0:
        txt1, txt2 = 'każdy wybrałby', 'to samo'
        f = F('DejaVuSans-Bold.ttf', int(60 * (1 + 0.2 * (1 - k))))
        for j, tx in enumerate((txt1, txt2)):
            y = 120 + j * 74
            for ox, oy in ((-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)):
                d.text((W / 2 + ox, y + oy), tx, font=f, fill=(0, 0, 0, int(255 * k)), anchor='mm')
            d.text((W / 2, y), tx, font=f, fill=(255, 255, 255, int(255 * k)) if j == 0 else (130, 255, 170, int(255 * k)), anchor='mm')
    return img.convert('RGB')


def glitch(arr, amt, seed):
    r = np.random.default_rng(seed)
    out = arr.copy()
    for _ in range(int(6 + 10 * amt)):
        y0 = r.integers(0, H - 20)
        h = r.integers(6, 60)
        sh = int(r.integers(-80, 80) * amt)
        out[y0:y0 + h] = np.roll(out[y0:y0 + h], sh, axis=1)
    out[..., 0] = np.roll(out[..., 0], int(8 * amt), axis=1)
    out[..., 2] = np.roll(out[..., 2], -int(8 * amt), axis=1)
    return out


# ------------------------------------------------------------ dźwięk
def audio(path):
    sr = 44100
    n = int(TOTAL * sr)
    L = np.zeros(n)
    rng = np.random.default_rng(2)

    def add(t0, sig, g=1.0):
        i = int(t0 * sr)
        j = min(n, i + len(sig))
        if i < n:
            L[i:j] += sig[:j - i] * g

    def scribble(dur, g):
        m = int(dur * sr)
        nz = rng.normal(0, 1, m)
        nz = np.diff(np.concatenate([[0], nz]))  # górnoprzepustowy szum
        mod = 0.5 + 0.5 * np.abs(np.sin(np.arange(m) / sr * 2 * np.pi * 9))
        env = np.clip(np.arange(m) / (0.02 * sr), 0, 1) * np.clip((m - np.arange(m)) / (0.03 * sr), 0, 1)
        return nz * mod * env * g

    add(0.0, scribble(0.25, 0.08))
    add(0.45, scribble(0.25, 0.08))
    add(0.9, scribble(0.4, 0.12))
    for i in range(4):
        add(1.25 + i * 0.12, scribble(0.14, 0.12))
    add(2.75, scribble(0.45, 0.16))
    tt = np.arange(int(0.08 * sr)) / sr
    add(3.2, np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 60), 0.25)  # "tik"
    # glitch / whoosh
    m = int(0.45 * sr)
    nz = np.cumsum(rng.normal(0, 1, m)); nz -= np.convolve(nz, np.ones(150) / 150, 'same')
    add(T_GLITCH - 0.05, nz / (np.abs(nz).max() + 1e-9) * np.sin(np.linspace(0, np.pi, m)) ** 2, 0.5)
    tt = np.arange(int(0.4 * sr)) / sr
    add(T_GLITCH, np.sign(np.sin(2 * np.pi * (300 - 500 * tt) * tt)) * np.exp(-tt * 9), 0.08)
    # bit od odsłony
    bpm = 128
    beat = 60 / bpm
    notes = [55.0, 55.0, 65.41, 49.0]
    t0 = T_REVEAL
    k = 0
    while t0 < TOTAL - 0.2:
        ts = np.arange(int(0.4 * sr)) / sr
        ph = 2 * np.pi * np.cumsum(42 + 110 * np.exp(-ts * 28)) / sr
        add(t0, np.sin(ph) * np.exp(-ts * 6), 0.6)  # 808
        f = notes[(k // 4) % 4]
        sig = sum(np.sin(2 * np.pi * f * h * ts) / h for h in (1, 2, 3))
        add(t0, sig * np.exp(-ts * 3), 0.18)
        for hh in (0.5, 0.75):
            hm = int(0.04 * sr)
            z = np.diff(np.concatenate([[0], rng.normal(0, 1, hm)]))
            add(t0 + beat * hh, z * np.exp(-np.arange(hm) / sr * 80), 0.06)
        if k % 2 == 1:
            sm = int(0.2 * sr)
            z = rng.normal(0, 1, sm)
            add(t0, z * np.exp(-np.arange(sm) / sr * 18), 0.18)  # klaps
        k += 1
        t0 += beat
    tt = np.arange(n) / sr
    L *= np.clip((TOTAL - tt) / 0.5, 0, 1)
    L = L / (np.abs(L).max() + 1e-9) * 0.9
    st = np.stack([L, L], 1)
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((st * 32767).astype(np.int16).tobytes())


def main():
    wav = OUT + '.wav'
    audio(wav)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav,
                           '-vf', 'scale=1080:1920:flags=lanczos', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
                           '-af', 'loudnorm=I=-14:TP=-1.5', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for fi in range(int(TOTAL * FPS)):
        t = fi / FPS
        img = s_check(t) if t < T_REVEAL else s_reveal(t)
        arr = np.asarray(img)
        if T_GLITCH <= t < T_REVEAL + 0.2:
            amt = 1 - abs((t - (T_GLITCH + 0.3)) / 0.3)
            arr = glitch(arr, clamp(amt, 0.2, 1), fi)
        ff.stdin.write(np.ascontiguousarray(arr).tobytes())
    ff.stdin.close(); ff.wait()
    print('OK', OUT)


main()
