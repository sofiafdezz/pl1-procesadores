"""
Driver principal para el análisis, resumen de estado y traducción narrativa (crónica)
de logs de Pokémon TCG Live.
Apartado 2 - Procesadores de Lenguaje 2026

Uso:
    python pokemon/src/analizar_log.py logs/DrCompiler_Log_1.txt [--seed 42] [--solo-cronica]
"""

import argparse
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

try:
    from error import analizar
except ImportError:
    print("No se encontró error.py en la raíz del proyecto.")
    sys.exit(1)

try:
    from pokemon.src.PokemonLexer import PokemonLexer
    from pokemon.src.PokemonParser import PokemonParser
    from pokemon.src.visitor import PokemonGameStateVisitor
    from pokemon.src.cronica import CronicaVisitor
    GRAMATICA_COMPILADA = True
except (ImportError, ModuleNotFoundError):
    GRAMATICA_COMPILADA = False


def main():
    parser_cli = argparse.ArgumentParser(
        description="Analizador y traductor a crónica de logs de Pokémon TCG Live"
    )
    parser_cli.add_argument("log", help="Ruta al fichero de log (.txt)")
    parser_cli.add_argument(
        "--seed", type=int, default=42,
        help="Semilla entera para la variación léxica de la crónica (por defecto: 42)"
    )
    parser_cli.add_argument(
        "--solo-cronica", action="store_true",
        help="Muestra únicamente el texto narrativo generado"
    )
    args = parser_cli.parse_args()

    if not os.path.isfile(args.log):
        print(f"Error: El fichero '{args.log}' no existe.")
        sys.exit(1)

    if not GRAMATICA_COMPILADA:
        print("Los analizadores de Pokémon aún no se han compilado con ANTLR.")
        sys.exit(1)

    # 1. Análisis léxico y sintáctico
    arbol, _, gestor_errores = analizar(args.log, PokemonLexer, PokemonParser, "game")
    if gestor_errores.hay_errores():
        print("Se encontraron errores al procesar el log:")
        print(gestor_errores.informe())
        sys.exit(1)

    # 2. Traducción dirigida por la sintaxis a crónica (PL2 - Apartado 2)
    cronica_visitor = CronicaVisitor(seed=args.seed)
    texto_cronica = arbol.accept(cronica_visitor)

    if not args.solo_cronica:
        estado_visitor = PokemonGameStateVisitor()
        arbol.accept(estado_visitor)
        estado_visitor.state.print_summary()

    print("=" * 65)
    print(f"          CRÓNICA DE LA PARTIDA (Semilla: {args.seed})")
    print("=" * 65 + "\n")
    print(texto_cronica)
    print("\n" + "=" * 65)


if __name__ == "__main__":
    main()