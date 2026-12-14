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

rem Dane trzymamy w stalym miejscu: %LOCALAPPDATA%\Planer\data
rem (nie zgina przy restarcie ani po pobraniu nowej wersji ZIP-a).
set "PLANER_DATA=%LOCALAPPDATA%\Planer\data"
if not exist "%PLANER_DATA%\planer.db" if exist "data\planer.db" (
  echo Przenosze dotychczasowe dane do %PLANER_DATA% ...
  xcopy /e /i /y /q "data" "%PLANER_DATA%" >nul
)

if not exist .venv (
  echo Pierwsze uruchomienie - instaluje biblioteki...
  py -3 -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install -q -r requirements.txt
)
start "" http://localhost:5000
.venv\Scripts\python app.py
pause
