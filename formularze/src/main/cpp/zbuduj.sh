#!/bin/sh
# Wymaga clang i lld. Gotowy silnik.wasm jest już w projekcie, uruchom to tylko po zmianie silnik.cpp.
cd "$(dirname "$0")" || exit 1
clang++ --target=wasm32 -std=c++17 -O2 -Wall -Wextra -nostdlib -ffreestanding -fno-exceptions -fno-rtti \
  -Wl,--no-entry -Wl,--strip-all -o ../resources/web/silnik.wasm silnik.cpp
