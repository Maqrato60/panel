"""Draw My Life: DISCORD. Użycie: python3 discord.py OUT.mp4 discord_voice.mp3 discord_words.json"""
from dml_core import *

BL = (88, 101, 242)


def bubble(dr, x0, y0, x1, y1, t0, col, tail_left=True):
    tx = x0 + 30 if tail_left else x1 - 30
    pts = [(x0, y0), (x1, y0), (x1, y1), (tx + 20, y1), (tx, y1 + 30), (tx - 10 if tail_left else tx - 20, y1), (x0, y1), (x0, y0)]
    dr.fill(pts, t0 + 0.25, col, 0.15)
    dr.line(pts, t0, 0.3, 5)


def scene_hook():
    dr = Drawing()
    hook_text(dr, [('Miałem być…', 76, None)])
    gamepad(dr, W / 2, 560, 1.3, 0.5, BL)
    dr.text((W / 2, 800), 'GRĄ?!', F('DejaVuSans-Bold.ttf', 130), wt('grą'), BL, 0.35)
    return dr


def scene_game():
    dr = Drawing()
    stick(dr, 160, 500, wt('Jason') - 0.1, 1.2)
    dr.text((160, 620), 'Jason Citron', F_LBL, wt('Citron'), INK, 0.35)
    tp = wt('grę') - 0.3
    phone(dr, 400, 300, 220, 360, tp)
    dr.text((510, 440), 'Fates', F('DejaVuSans-Bold.ttf', 38), wt('Fates'), BL, 0.3)
    dr.text((510, 490), 'Forever', F('DejaVuSans-Bold.ttf', 38), wt('Forever'), BL, 0.3)
    ts = wt('sprzedaje') - 0.4
    dr.line([(140, 740), (260, 790), (340, 770), (560, 880)], ts, 0.4, 7, RED)
    dr.line([(520, 885), (560, 880), (545, 845)], ts + 0.4, 0.1, 7, RED)
    dr.text((W / 2, 960), 'nikt nie kupuje', F('DejaVuSans-Bold.ttf', 50), wt('sprzedaje'), RED, 0.4)
    return dr


def scene_chat():
    dr = Drawing()
    th = wt('Ale') - 0.1
    dr.line(circle(W / 2, 500, 120, 180, 360, 30), th, 0.4, 9)
    for x in (W / 2 - 145, W / 2 + 105):
        cup = rect(x, 490, x + 40, 600)
        dr.fill(cup, th + 0.45, BL, 0.15)
        dr.line(cup, th + 0.4, 0.2, 6)
    tc = wt('czat') - 0.3
    bubble(dr, 90, 240, 300, 330, tc, (255, 255, 255))
    bubble(dr, 420, 250, 640, 340, tc + 0.3, BL, tail_left=False)
    dr.text((195, 285), 'gg!', F_LBL, tc + 0.3, INK, 0.2)
    dr.text((530, 295), 'go!', F_LBL, tc + 0.6, (255, 255, 255), 0.2)
    dr.text((W / 2, 760), 'czat głosowy', F('DejaVuSans-Bold.ttf', 64), wt('głosowy'), BL, 0.4, hl=YEL)
    return dr


def scene_2015():
    dr = Drawing()
    year(dr, '2015', wt('Dwa'))
    gamepad(dr, 190, 500, 0.75, wt('Dwa') + 0.2, (120, 120, 130))
    cross_t = wt('zamieniają')
    dr.line([(320, 500), (420, 500)], cross_t, 0.25, 6, GREEN)
    dr.line([(395, 480), (420, 500), (395, 520)], cross_t + 0.25, 0.1, 6, GREEN)
    ta = wt('aplikację') - 0.3
    app = rect(460, 400, 640, 600)
    dr.fill(app, ta + 0.3, BL, 0.2)
    dr.line(app, ta, 0.35, 6)
    bubble(dr, 490, 440, 610, 500, ta + 0.4, (255, 255, 255))
    dr.text((W / 2, 760), 'aplikacja do rozmów', F('DejaVuSans-Bold.ttf', 48), wt('rozmów'), INK, 0.4, hl=YEL)
    return dr


def scene_love():
    dr = Drawing()
    tg = wt('Gracze') - 0.1
    for i, x in enumerate((180, 360, 540)):
        stick(dr, x, 620, tg + i * 0.15, 1.2)
    tl = wt('pokochali') - 0.2
    for i, x in enumerate((180, 360, 540)):
        hp = heart(x, 420, 4.2)
        dr.fill(hp, tl + i * 0.12 + 0.15, RED, 0.12)
        dr.line(hp, tl + i * 0.12, 0.2, 4)
    dr.text((W / 2, 800), 'gracze pokochali', F('DejaVuSans-Bold.ttf', 56), wt('pokochali'), RED, 0.4)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    dr.text((W / 2, 400), '200 mln+', F('DejaVuSans-Bold.ttf', 110), wt('dwieście'), BL, 0.4)
    dr.text((W / 2, 500), 'ludzi miesięcznie', F_LBL, wt('ludzi'), INK, 0.4)
    tp = wt('porażki') - 0.1
    dr.text((190, 720), 'porażka', F('DejaVuSans-Bold.ttf', 50), tp, (120, 120, 120), 0.3)
    dr.line([(330, 720), (430, 720)], tp + 0.35, 0.2, 6, GREEN)
    dr.line([(405, 700), (430, 720), (405, 740)], tp + 0.55, 0.08, 6, GREEN)
    dr.text((540, 720), 'HIT!', F('DejaVuSans-Bold.ttf', 90), wt('hit'), GREEN, 0.3, hl=YEL)
    return dr


build('DISCORD', scene_hook, lambda: title_scene('DISCORD', 'z nieudanej gry', BL, size=110, under=INK),
      [(scene_game, 'Jason', 0), (scene_chat, 'Ale', 0), (scene_2015, 'Dwa', 0), (scene_love, 'Gracze', 0), (scene_today, 'Dziś', 0)])
