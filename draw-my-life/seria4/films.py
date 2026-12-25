"""50 filmów Draw My Life (seria 4) opisanych scenami. Użycie:
FILM=ferrari python3 films.py OUT.mp4 ferrari_voice.mp3 ferrari_words.json"""
import os
from dml_spec import *

GREY = (120, 120, 120)
NV = (118, 185, 0)
XB = (16, 124, 16)
PURP = (145, 70, 200)


# ---------------- auta ----------------
def ferrari():
    film('FERRARI', RED, [('Mój słynny koń…', 66, None)],
         [('I', 'horse', 360, 560, 1.2, 'koń'), ('I', 'plane', 360, 830, 0.7, 'pilota'), ('T', 'z I wojny?!', 'wojny', 1000, 70, RED)],
         'koń, który przynosi szczęście',
         [('Enzo', [('M', 200, 580, 'Enzo', 'Enzo Ferrari'), ('I', 'car', 470, 620, 0.7, 'ściga', RED),
                    ('T', 'kierowca Alfa Romeo', 'Alfa', 830, 44, INK, True)]),
          ('Tysiąc', [('Y', '1923', 'Tysiąc'), ('I', 'plane', 200, 470, 0.6, ('pilota', 1)), ('T', 'F. Baracca', 'Baracci', 600, 40, INK, False, 200),
                      ('M', 520, 560, 'matka', 'mama pilota', 1.1), ('I', 'horse', 360, 830, 0.8, 'znak'),
                      ('T', 'na szczęście!', 'syna', 1020, 54, GREEN, True)]),
          ('Mówi', [('I', 'horse', 360, 520, 1.1, 'Mówi'), ('I', 'star', 590, 360, 0.7, 'szczęście')]),
          (('Tysiąc', 1), [('Y', '1947', ('Tysiąc', 1)), ('I', 'car', 360, 560, 1, 'rusza', RED), ('T', 'pierwsze Ferrari', ('pierwsze', 1), 820, 64, RED, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'horse', 360, 520, 1, 'Dziś'), ('T', 'symbol prędkości', 'prędkości', 840, 64, RED)])],
         under=(250, 215, 70))


def porsche():
    film('PORSCHE', (60, 60, 65), [('Mój twórca zaprojektował…', 52, None)],
         [('M', 200, 560, 'twórca', 'F. Porsche', 1.3), ('I', 'car', 500, 620, 0.6, 'zaprojektował', BLUE), ('T', 'GARBUSA?!', 'Garbusa', 850, 100, RED)],
         'auto ojca, marzenie syna',
         [('Ferdinand', [('M', 180, 560, 'Ferdinand', 'Ferdinand'), ('I', 'doc', 500, 470, 0.8, 'projektuje'),
                         ('I', 'car', 480, 760, 0.6, 'Volkswagena', BLUE), ('T', 'Garbus', ('Garbusa', 1), 940, 54, BLUE, False, 480)]),
          ('wojnie', [('M', 200, 560, 'Ferry', 'syn Ferry'), ('I', 'bulb', 500, 480, 0.9, 'chce'), ('T', 'auto sportowe!', 'sportowego', 830, 64, RED, True)]),
          ('Tysiąc', [('Y', '1948', 'Tysiąc'), ('I', 'factory', 360, 480, 0.9, 'tartaku'), ('T', 'stary tartak, Austria', 'Austrii', 680, 44),
                      ('I', 'car', 360, 880, 0.8, 'buduje', (190, 190, 195)), ('T', '356', 'trzysta', 1040, 80, RED, True)]),
          ('Silnik', [('I', 'car', 360, 520, 1, 'Silnik', (190, 190, 195)), ('A', 560, 760, 420, 'tyłu'), ('T', 'silnik z tyłu', 'tyłu', 860, 64, RED)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'trophy', 360, 520, 1, 'Dziś'), ('T', 'marzenie kierowców', 'marzeniem', 840, 58, RED, True)])],
         under=RED)


def volkswagen():
    film('VOLKSWAGEN', BLUE, [('Moja fabryka po wojnie…', 56, None)],
         [('I', 'factory', 360, 560, 1.2, 'fabryka'), ('X', 200, 420, 520, 700, 'gruzach'), ('T', 'W GRUZACH?!', 'gruzach', 880, 90, RED)],
         'samochód dla ludu',
         [(('Moja', 1), [('T', 'Volks + Wagen', 'nazwa', 400, 80, BLUE), ('T', '= samochód ludowy', 'ludowy', 520, 56, INK, True),
                    ('M', 200, 760, 'ludowy', None, 1), ('M', 360, 760, 'ludowy', None, 1), ('M', 520, 760, 'ludowy', None, 1)]),
          ('Lata', [('I', 'car', 360, 520, 1, 'Garbus', BLUE), ('T', 'Garbus', 'Garbus', 750, 80, BLUE), ('I', 'factory', 360, 920, 0.8, ('fabryka', 1))]),
          ('Tysiąc', [('Y', '1945', 'Tysiąc'), ('I', 'factory', 360, 500, 1, ('fabryka', 2)), ('X', 220, 380, 500, 620, 'zniszczona'),
                      ('T', 'zniszczona', 'zniszczona', 780, 70, RED)]),
          ('Brytyjski', [('M', 180, 560, 'major', 'Ivan Hirst'), ('I', 'doc', 470, 480, 0.8, 'zamawia'),
                         ('I', 'car', 470, 760, 0.6, 'auta', BLUE), ('T', 'ratuje zakład!', 'ratuje', 960, 64, GREEN, True)]),
          (('Garbus', 1), [('I', 'car', 360, 520, 1.1, ('Garbus', 1), BLUE), ('T', '20 mln+', 'dwudziestu', 800, 110, GREEN, True)])])


def ford():
    film('FORD', BLUE, [('Moja pierwsza firma upadła…', 50, None)],
         [('I', 'chartdown', 360, 520, 1, 'upadła'), ('T', 'a druga to', 'druga', 760, 52), ('T', 'CADILLAC?!', 'Cadillakiem', 880, 100, RED)],
         'auto dla każdego',
         [('Rok', [('Y', '1901', 'Rok'), ('M', 200, 560, 'Henry', 'Henry Ford'), ('I', 'factory', 500, 500, 0.8, 'zamyka'),
                   ('X', 400, 400, 600, 600, 'zamyka')]),
          ('Odchodzi', [('I', 'factory', 360, 500, 0.9, 'drugiej'), ('A', 200, 760, 520, 'zmienia'), ('T', 'Cadillac', 'Cadillaca', 880, 90, RED, True)]),
          (('Tysiąc', 1), [('Y', '1903', ('Tysiąc', 1)), ('T', 'Ford Motor', 'zakłada', 500, 90, BLUE), ('I', 'car', 360, 800, 0.8, 'mnie', INK)]),
          (('Tysiąc', 2), [('Y', '1913', ('Tysiąc', 2)), ('I', 'car', 170, 520, 0.4, 'taśma', INK), ('I', 'car', 360, 520, 0.4, 'taśma', INK),
                           ('I', 'car', 550, 520, 0.4, 'produkcyjna', INK), ('A', 120, 650, 600, 'produkcyjna'), ('T', 'taśma!', 'produkcyjna', 780, 80, GREEN),
                           ('T', 'Model T dla każdego', 'Model', 960, 56, BLUE, True)])])


def honda():
    film('HONDA', RED, [('Toyota odrzuciła…', 70, None)],
         [('I', 'ring', 360, 560, 1.3, 'pierwsze'), ('X', 220, 420, 500, 700, 'odrzuciła'), ('T', 'MOJE CZĘŚCI?!', 'części', 880, 90, RED)],
         'od tłoków do robotów',
         [('Soichiro', [('M', 200, 560, 'Soichiro', 'Soichiro Honda'), ('I', 'ring', 500, 520, 0.8, 'pierścienie'),
                        ('T', 'pierścienie tłokowe', 'tłokowe', 800, 52)]),
          (('Toyota', 1), [('T', 'TOYOTA', ('Toyota', 1), 380, 90, RED), ('I', 'ring', 360, 600, 0.8, 'odrzuca'), ('X', 240, 480, 480, 720, 'słabe'),
                      ('T', 'za słabe', 'słabe', 860, 70, RED)]),
          ('Uczy', [('I', 'books', 360, 480, 1, 'Uczy'), ('I', 'doc', 360, 760, 0.8, 'zamówienie'), ('T', 'zamówienie!', 'zamówienie', 940, 64, GREEN, True)]),
          ('Wojna', [('I', 'factory', 360, 520, 1, 'Wojna'), ('X', 220, 400, 500, 640, 'niszczą'), ('T', 'wojna + trzęsienie ziemi', 'trzęsienie', 800, 46, RED)]),
          (('Tysiąc', 0), [('Y', '1946', ('Tysiąc', 0)), ('T', 'silniczek + rower', 'silniczki', 480, 64, INK, True),
                           ('I', 'bolt', 360, 760, 0.8, 'rowerów')]),
          ('Dziś', [('D', 'Dziś'), ('I', 'car', 200, 520, 0.5, 'auta', RED), ('I', 'robot', 520, 520, 0.7, 'roboty'),
                    ('T', 'auta, motocykle, roboty', 'motocykle', 820, 50, RED)])])


# ---------------- technologia ----------------
def nvidia():
    film('NVIDIA', NV, [('Powstałem przy stoliku…', 58, None)],
         [('I', 'burger', 360, 560, 1.1, 'stoliku'), ('T', 'W KNAJPIE?!', 'knajpie', 860, 100, NV)],
         'od knajpy do AI',
         [('Rok', [('Y', '1993', 'Rok'), ('M', 140, 600, 'Jensen', 'Jensen Huang', 1.1), ('M', 330, 600, 'dwaj', None, 1.1),
                   ('M', 500, 600, 'koledzy', None, 1.1), ('I', 'cup', 600, 390, 0.6, 'restauracji'), ('T', "Denny's", "Denny's", 880, 70, RED, True)]),
          ('Mój', [('I', 'chip', 360, 500, 1, 'układ'), ('X', 220, 360, 500, 640, 'klapa'), ('T', 'prawie bankrut', 'bankrutuję', 800, 64, RED, True)]),
          ('Potem', [('I', 'chip', 220, 520, 0.8, 'karty'), ('I', 'gamepad', 500, 540, 0.9, 'graczy'), ('T', 'karty graficzne', 'graficzne', 820, 64, NV, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'chip', 360, 480, 1.1, 'chipy'), ('I', 'robot', 360, 800, 0.7, 'inteligencję'),
                    ('T', 'AI', 'sztuczną', 1000, 110, NV)])])


def xbox():
    film('XBOX', XB, [('Moja nazwa to skrót od…', 56, None)],
         [('T', 'DirectX', 'DirectX', 560, 110, XB), ('T', '+ Box', 'Box', 720, 110, INK, True)],
         'odpowiedź na PlayStation',
         [('Koniec', [('M', 120, 600, 'czterech', None, 1), ('M', 270, 600, 'czterech', None, 1), ('M', 420, 600, 'inżynierów', None, 1),
                      ('M', 570, 600, 'inżynierów', None, 1), ('T', 'Microsoft', 'Microsoftu', 400, 60, BLUE)]),
          ('boi', [('I', 'gamepad', 200, 520, 0.9, 'PlayStation', (0, 55, 145)), ('A', 330, 520, 450, 'zabierze'), ('I', 'computer', 560, 500, 0.6, 'komputerów'),
                   ('T', 'zabierze graczy!', 'graczy', 800, 64, RED, True)]),
          ('Składają', [('I', 'computer', 200, 520, 0.6, 'laptopów'), ('A', 330, 520, 430, 'Składają'), ('I', 'controller', 540, 540, 1, 'konsolę'),
                        ('T', 'konsola z części laptopów', 'części', 820, 44)]),
          ('Szefowie', [('T', 'TAK!', 'zgadzają', 520, 130, GREEN)]),
          (('Dwa', 0), [('Y', '2001', ('Dwa', 0)), ('I', 'controller', 360, 520, 1.3, 'startuję'), ('T', 'Xbox + Halo', 'Halo', 820, 80, XB, True)])])


def yahoo():
    film('YAHOO!', PURP, [("Mogłem kupić Google'a…", 58, None)],
         [('T', 'Google', ("Google'a", 0), 540, 100, BLUE), ('I', 'money', 360, 760, 0.9, 'milion'), ('T', 'za 1 mln $?!', 'dolarów', 950, 80, RED)],
         'spis stron dwóch studentów',
         [('Rok', [('Y', '1994', 'Rok'), ('M', 200, 560, 'Jerry', 'Jerry Yang'), ('M', 480, 560, 'David', 'David Filo'),
                   ('I', 'doc', 360, 860, 0.8, 'spis'), ('T', 'spis ulubionych stron', 'ulubionych', 1020, 44)]),
          ('Nazywa', [('T', "Przewodnik Jerry'ego", 'Przewodnik', 480, 54, PURP), ('T', 'i Davida', 'Davida', 580, 54, PURP),
                      ('I', 'globe', 360, 820, 0.9, 'Przewodnik')]),
          (('Tysiąc', 1), [('Y', '1998', ('Tysiąc', 1)), ('T', 'Google', ("Google'a", 1), 420, 100, BLUE), ('T', 'za 1 mln $?', 'proponują', 560, 60),
                      ('M', 360, 780, 'Odmawiam', 'Yahoo'), ('T', 'NIE', 'Odmawiam', 1000, 100, RED)]),
          ('Wielki', [('I', 'chartdown', 360, 520, 1.1, 'Wielki'), ('T', 'wielki błąd', 'błąd', 820, 90, RED, True)])])


def ebay():
    film('eBay', BLUE, [('Pierwszą rzeczą sprzedaną u mnie był…', 42, None)],
         [('I', 'tube', 360, 560, 1.2, 'wskaźnik', (90, 90, 100)), ('T', 'ZEPSUTY LASER?!', 'laserowy', 840, 80, RED)],
         'aukcje dla każdego',
         [('Rok', [('Y', '1995', 'Rok'), ('M', 200, 560, 'Pierre', 'P. Omidyar'), ('I', 'computer', 500, 520, 0.8, 'stronę'),
                   ('T', 'AuctionWeb', 'aukcjami', 820, 64, BLUE, True)]),
          ('Wystawia', [('I', 'tube', 360, 500, 1, 'Wystawia', (90, 90, 100)), ('X', 200, 400, 520, 600, ('zepsuty', 1)),
                        ('T', 'zepsuty!', ('zepsuty', 1), 760, 80, RED)]),
          ('Ktoś', [('M', 200, 560, 'Ktoś', 'kupujący'), ('I', 'money', 480, 540, 1, 'kupuje'), ('T', '14,83 $', 'piętnaście', 820, 100, GREEN, True)]),
          ('Okazuje', [('I', 'tube', 200, 480, 0.6, 'kolekcjoner', (90, 90, 100)), ('I', 'tube', 520, 480, 0.6, 'kolekcjoner', (90, 90, 100)),
                       ('I', 'tube', 360, 640, 0.6, 'kolekcjoner', (90, 90, 100)), ('T', 'kolekcjoner zepsutych!', 'zepsutych', 860, 52, RED, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'box', 360, 520, 1.2, 'Dziś'), ('T', 'sprzedaję wszystko', 'wszystko', 820, 64, BLUE)])])


def hp():
    film('HP', BLUE, [('Mój pierwszy klient…', 62, None)],
         [('I', 'mouse', 360, 560, 1.1, 'klient'), ('T', 'WALT DISNEY?!', 'Disney', 860, 90, RED)],
         'garaż w Palo Alto',
         [('Rok', [('Y', '1939', 'Rok'), ('M', 150, 600, 'Bill', 'B. Hewlett', 1.1), ('M', 330, 600, 'Dave', 'D. Packard', 1.1),
                   ('I', 'garage', 545, 560, 0.8, 'garażu')]),
          ('Ich', [('I', 'radio', 360, 500, 1.1, 'generator'), ('T', 'generator dźwięku', 'dźwięku', 760, 60)]),
          (('Disney', 1), [('I', 'mouse', 200, 500, 0.8, ('Disney', 1)), ('T', 'x8', 'osiem', 500, 120, GREEN, False, 520),
                      ('T', 'do filmu „Fantazja”', 'Fantazja', 820, 52, INK, True)]),
          ('Rzut', [('I', 'money', 360, 500, 1, 'monetą'), ('T', 'Hewlett-Packard', 'nazwie', 800, 64, BLUE)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'computer', 220, 540, 0.8, 'komputery'), ('I', 'doc', 520, 520, 0.8, 'drukarki'),
                    ('T', 'komputery i drukarki', 'drukarki', 820, 54, BLUE)])])


# ---------------- rozrywka ----------------
def disney():
    film('DISNEY', BLUE, [('Straciłem swojego królika…', 52, None)],
         [('I', 'rabbit', 360, 560, 1.2, 'królika'), ('A', 240, 840, 480, 'narysowałem'), ('T', 'MYSZKA?!', 'myszkę', 980, 100, RED)],
         'od królika do myszki',
         [('Rok', [('Y', '1928', 'Rok'), ('M', 180, 580, 'Walt', 'Walt Disney'), ('I', 'rabbit', 500, 520, 0.9, 'Oswalda'),
                   ('X', 380, 360, 620, 640, 'traci'), ('T', 'królik Oswald', 'Oswalda', 860, 58, INK, True)]),
          ('pociągu', [('T', 'w pociągu…', 'pociągu', 460, 70, INK, True), ('I', 'mouse', 360, 760, 1, ('Myszkę', 1)), ('T', 'Myszka Miki', 'Miki', 960, 70, RED, True)]),
          ('Miki', [('I', 'tv', 360, 500, 1, 'Parowiec'), ('T', 'Parowiec Willie', 'Willie', 760, 64), ('I', 'note', 560, 400, 0.6, 'dźwiękiem'),
                    ('T', 'Sukces!', 'Sukces', 920, 90, GREEN, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'house', 360, 500, 1.1, 'parki'), ('I', 'tv', 360, 800, 0.7, 'filmy'), ('T', 'parki i filmy', 'filmy', 980, 60, BLUE)])])


def marvel():
    film('MARVEL', RED, [('Byłem bankrutem…', 66, None)],
         [('I', 'chartdown', 360, 520, 1.1, 'bankrutem'), ('T', 'a potem', 'potem', 760, 50), ('T', 'DISNEY?!', 'Disney', 880, 100, BLUE)],
         'bohaterowie z komiksów',
         [('Lata', [('I', 'books', 360, 480, 1, 'Lata'), ('T', 'Spider-Man', 'Spider-Man', 700, 70, RED), ('T', 'X-Men', 'X-Men', 820, 70, BLUE)]),
          ('Tysiąc', [('Y', '1996', 'Tysiąc'), ('I', 'chartdown', 360, 520, 1, 'bankrutuję'), ('T', 'BANKRUT', 'bankrutuję', 780, 100, RED, True)]),
          ('Sprzedaję', [('M', 200, 560, 'bohaterów', None, 1.1), ('A', 300, 560, 430, 'Sprzedaję'), ('I', 'money', 540, 540, 0.9, 'innym'),
                         ('T', 'prawa do bohaterów', 'prawa', 820, 56)]),
          (('Dwa', 0), [('Y', '2008', ('Dwa', 0)), ('I', 'robot', 360, 520, 1, 'Iron', RED), ('T', 'Iron Man', 'Iron', 800, 90, RED, True)]),
          (('Dwa', 1), [('Y', '2009', ('Dwa', 1)), ('T', 'Disney', ('Disney', 1), 420, 110, BLUE), ('I', 'money', 360, 640, 1, 'płaci'),
                        ('T', '4 mld $', 'cztery', 860, 110, GREEN, True)])])


def hellokitty():
    film('HELLO KITTY', (235, 70, 120), [('Nie mam ust…', 80, None)],
         [('I', 'cat', 360, 560, 1.4, 'ust'), ('T', 'CELOWO?!', 'celowo', 860, 100, RED)],
         'kotka bez ust',
         [('Rok', [('Y', '1974', 'Rok'), ('T', 'Sanrio', 'Sanrio', 440, 90, (235, 70, 120)), ('T', 'szuka uroczej postaci', 'uroczej', 560, 46),
                   ('I', 'heart', 360, 800, 1, 'uroczej')]),
          ('Projektantka', [('M', 180, 580, 'Projektantka', 'projektantka'), ('I', 'cat', 500, 540, 1, 'kotkę'), ('T', 'biała kotka z kokardką', 'kokardką', 860, 48, INK, True)]),
          ('Najpierw', [('I', 'bag', 360, 520, 0.9, 'portmonetce', (235, 70, 120)), ('I', 'cat', 360, 520, 0.5, 'portmonetce'),
                        ('T', 'portmonetka', 'portmonetce', 780, 64)]),
          ('Bez', [('I', 'cat', 360, 500, 1.2, 'Bez'), ('I', 'heart', 560, 330, 0.6, 'emocje'), ('T', 'Twoje emocje', 'emocje', 820, 70, (235, 70, 120), True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'cat', 220, 500, 0.7, 'Dziś'), ('I', 'cup', 500, 520, 0.8, 'wszystkim'), ('T', 'na wszystkim!', 'wszystkim', 820, 80, (235, 70, 120))])],
         under=RED)


# ---------------- zabawki ----------------
def barbie():
    film('BARBIE', (235, 70, 150), [('Dostałam imię…', 70, None)],
         [('M', 360, 560, 'imię', None, 1.5), ('T', 'po córce?!', 'córce', 860, 100, (235, 70, 150))],
         'lalka, która może wszystko',
         [('Ruth', [('M', 180, 580, 'Ruth', 'Ruth Handler'), ('M', 470, 620, 'Barbara', 'córka Barbara', 1), ('I', 'doc', 470, 860, 0.6, 'papierowymi')]),
          ('Chce', [('I', 'bulb', 360, 480, 1, 'Chce'), ('T', 'lalka dla dzieci', 'lalki', 760, 64, (235, 70, 150), True)]),
          ('Szefowie', [('T', 'Mattel', 'Mattela', 420, 90, RED), ('T', 'NIE', 'zgadzają', 640, 130, RED)]),
          ('Tysiąc', [('Y', '1959', 'Tysiąc'), ('M', 360, 560, 'wychodzę', 'Barbie', 1.4), ('T', 'Nowy Jork', 'Jorku', 860, 70, INK, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'star', 220, 520, 0.8, 'Dziś'), ('I', 'plane', 500, 520, 0.6, 'zawodów'), ('T', '200+ zawodów', 'dwieście', 820, 90, (235, 70, 150))])])


def monopoly():
    film('MONOPOLY', RED, [('Miałam ostrzegać…', 66, None)],
         [('I', 'house', 360, 540, 1.1, 'ostrzegać'), ('T', 'PRZED CHCIWOŚCIĄ?!', 'chciwością', 860, 70, RED)],
         'gra o kamienicach',
         [('Rok', [('Y', '1904', 'Rok'), ('M', 180, 580, 'Lizzie', 'Lizzie Magie'), ('I', 'house', 500, 520, 0.8, 'kamienic')]),
          ('pokazać', [('I', 'money', 360, 500, 1, 'monopole'), ('X', 220, 380, 500, 620, 'złe'), ('T', 'monopole są złe', 'złe', 780, 64, RED, True)]),
          ('Ludzie', [('I', 'doc', 200, 520, 0.7, 'kopie'), ('I', 'doc', 360, 520, 0.7, 'kopie'), ('I', 'doc', 520, 520, 0.7, 'kopie'),
                      ('T', 'domowe kopie', 'kopie', 760, 64)]),
          (('Tysiąc', 1), [('Y', '1935', ('Tysiąc', 1)), ('T', 'Parker', 'Parker', 420, 90, BLUE), ('I', 'box', 360, 660, 1, 'wydaje', RED),
                      ('T', 'MONOPOLY', ('Monopoly', 1), 880, 90, RED, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'money', 360, 520, 1.2, 'bogaczem'), ('T', 'każdy chce być bogaczem', 'bogaczem', 820, 46)])])


def rubik():
    film('KOSTKA RUBIKA', (240, 140, 30), [('Mój twórca nie umiał mnie…', 50, None)],
         [('I', 'cube', 360, 560, 1.3, 'umiał'), ('T', 'ułożyć przez MIESIĄC?!', 'miesiąc', 860, 60, RED)],
         'zabawka z Węgier',
         [('Rok', [('Y', '1974', 'Rok'), ('T', 'Węgry', 'Węgry', 400, 80), ('I', 'flag', 360, 600, 0.8, 'Węgry', [RED, WHITE, GREEN])]),
          ('Profesor', [('M', 180, 580, 'Profesor', 'Ernő Rubik'), ('I', 'cube', 500, 520, 0.9, 'model'), ('T', 'pomoc do nauki', 'uczyć', 840, 56)]),
          ('Kręci', [('I', 'cube', 360, 500, 1.2, 'Kręci'), ('T', '???', 'wrócić', 800, 110, RED)]),
          ('Układa', [('I', 'calendar', 360, 480, 1.1, 'miesiącu'), ('T', 'po miesiącu!', ('miesiącu', 0), 760, 80, GREEN, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'cube', 360, 500, 1, 'Dziś'), ('T', 'kilka sekund', 'sekund', 820, 90, RED)])])


def slinky():
    film('SLINKY', (160, 160, 170), [('Powstałem, bo komuś…', 60, None)],
         [('I', 'spring', 360, 560, 1.3, 'komuś'), ('T', 'SPADŁA SPRĘŻYNA?!', 'sprężyna', 860, 76, RED)],
         'sprężyna, która chodzi',
         [('Rok', [('Y', '1943', 'Rok'), ('M', 180, 580, 'Richard', 'Richard James'), ('I', 'spring', 500, 520, 0.8, 'sprężynami'),
                   ('T', 'dla okrętów', 'okrętów', 840, 60)]),
          ('Jedna', [('I', 'spring', 220, 440, 0.6, 'spada'), ('A', 300, 560, 440, 'schodzi'), ('I', 'spring', 520, 700, 0.6, 'stopniach'),
                     ('T', 'sama schodzi!', 'stopniach', 960, 80, GREEN, True)]),
          (('Tysiąc', 1), [('Y', '1945', ('Tysiąc', 1)), ('I', 'house', 360, 500, 1, 'sklepie'), ('T', 'pokaz w sklepie', 'pokaz', 780, 64)]),
          ('Czterysta', [('I', 'spring', 360, 500, 1, 'Czterysta'), ('T', '400 w 90 min', 'półtorej', 820, 90, GREEN, True)])])


# ---------------- gry ----------------
def tetris():
    film('TETRIS', (170, 80, 200), [('Moja nazwa to…', 70, None)],
         [('T', 'tetra', 'tetra', 520, 110, (170, 80, 200)), ('T', '+ tenis?!', 'tenis', 700, 110, GREEN, True)],
         'klocki z ZSRR',
         [('Rok', [('Y', '1984', 'Rok'), ('T', 'Moskwa', 'Moskwa', 400, 80, RED)]),
          ('Programista', [('M', 180, 580, 'Aleksiej', 'A. Pażytnow'), ('I', 'computer', 500, 520, 0.8, 'komputerze')]),
          ('Klocki', [('I', 'tetro', 360, 460, 1, 'czterech'), ('T', 'TETRA = 4', 'czterech', 700, 70, (170, 80, 200)),
                      ('I', 'ball', 360, 860, 0.7, ('tenis', 1)), ('T', '+ TENIS', ('tenis', 1), 1000, 70, GREEN)]),
          ('Prawa', [('T', 'ZSRR', 'państwo', 420, 110, RED), ('I', 'money', 360, 650, 0.9, 'zarabia'), ('X', 230, 540, 490, 760, 'nic')]),
          ('Dziś', [('D', 'Dziś'), ('I', 'tetro', 360, 480, 1.2, 'Dziś'), ('T', 'gra wszech czasów', 'sprzedających', 820, 64, (170, 80, 200))])])


def pacman():
    film('PAC-MAN', (250, 190, 0), [('Powstałem z…', 76, None)],
         [('I', 'pizza', 360, 560, 1.4, 'pizzy'), ('T', 'PIZZY BEZ KAWAŁKA?!', 'kawałka', 860, 64, RED)],
         'najsłynniejszy głodomór',
         [('Rok', [('Y', '1980', 'Rok'), ('M', 180, 580, 'Toru', 'Toru Iwatani'), ('I', 'gamepad', 500, 540, 0.8, 'gry')]),
          ('Bierze', [('I', 'pizza', 220, 520, 0.8, ('pizzy', 1)), ('A', 330, 520, 430, 'widzi'), ('I', 'pacman', 540, 520, 0.9, 'postać')]),
          ('Najpierw', [('T', 'Puck-Man', 'Puck-Man', 480, 100, RED), ('I', 'pacman', 360, 740, 0.9, 'Puck-Man')]),
          ('Ameryce', [('T', 'Puck-Man', 'Ameryce', 400, 80, GREY), ('X', 160, 350, 560, 450, 'zmieniają'), ('T', 'Pac-Man', 'liter', 600, 100, (250, 190, 0), True),
                 ('I', 'ghost', 360, 860, 0.8, 'liter')]),
          ('Dziś', [('D', 'Dziś'), ('I', 'pacman', 240, 520, 0.8, 'Dziś'), ('I', 'ghost', 500, 520, 0.8, 'ikoną'), ('T', 'ikona gier', 'ikoną', 820, 80)])])


def mario():
    film('MARIO', RED, [('Najpierw nazywałem się…', 56, None)],
         [('M', 360, 560, 'nazywałem', None, 1.5), ('T', 'JUMPMAN?!', 'Jumpman', 860, 100, RED)],
         'hydraulik od Nintendo',
         [('Rok', [('Y', '1981', 'Rok'), ('M', 180, 580, 'Shigeru', 'S. Miyamoto'), ('I', 'gamepad', 500, 540, 0.8, 'Donkey'),
                   ('T', 'Donkey Kong', 'Kong', 840, 64, (130, 85, 50), True)]),
          ('Główny', [('M', 360, 600, 'skacze', 'Jumpman', 1.5), ('A', 300, 380, 420, 'skacze'), ('T', 'skacze!', ('Jumpman', 1), 880, 80, RED)]),
          ('czapkę', [('M', 360, 600, 'czapkę', None, 1.5), ('I', 'flag', 360, 380, 0.6, 'czapkę', RED), ('T', 'czapka > włosy', 'włosy', 860, 70)]),
          ('Imię', [('I', 'house', 200, 520, 0.8, 'magazynu'), ('M', 480, 580, 'właścicielu', 'właściciel', 1.2)]),
          ('Segale', [('T', 'Mario Segale', 'Segale', 520, 90, RED, True)])])


def fortnite():
    film('FORTNITE', (110, 60, 190), [('Mój najsłynniejszy tryb…', 54, None)],
         [('I', 'calendar', 360, 540, 1.1, 'tryb'), ('T', 'W 2 MIESIĄCE?!', 'miesiące', 860, 90, RED)],
         'battle royale w 2 miesiące',
         [('Rok', [('Y', '2017', 'Rok'), ('T', 'Epic Games', 'Epic', 420, 80, INK), ('I', 'zombie', 200, 720, 1, 'zombie'), ('I', 'house', 500, 700, 0.8, 'obronie'),
                   ('T', 'obrona przed zombie', 'zombie', 960, 50)]),
          ('Wtedy', [('T', 'PUBG', 'PUBG', 520, 140, (240, 140, 30)), ('T', 'hit!', 'hitem', 700, 90, GREEN)]),
          (('Epic', 1), [('I', 'calendar', 220, 520, 0.8, ('dwa', 2)), ('A', 340, 520, 440, 'robi'), ('T', 'battle royale', 'royale', 760, 70, (110, 60, 190), True),
                         ('T', 'za darmo', 'darmowy', 880, 60, GREEN)]),
          ('Gracze', [('M', 150, 600, 'Gracze', None, 1), ('M', 300, 600, 'Gracze', None, 1), ('M', 450, 600, 'szaleją', None, 1),
                      ('M', 600, 600, 'szaleją', None, 1), ('T', 'szaleństwo!', 'szaleją', 840, 80, RED)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'note', 220, 520, 0.9, 'koncerty'), ('I', 'globe', 500, 520, 0.9, 'setki'), ('T', 'setki mln graczy', 'graczy', 820, 66, (110, 60, 190))])])


def angrybirds():
    film('ANGRY BIRDS', RED, [('Byłem pięćdziesiątą drugą grą…', 48, None)],
         [('T', '#52', 'drugą', 520, 160, RED), ('I', 'chartdown', 360, 800, 0.8, 'bankructwa'), ('T', 'na skraju bankructwa', 'bankructwa', 980, 52, RED)],
         'ptaki kontra świnie',
         [('Fińska', [('T', 'Rovio', 'Rovio', 400, 90, RED), ('I', 'flag', 360, 600, 0.6, 'Fińska', (WHITE, BLUE)), ('T', '51 gier, zero hitów', ('pięćdziesiąt', 1), 840, 58, INK, True)]),
          ('bliska', [('I', 'chartdown', 360, 520, 1.1, 'bliska'), ('T', 'prawie upadek', 'upadku', 780, 70, RED)]),
          ('Rok', [('Y', '2009', 'Rok'), ('M', 180, 580, 'rysownik', 'rysownik'), ('I', 'bird', 500, 520, 1, 'ptaki', RED),
                   ('T', 'bez skrzydeł!', 'pokazuje', 840, 70, RED, True)]),
          ('Ptaki', [('I', 'bird', 200, 520, 1, ('Ptaki', 0), RED), ('T', 'VS', 'kontra', 520, 80, INK, False, 360), ('I', 'ball', 520, 520, 1, 'świnie', GREEN)]),
          ('Pobrano', [('I', 'phone', 360, 500, 1, 'Pobrano'), ('T', 'miliardy pobrań', 'miliardy', 820, 70, GREEN, True)])])


def gta():
    film('GTA', (40, 40, 45), [('Powstałem…', 80, None)],
         [('I', 'bug', 360, 560, 1.3, 'błąd'), ('T', 'PRZEZ BŁĄD?!', 'błąd', 860, 100, RED)],
         'błąd, który został',
         [('Szkocka', [('T', 'DMA Design', 'DMA', 400, 80), ('I', 'car', 360, 640, 0.9, 'wyścigach', RED), ('T', "Race'n'Chase", "Race'n'Chase", 880, 70, INK, True)]),
          (('Przez', 1), [('I', 'bug', 200, 500, 0.7, ('błąd', 1)), ('I', 'car', 520, 520, 0.6, 'policjanci', BLUE), ('T', 'policja taranuje!', 'taranować', 800, 66, RED, True)]),
          ('Testerzy', [('M', 200, 580, 'Testerzy', None), ('M', 360, 580, 'Testerzy', None), ('M', 520, 580, 'mówią', None),
                        ('T', 'najlepsza część!', 'najlepsza', 860, 70, GREEN, True)]),
          ('Zostaje', [('I', 'car', 220, 520, 0.6, 'pościg', RED), ('I', 'car', 520, 520, 0.6, 'policją', BLUE), ('T', 'pościg zostaje', 'Zostaje', 800, 70)]),
          ('Tysiąc', [('Y', '1997', 'Tysiąc'), ('T', 'Grand Theft Auto', 'Grand', 560, 70, INK, True)])])


# ---------------- aplikacje ----------------
def snapchat():
    film('SNAPCHAT', (250, 220, 0), [('Odrzuciłem…', 80, None)],
         [('I', 'money', 360, 540, 1.3, 'Odrzuciłem'), ('T', '3 MLD $?!', 'miliardy', 860, 110, RED)],
         'zdjęcia, które znikają',
         [('Rok', [('Y', '2011', 'Rok'), ('M', 200, 580, 'Studenci', 'studenci'), ('M', 360, 580, 'Stanfordu', None), ('I', 'phone', 560, 520, 0.6, 'aplikację'),
                   ('T', 'Picaboo', 'Picaboo', 860, 80, (250, 190, 0), True)]),
          ('Zdjęcia', [('I', 'camera', 360, 480, 1, 'Zdjęcia'), ('T', 'znika!', 'znikają', 760, 100, RED)]),
          ('Potem', [('T', 'Picaboo', 'Potem', 420, 70, GREY), ('X', 200, 380, 520, 460, 'zmieniają'), ('T', 'Snapchat', ('Snapchat', 1), 600, 100, (250, 190, 0), True)]),
          (('Dwa', 1), [('Y', '2013', ('Dwa', 1)), ('T', 'Facebook', 'Facebook', 420, 90, BLUE), ('I', 'money', 360, 640, 1, 'kupić'),
                        ('T', '3 mld $', ('trzy', 1), 840, 90, GREEN)]),
          ('Mówię', [('T', 'NIE.', 'nie', 560, 180, RED)])])


def tiktok():
    film('TIKTOK', (40, 40, 45), [('Zanim byłem TikTokiem…', 58, None)],
         [('I', 'note', 360, 540, 1.3, 'TikTokiem', (240, 50, 90)), ('T', 'MUSICAL.LY?!', 'Musical.ly', 860, 90, RED)],
         'krótkie filmiki z muzyką',
         [('Rok', [('Y', '2016', 'Rok'), ('T', 'ByteDance', 'ByteDance', 420, 80, BLUE), ('I', 'phone', 360, 700, 0.8, 'Douyin'), ('T', 'Douyin', 'Douyin', 940, 70)]),
          ('Krótkie', [('I', 'phone', 220, 520, 0.7, 'filmiki'), ('I', 'note', 500, 520, 0.9, 'muzyką', (40, 200, 220)), ('T', 'filmiki + muzyka', 'muzyką', 800, 64)]),
          ('W', [('M', 200, 580, 'dzieciaki', None, 1.1), ('M', 360, 580, 'dzieciaki', None, 1.1), ('I', 'heart', 540, 520, 0.9, 'kochają'),
                 ('T', 'Musical.ly', ('Musical.ly', 1), 860, 80, (240, 50, 90), True)]),
          (('Dwa', 1), [('Y', '2017', ('Dwa', 1)), ('I', 'money', 360, 520, 1, 'kupuje'), ('T', 'kupuje Musical.ly', 'kupuje', 800, 64, GREEN)]),
          (('Rok', 1), [('I', 'phone', 220, 520, 0.6, 'łączy'), ('T', '+', 'łączy', 520, 90, INK, False, 360), ('I', 'phone', 500, 520, 0.6, 'łączy'),
                        ('T', 'TikTok', 'Mnie', 820, 120, (240, 50, 90), True)])])


def reddit():
    film('REDDIT', (255, 69, 0), [('Na początku sam…', 66, None)],
         [('M', 360, 560, 'sam', None, 1.5), ('T', 'PISAŁEM DO SIEBIE?!', 'siebie', 860, 70, RED)],
         'pierwsza strona internetu',
         [('Rok', [('Y', '2005', 'Rok'), ('M', 200, 580, 'Steve', 'S. Huffman'), ('M', 480, 580, 'Alexis', 'A. Ohanian'), ('T', 'strona z linkami', 'linkami', 860, 60)]),
          ('Nikt', [('I', 'computer', 360, 500, 1, 'Nikt'), ('T', '0 osób', 'przychodzi', 760, 100, RED)]),
          ('Więc', [('M', 150, 580, 'fałszywe', None, 1), ('M', 300, 580, 'konta', None, 1), ('M', 450, 580, 'konta', None, 1), ('M', 600, 580, 'piszą', None, 1),
                    ('T', 'fałszywe konta', 'fałszywe', 860, 70, RED, True)]),
          ('Strona', [('I', 'chat', 220, 480, 0.8, 'żywą'), ('I', 'chat', 500, 560, 0.8, 'Prawdziwi'), ('T', 'prawdziwi ludzie!', 'Prawdziwi', 820, 64, GREEN)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'globe', 360, 500, 1.1, 'Dziś'), ('T', 'pierwsza strona internetu', 'internetu', 820, 48, (255, 69, 0))])])


def wikipedia():
    film('WIKIPEDIA', (60, 60, 65), [('Byłam projektem…', 70, None)],
         [('I', 'books', 360, 560, 1.2, 'projektem'), ('T', 'POBOCZNYM?!', 'pobocznym', 860, 100, RED)],
         'encyklopedia każdego',
         [('Rok', [('Y', '2000', 'Rok'), ('M', 200, 580, 'Jimmy', 'Jimmy Wales'), ('M', 480, 580, 'Larry', 'Larry Sanger'), ('T', 'Nupedia', 'Nupedię', 860, 80, BLUE)]),
          ('Artykuły', [('M', 220, 580, 'eksperci', 'ekspert'), ('I', 'doc', 500, 520, 0.8, 'piszą'), ('T', 'baaardzo wolno', 'wolno', 840, 70, RED)]),
          ('pierwszym', [('I', 'doc', 360, 500, 1, 'pierwszym'), ('T', '~20 haseł/rok', 'dwudziestu', 780, 80, RED, True)]),
          (('Dwa', 1), [('Y', '2001', ('Dwa', 1)), ('I', 'computer', 360, 500, 0.9, 'obok'), ('T', 'edytuje każdy!', 'edytować', 780, 80, GREEN, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'books', 360, 520, 1.3, 'Dziś'), ('T', 'miliony artykułów', 'miliony', 820, 64)])])


def uber():
    film('UBER', (30, 30, 30), [('Powstałem, bo w Paryżu…', 54, None)],
         [('I', 'car', 360, 560, 1, 'Paryżu', (250, 205, 0)), ('X', 200, 420, 520, 680, 'taksówki'), ('T', 'BRAK TAKSÓWKI?!', 'taksówki', 860, 80, RED)],
         'auto jednym przyciskiem',
         [('Rok', [('Y', '2008', 'Rok'), ('T', 'Paryż, śnieg', 'Śnieżny', 420, 70), ('I', 'house', 360, 700, 0.9, ('Paryżu', 1))]),
          ('Travis', [('M', 200, 580, 'Travis', 'T. Kalanick'), ('M', 480, 580, 'Garrett', 'G. Camp'), ('T', 'brak taksówki', 'złapać', 860, 64, RED, True)]),
          ('Wpadają', [('I', 'phone', 220, 520, 0.8, 'przycisk'), ('A', 330, 520, 430, 'przyjeżdża'), ('I', 'car', 540, 560, 0.5, 'auto', INK),
                       ('T', 'klik = auto', 'przyjeżdża', 820, 80, GREEN, True)]),
          (('Dwa', 1), [('Y', '2010', ('Dwa', 1)), ('T', 'San Francisco', 'Francisco', 560, 70, INK, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'globe', 360, 500, 1.1, 'Dziś'), ('T', 'cały świat', 'całym', 820, 80)])])


def airbnb():
    film('AIRBNB', (255, 90, 95), [('Przetrwałem, sprzedając…', 56, None)],
         [('I', 'cereal', 360, 560, 1.1, 'sprzedając'), ('T', 'PŁATKI?!', 'płatki', 860, 110, RED)],
         'materace na podłodze',
         [('Rok', [('Y', '2007', 'Rok'), ('M', 200, 580, 'kolegów', None), ('M', 360, 580, 'kolegów', None), ('I', 'money', 560, 520, 0.6, 'czynsz'),
                   ('X', 470, 430, 650, 610, 'czynsz')]),
          ('Kładą', [('I', 'bed', 360, 520, 1.1, 'materace'), ('M', 360, 800, 'gościom', 'gość', 1), ('T', 'Air Bed & Breakfast', 'wynajmują', 1020, 48, (255, 90, 95))]),
          ('Firma', [('I', 'chartdown', 360, 520, 1, 'ledwo'), ('T', 'ledwo żyje', 'żyje', 780, 80, RED)]),
          ('Robią', [('I', 'cereal', 220, 520, 0.8, ('płatki', 1), BLUE), ('I', 'cereal', 500, 520, 0.8, 'wyborach', RED), ('T', 'płatki wyborcze', 'pudełka', 820, 64)]),
          ('Zarabiają', [('I', 'money', 360, 500, 1.2, 'Zarabiają'), ('T', '30 000 $', 'trzydzieści', 780, 100, GREEN, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'house', 360, 500, 1.1, 'Dziś'), ('T', 'nocuje cały świat', 'świat', 820, 64, (255, 90, 95))])])


def duolingo():
    film('DUOLINGO', (88, 204, 2), [('Mój twórca wymyślił też…', 54, None)],
         [('T', 'CAPTCHA?!', 'CAPTCHA', 560, 110, RED), ('T', 'sTwz4k', 'CAPTCHA', 760, 80, GREY)],
         'darmowa nauka języków',
         [('Luis', [('M', 200, 580, 'Luis', 'Luis von Ahn'), ('I', 'flag', 500, 500, 0.7, 'Gwatemali', BLUE), ('T', 'przepisz krzywe litery', 'krzywe', 860, 50, INK, True)]),
          ('Chce', [('I', 'books', 360, 500, 1, 'języków'), ('T', 'języki za darmo', 'darmo', 780, 70, GREEN, True)]),
          (('Dwa', 0), [('Y', '2011', ('Dwa', 0)), ('I', 'phone', 360, 520, 0.9, 'startuję')]),
          ('Moja', [('I', 'owl', 360, 500, 1.2, 'sowa'), ('T', 'lekcja!', 'lekcji', 800, 100, (88, 204, 2))]),
          ('Lepiej', [('I', 'owl', 360, 500, 1.2, 'Lepiej'), ('T', 'nie ignoruj…', 'ignoruj', 820, 80, RED, True)])])


# ---------------- marki ----------------
def lg():
    film('LG', (165, 0, 52), [('Zanim robiłem telewizory…', 54, None)],
         [('I', 'tv', 360, 480, 0.9, 'telewizory'), ('I', 'cream', 360, 780, 0.9, 'krem'), ('T', 'KREM DO TWARZY?!', 'twarzy', 980, 76, RED)],
         'Lucky + Goldstar',
         [('Rok', [('Y', '1947', 'Rok'), ('T', 'Korea', 'Korea', 400, 70), ('I', 'cream', 360, 640, 1, ('Lucky', 0)), ('T', 'krem Lucky', ('Lucky', 0), 840, 70, (165, 0, 52), True)]),
          ('Potem', [('I', 'box', 360, 520, 1, 'plastikowe', (120, 170, 230)), ('T', 'plastikowe pudełka', 'pudełka', 780, 60)]),
          (('Tysiąc', 1), [('Y', '1958', ('Tysiąc', 1)), ('I', 'radio', 360, 520, 1.1, 'radia'), ('T', 'Goldstar', 'Goldstar', 780, 90, (245, 190, 40), True)]),
          (('Lucky', 1), [('T', 'Lucky', ('Lucky', 1), 420, 90, (165, 0, 52)), ('T', '+ Goldstar', ('Goldstar', 1), 560, 90, (245, 190, 40)),
                          ('T', '= LG', ('LG', 1), 760, 150, INK, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'tv', 220, 520, 0.8, ('telewizory', 1)), ('I', 'box', 500, 520, 0.8, 'lodówki', WHITE), ('T', 'TV i lodówki', 'lodówki', 820, 70)])])


# ---------------- jedzenie ----------------
def kfc():
    film('KFC', RED, [('Mój pułkownik zaczynał…', 56, None)],
         [('M', 200, 560, 'pułkownik', 'pułkownik', 1.4), ('I', 'house', 500, 540, 0.8, 'stacji'), ('T', 'NA STACJI?!', 'benzynowej', 860, 90, RED)],
         'tajny przepis pułkownika',
         [('Harland', [('M', 180, 580, 'Harland', 'H. Sanders'), ('I', 'drum', 500, 520, 1, 'smaży'), ('T', 'Kentucky', 'Kentucky', 840, 70, INK, True)]),
          ('Ma', [('I', 'doc', 360, 500, 1, 'tajny'), ('T', '11 ziół i przypraw', 'jedenastu', 780, 64, RED, True)]),
          (('Ma', 1), [('T', '62 lata', 'sześćdziesiąt', 460, 110, RED), ('I', 'doc', 360, 720, 0.8, 'licencję'), ('T', 'pierwsza licencja', 'licencję', 900, 60)]),
          ('Tysiąc', [('Y', '1964', 'Tysiąc'), ('I', 'money', 360, 500, 1.2, ('sprzedaje', 1)), ('T', '2 mln $', ('dwa', 1), 780, 110, GREEN, True)])])


def pizzahut():
    film('PIZZA HUT', RED, [('Zaczynałem od pożyczki…', 56, None)],
         [('I', 'money', 360, 540, 1.2, 'pożyczki'), ('T', 'OD MAMY?!', 'mamy', 860, 100, RED)],
         'osiem liter na szyldzie',
         [('Rok', [('Y', '1958', 'Rok'), ('M', 180, 580, 'Dan', 'Dan'), ('M', 330, 580, 'Frank', 'Frank'), ('M', 540, 620, ('mamy', 1), 'mama', 1),
                   ('T', '600 $', 'sześćset', 860, 100, GREEN, True)]),
          ('Otwierają', [('I', 'house', 360, 520, 1.1, 'budynku'), ('I', 'pizza', 360, 820, 0.6, 'pizzerię')]),
          ('szyldzie', [('T', 'P I Z Z A H U T', 'osiem', 500, 70, RED, True), ('T', 'tylko 8 liter', 'liter', 680, 60)]),
          (('Pizza', 1), [('I', 'slice', 220, 520, 1, ('Pizza', 1)), ('T', '+', 'plus', 520, 90, INK, False, 360), ('I', 'house', 500, 540, 0.8, ('Hut', 1), RED)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'pizza', 360, 500, 1.2, 'Dziś'), ('T', 'tysiące restauracji', 'tysiące', 820, 60, RED)])])


def dominos():
    film("DOMINO'S", (0, 100, 170), [('Jeden z braci oddał swoją połowę…', 44, None)],
         [('I', 'car', 360, 580, 1, 'Garbusa', BLUE), ('T', 'ZA GARBUSA?!', 'Garbusa', 860, 90, RED)],
         'pizza z dowozem',
         [('Rok', [('Y', '1960', 'Rok'), ('M', 200, 580, 'Tom', 'Tom'), ('M', 480, 580, 'James', 'James'), ('T', "DomiNick's", "DomiNick's", 860, 80, RED, True)]),
          (('James', 1), [('M', 200, 580, ('James', 1), 'James'), ('T', '½ firmy', ('połowę', 1), 400, 70, INK, False, 480), ('A', 300, 560, 400, 'oddaje'),
                          ('I', 'car', 520, 600, 0.6, 'Volkswagena', BLUE), ('T', 'Garbus', ('Garbusa', 1), 860, 80, BLUE, True)]),
          ('Kropki', [('I', 'house', 200, 520, 0.6, 'trzy'), ('I', 'house', 360, 520, 0.6, 'trzy'), ('I', 'house', 520, 520, 0.6, 'lokale'),
                      ('T', '3 kropki = 3 lokale', 'lokale', 800, 60, (0, 100, 170), True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'car', 360, 520, 0.8, 'dowożę', RED), ('I', 'pizza', 360, 780, 0.6, 'pizzę'), ('T', 'cały świat', 'świecie', 980, 70)])])


def subway():
    film('SUBWAY', (0, 140, 70), [('Powstałem, żeby opłacić…', 54, None)],
         [('I', 'books', 360, 540, 1.1, 'opłacić'), ('T', 'STUDIA?!', 'studia', 860, 110, RED)],
         'kanapki na studia',
         [('Rok', [('Y', '1965', 'Rok'), ('M', 200, 580, 'Fred', 'Fred DeLuca'), ('T', '17 lat', 'Siedemnastoletni', 460, 70, RED, False, 480),
                   ('I', 'books', 480, 660, 0.8, ('studia', 1))]),
          ('Przyjaciel', [('M', 200, 580, 'Przyjaciel', 'przyjaciel'), ('I', 'money', 480, 540, 1, 'pożycza'), ('T', '1000 $', ('tysiąc', 1), 840, 100, GREEN, True)]),
          ('Otwierają', [('I', 'house', 360, 500, 1, 'bar'), ('I', 'burger', 360, 800, 0.7, 'kanapkami')]),
          ('Najpierw', [('T', "Pete's Super", "Pete's", 480, 70, (0, 140, 70)), ('T', 'Submarines', 'Submarines', 580, 70, (0, 140, 70), True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'globe', 360, 500, 1.1, 'Dziś'), ('T', 'dziesiątki tysięcy lokali', 'tysięcy', 820, 52, (0, 140, 70))])],
         under=(250, 205, 0))


def nutella():
    film('NUTELLA', (110, 60, 35), [('Powstałam, bo…', 76, None)],
         [('I', 'jar', 360, 540, 1.2, 'Powstałam'), ('T', 'BRAK CZEKOLADY?!', 'czekolady', 860, 76, RED)],
         'czekolada z orzechami',
         [('Rok', [('Y', '1946', 'Rok'), ('T', 'Włochy', 'Włochy', 400, 70), ('I', 'flag', 360, 600, 0.7, 'Włochy', GREEN)]),
          ('wojnie', [('I', 'beans', 360, 500, 1, 'kakao'), ('T', 'drogie kakao', 'drogie', 760, 70, RED, True)]),
          ('Cukiernik', [('M', 180, 580, 'Pietro', 'Pietro Ferrero'), ('I', 'beans', 500, 520, 0.8, 'orzechami', (170, 110, 60)), ('T', '+ orzechy laskowe', 'laskowymi', 840, 56)]),
          ('Robi', [('I', 'brick', 360, 520, 1, 'kostkę', (110, 60, 35)), ('T', 'kostka do krojenia', 'krojenia', 780, 60), ('T', 'potem krem!', 'krem', 900, 70, (110, 60, 35), True)]),
          (('Tysiąc', 1), [('Y', '1964', ('Tysiąc', 1)), ('I', 'jar', 360, 520, 1.2, ('Nutella', 1)), ('T', 'Nutella', ('Nutella', 1), 820, 100, RED, True)])])


def haribo():
    film('HARIBO', (220, 30, 40), [('Zaczynałem od worka cukru i…', 46, None)],
         [('I', 'box', 220, 560, 0.8, 'cukru', WHITE), ('I', 'pot', 500, 560, 0.8, 'garnka'), ('T', 'GARNKA?!', 'garnka', 860, 100, RED)],
         'złote misie z Bonn',
         [('Rok', [('Y', '1920', 'Rok'), ('M', 180, 580, 'Hans', 'Hans Riegel'), ('I', 'house', 500, 520, 0.8, 'kuchni'), ('T', 'Bonn', 'Bonn', 840, 80)]),
          ('Ma', [('I', 'box', 160, 520, 0.6, 'worek', WHITE), ('I', 'pot', 360, 520, 0.6, ('garnek', 0)), ('I', 'roll', 560, 520, 0.6, 'wałek'),
                  ('T', 'cukier, garnek, wałek', 'wałek', 800, 50)]),
          ('Moja', [('T', 'HA + RI + BO', 'inicjały', 460, 90, (220, 30, 40)), ('T', 'Hans Riegel Bonn', ('Bonn', 1), 620, 64, INK, True)]),
          (('Tysiąc', 1), [('Y', '1922', ('Tysiąc', 1)), ('I', 'bear', 360, 520, 1.3, 'misie'), ('T', 'tańczące misie', 'tańczące', 840, 64)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'bear', 220, 520, 1, 'Dziś'), ('I', 'bear', 500, 520, 1, 'złote', (245, 200, 60)), ('T', 'złote misie', 'złote', 840, 80, (230, 170, 0))])])


def mms():
    film("M&M'S", (130, 85, 50), [('Wymyślono mnie…', 70, None)],
         [('I', 'candy', 360, 560, 1.4, 'Wymyślono'), ('T', 'NA WOJNIE?!', 'wojnie', 860, 100, RED)],
         'czekolada, która się nie topi',
         [('Lata', [('T', 'Hiszpania', 'Hiszpania', 400, 70), ('M', 200, 620, 'Forrest', 'Forrest Mars'), ('M', 480, 620, 'żołnierzy', 'żołnierz'),
                    ('I', 'candy', 480, 860, 0.5, 'skorupce')]),
          ('Nie', [('M', 360, 560, 'dłoni', None, 1.4), ('I', 'candy', 520, 520, 0.5, 'dłoni'), ('T', 'nie topi się!', 'topi', 840, 80, GREEN, True)]),
          ('Tysiąc', [('Y', '1941', 'Tysiąc'), ('I', 'flag', 360, 500, 0.9, 'Ameryce', BLUE), ('I', 'candy', 360, 820, 0.8, 'robi')]),
          ('Najpierw', [('M', 200, 580, ('żołnierzy', 1), None), ('M', 360, 580, ('żołnierzy', 1), None), ('M', 520, 580, ('żołnierzy', 1), None),
                        ('T', 'dla żołnierzy', ('żołnierzy', 1), 860, 64)]),
          ('Dwa', [('T', 'M & M', 'Dwa', 460, 150, (130, 85, 50)), ('T', 'Mars & Murrie', 'Murrie', 680, 70, INK, True)])])


def fanta():
    film('FANTA', (250, 130, 0), [('Powstałam, bo…', 76, None)],
         [('I', 'bottle', 360, 540, 1.2, 'Powstałam', (110, 60, 35)), ('X', 220, 380, 500, 700, 'zabrakło'), ('T', 'ZABRAKŁO COLI?!', 'Coca-Coli', 880, 80, RED)],
         'napój z wyobraźni',
         [('Rok', [('Y', '1940', 'Rok'), ('T', 'Niemcy', 'Niemcy', 400, 70)]),
          ('Przez', [('I', 'bottle', 360, 500, 1, 'syropu', (110, 60, 35)), ('X', 220, 360, 500, 640, 'sprowadzić'), ('T', 'brak syropu', 'syropu', 780, 70, RED)]),
          ('Szef', [('M', 180, 580, 'Max', 'Max Keith'), ('I', 'cup', 500, 520, 0.8, 'serwatki'), ('I', 'apple', 500, 780, 0.6, 'jabłek', RED),
                    ('T', 'serwatka + jabłka', 'wytłoków', 980, 56)]),
          ('Pracownicy', [('I', 'bulb', 360, 480, 1, 'wyobraźni'), ('T', 'FANTAzja', 'fantazji', 780, 100, (250, 130, 0), True)]),
          ('powstaje', [('I', 'bottle', 360, 520, 1.2, ('Fanta', 2), (250, 130, 0)), ('T', 'Fanta', ('Fanta', 2), 820, 110, (250, 130, 0))])])


def kelloggs():
    film("KELLOGG'S", RED, [('Powstałem…', 80, None)],
         [('I', 'cereal', 360, 540, 1.2, 'Powstałem'), ('T', 'PRZEZ PRZYPADEK?!', 'przypadek', 860, 76, RED)],
         'płatki z przypadku',
         [('Rok', [('Y', '1894', 'Rok'), ('M', 200, 580, 'Bracia', 'bracia'), ('M', 360, 580, ('Kellogg', 1), 'Kellogg'), ('I', 'pot', 560, 540, 0.6, 'gotują'),
                   ('T', 'sanatorium', 'sanatorium', 860, 60)]),
          ('Zostawiają', [('I', 'pot', 360, 520, 1, 'Zostawiają'), ('T', 'na całą noc…', 'noc', 780, 70)]),
          ('Rano', [('I', 'roll', 360, 480, 1, 'rozwałkowują'), ('T', 'płatki!', 'płatki', 760, 110, (240, 170, 50), True)]),
          ('Potem', [('I', 'cereal', 360, 520, 1, 'kukurydzy', (240, 190, 60)), ('T', 'z kukurydzy', 'kukurydzy', 800, 70)]),
          (('Tysiąc', 1), [('Y', '1906', ('Tysiąc', 1)), ('I', 'factory', 360, 500, 1, 'firmę'), ('T', 'płatki śniadaniowe', 'śniadaniowe', 800, 60, RED, True)])])


def chupachups():
    film('CHUPA CHUPS', (250, 190, 0), [('Moje logo narysował…', 58, None)],
         [('I', 'lolly', 360, 540, 1.2, 'logo'), ('T', 'DALÍ?!', 'Dalí', 860, 130, RED)],
         'cukierek na patyku',
         [('Rok', [('Y', '1958', 'Rok'), ('T', 'Hiszpania', 'Hiszpania', 400, 70), ('M', 200, 680, 'Enric', 'Enric Bernat'),
                   ('M', 480, 720, 'dzieci', 'dziecko', 1), ('T', 'lepkie ręce!', 'ręce', 980, 64, RED)]),
          ('Wkłada', [('I', 'lolly', 360, 520, 1.3, 'patyk'), ('T', 'cukierek na patyku', 'patyk', 860, 60, INK, True)]),
          (('Tysiąc', 1), [('Y', '1969', ('Tysiąc', 1)), ('M', 200, 580, 'malarz', 'Salvador Dalí'), ('I', 'star', 500, 500, 1, ('logo', 1), (250, 190, 0))]),
          ('Podobno', [('I', 'calendar', 360, 480, 0.9, 'Podobno'), ('T', 'w godzinę!', 'godzinę', 760, 100, RED, True)])])


# ---------------- moda ----------------
def rolex():
    film('ROLEX', (0, 96, 57), [('Powstałem…', 80, None)],
         [('I', 'watch', 360, 520, 1.2, 'Powstałem'), ('T', 'W LONDYNIE?!', 'Londynie', 860, 100, RED)],
         'nazwa łatwa w każdym języku',
         [('Rok', [('Y', '1905', 'Rok'), ('M', 200, 580, 'Hans', 'H. Wilsdorf'), ('I', 'watch', 500, 520, 0.7, 'zegarkami'), ('T', 'Londyn', ('Londynie', 1), 860, 70)]),
          ('Wymyśla', [('T', 'ROLEX', ('Rolex', 1), 480, 140, (0, 96, 57)), ('T', 'krótka i łatwa', 'Krótka', 680, 70, INK, True), ('I', 'globe', 360, 900, 0.7, 'języku')]),
          ('Potem', [('I', 'flag', 360, 500, 1, 'Szwajcarii', RED), ('T', 'Szwajcaria', 'Szwajcarii', 780, 70)]),
          (('Tysiąc', 1), [('Y', '1926', ('Tysiąc', 1)), ('I', 'watch', 360, 500, 1, 'wodoodporny'), ('I', 'bubbles', 560, 360, 0.6, 'wodoodporny'),
                      ('T', 'wodoodporny!', 'wodoodporny', 820, 80, BLUE, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'watch', 360, 500, 1.1, 'Dziś'), ('T', 'luksus', 'luksusu', 820, 110, (0, 96, 57))])],
         under=(245, 190, 40))


def gucci():
    film('GUCCI', (30, 30, 30), [('Mój twórca nosił…', 66, None)],
         [('I', 'trunk', 360, 540, 1.1, 'nosił'), ('T', 'WALIZKI?!', 'walizki', 860, 100, RED)],
         'od hotelu do mody',
         [('Guccio', [('M', 200, 600, 'Guccio', 'Guccio Gucci'), ('I', 'house', 500, 520, 0.9, ('hotelu', 1)), ('T', 'hotel w Londynie', 'Londynie', 860, 56)]),
          (('Nosi', 1), [('M', 180, 600, ('Nosi', 1), 'Guccio'), ('I', 'trunk', 480, 600, 0.8, ('walizki', 1)), ('M', 360, 900, 'gości', 'bogaty gość', 1), ]),
          ('Patrzy', [('I', 'bag', 220, 520, 0.9, 'torby'), ('I', 'trunk', 500, 540, 0.8, 'kufry'), ('T', 'piękne torby i kufry', 'kufry', 820, 56)]),
          ('Tysiąc', [('Y', '1921', 'Tysiąc'), ('T', 'Florencja', 'Florencji', 420, 80), ('I', 'bag', 360, 680, 1, 'torbami', (130, 85, 50)),
                      ('T', 'sklep z torbami', 'skórzanymi', 920, 56, INK, True)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'bag', 360, 520, 1.2, 'Dziś', (30, 30, 30)), ('T', 'symbol mody', 'mody', 820, 80, (30, 30, 30))])],
         under=(0, 120, 70))


def louisvuitton():
    film('LOUIS VUITTON', (110, 70, 40), [('Mój twórca szedł do Paryża…', 48, None)],
         [('M', 360, 560, 'szedł', None, 1.5), ('T', 'PIESZO?!', 'pieszo', 860, 110, RED)],
         'kufry, które da się ułożyć',
         [('Rok', [('Y', '1835', 'Rok'), ('M', 200, 600, ('Louis', 1), 'Louis, 13 lat', 1.1), ('A', 300, 600, 480, 'idzie'), ('T', 'Paryż', ('Paryża', 1), 600, 64, INK, False, 590)]),
          ('Ponad', [('T', '400+ km', 'czterysta', 520, 130, RED, True)]),
          ('Uczy', [('M', 200, 600, 'Uczy', None), ('I', 'trunk', 480, 580, 0.9, 'kufry'), ('T', 'kufry podróżne', 'podróżne', 860, 64)]),
          (('Tysiąc', 1), [('Y', '1854', ('Tysiąc', 1)), ('I', 'house', 360, 520, 1, 'firmę'), ('T', 'Louis Vuitton', 'firmę', 800, 70, (110, 70, 40), True)]),
          ('Jego', [('I', 'trunk', 360, 640, 0.8, 'płaskie'), ('I', 'trunk', 360, 500, 0.8, 'układać'), ('I', 'trunk', 360, 360, 0.8, 'drugim'),
                    ('T', 'Hit!', 'Hit', 860, 110, GREEN)])])


def levis():
    film("LEVI'S", (190, 30, 45), [('Moje dżinsy były…', 66, None)],
         [('I', 'jeans', 360, 540, 1.2, 'dżinsy'), ('T', 'DLA GÓRNIKÓW?!', 'górników', 860, 84, RED)],
         'spodnie z nitami',
         [('Levi', [('M', 200, 600, 'Levi', 'Levi Strauss'), ('I', 'box', 500, 540, 0.8, 'materiały', (50, 90, 160)), ('T', 'San Francisco', 'Francisco', 860, 60)]),
          ('Krawiec', [('M', 180, 600, 'Krawiec', 'Jacob Davis'), ('I', 'jeans', 480, 560, 0.8, 'kieszenie'), ('T', 'kieszenie się prują', 'prują', 860, 56, RED, True)]),
          ('Wzmacnia', [('I', 'jeans', 360, 500, 1.1, 'Wzmacnia'), ('T', 'metalowe nity', 'nitami', 800, 70, (230, 170, 0), True)]),
          ('Tysiąc', [('Y', '1873', 'Tysiąc'), ('I', 'doc', 360, 500, 1, 'patentują'), ('T', 'patent!', 'patentują', 780, 100, GREEN)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'jeans', 360, 500, 1.1, 'Dziś'), ('T', 'cały świat', 'cały', 820, 80)])])


def crocs():
    film('CROCS', (60, 160, 70), [('Miałem być…', 80, None)],
         [('I', 'shoe', 360, 520, 1.3, 'być', GREEN), ('T', 'BUTEM DO ŁÓDKI?!', 'łódki', 860, 76, RED)],
         'najbrzydsze buty świata',
         [('Trzech', [('M', 150, 600, 'kolegów', None, 1.1), ('M', 330, 600, 'kolegów', None, 1.1), ('M', 510, 600, 'chce', None, 1.1),
                      ('T', 'nie ślizga się na łódce', 'ślizga', 860, 48, INK, True)]),
          ('Kupują', [('I', 'box', 360, 500, 1, 'materiał', (120, 200, 120)), ('T', 'lekki materiał z Kanady', 'Kanady', 780, 50)]),
          ('Rok', [('Y', '2002', 'Rok'), ('I', 'van', 360, 520, 0.8, 'łodzi', BLUE), ('T', 'targi łodzi', 'targach', 780, 70)]),
          ('Wszystkie', [('I', 'shoe', 360, 500, 1, 'Wszystkie', GREEN), ('T', '200 par znika!', 'znika', 780, 80, GREEN, True)]),
          ('Ludzie', [('T', 'brzydkie…', 'brzydki', 460, 100, RED), ('M', 360, 760, 'noszą', None, 1.3), ('T', 'i tak noszą', 'noszą', 1000, 70, GREEN)])])


# ---------------- wynalazki ----------------
def postit():
    film('POST-IT', (240, 200, 40), [('Byłem nieudanym…', 70, None)],
         [('I', 'tube', 360, 540, 1.3, 'nieudanym'), ('T', 'KLEJEM?!', 'klejem', 860, 110, RED)],
         'słaby klej, świetny pomysł',
         [('Rok', [('Y', '1968', 'Rok'), ('M', 200, 600, 'Spencer', 'Spencer Silver'), ('I', 'tube', 500, 540, 0.8, 'mocnego'), ('T', '3M', '3M', 860, 90, RED)]),
          ('Wychodzi', [('I', 'tube', 360, 500, 1, 'Wychodzi'), ('T', 'słaby…', 'słaby', 760, 100, RED)]),
          ('Przez', [('T', '???', 'wie', 560, 130, GREY)]),
          ('Kolega', [('M', 200, 600, 'Art', 'Art Fry'), ('I', 'books', 480, 560, 0.9, 'śpiewniku'), ('T', 'zakładki spadają', 'gubi', 860, 60, RED)]),
          ('Smaruje', [('I', 'sticky', 360, 500, 1.1, 'Smaruje'), ('T', 'trzyma i odkleja!', 'odklejają', 800, 64, GREEN, True), ('T', 'Bingo!', 'Bingo', 960, 100, RED)])])


def rzepy():
    film('RZEP', (120, 120, 130), [('Wymyślił mnie…', 70, None)],
         [('M', 360, 560, 'Wymyślił', None, 1.2), ('T', 'PIES?!', 'pies', 860, 130, RED)],
         'haczyki z łopianu',
         [('Rok', [('Y', '1941', 'Rok'), ('T', 'Szwajcaria', 'Szwajcaria', 400, 70), ('I', 'flag', 360, 620, 0.7, 'Szwajcaria', RED)]),
          ('George', [('M', 200, 600, 'George', 'G. de Mestral'), ('I', 'house', 520, 560, 0.7, 'spaceru'), ('T', 'spacer z psem', 'psem', 860, 64)]),
          ('sierści', [('I', 'burr', 220, 520, 1, 'rzepy'), ('I', 'burr', 480, 560, 0.7, 'łopianu'), ('T', 'rzepy na sierści', 'sierści', 800, 64, BROWN, True)]),
          ('Pod', [('I', 'burr', 360, 500, 1.6, 'mikroskopem'), ('T', 'haczyki!', 'haczyki', 820, 100, RED)]),
          ('Kopiuje', [('I', 'box', 360, 500, 1, 'materiale', (120, 120, 130)), ('T', 'haczyk + pętelka', 'materiale', 760, 70)]),
          (('Tysiąc', 1), [('Y', '1955', ('Tysiąc', 1)), ('I', 'doc', 360, 480, 0.9, 'patent'), ('I', 'shoe', 360, 760, 0.8, 'buty'), ('T', 'zapina buty', 'zapina', 960, 70, GREEN)])])


def mikrofalowka():
    film('MIKROFALÓWKA', (60, 60, 70), [('Wymyśliła mnie…', 66, None)],
         [('I', 'microwave', 360, 540, 1.2, 'Wymyśliła'), ('T', 'CZEKOLADA?!', 'czekolada', 860, 100, RED)],
         'radar w kuchni',
         [('Rok', [('Y', '1945', 'Rok'), ('M', 200, 600, 'Percy', 'Percy Spencer'), ('I', 'radio', 500, 540, 0.9, 'radarze'), ('T', 'radar', 'radarze', 860, 80)]),
          ('Czekoladka', [('I', 'brick', 360, 500, 1, 'Czekoladka', (110, 60, 35)), ('T', 'roztopiona!', 'topi', 780, 90, RED)]),
          ('Kładzie', [('I', 'radio', 200, 520, 0.7, 'Kładzie'), ('A', 290, 520, 410, 'popcorn'), ('I', 'popcorn', 530, 540, 1, 'popcorn'),
                       ('T', 'popcorn!', 'popcorn', 820, 90, RED, True)]),
          ('Pierwsza', [('M', 200, 640, 'Pierwsza', None, 1.2), ('I', 'microwave', 470, 540, 0.9, 'dwa'), ('T', '~2 metry', 'metry', 860, 100, RED)]),
          ('Dziś', [('D', 'Dziś'), ('I', 'microwave', 360, 520, 1.2, 'Dziś'), ('T', 'w każdej kuchni', 'kuchni', 820, 70)])])


def superglue():
    film('SUPER GLUE', BLUE, [('Byłem…', 90, None)],
         [('I', 'tube', 360, 540, 1.4, 'Byłem'), ('T', 'ZA BARDZO KLEJĄCY?!', 'klejący', 860, 70, RED)],
         'klej, którego nikt nie chciał',
         [('Rok', [('Y', '1942', 'Rok'), ('M', 200, 600, 'Harry', 'Harry Coover'), ('I', 'camera', 500, 540, 0.7, 'celowników'),
                   ('T', 'plastik do celowników', 'plastiku', 860, 50)]),
          ('Wychodzi', [('I', 'tube', 360, 500, 1.1, 'Wychodzi'), ('T', 'klei WSZYSTKO', 'wszystko', 780, 70, RED, True)]),
          ('Odrzucają', [('I', 'tube', 360, 500, 0.9, 'Odrzucają'), ('X', 200, 380, 520, 620, 'Odrzucają')]),
          ('Po', [('I', 'calendar', 360, 500, 1, 'latach'), ('T', 'po latach…', 'latach', 760, 80)]),
          (('Tysiąc', 1), [('Y', '1958', ('Tysiąc', 1)), ('I', 'house', 360, 500, 1, 'sklepów'), ('T', 'w sklepach!', 'sklepów', 780, 80, GREEN)]),
          ('Uważaj', [('I', 'tube', 360, 500, 1.1, 'Uważaj'), ('T', 'uważaj na palce!', 'palce', 800, 70, RED, True)])])


def pringles():
    film('PRINGLES', RED, [('Mój twórca został pochowany…', 50, None)],
         [('I', 'can', 360, 540, 1.5, 0.35, RED), ('T', 'W PUSZCE?!', 'puszce', 820, 110, RED)],
         'chipsy w tubie',
         [('Lata', [('I', 'bag', 250, 560, 1.0, 'torebkach', (240, 200, 60)), ('T', 'okruchy', 'kruszą', 470, 50, INK, False, 520),
                    ('X', 140, 440, 360, 680, 'wietrzeją'), ('T', 'kruszą się i wietrzeją', 'wietrzeją', 820, 52, RED)]),
          ('Chemik', [('M', 190, 560, 'Chemik', 'Fredric Baur'), ('I', 'bulb', 500, 520, 0.9, 'kształcie'),
                      ('T', 'jeden kształt, jeden na drugim', 'drugim', 820, 42, INK, True)]),
          (('I', 1), [('I', 'can', 360, 520, 1.5, 'tubę', RED), ('T', 'TUBA!', 'tubę', 820, 96, RED, True)]),
          ('Tysiąc', [('Y', '1968', 'Tysiąc'), ('I', 'can', 230, 560, 0.9, 'wchodzę', RED), ('I', 'can', 360, 560, 0.9, 'sklepów', GREEN),
                      ('I', 'can', 490, 560, 0.9, 'sklepów', BLUE), ('T', 'wchodzę do sklepów', 'sklepów', 820, 58, INK, True)]),
          ('Dwa', [('Y', '2008', 'Dwa'), ('M', 220, 560, 'Baur', 'Baur'), ('I', 'can', 500, 540, 1.1, 'puszce', RED),
                   ('T', 'tak chciał', 'chciał', 820, 76, RED, True)]),
          (('Dziś', 0), [('D', 'Dziś'), ('I', 'can', 360, 520, 1.4, 'Dziś', RED), ('T', 'w każdym sklepie', 'sklepie', 820, 64, GREEN)])],
         under=(250, 215, 70))


# ---------------- seria 5: najmocniejsze haczyki ----------------
POTATO = (196, 150, 90)
PINK = (250, 150, 190)


def panziemniak():
    film('PAN ZIEMNIAK', (200, 60, 40), [('Kiedyś trzeba było mieć…', 54, None)],
         [('I', 'potato', 360, 560, 1.7, 'trzeba'), ('T', 'PRAWDZIWEGO ZIEMNIAKA?!', 'ziemniaka', 860, 64, RED)],
         'zabawka z warzywa',
         [('Rok', [('Y', '1952', 'Rok'), ('M', 190, 580, 'George', 'George Lerner'), ('I', 'potato', 480, 600, 0.9, 'oczy'),
                   ('T', 'oczy, nos i usta', 'usta', 860, 60, INK, True)]),
          (('Ziemniak', 2), [('I', 'potato', 360, 540, 1.6, ('Ziemniak', 2)), ('T', 'z kuchni!', 'kuchni', 840, 90, RED, True)]),
          (('pierwszą', 0), [('I', 'tv', 360, 520, 1.5, 'pierwszą'), ('T', '1. reklama zabawki w TV', 'telewizji', 840, 50, INK, True)]),
          ('gniją', [('I', 'potato', 360, 520, 1.3, 'gniją', (130, 120, 60)), ('X', 200, 400, 520, 640, 'narzekają'),
                     ('T', 'ziemniaki gniją', 'gniją', 820, 70, RED)]),
          (('Tysiąc', 1), [('Y', '1964', ('Tysiąc', 1)), ('I', 'potato', 360, 540, 1.4, 'plastikowe', (230, 170, 80)),
                      ('T', 'plastikowe ciało', 'plastikowe', 840, 70, GREEN, True)]),
          (('Dziś', 0), [('D', 'Dziś'), ('I', 'potato', 360, 520, 1.4, 'Dziś'), ('I', 'star', 560, 360, 0.8, 'filmach'),
                         ('T', 'gwiazda filmów', 'filmach', 840, 70, INK, True)])])


def supersoaker():
    film('SUPER SOAKER', (40, 120, 220), [('Wymyślił mnie…', 70, None)],
         [('I', 'squirt', 340, 560, 1.4, 'mnie'), ('I', 'rocket', 590, 760, 0.6, 'inżynier'), ('T', 'INŻYNIER NASA?!', 'inżynier', 940, 84, RED)],
         'pistolet na wodę',
         [('Rok', [('Y', '1982', 'Rok'), ('M', 190, 580, 'Lonnie', 'Lonnie Johnson'), ('I', 'box', 480, 600, 1.0, 'lodówki', WHITE),
                   ('T', 'nowa lodówka', 'lodówki', 860, 64, INK, True)]),
          ('Podłącza', [('I', 'squirt', 300, 560, 1.2, 'dyszę'), ('T', 'woda przez całą łazienkę!', 'łazienkę', 860, 50, BLUE, True)]),
          ('Robi', [('I', 'squirt', 360, 540, 1.6, 'pistolet'), ('T', 'pistolet na wodę', 'wodę', 840, 70, INK, True)]),
          ('Firmy', [('M', 360, 560, 'Firmy', None, 1.3), ('X', 220, 420, 500, 700, 'odrzucają'), ('T', 'odrzucony przez lata', 'lata', 860, 56, RED)]),
          (('Tysiąc', 1), [('Y', '1990', ('Tysiąc', 1)), ('I', 'house', 360, 540, 1.0, 'sklepów'), ('T', 'w sklepach!', 'sklepów', 820, 80, GREEN, True)]),
          (('Dziś', 0), [('D', 'Dziś'), ('I', 'money', 360, 540, 1.3, 'Dziś'), ('T', 'ponad 1 MLD $', 'miliard', 840, 84, GREEN, True)])])


def popsicle():
    film('LÓD NA PATYKU', (240, 80, 90), [('Wymyślił mnie…', 70, None)],
         [('I', 'popsicle', 360, 520, 1.6, 'mnie'), ('T', '11-LATEK?!', 'jedenastolatek', 900, 120, RED)],
         'przypadek z kubkiem',
         [('Rok', [('Y', '1905', 'Rok'), ('M', 190, 600, 'Frank', 'Frank, 11 lat', 1.0), ('I', 'cup', 480, 600, 1.0, 'kubku'),
                   ('T', 'napój + patyczek', 'patyczkiem', 860, 64, INK, True)]),
          ('Zapomina', [('I', 'cup', 360, 520, 1.1, 'Zapomina'), ('I', 'star', 200, 330, 0.5, 'noc'), ('I', 'star', 520, 300, 0.4, 'noc'),
                        ('T', 'cała noc na mrozie', 'noc', 840, 60, BLUE, True)]),
          ('Rano', [('I', 'popsicle', 360, 520, 1.5, 'zamarznięty', (250, 120, 60)), ('T', 'ZAMARZŁ!', 'zamarznięty', 860, 100, BLUE, True)]),
          ('Po', [('M', 200, 580, 'dzieci', 'tata Frank'), ('I', 'popsicle', 460, 560, 0.8, 'dzieci', GREEN), ('I', 'popsicle', 560, 560, 0.8, 'dzieci', PURP)]),
          (('Tysiąc', 1), [('Y', '1924', ('Tysiąc', 1)), ('I', 'doc', 360, 540, 1.0, 'patent'), ('T', 'patent', 'patent', 820, 90, GREEN, True)]),
          (('Dzieci', 1), [('I', 'popsicle', 360, 520, 1.4, ('Dzieci', 1)), ('T', 'POPSICLE', 'Popsicle', 840, 100, RED, True)])])


def frisbee():
    film('FRISBEE', (250, 120, 30), [('Byłem…', 90, None)],
         [('I', 'disc', 360, 540, 1.8, 'Byłem', (200, 205, 215)), ('T', 'BLACHĄ PO CIEŚCIE?!', 'cieście', 860, 72, RED)],
         'talerz, który lata',
         [('Miasto', [('I', 'house', 220, 560, 0.9, 'Piekarnia'), ('I', 'disc', 500, 580, 0.9, 'blachach', (200, 205, 215)),
                      ('T', 'piekarnia Frisbie', 'Frisbie', 860, 64, INK, True)]),
          ('Studenci', [('M', 160, 600, 'Studenci'), ('I', 'disc', 360, 420, 0.6, 'rzucają', (200, 205, 215)), ('M', 560, 600, 'rzucają'),
                        ('T', '„FRISBIE!”', ('Frisbie', 1), 860, 96, RED, True)]),
          ('Tysiąc', [('Y', '1948', 'Tysiąc'), ('M', 200, 580, 'Walter', 'W. Morrison'), ('I', 'disc', 480, 560, 1.0, 'plastikowy', ORANGE),
                      ('T', 'plastikowy talerz', 'talerz', 860, 64, INK, True)]),
          ('Firma', [('I', 'disc', 360, 540, 1.3, 'Firma', RED), ('T', 'nazwa: FRISBEE', ('Frisbee', 1), 840, 70, GREEN, True)]),
          (('Dziś', 0), [('D', 'Dziś'), ('M', 160, 620, 'Dziś'), ('I', 'disc', 360, 420, 0.7, 'latam', ORANGE), ('M', 560, 620, 'parku'),
                         ('T', 'w każdym parku', 'parku', 860, 64, GREEN)])])


def teddy():
    film('MIŚ TEDDY', BROWN, [('Mam imię…', 84, None)],
         [('I', 'bear', 360, 560, 2.2, 'imię', BROWN), ('T', 'PO PREZYDENCIE?!', 'prezydencie', 880, 80, RED)],
         'najsłynniejsza przytulanka',
         [('Rok', [('Y', '1902', 'Rok'), ('M', 200, 580, 'Prezydent', 'T. Roosevelt'), ('I', 'flag', 500, 500, 0.7, 'polowaniu',
                   [RED, WHITE, RED, WHITE, RED])]),
          ('Odmawia', [('I', 'bear', 360, 560, 1.6, 'niedźwiedzia', BROWN), ('T', 'NIE strzela', 'Odmawia', 860, 80, GREEN, True)]),
          ('Gazety', [('I', 'doc', 360, 540, 1.2, 'Gazety'), ('T', 'rysunek w gazetach', 'rysunek', 840, 58, INK, True)]),
          ('Sklepikarz', [('M', 190, 580, 'Sklepikarz', 'M. Michtom'), ('I', 'bear', 490, 580, 1.2, 'misia', BROWN),
                          ('T', '„Teddy”', ('Teddy', 1), 860, 100, RED, True)]),
          ('Tak', [('M', 360, 560, 'prezydenta', 'Teddy = Theodore'), ('T', 'przezwisko prezydenta', 'prezydenta', 860, 50, INK, True)]),
          (('Dziś', 0), [('D', 'Dziś'), ('I', 'bed', 360, 560, 1.2, 'Dziś'), ('I', 'bear', 360, 470, 0.7, 'łóżek', BROWN),
                         ('T', 'w milionach łóżek', 'łóżek', 840, 60, GREEN)])])


def wd40():
    film('WD-40', (40, 80, 170), [('Chroniłem przed rdzą…', 58, None)],
         [('I', 'can', 250, 580, 1.4, 'Chroniłem', BLUE), ('I', 'rocket', 500, 560, 1.2, 'rakiety'), ('T', 'RAKIETY?!', 'rakiety', 900, 110, RED)],
         'płyn z 40. próby',
         [('Rok', [('Y', '1953', 'Rok'), ('I', 'factory', 360, 560, 1.0, 'firma'), ('T', 'płyn, który wypiera wodę', 'wodę', 860, 50, INK, True)]),
          ('Trzydzieści', [('T', '39 prób', 'Trzydzieści', 560, 110, RED), ('X', 180, 460, 540, 660, 'udaje')]),
          ('Czterdziesta', [('T', 'próba nr 40', 'Czterdziesta', 520, 96, GREEN, True), ('I', 'can', 360, 760, 1.0, 'nazwa', BLUE),
                            ('T', 'Water Displacement 40', 'nazwa', 1000, 44, INK)]),
          ('Chronię', [('I', 'rocket', 360, 560, 1.5, 'Chronię'), ('T', 'rakiety Atlas', 'Atlas', 860, 72, INK, True)]),
          ('Pracownicy', [('M', 220, 580, 'Pracownicy'), ('I', 'can', 330, 600, 0.6, 'wynoszą', BLUE), ('I', 'house', 520, 580, 0.8, 'domu'),
                          ('T', 'wynoszą mnie do domu', 'domu', 860, 54, RED, True)]),
          (('Tysiąc', 1), [('Y', '1958', ('Tysiąc', 1)), ('I', 'can', 260, 560, 0.9, 'sklepów', BLUE), ('I', 'can', 460, 560, 0.9, 'sklepów', BLUE),
                      ('T', 'w sklepach', 'sklepów', 820, 76, GREEN, True)]),
          (('Dziś', 0), [('D', 'Dziś'), ('I', 'garage', 360, 540, 1.3, 'Dziś'), ('T', 'w każdym garażu', 'garażu', 840, 64, GREEN)])])


def guma():
    film('GUMA BALONOWA', PINK, [('Wymyślił mnie…', 70, None)],
         [('I', 'gum', 360, 520, 1.6, 'mnie'), ('T', 'KSIĘGOWY?!', 'księgowy', 880, 110, RED)],
         'różowy balon',
         [('Rok', [('Y', '1928', 'Rok'), ('M', 190, 580, 'Walter', 'Walter Diemer'), ('I', 'chart', 480, 580, 0.8, 'księgowym'),
                   ('T', 'księgowy w fabryce', 'fabryce', 860, 58, INK, True)]),
          ('Po', [('I', 'pot', 360, 560, 1.2, 'miesza'), ('T', 'eksperymenty po pracy', 'gumy', 860, 52, INK, True)]),
          ('Wychodzi', [('M', 250, 600, 'Wychodzi'), ('I', 'gum', 440, 480, 0.9, 'balony'), ('T', 'BALONY!', 'balony', 860, 100, RED, True)]),
          ('Jedyny', [('I', 'jar', 360, 540, 1.2, 'barwnik', PINK), ('T', 'tylko różowy barwnik', 'różowy', 840, 56, (230, 80, 140), True)]),
          ('Dlatego', [('I', 'gum', 360, 540, 1.5, 'Dlatego'), ('T', 'różowa do dziś', 'różowa', 840, 76, (230, 80, 140))]),
          ('Pierwsza', [('I', 'house', 360, 540, 1.0, 'partia'), ('T', 'wyprzedana w 1 popołudnie', 'popołudnie', 840, 50, GREEN, True)])],
         under=PINK)


if __name__ == '__main__':
    globals()[os.environ['FILM']]()
