# MietekOS

Twój własny system operacyjny na laptopa. Uruchamiasz go z pendrive'a, a jak się spodoba,
instalujesz na dysku. Bazuje na Ubuntu 24.04 LTS (aktualizacje do 2029 r.), ma lekki pulpit XFCE
i jest po polsku.

## Zrzuty ekranu

| | |
|---|---|
| ![Ekran blokady](zrzuty/02-ekran-blokady.png) | ![Logowanie](zrzuty/03-logowanie.png) |
| ![Pulpit](zrzuty/04-pulpit.png) | ![Menu Start](zrzuty/05-menu-start.png) |
| ![Projekty](zrzuty/06-projekty.png) | ![Kreator — logowanie do Claude](zrzuty/07-kreator-claude.png) |

## Co jest w środku

| Do czego          | Programy                                                        |
|-------------------|-----------------------------------------------------------------|
| **Claude**        | Asystent AI na pasku, w menu i pod **Win+C**; Claude Code do projektów |
| **Projekty**      | Własna aplikacja MietekOS do zarządzania projektami (opis niżej) |
| Internet          | Firefox, Transmission (torrenty)                                |
| Biuro             | LibreOffice (Writer, Calc, Impress), czytnik PDF, kalendarz, skaner |
| Muzyka i filmy    | VLC, Rhythmbox, Audacity, OBS Studio (nagrywanie ekranu)        |
| Grafika           | GIMP, gThumb, Ristretto, Cheese (kamerka)                       |
| Gry               | Saper, Sudoku, Pasjans, Szachy, 2048, Quadrapassel, SuperTux    |
| Programowanie     | VS Code (albo Geany), Git, Meld, Python, kompilatory            |
| Bezpieczeństwo    | Zapora, automatyczne aktualizacje, Timeshift (punkty przywracania) |
| Narzędzia         | Pliki, Terminal, Kalkulator, Dyski, GParted, archiwa (zip/rar/7z) |
| Sklep z aplikacjami | GNOME Software + Flathub (tysiące darmowych programów)        |
| Laptop            | Wi-Fi, Bluetooth, dźwięk, drukarki, oszczędzanie baterii (TLP)  |
| Instalator        | Calamares: instalacja na dysk, także obok Windowsa              |

Do tego **Centrum powitalne MietekOS**, własna tapeta, logo, ekran startowy, menu startowe
i nazwa systemu.

## Kreator pierwszego uruchomienia

Po instalacji, przy pierwszym logowaniu, MietekOS prowadzi Cię krok po kroku (jak Windows):

1. **Internet**: wybierasz sieć Wi-Fi i wpisujesz hasło.
2. **Wygląd**: ciemny albo jasny.
3. **Konto Claude (wymagane)**: kreator instaluje Claude Code i otwiera logowanie. Przycisk
   „Dalej” odblokowuje się dopiero po zalogowaniu. Jeśli nie masz teraz internetu, możesz
   dokończyć później, a kreator przypomni o tym przy następnym logowaniu.
4. **Projekty**: folder na projekty, podpis do Gita, adresy repozytoriów z GitHuba do pobrania.

Kreator możesz uruchomić ponownie z menu: **Konfiguracja MietekOS**.

## Aplikacja Projekty

Osobna aplikacja (to nie jest aplikacja Claude), w której zarządzasz wszystkimi projektami:

- lista projektów z wyszukiwarką i filtrem statusu, sortowanie po dacie, nazwie, ocenie i statusie,
- **ocena w gwiazdkach (1–5)**, **status** (Pomysł / W trakcie / Testy / Gotowe / Wstrzymane), opis, tagi,
- **notatki**, które zapisują się same,
- informacje z **Gita**: gałąź, liczba zmian, ostatni commit, adres repozytorium,
- przyciski: **Zapytaj Claude** (otwiera Claude Code w folderze projektu), **Edytuj kod**,
  **Folder**, **Terminal**, **Commit i push**, **Pobierz zmiany**,
- **Nowy projekt** z szablonu (pusty, strona WWW, Python, Node.js) i **Sklonuj z GitHuba**.

Uruchomisz ją z paska, z menu albo skrótem **Win+P**. Dane trzymane są w `~/.config/mietekos/projekty.json`.

## Skróty klawiszowe (jak w Windowsie)

| Skrót | Co robi |
|-------|---------|
| Win | menu Start |
| Win+E | pliki |
| Win+C | Claude |
| Win+P | Projekty |
| Win+L | zablokuj ekran |
| Win+I | ustawienia |
| Win+R | uruchom program |
| Win+←/→/↑ | okno na pół ekranu / maksymalizuj |
| Ctrl+Shift+Esc, Ctrl+Alt+Del | menedżer zadań |
| Print Screen, Win+Shift+S | zrzut ekranu (całość / zaznaczenie) |
| Alt+F4 | zamknij okno |

## Jak zdobyć plik ISO

### Sposób 1: pobierz gotowy (najprościej)

1. Wejdź na GitHubie w zakładkę **Actions** i wybierz **„MietekOS — budowanie ISO”**.
2. Otwórz ostatnie udane uruchomienie (zielony ptaszek).
3. Na dole w **Artifacts** pobierz **MietekOS-ISO** i rozpakuj plik zip.

Automat buduje system sam po każdej zmianie w folderze `mietekos/`. Możesz go też włączyć
ręcznie przyciskiem **Run workflow**.

### Sposób 2: zbuduj sam (Ubuntu 24.04, około 20 GB wolnego miejsca)

```bash
sudo apt-get install debootstrap squashfs-tools xorriso grub-pc-bin grub-efi-amd64-bin mtools dosfstools librsvg2-bin
```

```bash
cd mietekos && sudo ./build.sh
```

Gotowy plik znajdziesz w `mietekos/out/MietekOS-1.0-amd64.iso`. Szybsze budowanie, ale
trochę większy plik, daje `sudo COMPRESSION=zstd ./build.sh`.

## Jak wgrać na pendrive i uruchomić

1. Weź pendrive'a 8 GB lub większego. **Wszystko, co na nim jest, zostanie skasowane.**
2. Wgraj ISO programem [balenaEtcher](https://etcher.balena.io/) albo [Rufus](https://rufus.ie/)
   (w Rufusie wybierz tryb „DD” jeśli zapyta).
3. Włóż pendrive'a do laptopa, włącz go i wciśnij klawisz menu startowego. Zwykle to **F12**,
   **F9**, **F11** albo **Esc**, zależy od producenta.
4. Wybierz pendrive'a, a potem **„Uruchom MietekOS”**.

Jeśli laptop nie chce wystartować z pendrive'a, wyłącz **Secure Boot** w ustawieniach UEFI/BIOS
(jest też opcja „Ustawienia UEFI” w menu startowym MietekOS).

W trybie z pendrive'a zalogujesz się automatycznie jako **mietek** (bez hasła).

## Instalacja na dysku

W Centrum powitalnym kliknij **„Zainstaluj MietekOS na dysku”** albo znajdź **Zainstaluj MietekOS**
w menu. Instalator zapyta o język, strefę czasową, klawiaturę i dysk, a potem o nazwę
użytkownika i hasło. Możesz zainstalować system obok Windowsa albo zamiast niego.
**Zrób kopię ważnych plików przed instalacją!**

## Jak zmienić system pod siebie

| Co chcesz zmienić          | Gdzie                                                    |
|----------------------------|----------------------------------------------------------|
| Dodać lub usunąć programy  | `packages.txt`, jeden pakiet w linii                     |
| Tapetę, logo               | `branding/wallpaper.svg`, `branding/logo.svg`            |
| Wygląd pulpitu i panelu    | `rootfs/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/`       |
| Centrum powitalne          | `rootfs/usr/local/bin/mietekos-witaj` (Python + GTK)     |
| Aplikację Projekty         | `rootfs/usr/local/bin/mietekos-projekty`                 |
| Kreator konfiguracji       | `rootfs/usr/local/bin/mietekos-konfiguracja`             |
| Menu startowe pendrive'a   | `grub/grub.cfg`                                          |
| Wersję                     | `VERSION`                                                |
| Instalator                 | `rootfs/etc/calamares/`                                  |

Pliki z `rootfs/` są kopiowane wprost do systemu (np. `rootfs/etc/casper.conf` trafia do
`/etc/casper.conf`).

## Jak to działa (dla ciekawych)

`build.sh` po kolei:

1. pobiera minimalne Ubuntu 24.04 (`debootstrap`),
2. robi grafiki z plików SVG,
3. wchodzi do środka nowego systemu (`chroot`) i uruchamia `chroot-setup.sh`, który
   instaluje programy, ustawia język polski i nakłada pliki z `rootfs/`,
4. pakuje system do `filesystem.squashfs`,
5. składa obraz ISO, który startuje zarówno na starszych komputerach (BIOS), jak i nowych (UEFI).

Snapy są wyłączone: programy są zwykłymi pakietami `.deb` albo z Flathuba.
