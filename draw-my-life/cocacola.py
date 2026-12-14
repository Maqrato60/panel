"""Draw My Life: COCA-COLA. Użycie: python3 cocacola.py OUT.mp4 cocacola_voice.mp3 cocacola_words.json"""
from dml_core import *

CR = (220, 20, 30)
SYRUP = (90, 40, 20)


def med_bottle(dr, cx, cy, s, t0):
    b = [(cx - 60 * s, cy - 60 * s), (cx - 25 * s, cy - 90 * s), (cx - 25 * s, cy - 130 * s), (cx + 25 * s, cy - 130 * s),
         (cx + 25 * s, cy - 90 * s), (cx + 60 * s, cy - 60 * s), (cx + 60 * s, cy + 110 * s), (cx - 60 * s, cy + 110 * s), (cx - 60 * s, cy - 60 * s)]
    dr.fill(b, t0 + 0.4, (150, 90, 40), 0.2)
    dr.line(b, t0, 0.45, 6)
    lab = [(cx - 50 * s, cy - 20 * s), (cx + 50 * s, cy - 20 * s), (cx + 50 * s, cy + 60 * s), (cx - 50 * s, cy + 60 * s)]
    dr.fill(lab, t0 + 0.5, (250, 245, 230), 0.15)
    dr.line([(cx, cy - 5 * s), (cx, cy + 45 * s)], t0 + 0.6, 0.08, 8 * s, CR)
    dr.line([(cx - 25 * s, cy + 20 * s), (cx + 25 * s, cy + 20 * s)], t0 + 0.65, 0.08, 8 * s, CR)


def glass(dr, x, y, t0, s=1.0):
    g = [(x, y), (x + 60 * s, y), (x + 50 * s, y + 110 * s), (x + 10 * s, y + 110 * s), (x, y)]
    dr.fill([(x + 5 * s, y + 25 * s), (x + 56 * s, y + 25 * s), (x + 50 * s, y + 108 * s), (x + 10 * s, y + 108 * s)], t0 + 0.15, SYRUP, 0.1)
    dr.line(g, t0, 0.2, 4)


def scene_hook():
    dr = Drawing()
    hook_text(dr, [('Coca-Colę sprzedawano', 46, None), ('jako…', 52, None)])
    tl = wt('lekarstwo') - 0.6
    med_bottle(dr, W / 2, 520, 1.3, tl)
    dr.text((W / 2, 800), 'LEKARSTWO?!', F('DejaVuSans-Bold.ttf', 90), wt('lekarstwo'), CR, 0.4)
    return dr


def scene_1886():
    dr = Drawing()
    year(dr, '1886', wt('Rok'))
    ta = wt('Aptekarz')
    stick(dr, 150, 520, ta - 0.1, 1.2)
    dr.text((150, 640), 'John Pemberton', F_SM, wt('Pemberton'), INK, 0.4)
    dr.text((150, 690), 'Atlanta', F_TXT, wt('Atlancie'), INK, 0.3, hl=YEL)
    ts = wt('syrop') - 0.4
    pot = [(380, 420), (600, 420), (580, 580), (400, 580), (380, 420)]
    dr.fill(pot[:4], ts + 0.35, SYRUP, 0.2)
    dr.line(pot, ts, 0.4, 6)
    dr.line([(560, 300), (500, 500)], ts + 0.4, 0.15, 6, (150, 100, 60))
    for i in range(3):
        dr.line(circle(430 + i * 60, 380 - i * 10, 14, 180, 360, 8), ts + 0.5 + i * 0.1, 0.1, 3, (150, 150, 150))
    dr.text((490, 640), 'syrop', F_TXT, wt('syrop'), INK, 0.3)
    dr.text((W / 2, 840), '„tonik”', F('DejaVuSans-Bold.ttf', 76), wt('tonik') - 0.1, CR, 0.4, hl=YEL)
    return dr


def scene_sales():
    dr = Drawing()
    dr.text((W / 2, 230), 'pierwszy rok', F('DejaVuSans-Bold.ttf', 56), wt('Pierwszego') - 0.1, INK, 0.4, hl=YEL)
    td = wt('dziewięć') - 0.4
    for i in range(9):
        glass(dr, 90 + (i % 5) * 115, 360 + (i // 5) * 150, td + i * 0.08)
    dr.text((W / 2, 760), '~9 szklanek', F('DejaVuSans-Bold.ttf', 80), wt('dziewięć'), CR, 0.45)
    dr.text((W / 2, 850), 'dziennie', F_LBL, wt('szklanek'), INK, 0.3)
    return dr


def scene_ads():
    dr = Drawing()
    tp = wt('Potem') + 0.1
    paper = [(110, 320), (330, 320), (330, 600), (110, 600), (110, 320)]
    dr.fill(paper[:4], tp + 0.3, (250, 240, 210), 0.15)
    dr.line(paper, tp, 0.35, 5)
    for i in range(5):
        dr.line([(135, 370 + i * 45), (305 - (i % 2) * 40, 370 + i * 45)], tp + 0.4 + i * 0.05, 0.08, 3)
    dr.text((220, 650), 'przepis', F_TXT, wt('przepis'), INK, 0.3)
    tr = wt('reklamę') - 0.4
    board = [(400, 300), (640, 300), (640, 480), (400, 480)]
    dr.fill(board, tr + 0.3, CR, 0.2)
    dr.line(board + [board[0]], tr, 0.35, 6)
    dr.line([(460, 480), (460, 600)], tr + 0.35, 0.1, 6)
    dr.line([(580, 480), (580, 600)], tr + 0.4, 0.1, 6)
    dr.text((520, 390), 'PIJ!', F('DejaVuSans-Bold.ttf', 60), tr + 0.5, (255, 255, 255), 0.3)
    dr.text((520, 650), 'reklama', F_TXT, wt('reklamę'), INK, 0.3)
    dr.text((W / 2, 820), 'reklama wszędzie', F_LBL, wt('reklamę') + 0.3, CR, 0.45, hl=YEL)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    globe(dr, W / 2, 500, 170, wt('Dziś') + 0.2)
    for i, a in enumerate(range(0, 360, 45)):
        glass(dr, W / 2 + 230 * math.cos(math.radians(a)) - 25, 470 + 230 * math.sin(math.radians(a)) - 45, wt('piją') + i * 0.08, 0.7)
    dr.text((W / 2, 850), 'prawie każdy kraj', F('DejaVuSans-Bold.ttf', 56), wt('każdym'), INK, 0.5, hl=YEL)
    return dr


build('COCA-COLA', scene_hook, lambda: title_scene('COCA-COLA', 'od apteki do całego świata', CR, under=INK),
      [(scene_1886, 'Rok', 0), (scene_sales, 'Pierwszego', 0), (scene_ads, 'Potem', 0), (scene_today, 'Dziś', 0)])
