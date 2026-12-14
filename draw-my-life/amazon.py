"""Draw My Life: AMAZON. Użycie: python3 amazon.py OUT.mp4 amazon_voice.mp3 amazon_words.json"""
from dml_core import *

AO = (255, 153, 0)
BOX = (200, 150, 90)


def parcel(dr, x, y, w, t0):
    h = w * 0.75
    b = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    dr.fill(b, t0 + 0.3, BOX, 0.15)
    dr.line(b + [b[0]], t0, 0.3, 5)
    dr.line([(x + w / 2, y), (x + w / 2, y + h)], t0 + 0.35, 0.1, 4, (240, 230, 200))


def smile_arrow(dr, x0, x1, y, t0):
    pts = circle((x0 + x1) / 2, y - 60, (x1 - x0) / 2, 160, 20, 20)
    dr.line(pts, t0, 0.45, 9, AO)
    ex, ey = pts[-1]
    dr.line([(ex - 30, ey - 5), (ex + 5, ey), (ex - 10, ey + 30)], t0 + 0.45, 0.12, 9, AO)


def scene_hook():
    dr = Drawing()
    hook_text(dr, [('AMAZON był…', 70, None)])
    books(dr, 90, 560, wt('księgarnią') - 0.4, 5)
    garage(dr, 380, 340, 260, 240, wt('garażu') - 0.5)
    dr.text((W / 2, 720), 'KSIĘGARNIĄ', F('DejaVuSans-Bold.ttf', 86), wt('księgarnią'), AO, 0.4)
    dr.text((W / 2, 820), 'W GARAŻU?!', F('DejaVuSans-Bold.ttf', 86), wt('garażu'), INK, 0.35)
    return dr


def scene_1994():
    dr = Drawing()
    year(dr, '1994', wt('Rok'))
    stick(dr, 170, 520, wt('Jeff') - 0.1, 1.2)
    dr.text((170, 640), 'Jeff Bezos', F_TXT, wt('Bezos'), INK, 0.35)
    garage(dr, 360, 330, 290, 270, wt('garażu', 1) - 0.4)
    dr.text((505, 650), 'pod Seattle', F_TXT, wt('Seattle'), INK, 0.35, hl=YEL)
    return dr


def scene_cadabra():
    dr = Drawing()
    tn = wt('Najpierw')
    dr.text((W / 2, 260), 'najpierw:', F_LBL, tn - 0.1, INK, 0.35)
    dr.text((W / 2, 370), 'Cadabra', F('DejaVuSans-Bold.ttf', 90), wt('Cadabra') - 0.2, (140, 60, 170), 0.5)
    for i, (x, y) in enumerate(((150, 300), (580, 320), (600, 430))):
        s = star(x, y, 22)
        dr.fill(s, wt('Cadabra') + 0.3 + i * 0.1, YEL, 0.1)
    tb = wt('Biurka') - 0.2
    door = [(170, 560), (550, 560), (550, 620), (170, 620)]
    dr.fill(door, tb + 0.35, (190, 140, 90), 0.2)
    dr.line(door + [door[0]], tb, 0.35, 6)
    dr.fill(circle(520, 590, 9, n=10), tb + 0.45, (230, 200, 60), 0.1)
    for lx in (190, 530):
        dr.line([(lx, 620), (lx, 760)], tb + 0.5, 0.12, 8)
    dr.text((W / 2, 840), 'biurka z drzwi', F_LBL, wt('drzwi'), INK, 0.4, hl=YEL)
    return dr


def scene_books():
    dr = Drawing()
    books(dr, 270, 620, wt('Sprzedaję') - 0.2, 6)
    dr.text((W / 2, 720), 'tylko książki', F('DejaVuSans-Bold.ttf', 60), wt('książki'), INK, 0.45, hl=YEL)
    return dr


def scene_az():
    dr = Drawing()
    tp = wt('Potem')
    dr.text((W / 2, 260), 'potem WSZYSTKO', F('DejaVuSans-Bold.ttf', 56), tp - 0.1, INK, 0.5)
    dr.text((170, 470), 'A', F('DejaVuSans-Bold.ttf', 120), wt('od'), INK, 0.3)
    dr.text((550, 470), 'Z', F('DejaVuSans-Bold.ttf', 120), wt('do'), INK, 0.3)
    smile_arrow(dr, 170, 560, 620, wt('do') + 0.1)
    for i, (x, y) in enumerate(((120, 770), (300, 800), (480, 770))):
        parcel(dr, x, y, 120, tp + 0.6 + i * 0.15)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    tt = wt('dowożę') - 0.3
    truck = [(80, 560), (80, 380), (420, 380), (420, 560)]
    dr.fill(truck, tt + 0.35, (240, 240, 240), 0.2)
    dr.line(truck + [truck[0]], tt, 0.4, 6)
    cab = [(420, 560), (420, 440), (520, 440), (570, 500), (570, 560), (420, 560)]
    dr.line(cab, tt + 0.35, 0.25, 6)
    smile_arrow(dr, 140, 360, 510, tt + 0.5)
    for cx in (150, 330, 500):
        dr.fill(circle(cx, 565, 36, n=14), tt + 0.6, (40, 40, 40), 0.1)
    globe(dr, W / 2, 790, 110, wt('cały') - 0.3)
    dr.text((W / 2, 960), 'paczki na cały świat', F_TXT, wt('świat'), INK, 0.45, hl=YEL)
    return dr


def scene_end():
    dr = Drawing()
    tz = wt('zaczęło')
    b = [(260, 330), (460, 330), (460, 590), (260, 590)]
    dr.fill(b, tz + 0.3, (60, 120, 200), 0.2)
    dr.line(b + [b[0]], tz - 0.1, 0.4, 6)
    dr.line([(285, 330), (285, 590)], tz + 0.35, 0.1, 4, (255, 255, 255))
    dr.text((W / 2, 700), 'od jednej książki', F('DejaVuSans-Bold.ttf', 54), wt('jednej'), INK, 0.6, hl=YEL)
    smile_arrow(dr, 200, 520, 830, wt('książki', 1) + 0.4)
    return dr


build('AMAZON', scene_hook, lambda: title_scene('AMAZON', 'od garażu do paczki pod drzwiami', INK, under=AO),
      [(scene_1994, 'Rok', 0), (scene_cadabra, 'Najpierw', 0), (scene_books, 'Sprzedaję', 0), (scene_az, 'Potem', 0),
       (scene_today, 'Dziś', 0), (scene_end, 'zaczęło', 0)])
