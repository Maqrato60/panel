# Formularze

Strona do tworzenia i wypełniania formularzy, na wzór Formularzy Google. Od razu zawiera formularz „Zorganizowana gra w Among Us”.

## Uruchomienie

Potrzebna jest Java 17 lub nowsza (https://adoptium.net).

- Windows: kliknij dwukrotnie `start.bat`.
- Linux i macOS: `./start.sh`

Panel organizatora otworzy się sam w przeglądarce. Jeśli nie, skopiuj adres wypisany w oknie programu.
Gdy Windows zapyta o dostęp do sieci, zezwól na sieci prywatne. Inaczej link nie zadziała u innych osób.

## Kto co widzi

- Osoba z linkiem może tylko otworzyć i wypełnić formularz.
- Edycja i odpowiedzi wymagają klucza z `dane/klucz.txt`. Nie wysyłaj nikomu tego pliku ani adresu z `klucz=`.
- Link działa w tej samej sieci Wi-Fi, dopóki program jest włączony. Żeby działał w całym internecie, postaw program na serwerze: [HOSTING.md](HOSTING.md).

## Aktualizacja na komputerze

1. Zamknij okno programu.
2. Rozpakuj nowy `Formularze.zip` w to samo miejsce co poprzednio i zgódź się na zamianę plików. Folderu `dane` nie ma w paczce, więc Twoje dane zostaną.
3. Uruchom `start.bat`. Program sam zrobi kopię danych sprzed aktualizacji w `dane/kopie`.

Numer wersji widać na dole listy formularzy. Na serwerze wystarczy `sudo formularze-aktualizuj`.

## Dane

Wszystko zapisuje się w folderze `dane`. Kopia tego folderu to pełna kopia zapasowa.
Zmienne środowiskowe opisuje [HOSTING.md](HOSTING.md).

## Co potrafi

- Pytania: tekst, wybór, lista, kolor postaci, skala, gwiazdki, układanie w kolejności, liczba, e-mail, data i godzina. Formularz można podzielić na strony, a pytanie albo całą stronę pokazać tylko po wybranej odpowiedzi.
- Przy każdym pytaniu „Więcej ustawień”: ile osób może wybrać tę samą odpowiedź, ile zaznaczeń, ile znaków, losowa kolejność. Listę odpowiedzi można wkleić, każdy wiersz osobno.
- Zapisy: limit miejsc, początek i koniec, hasło, lista rezerwowa, jedno zgłoszenie z urządzenia, lista zapisanych, termin i miejsce spotkania z plikiem do kalendarza.
- Po zapisaniu: ten sam link pokazuje na tym samym urządzeniu własne zgłoszenie, wiadomość od organizatora oraz przyciski „Popraw odpowiedzi” i „Zrezygnuj”.
- Odpowiedzi: podsumowania, wykres dni, wyszukiwarka, sortowanie, obecność, notatki, losowanie pokoi i osoby, drukowanie, plik do Excela.
- Formularze: 16 gotowych wzorów (między innymi Among Us, Minecraft, Roblox, turniej, urodziny), wyglądy z własnymi rysunkami, powielanie, zapis do pliku i wczytanie z pliku, kod QR i gotowe zaproszenie na czat.

## Budowa

| Część | Język | Miejsce |
|---|---|---|
| Serwer, zapis i sprawdzanie danych | Java, bez bibliotek | `src/main/java` |
| Silnik wyników (głosy, najlepsza para terminów, średnia, mediana, losowanie pokoi, punkty rankingu) i kody QR | C++ skompilowany do WebAssembly | `src/main/cpp` |
| Strona | HTML, CSS, JavaScript | `src/main/resources/web` |

`mvn package` uruchamia testy i tworzy `target/formularze.jar`, który `start.bat` i `start.sh` znajdą same. W IntelliJ otwórz folder z `pom.xml`.
Po zmianie `silnik.cpp` uruchom `src/main/cpp/zbuduj.sh` (wymaga clang i lld).

Czcionki Grandstander i Onest są na licencji SIL Open Font License.
To projekt fanowski, niezwiązany z firmami Innersloth, Mojang, Microsoft ani Roblox. Wszystkie postacie i rysunki powstały od zera.
