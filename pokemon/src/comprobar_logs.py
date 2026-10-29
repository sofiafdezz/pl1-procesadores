"""
Comprobación de logs de Pokémon TCG Live (Apartado 2, nivel básico).

Uso (desde la raíz del repositorio):
    python pokemon/src/comprobar_logs.py                 analiza todos los logs/ y regenera el índice
    python pokemon/src/comprobar_logs.py <log> [-tree]   analiza un log y comprueba sus nombres
    python pokemon/src/comprobar_logs.py --bench [N]     tiempo de análisis de cada log (N repeticiones)

Un log se acepta si no tiene errores léxicos ni sintácticos y todos sus nombres
de cartas y ataques están en el índice de nombres reservados.
"""

import sys
import os
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from antlr4.tree.Tree import TerminalNode

from error import analizar
from pokemon.src.PokemonLexer import PokemonLexer
from pokemon.src.PokemonParser import PokemonParser
from pokemon.src.nombres import NameCollector, NameIndex

LOGS = RAIZ / "logs"
EXTRA = RAIZ / "pokemon" / "diccionario" / "extra.txt"
INDICE = RAIZ / "pokemon" / "diccionario" / "nombres_reservados.txt"


def main(args):
    sys.stdout.reconfigure(encoding="utf-8")
    if not args or args[0] == "--batch":
        lote()
        return 0
    if args[0] == "--bench":
        bench(int(args[1]) if len(args) > 1 else 10)
        return 0
    arbol = "-tree" in args
    fichero = Path(next(a for a in args if a != "-tree"))
    return 0 if comprobar(fichero, arbol) else 1


# ----------------------------------------------------------------------
#  Un log
# ----------------------------------------------------------------------

def comprobar(fichero: Path, mostrar_arbol: bool) -> bool:
    arbol, parser, errores = analizar(str(fichero), PokemonLexer, PokemonParser, "game")
    if errores.hay_errores():
        print(errores.informe())
    if mostrar_arbol:
        imprimir_arbol(arbol, parser, 0)

    # El propio fichero se excluye del índice: si no, todos sus nombres serían "conocidos".
    indice = construir_indice(excluir=fichero)
    nombres = NameCollector()
    nombres.visit(arbol)
    desconocidos = [a for a in nombres.apariciones if not indice.contiene(a.categoria, a.nombre)]
    for a in desconocidos:
        print(f"{fichero}:{a.linea}:{a.columna}: error léxico: nombre no reservado ({a.categoria}) '{a.nombre}'")

    ok = not errores.hay_errores() and not desconocidos
    print(f"{'✔ aceptado' if ok else '✘ rechazado'}  {fichero}  ({errores.num_lexicos()} léxicos, "
          f"{errores.num_sintacticos()} sintácticos, {len(desconocidos)} nombres no reservados; "
          f"índice con {indice.total()} nombres)")
    return ok


# ----------------------------------------------------------------------
#  Lote: todos los logs del corpus
# ----------------------------------------------------------------------

def lote():
    indice = NameIndex()
    procedencia: dict[tuple[str, str], set[str]] = {}   # nombre -> logs en los que aparece
    fallidos = 0
    logs = logs_del_corpus()

    for log in logs:
        arbol, _, errores = analizar(str(log), PokemonLexer, PokemonParser, "game")
        if errores.hay_errores():
            fallidos += 1
            print(f"✘ rechazado  {log.name}  ({errores.num_lexicos()} léxicos, {errores.num_sintacticos()} sintácticos)")
            print(errores.informe())
            continue
        nombres = NameCollector()
        nombres.visit(arbol)
        for a in nombres.apariciones:
            indice.anadir(a.categoria, a.nombre)
            procedencia.setdefault((a.categoria, a.nombre), set()).add(log.name)
        print(f"✔ aceptado   {log.name}")

    # Nombres que solo aparecen en un log: si ese log no estuviera, serían rechazados.
    exclusivos: dict[str, list[str]] = {}
    for (cat, nombre), origen in procedencia.items():
        if len(origen) == 1:
            exclusivos.setdefault(next(iter(origen)), []).append(f"{cat} {nombre}")
    print("\nNombres que solo aparecen en un log (cobertura del índice):")
    for log in sorted(exclusivos):
        print(f"  {log}: {len(exclusivos[log])} -> [{', '.join(exclusivos[log])}]")

    if EXTRA.exists():
        indice.cargar(EXTRA)
    indice.guardar(INDICE)
    print(f"\nResumen: {len(logs) - fallidos} aceptados, {fallidos} rechazados de {len(logs)}. "
          f"Índice: {indice.total()} nombres en {INDICE.relative_to(RAIZ)}")


# ----------------------------------------------------------------------
#  Bench: solo análisis léxico + sintáctico, sin arranque del intérprete
# ----------------------------------------------------------------------

def bench(repeticiones: int):
    print(f"Python: {repeticiones} repeticiones por log (ms)")
    for log in logs_del_corpus():
        tiempos = []
        for _ in range(repeticiones):
            t0 = time.perf_counter()
            analizar(str(log), PokemonLexer, PokemonParser, "game")
            tiempos.append((time.perf_counter() - t0) * 1000)
        resto = tiempos[1:] or tiempos
        print(f"  {log.name}: primera {tiempos[0]:.1f}  media resto {sum(resto) / len(resto):.1f}  "
              f"min {min(tiempos):.1f}")


# ----------------------------------------------------------------------
#  Utilidades
# ----------------------------------------------------------------------

def construir_indice(excluir: Path) -> NameIndex:
    indice = NameIndex()
    for log in logs_del_corpus():
        if log.resolve() == excluir.resolve():
            continue
        arbol, _, errores = analizar(str(log), PokemonLexer, PokemonParser, "game")
        if errores.hay_errores():   # un log mal analizado podría meter nombres basura
            continue
        nombres = NameCollector()
        nombres.visit(arbol)
        for a in nombres.apariciones:
            indice.anadir(a.categoria, a.nombre)
    if EXTRA.exists():
        indice.cargar(EXTRA)
    return indice


def logs_del_corpus() -> list[Path]:
    return sorted(LOGS.glob("*.txt")) if LOGS.is_dir() else []


def imprimir_arbol(nodo, parser, nivel):
    """Árbol sangrado: una regla por línea (con su etiqueta #) y los tokens entre comillas."""
    sangria = "  " * nivel
    if isinstance(nodo, TerminalNode):
        t = nodo.getText()
        if not t.startswith(("\n", "\r")) and t != "<EOF>":
            print(f"{sangria}'{t}'")
        return
    regla = parser.ruleNames[nodo.getRuleIndex()]
    etiqueta = type(nodo).__name__.replace("Context", "")
    print(sangria + regla + ("" if etiqueta.lower() == regla.lower() else f" #{etiqueta}"))
    for i in range(nodo.getChildCount()):
        imprimir_arbol(nodo.getChild(i), parser, nivel + 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
