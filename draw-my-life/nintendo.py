"""Draw My Life: NINTENDO. Użycie: python3 nintendo.py OUT.mp4 nintendo_voice.mp3 nintendo_words.json"""
from dml_core import *

NR = (228, 0, 18)


def card(dr, x, y, t0, ang=0, flower=True):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def P(px, py): return (x + px * c - py * s, y + px * s + py * c)
    pts = [P(-55, -85), P(55, -85), P(55, 85), P(-55, 85), P(-55, -85)]
    dr.fill(pts[:4], t0 + 0.25, (255, 250, 240), 0.1)
    dr.line(pts, t0, 0.3, 5)
    if flower:
        for k in range(5):
            a = k * 72
            dr.fill(circle(*P(18 * math.cos(math.radians(a)), 18 * math.sin(math.radians(a)) - 10), 14, n=10), t0 + 0.3 + k * 0.03, NR, 0.08)
        dr.fill(circle(*P(0, -10), 9, n=10), t0 + 0.45, YEL, 0.08)
        dr.line([P(0, 10), P(0, 60)], t0 + 0.45, 0.12, 4, GREEN)


def scene_hook():
    dr = Drawing()
    hook_text(dr, [('NINTENDO robił…', 64, None)])
    gamepad(dr, 190, 440, 0.8, wt('gry') - 0.3)
    dr.line([(70, 360), (310, 520)], wt('gry') + 0.4, 0.2, 9, RED)
    tk = wt('karty')
    for i, a in enumerate((-20, 0, 20)):
        card(dr, 490 + i * 50, 450 + abs(a) * 1.5, tk - 0.6 + i * 0.2, a)
    dr.text((W / 2, 760), 'KARTY?!', F('DejaVuSans-Bold.ttf', 110), tk, NR, 0.35)
    return dr


def scene_1889():
    dr = Drawing()
    year(dr, '1889', wt('Rok'))
    tf = wt('Fusajiro')
    stick(dr, 160, 520, tf - 0.1, 1.2)
    dr.text((160, 640), 'F. Yamauchi', F_SM, wt('Yamauchi'), INK, 0.4)
    tk = wt('Kioto') - 0.4
    dr.line([(400, 600), (400, 460), (620, 460), (620, 600), (400, 600)], tk, 0.4, 6)
    dr.line([(370, 465), (510, 380), (650, 465)], tk + 0.4, 0.25, 6, NR)
    dr.text((510, 640), 'Kioto', F_TXT, wt('Kioto'), INK, 0.3)
    th = wt('karty', 1) - 0.2
    for i in range(3):
        card(dr, 200 + i * 160, 830, th + i * 0.25, (-8, 0, 8)[i])
    dr.text((W / 2, 980), 'karty hanafuda', F_LBL, wt('hanafuda'), INK, 0.4, hl=YEL)
    return dr


def scene_tries():
    dr = Drawing()
    dr.text((W / 2, 210), 'próbuję wszystkiego', F('DejaVuSans-Bold.ttf', 48), wt('Potem') - 0.1, INK, 0.5, hl=YEL)
    car(dr, 60, 520, 260, wt('taksówek') - 0.3, (240, 200, 40), sport=False)
    dr.text((190, 580), 'taksówki', F_TXT, wt('taksówek'), INK, 0.3)
    tr = wt('ryżu') - 0.3
    bowl = circle(530, 450, 110, 0, 180, 24, ry=75) + [(420, 450)]
    dr.fill(bowl, tr + 0.3, (230, 230, 225), 0.2)
    dr.line(bowl, tr, 0.35, 6)
    dr.fill(circle(530, 450, 105, 180, 360, 20, ry=35) + [(425, 450)], tr + 0.4, (255, 255, 255), 0.15)
    dr.text((530, 580), 'ryż instant', F_TXT, wt('instant'), INK, 0.3)
    tz = wt('zabawek') - 0.3
    dr.fill(circle(W / 2, 800, 90, n=30), tz + 0.3, NR, 0.15)
    dr.line(circle(W / 2, 800, 90), tz, 0.35, 6)
    dr.line(circle(W / 2, 800, 90, 0, 360, 20, ry=30), tz + 0.35, 0.2, 4, (255, 255, 255))
    dr.text((W / 2, 940), 'zabawki', F_TXT, wt('zabawek'), INK, 0.3)
    return dr


def scene_1983():
    dr = Drawing()
    year(dr, '1983', wt('Tysiąc', 1))
    tk = wt('konsola') - 0.3
    box = [(160, 360), (560, 360), (560, 560), (160, 560)]
    dr.fill(box, tk + 0.35, (235, 230, 220), 0.2)
    dr.line(box + [box[0]], tk, 0.4, 6)
    dr.fill([(160, 520), (560, 520), (560, 560), (160, 560)], tk + 0.45, (150, 30, 40), 0.15)
    dr.line(rect(220, 400, 500, 450), tk + 0.45, 0.2, 4)
    gamepad(dr, W / 2, 720, 0.8, tk + 0.6, (150, 30, 40))
    dr.text((W / 2, 900), 'Famicom', F('DejaVuSans-Bold.ttf', 70), wt('Famicom'), NR, 0.4, hl=YEL)
    return dr


def scene_later():
    dr = Drawing()
    dr.text((W / 2, 210), 'potem…', F('DejaVuSans-Bold.ttf', 56), wt('Potem', 1) - 0.1, INK, 0.35)
    tg = wt('Game') - 0.2
    dr.line(rect(100, 320, 300, 640), tg, 0.4, 6)
    dr.fill([(130, 350), (270, 350), (270, 470), (130, 470)], tg + 0.4, (160, 190, 110), 0.15)
    dr.line([(140, 540), (180, 540)], tg + 0.5, 0.08, 6)
    dr.line([(160, 520), (160, 560)], tg + 0.55, 0.08, 6)
    dr.fill(circle(250, 545, 14, n=10), tg + 0.6, NR, 0.08)
    dr.text((200, 690), 'Game Boy', F_TXT, wt('Boy'), INK, 0.35)
    ts = wt('Switch') - 0.3
    dr.fill([(390, 380), (440, 380), (440, 600), (390, 600)], ts + 0.3, (40, 170, 230), 0.15)
    dr.fill([(600, 380), (650, 380), (650, 600), (600, 600)], ts + 0.35, NR, 0.15)
    dr.line(rect(390, 380, 650, 600), ts, 0.4, 6)
    dr.line(rect(445, 395, 595, 585), ts + 0.4, 0.2, 4)
    dr.text((520, 690), 'Switch', F_TXT, wt('Switch'), INK, 0.35)
    return dr


def scene_end():
    dr = Drawing()
    tz = wt('Zaczynałem')
    card(dr, 170, 450, tz - 0.1)
    dr.line([(260, 450), (380, 450)], wt('kart', 2) + 0.1, 0.25, 7, GREEN)
    dr.line([(358, 432), (382, 450), (358, 468)], wt('kart', 2) + 0.35, 0.08, 7, GREEN)
    globe(dr, 540, 450, 120, wt('Dziś') - 0.2)
    dr.text((W / 2, 720), 'gra cały świat', F('DejaVuSans-Bold.ttf', 56), wt('gra'), INK, 0.5, hl=YEL)
    dr.line([(150, 780), (570, 785)], wt('świat') + 0.3, 0.3, 8, NR)
    return dr


build('NINTENDO', scene_hook, lambda: title_scene('NINTENDO', 'od kart do Switcha', NR),
      [(scene_1889, 'Rok', 0), (scene_tries, 'Potem', 0), (scene_1983, 'Tysiąc', 1), (scene_later, 'Potem', 1), (scene_end, 'Zaczynałem', 0)])
