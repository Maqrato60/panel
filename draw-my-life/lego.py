"""Draw My Life: LEGO. Użycie: python3 lego.py OUT.mp4 lego_voice.mp3 lego_words.json"""
from dml_core import *

LR = (215, 25, 25)
WOOD = (205, 160, 100)


def duck(dr, cx, cy, s, t0):
    body = circle(cx, cy, 110 * s, n=30, ry=60 * s)
    dr.fill(body, t0 + 0.4, WOOD, 0.2)
    dr.line(body, t0, 0.4, 6)
    head = circle(cx + 85 * s, cy - 75 * s, 42 * s)
    dr.fill(head, t0 + 0.5, WOOD, 0.15)
    dr.line(head, t0 + 0.35, 0.25, 6)
    beak = [(cx + 122 * s, cy - 82 * s), (cx + 170 * s, cy - 70 * s), (cx + 122 * s, cy - 58 * s)]
    dr.fill(beak, t0 + 0.6, (240, 170, 40), 0.1)
    dr.line(beak + [beak[0]], t0 + 0.55, 0.12, 5)
    dr.fill(circle(cx + 95 * s, cy - 85 * s, 6 * s, n=8), t0 + 0.65, INK, 0.05)
    for wx in (cx - 60 * s, cx + 60 * s):
        dr.fill(circle(wx, cy + 70 * s, 26 * s, n=14), t0 + 0.7, LR, 0.1)
        dr.line(circle(wx, cy + 70 * s, 26 * s), t0 + 0.65, 0.15, 5)


def scene_hook():
    dr = Drawing()
    hook_text(dr, [('LEGO było…', 76, None)])
    brick(dr, 90, 430, 200, 0.3)
    dr.line([(70, 370), (310, 560)], wt('klockiem') + 0.3, 0.2, 9, RED)
    duck(dr, 500, 480, 1.0, wt('drewnianą') - 0.4)
    dr.text((W / 2, 720), 'DREWNIANĄ', F('DejaVuSans-Bold.ttf', 90), wt('drewnianą'), (150, 100, 50), 0.4)
    dr.text((W / 2, 820), 'KACZKĄ?!', F('DejaVuSans-Bold.ttf', 100), wt('kaczką'), LR, 0.35)
    return dr


def scene_1932():
    dr = Drawing()
    year(dr, '1932', wt('Rok'))
    ts = wt('Stolarz')
    stick(dr, 150, 520, ts - 0.1, 1.2)
    dr.line([(185, 470), (260, 430)], ts + 0.6, 0.12, 6, (120, 120, 120))  # piła
    for i in range(5):
        dr.line([(195 + i * 13, 470 - i * 7), (200 + i * 13, 480 - i * 7)], ts + 0.7 + i * 0.02, 0.04, 3)
    dr.text((150, 640), 'Ole Kirk Christiansen', F_SM, wt('Christiansen') - 0.3, INK, 0.5)
    dr.text((W / 2, 220 + 520), 'Dania', F_LBL, wt('Danii'), INK, 0.35, hl=YEL)
    tz = wt('drewniane') - 0.2
    duck(dr, 480, 430, 0.7, tz)
    car(dr, 380, 620, 230, tz + 0.6, WOOD, sport=False)
    dr.text((W / 2, 860), 'drewniane zabawki', F_LBL, wt('zabawki'), INK, 0.45, hl=YEL)
    return dr


def scene_name():
    dr = Drawing()
    tm = wt('Moje')
    dr.text((W / 2, 360), 'LEG GODT', F('DejaVuSans-Bold.ttf', 96), tm, LR, 0.5)
    dr.text((W / 2, 450), '(po duńsku)', F_TXT, wt('duńskiego'), INK, 0.35)
    dr.line([(W / 2, 500), (W / 2, 600)], wt('baw') - 0.2, 0.2, 7, GREEN)
    dr.line([(W / 2 - 20, 578), (W / 2, 602), (W / 2 + 20, 578)], wt('baw'), 0.08, 7, GREEN)
    dr.text((W / 2, 690), '„baw się dobrze”', F('DejaVuSans-Bold.ttf', 60), wt('baw'), INK, 0.5, hl=YEL)
    return dr


def scene_1958():
    dr = Drawing()
    year(dr, '1958', wt('Tysiąc', 1))
    tk = wt('klocek') - 0.3
    brick(dr, 200, 520, 320, tk)
    dr.text((W / 2, 705), 'patent', F_LBL, wt('patent'), INK, 0.35, hl=YEL)
    tp = wt('pasuje') - 0.2
    brick(dr, 160, 860, 200, tp, (40, 100, 200))
    brick(dr, 260, 790, 200, tp + 0.35, (250, 200, 30))
    dr.text((560, 830), 'pasuje!', F_LBL, wt('każdego'), GREEN, 0.35)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    td = wt('Dziś') + 0.2
    cols = [LR, (40, 100, 200), (250, 200, 30), (60, 160, 80), (255, 255, 255)]
    r = random.Random(7)
    for i in range(14):
        x = 80 + (i % 5) * 115 + r.uniform(-15, 15)
        y = 640 - (i // 5) * 95 + r.uniform(-10, 10)
        brick(dr, x, y, 105, td + i * 0.08, cols[i % 5], studs=3)
    dr.text((W / 2, 820), 'miliardy klocków', F('DejaVuSans-Bold.ttf', 64), wt('miliardy'), LR, 0.5, hl=YEL)
    dr.text((W / 2, 900), 'rocznie', F_LBL, wt('rocznie'), INK, 0.3)
    return dr


build('LEGO', scene_hook, lambda: title_scene('LEGO', 'od kaczki do klocka', LR, size=130, under=(250, 200, 30)),
      [(scene_1932, 'Rok', 0), (scene_name, 'Moje', 0), (scene_1958, 'Tysiąc', 1), (scene_today, 'Dziś', 0)])
