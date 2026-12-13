"""Draw My Life: YOUTUBE. Użycie: python3 youtube.py OUT.mp4 youtube_voice.mp3 youtube_words.json"""
from dml_core import *

YT = (230, 30, 30)
PINK = (240, 110, 150)
BIG = F('DejaVuSans-Bold.ttf', 70)
MID = F('DejaVuSans-Bold.ttf', 50)


def heart(cx, cy, s):
    pts = []
    for i in range(41):
        a = i / 40 * 2 * math.pi
        x = 16 * math.sin(a) ** 3
        y = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
        pts.append((cx + x * s, cy + y * s))
    return pts


def play_btn(dr, cx, cy, s, t0):
    box = [(cx - 110 * s, cy - 75 * s), (cx + 110 * s, cy - 75 * s), (cx + 110 * s, cy + 75 * s), (cx - 110 * s, cy + 75 * s)]
    dr.fill(box, t0 + 0.35, YT, 0.2)
    dr.line(box + [box[0]], t0, 0.4, 6)
    tri = [(cx - 30 * s, cy - 40 * s), (cx + 45 * s, cy), (cx - 30 * s, cy + 40 * s)]
    dr.fill(tri, t0 + 0.55, (255, 255, 255), 0.15)


def camera(dr, x, y, t0):
    dr.line(rect(x, y, x + 150, y + 100), t0, 0.35, 6)
    dr.line([(x + 150, y + 30), (x + 200, y + 10), (x + 200, y + 90), (x + 150, y + 70)], t0 + 0.35, 0.25, 6)
    dr.fill(circle(x + 30, y + 25, 9, n=10), t0 + 0.6, YT, 0.1)


def scene_hook():
    dr = Drawing()
    dr.text((W / 2, 230), 'YouTube miał być…', F('DejaVuSans-Bold.ttf', 56), 0.0, INK, 0.35)
    tp = wt('portalem')
    h = heart(W / 2, 500, 11)
    dr.fill(h, tp + 0.3, PINK, 0.25)
    dr.line(h, tp - 0.3, 0.55, 7)
    dr.line([(W / 2 - 230, 600), (W / 2 + 230, 400)], tp + 0.5, 0.35, 6, (150, 110, 60))  # strzała amora
    dr.line([(W / 2 + 200, 395), (W / 2 + 232, 398), (W / 2 + 222, 430)], tp + 0.85, 0.1, 6, (150, 110, 60))
    dr.text((W / 2, 780), 'RANDKOWYM?!', F('DejaVuSans-Bold.ttf', 74), wt('randkowym'), YT, 0.35)
    dr.text((W / 2, 880), 'serio.', F_LBL, wt('Serio'), INK, 0.3, hl=YEL)
    return dr


def scene_title():
    dr = Drawing()
    t = wt('Jestem') - 0.2
    dr.text((W / 2, 560), 'YOUTUBE', F('DejaVuSans-Bold.ttf', 100), t, INK, 0.7)
    dr.line([(150, 640), (570, 646)], t + 0.75, 0.3, 9, YT)
    dr.text((W / 2, 730), 'od randek do Shortsów', F_TXT, wt('Narysuję'), INK, 0.5, hl=YEL)
    return dr


def scene_2005():
    dr = Drawing()
    dr.text((140, 210), '2005', F_YEAR, wt('Rok') - 0.1, INK, 0.4, hl=YEL)
    for i, (nm, w_) in enumerate((('Chad', 'Chad'), ('Steve', 'Steve'), ('Jawed', 'Jawed'))):
        x = 130 + i * 120
        stick(dr, x, 480, wt('Trzech') + i * 0.25, 0.95)
        dr.text((x, 575), nm, F_SM, wt(w_), INK, 0.25)
    dr.text((250, 640), 'ex-PayPal', F_TXT, wt('PayPala'), INK, 0.35, hl=YEL)
    tp = wt('pizzerią') - 0.5
    dr.line(rect(470, 300, 650, 600), tp, 0.45, 6)
    dr.line(rect(495, 330, 625, 400), tp + 0.45, 0.2, 4)
    dr.text((560, 365), 'biuro', F_SM, tp + 0.6, INK, 0.2)
    slice_ = [(510, 460), (610, 460), (560, 560), (510, 460)]
    dr.fill(slice_, tp + 0.8, (245, 190, 70), 0.2)
    dr.line(slice_, tp + 0.7, 0.25, 5)
    for p in ((545, 480), (575, 482), (560, 515)):
        dr.fill(circle(*p, 8, n=10), tp + 1.0, (200, 50, 40), 0.1)
    dr.text((560, 640), 'pizzeria', F_SM, tp + 0.9, INK, 0.25)
    dr.text((W / 2, 820), 'Kalifornia', F_LBL, wt('Kalifornii'), INK, 0.4, hl=YEL)
    return dr


def scene_motto():
    dr = Drawing()
    th = wt('Hasło')
    camera(dr, 90, 300, th)
    h = heart(520, 360, 5)
    dr.fill(h, wt('poznaj') + 0.2, PINK, 0.2)
    dr.line(h, wt('poznaj') - 0.1, 0.35, 6)
    dr.text((W / 2, 520), '„nagraj siebie,', F_LBL, wt('nagraj'), INK, 0.45)
    dr.text((W / 2, 575), 'poznaj kogoś”', F_LBL, wt('poznaj'), INK, 0.45)
    tn = wt('Nikt')
    dr.text((W / 2, 690), '0 filmów randkowych', F_TXT, tn, RED, 0.5)
    dr.line([(140, 720), (580, 725)], tn + 0.6, 0.3, 6, RED)
    play_btn(dr, W / 2, 860, 1.0, wt('pozwalamy') - 0.1)
    dr.text((W / 2, 990), 'wrzucaj WSZYSTKO', F_TXT, wt('wszystko'), INK, 0.4, hl=YEL)
    return dr


def scene_zoo():
    dr = Drawing()
    dr.text((W / 2, 210), 'pierwszy film', MID, wt('Pierwszy') - 0.1, INK, 0.4, hl=YEL)
    tz = wt('Me') - 0.2
    dr.line(rect(110, 300, 610, 640), tz, 0.45, 6)
    # słoń
    body = circle(360, 500, 110, n=30, ry=70)
    dr.fill(body, tz + 0.9, (170, 170, 175), 0.2)
    dr.line(body, tz + 0.45, 0.35, 5)
    dr.line(circle(255, 450, 45), tz + 0.8, 0.2, 5)
    dr.line([(225, 470), (205, 540), (220, 590)], tz + 1.0, 0.2, 6)  # trąba
    for lx in (300, 340, 390, 430):
        dr.line([(lx, 560), (lx, 615)], tz + 1.1, 0.06, 7)
    dr.line(circle(480, 380, 18), tz + 0.6, 0.15, 4)  # chłopak w tle
    dr.line([(480, 398), (480, 440)], tz + 0.7, 0.1, 4)
    dr.text((W / 2, 720), '„Me at the zoo”', F_LBL, wt('zoo'), INK, 0.45)
    tn = wt('Dziewiętnaście')
    dr.text((W / 2, 830), '0:19', F('DejaVuSans-Bold.ttf', 90), tn, YT, 0.35)
    dr.text((W / 2, 920), 'o słoniach', F_TXT, wt('słoniach'), INK, 0.35, hl=YEL)
    return dr


def scene_2006():
    dr = Drawing()
    dr.text((140, 210), '2006', F_YEAR, wt('Dwa', 1) - 0.1, INK, 0.4, hl=YEL)
    tg = wt('Google')
    play_btn(dr, 170, 470, 0.8, tg - 0.3)
    dr.line([(290, 470), (420, 470)], tg + 0.3, 0.3, 7, GREEN)
    dr.line([(398, 450), (422, 470), (398, 490)], tg + 0.6, 0.1, 7, GREEN)
    dr.text((555, 470), 'Google', F('DejaVuSans-Bold.ttf', 52), tg, INK, 0.45)
    tm = wt('półtora')
    money_bag(dr, W / 2, 750, tm - 0.4)
    dr.text((W / 2, 890), '1,65 mld $', F_LBL, wt('miliarda'), INK, 0.4, hl=YEL)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    tc = wt('minutę')
    dr.line(circle(W / 2, 470, 130), tc - 0.4, 0.45, 7)
    dr.line([(W / 2, 470), (W / 2, 370)], tc + 0.05, 0.12, 7)
    dr.line([(W / 2, 470), (W / 2 + 70, 470)], tc + 0.15, 0.12, 7, RED)
    dr.text((W / 2, 660), '1 minuta =', F_LBL, tc + 0.2, INK, 0.35)
    dr.text((W / 2, 770), '500+ godzin', F('DejaVuSans-Bold.ttf', 76), wt('pięćset'), YT, 0.5, hl=YEL)
    dr.text((W / 2, 860), 'nowych filmów', F_TXT, wt('filmów', 1), INK, 0.4)
    return dr


def scene_end():
    dr = Drawing()
    ts = wt('ten')
    x0, y0 = 250, 270
    dr.line(rect(x0, y0, x0 + 220, y0 + 400), ts - 0.2, 0.45, 7)
    play_btn(dr, x0 + 110, y0 + 200, 0.6, ts + 0.2)
    dr.text((W / 2, 760), 'ten Short?', F('DejaVuSans-Bold.ttf', 60), wt('Short'), INK, 0.45, hl=YEL)
    dr.text((W / 2, 860), 'też tu jest :)', F_LBL, wt('Też'), YT, 0.45)
    return dr


SCENES = [(0.0, scene_hook(), False)]
for fn, w_, n in ((scene_title, 'Jestem', 0), (scene_2005, 'Rok', 0), (scene_motto, 'Hasło', 0), (scene_zoo, 'Pierwszy', 0),
                  (scene_2006, 'Dwa', 1), (scene_today, 'Dziś', 0), (scene_end, 'ten', 0)):
    SCENES.append((wt(w_, n) - 0.35, fn(), fn is not scene_title))
run('YOUTUBE', SCENES)
