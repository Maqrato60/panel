"""Reklamówki Planera w stylu Draw My Life. Użycie (z katalogu z głosem):
FILM=seria python3 films.py OUT.mp4 seria_voice.mp3 seria_words.json"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'seria4'))
from dml_spec import *

BLU = (42, 67, 212)
SUB = 'planer filmów na YouTube i TikToka'


def P(hook, hook_items, scenes):
    film('PLANER', BLU, hook, hook_items, SUB, scenes, under=RED)


def seria():
    P([('30 filmów zaplanowałem…', 54, None)],
      [('I', 'calendar', 360, 520, 1.4, 0.35), ('T', 'w MINUTĘ?!', 'minutę', 800, 96, RED)],
      [('Twórca', [('M', 200, 560, 'Twórca', 'twórca'), ('I', 'camera', 500, 520, 0.9, 'nagrał'), ('T', '30 filmów', 'filmów', 800, 72, RED, True)]),
       ('Wrzucanie', [('M', 200, 560, 'Wrzucanie', 'zmęczony'), ('I', 'watch', 500, 520, 1.0, 'godzinę'), ('T', '1 godzina dziennie', 'dziennie', 800, 58, RED)]),
       (('Wrzuca', 1), [('I', 'box', 220, 520, 1.0, ('Wrzuca', 1)), ('A', 330, 520, 420, 'naraz'), ('I', 'calendar', 540, 520, 1.0, 'ustawia'),
                        ('T', '1 dziennie • 17:00', 'siedemnastej', 800, 60, INK, True)]),
       ('Ja', [('I', 'calendar', 360, 500, 1.5, 'Ja'), ('T', 'filmy same w kalendarzu', 'kalendarzu', 800, 50, BLU)]),
       ('Miesiąc', [('I', 'trophy', 360, 500, 1.1, 'Miesiąc'), ('T', 'miesiąc gotowy ✔', 'gotowy', 800, 72, GREEN, True)])])


def live():
    P([('Mój kanał nadaje na żywo…', 50, None)],
      [('I', 'tv', 360, 520, 1.4, 0.35), ('T', 'BEZ KOMPUTERA?!', 'komputera', 800, 84, RED)],
      [('Twórca', [('M', 200, 560, 'Twórca', 'twórca'), ('I', 'tv', 500, 520, 0.9, 'transmisji'), ('T', '24 / 7 na żywo', 'dwadzieścia', 800, 72, RED, True)]),
       (('Komputer', 1), [('I', 'computer', 360, 500, 1.3, ('Komputer', 1)), ('X', 220, 380, 500, 640, 'przerwy'), ('T', 'prąd, hałas, awarie', 'przerwy', 800, 56)]),
       ('Ja', [('I', 'chip', 360, 500, 1.3, 'Ja'), ('T', 'serwer działa sam', 'serwerze', 800, 62, BLU, True)]),
       ('Puszczam', [('I', 'tv', 360, 480, 1.3, 'Puszczam'), ('T', '● NA ŻYWO', 'żywo', 720, 60, RED), ('T', 'filmy w kółko', 'kółko', 820, 56)]),
       ('On', [('I', 'bed', 360, 520, 1.2, 'On'), ('T', 'a transmisja leci', 'leci', 800, 64, GREEN, True)])])


def filmiki():
    P([('Mam półkę…', 72, None)],
      [('I', 'box', 360, 520, 1.5, 0.35), ('T', 'na GOTOWE FILMY', 'filmy', 800, 80, RED)],
      [('Twórca', [('I', 'phone', 220, 520, 0.9, 'telefonie'), ('I', 'computer', 520, 520, 0.9, 'dysku'), ('T', 'filmy wszędzie', 'rozrzucone', 800, 64, RED)]),
       ('Szuka', [('M', 360, 560, 'Szuka', 'szuka…'), ('T', 'godzinami?!', 'godzinami', 800, 80, RED, True)]),
       (('Wrzuca', 0), [('I', 'box', 360, 520, 1.4, 'Wrzuca'), ('T', 'wszystko w jednym miejscu', 'półkę', 800, 48, BLU, True)]),
       ('Kiedy', [('I', 'box', 200, 520, 0.9, 'Kiedy'), ('A', 310, 520, 420, 'kliknięcie'), ('I', 'calendar', 540, 520, 1.0, 'ląduje'),
                  ('T', 'jedno kliknięcie', 'kliknięcie', 800, 66, GREEN, True)])])


def claude():
    P([('Moimi filmami zarządza…', 52, None)],
      [('I', 'robot', 360, 520, 1.3, 0.35), ('T', 'SZTUCZNA INTELIGENCJA?!', 'inteligencja', 800, 60, RED)],
      [('Twórca', [('M', 180, 560, 'Twórca', 'twórca'), ('I', 'chat', 480, 480, 1.1, 'pisze'), ('T', '„zaplanuj na piątek”', 'piątek', 800, 54, INK, True)]),
       (('Claude', 1), [('I', 'robot', 200, 520, 0.9, ('Claude', 1)), ('A', 310, 520, 420, 'łącznik'), ('I', 'calendar', 540, 520, 1.0, 'łącznik'),
                   ('T', 'łącznik z planerem', 'łącznik', 800, 60, BLU)]),
       ('Sam', [('I', 'calendar', 360, 500, 1.4, 'Sam'), ('T', 'film dodany ✔', 'kalendarza', 800, 72, GREEN, True)]),
       (('Twórca', 1), [('M', 360, 560, ('Twórca', 1), 'twórca'), ('T', 'zero klikania', 'panelu', 800, 72, RED)])])


def ekipa():
    P([('Jeden panel…', 72, None)],
      [('M', 180, 560, 0.35, None, 1.0), ('M', 360, 560, 0.35, None, 1.0), ('M', 540, 560, 0.35, None, 1.0),
       ('T', 'dla CAŁEJ EKIPY?!', 'ekipy', 800, 80, RED)],
      [('Trzech', [('M', 180, 560, 'Trzech', None, 1.0), ('M', 360, 560, 'Trzech', None, 1.0), ('M', 540, 560, 'Trzech', None, 1.0),
                   ('T', 'jeden wielki bałagan', 'bałagan', 800, 60, RED, True)]),
       ('Każdy', [('M', 200, 560, 'Każdy', 'twórca'), ('I', 'doc', 500, 520, 1.0, 'konto'), ('T', 'własne konto', 'konto', 800, 70, BLU, True)]),
       (('Własne', 1), [('I', 'tv', 220, 520, 0.9, ('Własne', 1)), ('I', 'calendar', 520, 520, 0.9, 'kalendarz'), ('T', 'kanały + kalendarz', 'kalendarz', 800, 60)]),
       ('Logowanie', [('I', 'phone', 360, 520, 1.0, 'Logowanie'), ('T', 'hasło albo Google', 'Google', 800, 66, INK, True)]),
       ('Nikt', [('M', 180, 560, 'Nikt', None, 1.0), ('M', 360, 560, 'Nikt', None, 1.0), ('M', 540, 560, 'Nikt', None, 1.0),
                 ('T', 'zero chaosu ✔', 'miesza', 800, 72, GREEN, True)])])


def teraz():
    P([('Ten film musiał wyjść…', 56, None)],
      [('I', 'bolt', 360, 520, 1.5, 0.35), ('T', 'NATYCHMIAST?!', 'natychmiast', 800, 90, RED)],
      [('Trend', [('I', 'chart', 360, 500, 1.3, 'Trend'), ('T', 'trend = 1 dzień', 'dzień', 800, 70, RED, True)]),
       ('Twórca', [('M', 360, 560, 'Twórca', 'twórca'), ('T', 'wrzucać 2 razy?', 'razy', 800, 70, RED)]),
       ('Klika', [('I', 'phone', 360, 500, 1.2, 'Klika'), ('T', '„Opublikuj teraz”', 'teraz', 800, 66, BLU, True)]),
       ('Po', [('I', 'tv', 220, 520, 0.9, 'YouTube'), ('I', 'phone', 520, 520, 0.8, 'TikToku'), ('T', 'YouTube + TikTok', 'TikToku', 800, 66, GREEN, True)])])


def limit():
    P([('YouTube blokował…', 64, None)],
      [('I', 'tv', 360, 520, 1.4, 0.35), ('X', 200, 400, 520, 640, 'wysyłki'), ('T', 'MOJE WYSYŁKI?!', 'wysyłki', 800, 84, RED)],
      [(('YouTube', 1), [('I', 'chart', 360, 500, 1.2, 'limit'), ('T', 'dzienny limit', 'limit', 800, 76, RED, True)]),
       ('Przy', [('I', 'box', 360, 500, 1.3, 'kolejce'), ('X', 220, 380, 500, 640, 'wyszły'), ('T', 'filmy utknęłyby', 'wyszły', 800, 62)]),
       ('Więc', [('I', 'calendar', 360, 500, 1.2, 'wysyłam'), ('T', 'dzień wcześniej, prywatnie', 'prywatny', 800, 48, BLU, True)]),
       (('YouTube', 2), [('I', 'watch', 360, 500, 1.2, ('YouTube', 2)), ('T', 'publiczny o Twojej godzinie', 'godzinie', 800, 46, GREEN, True)])])


def kalendarz():
    P([('Cały kanał…', 72, None)],
      [('I', 'doc', 360, 520, 1.4, 0.35), ('T', 'na JEDNEJ KARTCE?!', 'kartce', 800, 80, RED)],
      [('Twórca', [('M', 360, 560, 'Twórca', 'twórca'), ('T', 'co? kiedy? gdzie?', 'wychodzi', 800, 70, RED)]),
       ('Pokazuję', [('I', 'calendar', 360, 500, 1.6, 'Pokazuję'), ('T', 'dzień po dniu', 'dniu', 800, 70, BLU, True)]),
       ('Zielony', [('T', '✔ wyszło', 'Zielony', 520, 80, GREEN), ('T', '• czeka', 'Szary', 680, 80, (130, 130, 130)),
                    ('T', 'koniec z chaosem', 'chaosem', 840, 64, INK, True)])])


def noc():
    P([('Moje filmy wychodzą…', 58, None)],
      [('I', 'bed', 360, 520, 1.4, 0.35), ('T', 'gdy twórca ŚPI?!', 'śpi', 800, 84, RED)],
      [('Najlepsza', [('I', 'watch', 360, 500, 1.3, 'godzina'), ('T', 'najlepiej: 17:00', 'siedemnasta', 800, 70, RED, True)]),
       ('Ale', [('M', 220, 560, 'szkole', 'szkoła'), ('M', 500, 560, 'pracy', 'praca'), ('T', 'a twórca zajęty', 'pracy', 800, 64)]),
       ('Ja', [('I', 'chip', 360, 500, 1.3, 'Ja'), ('T', 'serwer: dzień i noc', 'noc', 800, 62, BLU, True)]),
       ('Publikuję', [('I', 'bed', 360, 500, 1.1, 'Publikuję'), ('T', 'bez komputera ✔', 'komputera', 800, 70, GREEN, True)])])


globals()[os.environ['FILM']]()
