"""Draw My Life: NETFLIX. Użycie: python3 netflix.py OUT.mp4 netflix_voice.mp3 netflix_words.json"""
from dml_core import *

NF = (215, 15, 25)
BB = (20, 50, 140)
BIG = F('DejaVuSans-Bold.ttf', 70)


def disc(dr, cx, cy, r, t0):
    dr.fill(circle(cx, cy, r, n=30), t0 + 0.3, (215, 220, 230), 0.2)
    dr.line(circle(cx, cy, r), t0, 0.35, 6)
    dr.line(circle(cx, cy, r * 0.25), t0 + 0.35, 0.15, 4)
    dr.line(circle(cx, cy, r * 0.7, 200, 260, 8), t0 + 0.45, 0.1, 3, (150, 150, 160))


def envelope(dr, x, y, w, h, t0):
    dr.fill([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], t0 + 0.35, NF, 0.2)
    dr.line(rect(x, y, x + w, y + h), t0, 0.35, 6)
    dr.line([(x, y), (x + w / 2, y + h * 0.55), (x + w, y)], t0 + 0.4, 0.2, 5)


def store(dr, x, y, w, h, t0, sign='BLOCKBUSTER'):
    dr.line(rect(x, y, x + w, y + h), t0, 0.45, 6)
    dr.fill([(x + 10, y + 10), (x + w - 10, y + 10), (x + w - 10, y + 70), (x + 10, y + 70)], t0 + 0.4, BB, 0.2)
    dr.text((x + w / 2, y + 40), sign, F('DejaVuSans-Bold.ttf', 30), t0 + 0.5, YEL, 0.35)
    dr.line(rect(x + w / 2 - 40, y + h - 120, x + w / 2 + 40, y + h), t0 + 0.6, 0.2, 5)


def tv(dr, cx, cy, w, h, t0):
    dr.line(rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), t0, 0.4, 7)
    dr.line([(cx - 40, cy + h / 2 + 40), (cx, cy + h / 2), (cx + 40, cy + h / 2 + 40)], t0 + 0.4, 0.15, 6)
    dr.fill([(cx - 25, cy - 35), (cx + 40, cy), (cx - 25, cy + 35)], t0 + 0.55, NF, 0.15)


def scene_hook():
    dr = Drawing()
    dr.text((W / 2, 230), 'mogli mnie kupić za', F('DejaVuSans-Bold.ttf', 52), 0.0, INK, 0.35)
    tm = wt('pięćdziesiąt')
    money_bag(dr, W / 2, 440, tm - 0.4)
    dr.text((W / 2, 600), '50 mln $', F('DejaVuSans-Bold.ttf', 90), tm + 0.1, NF, 0.4, hl=YEL)
    tw_ = wt('Wyśmiali')
    dr.text((W / 2, 800), 'HA HA HA', F('DejaVuSans-Bold.ttf', 84), tw_ - 0.1, INK, 0.45)
    dr.text((W / 2, 890), '…i wyśmiali mnie', F_LBL, wt('mnie', 1), INK, 0.35)
    return dr


def scene_title():
    dr = Drawing()
    t = wt('Jestem') - 0.2
    dr.text((W / 2, 560), 'NETFLIX', F('DejaVuSans-Bold.ttf', 104), t, NF, 0.7)
    dr.line([(150, 640), (570, 646)], t + 0.75, 0.3, 9, INK)
    dr.text((W / 2, 730), 'od kopert do streamingu', F_TXT, wt('Narysuję'), INK, 0.5, hl=YEL)
    return dr


def scene_1997():
    dr = Drawing()
    dr.text((140, 210), '1997', F_YEAR, wt('Rok') - 0.1, INK, 0.4, hl=YEL)
    stick(dr, 200, 500, wt('Reed') - 0.1, 1.2)
    dr.text((200, 620), 'Reed Hastings', F_SM, wt('Hastings'), INK, 0.35)
    stick(dr, 500, 500, wt('Marc') - 0.1, 1.2)
    dr.text((500, 620), 'Marc Randolph', F_SM, wt('Randolph'), INK, 0.35)
    dr.text((W / 2, 780), 'Kalifornia', F_LBL, wt('Kalifornii'), INK, 0.4, hl=YEL)
    return dr


def scene_dvd():
    dr = Drawing()
    dr.text((W / 2, 210), 'filmy pocztą', F('DejaVuSans-Bold.ttf', 52), wt('Wysyłam') - 0.1, INK, 0.45, hl=YEL)
    disc(dr, 180, 450, 110, wt('płytach') - 0.2)
    dr.text((180, 600), 'DVD', F_LBL, wt('DVD'), INK, 0.3)
    envelope(dr, 380, 370, 260, 170, wt('czerwonych') - 0.2)
    dr.text((510, 600), 'czerwona koperta', F_SM, wt('kopertach'), INK, 0.35)
    tp = wt('pocztą') - 0.3
    dr.line([(240, 860), (240, 720), (480, 720), (480, 860)], tp, 0.4, 6)  # skrzynka
    dr.line(circle(360, 720, 120, 180, 360, 16, ry=60), tp + 0.3, 0.25, 6)
    dr.line([(360, 860), (360, 960)], tp + 0.5, 0.12, 8)
    dr.line([(480, 700), (480, 640), (540, 655), (480, 670)], tp + 0.6, 0.15, 5, NF)
    return dr


def scene_2000():
    dr = Drawing()
    dr.text((140, 210), '2000', F_YEAR, wt('Dwa', 0) - 0.1, INK, 0.4, hl=YEL)
    tp = wt('Proponujemy')
    stick(dr, 110, 500, tp - 0.1, 0.9)
    stick(dr, 190, 500, tp + 0.2, 0.9)
    store(dr, 350, 300, 320, 300, wt('Blockbusterowi') - 0.2)
    dr.line([(240, 450), (330, 450)], tp + 0.8, 0.2, 6, GREEN)
    dr.text((W / 2, 690), 'kupcie nas za 50 mln $', F_TXT, wt('pięćdziesiąt', 1), INK, 0.5, hl=YEL)
    ts = wt('Śmieją')
    dr.text((510, 250), 'HA HA!', F('DejaVuSans-Bold.ttf', 50), ts, NF, 0.3)
    dr.text((W / 2, 820), 'odmawiają', F('DejaVuSans-Bold.ttf', 56), ts + 0.3, NF, 0.4)
    return dr


def scene_2007():
    dr = Drawing()
    dr.text((140, 210), '2007', F_YEAR, wt('Dwa', 1) - 0.1, INK, 0.4, hl=YEL)
    tv(dr, W / 2, 470, 380, 240, wt('Startuję') - 0.1)
    dr.text((W / 2, 690), 'streaming', F('DejaVuSans-Bold.ttf', 60), wt('streamingiem'), NF, 0.5, hl=YEL)
    tb = wt('bez')
    disc(dr, 220, 860, 70, tb - 0.3)
    dr.line([(140, 780), (300, 940)], tb + 0.2, 0.2, 9, RED)
    dr.text((480, 860), 'bez płyt!', F_LBL, wt('płyt', 1), INK, 0.35)
    return dr


def scene_2010():
    dr = Drawing()
    dr.text((140, 210), '2010', F_YEAR, wt('Dwa', 2) - 0.1, INK, 0.4, hl=YEL)
    tb = wt('Blockbuster', 1)
    store(dr, 200, 330, 320, 300, tb - 0.4)
    stamp = rect(150, 450, 570, 560)
    tk = wt('bankrutuje')
    dr.line(stamp, tk, 0.35, 8, RED)
    dr.text((360, 505), 'BANKRUT', F('DejaVuSans-Bold.ttf', 70), tk + 0.2, RED, 0.4)
    for i in range(3):  # pajęczyna/kurz
        dr.line([(210 + i * 12, 640), (230 + i * 12, 700)], tk + 0.6 + i * 0.05, 0.08, 3, (120, 120, 120))
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    tv(dr, W / 2, 450, 420, 260, wt('Dziś') + 0.2)
    dr.text((W / 2, 700), '300 mln+', F('DejaVuSans-Bold.ttf', 96), wt('trzysta'), NF, 0.5, hl=YEL)
    dr.text((W / 2, 800), 'subskrypcji na świecie', F_TXT, wt('subskrypcji'), INK, 0.5)
    return dr


def scene_end():
    dr = Drawing()
    tk = wt('Kto')
    dr.text((W / 2, 400), 'Kto się teraz', F('DejaVuSans-Bold.ttf', 66), tk - 0.1, INK, 0.5)
    dr.text((W / 2, 500), 'śmieje?', F('DejaVuSans-Bold.ttf', 96), wt('śmieje'), NF, 0.4, hl=YEL)
    tf = wt('śmieje') + 0.4
    dr.line(circle(W / 2, 720, 110), tf, 0.4, 7)
    dr.fill(circle(W / 2 - 40, 690, 12, n=10), tf + 0.4, INK, 0.1)
    dr.fill(circle(W / 2 + 40, 690, 12, n=10), tf + 0.45, INK, 0.1)
    dr.line(circle(W / 2, 730, 60, 20, 160, 14), tf + 0.5, 0.25, 7)
    return dr


SCENES = [(0.0, scene_hook(), False)]
for fn, w_, n in ((scene_title, 'Jestem', 0), (scene_1997, 'Rok', 0), (scene_dvd, 'Wysyłam', 0), (scene_2000, 'Dwa', 0),
                  (scene_2007, 'Dwa', 1), (scene_2010, 'Dwa', 2), (scene_today, 'Dziś', 0), (scene_end, 'Kto', 0)):
    SCENES.append((wt(w_, n) - 0.35, fn(), fn is not scene_title))
run('NETFLIX', SCENES)
