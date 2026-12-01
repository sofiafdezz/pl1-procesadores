#!/bin/bash
set -e

ANTLR_JAR="${ANTLR_JAR:-/usr/local/lib/antlr-4.13.2-complete.jar}"
if [ -n "$JAVA_HOME" ]; then
    JAVA_BIN="$JAVA_HOME/bin/java"
elif [ -x "/opt/homebrew/opt/openjdk/bin/java" ]; then
    JAVA_BIN="/opt/homebrew/opt/openjdk/bin/java"
else
    JAVA_BIN="java"
fi

if [ ! -f "$ANTLR_JAR" ]; then
    echo "Error: No se encontró ANTLR en $ANTLR_JAR"
    exit 1
fi

echo "Generando analizadores de C-minus..."
if [ -f "cminus/CMinus.g4" ]; then
    "$JAVA_BIN" -jar "$ANTLR_JAR" -encoding UTF-8 -Dlanguage=Python3 -visitor -listener -Xexact-output-dir -o cminus cminus/CMinus.g4
    echo "Analizadores de C-minus generados en cminus/"
fi

echo "Generando analizadores de Pokémon TCG Live..."
if [ -f "pokemon/grammar/Pokemon.g4" ]; then
    if [ -x ".venv/bin/python3" ]; then
        .venv/bin/python3 pokemon/generar_parser.py
    else
        python3 pokemon/generar_parser.py
    fi
    echo "Analizadores de Pokémon generados en pokemon/src/"
fi

echo "Listo."

