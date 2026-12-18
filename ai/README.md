# AI planera

Dwa modele trenowane na Twojej karcie graficznej (NVIDIA) w ok. 30 minut:

1. **Model językowy** (Qwen2.5-1.5B-Instruct + LoRA) – pisze scenariusze draw-my-life (tytuł-haczyk, tekst lektora,
   opis z tagami) i proponuje tytuły w stylu Twoich filmów. Uczy się na `dane/scenariusze.jsonl` (Twoje 86 filmów)
   i na najlepszych polskich tytułach z `dane/tytuly.jsonl`.
2. **Predyktor wyświetleń** (multilingual-e5-small) – ocenia siłę tytułu w skali 0–100 na podstawie ok. 2600 krótkich
   filmów z publicznych wyników wyszukiwania YouTube (tytuł, wyświetlenia, wiek filmu).

## Trening (Windows)

1. Python 3.11–3.13 z python.org i aktualne sterowniki NVIDIA.
2. Dwuklik `start_trening.bat` (albo `start_trening.bat --minuty 30`). Pierwsze uruchomienie pobiera PyTorch
   i modele (kilka GB).
3. Wynik w `wynik/`: `planer-ai.gguf`, `predyktor.zip`, `probki.txt` (scenariusze AI dla marek, których nie widział).

## Do planera

Zakładka **AI → Model** (admin): wgraj `planer-ai.gguf` i `predyktor.zip`. Planer liczy na procesorze serwera
(model 1.5B zajmuje ok. 2 GB RAM).

## Odświeżenie danych

- `python zbuduj_dane.py` – scenariusze z repo (po dodaniu nowych filmów),
- `python zbierz_tytuly.py dane/tytuly.jsonl $(cat dane/zapytania.txt)` – świeże tytuły z YouTube.
