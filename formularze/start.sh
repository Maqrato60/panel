#!/bin/sh
cd "$(dirname "$0")" || exit 1
JAR=formularze.jar
[ -f "$JAR" ] || JAR=target/formularze.jar
[ -f "$JAR" ] || { echo "Brakuje formularze.jar. Zbuduj program poleceniem: mvn package"; exit 1; }
exec java -jar "$JAR" "$@"
