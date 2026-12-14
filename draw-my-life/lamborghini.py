"""Draw My Life: LAMBORGHINI. Użycie: python3 lamborghini.py OUT.mp4 lamborghini_voice.mp3 lamborghini_words.json"""
from dml_core import *

GOLD = (225, 175, 20)
FR = (205, 25, 30)
TG = (70, 140, 60)


def tractor(dr, x, y, s, t0):
    """(x, y) = lewy dolny róg; szerokość ok. 260*s."""
    body = [(x + 60 * s, y - 40 * s), (x + 260 * s, y - 40 * s), (x + 260 * s, y - 100 * s), (x + 60 * s, y - 100 * s)]
    dr.fill(body, t0 + 0.3, TG, 0.2)
    dr.line(body + [body[0]], t0, 0.3, 5)
    cab = rect(x + 40 * s, y - 200 * s, x + 140 * s, y - 100 * s)
    dr.line(cab, t0 + 0.3, 0.25, 5)
    dr.line([(x + 230 * s, y - 100 * s), (x + 230 * s, y - 150 * s)], t0 + 0.5, 0.08, 6)
    dr.fill(circle(x + 80 * s, y - 40 * s, 70 * s, n=20), t0 + 0.6, (50, 50, 50), 0.15)
    dr.line(circle(x + 80 * s, y - 40 * s, 70 * s), t0 + 0.55, 0.2, 5)
    dr.fill(circle(x + 230 * s, y - 20 * s, 38 * s, n=16), t0 + 0.7, (50, 50, 50), 0.15)
    dr.line(circle(x + 230 * s, y - 20 * s, 38 * s), t0 + 0.65, 0.15, 5)


def cross(dr, x0, y0, x1, y1, t):
    dr.line([(x0, y0), (x1, y1)], t, 0.2, 9, RED)
    dr.line([(x1, y0), (x0, y1)], t + 0.2, 0.2, 9, RED)


def scene_hook():
    dr = Drawing()
    hook_text(dr, [('Zanim robiłem', 64, None), ('supersamochody…', 64, None)])
    car(dr, 160, 560, 400, wt('supersamochody') - 0.1, GOLD)
    cross(dr, 150, 440, 570, 590, wt('robiłem', 1))
    tractor(dr, 230, 840, 1.0, wt('traktory') - 0.6)
    dr.text((W / 2, 940), 'TRAKTORY?!', F('DejaVuSans-Bold.ttf', 90), wt('traktory'), TG, 0.35)
    return dr


def scene_ferruccio():
    dr = Drawing()
    stick(dr, 140, 500, wt('Ferruccio') - 0.1, 1.2)
    dr.text((140, 620), 'Ferruccio', F_LBL, wt('Lamborghini', 1), INK, 0.35)
    tractor(dr, 300, 560, 1.0, wt('traktory', 1) - 0.3)
    dr.text((430, 620), 'Włochy', F_LBL, wt('Włoszech'), INK, 0.35, hl=YEL)
    car(dr, 160, 880, 400, wt('Ferrari') - 0.4, FR)
    dr.text((W / 2, 950), 'kupuje Ferrari', F('DejaVuSans-Bold.ttf', 50), wt('Ferrari'), FR, 0.35)
    return dr


def scene_clutch():
    dr = Drawing()
    dr.text((W / 2, 220), 'sprzęgło…', F('DejaVuSans-Bold.ttf', 64), wt('Sprzęgło'), INK, 0.4, hl=YEL)
    car(dr, 160, 600, 400, wt('Sprzęgło') - 0.3, FR)
    tp = wt('psuje') - 0.3
    for i, (x, y, r) in enumerate(((560, 470, 40), (610, 420, 50), (670, 370, 45), (600, 350, 35))):
        dr.fill(circle(x, y, r, n=18), tp + i * 0.1 + 0.1, (190, 190, 190), 0.15)
        dr.line(circle(x, y, r), tp + i * 0.1, 0.15, 4, (120, 120, 120))
    dr.text((W / 2, 780), 'ciągle się psuje!', F('DejaVuSans-Bold.ttf', 56), wt('ciągle'), RED, 0.4)
    return dr


def scene_enzo():
    dr = Drawing()
    dr.text((W / 2, 220), 'podobno…', F('DejaVuSans-Bold.ttf', 44), wt('Podobno'), (110, 110, 110), 0.35)
    stick(dr, 160, 640, wt('Idzie') - 0.1, 1.4)
    dr.text((160, 790), 'Ferruccio', F_LBL, wt('Idzie') + 0.3, INK, 0.3)
    stick(dr, 560, 640, wt('Enzo') - 0.1, 1.4)
    dr.text((560, 790), 'Enzo Ferrari', F_LBL, wt('Ferrari', 1) + 0.1, FR, 0.3)
    tb = wt('zajmij') - 0.3
    bub = [(150, 290), (650, 290), (650, 420), (560, 420), (550, 480), (510, 420), (150, 420), (150, 290)]
    dr.fill(bub, tb + 0.3, (255, 255, 255), 0.15)
    dr.line(bub, tb, 0.35, 5)
    dr.text((400, 335), 'Zajmij się', F('DejaVuSans-Bold.ttf', 40), wt('zajmij'), INK, 0.3)
    dr.text((400, 385), 'traktorami!', F('DejaVuSans-Bold.ttf', 40), wt('traktorami'), TG, 0.35)
    return dr


def scene_1963():
    dr = Drawing()
    year(dr, '1963', wt('Tysiąc'))
    car(dr, 140, 540, 440, wt('zakłada') - 0.3, GOLD)
    dr.text((W / 2, 640), 'własna firma', F('DejaVuSans-Bold.ttf', 56), wt('własną'), INK, 0.4, hl=YEL)
    dr.text((W / 2, 800), 'powstałem', F('DejaVuSans-Bold.ttf', 56), wt('Powstałem'), INK, 0.35)
    dr.text((W / 2, 900), 'ZE ZŁOŚCI!', F('DejaVuSans-Bold.ttf', 90), wt('złości'), RED, 0.35)
    return dr


build('LAMBORGHINI', scene_hook, lambda: title_scene('LAMBORGHINI', 'samochód ze złości', GOLD, size=100, under=INK),
      [(scene_ferruccio, 'Ferruccio', 0), (scene_clutch, 'Sprzęgło', 0), (scene_enzo, 'Idzie', 0), (scene_1963, 'Tysiąc', 0)])
