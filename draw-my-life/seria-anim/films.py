"""Seria Draw My Life o historii animacji, PL i EN. Użycie:
FILM=shrek_pl DML_KW_TITLE=Jestem DML_KW_DRAW=Narysuję DML_TODAY=DZIŚ python3 films.py OUT.mp4 shrek_pl_voice.mp3 shrek_pl_words.json
(dla EN: DML_KW_TITLE="I'm" DML_KW_DRAW=Let DML_TODAY=TODAY)"""
import os
from dml_spec import *

GREY = (120, 120, 120)
PURP = (145, 70, 200)
SPONGE = (245, 215, 40)
OGRE = (110, 170, 60)
SIMP = (250, 210, 40)


def toystory(L):
    k = (lambda pl, en: pl if L == 'pl' else en)
    film('TOY STORY 2', BLUE, [(k('Prawie mnie skasowano…', 'I was almost deleted…'), 60, None)],
         [('I', 'computer', 360, 560, 1.2, k('skasowano', 'deleted')), ('X', 200, 420, 520, 700, k('jednym', 'one')),
          ('T', k('JEDNYM POLECENIEM?!', 'BY ONE COMMAND?!'), k('poleceniem', 'command'), 900, 76, RED)],
         k('film, który prawie zniknął', 'the film that almost vanished'),
         [(k('Rok', 'Nineteen'), [('Y', '1998', k('Rok', 'Nineteen')), ('I', 'computer', 360, 500, 1, k('Pixar', 'Pixar')),
                                  ('T', 'rm -rf *', k(('polecenie', 1), ('command', 1)), 780, 80, RED, True)]),
          (k('Postacie', 'Characters'), [('M', 200, 560, k('Postacie', 'Characters'), 'Woody'), ('M', 360, 560, k('znikają', 'vanish'), 'Buzz'),
                                         ('M', 520, 560, k('jedna', ('one', 1)), 'Jessie'), ('X', 120, 420, 600, 700, k('drugiej', ('one', 2))),
                                         ('T', k('znikają!', 'gone!'), k('znikają', 'vanish'), 840, 80, RED)]),
          (k('Kopia', 'The'), [('I', 'disc', 360, 520, 1.1, k('Kopia', 'backup')), ('X', 220, 380, 500, 660, k('działa', "doesn't")),
                               ('T', k('kopia nie działa', 'no backup'), k('działa', "doesn't"), 840, 64, RED, True)]),
          (k('Ratuje', 'Galyn'), [('M', 200, 560, k('Ratuje', 'Galyn'), 'Galyn Susman'), ('I', 'house', 500, 500, 0.9, k('domu', 'home')),
                                  ('I', 'computer', 500, 760, 0.6, k('kopię', 'copy')), ('T', k('kopia w domu!', 'a copy at home!'), k('kopię', 'copy'), 920, 64, GREEN, True)]),
          (k('później', 'year'), [('Y', '1999', k('później', 'year')), ('I', 'popcorn', 260, 540, 1, k('hitem', 'hit')), ('I', 'star', 500, 480, 0.9, k('kinach', 'cinemas')),
                                  ('T', k('hit w kinach!', 'a box office hit!'), k('kinach', 'cinemas'), 820, 66, GREEN, True)])],
         under=(250, 215, 70))


def shrek(L):
    k = (lambda pl, en: pl if L == 'pl' else en)
    film('SHREK', OGRE, [(k('Miałem mówić…', 'I was supposed to have…'), 64, None)],
         [('I', 'mic', 360, 560, 1.2, k('mówić', 'supposed')), ('T', k('INNYM GŁOSEM?!', 'A DIFFERENT VOICE?!'), k('innym', 'different'), 880, 80, RED)],
         k('ogr z dwoma głosami', 'the ogre with two voices'),
         [(k('Lata', 'The'), [('M', 200, 560, k('komik', 'Comedian'), 'Chris Farley'), ('I', 'mic', 500, 540, 0.9, k('nagrywa', 'records')),
                              ('T', k('prawie cała rola', 'almost the whole role'), k('całą', 'whole'), 840, 56, INK, True)]),
          (k('Tysiąc', 'Nineteen'), [('Y', '1997', k('Tysiąc', 'Nineteen')), ('M', 360, 560, ('Farley', 1), 'Chris Farley'),
                                     ('T', k('Farley umiera', 'Farley dies'), k('umiera', 'dies'), 840, 64, RED, True)]),
          (k(('Rolę', 1), 'Mike'), [('M', 200, 560, k(('Rolę', 1), 'Mike'), 'Mike Myers'), ('I', 'mic', 500, 540, 0.9, k(('Nagrywa', 2), ('records', 2))),
                               ('T', k('od nowa!', 'all over again!'), k('nowa', 'again'), 820, 70, OGRE, True),
                               ('T', k('szkocki akcent', 'Scottish accent'), k('szkockim', 'Scottish'), 920, 52)]),
          (k('Dwa', 'Two'), [('Y', '2001', k('Dwa', 'Two')), ('I', 'popcorn', 360, 500, 1, k('kin', 'cinemas'))]),
          (k('Potem', 'Then'), [('I', 'trophy', 360, 520, 1.3, k('Oscara', 'Oscar')), ('T', k('pierwszy Oscar', 'first ever Oscar'), k('pierwszego', 'first'), 800, 66, (200, 150, 30), True),
                                ('T', k('za film animowany', 'for an animated feature'), k('animowany', 'animated'), 900, 46)])],
         under=OGRE)


def spongebob(L):
    k = (lambda pl, en: pl if L == 'pl' else en)
    film('SPONGEBOB', (230, 180, 0), [(k('Mój twórca był…', 'My creator was…'), 66, None)],
         [('M', 360, 540, k('twórca', 'creator'), None, 1.3), ('I', 'bird', 560, 380, 0.6, k('morskim', 'marine')),
          ('T', k('BIOLOGIEM MORSKIM?!', 'A MARINE BIOLOGIST?!'), k('biologiem', 'biologist'), 880, 76, BLUE)],
         k('od biologii do kreskówki', 'from biology to cartoons'),
         [(k('Stephen', 'Stephen'), [('M', 200, 560, 'Stephen', 'S. Hillenburg'), ('I', 'books', 500, 520, 1, k('uczy', 'teaches')),
                                     ('T', k('uczy o oceanie', 'teaches ocean life'), k('oceanie', 'ocean'), 840, 56, BLUE, True)]),
          (k('Rysuje', 'He'), [('I', 'doc', 360, 500, 1.1, k('Rysuje', 'draws')), ('T', k('komiks o dnie morza', 'a comic about sea life'), k('komiks', 'comic'), 800, 52, INK, True)]),
          (k('Potem', 'Then'), [('I', 'bulb', 360, 500, 1, k('Potem', 'Then')), ('T', k('studia z animacji', 'animation school'), k('animacji', 'animation'), 800, 60, PURP, True)]),
          (k('Tysiąc', 'Nineteen'), [('Y', '1999', k('Tysiąc', 'Nineteen')), ('I', 'house', 360, 540, 1.1, k('ananasie', 'pineapple'), (245, 170, 40)),
                                     ('T', k('ananas pod wodą', 'a pineapple under the sea'), k('wodą', ('sea', 1)), 840, 56, BLUE, True)]),
          (k('Dziś', 'Today'), [('D', k('Dziś', 'Today')), ('I', 'globe', 360, 520, 1.1, k('świat', 'world')), ('I', 'tv', 360, 720, 0.5, k('zna', 'knows')),
                                ('T', k('zna mnie cały świat', 'everyone knows me'), k('świat', 'world'), 870, 52, (230, 180, 0))])],
         under=BLUE)


def simpsons(L):
    k = (lambda pl, en: pl if L == 'pl' else en)
    film('HOMER SIMPSON', (230, 180, 0), [(k('Moja rodzina powstała w…', 'My family was created in…'), 52, None)],
         [('I', 'watch', 360, 560, 1.2, k('powstała', 'created')), ('T', k('15 MINUT?!', '15 MINUTES?!'), k('piętnaście', 'fifteen'), 880, 100, RED)],
         k('rodzina z poczekalni', 'a family from a waiting room'),
         [(k('Rok', 'Nineteen'), [('Y', '1985', k('Rok', 'Nineteen')), ('M', 200, 560, k('Matt', 'Matt'), 'Matt Groening'), ('I', 'watch', 500, 500, 0.8, k('czeka', 'waits')),
                                  ('T', k('poczekalnia', 'the lobby'), k('poczekalni', 'lobby'), 840, 60, INK, True)]),
          (k('pokazać', 'should'), [('I', 'doc', 360, 500, 1.1, k('komiks', 'comic')), ('X', 220, 360, 500, 640, k('praw', 'rights')),
                           ('T', k('nie odda praw!', 'keeps the rights!'), k('praw', 'rights'), 820, 64, RED, True)]),
          (k('Szybko', 'So'), [('M', 160, 560, k('rysuje', 'draws'), 'Homer'), ('M', 290, 560, k('nową', 'new'), 'Marge'), ('M', 420, 600, k('rodzinę', ('family', 1)), 'Bart', 0.9),
                               ('M', 540, 600, k('rodzinę', ('family', 1)), 'Lisa', 0.9), ('T', k('nowa rodzina!', 'a new family!'), k('rodzinę', ('family', 1)), 860, 66, (230, 180, 0), True)]),
          (k('Daje', 'names'), [('I', 'heart', 360, 500, 1, k('imiona', 'names')), ('T', k('imiona bliskich', 'his family\'s names'), k('bliskich', 'own'), 800, 60, RED, True)]),
          (k('Dziś', 'Today'), [('D', k('Dziś', 'Today')), ('I', 'tv', 360, 520, 1.1, k('serial', 'series')), ('I', 'trophy', 560, 380, 0.6, k('najdłuższy', 'longest')),
                                ('T', k('najdłuższy serial animowany', 'longest running cartoon'), k('najdłuższy', 'longest'), 820, 44, RED, True)])],
         under=BLUE)


def scooby(L):
    k = (lambda pl, en: pl if L == 'pl' else en)
    film('SCOOBY-DOO', (120, 80, 40), [(k('Moje imię wzięło się…', 'My name came…'), 60, None)],
         [('I', 'note', 360, 560, 1.3, k('imię', 'name')), ('T', k('Z PIOSENKI?!', 'FROM A SONG?!'), k('piosenki', 'song'), 880, 96, RED)],
         k('pies od zagadek', 'the mystery dog'),
         [(k('Rok', 'Nineteen'), [('Y', '1969', k('Rok', 'Nineteen')), ('I', 'tv', 360, 480, 1, k('serial', 'show')), ('M', 220, 760, k('nastolatkach', 'teens'), None, 0.9),
                                  ('M', 360, 760, k('nastolatkach', 'teens'), None, 0.9), ('T', k('+ pies', '+ a dog'), k('psie', 'dog'), 760, 60, (120, 80, 40), False, 540)]),
          (k('Szef', 'boss'), [('M', 200, 560, k('Szef', 'boss'), k('szef TV', 'TV boss')), ('I', 'plane', 500, 460, 0.8, k('samolocie', 'plane')),
                            ('I', 'note', 500, 720, 0.7, k('Sinatry', 'Sinatra')), ('T', 'Frank Sinatra', k('Sinatry', 'Sinatra'), 880, 60, INK, True)]),
          (k('piosence', 'goes'), [('I', 'note', 360, 460, 1, k('piosence', ('song', 1))), ('T', k('dubi dubi du', 'doo-be-doo-be-doo'), k('dubi', 'doo-be-doo-be-doo'), 720, 66, PURP, True)]),
          (k('Tak', "That's"), [('T', 'SCOOBY-DOO!', ('Scooby-Doo', 1), 600, 96, (120, 80, 40), True)]),
          (k('Rozwiązuję', "I've"), [('I', 'star', 360, 500, 1, k('zagadki', 'mysteries')), ('T', k('50+ lat zagadek', '50+ years of mysteries'), k('lat', 'years'), 800, 60, GREEN, True)])],
         under=(250, 215, 70))


def tom(L):
    k = (lambda pl, en: pl if L == 'pl' else en)
    film('TOM', (110, 120, 140), [(k('Najpierw nazywałem się…', 'My first name was…'), 56, None)],
         [('I', 'cat', 360, 560, 1.3, k('nazywałem', 'name')), ('T', k('JASPER?!', 'JASPER?!'), 'Jasper', 900, 110, RED)],
         k('kot, który zmienił imię', 'the cat who changed his name'),
         [(k('Rok', 'Nineteen'), [('Y', '1940', k('Rok', 'Nineteen')), ('M', 200, 560, 'William', 'Hanna'), ('M', 500, 560, 'Joseph', 'Barbera'),
                                  ('T', k('kot i mysz', 'a cat and a mouse'), k('myszy', 'mouse'), 820, 64, INK, True)]),
          (k('Kot', 'The'), [('I', 'cat', 220, 540, 0.9, k('Kot', ('cat', 1))), ('T', 'Jasper', ('Jasper', 1), 760, 60, RED, False, 220),
                             ('I', 'mouse', 500, 560, 0.9, k(('mysz', 1), ('mouse', 1))), ('T', 'Jinx', 'Jinx', 760, 60, BLUE, False, 500)]),
          (k('Film', ('The', 2)), [('I', 'trophy', 360, 520, 1.2, k('Oscara', 'Oscar')), ('T', k('nominacja do Oscara', 'Oscar nomination'), k('nominację', 'nomination'), 820, 52, (200, 150, 30), True)]),
          (k('Studio', ('The', 3)), [('I', 'doc', 360, 480, 1, k('konkurs', 'contest')), ('T', k('nowe imiona?', 'new names?'), k('imiona', 'names'), 720, 66, INK, True),
                                ('T', 'TOM & JERRY', k('Wygrywają', 'win'), 880, 84, RED, True)]),
          (k('Gonię', "I've"), [('I', 'cat', 240, 540, 0.9, k('Gonię', 'chasing')), ('A', 340, 560, 440, ('Jerry', 1)), ('I', 'mouse', 520, 560, 0.8, ('Jerry', 1)),
                                ('T', k('80+ lat pościgu', '80+ years of chasing'), k('lat', 'years'), 820, 60, GREEN, True)])],
         under=(250, 215, 70))


def pixar(L):
    k = (lambda pl, en: pl if L == 'pl' else en)
    film('PIXAR', BLUE, [(k('Zanim robiłem filmy…', 'Before I made films…'), 60, None)],
         [('I', 'computer', 360, 560, 1.2, k('sprzedawałem', 'sold')), ('I', 'money', 580, 420, 0.7, k('komputery', 'computers')),
          ('T', k('SPRZEDAWAŁEM KOMPUTERY?!', 'I SOLD COMPUTERS?!'), k('komputery', 'computers'), 880, 62, RED)],
         k('od komputerów do bajek', 'from computers to cartoons'),
         [(k('Zaczynam', 'start'), [('I', 'computer', 360, 480, 1, k('Zaczynam', 'start')), ('T', k('dział w Lucasfilm', 'part of Lucasfilm'), 'Lucasfilm', 760, 60, INK, True)]),
          (k('Tysiąc', 'Nineteen'), [('Y', '1986', k('Tysiąc', 'Nineteen')), ('M', 220, 560, 'Steve', 'Steve Jobs'), ('I', 'money', 500, 540, 0.9, k('kupuje', 'buys')),
                                     ('T', k('kupuje mnie', 'buys me'), k('kupuje', 'buys'), 840, 64, GREEN, True)]),
          (k('Sprzedaję', 'sell'), [('I', 'computer', 360, 480, 1, k('Sprzedaję', 'sell')), ('I', 'chartdown', 360, 760, 0.6, k('nikt', 'nobody')),
                                 ('T', k('nikt nie kupuje', 'nobody buys it'), k('nikt', 'nobody'), 920, 56, RED, True)]),
          (k('Robię', 'make'), [('I', 'tv', 360, 500, 1, k('krótkie', 'short')), ('T', k('krótkie filmy', 'short films'), ('filmy', 1) if L == 'pl' else ('films', 1), 780, 66, BLUE, True)]),
          (k('dziewięćdziesiąty', 'ninety-five'), [('Y', '1995', k('dziewięćdziesiąty', 'ninety-five')), ('I', 'star', 360, 480, 1.1, 'Toy'),
                                                   ('T', 'TOY STORY', 'Toy', 700, 90, RED, True), ('T', k('pierwszy film 3D', 'first CG film'), k('Pierwszy', 'first'), 820, 54, INK)])],
         under=(250, 215, 70))


if __name__ == '__main__':
    f, L = os.environ['FILM'].rsplit('_', 1)
    globals()[f](L)
