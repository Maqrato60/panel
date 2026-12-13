"""Draw My Life: INSTAGRAM. Użycie: python3 instagram.py OUT.mp4 instagram_voice.mp3 instagram_words.json"""
from dml_core import *

IG = (195, 45, 140)
ORANGE = (245, 140, 40)
PINK = (240, 90, 120)


def heart(cx, cy, s):
    pts = []
    for i in range(41):
        a = i / 40 * 2 * math.pi
        x = 16 * math.sin(a) ** 3
        y = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
        pts.append((cx + x * s, cy + y * s))
    return pts


def cam(dr, cx, cy, s, t0, col=IG):
    box = [(cx - 80 * s, cy - 80 * s), (cx + 80 * s, cy - 80 * s), (cx + 80 * s, cy + 80 * s), (cx - 80 * s, cy + 80 * s)]
    dr.line(box + [box[0]], t0, 0.4, 7, col)
    dr.line(circle(cx, cy, 38 * s), t0 + 0.4, 0.25, 7, col)
    dr.fill(circle(cx + 52 * s, cy - 52 * s, 8 * s, n=10), t0 + 0.6, col, 0.1)


def pin(dr, cx, cy, s, t0):
    pts = circle(cx, cy, 45 * s, 150, 390, 20) + [(cx, cy + 90 * s), circle(cx, cy, 45 * s, 150, 150, 1)[0]]
    dr.fill(pts, t0 + 0.35, RED, 0.2)
    dr.line(pts, t0, 0.4, 6)
    dr.fill(circle(cx, cy, 15 * s, n=12), t0 + 0.5, (255, 255, 255), 0.1)


def mug(dr, x, y, t0):
    body = [(x, y), (x + 110, y), (x + 110, y + 160), (x, y + 160)]
    dr.fill(body, t0 + 0.35, (245, 190, 50), 0.2)
    dr.line(body + [body[0]], t0, 0.35, 6)
    dr.line(circle(x + 110, y + 80, 40, -90, 90, 12), t0 + 0.35, 0.2, 6)
    foam = circle(x + 55, y, 60, 180, 360, 16, ry=30)
    dr.fill(foam, t0 + 0.5, (255, 255, 255), 0.15)
    dr.line(foam, t0 + 0.45, 0.2, 5)


def scene_hook():
    dr = Drawing()
    dr.text((W / 2, 220), 'Instagram miał być', F('DejaVuSans-Bold.ttf', 56), 0.0, INK, 0.35)
    dr.text((W / 2, 290), 'apką do…', F('DejaVuSans-Bold.ttf', 56), 0.3, INK, 0.3)
    pin(dr, 220, 470, 1.4, wt('meldowania') - 0.3)
    mug(dr, 420, 400, wt('barach') - 0.4)
    dr.text((W / 2, 720), 'MELDOWANIA SIĘ', F('DejaVuSans-Bold.ttf', 60), wt('meldowania'), IG, 0.45)
    dr.text((W / 2, 810), 'W BARACH?!', F('DejaVuSans-Bold.ttf', 84), wt('barach'), RED, 0.35)
    return dr


def scene_title():
    dr = Drawing()
    t = wt('Jestem') - 0.2
    dr.text((W / 2, 560), 'INSTAGRAM', F('DejaVuSans-Bold.ttf', 88), t, IG, 0.7)
    dr.line([(120, 640), (600, 646)], t + 0.75, 0.3, 9, ORANGE)
    dr.text((W / 2, 730), 'od Burbn do 2 mld ludzi', F_TXT, wt('Narysuję'), INK, 0.5, hl=YEL)
    return dr


def scene_2010():
    dr = Drawing()
    dr.text((140, 210), '2010', F_YEAR, wt('Rok') - 0.1, INK, 0.4, hl=YEL)
    stick(dr, 120, 500, wt('Kevin') - 0.1, 1.0)
    dr.text((120, 600), 'Kevin', F_SM, wt('Systrom'), INK, 0.3)
    stick(dr, 260, 500, wt('Mike') - 0.1, 1.0)
    dr.text((260, 600), 'Mike', F_SM, wt('Krieger'), INK, 0.3)
    tb = wt('apkę') - 0.2
    phone(dr, 400, 300, 220, 400, tb, 0.6)
    dr.text((510, 420), 'Burbn', F('DejaVuSans-Bold.ttf', 44), wt('Burbn'), IG, 0.4)
    tz = wt('Za')
    r = random.Random(5)
    for i in range(9):  # za dużo funkcji
        x, y = 430 + (i % 3) * 55, 480 + (i // 3) * 55
        dr.line(rect(x, y, x + 40, y + 40), tz + i * 0.06, 0.1, 4, [RED, ORANGE, IG, GREEN, (60, 120, 200)][i % 5])
    dr.text((W / 2, 800), 'za dużo funkcji', F_LBL, wt('funkcji') - 0.3, INK, 0.45, hl=YEL)
    dr.text((W / 2, 870), 'mało ludzi', F_LBL, wt('mało'), RED, 0.35)
    return dr


def scene_cut():
    dr = Drawing()
    dr.text((W / 2, 210), 'wyrzucają prawie wszystko', F('DejaVuSans-Bold.ttf', 40), wt('Wyrzucają') - 0.1, INK, 0.5, hl=YEL)
    tw_ = wt('Wyrzucają')
    can = [(150, 330), (310, 330), (290, 540), (170, 540)]
    dr.line(can + [can[0]], tw_ + 0.2, 0.4, 6)
    dr.line([(130, 320), (330, 320)], tw_ + 0.55, 0.12, 7)
    for i in range(3):
        dr.line([(200 + i * 30, 360), (200 + i * 30, 510)], tw_ + 0.6 + i * 0.05, 0.08, 4)
    for i, col in enumerate((RED, GREEN, (60, 120, 200))):
        x, y = 360 + i * 60, 250 + i * 30
        dr.line(rect(x, y, x + 40, y + 40), tw_ + 0.7 + i * 0.1, 0.1, 4, col)
        dr.line([(x, y + 40), (320, 340)], tw_ + 0.8 + i * 0.1, 0.12, 3, (160, 160, 160))
    tz = wt('Zostają')
    cam(dr, 150, 730, 0.9, wt('zdjęcia') - 0.3)
    dr.text((150, 850), 'zdjęcia', F_TXT, wt('zdjęcia'), INK, 0.3)
    tf = wt('filtry') - 0.2
    for i, col in enumerate(((250, 200, 120), (150, 200, 230), (200, 150, 200))):
        b = [(300 + i * 40, 660), (360 + i * 40, 660), (360 + i * 40, 800), (300 + i * 40, 800)]
        dr.fill(b, tf + 0.1 + i * 0.1, col, 0.12)
        dr.line(b + [b[0]], tf + i * 0.1, 0.15, 4)
    dr.text((360, 850), 'filtry', F_TXT, wt('filtry'), INK, 0.3)
    th = wt('serduszka') - 0.2
    h = heart(570, 730, 4.5)
    dr.fill(h, th + 0.3, PINK, 0.2)
    dr.line(h, th, 0.35, 6)
    dr.text((570, 850), 'serduszka', F_TXT, wt('serduszka'), INK, 0.3)
    dr.text((W / 2, 960), 'zostaje tylko to', F_TXT, tz, INK, 0.4, hl=YEL)
    return dr


def scene_launch():
    dr = Drawing()
    ts = wt('Szósty')
    cal = [(200, 300), (520, 300), (520, 580), (200, 580)]
    dr.line(cal + [cal[0]], ts - 0.1, 0.4, 6)
    dr.fill([(203, 303), (517, 303), (517, 370), (203, 370)], ts + 0.3, RED, 0.15)
    dr.text((360, 338), 'październik', F_TXT, ts + 0.4, (255, 255, 255), 0.3)
    dr.text((360, 480), '6', F('DejaVuSans-Bold.ttf', 140), ts + 0.3, INK, 0.3)
    dr.text((W / 2, 650), 'START!', F('DejaVuSans-Bold.ttf', 60), wt('start'), IG, 0.35)
    dr.text((W / 2, 760), 'pierwszego dnia:', F_TXT, wt('Pierwszego'), INK, 0.4)
    dr.text((W / 2, 860), '25 000 ludzi', F('DejaVuSans-Bold.ttf', 70), wt('dwadzieścia'), INK, 0.5, hl=YEL)
    return dr


def scene_2012():
    dr = Drawing()
    dr.text((140, 210), '2012', F_YEAR, wt('Dwa', 2) - 0.1, INK, 0.4, hl=YEL)
    tf = wt('Facebook')
    dr.text((W / 2, 330), 'Facebook kupuje', F('DejaVuSans-Bold.ttf', 50), tf - 0.1, (40, 80, 180), 0.5)
    money_bag(dr, W / 2, 500, wt('miliard') - 0.4)
    dr.text((W / 2, 640), '1 mld $', F('DejaVuSans-Bold.ttf', 70), wt('miliard') + 0.2, INK, 0.4, hl=YEL)
    tt = wt('trzynastu') - 0.2
    for i in range(13):
        x = 60 + i * 50
        stick(dr, x, 820, tt + i * 0.04, 0.45)
    dr.text((W / 2, 930), 'tylko 13 pracowników', F_TXT, wt('pracowników'), INK, 0.45, hl=YEL)
    return dr


def scene_later():
    dr = Drawing()
    dr.text((W / 2, 210), 'potem…', F('DejaVuSans-Bold.ttf', 56), wt('Potem') - 0.1, INK, 0.35)
    ts = wt('Stories') - 0.2
    dr.line(circle(190, 480, 110), ts, 0.4, 10, ORANGE)
    dr.line(circle(190, 480, 110, 0, 180, 20), ts + 0.4, 0.2, 10, IG)
    stick(dr, 190, 530, ts + 0.3, 0.8)
    dr.text((190, 660), 'Stories', F_LBL, wt('Stories'), INK, 0.35)
    tr = wt('Reelsy') - 0.2
    phone(dr, 450, 340, 150, 270, tr, 0.5)
    dr.fill([(505, 440), (565, 475), (505, 510)], tr + 0.5, IG, 0.15)
    dr.text((525, 660), 'Reelsy', F_LBL, wt('Reelsy'), INK, 0.35)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    td = wt('Dziś') + 0.3
    for r_ in range(3):
        for c in range(8):
            stick(dr, 90 + c * 77 + (r_ % 2) * 30, 420 + r_ * 130, td + (r_ * 8 + c) * 0.04, 0.5)
    dr.text((W / 2, 860), '2 mld+ ludzi', F('DejaVuSans-Bold.ttf', 80), wt('miliardy'), IG, 0.5, hl=YEL)
    return dr


def scene_end():
    dr = Drawing()
    tw_ = wt('Wszystko', 1)
    dr.text((W / 2, 300), 'wszystko przez', F('DejaVuSans-Bold.ttf', 50), tw_, INK, 0.45)
    dr.text((W / 2, 380), 'odwagę', F('DejaVuSans-Bold.ttf', 84), wt('odważył'), IG, 0.4, hl=YEL)
    tr = wt('wyrzucić')
    can = [(280, 520), (440, 520), (420, 730), (300, 730)]
    dr.line(can + [can[0]], tr - 0.3, 0.4, 6)
    dr.line([(260, 510), (460, 510)], tr + 0.1, 0.12, 7)
    dr.text((W / 2, 830), 'żeby wyrzucić resztę', F_LBL, wt('resztę') - 0.4, INK, 0.6)
    dr.line([(140, 870), (580, 875)], wt('resztę') + 0.4, 0.3, 8, RED)
    return dr


SCENES = [(0.0, scene_hook(), False)]
for fn, w_, n in ((scene_title, 'Jestem', 0), (scene_2010, 'Rok', 0), (scene_cut, 'Wyrzucają', 0), (scene_launch, 'Szósty', 0),
                  (scene_2012, 'Dwa', 2), (scene_later, 'Potem', 0), (scene_today, 'Dziś', 0), (scene_end, 'Wszystko', 1)):
    SCENES.append((wt(w_, n) - 0.35, fn(), fn is not scene_title))
run('INSTAGRAM', SCENES)
