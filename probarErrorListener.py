"""
Ejecuta unas pruebas con cualquiera de las gramáticas del proyecto.

"""
import sys, glob, importlib, os
from error import analizar
 
 
def main():
    args = [a for a in sys.argv[1:] if a != "-v"]
    detalle = "-v" in sys.argv
    if len(args) < 3:
        print(__doc__)
        sys.exit(1)
 
    ruta_g4, regla, patrones = args[0], args[1], args[2:]
    carpeta = os.path.dirname(os.path.abspath(ruta_g4))
    nombre = os.path.splitext(os.path.basename(ruta_g4))[0]
 
    sys.path.insert(0, carpeta)
    ClaseLexer = getattr(importlib.import_module(nombre + "Lexer"), nombre + "Lexer")
    ClaseParser = getattr(importlib.import_module(nombre + "Parser"), nombre + "Parser")
 
    ficheros = sorted(f for p in patrones for f in glob.glob(p))
    if not ficheros:
        print("No se encontró ningún fichero con:", patrones)
        sys.exit(1)
 
    aceptados = 0
    for f in ficheros:
        arbol, parser, errores = analizar(f, ClaseLexer, ClaseParser, regla)
        if errores.hay_errores():
            print(f"✘ rechazado  {f}  ({errores.num_lexicos()} léxicos, "
                  f"{errores.num_sintacticos()} sintácticos)")
            print(errores.informe())
        else:
            aceptados += 1
            print(f"✔ aceptado   {f}")
            if detalle:
                print(arbol.toStringTree(recog=parser))
        print()
 
    print(f"Resumen: {aceptados} aceptados, {len(ficheros) - aceptados} rechazados "
          f"de {len(ficheros)}")
 
 
if __name__ == "__main__":
    main()
 