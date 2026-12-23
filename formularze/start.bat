@echo off
chcp 65001 >nul
title Formularze
cd /d "%~dp0"
setlocal
set "JAVA=java"
where java >nul 2>nul || set "JAVA="
if defined JAVA_HOME if exist "%JAVA_HOME%\bin\java.exe" set "JAVA=%JAVA_HOME%\bin\java.exe"
if not defined JAVA for /d %%D in ("%USERPROFILE%\.jdks\*") do if exist "%%D\bin\java.exe" set "JAVA=%%D\bin\java.exe"
if not defined JAVA (
  echo Brakuje Javy 17 lub nowszej. Pobierz ja ze strony https://adoptium.net i uruchom ten plik ponownie.
  pause
  exit /b 1
)
set "JAR=formularze.jar"
if not exist "%JAR%" set "JAR=target\formularze.jar"
if not exist "%JAR%" (
  echo Brakuje formularze.jar. Zbuduj program poleceniem: mvn package
  pause
  exit /b 1
)
"%JAVA%" -jar "%JAR%" %*
echo.
echo Program sie zatrzymal. Jesli powyzej widac UnsupportedClassVersionError, potrzebna jest Java 17 lub nowsza.
pause
