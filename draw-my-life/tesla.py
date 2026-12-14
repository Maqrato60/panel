"""Draw My Life: TESLA. Użycie: python3 tesla.py OUT.mp4 tesla_voice.mp3 tesla_words.json"""
from dml_core import *

TR = (205, 20, 30)
BLUEB = (40, 110, 220)


def battery(dr, x, y, t0, s=1.0):
    b = [(x, y), (x + 34 * s, y), (x + 34 * s, y + 90 * s), (x, y + 90 * s)]
    dr.fill(b, t0 + 0.15, (90, 180, 90), 0.1)
    dr.line(b + [b[0]], t0, 0.15, 4)
    dr.line([(x + 10 * s, y - 6 * s), (x + 24 * s, y - 6 * s)], t0 + 0.15, 0.05, 5)


def scene_hook():
    dr = Drawing()
    hook_text(dr, [('Elon Musk…', 76, None)])
    stick(dr, W / 2, 560, 0.3, 1.6)
    dr.text((W / 2, 760), 'NIE ZAŁOŻYŁ', F('DejaVuSans-Bold.ttf', 72), wt('nie'), TR, 0.4)
    dr.text((W / 2, 860), 'TESLI?!', F('DejaVuSans-Bold.ttf', 100), wt('Tesli'), INK, 0.35)
    return dr


def scene_2003():
    dr = Drawing()
    year(dr, '2003', wt('Rok'))
    stick(dr, 200, 520, wt('Martin') - 0.1, 1.2)
    dr.text((200, 640), 'Martin Eberhard', F_SM, wt('Eberhard'), INK, 0.4)
    stick(dr, 500, 520, wt('Marc') - 0.1, 1.2)
    dr.text((500, 640), 'Marc Tarpenning', F_SM, wt('Tarpenning'), INK, 0.4)
    dr.text((W / 2, 800), 'Kalifornia', F_LBL, wt('Kalifornii'), INK, 0.4, hl=YEL)
    return dr


def scene_2004():
    dr = Drawing()
    year(dr, '2004', wt('Rok', 1))
    tm = wt('Musk', 1)
    stick(dr, 180, 520, tm - 0.1, 1.2)
    dr.text((180, 640), 'Elon Musk', F_TXT, tm + 0.3, INK, 0.35)
    money_bag(dr, 480, 470, wt('pieniądze') - 0.3)
    dr.text((W / 2, 800), 'szef rady', F('DejaVuSans-Bold.ttf', 64), wt('szefem'), TR, 0.45, hl=YEL)
    return dr


def scene_2008():
    dr = Drawing()
    year(dr, '2008', wt('Dwa', 1))
    car(dr, 90, 560, 540, wt('Roadster') - 0.3, TR)
    dr.text((W / 2, 640), 'Roadster', F('DejaVuSans-Bold.ttf', 64), wt('Roadster'), INK, 0.4, hl=YEL)
    tb = wt('baterie') - 0.2
    for i in range(6):
        battery(dr, 110 + i * 50, 760, tb + i * 0.07)
    tl = wt('laptopów') - 0.3
    dr.line([(440, 860), (440, 760), (620, 760), (620, 860)], tl, 0.3, 5)
    dr.line([(410, 860), (650, 860), (630, 890), (430, 890), (410, 860)], tl + 0.3, 0.2, 5)
    dr.text((W / 2, 960), 'baterie jak z laptopów', F_TXT, wt('laptopów'), INK, 0.45)
    return dr


def scene_models():
    dr = Drawing()
    dr.text((W / 2, 220), 'potem…', F('DejaVuSans-Bold.ttf', 56), wt('Potem') - 0.1, INK, 0.35)
    car(dr, 140, 500, 440, wt('Model') - 0.3, (40, 40, 45), sport=False)
    dr.text((W / 2, 570), 'Model S', F_LBL, wt('Model') + 0.3, INK, 0.35)
    car(dr, 140, 830, 440, wt('Model', 1) - 0.3, BLUEB, sport=False)
    dr.text((W / 2, 900), 'Model 3', F_LBL, wt('Model', 1) + 0.3, INK, 0.35)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    tc = wt('najcenniejszą') - 0.3
    cup = [(260, 330), (460, 330), (440, 480), (380, 520), (340, 520), (280, 480), (260, 330)]
    dr.fill(cup, tc + 0.35, (245, 200, 60), 0.2)
    dr.line(cup, tc, 0.4, 6)
    dr.line(circle(255, 390, 45, 90, 270, 12), tc + 0.4, 0.15, 6)
    dr.line(circle(465, 390, 45, -90, 90, 12), tc + 0.45, 0.15, 6)
    dr.line(rect(320, 520, 400, 600), tc + 0.5, 0.15, 6)
    dr.text((W / 2, 440), '1', F('DejaVuSans-Bold.ttf', 80), tc + 0.6, INK, 0.2)
    dr.text((W / 2, 720), 'najcenniejsza', F('DejaVuSans-Bold.ttf', 64), wt('najcenniejszą'), TR, 0.5, hl=YEL)
    dr.text((W / 2, 800), 'firma samochodowa świata', F_TXT, wt('samochodową'), INK, 0.5)
    return dr


build('TESLA', scene_hook, lambda: title_scene('TESLA', 'kto naprawdę ją założył?', TR, size=120, under=INK),
      [(scene_2003, 'Rok', 0), (scene_2004, 'Rok', 1), (scene_2008, 'Dwa', 1), (scene_models, 'Potem', 0), (scene_today, 'Dziś', 0)])
