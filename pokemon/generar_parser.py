"""
Genera el lexer, el parser y el Visitor Python de pokemon/grammar/Pokemon.g4 en pokemon/src/.

Uso (desde cualquier carpeta):
    python pokemon/generar_parser.py

Necesita Java 11+ y el jar de ANTLR 4.13.2. El jar se busca en la variable de entorno
ANTLR_JAR y, si no está, en /usr/local/lib/antlr-4.13.2-complete.jar (la ruta de
build_grammars.sh). Java se toma de JAVA_HOME si existe; si no, del PATH.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

POKEMON = Path(__file__).resolve().parent
JAR_POR_DEFECTO = "/usr/local/lib/antlr-4.13.2-complete.jar"


def _resolver_java() -> str:
    """Devuelve la ruta al ejecutable de Java, con fallback a OpenJDK de Homebrew en macOS."""
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        return str(Path(java_home, "bin", "java"))
    java_homebrew = Path("/opt/homebrew/opt/openjdk/bin/java")
    if java_homebrew.is_file():
        return str(java_homebrew)
    java = shutil.which("java")
    if not java:
        sys.exit("No se encuentra java (hace falta Java 11 o superior).")
    return java


def main():
    jar = os.environ.get("ANTLR_JAR", JAR_POR_DEFECTO)
    if not Path(jar).is_file():
        sys.exit(f"No se encuentra el jar de ANTLR en '{jar}'. Indica su ruta con la variable ANTLR_JAR.")

    java = _resolver_java()

    # -Xexact-output-dir: sin él, ANTLR anida la salida en pokemon/src/pokemon/grammar/
    orden = [java, "-jar", jar, "-encoding", "UTF-8", "-Dlanguage=Python3", "-visitor", "-no-listener",
             "-Xexact-output-dir", "-o", str(POKEMON / "src"), str(POKEMON / "grammar" / "Pokemon.g4")]
    resultado = subprocess.run(orden)
    if resultado.returncode != 0:
        sys.exit("ANTLR ha fallado. Si el error es UnsupportedClassVersionError, la versión de Java es anterior a la 11.")
    print(f"Generado en {POKEMON / 'src'}")


if __name__ == "__main__":
    main()
