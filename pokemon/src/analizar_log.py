"""
Driver principal para el análisis y resumen de logs de Pokémon TCG Live.
Apartado 2 - Procesadores de Lenguaje 2026

Uso:
    python pokemon/src/analizar_log.py logs/DrCompiler_Log_1.txt
"""

import sys
import os

# Asegurar acceso a módulos raíz (error.py) y locales
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

try:
    from error import analizar
except ImportError:
    print("⚠️  No se encontró error.py en la raíz del proyecto.")
    sys.exit(1)

try:
    from pokemon.src.PokemonLexer import PokemonLexer
    from pokemon.src.PokemonParser import PokemonParser
    from pokemon.src.visitor import PokemonGameStateVisitor
    GRAMATICA_COMPILADA = True
except (ImportError, ModuleNotFoundError):
    GRAMATICA_COMPILADA = False


def main():
    if len(sys.argv) < 2:
        print("Uso: python pokemon/src/analizar_log.py <fichero_de_log.txt>")
        sys.exit(1)

    ruta_log = sys.argv[1]
    if not os.path.isfile(ruta_log):
        print(f"❌ Error: El fichero '{ruta_log}' no existe.")
        sys.exit(1)

    print(f"🔍 Analizando log: {ruta_log} ...")

    if not GRAMATICA_COMPILADA:
        print("\n⏳ Los analizadores de Pokémon aún no se han compilado con ANTLR.")
        print("   Cuando Luismi guarde 'pokemon/grammar/Pokemon.g4', ejecuta:")
        print("   ./build_grammars.sh\n")
        return

    # 1. Análisis léxico y sintáctico con detección de errores
    arbol, parser, gestor_errores = analizar(ruta_log, PokemonLexer, PokemonParser, "game")

    if gestor_errores.hay_errores():
        print(f"❌ Se encontraron errores al procesar el log:")
        print(gestor_errores.informe())
        print(f"\nTotal: {gestor_errores.num_lexicos()} errores léxicos, "
              f"{gestor_errores.num_sintacticos()} errores sintácticos.")
        sys.exit(1)

    print("✅ Análisis léxico y sintáctico completado sin errores.")

    # 2. Recorrido del AST con el Visitor (Nivel Avanzado)
    print("📊 Extrayendo estado de la partida mediante Visitor...")
    visitor = PokemonGameStateVisitor()
    arbol.accept(visitor)

    # 3. Presentación del resumen por pantalla
    visitor.state.print_summary()


if __name__ == "__main__":
    main()
