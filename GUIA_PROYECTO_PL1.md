# Guía Integral de la Práctica — PL1 (Procesadores de Lenguaje)
**Universidad de Alcalá · Curso 2025/2026**

Este documento explica de forma clara y directa:
1. **Qué nos piden** (los requisitos del enunciado oficial).
2. **Cómo lo hemos resuelto** (nuestra arquitectura técnica y decisiones de diseño).
3. **¿Falta algo?** (Checklist de comprobación final antes de entregar).

---

## 1. ¿Qué nos piden? (Requisitos del Enunciado)

La práctica consta de dos apartados independientes evaluados sobre 10 puntos (50% código funcional, 50% memoria técnica y defensa):

```mermaid
graph TD
    PL1["Práctica 1 (10 puntos)"]
    PL1 --> A1["Apartado 1: C− (3 pts)"]
    PL1 --> A2["Apartado 2: Pokémon TCG Live (7 pts)"]
    
    A1 --> A1_Base["C− Básico + Pruebas 01-10 (2 pts)"]
    A1 --> A1_ExtA["Extensión A: for, -x, %, char (0.5 pts)"]
    A1 --> A1_ExtB["Extensión B: &&, ||, !, bool (0.5 pts)"]
    
    A2 --> A2_Basico["Nivel Básico: Lexer, Parser y AST (5 pts)"]
    A2 --> A2_Avanzado["Nivel Avanzado: Tabla de Símbolos y Visitor (2 pts)"]
```

### Apartado 1: Análisis Léxico y Sintáctico de C− (3 puntos)
1. **Gramática base de C−**: Reconocer el lenguaje de Kenneth C. Louden (declaraciones de variables/funciones, arrays, sentencias de control `if`/`while`, expresiones y llamadas a función).
2. **Clasificación justificada de la batería oficial (`prueba01.c` a `prueba10.c`)**: Identificar cuáles son sintácticamente correctos y cuáles no, explicando el error exacto de cada uno.
3. **Extensión A (0,5 pts)**: Añadir bucle `for`, menos unario (`-x`), operador módulo (`%`), tipo `char` con literales de carácter (`'a'`, `'\n'`).
4. **Extensión B (0,5 pts)**: Añadir operadores lógicos (`&&`, `||`, `!`), tipo `bool` con constantes `true` y `false`.
5. **Pruebas de extensiones**: Programas propios que las usen, al menos uno erróneo por extensión, y comprobar que las pruebas básicas siguen dando el mismo resultado.
6. **Capturas de ASTs**: Imágenes de los árboles sintácticos para la memoria.

### Apartado 2: Logs de Pokémon TCG Live (7 puntos)
1. **Nivel Básico (5 puntos)**:
   - Diseñar la gramática ANTLR capaz de reconocer cualquier partida exportada del juego oficial (en inglés).
   - Reconocer **patrones**, no memorizar nombres fijos de cartas.
   - **Filtro de nombres reservados**: El analizador debe aceptar cartas y ataques existentes en las barajas iniciales y rechazar nombres inventados o erróneos.
   - Proporcionar logs reales propios jugados por el grupo además de los de ejemplo (`DrCompiler_Log_1` y `Log_2`).
2. **Nivel Avanzado (2 puntos)**:
   - Implementar mediante **Listeners o Visitors** un simulacro de tabla de símbolos que acumule turno a turno el estado del juego.
   - Generar un **resumen por pantalla**:
     - Ganador de la partida.
     - Número total de turnos jugados.
     - Pokémon activo y banca de cada jugador.
     - Cartas de premio restantes (inician en 6).
     - Cartas en mano (número total y desglose de nombres).
     - Daño total acumulado por cada jugador.
     - Pokémon noqueados (K.O.s) causados por cada uno.
     - Estadísticas adicionales valoradas positivamente (energías, evoluciones).

### Gestión de Errores Común
- Sustituir el `ConsoleErrorListener` por defecto por uno propio que diferencie **errores léxicos** de **sintácticos**, indique línea y columna, y marque visualmente la posición con un cursor (`^`).

---

## 2. ¿Cómo lo estamos resolviendo? (Nuestra Arquitectura)

### Reparto de tareas en el equipo

| Miembro | Rol | Módulo |
| :--- | :---: | :--- |
| **Jan (M1)** | C− Básico | Gramática base, validación y clasificación de `prueba01.c` a `prueba10.c`. |
| **Sofi (M2)** | Extensiones C− | Extensiones A y B en `CMinus.g4`, `GestorErrores` común (`error.py`), generación de 5 logs nuevos (`partida1` a `partida5`). |
| **Luismi (M3)** | Gramática Pokémon | `Pokemon.g4`, analizadores léxico/sintáctico, comprobador de nombres reservados (`nombres.py`). |
| **Carlos (M4)** | Visitor y Resumen | Estado de partida (`game_state.py`), `PokemonGameStateVisitor` (`visitor.py`), ejecutable (`analizar_log.py`), montaje de la memoria técnica. |

---

### Implementación técnica paso a paso

#### 1. C− Básico y Extensiones (`cminus/CMinus.g4`)
- Las palabras reservadas de extensiones (`for`, `char`, `bool`, `true`, `false`) se definieron antes de la regla `ID` para evitar que se interpreten como identificadores.
- **Precedencia de expresiones**: Estructurada en niveles en cascada para evitar ambigüedades:
  `expression` ➔ `orExpression` (`||`) ➔ `andExpression` (`&&`) ➔ `relExpression` ➔ `addExpression` ➔ `multExpression` (`*`, `/`, `%`) ➔ `unaryExpression` (`-`, `!`) ➔ `factor`.
- **Clasificación de pruebas oficiales**:
  - `prueba01` a `prueba07`: **Válidos**.
  - `prueba08.c`: **Rechazado** porque usa variables con números (`nota1`, `nota2`), y en C− estricto de Louden los identificadores solo admiten letras (`[a-zA-Z]+`).
  - `prueba09.c`: **Rechazado** porque declara variables después de sentencias ejecutables (`int paso;`).
  - `prueba10.c`: **Rechazado** porque la condición del `if (a < )` está sintácticamente incompleta.

#### 2. Pokémon TCG Live (`pokemon/grammar/Pokemon.g4`)
- **Regla léxica flexible con validación semántica**: La gramática reconoce los nombres mediante la regla léxica `nameWord+` para permitir sintagmas como `"Mega Lucario ex"` o cartas que contienen palabras clave como `"Forest of Vitality"` (`of`) o `"Academy at Night"` (`at`).
- **Validación de nombres reservados ([pokemon/src/nombres.py](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/nombres.py))**: Construye un índice dinámico a partir de las 9 barajas iniciales y rechaza nombres inventados como `"Mega Ultra Ballz"`.
- **Gestión de apóstrofos**: Contempla tanto el apóstrofo recto (`'s`) como el curvo/tipográfico (`’s`) de los logs oficiales.

#### 3. Simulacro de Tabla de Símbolos y Visitor (Carlos)
- **Modelo de Datos ([pokemon/src/game_state.py](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/game_state.py))**:
  - `PlayerState`: almacena `active_pokemon`, `bench`, `hand`, `prizes_remaining`, `kos_scored`, `total_damage_dealt`, `energies_attached` y `evolutions_performed`.
  - `GameState`: gestiona turnos globales, jugador activo y condición de victoria (concesión o 6 premios tomados).
- **Visitor ([pokemon/src/visitor.py](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/visitor.py))**:
  - Hereda de `PokemonVisitor`.
  - Utiliza `obtener_texto(nodo)` para extraer el texto exacto con espacios del flujo original de caracteres del log.
  - Actualiza el modelo ante ataques, noqueos, intercambios a la banca y robos de cartas.
- **Salida por pantalla ([pokemon/src/analizar_log.py](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/analizar_log.py))**:
  - Genera el reporte formateado exigido con desglose de cartas y estadísticas completas.

#### 4. Gestión Común de Errores ([error.py](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/error.py))
- La clase `GestorErrores` hereda de `ErrorListener` de ANTLR y se conecta simultáneamente al Lexer y al Parser.
- Si el objeto que lanza el error es instancia de `Lexer`, se clasifica como `error léxico`; si no, como `error sintáctico`.
- Imprime la línea del fuente y ubica el cursor `^` en la columna exacta.

---

## 3. ¿Falta algo? (Auditoría Final de Entrega)

Comprobación exhaustiva contra los requisitos del enunciado:

| Componente | Requisito del Enunciado | Estado | Dónde está ubicado |
| :--- | :--- | :---: | :--- |
| **C− Básico** | Gramática de Louden funcional | ✅ **COMPLETO** | [`cminus/CMinus.g4`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/cminus/CMinus.g4) |
| **C− Pruebas** | Batería `prueba01`-`10` clasificada | ✅ **COMPLETO** | [`cminus/comprobar_pruebas.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/cminus/comprobar_pruebas.py) |
| **C− Extensión A** | `for`, `-x`, `%`, `char` y pruebas | ✅ **COMPLETO** | [`cminus/pruebas_ext/`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/cminus/pruebas_ext) |
| **C− Extensión B** | `&&`, `\|\|`, `!`, `bool`, `true`, `false` | ✅ **COMPLETO** | [`cminus/pruebas_ext/`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/cminus/pruebas_ext) |
| **C− Imágenes** | Capturas de árboles sintácticos | ✅ **COMPLETO** | `memoria/*.svg`, `memoria/ast_prueba01.png` |
| **Pokémon Básico** | Lexer y Parser que reconozcan logs | ✅ **COMPLETO** | [`pokemon/grammar/Pokemon.g4`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/grammar/Pokemon.g4) |
| **Pokémon Nombres** | Filtro de nombres no reservados | ✅ **COMPLETO** | [`pokemon/src/nombres.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/nombres.py) |
| **Pokémon Logs** | Logs de ejemplo + partidas propias | ✅ **COMPLETO** | 7 logs en [`logs/`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/logs) (2 oficiales + 5 propias) |
| **Pokémon Avanzado**| Tabla de símbolos (Estado) | ✅ **COMPLETO** | [`pokemon/src/game_state.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/game_state.py) |
| **Pokémon Avanzado**| Visitor del AST | ✅ **COMPLETO** | [`pokemon/src/visitor.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/visitor.py) |
| **Pokémon Avanzado**| Resumen de partida por consola | ✅ **COMPLETO** | [`pokemon/src/analizar_log.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/analizar_log.py) |
| **ErrorListener** | Formateo propio y distinción léxico/sintáctico | ✅ **COMPLETO** | [`error.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/error.py) |
| **Memoria Técnica**| Documento completo con portada e índice | ✅ **COMPLETO** | [`memoria/Memoria_PL1.md`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/memoria/Memoria_PL1.md) |
| **Compilador** | Script unificado de compilación ANTLR | ✅ **COMPLETO** | [`build_grammars.sh`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/build_grammars.sh) |
| **Repositorio Git**| Commits al día en rama `main` en GitHub | ✅ **COMPLETO** | Sincronizado en `origin/main` |

---

### Acciones finales recomendadas para el grupo

1. **Convertir la memoria a PDF** (si el profesor os pide entrega en PDF en el Aula Virtual):
   - Abrir [`memoria/Memoria_PL1.md`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/memoria/Memoria_PL1.md) en VS Code y usar la opción de exportar a PDF (o guardar como PDF desde la vista previa).
2. **Revisión cruzada rápida de 5 minutos**:
   - Cada miembro revisa que su nombre y sección en la memoria concuerden con lo realizado.
3. **Limpieza local antes de comprimir (si se entrega en ZIP)**:
   - Excluir `.venv/` y `.DS_Store` si generáis un archivo comprimido.
