"""Szybkie składanie filmów Draw My Life z opisu scen (lista elementów).

Element sceny:
  ('T', tekst, kiedy, y, rozmiar=48, kolor=INK, hl=False, x=W/2)  napis
  ('Y', '1976', kiedy)                                         rok w rogu
  ('D', kiedy)                                                 „DZIŚ” w rogu
  ('M', x, y, kiedy, podpis=None, skala=1.2)                   ludzik
  ('I', ikona, x, y, skala, kiedy, kolor=None)                 rysunek z biblioteki ICONS
  ('A', x0, y, x1, kiedy)                                      zielona strzałka
  ('X', x0, y0, x1, y1, kiedy)                                 czerwone przekreślenie
kiedy: 'słowo' | ('słowo', n) | liczba sekund
"""
from dml_core import *

BROWN = (130, 85, 50)
GRAYC = (200, 200, 205)
WHITE = (255, 255, 255)
BLUE = (50, 110, 210)
ORANGE = (240, 140, 30)


WIN = [0.0, 1e9]   # okno bieżącej sceny: elementy nie zaczynają się tuż przed zmianą kartki


def raw_at(w):
    if isinstance(w, (int, float)):
        return float(w)
    if isinstance(w, tuple):
        return wt(*w)
    return wt(w)


def at(w):
    lead = 1.4 if WIN[0] == 0.0 else 0.9   # haczyk jest krótki - jego puenta musi zostać dłużej na ekranie
    return max(WIN[0] + 0.05, min(raw_at(w), WIN[1] - lead))


def shape(dr, pts, t, col=None, dur=0.35, w=6, lc=INK):
    if col is not None:
        dr.fill(pts, t + dur * 0.8, col, 0.15)
    return dr.line(list(pts) + [pts[0]], t, dur, w, lc)


def box(x, y, w, h):
    return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]


ICONS = {}


def icon(f):
    ICONS[f.__name__[2:]] = f
    return f


@icon
def i_money(dr, x, y, s, t, c): money_bag(dr, x, y, t)
@icon
def i_car(dr, x, y, s, t, c): car(dr, x - 200 * s, y + 40 * s, 400 * s, t, c or RED)
@icon
def i_van(dr, x, y, s, t, c): car(dr, x - 200 * s, y + 50 * s, 400 * s, t, c or BLUE, sport=False)
@icon
def i_phone(dr, x, y, s, t, c): phone(dr, x - 90 * s, y - 160 * s, 180 * s, 320 * s, t)
@icon
def i_globe(dr, x, y, s, t, c): globe(dr, x, y, 110 * s, t)
@icon
def i_gamepad(dr, x, y, s, t, c): gamepad(dr, x, y, s, t, c or (70, 70, 80))
@icon
def i_brick(dr, x, y, s, t, c): brick(dr, x - 100 * s, y - 20 * s, 200 * s, t, c or RED)
@icon
def i_garage(dr, x, y, s, t, c): garage(dr, x - 130 * s, y - 110 * s, 260 * s, 220 * s, t)
@icon
def i_books(dr, x, y, s, t, c): books(dr, x - 90, y + 60, t)


@icon
def i_heart(dr, x, y, s, t, c):
    shape(dr, heart(x, y, 5 * s), t, c or RED, 0.3, 5)


@icon
def i_star(dr, x, y, s, t, c):
    shape(dr, star(x, y, 60 * s), t, c or YEL, 0.3, 5)


@icon
def i_trophy(dr, x, y, s, t, c):
    cup = [(x - 90 * s, y - 100 * s), (x + 90 * s, y - 100 * s), (x + 70 * s, y + 30 * s), (x, y + 60 * s), (x - 70 * s, y + 30 * s)]
    shape(dr, cup, t, c or (245, 200, 60), 0.4)
    dr.line(circle(x - 95 * s, y - 50 * s, 40 * s, 90, 270, 12), t + 0.4, 0.15, 6)
    dr.line(circle(x + 95 * s, y - 50 * s, 40 * s, -90, 90, 12), t + 0.45, 0.15, 6)
    shape(dr, box(x, y + 100 * s, 80 * s, 70 * s), t + 0.5, None, 0.15)


@icon
def i_disc(dr, x, y, s, t, c):
    shape(dr, circle(x, y, 80 * s, n=30), t, c or (215, 225, 235), 0.35, 5)
    dr.line(circle(x, y, 18 * s, n=14), t + 0.35, 0.12, 4)


@icon
def i_bulb(dr, x, y, s, t, c):
    dr.fill(circle(x, y, 70 * s, n=30), t + 0.35, YEL, 0.2)
    dr.line(circle(x, y, 70 * s, 135, 405, 30), t, 0.4, 6)
    shape(dr, box(x, y + 85 * s, 60 * s, 40 * s), t + 0.4, None, 0.15)
    for a in range(-150, -20, 30):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        dr.line([(x + 95 * s * ca, y + 95 * s * sa), (x + 125 * s * ca, y + 125 * s * sa)], t + 0.55, 0.08, 5, (230, 170, 30))


@icon
def i_computer(dr, x, y, s, t, c):
    shape(dr, box(x, y - 30 * s, 220 * s, 150 * s), t, c or (40, 50, 70), 0.4)
    shape(dr, box(x, y - 30 * s, 190 * s, 120 * s), t + 0.4, (160, 210, 240), 0.2, 3)
    shape(dr, box(x, y + 90 * s, 240 * s, 40 * s), t + 0.55, (220, 215, 200), 0.2)


@icon
def i_shoe(dr, x, y, s, t, c):
    pts = [(x - 110 * s, y - 60 * s), (x - 40 * s, y - 60 * s), (x - 20 * s, y - 20 * s), (x + 80 * s, y), (x + 120 * s, y + 30 * s),
           (x + 120 * s, y + 50 * s), (x - 110 * s, y + 50 * s)]
    shape(dr, pts, t, c or WHITE, 0.45)
    dr.line([(x - 110 * s, y + 30 * s), (x + 120 * s, y + 30 * s)], t + 0.45, 0.15, 4)


@icon
def i_burger(dr, x, y, s, t, c):
    shape(dr, circle(x, y - 30 * s, 100 * s, 180, 360, 20), t, (225, 160, 70), 0.3)
    shape(dr, box(x, y + 5 * s, 210 * s, 25 * s), t + 0.3, (90, 160, 60), 0.15)
    shape(dr, box(x, y + 32 * s, 200 * s, 30 * s), t + 0.45, (110, 60, 35), 0.15)
    shape(dr, box(x, y + 65 * s, 200 * s, 30 * s), t + 0.6, (225, 160, 70), 0.15)


@icon
def i_fries(dr, x, y, s, t, c):
    for i in range(6):
        fx = x - 50 * s + i * 20 * s
        shape(dr, [(fx, y - 20 * s), (fx + 12 * s, y - 20 * s), (fx + 12 * s, y - 100 * s - (i % 2) * 20 * s), (fx, y - 100 * s - (i % 2) * 20 * s)],
              t + i * 0.05, (250, 205, 60), 0.1, 3)
    shape(dr, [(x - 70 * s, y - 30 * s), (x + 70 * s, y - 30 * s), (x + 55 * s, y + 80 * s), (x - 55 * s, y + 80 * s)], t + 0.35, c or RED, 0.3)


@icon
def i_cup(dr, x, y, s, t, c):
    shape(dr, [(x - 70 * s, y - 70 * s), (x + 70 * s, y - 70 * s), (x + 55 * s, y + 80 * s), (x - 55 * s, y + 80 * s)], t, c or WHITE, 0.35)
    shape(dr, box(x, y - 80 * s, 160 * s, 20 * s), t + 0.35, (60, 40, 30), 0.15)
    shape(dr, box(x, y + 5 * s, 125 * s, 50 * s), t + 0.5, (0, 112, 74), 0.15, 3)
    for i in range(2):
        dr.line([(x - 20 * s + i * 40 * s, y - 110 * s), (x - 10 * s + i * 40 * s, y - 140 * s), (x - 20 * s + i * 40 * s, y - 170 * s)], t + 0.65, 0.15, 3, (140, 140, 140))


@icon
def i_can(dr, x, y, s, t, c):
    shape(dr, box(x, y, 100 * s, 180 * s), t, c or BLUE, 0.4)
    dr.line(circle(x, y - 90 * s, 50 * s, 0, 360, 20, ry=12 * s), t + 0.4, 0.15, 4)
    shape(dr, box(x, y, 100 * s, 40 * s), t + 0.55, WHITE, 0.15, 3)


@icon
def i_bottle(dr, x, y, s, t, c):
    pts = [(x - 20 * s, y - 130 * s), (x + 20 * s, y - 130 * s), (x + 20 * s, y - 70 * s), (x + 50 * s, y - 30 * s), (x + 50 * s, y + 110 * s),
           (x - 50 * s, y + 110 * s), (x - 50 * s, y - 30 * s), (x - 20 * s, y - 70 * s)]
    shape(dr, pts, t, c or (110, 60, 35), 0.45)
    shape(dr, box(x, y + 40 * s, 100 * s, 50 * s), t + 0.45, WHITE, 0.15, 3)


@icon
def i_box(dr, x, y, s, t, c):
    shape(dr, box(x, y, 200 * s, 140 * s), t, c or (205, 160, 100), 0.4)
    dr.line([(x, y - 70 * s), (x, y + 70 * s)], t + 0.4, 0.1, 3)
    dr.line([(x - 100 * s, y - 20 * s), (x + 100 * s, y - 20 * s)], t + 0.45, 0.1, 3)


@icon
def i_note(dr, x, y, s, t, c):
    col = c or (30, 185, 84)
    dr.fill(circle(x - 50 * s, y + 70 * s, 28 * s, n=16), t + 0.1, col, 0.15)
    dr.fill(circle(x + 50 * s, y + 50 * s, 28 * s, n=16), t + 0.2, col, 0.15)
    dr.line([(x - 25 * s, y + 70 * s), (x - 25 * s, y - 70 * s), (x + 75 * s, y - 90 * s), (x + 75 * s, y + 50 * s)], t + 0.3, 0.35, 8)


@icon
def i_chat(dr, x, y, s, t, c):
    pts = [(x - 110 * s, y - 60 * s), (x + 110 * s, y - 60 * s), (x + 110 * s, y + 40 * s), (x - 40 * s, y + 40 * s), (x - 70 * s, y + 80 * s),
           (x - 70 * s, y + 40 * s), (x - 110 * s, y + 40 * s)]
    shape(dr, pts, t, c or WHITE, 0.35, 5)
    for i in range(3):
        dr.fill(circle(x - 45 * s + i * 45 * s, y - 10 * s, 9 * s, n=10), t + 0.4 + i * 0.08, INK, 0.08)


@icon
def i_camera(dr, x, y, s, t, c):
    shape(dr, box(x, y, 200 * s, 130 * s), t, c or (60, 60, 70), 0.4)
    shape(dr, circle(x, y, 42 * s, n=20), t + 0.4, (150, 190, 230), 0.2, 5)
    shape(dr, box(x - 60 * s, y - 80 * s, 50 * s, 30 * s), t + 0.55, c or (60, 60, 70), 0.1)
    dr.fill(circle(x + 75 * s, y - 45 * s, 9 * s, n=10), t + 0.6, RED, 0.1)


@icon
def i_house(dr, x, y, s, t, c):
    shape(dr, box(x, y + 40 * s, 200 * s, 140 * s), t, c or (240, 230, 210), 0.35)
    shape(dr, [(x - 120 * s, y - 30 * s), (x, y - 130 * s), (x + 120 * s, y - 30 * s)], t + 0.35, RED, 0.3)
    shape(dr, box(x, y + 75 * s, 50 * s, 70 * s), t + 0.6, BROWN, 0.15)


@icon
def i_matches(dr, x, y, s, t, c):
    shape(dr, box(x, y + 40 * s, 200 * s, 90 * s), t, c or (230, 200, 60), 0.35)
    for i in range(4):
        mx = x - 60 * s + i * 40 * s
        dr.line([(mx, y + 10 * s), (mx + 10 * s, y - 110 * s)], t + 0.35 + i * 0.08, 0.1, 6, (220, 190, 140))
        dr.fill(circle(mx + 10 * s, y - 115 * s, 11 * s, n=10), t + 0.45 + i * 0.08, RED, 0.08)


@icon
def i_loom(dr, x, y, s, t, c):
    shape(dr, box(x, y, 240 * s, 180 * s), t, None, 0.4, 7)
    for i in range(9):
        xx = x - 100 * s + i * 25 * s
        dr.line([(xx, y - 80 * s), (xx, y + 80 * s)], t + 0.4 + i * 0.03, 0.1, 2, BLUE)
    for i in range(5):
        yy = y - 60 * s + i * 30 * s
        dr.line([(x - 110 * s, yy), (x + 110 * s, yy)], t + 0.7 + i * 0.05, 0.12, 3, RED)


@icon
def i_pot(dr, x, y, s, t, c):
    shape(dr, [(x - 100 * s, y - 40 * s), (x + 100 * s, y - 40 * s), (x + 90 * s, y + 80 * s), (x - 90 * s, y + 80 * s)], t, c or GRAYC, 0.4)
    shape(dr, circle(x, y - 40 * s, 105 * s, 180, 360, 20), t + 0.4, (170, 170, 175), 0.25)
    dr.line([(x - 15 * s, y - 145 * s), (x + 15 * s, y - 145 * s)], t + 0.6, 0.08, 8)


@icon
def i_bug(dr, x, y, s, t, c):
    shape(dr, circle(x, y + 10 * s, 55 * s, n=24, ry=70 * s), t, c or (60, 150, 70), 0.35)
    shape(dr, circle(x, y - 75 * s, 28 * s, n=16), t + 0.35, INK, 0.15)
    for k in (-1, 1):
        for i in range(3):
            yy = y - 20 * s + i * 35 * s
            dr.line([(x + k * 50 * s, yy), (x + k * 95 * s, yy - 20 * s)], t + 0.5 + i * 0.05, 0.08, 4)
        dr.line([(x + k * 12 * s, y - 100 * s), (x + k * 40 * s, y - 140 * s)], t + 0.7, 0.08, 4)
    dr.line([(x, y - 55 * s), (x, y + 80 * s)], t + 0.75, 0.1, 3)


@icon
def i_handheld(dr, x, y, s, t, c):
    shape(dr, box(x, y, 150 * s, 240 * s), t, c or GRAYC, 0.4)
    shape(dr, box(x, y - 50 * s, 110 * s, 90 * s), t + 0.4, (150, 190, 90), 0.2, 4)
    dr.line([(x - 50 * s, y + 60 * s), (x - 20 * s, y + 60 * s)], t + 0.6, 0.06, 6)
    dr.line([(x - 35 * s, y + 45 * s), (x - 35 * s, y + 75 * s)], t + 0.65, 0.06, 6)
    dr.fill(circle(x + 40 * s, y + 60 * s, 11 * s, n=10), t + 0.7, RED, 0.08)


@icon
def i_cable(dr, x, y, s, t, c):
    pts = [(x - 160 * s + i * 8 * s, y + 25 * s * math.sin(i / 3)) for i in range(41)]
    dr.line(pts, t, 0.6, 7, c or (70, 70, 80))


@icon
def i_bolt(dr, x, y, s, t, c):
    shape(dr, [(x + 20 * s, y - 110 * s), (x - 60 * s, y + 10 * s), (x - 5 * s, y + 10 * s), (x - 25 * s, y + 110 * s), (x + 60 * s, y - 20 * s),
               (x + 5 * s, y - 20 * s)], t, c or YEL, 0.4)


@icon
def i_flag(dr, x, y, s, t, c):
    """c = (kolor_tła, kolor_krzyża) dla krzyża skandynawskiego albo lista pasów."""
    w, h = 240 * s, 160 * s
    if isinstance(c, list):
        for i, col in enumerate(c):
            hh = h / len(c)
            dr.fill(box(x, y - h / 2 + hh * (i + 0.5), w, hh), t + 0.2 + i * 0.1, col, 0.15)
    elif isinstance(c[0], int):
        dr.fill(box(x, y, w, h), t + 0.2, c, 0.2)
    else:
        bg, cr = c
        dr.fill(box(x, y, w, h), t + 0.2, bg, 0.2)
        dr.fill(box(x - w * 0.15, y, w * 0.12, h), t + 0.4, cr, 0.12)
        dr.fill(box(x, y, w, h * 0.18), t + 0.5, cr, 0.12)
    shape(dr, box(x, y, w, h), t, None, 0.35, 5)


@icon
def i_swoosh(dr, x, y, s, t, c):
    pts = [(x - 120 * s, y - 10 * s), (x - 90 * s, y + 40 * s), (x - 40 * s, y + 45 * s), (x + 130 * s, y - 50 * s), (x - 30 * s, y + 20 * s),
           (x - 80 * s, y + 15 * s), (x - 120 * s, y - 10 * s)]
    dr.fill(pts, t + 0.35, c or INK, 0.2)
    dr.line(pts, t, 0.4, 4)


@icon
def i_doc(dr, x, y, s, t, c):
    shape(dr, box(x, y, 170 * s, 220 * s), t, c or (255, 252, 240), 0.35, 5)
    for i in range(5):
        dr.line([(x - 60 * s, y - 70 * s + i * 32 * s), (x + 60 * s - (i % 2) * 30 * s, y - 70 * s + i * 32 * s)], t + 0.4 + i * 0.06, 0.08, 3, (130, 130, 130))


@icon
def i_logo4(dr, x, y, s, t, c):
    cols = c or [(242, 80, 34), (127, 186, 0), (0, 164, 239), (255, 185, 0)]
    for i, col in enumerate(cols):
        dr.fill(box(x - 42 * s + (i % 2) * 84 * s, y - 42 * s + (i // 2) * 84 * s, 76 * s, 76 * s), t + i * 0.1, col, 0.15)


@icon
def i_radio(dr, x, y, s, t, c):
    shape(dr, box(x, y, 220 * s, 140 * s), t, c or (150, 90, 60), 0.4)
    shape(dr, circle(x - 50 * s, y + 10 * s, 45 * s, n=20), t + 0.4, (230, 220, 200), 0.2, 4)
    shape(dr, box(x + 55 * s, y - 25 * s, 80 * s, 30 * s), t + 0.55, (250, 240, 200), 0.15, 3)
    dr.line([(x + 60 * s, y - 70 * s), (x + 110 * s, y - 150 * s)], t + 0.65, 0.12, 4)


@icon
def i_tape(dr, x, y, s, t, c):
    shape(dr, box(x, y, 230 * s, 140 * s), t, c or (60, 60, 70), 0.4)
    for k in (-1, 1):
        shape(dr, circle(x + k * 50 * s, y - 10 * s, 30 * s, n=16), t + 0.4, WHITE, 0.15, 4)
    shape(dr, box(x, y + 45 * s, 140 * s, 30 * s), t + 0.6, (200, 180, 150), 0.12, 3)


@icon
def i_bubbles(dr, x, y, s, t, c):
    shape(dr, box(x, y, 240 * s, 170 * s), t, (220, 235, 245), 0.35, 4)
    for i in range(4):
        for j in range(3):
            dr.line(circle(x - 85 * s + i * 57 * s, y - 50 * s + j * 50 * s, 20 * s, n=14), t + 0.35 + (i + j * 4) * 0.03, 0.08, 3, (90, 140, 190))


@icon
def i_roll(dr, x, y, s, t, c):
    col = c or (230, 210, 170)
    shape(dr, box(x - 20 * s, y, 180 * s, 200 * s), t, col, 0.35)
    shape(dr, circle(x + 80 * s, y, 35 * s, 0, 360, 16, ry=100 * s), t + 0.35, col, 0.2)
    for i in range(3):
        dr.line(circle(x - 60 * s + i * 40 * s, y - 40 * s + i * 30 * s, 14 * s, n=10), t + 0.5 + i * 0.05, 0.08, 3, (150, 110, 70))


@icon
def i_clay(dr, x, y, s, t, c):
    for i, (dx, dy, col) in enumerate(((-70, 20, (230, 60, 60)), (10, -10, (60, 120, 220)), (85, 25, (250, 200, 40)), (5, 60, (80, 180, 90)))):
        pts = [(x + dx * s + 45 * s * math.cos(a / 8 * 2 * math.pi) * (1 + 0.15 * math.sin(a * 1.7)),
                y + dy * s + 35 * s * math.sin(a / 8 * 2 * math.pi)) for a in range(8)]
        shape(dr, pts, t + i * 0.15, col, 0.2, 4)


@icon
def i_pirate(dr, x, y, s, t, c):
    dr.line([(x - 110 * s, y - 120 * s), (x - 110 * s, y + 140 * s)], t, 0.2, 7, BROWN)
    shape(dr, [(x - 110 * s, y - 120 * s), (x + 110 * s, y - 120 * s), (x + 110 * s, y + 20 * s), (x - 110 * s, y + 20 * s)], t + 0.2, INK, 0.3)
    dr.line([(x - 40 * s, y - 90 * s), (x + 40 * s, y - 10 * s)], t + 0.55, 0.1, 8, WHITE)
    dr.line([(x + 40 * s, y - 90 * s), (x - 40 * s, y - 10 * s)], t + 0.65, 0.1, 8, WHITE)
    dr.fill(circle(x, y - 70 * s, 24 * s, n=12), t + 0.75, WHITE, 0.1)


@icon
def i_bird(dr, x, y, s, t, c):
    col = c or (29, 161, 242)
    shape(dr, circle(x, y, 70 * s, n=24, ry=55 * s), t, col, 0.35, 5)
    shape(dr, circle(x + 60 * s, y - 50 * s, 32 * s, n=16), t + 0.35, col, 0.15, 5)
    shape(dr, [(x + 88 * s, y - 55 * s), (x + 120 * s, y - 45 * s), (x + 88 * s, y - 38 * s)], t + 0.5, ORANGE, 0.1, 4)
    shape(dr, [(x - 20 * s, y - 10 * s), (x - 90 * s, y - 60 * s), (x - 40 * s, y + 25 * s)], t + 0.6, col, 0.15, 4)
    dr.fill(circle(x + 68 * s, y - 58 * s, 5 * s, n=8), t + 0.7, INK, 0.05)


@icon
def i_plane(dr, x, y, s, t, c):
    shape(dr, [(x - 130 * s, y), (x + 110 * s, y - 15 * s), (x + 140 * s, y), (x + 110 * s, y + 15 * s)], t, c or WHITE, 0.3, 5)
    shape(dr, [(x - 10 * s, y), (x + 30 * s, y - 80 * s), (x + 50 * s, y - 80 * s), (x + 40 * s, y)], t + 0.3, c or WHITE, 0.15, 5)
    shape(dr, [(x - 110 * s, y), (x - 130 * s, y - 50 * s), (x - 110 * s, y - 50 * s), (x - 90 * s, y)], t + 0.45, c or WHITE, 0.1, 5)


@icon
def i_robot(dr, x, y, s, t, c):
    col = c or (220, 40, 40)
    shape(dr, box(x, y - 60 * s, 120 * s, 110 * s), t, col, 0.3)
    for k in (-1, 1):
        dr.fill(box(x + k * 28 * s, y - 70 * s, 22 * s, 22 * s), t + 0.35, WHITE, 0.1)
    dr.line([(x - 25 * s, y - 30 * s), (x + 25 * s, y - 30 * s)], t + 0.4, 0.1, 4, WHITE)
    shape(dr, box(x, y + 70 * s, 150 * s, 140 * s), t + 0.45, (60, 60, 70), 0.3)
    dr.line([(x, y - 115 * s), (x, y - 150 * s)], t + 0.7, 0.08, 4)


@icon
def i_mixer(dr, x, y, s, t, c):
    shape(dr, box(x, y + 100 * s, 150 * s, 40 * s), t, c or (180, 190, 200), 0.25)
    shape(dr, box(x - 55 * s, y - 10 * s, 40 * s, 190 * s), t + 0.25, c or (180, 190, 200), 0.25)
    shape(dr, box(x, y - 120 * s, 160 * s, 50 * s), t + 0.45, c or (180, 190, 200), 0.2)
    shape(dr, [(x - 5 * s, y - 40 * s), (x + 65 * s, y - 40 * s), (x + 55 * s, y + 70 * s), (x + 5 * s, y + 70 * s)], t + 0.6, (240, 240, 245), 0.2, 4)
    dr.line([(x + 30 * s, y - 95 * s), (x + 30 * s, y + 40 * s)], t + 0.75, 0.1, 4)


@icon
def i_mic(dr, x, y, s, t, c):
    shape(dr, circle(x, y - 60 * s, 45 * s, n=20, ry=70 * s), t, c or (60, 60, 70), 0.3)
    dr.line(circle(x, y - 20 * s, 70 * s, 0, 180, 16), t + 0.3, 0.2, 5)
    dr.line([(x, y + 50 * s), (x, y + 110 * s)], t + 0.5, 0.08, 6)
    dr.line([(x - 50 * s, y + 110 * s), (x + 50 * s, y + 110 * s)], t + 0.58, 0.08, 6)


@icon
def i_chart(dr, x, y, s, t, c):
    dr.line([(x - 140 * s, y - 110 * s), (x - 140 * s, y + 90 * s), (x + 140 * s, y + 90 * s)], t, 0.3, 5)
    dr.line([(x - 130 * s, y + 70 * s), (x - 60 * s, y + 40 * s), (x, y + 50 * s), (x + 60 * s, y - 20 * s), (x + 130 * s, y - 100 * s)], t + 0.3, 0.45, 7, c or GREEN)
    dr.line([(x + 100 * s, y - 100 * s), (x + 130 * s, y - 100 * s), (x + 128 * s, y - 70 * s)], t + 0.75, 0.1, 7, c or GREEN)


@icon
def i_chartdown(dr, x, y, s, t, c):
    dr.line([(x - 140 * s, y - 110 * s), (x - 140 * s, y + 90 * s), (x + 140 * s, y + 90 * s)], t, 0.3, 5)
    dr.line([(x - 130 * s, y - 90 * s), (x - 60 * s, y - 50 * s), (x, y - 60 * s), (x + 60 * s, y + 20 * s), (x + 130 * s, y + 70 * s)], t + 0.3, 0.45, 7, RED)


@icon
def i_factory(dr, x, y, s, t, c):
    pts = [(x - 130 * s, y + 80 * s), (x - 130 * s, y - 20 * s), (x - 60 * s, y - 60 * s), (x - 60 * s, y - 20 * s), (x + 10 * s, y - 60 * s),
           (x + 10 * s, y - 20 * s), (x + 80 * s, y - 60 * s), (x + 80 * s, y - 140 * s), (x + 120 * s, y - 140 * s), (x + 120 * s, y + 80 * s)]
    shape(dr, pts, t, c or (200, 190, 180), 0.5)
    for i in range(3):
        dr.line(circle(x + 100 * s + i * 20 * s, y - 170 * s - i * 25 * s, 14 * s + i * 4 * s, n=12), t + 0.5 + i * 0.1, 0.12, 3, (140, 140, 140))


@icon
def i_beans(dr, x, y, s, t, c):
    for i, (dx, dy) in enumerate(((-60, -20), (0, 10), (60, -15), (-30, 50), (35, 55))):
        pts = circle(x + dx * s, y + dy * s, 28 * s, n=16, ry=20 * s)
        shape(dr, pts, t + i * 0.1, (110, 70, 40), 0.15, 3)
        dr.line([(x + dx * s - 18 * s, y + dy * s), (x + dx * s + 18 * s, y + dy * s)], t + i * 0.1 + 0.15, 0.06, 2, (60, 35, 20))


@icon
def i_headset(dr, x, y, s, t, c):
    dr.line(circle(x, y, 100 * s, 180, 360, 24), t, 0.35, 9)
    for k in (-1, 1):
        shape(dr, box(x + k * 100 * s, y + 25 * s, 40 * s, 90 * s), t + 0.35, c or (145, 70, 255), 0.15)


@icon
def i_apple(dr, x, y, s, t, c):
    pts = [(x + 80 * s * math.sin(a / 24 * 2 * math.pi) * (1 - 0.15 * math.cos(a / 24 * 2 * math.pi)),
            y - 80 * s * math.cos(a / 24 * 2 * math.pi) * (0.85 if a in (0, 24) else 1)) for a in range(24)]
    shape(dr, pts, t, c or (210, 50, 40), 0.4)
    dr.line([(x, y - 70 * s), (x + 10 * s, y - 110 * s)], t + 0.4, 0.1, 5, BROWN)
    shape(dr, circle(x + 35 * s, y - 105 * s, 22 * s, n=12, ry=11 * s), t + 0.5, GREEN, 0.1, 3)


@icon
def i_ball(dr, x, y, s, t, c):
    shape(dr, circle(x, y, 80 * s, n=30), t, c or (250, 250, 250), 0.35, 5)
    dr.line(circle(x, y, 80 * s, 200, 340, 16), t + 0.35, 0.2, 4)


@icon
def i_tv(dr, x, y, s, t, c):
    shape(dr, box(x, y, 240 * s, 160 * s), t, c or (40, 40, 50), 0.4)
    shape(dr, box(x, y, 210 * s, 130 * s), t + 0.4, (150, 80, 240), 0.15, 3)
    shape(dr, [(x - 25 * s, y - 25 * s), (x - 25 * s, y + 25 * s), (x + 30 * s, y)], t + 0.55, WHITE, 0.12, 3)


@icon
def i_calendar(dr, x, y, s, t, c):
    shape(dr, box(x, y, 200 * s, 190 * s), t, WHITE, 0.35, 5)
    shape(dr, box(x, y - 75 * s, 200 * s, 40 * s), t + 0.35, c or RED, 0.15, 5)
    for i in range(3):
        for j in range(3):
            dr.line(rect(x - 70 * s + i * 50 * s, y - 30 * s + j * 40 * s, x - 45 * s + i * 50 * s, y - 10 * s + j * 40 * s), t + 0.5 + (i + j) * 0.04, 0.05, 2)


@icon
def i_greenhouse(dr, x, y, s, t, c):
    shape(dr, [(x - 130 * s, y + 70 * s), (x - 130 * s, y - 20 * s), (x, y - 110 * s), (x + 130 * s, y - 20 * s), (x + 130 * s, y + 70 * s)], t, (210, 235, 245), 0.45)
    for i in range(3):
        dr.line([(x - 65 * s + i * 65 * s, y + 70 * s), (x - 65 * s + i * 65 * s, y - 60 * s + abs(i - 1) * 45 * s)], t + 0.45 + i * 0.05, 0.08, 3)
    for i in range(4):
        dr.line([(x - 100 * s + i * 65 * s, y + 70 * s), (x - 100 * s + i * 65 * s, y + 35 * s)], t + 0.65, 0.08, 6, GREEN)


@icon
def i_soot(dr, x, y, s, t, c):
    for i, (dx, dy, r) in enumerate(((-50, 0, 45), (10, -30, 55), (60, 10, 40), (0, 30, 40))):
        dr.fill(circle(x + dx * s, y + dy * s, r * s, n=16), t + i * 0.1, (70, 70, 70), 0.15)


# ---- ikony serii 4 ----
@icon
def i_pizza(dr, x, y, s, t, c):
    shape(dr, circle(x, y, 100 * s, n=36), t, (230, 170, 80), 0.35, 5)
    dr.fill(circle(x, y, 80 * s, n=30), t + 0.35, (215, 70, 50), 0.2)
    for a, r in ((30, 40), (150, 45), (260, 35), (330, 60)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        dr.fill(circle(x + r * s * ca, y + r * s * sa, 12 * s, n=10), t + 0.55, (250, 220, 120), 0.1)


@icon
def i_slice(dr, x, y, s, t, c):
    shape(dr, [(x - 80 * s, y - 70 * s), (x + 80 * s, y - 70 * s), (x, y + 100 * s)], t, (215, 70, 50), 0.35, 5)
    shape(dr, box(x, y - 80 * s, 170 * s, 25 * s), t + 0.35, (230, 170, 80), 0.15)


@icon
def i_horse(dr, x, y, s, t, c):
    shape(dr, box(x, y, 170 * s, 230 * s), t, c or (250, 215, 70), 0.3)
    pts = [(x - 40 * s, y + 80 * s), (x - 30 * s, y), (x - 50 * s, y - 40 * s), (x - 10 * s, y - 90 * s), (x + 40 * s, y - 70 * s),
           (x + 30 * s, y - 40 * s), (x + 10 * s, y - 40 * s), (x + 30 * s, y + 10 * s), (x + 40 * s, y + 80 * s)]
    dr.line(pts, t + 0.3, 0.45, 9, INK)


@icon
def i_cube(dr, x, y, s, t, c):
    cols = [RED, (250, 215, 70), BLUE, GREEN, (240, 140, 30), WHITE, BLUE, RED, GREEN]
    for i in range(9):
        cx, cy = x + (i % 3 - 1) * 60 * s, y + (i // 3 - 1) * 60 * s
        shape(dr, box(cx, cy, 56 * s, 56 * s), t + i * 0.05, cols[i], 0.1, 4)


@icon
def i_spring(dr, x, y, s, t, c):
    pts = []
    for i in range(80):
        a = i / 80 * math.pi * 14
        pts.append((x + 70 * s * math.cos(a), y - 90 * s + i * 2.3 * s + 14 * s * math.sin(a)))
    dr.line(pts, t, 0.6, 5, c or (160, 160, 170))


@icon
def i_tetro(dr, x, y, s, t, c):
    blocks = [((0, 0), (1, 0), (2, 0), (1, -1), (170, 80, 200)), ((-2, 1), (-1, 1), (-1, 2), (-2, 2), (250, 215, 70)),
              ((1, 1), (2, 1), (3, 1), (3, 2), BLUE)]
    k = 0
    for b in blocks:
        for (bx, by) in b[:4]:
            shape(dr, box(x + (bx - 0.5) * 50 * s, y + by * 50 * s, 48 * s, 48 * s), t + k * 0.04, b[4], 0.08, 4)
            k += 1


@icon
def i_pacman(dr, x, y, s, t, c):
    pts = [(x, y)] + circle(x, y, 90 * s, 35, 325, 30)
    shape(dr, pts, t, c or (250, 215, 70), 0.4, 5)
    dr.fill(circle(x + 10 * s, y - 45 * s, 10 * s, n=10), t + 0.45, INK, 0.1)


@icon
def i_ghost(dr, x, y, s, t, c):
    pts = circle(x, y - 20 * s, 70 * s, 180, 360, 16) + [(x + 70 * s, y + 70 * s), (x + 35 * s, y + 45 * s), (x, y + 70 * s),
                                                       (x - 35 * s, y + 45 * s), (x - 70 * s, y + 70 * s)]
    shape(dr, pts, t, c or RED, 0.4, 5)
    for dx in (-25, 25):
        dr.fill(circle(x + dx * s, y - 25 * s, 14 * s, n=10), t + 0.45, WHITE, 0.1)


@icon
def i_drum(dr, x, y, s, t, c):
    shape(dr, circle(x - 10 * s, y - 20 * s, 75 * s, n=24, ry=60 * s), t, (205, 130, 50), 0.35, 5)
    shape(dr, [(x + 40 * s, y + 20 * s), (x + 100 * s, y + 90 * s), (x + 80 * s, y + 105 * s), (x + 25 * s, y + 35 * s)], t + 0.35,
          WHITE, 0.15, 4)


@icon
def i_watch(dr, x, y, s, t, c):
    shape(dr, box(x, y - 110 * s, 60 * s, 80 * s), t, c or (60, 60, 70), 0.15)
    shape(dr, box(x, y + 110 * s, 60 * s, 80 * s), t + 0.15, c or (60, 60, 70), 0.15)
    shape(dr, circle(x, y, 75 * s, n=30), t + 0.3, (245, 200, 60), 0.3, 6)
    dr.line([(x, y), (x, y - 45 * s)], t + 0.6, 0.12, 5)
    dr.line([(x, y), (x + 35 * s, y + 10 * s)], t + 0.7, 0.12, 5)


@icon
def i_bag(dr, x, y, s, t, c):
    dr.line(circle(x, y - 60 * s, 55 * s, 180, 360, 16), t, 0.2, 7)
    shape(dr, [(x - 110 * s, y - 60 * s), (x + 110 * s, y - 60 * s), (x + 90 * s, y + 90 * s), (x - 90 * s, y + 90 * s)], t + 0.2,
          c or (130, 85, 50), 0.35)


@icon
def i_trunk(dr, x, y, s, t, c):
    shape(dr, box(x, y, 240 * s, 150 * s), t, c or (130, 85, 50), 0.4)
    for dx in (-70, 70):
        dr.line([(x + dx * s, y - 75 * s), (x + dx * s, y + 75 * s)], t + 0.4, 0.12, 5)
    shape(dr, box(x, y - 85 * s, 70 * s, 20 * s), t + 0.55, (245, 200, 60), 0.1)


@icon
def i_jeans(dr, x, y, s, t, c):
    pts = [(x - 80 * s, y - 110 * s), (x + 80 * s, y - 110 * s), (x + 95 * s, y + 120 * s), (x + 20 * s, y + 120 * s), (x, y - 20 * s),
           (x - 20 * s, y + 120 * s), (x - 95 * s, y + 120 * s)]
    shape(dr, pts, t, c or (50, 90, 160), 0.45)
    for dx in (-50, 50):
        dr.fill(circle(x + dx * s, y - 80 * s, 7 * s, n=8), t + 0.5, (245, 200, 60), 0.1)


@icon
def i_sticky(dr, x, y, s, t, c):
    shape(dr, box(x, y, 170 * s, 170 * s), t, c or (250, 225, 90), 0.35)
    for i in range(3):
        dr.line([(x - 55 * s, y - 35 * s + i * 35 * s), (x + 55 * s, y - 35 * s + i * 35 * s)], t + 0.4 + i * 0.08, 0.12, 4,
                (90, 90, 100))


@icon
def i_burr(dr, x, y, s, t, c):
    dr.fill(circle(x, y, 55 * s, n=24), t + 0.2, (140, 100, 60), 0.2)
    for a in range(0, 360, 24):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        dr.line([(x + 50 * s * ca, y + 50 * s * sa), (x + 85 * s * ca, y + 85 * s * sa), (x + 80 * s * ca + 10 * s * sa,
                 y + 80 * s * sa - 10 * s * ca)], t + a / 900, 0.08, 4, (100, 70, 40))


@icon
def i_microwave(dr, x, y, s, t, c):
    shape(dr, box(x, y, 260 * s, 160 * s), t, c or (230, 230, 235), 0.4)
    shape(dr, box(x - 30 * s, y, 170 * s, 120 * s), t + 0.4, (60, 60, 70), 0.2)
    for i in range(3):
        dr.fill(circle(x + 95 * s, y - 40 * s + i * 40 * s, 10 * s, n=10), t + 0.6 + i * 0.05, INK, 0.08)


@icon
def i_tube(dr, x, y, s, t, c):
    shape(dr, [(x - 110 * s, y - 40 * s), (x + 60 * s, y - 30 * s), (x + 60 * s, y + 30 * s), (x - 110 * s, y + 40 * s)], t,
          c or (240, 240, 245), 0.35)
    shape(dr, [(x + 60 * s, y - 20 * s), (x + 130 * s, y - 8 * s), (x + 130 * s, y + 8 * s), (x + 60 * s, y + 20 * s)], t + 0.35,
          RED, 0.15)
    dr.fill(circle(x + 140 * s, y + 25 * s, 9 * s, n=10), t + 0.55, (180, 220, 240), 0.15)


@icon
def i_lolly(dr, x, y, s, t, c):
    dr.line([(x, y + 30 * s), (x, y + 170 * s)], t, 0.2, 8, (230, 230, 235))
    shape(dr, circle(x, y - 30 * s, 70 * s, n=30), t + 0.2, c or RED, 0.3, 5)
    dr.line([(x + 50 * s * math.cos(a / 4) * (1 - a / 60), y - 30 * s + 50 * s * math.sin(a / 4) * (1 - a / 60)) for a in range(60)],
            t + 0.5, 0.3, 4, WHITE)


@icon
def i_bear(dr, x, y, s, t, c):
    col = c or (240, 160, 40)
    for dx in (-35, 35):
        shape(dr, circle(x + dx * s, y - 85 * s, 20 * s, n=12), t, col, 0.1, 4)
    shape(dr, circle(x, y - 50 * s, 45 * s, n=20), t + 0.15, col, 0.2, 4)
    shape(dr, circle(x, y + 45 * s, 60 * s, n=24, ry=70 * s), t + 0.35, col, 0.25, 4)


@icon
def i_candy(dr, x, y, s, t, c):
    cols = [RED, (250, 215, 70), BLUE, GREEN, (240, 140, 30), (130, 85, 50)]
    for i, (dx, dy) in enumerate(((-70, -30), (10, -50), (80, -20), (-40, 45), (40, 40), (-110, 40))):
        shape(dr, circle(x + dx * s, y + dy * s, 38 * s, n=18, ry=30 * s), t + i * 0.08, cols[i], 0.12, 4)
        dr.text((x + dx * s, y + dy * s), 'm', F('DejaVuSans-Bold.ttf', int(36 * s)), t + 0.5 + i * 0.03, WHITE, 0.1)


@icon
def i_cereal(dr, x, y, s, t, c):
    shape(dr, box(x, y, 170 * s, 240 * s), t, c or RED, 0.4)
    dr.fill(circle(x, y + 20 * s, 55 * s, n=20, ry=40 * s), t + 0.4, WHITE, 0.15)
    for dx, dy in ((-20, 10), (15, 20), (0, 35), (25, 5)):
        dr.fill(circle(x + dx * s, y + dy * s, 12 * s, n=10), t + 0.55, (240, 190, 80), 0.08)


@icon
def i_jar(dr, x, y, s, t, c):
    shape(dr, box(x, y - 100 * s, 150 * s, 40 * s), t, WHITE, 0.15)
    shape(dr, [(x - 85 * s, y - 80 * s), (x + 85 * s, y - 80 * s), (x + 85 * s, y + 110 * s), (x - 85 * s, y + 110 * s)], t + 0.15,
          c or (110, 60, 35), 0.35)
    shape(dr, box(x, y + 15 * s, 170 * s, 70 * s), t + 0.5, WHITE, 0.15, 3)


@icon
def i_cat(dr, x, y, s, t, c):
    shape(dr, [(x - 90 * s, y - 20 * s), (x - 75 * s, y - 110 * s), (x - 30 * s, y - 65 * s), (x + 30 * s, y - 65 * s),
               (x + 75 * s, y - 110 * s), (x + 90 * s, y - 20 * s), (x + 80 * s, y + 50 * s), (x - 80 * s, y + 50 * s)], t,
          WHITE, 0.45, 5)
    for dx in (-35, 35):
        dr.fill(circle(x + dx * s, y - 5 * s, 9 * s, ry=13 * s, n=10), t + 0.5, INK, 0.1)
    dr.fill(circle(x, y + 15 * s, 8 * s, n=8), t + 0.6, (250, 215, 70), 0.1)
    shape(dr, [(x + 45 * s, y - 70 * s), (x + 95 * s, y - 100 * s), (x + 95 * s, y - 50 * s)], t + 0.65, c or RED, 0.15, 3)


@icon
def i_mouse(dr, x, y, s, t, c):
    for dx in (-75, 75):
        dr.fill(circle(x + dx * s, y - 70 * s, 45 * s, n=20), t + 0.1, INK, 0.2)
    dr.fill(circle(x, y + 10 * s, 75 * s, n=28), t + 0.3, INK, 0.25)
    dr.fill(circle(x, y + 30 * s, 50 * s, n=20, ry=45 * s), t + 0.55, (245, 215, 180), 0.15)


@icon
def i_rabbit(dr, x, y, s, t, c):
    for dx in (-30, 30):
        shape(dr, circle(x + dx * s, y - 90 * s, 18 * s, n=14, ry=60 * s), t, INK, 0.15, 3)
    dr.fill(circle(x, y + 10 * s, 65 * s, n=26), t + 0.3, INK, 0.25)
    dr.fill(circle(x, y + 30 * s, 40 * s, n=18, ry=30 * s), t + 0.55, (245, 215, 180), 0.15)


@icon
def i_chip(dr, x, y, s, t, c):
    shape(dr, box(x, y, 180 * s, 180 * s), t, c or (40, 50, 60), 0.35)
    shape(dr, box(x, y, 90 * s, 90 * s), t + 0.35, (118, 185, 0), 0.2)
    for i in range(5):
        o = (i - 2) * 32 * s
        for (ax, ay, bx, by) in ((x + o, y - 90 * s, x + o, y - 120 * s), (x + o, y + 90 * s, x + o, y + 120 * s),
                                 (x - 90 * s, y + o, x - 120 * s, y + o), (x + 90 * s, y + o, x + 120 * s, y + o)):
            dr.line([(ax, ay), (bx, by)], t + 0.5 + i * 0.03, 0.06, 4, (170, 170, 180))


@icon
def i_bed(dr, x, y, s, t, c):
    shape(dr, box(x, y, 260 * s, 70 * s), t, c or (120, 170, 230), 0.4)
    for i in range(4):
        dr.line([(x - 100 * s + i * 65 * s, y - 30 * s), (x - 100 * s + i * 65 * s, y + 30 * s)], t + 0.4 + i * 0.05, 0.08, 3)
    shape(dr, box(x - 90 * s, y - 55 * s, 70 * s, 35 * s), t + 0.6, WHITE, 0.12, 4)


@icon
def i_owl(dr, x, y, s, t, c):
    col = c or (88, 204, 2)
    shape(dr, circle(x, y, 95 * s, n=30, ry=110 * s), t, col, 0.4, 5)
    for dx in (-38, 38):
        dr.fill(circle(x + dx * s, y - 30 * s, 30 * s, n=16), t + 0.4, WHITE, 0.15)
        dr.fill(circle(x + dx * s, y - 25 * s, 13 * s, n=10), t + 0.5, INK, 0.1)
    shape(dr, [(x - 14 * s, y + 5 * s), (x + 14 * s, y + 5 * s), (x, y + 28 * s)], t + 0.6, (250, 165, 0), 0.1, 3)


@icon
def i_ring(dr, x, y, s, t, c):
    dr.line(circle(x, y, 90 * s, n=36), t, 0.35, 16, c or (150, 150, 160))
    dr.line(circle(x, y, 60 * s, n=30), t + 0.35, 0.25, 4, (110, 110, 120))


@icon
def i_controller(dr, x, y, s, t, c):
    gamepad(dr, x, y, s, t, c or (16, 124, 16))


@icon
def i_zombie(dr, x, y, s, t, c):
    stick(dr, x, y, t, s, (90, 160, 70))
    dr.line([(x - 10 * s, y - 20 * s), (x + 90 * s, y - 30 * s)], t + 0.4, 0.15, 6, (90, 160, 70))


@icon
def i_cream(dr, x, y, s, t, c):
    shape(dr, circle(x, y + 20 * s, 95 * s, n=30, ry=55 * s), t, c or WHITE, 0.35, 5)
    shape(dr, circle(x, y - 25 * s, 95 * s, n=30, ry=30 * s), t + 0.35, (240, 190, 200), 0.2, 4)


@icon
def i_popcorn(dr, x, y, s, t, c):
    for i, (dx, dy) in enumerate(((-40, -60), (0, -80), (40, -60), (-20, -40), (25, -35))):
        shape(dr, circle(x + dx * s, y + dy * s, 28 * s, n=14), t + i * 0.05, (255, 245, 200), 0.1, 3)
    shape(dr, [(x - 70 * s, y - 30 * s), (x + 70 * s, y - 30 * s), (x + 55 * s, y + 90 * s), (x - 55 * s, y + 90 * s)], t + 0.3,
          RED, 0.3)


def run_item(dr, it):
    k = it[0]
    if k == 'T':
        txt, w, y = it[1], it[2], it[3]
        size = it[4] if len(it) > 4 else 48
        col = it[5] if len(it) > 5 and it[5] else INK
        hl = YEL if len(it) > 6 and it[6] else None
        x = it[7] if len(it) > 7 else W / 2
        f = F('DejaVuSans-Bold.ttf', size)
        while f.getlength(txt) > W - 50 and size > 20:
            size -= 2
            f = F('DejaVuSans-Bold.ttf', size)
        dr.text((x, y), txt, f, at(w), col, 0.4, hl=hl)
    elif k == 'Y':
        year(dr, it[1], at(it[2]))
    elif k == 'D':
        dr.text((140, 210), 'DZIŚ', F_YEAR, at(it[1]) - 0.1, INK, 0.4, hl=YEL)
    elif k == 'M':
        x, y, w = it[1], it[2], it[3]
        lbl = it[4] if len(it) > 4 else None
        s = it[5] if len(it) > 5 else 1.2
        t = at(w) - 0.2
        stick(dr, x, y, t, s)
        if lbl:
            f = F_LBL if F_LBL.getlength(lbl) < 300 else F_TXT
            dr.text((x, y + 70 * s + 25), lbl, f, t + 0.5, INK, 0.3)
    elif k == 'I':
        _, kind, x, y, s, w = it[:6]
        col = it[6] if len(it) > 6 else None
        ICONS[kind](dr, x, y, s, at(w) - 0.3, col)
    elif k == 'A':
        x0, y, x1, w = it[1:5]
        t = at(w) - 0.1
        dr.line([(x0, y), (x1, y)], t, 0.25, 6, GREEN)
        dr.line([(x1 - 25, y - 20), (x1, y), (x1 - 25, y + 20)], t + 0.25, 0.1, 6, GREEN)
    elif k == 'X':
        x0, y0, x1, y1, w = it[1:6]
        t = at(w)
        dr.line([(x0, y0), (x1, y1)], t, 0.2, 9, RED)
        dr.line([(x1, y0), (x0, y1)], t + 0.2, 0.2, 9, RED)
    else:
        raise ValueError(it)


def scene(items):
    dr = Drawing()
    for it in items:
        run_item(dr, it)
    return dr


def film(name, col, hook_lines, hook_items, sub, scenes, under=INK):
    def hook():
        dr = Drawing()
        fit = []
        for s, size, c in hook_lines:
            while F('DejaVuSans-Bold.ttf', size).getlength(s) > W - 60 and size > 24:
                size -= 2
            fit.append((s, size, c))
        hook_text(dr, fit)
        for it in hook_items:
            run_item(dr, it)
        return dr

    t_title = wt('Jestem') - 0.35
    starts = sorted([(raw_at(w) - 0.35, items) for w, items in scenes], key=lambda x: x[0])
    WIN[:] = [0.0, t_title]
    lst = [(0.0, hook(), False), (t_title, title_scene(name, sub, col, size=110, under=under), False)]
    for i, (st, items) in enumerate(starts):
        WIN[:] = [st, starts[i + 1][0] if i + 1 < len(starts) else TOTAL + 0.9]
        lst.append((st, scene(items), True))
    run(name, lst)


# --- ikony do serii 5 ---
@icon
def i_potato(dr, x, y, s, t, c):
    pts = [(x + 110 * s * math.cos(a) * (1 + 0.08 * math.sin(3 * a)), y + 80 * s * math.sin(a) * (1 + 0.1 * math.cos(2 * a)))
           for a in [i * math.pi / 15 for i in range(30)]]
    shape(dr, pts, t, c or (196, 150, 90), 0.4, 5)
    for dx, dy in ((-45, -20), (30, 25), (60, -30)):
        dr.fill(circle(x + dx * s, y + dy * s, 6 * s, n=8), t + 0.45, (120, 80, 40), 0.1)


@icon
def i_squirt(dr, x, y, s, t, c):
    col = c or (250, 190, 30)
    shape(dr, [(x - 120 * s, y - 30 * s), (x + 80 * s, y - 30 * s), (x + 80 * s, y + 10 * s), (x - 120 * s, y + 10 * s)], t, col, 0.3)
    shape(dr, [(x - 100 * s, y + 10 * s), (x - 60 * s, y + 10 * s), (x - 75 * s, y + 100 * s), (x - 115 * s, y + 100 * s)], t + 0.3, col, 0.15)
    shape(dr, circle(x - 10 * s, y - 75 * s, 45 * s, n=20), t + 0.45, (90, 170, 240), 0.2, 4)
    dr.line([(x + 85 * s + i * 14 * s, y - 10 * s + (i * 1.6) ** 2 * s) for i in range(12)], t + 0.7, 0.3, 8, (60, 150, 230))


@icon
def i_popsicle(dr, x, y, s, t, c):
    dr.line([(x, y + 60 * s), (x, y + 170 * s)], t, 0.2, 14, (215, 175, 115))
    shape(dr, [(x - 60 * s, y + 70 * s)] + circle(x, y - 60 * s, 60 * s, 180, 360, 14) + [(x + 60 * s, y + 70 * s)], t + 0.2,
          c or (240, 80, 90), 0.35, 5)


@icon
def i_rocket(dr, x, y, s, t, c):
    shape(dr, [(x, y - 160 * s), (x + 45 * s, y - 80 * s), (x + 45 * s, y + 90 * s), (x - 45 * s, y + 90 * s), (x - 45 * s, y - 80 * s)], t,
          c or (235, 235, 240), 0.4)
    for sg in (-1, 1):
        shape(dr, [(x + sg * 45 * s, y + 30 * s), (x + sg * 85 * s, y + 110 * s), (x + sg * 45 * s, y + 90 * s)], t + 0.4, RED, 0.12)
    shape(dr, circle(x, y - 40 * s, 20 * s, n=14), t + 0.55, (120, 190, 240), 0.1, 4)
    shape(dr, [(x - 25 * s, y + 95 * s), (x + 25 * s, y + 95 * s), (x, y + 160 * s)], t + 0.65, ORANGE, 0.12, 4)


@icon
def i_gum(dr, x, y, s, t, c):
    shape(dr, circle(x, y, 100 * s, n=34), t, c or (250, 150, 190), 0.45, 5)
    dr.line(circle(x - 30 * s, y - 35 * s, 30 * s, 200, 290, 8), t + 0.5, 0.15, 5, WHITE)
