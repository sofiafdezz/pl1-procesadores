"""
Comprueba que el compilador nunca termina con una traza de Python ni daña ficheros.

Uso:
    python cminus/comprobar_robustez.py
"""

import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
PROGRAMA = "void main(void) { int x; x = %s; output(x); }\n"


def main() -> int:
    # nombre -> (contenido, fichero, código de salida esperado)
    casos = {
        "100 paréntesis": (PROGRAMA % ("(" * 100 + "1" + ")" * 100), "p.c", 0),
        "suma de 2000 términos": (PROGRAMA % "+".join(["1"] * 2000), "s.c", 0),
        "demasiado anidado": (PROGRAMA % ("(" * 20000 + "1" + ")" * 20000), "d.c", 1),
        "fichero en Latin-1": ("/* año */\nvoid main(void) { }\n".encode("latin-1"), "l.c", 1),
        "literal de 5000 cifras": (PROGRAMA % ("9" * 5000), "n.c", 1),
        "array de 5000 cifras": ("int v[%s];\nvoid main(void) { }\n" % ("9" * 5000), "a.c", 1),
        "salida igual a la entrada": ("void main(void) { }\n", "e.s", 2),
    }
    fallos = 0
    with tempfile.TemporaryDirectory() as carpeta:
        for nombre, (contenido, fichero, esperado) in casos.items():
            ruta = os.path.join(carpeta, fichero)
            datos = contenido if isinstance(contenido, bytes) else contenido.encode()
            with open(ruta, "wb") as f:
                f.write(datos)
            r = subprocess.run([sys.executable, os.path.join(AQUI, "cminusc.py"), ruta],
                               capture_output=True, text=True, timeout=300)
            with open(ruta, "rb") as f:
                intacto = f.read() == datos
            correcto = r.returncode == esperado and "Traceback" not in r.stderr and intacto
            fallos += not correcto
            print(f"{'OK   ' if correcto else 'FALLO'} {nombre} (salida {r.returncode})")
    print(f"\n{len(casos) - fallos} de {len(casos)} correctos")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
