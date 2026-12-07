"""
Compilador de C−.

Uso:
    python cminus/cminusc.py programa.c [-o salida.s] [--tabla]

Si el programa tiene errores léxicos, sintácticos o semánticos se informa de todos los que se
encuentren, no se genera código y el código de salida es 1.
"""

import argparse
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.dirname(AQUI)]  # parser generado, paquete compiler y error.py

from error import analizar

try:
    from CMinusLexer import CMinusLexer
    from CMinusParser import CMinusParser
    from compiler.semantico import analizar_semantica
except ModuleNotFoundError as e:
    sys.exit(f"Falta el módulo {e.name}: instala requirements.txt y ejecuta ./build_grammars.sh")


LIMITE_RECURSION = 40_000  # el análisis es recursivo: cada nivel de anidamiento son varias llamadas


def compila() -> int:
    opciones = argparse.ArgumentParser(description="Compilador de C− a RISC-V")
    opciones.add_argument("fuente")
    opciones.add_argument("-o", "--salida", help="fichero .s (por defecto, junto al fuente)")
    opciones.add_argument("--tabla", action="store_true", help="muestra la tabla de símbolos")
    args = opciones.parse_args()

    if not os.path.isfile(args.fuente):
        print(f"No existe el fichero {args.fuente}", file=sys.stderr)
        return 2

    salida = args.salida or os.path.splitext(args.fuente)[0] + ".s"
    if os.path.exists(salida) and os.path.samefile(salida, args.fuente):
        print("La salida sobrescribiría el fichero fuente: elige otro nombre con -o",
              file=sys.stderr)
        return 2

    try:
        arbol, _, errores = analizar(args.fuente, CMinusLexer, CMinusParser, "program")
    except UnicodeDecodeError:
        print(f"Error léxico: {args.fuente} no está codificado en UTF-8")
        return 1
    if errores.hay_errores():
        # Con el árbol roto el análisis semántico daría errores falsos: se para aquí
        print(errores.informe())
        return 1

    info = analizar_semantica(arbol)
    if args.tabla:
        print(info.tabla.volcado())
    if info.errores:
        for error in info.errores:
            print(error)
        return 1

    try:
        from compiler.generador import generar  # pendiente (M2 y M3)
    except ModuleNotFoundError as e:
        if e.name != "compiler.generador":
            raise
        print("Análisis correcto. La generación de código aún no está implementada.")
        return 0

    with open(salida, "w", encoding="utf-8") as f:
        f.write(generar(arbol, info))
    print(f"Código generado en {salida}")
    return 0


def main() -> int:
    sys.setrecursionlimit(LIMITE_RECURSION)
    try:
        return compila()
    except RecursionError:
        print("Error: el programa está demasiado anidado para poder analizarlo")
        return 1


if __name__ == "__main__":
    sys.exit(main())
