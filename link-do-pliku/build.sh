#!/bin/sh
# Buduje LinkDoPliku.exe (Windows, 64 bity).
# Wymaga: Go oraz apt-get install gcc-mingw-w64-x86-64 (windres do ikony i manifestu).
set -e
cd "$(dirname "$0")"
x86_64-w64-mingw32-windres app.rc -O coff -o rsrc_windows_amd64.syso
GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go build -trimpath -ldflags "-s -w -H windowsgui" -o LinkDoPliku.exe .
rm rsrc_windows_amd64.syso
