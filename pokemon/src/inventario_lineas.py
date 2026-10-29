"""
Inventario de líneas no reconocidas en los logs.

Prueba cada línea por separado contra la regla que le corresponde (acción,
sub-línea "- ..."/"• ..." o fin de partida) y agrupa las que fallan por su forma:
las secuencias de nombres se ven como N, los números como # y las palabras clave
tal cual. Así aparecen de una vez todos los patrones que le faltan a la gramática,
en lugar de uno por fichero (ANTLR se recupera y deja de informar tras el primer error).

Uso (desde la raíz del repositorio):
    python pokemon/src/inventario_lineas.py [carpeta_de_logs]      (por defecto logs/)
"""

import re
import sys
from collections import OrderedDict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from antlr4 import CommonTokenStream, InputStream, Token
from antlr4.error.ErrorListener import ErrorListener

from pokemon.src.PokemonLexer import PokemonLexer
from pokemon.src.PokemonParser import PokemonParser


class Contador(ErrorListener):
    def __init__(self):
        self.n = 0

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        self.n += 1


def forma(linea: str) -> str:
    lexer = PokemonLexer(InputStream(linea))
    lexer.removeErrorListeners()
    partes = []
    for t in lexer.getAllTokens():
        nombre = PokemonLexer.symbolicNames[t.type]
        if nombre in ("WORD", "THE", "OF", "AT", "FLIP"):
            if not partes or partes[-1] != "N":
                partes.append("N")
        elif nombre == "POSS":
            partes.append("'s")
        elif nombre == "NUMBER":
            partes.append("#")
        elif nombre != "NL":
            partes.append(t.text)
    return " ".join(partes)


def acepta(linea: str, regla: str) -> bool:
    contador = Contador()
    lexer = PokemonLexer(InputStream(linea))
    lexer.removeErrorListeners()
    lexer.addErrorListener(contador)
    parser = PokemonParser(CommonTokenStream(lexer))
    parser.removeErrorListeners()
    parser.addErrorListener(contador)
    getattr(parser, regla)()
    return contador.n == 0 and parser.getCurrentToken().type == Token.EOF


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "logs"
    fallos: OrderedDict[str, list[str]] = OrderedDict()
    total = 0
    for fichero in sorted(carpeta.glob("*.txt")):
        for n, linea in enumerate(fichero.read_text(encoding="utf-8-sig").splitlines(), 1):
            linea = linea.strip()
            if not linea or linea == "Setup" or re.fullmatch(r".+['’]s Turn", linea):
                continue
            total += 1
            reglas = ["subLine"] if linea[0] in "-•" else ["turnAction", "gameEnd"]
            if not any(acepta(linea, r) for r in reglas):
                fallos.setdefault(forma(linea), []).append(f"{fichero.name}:{n}  {linea}")

    print(f"{total} líneas analizadas, {sum(map(len, fallos.values()))} no reconocidas, "
          f"{len(fallos)} formas distintas\n")
    for patron, ejemplos in sorted(fallos.items(), key=lambda kv: -len(kv[1])):
        print(f"[{len(ejemplos):3}] {patron}")
        for ejemplo in ejemplos[:2]:
            print(f"        {ejemplo}")


if __name__ == "__main__":
    main()
