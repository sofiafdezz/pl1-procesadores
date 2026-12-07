"""
Comprueba el front-end completo (léxico, sintáctico y semántico) contra lo esperado.

Uso:
    python cminus/comprobar_semantica.py

Para cada programa se indica si debe aceptarse o, si no, en qué líneas deben aparecer los
errores semánticos. Los casos propios lo declaran en su primer comentario:
/* ERRORES: 4 7 */  o  /* ERRORES: ninguno */
"""

import glob
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.dirname(AQUI)]

from error import analizar
from CMinusLexer import CMinusLexer
from CMinusParser import CMinusParser
from compiler.semantico import analizar_semantica

SINTACTICO = "sintáctico"  # debe rechazarse antes de llegar a la semántica


def esperados() -> dict:
    casos = {}
    for n in range(1, 8):
        casos[f"pruebas/prueba{n:02}.c"] = []
    for n in range(8, 11):
        casos[f"pruebas/prueba{n:02}.c"] = SINTACTICO

    semanticas = {1: [], 2: [6, 7], 3: [6], 4: [11], 5: [14], 6: [9], 7: [5], 8: [7], 9: [5],
                  10: [18, 24, 25]}
    for n, lineas in semanticas.items():
        casos[f"pruebas_semanticas/semantica{n:02}.c"] = lineas

    for n in range(1, 6):
        casos[f"pruebas_ampliaciones/ampliacion{n:02}.c"] = []

    for ruta in glob.glob(os.path.join(AQUI, "pruebas_ext", "*.c")):
        nombre = os.path.relpath(ruta, AQUI)
        casos[nombre] = SINTACTICO if "_error" in nombre else []

    for ruta in glob.glob(os.path.join(AQUI, "pruebas_sem_propias", "*.c")):
        with open(ruta, encoding="utf-8") as f:
            marca = re.match(r"/\* ERRORES: (ninguno|[\d ]+?) \*/", f.readline())
        if not marca:
            sys.exit(f"{ruta}: falta el comentario /* ERRORES: ... */ en la primera línea")
        texto = marca.group(1)
        casos[os.path.relpath(ruta, AQUI)] = [] if texto == "ninguno" else \
            [int(x) for x in texto.split()]
    return casos


def main() -> int:
    sys.setrecursionlimit(40_000)
    fallos = 0
    casos = esperados()
    for nombre in sorted(casos):
        esperado = casos[nombre]
        arbol, _, errores = analizar(os.path.join(AQUI, nombre), CMinusLexer, CMinusParser,
                                     "program")
        mensajes = []
        if errores.hay_errores():
            obtenido = SINTACTICO
        else:
            info = analizar_semantica(arbol)
            obtenido = [e.linea for e in info.errores]
            mensajes = info.errores

        correcto = obtenido == esperado
        fallos += not correcto
        resultado = "aceptado" if obtenido == [] else "rechazado"
        print(f"{'OK   ' if correcto else 'FALLO'} {resultado:<9} {nombre}")
        for mensaje in mensajes:
            print(f"          {mensaje}")
        if not correcto:
            print(f"          esperado: {esperado}  obtenido: {obtenido}")

    print(f"\n{len(casos) - fallos} de {len(casos)} correctos")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
