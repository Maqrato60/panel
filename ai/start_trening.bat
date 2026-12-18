@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo == AI planera: trening na karcie graficznej
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv\Scripts\python.exe (
  %PY% -m venv .venv || (echo Zainstaluj Pythona 3.11-3.13 z python.org i uruchom ponownie. & pause & exit /b 1)
)
set V=.venv\Scripts\python.exe
%V% -m pip install -q -U pip
%V% -c "import torch,sys;sys.exit(0 if torch.cuda.is_available() else 1)" 2>nul || (
  echo == Instaluje PyTorch z CUDA, to chwile potrwa...
  %V% -m pip install -q torch --index-url https://download.pytorch.org/whl/cu128
  %V% -c "import torch,sys;sys.exit(0 if torch.cuda.is_available() else 1)" || %V% -m pip install -q --force-reinstall torch --index-url https://download.pytorch.org/whl/cu126
)
%V% -m pip install -q -r wymagania.txt
%V% trening.py %*
echo.
echo Wynik jest w folderze: %~dp0wynik
pause
