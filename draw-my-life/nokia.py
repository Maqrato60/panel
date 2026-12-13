"""Draw My Life: NOKIA. Użycie: python3 nokia.py OUT.mp4 nokia_voice.mp3 nokia_words.json"""
from dml_core import *

BLUE = (20, 70, 160)
BIG = F('DejaVuSans-Bold.ttf', 76)
MID = F('DejaVuSans-Bold.ttf', 50)


def boot(dr, x, y, s, t0, col=(40, 40, 40)):
    """Kalosz: cholewka + stopa."""
    pts = [(x, y), (x + 70 * s, y), (x + 70 * s, y + 150 * s), (x + 150 * s, y + 175 * s), (x + 150 * s, y + 215 * s),
           (x - 5 * s, y + 215 * s), (x, y)]
    dr.fill(pts, t0 + 0.35, col, 0.25)
    dr.line(pts, t0, 0.45, 6)
    dr.line([(x - 5 * s, y + 200 * s), (x + 150 * s, y + 200 * s)], t0 + 0.5, 0.15, 4, (200, 200, 200))


def n3310(dr, cx, cy, s, t0, snake_t=None):
    """Telefon w stylu kultowej Nokii: zaokrąglony, mały ekran, klawiatura."""
    w, h = 150 * s, 330 * s
    body = circle(cx, cy - h / 2 + 40 * s, w / 2, 180, 360, 16, ry=40 * s) + \
        [(cx + w / 2, cy + h / 2 - 40 * s)] + circle(cx, cy + h / 2 - 40 * s, w / 2, 0, 180, 16, ry=40 * s)[1:] + \
        [(cx - w / 2, cy - h / 2 + 40 * s)]
    dr.fill(body, t0 + 0.45, BLUE, 0.25)
    dr.line(body, t0, 0.5, 6)
    scr = rect(cx - 48 * s, cy - 115 * s, cx + 48 * s, cy - 35 * s)
    dr.fill([p for p in scr[:4]], t0 + 0.6, (170, 205, 120), 0.15)
    dr.line(scr, t0 + 0.55, 0.2, 4)
    for r_ in range(4):
        for c in range(3):
            bx, by = cx - 42 * s + c * 32 * s, cy + 5 * s + r_ * 30 * s
            dr.line(circle(bx + 10 * s, by + 8 * s, 9 * s, n=10, ry=7 * s), t0 + 0.8 + (r_ * 3 + c) * 0.03, 0.06, 3,
                    (230, 230, 230))
    if snake_t is not None:  # wąż na ekranie
        dr.line([(cx - 38 * s, cy - 50 * s), (cx + 10 * s, cy - 50 * s), (cx + 10 * s, cy - 90 * s), (cx + 35 * s, cy - 90 * s)],
                snake_t, 0.5, 5, INK, wobble=False)
        dr.fill(circle(cx - 25 * s, cy - 100 * s, 5 * s, n=8), snake_t + 0.5, INK, 0.1)


def scene_hook():
    dr = Drawing()
    dr.text((W / 2, 230), 'NOKIA robiła…', BIG, 0.0, INK, 0.35)
    # telefon przekreślony "zanim"
    phone(dr, 120, 340, 130, 240, 0.4, 0.5)
    dr.line([(100, 330), (270, 600)], wt('telefony') + 0.2, 0.2, 9, RED)
    tk = wt('kalosze')
    boot(dr, 420, 330, 1.25, tk - 0.6)
    dr.text((W / 2, 800), 'KALOSZE?!', F('DejaVuSans-Bold.ttf', 100), tk, RED, 0.35)
    dr.line([(150, 870), (570, 876)], tk + 0.4, 0.3, 9, INK)
    return dr


def scene_title():
    dr = Drawing()
    t = wt('Jestem') - 0.2
    dr.text((W / 2, 560), 'NOKIA', F_TITLE, t, BLUE, 0.7)
    dr.line([(170, 640), (550, 646)], t + 0.75, 0.3, 9, RED)
    dr.text((W / 2, 730), 'od papieru do sieci 5G', F_TXT, wt('Narysuję'), INK, 0.5, hl=YEL)
    return dr


def scene_1865():
    dr = Drawing()
    dr.text((140, 210), '1865', F_YEAR, wt('Rok') - 0.1, INK, 0.4, hl=YEL)
    tf = wt('Fredrik')
    stick(dr, 140, 520, tf - 0.1, 1.2)
    dr.text((140, 640), 'F. Idestam', F_TXT, tf + 0.5, INK, 0.35)
    tb = wt('fabrykę')
    dr.line([(300, 600), (300, 430), (420, 490), (420, 430), (540, 490), (540, 600), (300, 600)], tb - 0.3, 0.55, 6)
    dr.line(rect(560, 340, 600, 600), tb + 0.2, 0.3, 6)
    for i in range(3):
        dr.line(circle(590 + i * 25, 300 - i * 40, 22 + i * 8), tb + 0.5 + i * 0.12, 0.2, 4, (130, 130, 130))
    dr.text((440, 640), 'papier', F_TXT, wt('papieru'), INK, 0.35)
    tr = wt('rzeką')
    for k in range(3):
        y = 720 + k * 34
        dr.line([(80 + i * 40, y + (12 if i % 2 else -12)) for i in range(15)], tr - 0.2 + k * 0.12, 0.35, 5, BLUE, wobble=False)
    dr.text((W / 2, 900), 'Finlandia', F_LBL, wt('Finlandii'), INK, 0.4, hl=YEL)
    return dr


def scene_products():
    dr = Drawing()
    dr.text((W / 2, 210), 'potem…', MID, wt('Potem') - 0.1, INK, 0.35)
    tk = wt('kalosze', 1)
    boot(dr, 95, 370, 0.95, tk - 0.3)
    dr.text((165, 640), 'kalosze', F_TXT, tk + 0.2, INK, 0.3)
    to = wt('opony')
    dr.fill(circle(380, 480, 85, n=30), to - 0.1, (40, 40, 40), 0.2)
    dr.line(circle(380, 480, 85), to - 0.2, 0.3, 6)
    dr.fill(circle(380, 480, 35, n=20), to + 0.1, (200, 200, 200), 0.1)
    dr.text((380, 640), 'opony', F_TXT, to + 0.1, INK, 0.3)
    tc = wt('kable')
    coil = []
    for i in range(80):
        a = i / 80 * 6 * math.pi
        coil.append((590 + (10 + i * 0.8) * math.cos(a), 480 + (10 + i * 0.8) * math.sin(a)))
    dr.line(coil, tc - 0.3, 0.45, 5, (200, 110, 30), wobble=False)
    dr.text((590, 640), 'kable', F_TXT, tc + 0.1, INK, 0.3)
    return dr


def scene_90s():
    dr = Drawing()
    dr.text((170, 210), 'lata 90.', F_YEAR, wt('Lata') - 0.1, INK, 0.45, hl=YEL)
    ts = wt('stawiam')
    phone(dr, 260, 380, 200, 380, ts - 0.4, 0.7)
    dr.line([(420, 380), (420, 300)], ts + 0.3, 0.15, 8)
    dr.text((W / 2, 880), 'wszystko na telefony', F_LBL, wt('telefony', 1), INK, 0.5, hl=YEL)
    for i, x in enumerate((140, 580)):
        dr.text((x, 560), '!', F('DejaVuSans-Bold.ttf', 90), wt('komórkowe') + i * 0.1, RED, 0.15)
    return dr


def scene_2000():
    dr = Drawing()
    dr.text((140, 210), '2000', F_YEAR, wt('Dwa', 0) - 0.1, INK, 0.4, hl=YEL)
    tn = wt('Nokia', 1)
    n3310(dr, 200, 520, 1.0, tn - 0.2, snake_t=wt('węża') - 0.2)
    dr.text((200, 730), '3310', F_LBL, tn + 0.6, INK, 0.35)
    ti = wt('Niezniszczalna')
    # młotek odbijający się
    dr.line([(470, 300), (560, 390)], ti, 0.2, 10, (140, 90, 50))
    dr.fill([(520, 270), (590, 340), (610, 320), (540, 250)], ti + 0.15, (120, 120, 120), 0.15)
    dr.line([(520, 270), (590, 340), (610, 320), (540, 250), (520, 270)], ti + 0.1, 0.25, 5)
    dr.text((520, 450), 'niezniszczalna', F_TXT, ti + 0.3, INK, 0.4)
    tj = wt('numerem')
    dr.text((520, 620), '#1', F('DejaVuSans-Bold.ttf', 120), tj, RED, 0.35)
    dr.text((520, 720), 'na świecie', F_TXT, wt('świecie'), INK, 0.35, hl=YEL)
    return dr


def scene_2007():
    dr = Drawing()
    dr.text((140, 210), '2007', F_YEAR, wt('Dwa', 1) - 0.1, INK, 0.4, hl=YEL)
    ta = wt('Apple')
    phone(dr, 90, 330, 170, 320, ta - 0.1, 0.6)
    dr.text((175, 690), 'iPhone', F_TXT, ta + 0.5, INK, 0.3)
    ts = wt('spóźniam') - 0.6
    dr.line(circle(500, 480, 110), ts, 0.45, 7)
    dr.line([(500, 480), (500, 400)], ts + 0.45, 0.12, 7)
    dr.line([(500, 480), (560, 510)], ts + 0.55, 0.12, 7, RED)
    dr.text((500, 690), 'spóźniona', F_TXT, ts + 0.6, RED, 0.35)
    dr.text((W / 2, 860), 'ekran dotykowy wygrywa', F_TXT, ts + 0.9, INK, 0.5, hl=YEL)
    return dr


def scene_2013():
    dr = Drawing()
    dr.text((140, 210), '2013', F_YEAR, wt('Dwa', 2) - 0.1, INK, 0.4, hl=YEL)
    tp = wt('Sprzedaję')
    n3310(dr, 160, 500, 0.75, tp - 0.2)
    dr.line([(260, 500), (420, 500)], tp + 0.6, 0.3, 8, GREEN)
    dr.line([(395, 478), (422, 500), (395, 522)], tp + 0.9, 0.1, 8, GREEN)
    dr.text((560, 500), 'Microsoft', F('DejaVuSans-Bold.ttf', 44), wt('Microsoftowi') - 0.05, INK, 0.5)
    dr.text((W / 2, 780), 'dział telefonów', F_LBL, wt('telefonów'), INK, 0.4, hl=YEL)
    dr.text((W / 2, 850), 'sprzedany', F_LBL, wt('Microsoftowi') + 0.5, RED, 0.35)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    tt = wt('sprzęt')
    dr.line([(300, 800), (W / 2, 420), (420, 800)], tt - 0.3, 0.45, 7)
    dr.line([(318, 700), (402, 700)], tt + 0.15, 0.1, 5)
    dr.line([(338, 590), (382, 590)], tt + 0.2, 0.1, 5)
    for i, r in enumerate((50, 90, 130)):
        dr.line(circle(W / 2, 420, r, -150, -30, 16), tt + 0.35 + i * 0.15, 0.2, 5, BLUE)
    dr.text((W / 2, 900), 'sieci komórkowe', F_LBL, wt('sieci'), INK, 0.45, hl=YEL)
    return dr


def scene_end():
    dr = Drawing()
    tb = wt('Byłam')
    pocket = [(110, 330), (320, 330), (310, 530), (215, 570), (120, 530), (110, 330)]
    n3310(dr, 215, 330, 0.55, tb - 0.4)
    dr.fill(pocket, tb + 0.2, (95, 130, 190), 0.25)
    dr.line(pocket, tb + 0.1, 0.4, 6)
    dr.line([(360, 440), (450, 440)], wt('kieszeni') + 0.2, 0.25, 7, GREEN)
    dr.line([(428, 422), (452, 440), (428, 458)], wt('kieszeni') + 0.45, 0.08, 7, GREEN)
    tz = wt('Teraz')
    dr.line([(510, 560), (575, 330), (640, 560)], tz - 0.2, 0.35, 6)
    for i, r in enumerate((40, 75)):
        dr.line(circle(575, 330, r, -150, -30, 12), tz + 0.15 + i * 0.12, 0.15, 5, BLUE)
    dr.text((W / 2, 700), 'w każdym zasięgu', F('DejaVuSans-Bold.ttf', 50), wt('każdym'), INK, 0.6, hl=YEL)
    dr.line([(150, 760), (570, 765)], wt('zasięgu') + 0.4, 0.3, 8, RED)
    return dr


SCENES = [(0.0, scene_hook(), False)]
for fn, w_, n in ((scene_title, 'Jestem', 0), (scene_1865, 'Rok', 0), (scene_products, 'Potem', 0), (scene_90s, 'Lata', 0),
                  (scene_2000, 'Dwa', 0), (scene_2007, 'Dwa', 1), (scene_2013, 'Dwa', 2), (scene_today, 'Dziś', 0),
                  (scene_end, 'Byłam', 0)):
    SCENES.append((wt(w_, n) - 0.35, fn(), True))
SCENES[1] = (SCENES[1][0], SCENES[1][1], False)
run('NOKIA', SCENES)
