"""Draw My Life: MINECRAFT. Użycie: python3 minecraft.py OUT.mp4 minecraft_voice.mp3 minecraft_words.json"""
from dml_core import *

MG = (90, 160, 50)
DIRT = (134, 96, 67)


def grass(dr, x, y, s, t0):
    b = [(x, y), (x + s, y), (x + s, y + s), (x, y + s)]
    dr.fill(b, t0 + 0.2, DIRT, 0.15)
    dr.fill([(x, y), (x + s, y), (x + s, y + s * 0.28), (x, y + s * 0.28)], t0 + 0.3, MG, 0.12)
    dr.line(b + [b[0]], t0, 0.25, 5)


def trophy(dr, tc, cx=360, y=330):
    cup = [(cx - 100, y), (cx + 100, y), (cx + 80, y + 150), (cx + 20, y + 190), (cx - 20, y + 190), (cx - 80, y + 150), (cx - 100, y)]
    dr.fill(cup, tc + 0.35, (245, 200, 60), 0.2)
    dr.line(cup, tc, 0.4, 6)
    dr.line(circle(cx - 105, y + 60, 45, 90, 270, 12), tc + 0.4, 0.15, 6)
    dr.line(circle(cx + 105, y + 60, 45, -90, 90, 12), tc + 0.45, 0.15, 6)
    dr.line(rect(cx - 40, y + 190, cx + 40, y + 270), tc + 0.5, 0.15, 6)


def scene_hook():
    dr = Drawing()
    hook_text(dr, [('Jeden Szwed…', 76, None)])
    x0, y0, x1, y1 = 200, 380, 520, 580
    dr.fill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.7, (0, 95, 170), 0.3)
    dr.fill([(x0 + 95, y0), (x0 + 135, y0), (x0 + 135, y1), (x0 + 95, y1)], 0.95, (250, 205, 0), 0.15)
    dr.fill([(x0, y0 + 80), (x1, y0 + 80), (x1, y0 + 120), (x0, y0 + 120)], 1.05, (250, 205, 0), 0.15)
    dr.line(rect(x0, y0, x1, y1), 0.4, 0.4, 5)
    dr.text((W / 2, 780), '6 DNI?!', F('DejaVuSans-Bold.ttf', 120), wt('sześć'), MG, 0.35)
    return dr


def scene_2009():
    dr = Drawing()
    year(dr, '2009', wt('Rok'))
    stick(dr, 180, 520, wt('Markus') - 0.1, 1.3)
    dr.text((180, 650), 'Markus Persson', F_SM, wt('Persson'), INK, 0.35)
    dr.text((180, 700), '„Notch”', F_LBL, wt('Notch'), INK, 0.35, hl=YEL)
    tk = wt('klocków') - 0.4
    for i, (x, y) in enumerate(((380, 520), (500, 520), (440, 400), (560, 400))):
        grass(dr, x, y, 115, tk + i * 0.12)
    dr.text((W / 2, 820), 'gra z klocków', F('DejaVuSans-Bold.ttf', 52), wt('klocków'), MG, 0.4)
    return dr


def scene_6days():
    dr = Drawing()
    dr.text((W / 2, 220), 'pierwsza wersja', F('DejaVuSans-Bold.ttf', 52), wt('Pierwsza') - 0.1, INK, 0.4)
    t0 = wt('powstaje') - 0.3
    for i in range(6):
        x = 140 + (i % 3) * 160
        y = 340 + (i // 3) * 160
        dr.line(rect(x, y, x + 130, y + 130), t0 + i * 0.15, 0.15, 5)
        dr.text((x + 65, y + 65), str(i + 1), F('DejaVuSans-Bold.ttf', 56), t0 + i * 0.15 + 0.1, MG, 0.15)
    dr.text((W / 2, 780), 'ok. 6 dni!', F('DejaVuSans-Bold.ttf', 84), wt('sześć', 1), RED, 0.35, hl=YEL)
    return dr


def scene_2014():
    dr = Drawing()
    year(dr, '2014', wt('Dwa', 1))
    tm = wt('Microsoft') - 0.2
    cols = [(242, 80, 34), (127, 186, 0), (0, 164, 239), (255, 185, 0)]
    for i, c in enumerate(cols):
        x = 120 + (i % 2) * 85
        y = 380 + (i // 2) * 85
        dr.fill([(x, y), (x + 75, y), (x + 75, y + 75), (x, y + 75)], tm + i * 0.1, c, 0.15)
    dr.text((200, 600), 'Microsoft', F_LBL, tm + 0.3, INK, 0.35)
    dr.line([(330, 460), (420, 460)], wt('kupuje'), 0.25, 6, GREEN)
    dr.line([(395, 440), (420, 460), (395, 480)], wt('kupuje') + 0.25, 0.1, 6, GREEN)
    grass(dr, 470, 400, 130, wt('mnie', 1) - 0.1)
    dr.text((W / 2, 800), '2,5 mld $', F('DejaVuSans-Bold.ttf', 100), wt('pół'), INK, 0.4, hl=YEL)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    dr.text((W / 2, 380), '300 mln+', F('DejaVuSans-Bold.ttf', 100), wt('trzysta'), MG, 0.4)
    dr.text((W / 2, 470), 'sprzedanych kopii', F_LBL, wt('sprzedanych'), INK, 0.4)
    trophy(dr, wt('Rekord') - 0.3, y=540)
    dr.text((W / 2, 900), 'REKORD ŚWIATA', F('DejaVuSans-Bold.ttf', 60), wt('świata'), RED, 0.4, hl=YEL)
    return dr


build('MINECRAFT', scene_hook, lambda: title_scene('MINECRAFT', 'gra z klocków za miliardy', MG, size=110, under=DIRT),
      [(scene_2009, 'Rok', 0), (scene_6days, 'Pierwsza', 0), (scene_2014, 'Dwa', 1), (scene_today, 'Dziś', 0)])
