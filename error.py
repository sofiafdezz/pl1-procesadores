"""
Gestión de errores común a las dos gramáticas de la práctica (C− y logs de Pokémon).

Sustituye al ConsoleErrorListener por defecto de ANTLR para:
  - distinguir errores léxicos (los lanza el lexer) de sintácticos (los lanza el parser),
  - indicar fichero, línea y columna (empezando en 1),
  - mostrar la línea del fuente con una marca (^) en la posición del error,
  - acumular los errores para poder contarlos y decidir si la entrada se acepta.
"""

from antlr4 import InputStream, CommonTokenStream, Lexer
from antlr4.error.ErrorListener import ErrorListener


class ErrorSintactico:
    """Un error detectado durante el análisis."""
    def __init__(self, tipo, linea, columna, mensaje):
        self.tipo = tipo          # "léxico" o "sintáctico"
        self.linea = linea        # empieza en 1
        self.columna = columna    # empieza en 1
        self.mensaje = mensaje    # mensaje original de ANTLR


class GestorErrores(ErrorListener):
    """ErrorListener propio: se registra a la vez en el lexer y en el parser."""

    def __init__(self, nombre_fichero: str, texto_fuente: str):
        super().__init__()
        self.nombre = nombre_fichero
        self.lineas = texto_fuente.splitlines()
        self.errores: list[ErrorSintactico] = []

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        # El mismo método recibe los errores de ambas fases: se distinguen por quién los lanza
        tipo = "léxico" if isinstance(recognizer, Lexer) else "sintáctico"
        self.errores.append(ErrorSintactico(tipo, line, column + 1, msg))

    # ---- consulta ----
    def hay_errores(self) -> bool:
        return len(self.errores) > 0

    def num_lexicos(self) -> int:
        return sum(1 for e in self.errores if e.tipo == "léxico")

    def num_sintacticos(self) -> int:
        return sum(1 for e in self.errores if e.tipo == "sintáctico")

    # ---- presentación ----
    def informe(self) -> str:
        partes = []
        for err in self.errores:
            partes.append(f"{self.nombre}:{err.linea}:{err.columna}: "
                          f"error {err.tipo}: {err.mensaje}")
            if 1 <= err.linea <= len(self.lineas):
                fuente = self.lineas[err.linea - 1].replace("\t", " ")
                partes.append("    " + fuente)
                partes.append("    " + " " * (err.columna - 1) + "^")
        return "\n".join(partes)


def analizar(ruta, ClaseLexer, ClaseParser, regla_inicial):
    """
    Analiza un fichero con el lexer/parser indicados usando el GestorErrores.
    Devuelve (arbol, parser, gestor).

    Ejemplo:
        arbol, parser, errores = analizar("prueba01.c", CMinusLexer, CMinusParser, "program")
    """
    # utf-8: los logs de Pokémon tienen 'é', '’' y '•'
    # -sig: descarta el BOM que añaden algunos editores de Windows (si no, el lexer
    #       lo vería como un carácter no reconocido al principio del fichero)
    with open(ruta, encoding="utf-8-sig") as f:
        texto = f.read()
    entrada = InputStream(texto)
    gestor = GestorErrores(ruta, texto)

    lexer = ClaseLexer(entrada)
    lexer.removeErrorListeners()          # quita el ConsoleErrorListener por defecto
    lexer.addErrorListener(gestor)

    parser = ClaseParser(CommonTokenStream(lexer))
    parser.removeErrorListeners()
    parser.addErrorListener(gestor)

    arbol = getattr(parser, regla_inicial)()
    return arbol, parser, gestor