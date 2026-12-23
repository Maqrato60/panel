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

Wszystko zapisuje się w folderze `dane`. Kopia tego folderu to pełna kopia zapasowa.
Zmienne środowiskowe opisuje [HOSTING.md](HOSTING.md).

## Budowa

| Część | Język | Miejsce |
|---|---|---|
| Serwer, zapis i sprawdzanie danych | Java, bez bibliotek | `src/main/java` |
| Silnik wyników (głosy, najlepsza para terminów, średnia, mediana, losowanie pokoi) | C++ skompilowany do WebAssembly | `src/main/cpp` |
| Strona | HTML, CSS, JavaScript | `src/main/resources/web` |

`mvn package` uruchamia testy i tworzy `target/formularze.jar`, który `start.bat` i `start.sh` znajdą same. W IntelliJ otwórz folder z `pom.xml`.
Po zmianie `silnik.cpp` uruchom `src/main/cpp/zbuduj.sh` (wymaga clang i lld).

Czcionki Grandstander i Onest są na licencji SIL Open Font License.
To projekt fanowski, niezwiązany z firmą Innersloth. Postacie są narysowane od zera.
