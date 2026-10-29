import os
import glob
from antlr4 import *
from antlr4.error.ErrorListener import ErrorListener
from CMinusLexer import CMinusLexer
from CMinusParser import CMinusParser

class CustomErrorListener(ErrorListener):
    def __init__(self):
        super().__init__()
        self.errores = []

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        self.errores.append(f"Línea {line}:{column} -> {msg}")

def verificar_archivo(ruta):
    nombre_archivo = os.path.basename(ruta)
    entrada = FileStream(ruta, encoding='utf-8')
    
    # 1. Análisis Léxico
    lexer = CMinusLexer(entrada)
    escuchador_lexer = CustomErrorListener()
    lexer.removeErrorListeners()
    lexer.addErrorListener(escuchador_lexer)
    
    # 2. Flujo de tokens y Análisis Sintáctico
    stream = CommonTokenStream(lexer)
    parser = CMinusParser(stream)
    escuchador_parser = CustomErrorListener()
    parser.removeErrorListeners()
    parser.addErrorListener(escuchador_parser)
    
    # Invocar regla inicial
    parser.program()
    
    errores_totales = escuchador_lexer.errores + escuchador_parser.errores
    if not errores_totales:
        print(f"✅ {nombre_archivo}: VÁLIDO")
    else:
        print(f"❌ {nombre_archivo}: RECHAZADO")
        for err in errores_totales:
            print(f"    └── {err}")

if __name__ == '__main__':
    archivos = sorted(glob.glob("pruebas/prueba*.c"))
    if not archivos:
        archivos = sorted(glob.glob("prueba*.c"))
        
    print(f"--- ANALIZANDO {len(archivos)} PROGRAMAS DE PRUEBA ---")
    for arc in archivos:
        verificar_archivo(arc)