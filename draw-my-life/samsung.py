"""Draw My Life: SAMSUNG. Użycie: python3 samsung.py OUT.mp4 samsung_voice.mp3 samsung_words.json"""
from dml_core import *

SB = (20, 45, 160)
FISH = (150, 160, 175)
BIG = F('DejaVuSans-Bold.ttf', 70)


def fish(dr, cx, cy, s, t0):
    body = circle(cx, cy, 90 * s, 30, 330, 24, ry=45 * s)
    tail = [body[-1], (cx + 120 * s, cy - 40 * s), (cx + 120 * s, cy + 40 * s), body[0]]
    dr.fill(body + tail[1:3], t0 + 0.4, FISH, 0.2)
    dr.line(body + tail[1:], t0, 0.5, 6)
    dr.fill(circle(cx - 55 * s, cy - 10 * s, 7 * s, n=10), t0 + 0.5, INK, 0.1)
    for i in range(3):
        dr.line([(cx - 10 * s + i * 25 * s, cy - 25 * s), (cx + 5 * s + i * 25 * s, cy), (cx - 10 * s + i * 25 * s, cy + 25 * s)],
                t0 + 0.55 + i * 0.05, 0.08, 3)


def star(cx, cy, r):
    pts = []
    for i in range(11):
        a = math.radians(-90 + i * 36)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def galaxy(dr, x0, y0, w, h, t0, col=SB):
    dr.line(rect(x0, y0, x0 + w, y0 + h), t0, 0.45, 6)
    scr = [(x0 + 10, y0 + 20), (x0 + w - 10, y0 + 20), (x0 + w - 10, y0 + h - 30), (x0 + 10, y0 + h - 30)]
    dr.fill(scr, t0 + 0.45, col, 0.2)
    dr.line(rect(x0 + w / 2 - 20, y0 + h - 20, x0 + w / 2 + 20, y0 + h - 10), t0 + 0.5, 0.1, 3)


def scene_hook():
    dr = Drawing()
    dr.text((W / 2, 220), 'SAMSUNG', F('DejaVuSans-Bold.ttf', 60), 0.0, SB, 0.3)
    dr.text((W / 2, 290), 'zaczynał od…', F('DejaVuSans-Bold.ttf', 52), 0.3, INK, 0.3)
    ts = wt('suszonych')
    fish(dr, W / 2 - 20, 470, 1.5, ts - 0.5)
    dr.line([(W / 2 - 200, 360), (W / 2 + 200, 360)], ts - 0.6, 0.25, 4, (130, 100, 60))  # sznurek do suszenia
    dr.text((W / 2, 720), 'SUSZONYCH', F('DejaVuSans-Bold.ttf', 84), ts + 0.1, SB, 0.4)
    dr.text((W / 2, 820), 'RYB?!', F('DejaVuSans-Bold.ttf', 100), wt('ryb'), RED, 0.3)
    return dr


def scene_title():
    dr = Drawing()
    t = wt('Jestem') - 0.2
    dr.text((W / 2, 560), 'SAMSUNG', F('DejaVuSans-Bold.ttf', 96), t, SB, 0.7)
    dr.line([(140, 640), (580, 646)], t + 0.75, 0.3, 9, RED)
    dr.text((W / 2, 730), 'od ryb do Galaxy', F_TXT, wt('Narysuję'), INK, 0.5, hl=YEL)
    return dr


def scene_1938():
    dr = Drawing()
    dr.text((140, 210), '1938', F_YEAR, wt('Rok') - 0.1, INK, 0.4, hl=YEL)
    tl = wt('Lee')
    stick(dr, 170, 500, tl - 0.1, 1.25)
    dr.text((170, 630), 'Lee Byung-chul', F_SM, tl + 0.4, INK, 0.4)
    td = wt('Daegu') - 0.6
    dr.line(rect(420, 380, 640, 580), td, 0.4, 6)
    dr.line([(400, 385), (530, 310), (660, 385)], td + 0.4, 0.25, 6, RED)
    dr.line(rect(500, 490, 560, 580), td + 0.6, 0.12, 4)
    dr.text((530, 630), 'Daegu', F_TXT, wt('Daegu'), INK, 0.35)
    dr.text((W / 2, 790), 'Korea', F_LBL, wt('Korei'), INK, 0.4, hl=YEL)
    return dr


def scene_trade():
    dr = Drawing()
    dr.text((W / 2, 210), 'handel', F('DejaVuSans-Bold.ttf', 56), wt('Handluję') - 0.1, INK, 0.35, hl=YEL)
    fish(dr, 170, 420, 0.8, wt('rybami') - 0.3)
    dr.text((170, 520), 'ryby', F_TXT, wt('rybami'), INK, 0.3)
    tw_ = wt('warzywami') - 0.2
    carrot = [(470, 360), (520, 360), (495, 500)]
    dr.fill(carrot, tw_ + 0.3, (240, 140, 40), 0.15)
    dr.line(carrot + [carrot[0]], tw_, 0.3, 5)
    for dx in (-15, 0, 15):
        dr.line([(495, 360), (495 + dx, 320)], tw_ + 0.35, 0.08, 5, GREEN)
    dr.text((495, 520), 'warzywa', F_TXT, wt('warzywami') + 0.2, INK, 0.3)
    tm = wt('makaronem') - 0.3
    bowl = circle(W / 2, 680, 120, 0, 180, 24, ry=80) + [(W / 2 - 120, 680)]
    dr.fill(bowl, tm + 0.3, (230, 230, 225), 0.2)
    dr.line(bowl, tm, 0.35, 6)
    for i in range(5):
        dr.line([(W / 2 - 80 + i * 40, 680), (W / 2 - 60 + i * 40, 600), (W / 2 - 80 + i * 40, 560)], tm + 0.35 + i * 0.05, 0.12, 4,
                (215, 180, 90), wobble=False)
    dr.text((W / 2, 800), 'makaron', F_TXT, wt('makaronem') + 0.2, INK, 0.3)
    return dr


def scene_name():
    dr = Drawing()
    tt = wt('trzy', 1)
    for i, x in enumerate((180, 360, 540)):
        s = star(x, 440, 85)
        dr.fill(s, tt + 0.3 + i * 0.15, YEL, 0.15)
        dr.line(s + [s[0]], tt - 0.2 + i * 0.15, 0.3, 6)
    dr.text((W / 2, 650), 'Samsung =', F_LBL, wt('Moje'), INK, 0.4)
    dr.text((W / 2, 730), 'trzy gwiazdy', F('DejaVuSans-Bold.ttf', 60), wt('gwiazdy'), SB, 0.45, hl=YEL)
    return dr


def scene_1969():
    dr = Drawing()
    dr.text((140, 210), '1969', F_YEAR, wt('Tysiąc', 1) - 0.1, INK, 0.4, hl=YEL)
    dr.text((W / 2, 330), 'Samsung Electronics', F_LBL, wt('Electronics') - 0.3, SB, 0.55, hl=YEL)
    tt = wt('telewizory') - 0.2
    dr.line(rect(70, 450, 250, 580), tt, 0.35, 6)
    dr.line([(120, 620), (160, 580), (200, 620)], tt + 0.35, 0.12, 5)
    dr.text((160, 680), 'TV', F_TXT, tt + 0.4, INK, 0.25)
    tl = wt('lodówki') - 0.2
    dr.line(rect(300, 420, 420, 640), tl, 0.35, 6)
    dr.line([(300, 500), (420, 500)], tl + 0.3, 0.1, 5)
    dr.line([(400, 450), (400, 480)], tl + 0.4, 0.06, 5)
    dr.text((360, 680), 'lodówki', F_TXT, tl + 0.4, INK, 0.25)
    tp = wt('pralki') - 0.2
    dr.line(rect(480, 440, 640, 620), tp, 0.35, 6)
    dr.line(circle(560, 540, 50), tp + 0.3, 0.2, 5)
    dr.fill(circle(560, 540, 40, n=20), tp + 0.45, (170, 210, 240), 0.15)
    dr.text((560, 680), 'pralki', F_TXT, tp + 0.4, INK, 0.25)
    return dr


def scene_2010():
    dr = Drawing()
    dr.text((140, 210), '2010', F_YEAR, wt('Dwa', 0) - 0.1, INK, 0.4, hl=YEL)
    tg = wt('Pierwszy')
    galaxy(dr, 250, 320, 220, 420, tg - 0.1)
    dr.text((W / 2, 820), 'Galaxy S', F('DejaVuSans-Bold.ttf', 70), wt('Galaxy'), SB, 0.45, hl=YEL)
    return dr


def scene_2012():
    dr = Drawing()
    dr.text((140, 210), '2012', F_YEAR, wt('Dwa', 1) - 0.1, INK, 0.4, hl=YEL)
    tw_ = wt('Wyprzedzam')
    base = 700
    dr.line([(100, base), (620, base)], tw_ - 0.2, 0.3, 6)
    bars = ((200, 300, 'Nokia', (130, 130, 130), wt('Nokię')), (480, 440, 'Samsung', SB, wt('Nokię') + 0.4))
    for x, hgt, lbl, col, t in bars:
        b = [(x - 70, base), (x - 70, base - hgt), (x + 70, base - hgt), (x + 70, base)]
        dr.fill(b, t + 0.3, col, 0.2)
        dr.line(b, t, 0.35, 6)
        dr.text((x, base + 40), lbl, F_TXT, t + 0.2, INK, 0.3)
    dr.text((600, 230), '#1', F('DejaVuSans-Bold.ttf', 70), wt('największym'), RED, 0.3)
    dr.text((W / 2, 860), 'nr 1 w telefonach', F_LBL, wt('telefonów'), INK, 0.45, hl=YEL)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    tp = wt('pamięć') - 0.3
    chip = [(220, 380), (500, 380), (500, 560), (220, 560)]
    dr.fill(chip, tp + 0.35, (50, 55, 65), 0.2)
    dr.line(chip + [chip[0]], tp, 0.35, 6)
    for i in range(7):
        x = 240 + i * 40
        dr.line([(x, 380), (x, 340)], tp + 0.4 + i * 0.03, 0.06, 5, (200, 170, 60))
        dr.line([(x, 560), (x, 600)], tp + 0.45 + i * 0.03, 0.06, 5, (200, 170, 60))
    dr.text((360, 470), 'MEMORY', F_TXT, tp + 0.6, (230, 230, 230), 0.3)
    tk = wt('komputera') - 0.3
    dr.line(rect(170, 680, 550, 900), tk, 0.4, 6)
    dr.line([(120, 900), (600, 900), (640, 960), (80, 960), (120, 900)], tk + 0.4, 0.25, 6)
    dr.text((W / 2, 1010), 'w twoim komputerze', F_TXT, tk + 0.6, INK, 0.4, hl=YEL)
    return dr


def scene_end():
    dr = Drawing()
    tz = wt('Zaczynałem', 1)
    fish(dr, 170, 450, 0.85, tz - 0.1)
    dr.line([(290, 450), (400, 450)], wt('ryb', 2) + 0.2, 0.25, 7, GREEN)
    dr.line([(378, 432), (402, 450), (378, 468)], wt('ryb', 2) + 0.45, 0.08, 7, GREEN)
    ts = wt('Skończyłem')
    pocket = [(450, 330), (660, 330), (650, 530), (555, 570), (460, 530), (450, 330)]
    galaxy(dr, 500, 250, 110, 160, ts - 0.2)
    dr.fill(pocket, ts + 0.3, (95, 130, 190), 0.25)
    dr.line(pocket, ts + 0.2, 0.4, 6)
    dr.text((W / 2, 700), 'w twojej kieszeni', F('DejaVuSans-Bold.ttf', 50), wt('twojej'), INK, 0.6, hl=YEL)
    dr.line([(150, 760), (570, 765)], wt('kieszeni') + 0.4, 0.3, 8, RED)
    return dr


SCENES = [(0.0, scene_hook(), False)]
for fn, w_, n in ((scene_title, 'Jestem', 0), (scene_1938, 'Rok', 0), (scene_trade, 'Handluję', 0), (scene_name, 'Moje', 0),
                  (scene_1969, 'Tysiąc', 1), (scene_2010, 'Dwa', 0), (scene_2012, 'Dwa', 1), (scene_today, 'Dziś', 0),
                  (scene_end, 'Zaczynałem', 1)):
    SCENES.append((wt(w_, n) - 0.35, fn(), fn is not scene_title))
run('SAMSUNG', SCENES)
