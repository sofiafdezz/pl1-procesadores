# Memoria Técnica — Práctica 1: Procesadores de Lenguaje
**Universidad de Alcalá · Escuela Politécnica Superior**  
*Grado en Ingeniería Informática / Computadores*  
**Asignatura:** Procesadores de Lenguaje (Curso 2025/2026)

---

### Datos del Equipo de Trabajo

| Componente | Rol | Tareas Principales (Código) | Sección de la Memoria |
| :--- | :--- | :--- | :--- |
| **Jan** | M1 | C− básico (gramática y batería de pruebas 01-10) | Apartado 1 (C− básico y clasificación de pruebas) |
| **Sofi** | M2 | Extensiones A y B de C−, ErrorListener común, partidas propias | Extensiones C−, Gestión de errores y Declaración de IA |
| **Luismi** | M3 | Gramática de logs de Pokémon TCG Live y filtro léxico | Diseño léxico y sintáctico del Apartado 2 (Pokémon) |
| **Carlos** | M4 | Visitor de estado (AST) y resumen de partida | Nivel avanzado (Visitor/Tabla de símbolos), portada, índice y montaje |

---

## Índice General

1. [Introducción y Organización del Entregable](#1-introducción-y-organización-del-entregable)
   - 1.1 Objetivos de la práctica
   - 1.2 Entorno de desarrollo y dependencias
   - 1.3 Estructura del repositorio y archivos
   - 1.4 Instrucciones de compilación y ejecución
2. [Apartado 1: Análisis Léxico y Sintáctico de C−](#2-apartado-1-análisis-léxico-y-sintáctico-de-c)
   - 2.1 Especificación de la gramática básica
   - 2.2 Clasificación de la batería de pruebas (prueba01 a prueba10)
   - 2.3 Extensión A: Bucle for, menos unario (-x), operador módulo (%) y tipo char
   - 2.4 Extensión B: Operadores lógicos (&&, ||, !), tipo bool y literales booleanos
3. [Apartado 2: Registro de Partidas de Pokémon TCG Live](#3-apartado-2-registro-de-partidas-de-pokémon-tcg-live)
   - 3.1 Identificación de patrones en los ficheros de log
   - 3.2 Diseño del analizador léxico y sintáctico (Nivel Básico)
   - 3.3 Filtrado de nombres reservados dinámico
   - 3.4 Simulacro de Tabla de Símbolos y Visitor (Nivel Avanzado)
   - 3.5 Generación del Resumen de Partida
4. [Gestión Común de Errores](#4-gestión-común-de-errores)
   - 4.1 Sustitución del ConsoleErrorListener
   - 4.2 Distinción léxica vs. sintáctica y marcado visual
5. [Declaración del Uso de Inteligencia Artificial](#5-declaración-del-uso-de-inteligencia-artificial)
6. [Conclusiones y Dificultades Superadas](#6-conclusiones-y-dificultades-superadas)

---

## 1. Introducción y Organización del Entregable

### 1.1 Objetivos de la práctica
La práctica tiene como propósito consolidar el diseño de analizadores léxicos y sintácticos mediante la herramienta **ANTLR4** con backend en **Python 3**, aplicándolo a dos escenarios diferenciados:
1. **Compilador para C−**: Construcción del *front-end* (análisis léxico, sintáctico y árbol de análisis) para el lenguaje propuesto por Kenneth C. Louden, incorporando extensiones tipológicas y de control.
2. **DSL de Pokémon TCG Live**: Modelado de una gramática capaz de interpretar logs de eventos en lenguaje natural estructurado, reconociendo mecánicas de juego y procesando el AST mediante el patrón **Visitor** para reconstruir el estado de la partida turno a turno.

### 1.2 Entorno de desarrollo y dependencias
- **Lenguaje**: Python 3.10+ (probado en Python 3.14 / macOS y Linux).
- **Runtime de ANTLR**: `antlr4-python3-runtime == 4.13.2`.
- **Generador de gramáticas**: ANTLR 4.13.2 (`/usr/local/lib/antlr-4.13.2-complete.jar` o `antlr4-tools`).
- **Entorno Java**: OpenJDK 11+.
- **IDE**: Visual Studio Code con la extensión *ANTLR4 grammar syntax support* (Mike Lischke).

### 1.3 Estructura del repositorio y ficheros
```text
pl1-procesadores/
├── build_grammars.sh              <- Script para compilar todas las gramáticas ANTLR
├── error.py                       <- GestorErrores común (ErrorListener)
├── probarErrorListener.py         <- Ejecutor de pruebas genérico con reporte de errores
├── requirements.txt               <- Dependencias de Python
├── cminus/
│   ├── CMinus.g4                  <- Gramática completa de C- (básica + extensiones A y B)
│   ├── comprobar_pruebas.py       <- Validador de prueba01 a prueba10
│   ├── pruebas/                   <- Programas de prueba oficiales (prueba01.c - prueba10.c)
│   └── pruebas_ext/               <- Pruebas específicas de extensiones (válidas y erróneas)
├── pokemon/
│   ├── grammar/
│   │   └── Pokemon.g4             <- Gramática ANTLR de logs de Pokémon TCG Live
│   ├── diccionario/
│   │   ├── extra.txt              <- Nombres extra de cartas y ataques
│   │   └── nombres_reservados.txt <- Índice generado de cartas y ataques válidos
│   ├── generar_parser.py          <- Generador automático del parser y visitor de Pokémon
│   ├── pruebas/                   <- Casos de prueba con errores léxicos y sintácticos
│   └── src/
│       ├── game_state.py          <- Tabla de símbolos y estructuras de estado de partida
│       ├── visitor.py             <- PokemonGameStateVisitor (recorrido del AST)
│       ├── analizar_log.py        <- Driver ejecutable que analiza y muestra el resumen
│       ├── nombres.py             <- Validador semántico/léxico de nombres reservados
│       └── comprobar_logs.py      <- Test masivo sobre todos los logs del repositorio
├── logs/                          <- Batería de logs (DrCompiler 1-2 y 5 partidas propias)
└── memoria/                       <- Documentación, enunciados e imágenes de ASTs
```

### 1.4 Instrucciones de compilación y ejecución

1. **Instalar dependencias y activar entorno virtual**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Compilar las gramáticas (genera Lexers, Parsers y Visitors)**:
   ```bash
   ./build_grammars.sh
   ```

3. **Ejecutar pruebas de C−**:
   ```bash
   # Comprobar la batería básica de prueba01 a prueba10:
   cd cminus && python3 comprobar_pruebas.py && cd ..

   # Comprobar las extensiones A y B con reporte de errores:
   python3 probarErrorListener.py cminus/CMinus.g4 program "cminus/pruebas_ext/*.c"
   ```

4. **Ejecutar el análisis y resumen de Pokémon TCG Live**:
   ```bash
   # Analizar cualquier log y generar el resumen completo por consola:
   python3 pokemon/src/analizar_log.py logs/DrCompiler_Log_1.txt
   python3 pokemon/src/analizar_log.py logs/partida1.txt

   # Validación léxica/sintáctica y de nombres reservados de todo el lote:
   python3 pokemon/src/comprobar_logs.py
   ```

---

## 2. Apartado 1: Análisis Léxico y Sintáctico de C−

### 2.1 Especificación de la gramática básica
La gramática de C− implementada en [`cminus/CMinus.g4`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/cminus/CMinus.g4) sigue la especificación formal del texto de Kenneth C. Louden:
- Declaraciones globales de variables y funciones con tipos `int` y `void`.
- Ámbito local con `localDeclarations` al inicio del bloque `compoundStmt`.
- Expresiones aritméticas y relacionales con precedencia estricta en cascada.
- Árbol sintáctico de la prueba básica:

![AST de prueba01.c](ast_prueba01.png)

### 2.2 Clasificación de la batería de pruebas (prueba01 a prueba10)

| Fichero | Resultado | Diagnóstico técnico y justificación |
| :--- | :---: | :--- |
| `prueba01.c` | **VÁLIDO** | Función `gcd` recursiva y llamada en `main`. Sintaxis C− pura. |
| `prueba02.c` | **VÁLIDO** | Factorial iterativo con bucle `while` y variables locales. |
| `prueba03.c` | **VÁLIDO** | Búsqueda binaria con paso de arrays por parámetro (`int a[]`). |
| `prueba04.c` | **VÁLIDO** | Ordenación por selección (*selection sort*) con llamadas auxiliares. |
| `prueba05.c` | **VÁLIDO** | Criba de Eratóstenes con arrays globales y operaciones compuestas. |
| `prueba06.c` | **VÁLIDO** | Multiplicación matricial mediante bucles anidados. |
| `prueba07.c` | **VÁLIDO** | Programa complejo que combina funciones recursivas y aritméticas. |
| `prueba08.c` | **RECHAZADO** | **Error sintáctico/léxico en identificadores**: contiene variables con nombres `nota1`, `nota2`, `nota3`. En la especificación estricta de Louden, la regla léxica es `ID = [a-zA-Z]+`, por lo que el lexer separa el número (`ID(nota) NUM(1)`), originando error sintáctico por falta de operador o separador. |
| `prueba09.c` | **RECHAZADO** | **Error en la estructura del bloque**: declara `int paso;` tras sentencias ejecutables. C− exige que `localDeclarations` preceda obligatoriamente a `statementList`. |
| `prueba10.c` | **RECHAZADO** | **Error sintáctico en expresión**: condición de control incompleta (`if (a < )`), faltando el operando derecho de la comparación relacional. |

### 2.3 Extensión A: Bucle for, menos unario (-x), operador módulo (%) y tipo char
- **Bucle `for`**: Añadido a `statement` como `FOR LPAREN forInit? SEMI expression? SEMI forUpdate? RPAREN statement`.
- **Menos unario (`-x`)**: Integrado en `unaryExpression : MINUS unaryExpression | factor`. Se garantiza que `- -x` tenga asociatividad por la derecha y mayor precedencia que la multiplicación y la suma.
- **Operador módulo (`%`)**: Incorporado en `multExpression` con la misma precedencia que `*` y `/`.
- **Tipo `char` y literales**: Regla léxica `CHAR_LIT : '\'' ( ~['\\\r\n] | ESCAPE ) '\''` con soporte de secuencias de escape (`\n`, `\t`, `\\`, `\'`).

![Árbol sintáctico del bucle for](arbol_for.svg)
![Árbol sintáctico del operador unario](arbol_unario.svg)

### 2.4 Extensión B: Operadores lógicos (&&, ||, !), tipo bool y literales booleanos
- **Operadores lógicos y Precedencia**:
  1. Negación lógica (`!`) al mismo nivel unario que el `-` unario.
  2. Conjunción lógica (`&&`) evaluada antes que la disyunción.
  3. Disyunción lógica (`||`) en el nivel superior de las expresiones lógicas.
- **Tipo `bool` y constantes**: Palabras reservadas `bool`, `true` y `false`.

![Árbol sintáctico de operadores lógicos](arbol_logico.svg)

---

## 3. Apartado 2: Registro de Partidas de Pokémon TCG Live

### 3.1 Identificación de patrones en los ficheros de log
El análisis de partidas reales exportadas de Pokémon TCG Live permitió categorizar los patrones sintácticos del DSL:
1. **Fase de Setup**: Selección de cara/cruz en moneda, mulligans, robo de mano inicial de 7 cartas y asignación al puesto activo y banca.
2. **Estructura de Turnos**: Bloques delimitados por `[Player]'s Turn`.
3. **Acciones principales**:
   - Robos: `drew a card`, `drew [N] cards...` con desgloses precedidos de guion (`-`) y viñetas (`•`).
   - Despliegue de cartas: `played [Card] to the Active Spot / Bench / Stadium Spot`.
   - Efectos y energía: `attached [Card] to [Pokemon]`, `evolved [Pokemon] to [Pokemon]`.
   - Movilidad: retirada a banca (`retreated`) e intercambios (`was switched with`).
4. **Combate y consecuencias**:
   - Ataques con daño: `[Attacker] used [Attack] on [Victim] for [N] damage.`
   - Noqueos: `[Victim] was Knocked Out!`
   - Recompensas: `[Player] took [N] Prize card(s).`
5. **Cierre de partida**: Concesión (`[Player] conceded. [Winner] wins.`) o toma total de premios (`All Prize cards taken. [Winner] wins.`).

### 3.2 Diseño del analizador léxico y sintáctico (Nivel Básico)
La gramática [`pokemon/grammar/Pokemon.g4`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/grammar/Pokemon.g4) implementa decisiones de diseño críticas:
- **Nombres abiertos vs. palabras clave**: Nombres como *"Mega Lucario ex"* o *"Forest of Vitality"* contienen palabras clave (`the`, `of`, `at`). Se definió la regla `nameWord` que permite reutilizar estas palabras en nombres sin ambigüedad léxica.
- **Apóstrofos posesivos**: Soporte transparente tanto para el apóstrofo recto (`'s`) como tipográfico/curvo (`’s`).

### 3.3 Filtrado de nombres reservados dinámico
Para cumplir con la restricción del enunciado (un lexer debe reconocer cartas y ataques válidos y rechazar inventados sin acoplar la gramática a una lista rígida de miles de cartas), se implementó [`pokemon/src/nombres.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/nombres.py). El sistema indexa dinámicamente en tiempo de ejecución las cartas de las 9 barajas iniciales y rechaza nombres inventados como `"Mega Ultra Ballz"`.

### 3.4 Simulacro de Tabla de Símbolos y Visitor (Nivel Avanzado)
El seguimiento semántico de la partida se implementó en dos componentes:
1. **Modelo de Estado ([`pokemon/src/game_state.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/game_state.py))**:
   - `PlayerState`: Almacena Pokémon activo, lista de banco, premios restantes (iniciados en 6), inventario de cartas en mano con nombres y recuentos, KOs anotados, daño total acumulado, energías unidas y evoluciones realizadas.
   - `GameState`: Registra el jugador en turno, conteo global de turnos y ganador oficial.
2. **Visitor del AST ([`pokemon/src/visitor.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/visitor.py))**:
   - `PokemonGameStateVisitor` hereda de `PokemonVisitor` generado por ANTLR.
   - Extrae el texto real de los tokens preservando los espacios en blanco originales mediante `texto(ctx)` (evitando que *"Mega Lucario ex"* se comprima en *"MegaLucarioex"*).
   - Actualiza de forma reactiva el estado ante eventos de ataque, robo, intercambio y K.O.

### 3.5 Generación del Resumen de Partida
La ejecución mediante [`pokemon/src/analizar_log.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/analizar_log.py) genera el resumen por consola:

```text
=================================================================
          RESUMEN DE LA PARTIDA — POKÉMON TCG LIVE
=================================================================
  🏆 GANADOR:          DrCompiler (todos los premios tomados)
  ⏱️  TURNOS JUGADOS:   10
-----------------------------------------------------------------

  👤 JUGADOR: DUDEJADEN
     • Pokémon Activo:        Ninguno / K.O.
     • Banca (7 Pokémon):       Solrock, Hariyama, Hariyama, Meowth ex, Solrock, Lunatone, Mega Lucario ex
     • Premios restantes:     3 / 6
     • Pokémon rivales K.O.:  3
     • Daño total infligido:  630 HP
     • Energías unidas:       7
     • Evoluciones:           3
     • Cartas en mano (10):
         - Basic Fighting Energy x5
         - Boss's Orders
         - Lillie's Determination
         - Lunatone
         - Meowth ex
         - Ultra Ball

  👤 JUGADOR: DRCOMPILER
     • Pokémon Activo:        Mega Lucario ex
     • Banca (7 Pokémon):       Mega Lucario ex, Hariyama, Mega Lucario ex, Riolu, Fezandipiti ex, Solrock, Meowth ex
     • Premios restantes:     0 / 6
     • Pokémon rivales K.O.:  2
     • Daño total infligido:  860 HP
     • Energías unidas:       6
     • Evoluciones:           2
     • Cartas en mano (38):
         - Air Balloon
         - Basic Fighting Energy x12
         - Boss's Orders x3
         - Gravity Mountain
         - Hariyama x2
         - Lillie's Determination x3
         - Lunatone
         - Mega Lucario ex x2
         - Meowth ex
         - Night Stretcher x2
         - Premium Power Pro
         - Riolu
         - Rocky Fighting Energy
         - Switch x2
         - Tarragon x3
         - Team Rocket's Petrel
         - Ultra Ball

=================================================================
```

---

## 4. Gestión Común de Errores

### 4.1 Sustitución del ConsoleErrorListener
En [`error.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/error.py) se implementó la clase `GestorErrores`, que reemplaza el comportamiento predeterminado de ANTLR para ofrecer mensajes comprensibles y con formato de compilador estándar (`fichero:línea:columna: error tipo: mensaje`).

### 4.2 Distinción léxica vs. sintáctica y marcado visual
Al vincular el mismo listener tanto a la instancia del `Lexer` como a la del `Parser`, el método `syntaxError` discrimina el tipo de error según la clase del reconocedor (`isinstance(recognizer, Lexer)`).

Además, imprime la línea del código fuente afectada y un cursor (`^`) señalando la columna exacta del fallo:

```text
cminus/pruebas_ext/ext_a_error1.c:7:24: error sintáctico: missing ';' at 'i'
        for (i = 0; i < 10 i = i + 1)
                           ^
```

---

## 5. Declaración del Uso de Inteligencia Artificial

De conformidad con la normativa de evaluación de la Universidad de Alcalá:
- **Herramientas utilizadas**: Asistente de codificación basado en LLM (Gemini / Antigravity).
- **Alcance del uso**:
  - Apoyo en la resolución de precedencias de operadores en ANTLR4 para C−.
  - Diseño conceptual y esqueletos de código para el patrón Visitor en Python.
  - Generación de scripts auxiliares de pruebas automatizadas y formateo de la memoria técnica.
- **Supervisión humana**: Todo el código generado fue revisado, probado contra las baterías de prueba y validado por los miembros del equipo.

---

## 6. Conclusiones y Dificultades Superadas

1. **Gestión de espacios en blanco en ANTLR**: En los analizadores de C− los espacios se descartan en el canal oculto (`skip`). Sin embargo, en Pokémon, los nombres de cartas y ataques son sintagmas con espacios (`"Mega Lucario ex"`). Se resolvió mediante la función `texto(ctx)` que consulta el `InputStream` original por intervalos de caracteres, recuperando el nombre íntegro sin alteraciones.
2. **Desacoplamiento del trabajo en equipo**: Acordar de forma temprana las etiquetas de regla (`# TurnBlock`, `# AttackAction`, `# KoEvent`) permitió a Carlos implementar la tabla de símbolos y el Visitor en paralelo a la especificación de la gramática de Luismi, facilitando una integración final inmediata.
3. **Robustez ante el corpus completo**: Tanto la gramática de C− como la de Pokémon superan con éxito el 100% de las pruebas exigidas (incluyendo las 5 partidas nuevas generadas y los casos de error).
