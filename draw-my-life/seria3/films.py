"""20 filmów Draw My Life opisanych scenami. Użycie:
FILM=apple python3 films.py OUT.mp4 apple_voice.mp3 apple_words.json"""
import os
from dml_spec import *

PURPLE = (145, 70, 255)
SPG = (30, 185, 84)
SBG = (0, 112, 74)
PSB = (0, 55, 145)
FB = (24, 119, 242)
SWE = (BLUE, (250, 205, 0))
GREY = (120, 120, 120)


def apple():
    film('APPLE', (60, 60, 65), [('Trzeci założyciel…', 64, None)],
         [('M', 200, 600, 'trzeci', '???', 1.4), ('I', 'money', 490, 540, 1, 'sprzedał'),
          ('T', '800 $?!', 'osiemset', 820, 120, RED)],
         'od garażu do bilionów',
         [('Rok', [('Y', '1976', 'Rok'), ('M', 150, 540, ('Steve', 0), 'Jobs'), ('M', 320, 540, ('Steve', 1), 'Wozniak'),
                   ('I', 'garage', 545, 520, 0.9, 'garażu'), ('I', 'computer', 360, 820, 0.8, 'komputery')]),
          ('Ronald', [('M', 180, 560, 'Ronald', 'Ronald Wayne'), ('T', '10%', 'dziesięć', 480, 130, GREEN, False, 490),
                      ('T', 'firmy', 'firmy', 590, 44, INK, False, 490)]),
          ('Po', [('I', 'calendar', 200, 480, 1, 'dwunastu'), ('T', 'po 12 dniach', 'dniach', 650, 40, INK, False, 200),
                  ('A', 340, 480, 420, 'sprzedaje'), ('I', 'money', 540, 470, 1, ('osiemset', 1)),
                  ('T', 'za 800 $', ('osiemset', 1), 650, 52, RED, True, 540)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'chart', 360, 470, 1, ('udziały', 1)),
                    ('T', 'setki miliardów $', 'setki', 760, 64, GREEN, True), ('T', 'Auć.', 'Auć', 890, 100, RED)])])


def microsoft():
    film('MICROSOFT', (0, 120, 212), [('Mój największy hit…', 60, None)],
         [('I', 'money', 360, 540, 1, 'kupiłem'), ('T', '50 000 $', 'pięćdziesiąt', 800, 110, GREEN)],
         'system za grosze',
         [('Rok', [('Y', '1975', 'Rok'), ('M', 160, 560, 'Bill', 'Bill Gates'), ('M', 380, 560, 'Paul', 'Paul Allen'),
                   ('I', 'logo4', 580, 500, 0.9, 'piszą'), ('I', 'computer', 360, 820, 0.8, 'Altair'),
                   ('T', 'Altair', 'Altair', 985, 40)]),
          (('Tysiąc', 1), [('Y', '1980', ('Tysiąc', 1)), ('T', 'IBM', 'IBM', 390, 110, BLUE),
                           ('T', 'potrzebuje systemu', 'potrzebuje', 480, 40), ('I', 'doc', 200, 720, 0.8, 'gotowy'),
                           ('T', 'za grosze', 'grosze', 880, 36, INK, False, 200),
                           ('A', 310, 720, 410, 'przerabiam'), ('T', 'DOS', 'DOS', 720, 100, GREEN, True, 540),
                           ('T', 'licencje $$$', 'licencje', 880, 44, GREEN, False, 540)]),
          ('Tak', [('I', 'logo4', 360, 500, 1.5, 'Tak'), ('T', 'GIGANT', 'gigantem', 800, 110, RED)])])


def facebook():
    film('FACEBOOK', FB, [('Zaczynałem jako…', 64, None)],
         [('M', 210, 580, 'ranking', None, 1.3), ('M', 510, 580, 'ranking', None, 1.3), ('T', 'VS', 'ranking', 540, 64, RED),
          ('T', 'RANKING ZDJĘĆ?!', 'zdjęć', 800, 70, FB)],
         'od rankingu do 3 mld ludzi',
         [('Rok', [('Y', '2003', 'Rok'), ('M', 170, 560, 'Mark', 'Mark Zuckerberg'), ('I', 'computer', 500, 520, 0.9, 'stronę'),
                   ('T', 'Facemash', 'Facemash', 700, 50, RED, False, 500), ('T', 'wyłączyć!', 'wyłączyć', 860, 76, RED, True)]),
          (('Dwa', 1), [('Y', '2004', ('Dwa', 1)), ('T', 'thefacebook', 'TheFacebook', 420, 84, FB),
                        ('T', 'tylko dla studentów', 'tylko', 520, 40), ('M', 220, 760, ('studentów', 1), None, 1),
                        ('M', 360, 760, ('studentów', 1), None, 1), ('M', 500, 760, ('studentów', 1), None, 1)]),
          (('Rok', 1), [('T', 'the', ('Rok', 1), 420, 110, GREY), ('X', 250, 350, 470, 480, 'wyrzuca'),
                        ('T', 'facebook', 'słówko', 640, 110, FB, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'globe', 360, 470, 1.2, 'Dziś'), ('T', '3 mld+', 'trzy', 720, 120, FB),
                    ('T', 'użytkowników', 'użytkowników', 830, 44)])])


def mcdonalds():
    film("McDONALD'S", RED, [('Mój najsłynniejszy szef…', 54, None)],
         [('M', 200, 600, 'szef', None, 1.4), ('I', 'mixer', 480, 560, 1, 'sprzedawał'), ('T', 'MIKSERKI?!', 'mikserki', 830, 100, RED)],
         'od grilla do całego świata',
         [('Rok', [('Y', '1940', 'Rok'), ('M', 150, 540, 'Bracia', None, 1.1), ('M', 270, 540, 'Bracia', None, 1.1),
                   ('T', 'bracia McDonald', ('McDonald', 1), 680, 30, INK, False, 210),
                   ('I', 'house', 510, 500, 1, 'bar'), ('T', 'BBQ', 'grillem', 690, 54, RED, False, 510),
                   ('T', 'Kalifornia', 'Kalifornii', 850, 54, INK, True)]),
          ('Potem', [('T', 'tylko:', 'tylko', 230, 52), ('I', 'burger', 200, 480, 1, 'burgery'), ('I', 'fries', 510, 490, 1, 'frytki'),
                     ('T', 'szybko!', 'szybką', 770, 90, GREEN, True)]),
          ('Ray', [('M', 170, 560, 'Ray', 'Ray Kroc'), ('I', 'mixer', 480, 520, 1, ('mikserki', 1)),
                   ('T', 'sprzedawca mikserków', 'sprzedać', 820, 44)]),
          ('Rozwija', [('I', 'chart', 360, 470, 1.1, 'Rozwija'), ('T', 'odkupuje firmę', 'odkupuje', 760, 64, RED, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'globe', 360, 500, 1.3, 'Dziś'), ('T', 'cały świat', 'całym', 820, 84)])],
         under=(250, 200, 0))


def nike():
    film('NIKE', (240, 100, 20), [('Moje logo kosztowało…', 58, None)],
         [('I', 'swoosh', 360, 540, 1.4, 'logo'), ('T', '35 $?!', 'trzydzieści', 800, 140, RED)],
         'logo za 35 dolarów',
         [('Rok', [('Y', '1964', 'Rok'), ('M', 120, 540, 'Phil', 'Phil Knight'), ('M', 410, 540, 'trener', 'Bill Bowerman'),
                   ('I', 'shoe', 570, 400, 0.6, 'buty'), ('T', 'buty z Japonii', 'Japonii', 840, 56, INK, True)]),
          ('Sprzedają', [('I', 'van', 300, 500, 1, 'bagażnika', (90, 90, 100)), ('I', 'shoe', 570, 640, 0.55, 'Sprzedają'),
                         ('T', 'sprzedaż z bagażnika', 'samochodu', 820, 46)]),
          (('Tysiąc', 1), [('Y', '1971', ('Tysiąc', 1)), ('M', 170, 560, 'studentka', 'studentka'),
                           ('I', 'swoosh', 480, 500, 1, ('logo', 1)), ('T', '35 $', ('trzydzieści', 1), 790, 120, GREEN, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'globe', 360, 480, 1.2, 'Dziś'), ('I', 'swoosh', 360, 740, 0.8, 'zna'),
                    ('T', 'zna je cały świat', 'cały', 900, 54)])])


def adidas():
    film('ADIDAS', BLUE, [('Mój największy rywal…', 56, None)],
         [('M', 220, 620, 'rywal', None, 1.4), ('M', 500, 620, 'rywal', None, 1.4), ('T', 'VS', 'rywal', 560, 64, RED),
          ('T', 'MÓJ BRAT?!', 'brat', 840, 100, RED)],
         'wojna braci',
         [('Lata', [('Y', 'lata 20.', 'Lata'), ('M', 160, 560, 'Adolf', 'Adolf'), ('M', 320, 560, 'Rudolf', 'Rudolf'),
                    ('I', 'shoe', 540, 520, 0.8, 'szyją'), ('T', 'w pralni mamy', 'pralni', 760, 52),
                    ('I', 'flag', 360, 900, 0.5, 'Niemczech', [INK, (220, 30, 30), (250, 205, 0)])]),
          ('Tysiąc', [('Y', '1948', 'Tysiąc'), ('M', 180, 580, 'dziewięćset'), ('M', 540, 580, 'czterdziesty'),
                      ('I', 'bolt', 360, 500, 0.8, 'ósmy', RED), ('T', 'kłótnia!', ('bracia', 1), 780, 90, RED),
                      ('T', 'dzielą firmę', 'kłócą', 880, 48)]),
          (('Rudolf', 1), [('M', 180, 520, ('Rudolf', 1), 'Rudolf'), ('T', 'PUMA', 'Pumę', 700, 64, (200, 40, 40), False, 180),
                           ('M', 540, 520, ('Adolf', 1), 'Adi'), ('T', 'ADIDAS', ('zakłada', 1), 700, 64, BLUE, False, 540),
                           ('T', 'miasto na pół', 'miasteczko', 870, 60, INK, True)])])


def ikea():
    film('IKEA', (0, 81, 186), [('Zanim sprzedawałem meble,', 48, None), ('sprzedawałem…', 56, None)],
         [('I', 'matches', 360, 620, 1, 'zapałki'), ('T', 'ZAPAŁKI?!', 'zapałki', 860, 110, RED)],
         'od zapałek do mebli', [
             ('Rok', [('Y', '1943', 'Rok'), ('M', 180, 560, 'Siedemnastoletni', 'Ingvar, 17 lat'),
                      ('I', 'flag', 500, 480, 0.9, 'Szwecji', SWE), ('T', 'Szwecja', 'Szwecji', 620, 44, INK, False, 500),
                      ('T', 'zakłada firmę', 'zakłada', 830, 60, INK, True)]),
             ('Sprzedaje', [('I', 'matches', 180, 520, 0.8, ('zapałki', 1)), ('T', 'długopisy', 'długopisy', 440, 46, INK, False, 500),
                            ('T', 'nasiona', 'nasiona', 530, 46, INK, False, 500), ('T', 'I · K · E · A', 'nazwa', 760, 90, (0, 81, 186), True),
                            ('T', 'Ingvar Kamprad Elmtaryd Agunnaryd', 'inicjały', 870, 28)]),
             ('Potem', [('I', 'box', 360, 480, 1.4, 'Potem'), ('T', 'płaskie paczki', 'płaskich', 720, 70, INK, True)]),
             ('Dziś', [('D', 'Dziś'), ('I', 'globe', 360, 480, 1.2, 'Dziś'), ('T', 'skręca cały świat', 'skręca', 770, 60)])],
         under=(250, 205, 0))


def twitter():
    film('TWITTER', (29, 161, 242), [('Byłem planem B…', 70, None)],
         [('I', 'mic', 360, 560, 1.2, 'planem'), ('T', 'PODCASTY?!', ('podcast', 0), 830, 100, PURPLE)],
         'plan B, który wypalił',
         [('Rok', [('Y', '2005', 'Rok'), ('I', 'mic', 200, 520, 1, 'Odeo'), ('T', 'Odeo', 'Odeo', 700, 56, INK, False, 200),
                   ('I', 'apple', 520, 500, 0.9, 'Apple'), ('T', 'iTunes', 'iTunes', 700, 48, INK, False, 520),
                   ('T', 'kłopot!', 'kłopot', 860, 90, RED, True)]),
          ('Jack', [('M', 170, 560, 'Jack', 'Jack Dorsey'), ('I', 'phone', 500, 520, 1, 'statusy'), ('T', 'SMS', 'SMS', 520, 50, BLUE, False, 500),
                    ('T', 'krótkie statusy', 'krótkie', 830, 60, INK, True)]),
          (('Dwa', 1), [('Y', '2006', ('Dwa', 1)), ('I', 'bird', 360, 480, 1.4, ('Dwa', 1)), ('T', 'pierwszy wpis', 'pierwszy', 730, 70, INK, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'bird', 210, 520, 0.9, 'Dziś'), ('A', 340, 520, 430, 'nazywam'), ('T', 'X', 'X', 520, 180, INK, False, 540)])])


def pepsi():
    film('PEPSI', (0, 70, 180), [('Na początku nazywałem się…', 50, None)],
         [('I', 'bottle', 360, 580, 1.2, 'nazywałem'), ('T', '„NAPÓJ BRADA”?!', 'Brada', 850, 80, BLUE)],
         'od apteki do coli',
         [('Rok', [('Y', '1893', 'Rok'), ('M', 180, 560, 'Aptekarz', 'Caleb Bradham'), ('I', 'bottle', 500, 520, 1, 'miesza'),
                   ('T', 'na trawienie', 'trawienie', 830, 60, INK, True)]),
          ('Klienci', [('M', 160, 600, 'Klienci'), ('M', 290, 600, 'Klienci'), ('I', 'chat', 500, 440, 1, 'mówią'),
                       ('T', 'Napój Brada', ('Napój', 2), 770, 70, BLUE)]),
          (('Tysiąc', 1), [('Y', '1898', ('Tysiąc', 1)), ('I', 'can', 360, 500, 1.3, ('dziewięćdziesiąty', 1), BLUE),
                           ('T', 'Pepsi-Cola', ('Pepsi', 1), 770, 90, BLUE, True)]),
          ('Potem', [('I', 'chartdown', 360, 480, 1, 'Potem'), ('T', '2× bankructwo', 'bankrutuję', 770, 76, RED)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'can', 210, 520, 1, 'walczę', BLUE), ('T', 'VS', 'walczę', 520, 70, RED),
                    ('I', 'can', 510, 520, 1, 'Colą', RED), ('T', 'cały świat', 'całym', 810, 70)])],
         under=RED)


def redbull():
    film('RED BULL', (220, 30, 60), [('Zanim byłem austriacki,', 52, None), ('byłem…', 60, None)],
         [('I', 'flag', 360, 560, 1, 'austriacki', [(237, 41, 57), WHITE, (237, 41, 57)]), ('X', 220, 470, 500, 650, ('byłem', 1)),
          ('T', 'TAJSKI?!', 'tajski', 830, 120, RED)],
         'napój z Tajlandii',
         [('Rok', [('Y', '1982', 'Rok'), ('M', 170, 560, 'Austriak', 'D. Mateschitz'), ('I', 'plane', 500, 430, 0.9, 'Tajlandii'),
                   ('T', 'Tajlandia', 'Tajlandii', 560, 44, INK, False, 500), ('T', 'Krating Daeng', 'Krating', 770, 64, RED, True),
                   ('T', '= czerwony byk', 'czerwony', 860, 46)]),
          ('Zmęczenie', [('M', 200, 600, 'Zmęczenie', None, 1.4), ('I', 'bolt', 470, 520, 1, 'znika'),
                         ('T', 'energia!', 'znika', 790, 90, GREEN), ('T', 'umowa z twórcą', 'Dogaduje', 890, 46, INK, True)]),
          (('Tysiąc', 1), [('Y', '1987', ('Tysiąc', 1)), ('I', 'can', 360, 500, 1.3, 'wychodzę', BLUE),
                           ('T', 'Austria', 'Austrii', 770, 64, INK, True), ('T', '+ bąbelki', 'bąbelkami', 860, 54)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'globe', 360, 500, 1.3, 'Dziś'), ('T', 'cały świat', 'całym', 810, 76)])],
         under=(250, 200, 0))


def toyota():
    film('TOYOTA', (235, 10, 30), [('Zanim robiłem samochody,', 52, None), ('robiłem…', 60, None)],
         [('I', 'car', 360, 520, 1, 'samochody', RED), ('X', 140, 420, 580, 600, ('robiłem', 1)),
          ('I', 'loom', 360, 760, 0.8, 'krosna'), ('T', 'KROSNA?!', 'krosna', 930, 100, RED)],
         'od krosna do aut',
         [('Sakichi', [('M', 170, 560, 'Sakichi', 'Sakichi Toyoda'), ('I', 'loom', 480, 500, 1, 'krosno'),
                       ('T', 'automatyczne krosno', 'automatyczne', 810, 52, INK, True)]),
          ('Jego', [('M', 160, 560, 'syn', 'syn'), ('I', 'doc', 380, 480, 0.8, 'patent'), ('T', 'patent', 'patent', 630, 40, INK, False, 380),
                    ('I', 'money', 580, 480, 1, 'pieniądze'), ('I', 'car', 360, 860, 0.9, ('samochody', 1), BLUE)]),
          ('Tysiąc', [('Y', '1937', 'Tysiąc'), ('I', 'factory', 360, 520, 1.2, 'powstaje'), ('T', 'TOYOTA', ('Toyota', 1), 790, 110, RED)]),
          ('Nazwę', [('T', 'TOYODA', ('Toyoda', 1), 420, 90, GREY), ('X', 170, 370, 550, 470, 'bo'),
                     ('T', 'TOYOTA', 'nowa', 600, 100, RED), ('T', '8 kresek = szczęście', 'osiem', 770, 54, GREEN, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'car', 360, 500, 1.1, 'Dziś', RED), ('T', 'jeden z największych', 'największych', 760, 58, INK, True)])])


def sony():
    film('SONY', INK, [('Mój pierwszy produkt…', 58, None)],
         [('I', 'pot', 360, 580, 1.2, 'produkt'), ('I', 'soot', 470, 410, 0.8, 'przypalał'), ('T', 'PRZYPALAŁ RYŻ?!', 'ryż', 830, 80, RED)],
         'od garnka do Walkmana',
         [('Rok', [('Y', '1946', 'Rok'), ('T', 'Tokio po wojnie', 'Tokio', 340, 50), ('M', 125, 600, 'Masaru', 'Masaru Ibuka'),
                   ('M', 375, 600, 'Akio', 'Akio Morita'), ('I', 'pot', 595, 580, 0.65, 'garnek')]),
          (('ryż', 2), [('I', 'pot', 360, 500, 1.2, ('ryż', 2)), ('I', 'soot', 360, 360, 0.8, 'przypalony'),
                        ('T', 'przypalony albo surowy', 'przypalony', 730, 46), ('T', 'KLAPA', 'Klapa', 850, 110, RED, True)]),
          ('Potem', [('I', 'tape', 200, 420, 0.8, 'magnetofon'), ('I', 'radio', 510, 430, 0.8, 'radio'),
                     ('I', 'headset', 360, 700, 0.9, 'Walkman', ORANGE), ('T', 'Walkman', 'Walkman', 880, 60, INK, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'gamepad', 360, 520, 1.3, 'PlayStation', PSB), ('T', 'PlayStation', 'PlayStation', 770, 76, PSB)])])


def pokemon():
    film('POKÉMON', (230, 180, 0), [('Powstałem, bo jeden chłopiec…', 46, None)],
         [('M', 220, 620, 'chłopiec', None, 1.4), ('I', 'bug', 490, 570, 0.9, 'zbierał'), ('T', 'ZBIERAŁ ROBAKI?!', 'robaki', 850, 76, GREEN)],
         'gra o łapaniu robaków',
         [('Satoshi', [('M', 170, 560, 'Satoshi', 'Satoshi Tajiri'), ('I', 'bug', 560, 560, 0.6, 'łapie'), ('I', 'bug', 420, 470, 0.6, 'owady'),
                       ('T', 'Japonia', 'Japonii', 830, 60, INK, True)]),
          ('Dorasta', [('M', 170, 560, 'Dorasta', 'Satoshi'), ('I', 'handheld', 480, 520, 1, 'kocha'), ('T', 'kocha gry', 'gry', 830, 70, RED)]),
          ('Widzi', [('I', 'handheld', 120, 470, 0.7, 'Widzi'), ('I', 'handheld', 600, 470, 0.7, 'Widzi'),
                     ('I', 'cable', 360, 500, 1.2, 'kabel'), ('I', 'bug', 360, 420, 0.5, ('robaki', 1)),
                     ('T', 'a gdyby…?', 'gdyby', 740, 80, INK, True)]),
          ('Sześć', [('T', '6 lat pracy', 'Sześć', 380, 90), ('I', 'calendar', 360, 620, 1, 'lat')]),
          ('Tysiąc', [('Y', '1996', 'Tysiąc'), ('I', 'handheld', 240, 520, 1, 'wychodzę'), ('I', 'star', 500, 500, 1.3, 'Złap'),
                      ('T', 'Złap je wszystkie!', 'Złap', 810, 64, RED, True)])],
         under=BLUE)


def whatsapp():
    film('WHATSAPP', (37, 211, 102), [('Facebook go nie zatrudnił…', 50, None)],
         [('M', 200, 620, 'chciał', None, 1.4), ('X', 110, 470, 290, 720, 'zatrudnić'), ('I', 'money', 490, 560, 1, 'kupił'),
          ('T', '19 mld $', 'dziewiętnaście', 840, 110, GREEN)],
         'najlepsza zemsta',
         [('Rok', [('Y', '2009', 'Rok'), ('M', 180, 560, 'Briana', 'Brian Acton'), ('I', 'doc', 490, 500, 0.8, 'odrzuca'),
                   ('X', 410, 390, 570, 610, 'rekrutacji'), ('T', 'odrzucony', 'rekrutacji', 830, 70, RED)]),
          ('tym', [('M', 140, 560, ('Acton', 1), 'Brian'), ('M', 330, 560, 'Jan', 'Jan Koum'), ('I', 'phone', 540, 520, 1, 'tworzą'),
                   ('T', 'bez reklam', 'Bez', 830, 60, INK, True), ('T', 'prosty czat', 'czat', 910, 44, (37, 160, 90))]),
          (('Dwa', 1), [('Y', '2014', ('Dwa', 1)), ('T', 'Facebook', ('Facebook', 2), 380, 80, FB), ('I', 'money', 360, 570, 1, 'płaci'),
                        ('T', '19 mld $', ('dziewiętnaście', 1), 790, 120, GREEN, True)]),
          ('Niezła', [('T', 'NIEZŁA ZEMSTA', 'Niezła', 480, 80, RED), ('I', 'trophy', 360, 720, 0.9, 'Niezła')])])


def spotify():
    film('SPOTIFY', SPG, [('Powstałem…', 76, None)],
         [('I', 'pirate', 360, 560, 1.1, 'żeby'), ('X', 220, 420, 500, 710, 'pokonać'), ('T', 'ŻEBY POKONAĆ PIRATÓW', 'piratów', 850, 56, SPG)],
         'muzyka zamiast piractwa',
         [('Rok', [('Y', '2006', 'Rok'), ('I', 'flag', 540, 230, 0.45, 'Szwecja', SWE), ('I', 'computer', 200, 520, 0.9, 'ściągają'),
                   ('I', 'pirate', 510, 520, 0.8, 'pirackich'), ('T', 'wszyscy piracą', 'Wszyscy', 810, 54)]),
          ('Daniel', [('M', 160, 560, 'Daniel', 'Daniel Ek'), ('M', 420, 560, 'Martin', 'Martin Lorentzon'),
                      ('T', 'szybciej niż piractwo', 'szybszego', 810, 50, INK, True), ('T', 'i legalnie!', 'legalnego', 900, 60, SPG)]),
          (('Dwa', 1), [('Y', '2008', ('Dwa', 1)), ('I', 'note', 360, 500, 1.4, 'startuję'), ('T', 'start!', 'startuję', 780, 100, SPG)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'headset', 360, 470, 1.3, 'Dziś', SPG), ('T', '600 mln+', 'sześćset', 760, 120, SPG),
                    ('T', 'słuchaczy', 'ludzi', 870, 46)])])


def starbucks():
    film('STARBUCKS', SBG, [('Na początku…', 72, None)],
         [('I', 'cup', 360, 580, 1.2, 'sprzedawałem'), ('X', 230, 440, 490, 710, 'picia'), ('T', 'BEZ KAWY DO PICIA?!', 'picia', 860, 64, SBG)],
         'od ziaren do kawiarni',
         [('Rok', [('Y', '1971', 'Rok'), ('T', 'Seattle', 'Seattle', 350, 54, INK, True), ('I', 'beans', 220, 560, 1.3, 'ziarna'),
                   ('I', 'mixer', 510, 560, 0.8, 'ekspresy', (140, 140, 150)), ('T', 'tylko ziarna', 'tylko', 830, 60)]),
          ('Howard', [('M', 170, 560, 'Howard', 'Howard Schultz'), ('T', 'Włochy', 'Włoch', 420, 60, INK, True, 500),
                      ('I', 'cup', 500, 620, 0.8, 'kawiarnie'), ('T', 'espresso!', 'espresso', 840, 70, SBG)]),
          ('Właściciele', [('M', 170, 560, 'Właściciele'), ('M', 300, 560, 'Właściciele'), ('T', 'nie chcą!', 'chcą', 450, 60, RED, False, 520),
                           ('T', 'więc otwiera swoją', 'otwiera', 770, 56), ('T', 'i kupuje Starbucks', 'kupuje', 860, 52, SBG, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'cup', 360, 520, 1.3, 'Dziś'), ('T', 'na każdym rogu', 'każdym', 830, 72)])])


def playdoh():
    film('PLAY-DOH', (240, 140, 30), [('Zanim byłem zabawką,', 54, None)],
         [('I', 'roll', 360, 540, 1, 'czyściłem'), ('T', 'CZYŚCIŁEM TAPETY?!', 'tapety', 810, 66, RED)],
         'od tapet do zabawki',
         [('Lata', [('Y', 'lata 30.', 'Lata'), ('I', 'factory', 200, 520, 0.9, 'Firma'), ('T', 'Kutol', 'Kutol', 700, 54, INK, False, 200),
                    ('I', 'roll', 520, 500, 0.8, 'czyszczenia'), ('I', 'soot', 500, 500, 0.6, 'sadzy'),
                    ('T', 'czyści sadzę', 'sadzy', 850, 60, INK, True)]),
          ('Ludzie', [('I', 'chartdown', 360, 470, 1, 'nikt'), ('T', 'nikt nie kupuje', 'nikt', 770, 70, RED)]),
          ('Nauczycielka', [('M', 160, 560, 'Nauczycielka', 'Kay Zufall'), ('M', 390, 600, 'dzieciom', None, 0.9),
                            ('M', 530, 600, 'dzieciom', None, 0.9), ('I', 'clay', 440, 820, 1, 'lepienia')]),
          ('Tysiąc', [('Y', '1956', 'Tysiąc'), ('I', 'clay', 360, 500, 1.3, 'zostaję'), ('T', 'ZABAWKA!', ('zabawk', 1), 760, 100, (240, 140, 30)),
                      ('T', 'uratowały mnie dzieci', 'Uratowały', 870, 46, INK, True)])],
         under=BLUE)


def folia():
    film('FOLIA BĄBELKOWA', (90, 140, 190), [('Miałem być…', 76, None)],
         [('I', 'roll', 360, 560, 1.1, 'być'), ('T', 'TAPETĄ?!', 'tapetą', 830, 120, (90, 140, 190))],
         'nieudana tapeta',
         [('Rok', [('Y', '1957', 'Rok'), ('M', 160, 560, 'Dwaj'), ('M', 300, 560, 'Dwaj'), ('T', 'dwaj inżynierowie', 'inżynierowie', 700, 32, INK, False, 230),
                   ('I', 'bubbles', 530, 520, 0.9, 'sklejają')]),
          ('Jako', [('I', 'roll', 200, 460, 0.8, 'Jako'), ('X', 100, 340, 300, 580, 'klapa'),
                    ('I', 'greenhouse', 520, 470, 0.8, ('Jako', 1)), ('X', 410, 370, 630, 560, ('klapa', 1)),
                    ('T', 'klapa × 2', ('klapa', 1), 770, 80, RED)]),
          (('Tysiąc', 1), [('Y', '1961', ('Tysiąc', 1)), ('T', 'IBM', 'IBM', 340, 90, BLUE), ('I', 'computer', 360, 530, 1, 'pakuje'),
                           ('I', 'bubbles', 360, 830, 0.9, 'komputery')]),
          ('Dziś', [('D', 'Dziś'), ('I', 'bubbles', 360, 520, 1.3, 'Dziś'), ('T', 'POP! POP!', 'strzelać', 830, 100, RED)])])


def twitch():
    film('TWITCH', PURPLE, [('Zaczynałem od jednego gościa…', 46, None)],
         [('M', 360, 660, 'gościa', None, 1.6), ('I', 'camera', 360, 440, 0.5, 'kamerą'), ('T', 'Z KAMERĄ NA GŁOWIE?!', 'głowie', 900, 62, PURPLE)],
         'życie na żywo',
         [('Rok', [('Y', '2007', 'Rok'), ('M', 190, 640, 'Justin', 'Justin Kan', 1.4), ('I', 'camera', 190, 490, 0.45, 'kamerę'),
                   ('T', 'NA ŻYWO 24/7', 'żywo', 420, 46, RED, False, 490), ('I', 'tv', 490, 620, 0.8, 'nadaje')]),
          ('Tak', [('T', 'Justin.tv', ('Justin', 1), 400, 90), ('I', 'tv', 360, 610, 1, 'Najwięcej'),
                   ('T', 'granie!', 'granie', 830, 90, PURPLE, True)]),
          (('Dwa', 1), [('Y', '2011', ('Dwa', 1)), ('T', 'Twitch', 'powstaję', 480, 130, PURPLE), ('I', 'gamepad', 360, 720, 1, 'ja', PURPLE)]),
          ('Trzy', [('T', 'Amazon', 'Amazon', 380, 90, ORANGE), ('I', 'money', 360, 570, 1, 'kupuje'),
                    ('T', '~1 mld $', 'miliard', 790, 110, GREEN, True)])])


def roblox():
    film('ROBLOX', (220, 40, 40), [('Na początku nazywałem się…', 50, None)],
         [('I', 'brick', 360, 540, 1.2, 'nazywałem', (220, 40, 40)), ('T', 'DYNABLOCKS?!', 'DynaBlocks', 820, 90, RED)],
         'roboty plus klocki',
         [('David', [('M', 125, 560, 'David', 'D. Baszucki'), ('M', 375, 560, 'Erik', 'Erik Cassel'),
                     ('I', 'computer', 595, 520, 0.55, 'program'), ('T', 'symulacja fizyki dla szkół', 'symulacji', 830, 42, INK, True)]),
          ('Rok', [('Y', '2004', 'Rok'), ('I', 'brick', 360, 520, 1.2, 'tworzą', BLUE), ('T', 'DynaBlocks', ('DynaBlocks', 1), 770, 90, BLUE)]),
          ('Potem', [('I', 'robot', 190, 520, 0.9, 'roboty'), ('T', '+', 'plus', 540, 90, INK, False, 360),
                     ('I', 'brick', 530, 560, 0.8, 'klocki', RED), ('T', 'ROBLOX', ('Roblox', 1), 830, 120, RED, True)]),
          (('Dwa', 1), [('Y', '2006', ('Dwa', 1)), ('T', 'start!', 'startuję', 560, 120, GREEN)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'robot', 190, 560, 0.8, 'Dziś'), ('I', 'robot', 360, 560, 0.8, 'ponad'),
                    ('I', 'robot', 530, 560, 0.8, 'sto'), ('T', '100 mln+ dziennie', 'milionów', 810, 70, RED, True)])])


globals()[os.environ['FILM']]()
