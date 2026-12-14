"""Draw My Life: GOOGLE. Użycie: python3 google.py OUT.mp4 google_voice.mp3 google_words.json"""
from dml_core import *

GB, GR, GY, GG = (66, 133, 244), (234, 67, 53), (251, 188, 5), (52, 168, 83)


def color_word(dr, cx, y, word, size, t0, dur=0.7):
    f = F('DejaVuSans-Bold.ttf', size)
    x = cx - f.getlength(word) / 2
    cols = [GB, GR, GY, GB, GG, GR]
    for i, ch in enumerate(word):
        dr.text((x, y), ch, f, t0 + dur * i / len(word), cols[i % len(cols)], dur / len(word), anchor='lm')
        x += f.getlength(ch)


def scene_hook():
    dr = Drawing()
    hook_text(dr, [('Google za…', 70, None)])
    tm = wt('milion')
    money_bag(dr, W / 2, 440, tm - 0.4)
    dr.text((W / 2, 590), '1 mln $?', F('DejaVuSans-Bold.ttf', 96), tm + 0.1, INK, 0.35, hl=YEL)
    dr.text((W / 2, 760), 'NIE CHCIELI', F('DejaVuSans-Bold.ttf', 84), wt('Nie'), GR, 0.4)
    dr.line([(110, 810), (610, 815)], wt('chcieli') + 0.2, 0.25, 8, INK)
    return dr


def scene_title():
    dr = Drawing()
    t = wt('Jestem') - 0.2
    color_word(dr, W / 2, 560, 'Google', 120, t)
    dr.line([(170, 650), (550, 656)], t + 0.75, 0.3, 9, GB)
    dr.text((W / 2, 730), 'od garażu do 2 bln $', F_TXT, wt('Narysuję'), INK, 0.5, hl=YEL)
    return dr


def scene_1998():
    dr = Drawing()
    year(dr, '1998', wt('Rok'))
    stick(dr, 120, 520, wt('Larry') - 0.1, 1.1)
    dr.text((120, 630), 'Larry Page', F_SM, wt('Page'), INK, 0.3)
    stick(dr, 280, 520, wt('Sergey') - 0.1, 1.1)
    dr.text((280, 630), 'Sergey Brin', F_SM, wt('Brin'), INK, 0.3)
    garage(dr, 400, 340, 260, 250, wt('garażu') - 0.4)
    tb = wt('studiach')
    dr.text((W / 2, 780), 'na studiach:', F_TXT, tb - 0.1, INK, 0.35)
    dr.text((W / 2, 870), 'BackRub', F('DejaVuSans-Bold.ttf', 76), wt('BackRub') - 0.1, GB, 0.45, hl=YEL)
    return dr


def scene_excite():
    dr = Drawing()
    year(dr, '1999', wt('Rok', 1))
    te = wt('Excite') - 0.5
    dr.line(rect(380, 300, 640, 600), te, 0.45, 6)
    for r_ in range(3):
        for c in range(3):
            dr.line(rect(405 + c * 75, 325 + r_ * 70, 455 + c * 75, 370 + r_ * 70), te + 0.45 + (r_ * 3 + c) * 0.03, 0.06, 3)
    dr.text((510, 640), 'Excite', F_LBL, wt('Excite'), INK, 0.35)
    stick(dr, 150, 520, wt('proponują') - 0.3, 1.0)
    dr.line([(220, 440), (360, 440)], wt('proponują') + 0.2, 0.25, 6, GG)
    dr.line([(338, 422), (362, 440), (338, 458)], wt('proponują') + 0.45, 0.08, 6, GG)
    dr.text((W / 2, 760), 'za 1 mln $', F('DejaVuSans-Bold.ttf', 70), wt('milion', 1), INK, 0.4, hl=YEL)
    to = wt('Odmawiają')
    dr.line(rect(170, 820, 550, 920), to - 0.1, 0.3, 8, GR)
    dr.text((W / 2, 870), 'ODMOWA', F('DejaVuSans-Bold.ttf', 66), to, GR, 0.35)
    return dr


def scene_today():
    dr = Drawing()
    dr.text((140, 210), 'DZIŚ', F_YEAR, wt('Dziś') - 0.1, INK, 0.4, hl=YEL)
    tc = wt('wart') - 0.3
    dr.line([(100, 620), (620, 620)], tc, 0.3, 5)
    dr.line([(100, 620), (100, 300)], tc + 0.2, 0.2, 5)
    dr.line([(110, 600), (230, 570), (330, 520), (430, 430), (520, 360), (610, 300)], tc + 0.4, 0.6, 9, GG)
    dr.line([(585, 300), (612, 298), (605, 325)], tc + 1.0, 0.1, 9, GG)
    dr.text((W / 2, 760), '2 bln $+', F('DejaVuSans-Bold.ttf', 110), wt('biliony') - 0.2, GB, 0.5, hl=YEL)
    dr.text((W / 2, 900), 'Ups.', F('DejaVuSans-Bold.ttf', 90), wt('Ups'), GR, 0.3)
    return dr


build('GOOGLE', scene_hook, scene_title,
      [(scene_1998, 'Rok', 0), (scene_excite, 'Rok', 1), (scene_today, 'Dziś', 0)])
