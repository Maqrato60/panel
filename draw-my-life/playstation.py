"""Draw My Life: PLAYSTATION. Użycie: python3 playstation.py OUT.mp4 playstation_voice.mp3 playstation_words.json"""
from dml_core import *

PSB = (0, 55, 145)
GRAY = (200, 200, 205)


def disc(dr, cx, cy, r, t0):
    dr.fill(circle(cx, cy, r, n=30), t0 + 0.3, (215, 225, 235), 0.2)
    dr.line(circle(cx, cy, r), t0, 0.35, 5)
    dr.line(circle(cx, cy, r * 0.22, n=14), t0 + 0.35, 0.12, 4)
    dr.line(circle(cx, cy, r * 0.65, 200, 260, 8), t0 + 0.5, 0.1, 3, (120, 150, 200))


def scene_hook():
    dr = Drawing()
    hook_text(dr, [('Miałem być…', 76, None)])
    tc = 0.6
    box = rect(130, 440, 430, 560)
    dr.fill(box, tc + 0.4, GRAY, 0.2)
    dr.line(box, tc, 0.45, 6)
    dr.text((280, 500), 'Nintendo', F_LBL, tc + 0.5, RED, 0.3)
    td = wt('dodatkiem') - 0.3
    dr.line(rect(450, 440, 610, 560), td, 0.3, 6)
    disc(dr, 530, 500, 45, td + 0.2)
    dr.text((520, 420), '+', F('DejaVuSans-Bold.ttf', 60), td, PSB, 0.15)
    dr.text((W / 2, 720), 'DODATKIEM', F('DejaVuSans-Bold.ttf', 84), wt('dodatkiem'), PSB, 0.4)
    dr.text((W / 2, 820), 'DO NINTENDO?!', F('DejaVuSans-Bold.ttf', 64), wt('Nintendo'), INK, 0.4)
    return dr


def scene_deal():
    dr = Drawing()
    dr.text((W / 2, 220), 'współpraca', F('DejaVuSans-Bold.ttf', 52), wt('Sony') - 0.1, INK, 0.4)
    stick(dr, 200, 520, wt('Sony'), 1.3)
    dr.text((200, 650), 'Sony', F_LBL, wt('Sony') + 0.3, PSB, 0.3)
    stick(dr, 520, 520, wt('Nintendo', 1), 1.3)
    dr.text((520, 650), 'Nintendo', F_LBL, wt('Nintendo', 1) + 0.3, RED, 0.3)
    dr.line([(240, 480), (360, 500), (480, 480)], wt('robią'), 0.3, 6)
    disc(dr, W / 2, 820, 80, wt('czytnik') - 0.2)
    dr.text((W / 2, 950), 'czytnik płyt', F_LBL, wt('płyt'), INK, 0.35, hl=YEL)
    return dr


def scene_1991():
    dr = Drawing()
    year(dr, '1991', wt('Tysiąc'))
    tp = wt('Nintendo', 2) - 0.3
    paper = rect(210, 330, 510, 720)
    dr.fill(paper, tp + 0.3, (255, 255, 250), 0.2)
    dr.line(paper, tp, 0.4, 5)
    dr.text((W / 2, 380), 'UMOWA', F_LBL, tp + 0.4, INK, 0.3)
    for i in range(5):
        dr.line([(250, 450 + i * 50), (470, 450 + i * 50)], tp + 0.6 + i * 0.06, 0.08, 3, (130, 130, 130))
    tz = wt('zrywa') - 0.15
    dr.line([(200, 520), (260, 500), (310, 545), (370, 505), (420, 550), (470, 510), (520, 540)], tz, 0.35, 9, RED)
    dr.text((W / 2, 840), 'ZERWANA!', F('DejaVuSans-Bold.ttf', 90), wt('umowę'), RED, 0.35)
    return dr


def scene_ken():
    dr = Drawing()
    stick(dr, 200, 560, wt('Ken') - 0.1, 1.4)
    dr.text((200, 700), 'Ken Kutaragi', F_LBL, wt('Kutaragi'), INK, 0.35)
    tb = wt('zróbmy') - 0.3
    bulb = circle(480, 400, 80, 135, 405, 30)
    dr.fill(circle(480, 400, 80, n=30), tb + 0.35, YEL, 0.2)
    dr.line(bulb, tb, 0.4, 6)
    dr.line(rect(445, 470, 515, 530), tb + 0.4, 0.15, 6)
    for a in range(-150, -20, 30):
        x, y = 480 + 110 * math.cos(math.radians(a)), 400 + 110 * math.sin(math.radians(a))
        x2, y2 = 480 + 140 * math.cos(math.radians(a)), 400 + 140 * math.sin(math.radians(a))
        dr.line([(x, y), (x2, y2)], tb + 0.55, 0.08, 5, (230, 170, 30))
    dr.text((W / 2, 860), 'własna konsola!', F('DejaVuSans-Bold.ttf', 60), wt('własną'), PSB, 0.4, hl=YEL)
    return dr


def scene_1994():
    dr = Drawing()
    year(dr, '1994', wt('Tysiąc', 1))
    tc = wt('wychodzę') - 0.6
    box = rect(150, 380, 570, 520)
    dr.fill(box, tc + 0.4, GRAY, 0.2)
    dr.line(box, tc, 0.45, 6)
    disc(dr, 300, 450, 50, tc + 0.4)
    dr.text((470, 450), 'PS', F('DejaVuSans-Bold.ttf', 50), tc + 0.6, PSB, 0.2)
    gamepad(dr, W / 2, 650, 0.9, tc + 0.5, (120, 120, 130))
    dr.text((W / 2, 800), 'Japonia', F('DejaVuSans-Bold.ttf', 56), wt('Japonii'), INK, 0.35, hl=YEL)
    dr.text((W / 2, 920), 'Dzięki, Nintendo ;)', F('DejaVuSans-Bold.ttf', 50), wt('Dzięki'), PSB, 0.4)
    return dr


build('PLAYSTATION', scene_hook, lambda: title_scene('PLAYSTATION', 'konsola, która miała nie powstać', PSB, size=100),
      [(scene_deal, 'Sony', 0), (scene_1991, 'Tysiąc', 0), (scene_ken, 'Ken', 0), (scene_1994, 'Tysiąc', 1)])
