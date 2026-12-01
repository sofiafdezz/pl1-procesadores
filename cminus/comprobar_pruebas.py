"""
Comprobación de programas C− (básicos y extensiones A/B) usando el gestor común error.py.

Uso (desde la raíz del repositorio o desde cminus/):
    python cminus/comprobar_pruebas.py
"""

import glob
import os
import sys
from pathlib import Path

CMINUS_DIR = Path(__file__).resolve().parent
RAIZ = CMINUS_DIR.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(CMINUS_DIR))

from error import analizar
from CMinusLexer import CMinusLexer
from CMinusParser import CMinusParser


def verificar_archivo(ruta: Path) -> bool:
    """Analiza un programa C− e informa si es válido o contiene errores léxicos/sintácticos."""
    _, _, errores = analizar(str(ruta), CMinusLexer, CMinusParser, "program")
    if not errores.hay_errores():
        print(f"✅ {ruta.relative_to(RAIZ)}: VÁLIDO")
        return True
    print(f"❌ {ruta.relative_to(RAIZ)}: RECHAZADO "
          f"({errores.num_lexicos()} léxicos, {errores.num_sintacticos()} sintácticos)")
    print(errores.informe())
    return False


PRUEBAS_BASICAS_ERROR = {"prueba08.c", "prueba09.c", "prueba10.c"}


def main() -> int:
    todas_basicas = sorted(Path(p) for p in glob.glob(str(CMINUS_DIR / "pruebas" / "prueba*.c")))
    basicas_validas = [p for p in todas_basicas if p.name not in PRUEBAS_BASICAS_ERROR]
    basicas_errores = [p for p in todas_basicas if p.name in PRUEBAS_BASICAS_ERROR]
    ext_validas = sorted(
        Path(p) for p in glob.glob(str(CMINUS_DIR / "pruebas_ext" / "*.c"))
        if "_error" not in os.path.basename(p)
    )
    ext_errores = sorted(Path(p) for p in glob.glob(str(CMINUS_DIR / "pruebas_ext" / "*_error*.c")))

    print(f"--- ANALIZANDO {len(basicas_validas)} PRUEBAS BÁSICAS (VÁLIDAS) ---")
    ok_basicas = sum(verificar_archivo(p) for p in basicas_validas)

    print(f"\n--- ANALIZANDO {len(basicas_errores)} PRUEBAS BÁSICAS (ERRORES ESPERADOS) ---")
    err_basicas = sum(not verificar_archivo(p) for p in basicas_errores)

    print(f"\n--- ANALIZANDO {len(ext_validas)} PRUEBAS DE EXTENSIÓN (VÁLIDAS) ---")
    ok_ext = sum(verificar_archivo(p) for p in ext_validas)

    print(f"\n--- ANALIZANDO {len(ext_errores)} PRUEBAS DE EXTENSIÓN (ERRORES ESPERADOS) ---")
    err_ext = sum(not verificar_archivo(p) for p in ext_errores)

    print(
        f"\nResumen C−: básicas válidas {ok_basicas}/{len(basicas_validas)}, "
        f"básicas error {err_basicas}/{len(basicas_errores)}, "
        f"ext. válidas {ok_ext}/{len(ext_validas)}, "
        f"ext. error {err_ext}/{len(ext_errores)}"
    )
    todo_ok = (
        ok_basicas == len(basicas_validas)
        and err_basicas == len(basicas_errores)
        and ok_ext == len(ext_validas)
        and err_ext == len(ext_errores)
    )
    return 0 if todo_ok else 1


if __name__ == "__main__":
    sys.exit(main())
