#!/bin/bash
set -e

ANTLR_JAR="/usr/local/lib/antlr-4.13.2-complete.jar"

if [ ! -f "$ANTLR_JAR" ]; then
    echo "❌ Error: No se encontró ANTLR en $ANTLR_JAR"
    exit 1
fi

echo "🔨 Generando analizadores de C-minus..."
if ls cminus/grammar/*.g4 1> /dev/null 2>&1; then
    java -jar "$ANTLR_JAR" -Dlanguage=Python3 -visitor -listener -o cminus/src cminus/grammar/*.g4
    echo "✅ Analizadores de C-minus generados en cminus/src/"
else
    echo "ℹ️  No hay gramáticas todavía en cminus/grammar/"
fi

echo "🔨 Generando analizadores de Pokémon TCG Live..."
if ls pokemon/grammar/*.g4 1> /dev/null 2>&1; then
    java -jar "$ANTLR_JAR" -Dlanguage=Python3 -visitor -listener -o pokemon/src pokemon/grammar/*.g4
    echo "✅ Analizadores de Pokémon generados en pokemon/src/"
else
    echo "ℹ️  No hay gramáticas todavía en pokemon/grammar/"
fi

echo "✨ Listo."
