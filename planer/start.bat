@echo off
cd /d "%~dp0"

rem Uruchomione prosto z ZIP-a? Windows rozpakowuje wtedy do folderu Temp,
rem ktory czysci sie po restarcie - i wszystko znika.
echo %~dp0 | find /i "\Temp\" >nul
if not errorlevel 1 (
  echo.
  echo  UWAGA: uruchamiasz planer prosto z ZIP-a lub z folderu Temp.
  echo  Rozpakuj ZIP ^(prawy klik - Wyodrebnij wszystkie^) np. na Pulpit
  echo  i uruchom start.bat z rozpakowanego folderu.
  echo.
  pause
  exit /b
)

rem Dane (hasla, klucze, polaczenia, filmy) trzymamy w Dokumentach:
rem Dokumenty\Planer\data - nie zgina przy restarcie ani po nowym ZIP-ie.
for /f "usebackq delims=" %%D in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('MyDocuments')"`) do set "DOCS=%%D"
if not defined DOCS set "DOCS=%USERPROFILE%\Documents"
set "PLANER_DATA=%DOCS%\Planer\data"
if not exist "%PLANER_DATA%\planer.db" if exist "%LOCALAPPDATA%\Planer\data\planer.db" (
  echo Przenosze dane do %PLANER_DATA% ...
  xcopy /e /i /y /q "%LOCALAPPDATA%\Planer\data" "%PLANER_DATA%" >nul
)
if not exist "%PLANER_DATA%\planer.db" if exist "data\planer.db" (
  echo Przenosze dane do %PLANER_DATA% ...
  xcopy /e /i /y /q "data" "%PLANER_DATA%" >nul
)
echo Dane planera: %PLANER_DATA%

if not exist .venv (
  echo Pierwsze uruchomienie - instaluje biblioteki...
  py -3 -m venv .venv || python -m venv .venv
)
.venv\Scripts\python -m pip install -q -r requirements.txt
echo Sprawdzam aktualizacje...
.venv\Scripts\python aktualizuj.py
.venv\Scripts\python -m pip install -q -r requirements.txt
start "" http://localhost:5000
.venv\Scripts\python app.py
pause
