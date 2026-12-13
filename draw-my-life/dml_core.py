"""Silnik "Draw My Life": pionowy Short w stylu rysowania flamastrem, renderowany lokalnie.
Użycie w pliku filmu: from dml_core import *; ...; run('NAZWA', SCENES)"""
import json, math, random, subprocess, sys, wave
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
F_SUB = F('DejaVuSans-Bold.ttf', 36)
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
        self.items.append(('line', p, t0, dur, w, col))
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

    def render(self, img, t):
        d = ImageDraw.Draw(img, 'RGBA')
        for kind, p, t0, dur, w, col in self.items:
            if t < t0:
                continue
            k = clamp((t - t0) / dur)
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
    for s, e, c in CH:
        if s <= t < e:
            d = ImageDraw.Draw(img, 'RGBA')
            words = [w[0] for w in c]
            tw = F_SUB.getlength(' '.join(words))
            x = (W - tw) / 2
            y = 1110
            for w, ws, we in c:
                wl = F_SUB.getlength(w)
                if ws - 0.05 <= t < we + 0.1:
                    d.rounded_rectangle([x - 6, y - 24, x + wl + 6, y + 26], radius=8, fill=YEL + (235,))
                d.text((x, y), w, font=F_SUB, fill=INK, anchor='lm')
                x += wl + F_SUB.getlength(' ')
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
        dr.render(img, t)
        p = dr.pen_at(t)
        if p is None:  # pisak spoczywa obok
            p = (W - 120 + 6 * math.sin(t * 2), 560 + 8 * math.sin(t * 1.3))
        # przejście: nowa kartka wjeżdża z prawej
        if idx > 0 and t - st < 0.3:
            prev_st, prev_dr, prev_h = SCENES[idx - 1]
            old = Image.fromarray(PAPER.copy())
            if prev_h:
                header(old, 1.0)
            prev_dr.render(old, t)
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
        fade = clamp(t / 0.15) * clamp((TOTAL - t) / 0.5)
        if fade < 0.999:
            arr = (arr * fade).astype(np.uint8)
        ff.stdin.write(np.ascontiguousarray(arr).tobytes())
    ff.stdin.close(); ff.wait()
    ms = int(D * 1000)
    fc = (f"[2:a]aresample=44100,aformat=channel_layouts=stereo,adelay={ms}|{ms},apad[v];[v]asplit[vk][vm];"
          "[1:a]volume=0.5[m];[m][vk]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[duck];"
          "[duck][vm]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[out]")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', vid, '-i', mus, '-i', VOICE, '-filter_complex', fc, '-map', '0:v', '-map', '[out]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], check=True)
    import os
    os.remove(mus); os.remove(vid)
    print('OK', OUT, TOTAL)
