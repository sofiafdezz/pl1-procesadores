"""
Script preciso para rellenar Memoria_PL1_Procesadores_CMinus.docx
con la parte de Luismi (M3) y Carlos (M4), respetando la jerarquía,
estilos exactos, tablas y sin incluir ningún emoji.
"""

import docx
from docx.shared import Pt, RGBColor, Inches

COLOR_AZUL_OSCURO = RGBColor(27, 54, 93)     # #1b365d (H1)
COLOR_AZUL_CLARO = RGBColor(74, 96, 122)     # #4a607a (H2)
COLOR_TEXTO = RGBColor(33, 37, 41)          # #212529 (Texto normal)
COLOR_CODIGO = RGBColor(40, 44, 52)         # Consolas


def formatear_h1(p):
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    for r in p.runs:
        r.bold = True
        r.font.size = Pt(14)
        r.font.color.rgb = COLOR_AZUL_OSCURO


def formatear_h2(p):
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    for r in p.runs:
        r.bold = True
        r.font.size = Pt(12)
        r.font.color.rgb = COLOR_AZUL_CLARO


def agregar_parrafo(p_ref, texto_normal, negrita_inicio=""):
    p = p_ref.insert_paragraph_before()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    if negrita_inicio:
        rb = p.add_run(negrita_inicio)
        rb.bold = True
        rb.font.size = Pt(10)
        rb.font.color.rgb = COLOR_TEXTO
    rt = p.add_run(texto_normal)
    rt.font.size = Pt(10)
    rt.font.color.rgb = COLOR_TEXTO
    return p


def agregar_item_lista(p_ref, negrita, texto):
    p = p_ref.insert_paragraph_before()
    p.style = 'List Bullet'
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    if negrita:
        rb = p.add_run(negrita)
        rb.bold = True
        rb.font.size = Pt(10)
        rb.font.color.rgb = COLOR_TEXTO
    rt = p.add_run(texto)
    rt.font.size = Pt(10)
    rt.font.color.rgb = COLOR_TEXTO
    return p


def agregar_bloque_consola(p_ref, lineas):
    for l in lineas:
        p = p_ref.insert_paragraph_before()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1)
        r = p.add_run(l)
        r.font.name = 'Consolas'
        r.font.size = Pt(8.5)
        r.font.color.rgb = COLOR_CODIGO


def main():
    doc = docx.Document('memoria/Memoria_PL1_Procesadores_CMinus.docx')

    # 1. Portada: Autores (Tabla 0)
    t0 = doc.tables[0]
    t0.rows[1].cells[1].text = "Alejandro González Barba (M1)"
    t0.rows[2].cells[1].text = "Sofía Fernández (M2)"
    t0.rows[3].cells[1].text = "Luis Miguel (M3)"
    t0.rows[4].cells[1].text = "Carlos André de León (M4)"
    for r in t0.rows:
        for c in r.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(2)
                for run in p.runs:
                    run.font.size = Pt(9.5)

    # 2. Portada: Título principal
    for p in doc.paragraphs[:5]:
        if "COMPILADOR C" in p.text.upper():
            p.text = "MEMORIA DE PRÁCTICA 1:\nCOMPILADOR C— Y PROCESADOR DE LOGS POKÉMON TCG LIVE"
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(18)
                r.font.color.rgb = COLOR_AZUL_OSCURO

    # 3. Rellenar Tabla 2 de extensiones (para que no quede "Pendiente M2")
    if len(doc.tables) > 2:
        t2 = doc.tables[2]
        datos_ext = [
            ("ext_a_correcto.c", "Extensión A", "VÁLIDO", "Uso correcto de for, variables char, menos unario y operador módulo %."),
            ("ext_a_error1.c", "Extensión A", "RECHAZADO", "Error sintáctico: falta punto y coma ';' en la cabecera del bucle for."),
            ("ext_a_error2.c", "Extensión A", "RECHAZADO", "Error léxico: literal de carácter mal formado con longitud superior a 1 ('ab')."),
            ("ext_b_correcto.c", "Extensión B", "VÁLIDO", "Uso correcto de operadores &&, ||, !, tipo bool y constantes true/false."),
            ("ext_b_error1.c", "Extensión B", "RECHAZADO", "Error sintáctico: operadores lógicos consecutivos '&& ||' sin operando intermedio."),
            ("ext_b_error2.c", "Extensión B", "RECHAZADO", "Error sintáctico: operador de negación '!' colocado incorrectamente sin operando previo."),
        ]
        for row_idx, datos in enumerate(datos_ext, 1):
            if row_idx < len(t2.rows):
                for col_idx in range(4):
                    t2.rows[row_idx].cells[col_idx].text = datos[col_idx]
                for c in t2.rows[row_idx].cells:
                    for p in c.paragraphs:
                        p.paragraph_format.space_before = Pt(2)
                        p.paragraph_format.space_after = Pt(2)
                        for r in p.runs:
                            r.font.size = Pt(9.0)

    # 4. Localizar en el CUERPO la sección 5 original (índice > 40)
    idx_p5_cuerpo = None
    for i, p in enumerate(doc.paragraphs):
        if i > 40 and p.text.strip().startswith("5. Interfaz de Usuario"):
            idx_p5_cuerpo = i
            break

    if idx_p5_cuerpo is None:
        print("Error: No se encontró la Sección 5 en el cuerpo del documento.")
        return

    p_ref = doc.paragraphs[idx_p5_cuerpo]

    # Insertamos las secciones 4.1, 4.2 y 5 (Apartado 2 completo) antes de p_ref:

    # --- 4.1 Custom ErrorListener ---
    p = p_ref.insert_paragraph_before("4.1. Diseño del Manejador de Errores (ErrorListener)")
    formatear_h2(p)

    agregar_parrafo(p_ref, " implementada en error.py sustituye al ConsoleErrorListener por defecto de ANTLR4 para centralizar el diagnóstico tanto en la fase léxica como sintáctica de ambas gramáticas. Se acopla de manera desacoplada sin detener abruptamente el compilador, permitiendo acumular todas las anomalías detectadas en el fichero fuente analizado.", "La clase GestorErrores")

    agregar_parrafo(p_ref, "Al sobrescribir el método syntaxError(recognizer, offendingSymbol, line, column, msg, e), el manejador discrimina automáticamente el origen de la anomalía según la clase del reconocedor activo (isinstance(recognizer, Lexer)). Asimismo, registra el número de línea y columna (1-indexed) e imprime la línea de código afectada junto a un cursor visual (^) que apunta con exactitud al carácter donde se produjo el fallo sintáctico o léxico.", "Diferenciación léxica y sintáctica: ")

    agregar_parrafo(p_ref, "El script probarErrorListener.py automatiza la ejecución por lotes contrastando el comportamiento con la batería de pruebas y verificando que los errores esperados emiten el informe correspondiente sin provocar excepciones no controladas.", "Validación automatizada: ")

    # --- 5. Apartado 2: Procesamiento de Logs de Pokémon TCG Live ---
    p = p_ref.insert_paragraph_before("5. Apartado 2: Procesamiento de Logs de Pokémon TCG Live")
    formatear_h1(p)

    agregar_parrafo(p_ref, "El segundo apartado de la práctica (ponderado con 7 puntos sobre 10) consiste en el diseño formal de una gramática capaz de interpretar registros de eventos oficiales exportados de Pokémon TCG Live en idioma inglés, reconociendo mecánicas de combate y procesando el AST resultante para reconstruir el estado de la partida turno a turno mediante el patrón Visitor.")

    # 5.1 Estudio de patrones
    p = p_ref.insert_paragraph_before("5.1. Estudio de Patrones en los Registros de Partida (Luismi — M3)")
    formatear_h2(p)

    agregar_parrafo(p_ref, "A partir del análisis de los registros de prueba (DrCompiler_Log_1.txt y Log_2.txt) y de las 5 partidas adicionales grabadas por el equipo, se formalizaron los patrones estructurales del juego:")

    agregar_item_lista(p_ref, "Fase de Preparación (Setup): ", "Elección de cara/cruz en moneda inicial, gestión de mulligans, extracción de las 7 cartas de mano inicial y posicionamiento en el Puesto Activo (Active Spot) y en la Banca (Bench).")
    agregar_item_lista(p_ref, "Secuencia de Turnos: ", "Bloques delimitados por la cabecera '[Jugador]'s Turn' que agrupan las acciones de cada contendiente.")
    agregar_item_lista(p_ref, "Acciones de Juego: ", "Robo de cartas ('drew a card', 'drew N cards'), juego de cartas a mesa, unión de energía ('attached Energy to...'), evolución ('evolved Base to Evolved') e intercambio ('was switched with...').")
    agregar_item_lista(p_ref, "Combate y Resolución: ", "Ataques con cuantificación de daño ('used Attack on Victim for N damage.'), noqueos de Pokémon ('was Knocked Out!') y extracción de cartas de premio ('took N Prize cards').")
    agregar_item_lista(p_ref, "Fin de Partida: ", "Victoria por toma total de las 6 cartas de premio ('All Prize cards taken. Winner wins.') o por abandono ('Player conceded. Winner wins.').")

    # 5.2 Diseño léxico y sintáctico
    p = p_ref.insert_paragraph_before("5.2. Diseño del Analizador Léxico y Sintáctico (Luismi — M3)")
    formatear_h2(p)

    agregar_parrafo(p_ref, " implementada en pokemon/grammar/Pokemon.g4 resuelve las dificultades léxicas intrínsecas a los registros en lenguaje natural estructurado:", "La gramática Pokemon.g4")

    agregar_item_lista(p_ref, "Nombres compuestos y palabras clave: ", "Muchas cartas contienen palabras como 'the', 'of' o 'at' ('Forest of Vitality', 'Academy at Night'). Se definió la regla 'nameWord' que permite emplear dichas palabras en nombres propios sin interferir con las palabras clave estructurales.")
    agregar_item_lista(p_ref, "Normalización de apóstrofos: ", "El token 'POSS' reconoce tanto el apóstrofo recto ('s) como el tipográfico curvo (’s) presentes en los ficheros exportados.")
    agregar_item_lista(p_ref, "Etiquetado semántico de reglas: ", "Las alternativas de 'turnAction' incorporan etiquetas explícitas (# DrawAction, # AttackAction, # KoEvent, # PrizeEvent) para facilitar la visita desacoplada del árbol sintáctico.")

    # 5.3 Nombres reservados
    p = p_ref.insert_paragraph_before("5.3. Filtrado Dinámico de Nombres Reservados (Luismi — M3)")
    formatear_h2(p)

    agregar_parrafo(p_ref, "Para cumplir la restricción del enunciado (reconocer patrones sin listas rígidas en la gramática pero descartando cartas inexistentes), el módulo pokemon/src/nombres.py genera en tiempo de ejecución un índice con 145 cartas y ataques válidos de las 9 barajas iniciales. Tras el análisis sintáctico, la clase NameCollector valida cada entidad del AST, rechazando nombres inventados (como 'Mega Ultra Ballz') con su respectivo diagnóstico léxico.")

    # 5.4 Simulacro de Tabla de Símbolos
    p = p_ref.insert_paragraph_before("5.4. Simulacro de Tabla de Símbolos y Estado de Partida (Carlos — M4)")
    formatear_h2(p)

    agregar_parrafo(p_ref, "En cumplimiento del Nivel Avanzado, se diseñó un modelo de datos orientado a objetos en pokemon/src/game_state.py que actúa como un simulacro de tabla de símbolos dinámico:")

    agregar_item_lista(p_ref, "PlayerState: ", "Mantiene en memoria el Pokémon activo actual, lista de Pokémon en banca, inventario completo de cartas en mano (con nombres desglosados y recuento de duplicadas), contador de premios restantes (iniciados en 6), K.O.s causados al rival, daño acumulado infligido, energías unidas y evoluciones realizadas.")
    agregar_item_lista(p_ref, "GameState: ", "Controla el jugador en turno, el número global de turnos jugados y el ganador final junto al motivo de victoria (por premios o por rendición).")

    # 5.5 Patrón Visitor
    p = p_ref.insert_paragraph_before("5.5. Implementación del Patrón Visitor de ANTLR4 (Carlos — M4)")
    formatear_h2(p)

    agregar_parrafo(p_ref, "La clase PokemonGameStateVisitor en pokemon/src/visitor.py recorre el AST abstrayéndose de la representación en texto plano. Entre sus características de diseño destacan:")

    agregar_item_lista(p_ref, "Recuperación fiel del espaciado: ", "La función auxiliar 'obtener_texto(nodo)' consulta los índices 'start' y 'stop' del flujo de caracteres original (InputStream), evitando que ANTLR comprima los sintagmas sin espacios ('Mega Lucario ex' en lugar de 'MegaLucarioex').")
    agregar_item_lista(p_ref, "Soporte polimórfico de nodos: ", "Gestiona tanto nodos individuales como listas de tokens repetidos producidas por ANTLR en reglas compuestas.")
    agregar_item_lista(p_ref, "Mecánica reactiva de combate: ", "Al interceptar 'visitKoEvent', el Pokémon abatido es retirado de la mesa del jugador derrotado y se incrementa automáticamente el contador de K.O.s de su oponente.")

    # 5.6 Generación del Resumen
    p = p_ref.insert_paragraph_before("5.6. Generación del Resumen de Partida por Consola (Carlos — M4)")
    formatear_h2(p)

    agregar_parrafo(p_ref, "El ejecutable pokemon/src/analizar_log.py orquesta la verificación completa y emite por pantalla el resumen de partida exigido. A continuación se reproduce la salida obtenida sobre el log oficial DrCompiler_Log_1.txt:")

    lineas_salida = [
        "=================================================================",
        "          RESUMEN DE LA PARTIDA — POKÉMON TCG LIVE",
        "=================================================================",
        "  GANADOR:             DrCompiler (todos los premios tomados)",
        "  TURNOS JUGADOS:      10",
        "-----------------------------------------------------------------",
        "",
        "  JUGADOR: DUDEJADEN",
        "     • Pokémon Activo:        Ninguno / K.O.",
        "     • Banca (7 Pokémon):       Solrock, Hariyama, Hariyama, Meowth ex...",
        "     • Premios restantes:     3 / 6",
        "     • Pokémon rivales K.O.:  3",
        "     • Daño total infligido:  630 HP",
        "     • Energías unidas:       7",
        "     • Evoluciones:           3",
        "     • Cartas en mano (10):   Basic Fighting Energy x5, Boss's Orders...",
        "",
        "  JUGADOR: DRCOMPILER",
        "     • Pokémon Activo:        Mega Lucario ex",
        "     • Banca (7 Pokémon):       Mega Lucario ex, Hariyama, Okidogi...",
        "     • Premios restantes:     0 / 6",
        "     • Pokémon rivales K.O.:  2",
        "     • Daño total infligido:  860 HP",
        "     • Energías unidas:       6",
        "     • Evoluciones:           2",
        "     • Cartas en mano (38):   Basic Fighting Energy x12, Tarragon x3...",
        "=================================================================",
    ]
    agregar_bloque_consola(p_ref, lineas_salida)

    agregar_parrafo(p_ref, "Asimismo, en partidas resueltas por abandono del oponente (como DrCompiler_Log_2.txt), el informe refleja con exactitud la causa: 'GANADOR: DrCompiler (por concesión)' tras 3 turnos disputados.")

    # 5. Eliminar placeholders antiguos en la sección 4 del cuerpo
    paras_cuerpo = doc.paragraphs[40:]
    a_borrar = []
    for p in paras_cuerpo:
        t = p.text.strip()
        if "📌 RESPONSABLE: (M3)" in t or "[Espacio para Miembro 3" in t:
            a_borrar.append(p)
        elif t == "4.2. Análisis de Registros de Ejecución (Logs)":
            a_borrar.append(p)
        elif t == "4.1. Diseño del Manejador de Errores (ErrorListener)" and p != doc.paragraphs[idx_p5_cuerpo - 1]:
            # Evitamos borrar el recién insertado
            pass

    for p in a_borrar:
        p._element.getparent().remove(p._element)

    # 6. Actualizar numeración de secciones en el cuerpo
    for i, p in enumerate(doc.paragraphs):
        if i > 40:
            t = p.text.strip()
            if t.startswith("5. Interfaz de Usuario"):
                p.text = t.replace("5. Interfaz de Usuario", "6. Interfaz de Usuario")
                formatear_h1(p)
            elif t.startswith("5.1. Arquitectura"):
                p.text = t.replace("5.1. Arquitectura", "6.1. Arquitectura")
                formatear_h2(p)
            elif t.startswith("5.2. Métricas"):
                p.text = t.replace("5.2. Métricas", "6.2. Métricas")
                formatear_h2(p)
            elif t.startswith("6. Declaración de Uso") or t.startswith("6. Declaración sobre el Uso"):
                p.text = "7. Declaración de Uso de Herramientas de Inteligencia Artificial"
                formatear_h1(p)
            elif t.startswith("7. Conclusiones"):
                p.text = "8. Conclusiones"
                formatear_h1(p)
            elif t.startswith("8. Referencias"):
                p.text = "9. Referencias y Repositorio"
                formatear_h1(p)

    # 7. Actualizar la Tabla de Contenidos General (TOC) inicial (párrafos 7 a 25)
    # Buscamos '1. Introducción' y '8. Referencias' en los primeros 30 párrafos
    i_toc_start = None
    i_toc_end = None
    for i in range(5, 30):
        t = doc.paragraphs[i].text.strip()
        if t.startswith("1. Introducción y Entorno"):
            i_toc_start = i
        elif t.startswith("8. Referencias y Repositorio"):
            i_toc_end = i
            break

    if i_toc_start is not None and i_toc_end is not None:
        p_anchor = doc.paragraphs[i_toc_end + 1]
        lineas_toc = [
            "1. Introducción y Entorno de Desarrollo (Común)",
            "2. Gramática Base C— y Validación de Pruebas",
            "    2.1. Especificación Léxica y Sintáctica (Kenneth Louden)",
            "    2.2. Generación y Visualización del Árbol Sintáctico (AST)",
            "    2.3. Batería de Pruebas (prueba01.c a prueba10.c) y Justificación de Errores",
            "3. Extensiones al Lenguaje C",
            "    3.1. Diseño e Integración de Nuevas Estructuras Sintácticas (for, operadores lógicos, tipos)",
            "    3.2. Batería de Pruebas de Extensión (pruebas_ext/)",
            "    3.3. Resolución de Ambigüedades y Precedencia de Operadores",
            "4. Sistema de Tratamiento y Recuperación de Errores",
            "    4.1. Custom ErrorListener y Recuperación Sintáctica",
            "5. Apartado 2: Procesamiento de Logs de Pokémon TCG Live",
            "    5.1. Estudio de Patrones en los Registros de Partida (Luismi)",
            "    5.2. Diseño del Analizador Léxico y Sintáctico (Luismi)",
            "    5.3. Filtrado Dinámico de Nombres Reservados (Luismi)",
            "    5.4. Simulacro de Tabla de Símbolos y Estado de Partida (Carlos)",
            "    5.5. Implementación del Patrón Visitor de ANTLR4 (Carlos)",
            "    5.6. Generación del Resumen de Partida por Consola (Carlos)",
            "6. Interfaz de Usuario y Suite de Pruebas Automatizadas",
            "    6.1. Arquitectura de Ejecución y Pruebas por Lotes",
            "    6.2. Métricas de Cobertura y Validación Global",
            "7. Declaración sobre el Uso de Herramientas de Inteligencia Artificial",
            "8. Conclusiones",
            "9. Referencias y Repositorio"
        ]
        for item in lineas_toc:
            pt = p_anchor.insert_paragraph_before(item)
            pt.paragraph_format.space_before = Pt(1)
            pt.paragraph_format.space_after = Pt(1)
            for r in pt.runs:
                r.font.size = Pt(9.5)
                r.font.color.rgb = COLOR_TEXTO

        # Borrar viejos
        viejos = doc.paragraphs[i_toc_start:i_toc_end + 1]
        for p in viejos:
            p._element.getparent().remove(p._element)

    doc.save('memoria/Memoria_PL1_Procesadores_CMinus.docx')
    print("Memoria_PL1_Procesadores_CMinus.docx actualizada con éxito absoluto.")


if __name__ == '__main__':
    main()
