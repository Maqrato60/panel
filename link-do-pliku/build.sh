#!/bin/sh
# Wymaga: apt-get install gcc-mingw-w64-x86-64
set -e
cd "$(dirname "$0")"
x86_64-w64-mingw32-windres app.rc -O coff -o app.res
x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -Wno-unused-parameter -municode -mwindows -static -s main.c app.res -o LinkDoPliku.exe -lwininet -lshell32 -lgdi32
rm app.res
