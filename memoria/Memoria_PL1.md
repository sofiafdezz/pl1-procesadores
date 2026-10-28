# Memoria Técnica — Práctica 1: Procesadores de Lenguaje
**Universidad de Alcalá · Escuela Politécnica Superior**  
*Grado en Ingeniería Informática / Computadores*  
**Curso 2025/2026**

---

### Datos del Equipo de Trabajo

| Componente | Rol | Tareas Principales (Código) | Sección de la Memoria |
| :--- | :--- | :--- | :--- |
| **Jan** | M1 | C− básico (gramática y pruebas 01-10) | Apartado 1 (C− básico y clasificación de pruebas) |
| **Sofi** | M2 | Extensiones A y B de C−, ErrorListener común | Extensiones, Gestión de errores y Declaración de IA |
| **Luismi** | M3 | Gramática de logs de Pokémon TCG Live | Diseño léxico y sintáctico del Apartado 2 |
| **Carlos** | M4 | Visitor de estado y resumen de partida | Nivel avanzado (Visitor/Tabla de símbolos), portada, montaje final |

---

## Índice General

1. [Introducción y Organización del Entregable](#1-introducción-y-organización-del-entregable)
   - 1.1 Objetivos de la práctica
   - 1.2 Entorno de desarrollo y herramientas
   - 1.3 Estructura del repositorio y archivos
   - 1.4 Instrucciones de compilación y ejecución
2. [Apartado 1: Análisis Léxico y Sintáctico de C−](#2-apartado-1-análisis-léxico-y-sintáctico-de-c)
   - 2.1 Especificación de la gramática básica
   - 2.2 Clasificación de la batería de pruebas (prueba01 a prueba10)
   - 2.3 Extensión A: Bucle for, menos unario (-x), operador módulo (%) y tipo char
   - 2.4 Extensión B: Operadores booleanos (&&, ||, !), tipo bool y literales
3. [Apartado 2: Registro de Partidas de Pokémon TCG Live](#3-apartado-2-registro-de-partidas-de-pokémon-tcg-live)
   - 3.1 Estudio de patrones en los ficheros de log
   - 3.2 Diseño de analizadores léxico y sintáctico (Nivel Básico)
   - 3.3 Simulacro de Tabla de Símbolos y Visitor (Nivel Avanzado)
   - 3.4 Generación y visualización del Resumen de Partida
4. [Gestión Común de Errores](#4-gestión-común-de-errores)
   - 4.1 Sustitución del ConsoleErrorListener por GestorErrores
   - 4.2 Distinción entre errores léxicos y sintácticos
5. [Declaración del Uso de Inteligencia Artificial](#5-declaración-del-uso-de-inteligencia-artificial)
6. [Conclusiones y Trabajo Futuro](#6-conclusiones-y-trabajo-futuro)

---

## 1. Introducción y Organización del Entregable

### 1.1 Objetivos de la práctica
La práctica tiene como finalidad afianzar los conceptos fundamentales de análisis léxico y sintáctico mediante la herramienta generadora **ANTLR4**, aplicándola a dos dominios complementarios:
1. El diseño del front-end de un compilador para el lenguaje de programación **C−**.
2. El procesamiento y extracción de información estructurada a partir de un lenguaje de registro de eventos (Domain-Specific Language o DSL) proveniente de partidas de **Pokémon TCG Live**.

### 1.2 Entorno de desarrollo
- **Lenguaje destino**: Python 3.10+
- **Generador de analizadores**: ANTLR versión 4.13.2 (`antlr4-tools` y `antlr4-python3-runtime`)
- **Entorno de ejecución**: Java JDK 11+
- **IDE**: Visual Studio Code con la extensión *ANTLR4 grammar syntax support* (Mike Lischke).

---

## 3. Apartado 2: Registro de Partidas de Pokémon TCG Live

*(Redacción del Nivel Avanzado a cargo de Carlos)*

### 3.3 Simulacro de Tabla de Símbolos y Visitor (Nivel Avanzado)
Para cumplir con los requisitos del Nivel Avanzado, se ha diseñado un modelo orientado a objetos (`GameState` y `PlayerState`) en [`pokemon/src/game_state.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/game_state.py) que actúa como un simulacro de tabla de símbolos dinámico.

El AST generado por el parser es recorrido mediante el patrón Visitor en [`pokemon/src/visitor.py`](file:///Users/carlosandredeleon/Desktop/Cuarto/1er%20cuatri/Procesadores%20de%20lenguaje/PL1/pokemon/src/visitor.py) (`PokemonGameStateVisitor`), interceptando cada regla sintáctica:
- **`visitTurnBlock`**: Conmuta el jugador activo e incrementa el contador de turnos globales.
- **`visitDrawAction`**: Agrega las cartas robadas a la mano del jugador activo.
- **`visitPlayActiveAction` / `visitPlayBenchAction`**: Extrae la carta de la mano y la posiciona en el Puesto Activo o en la Banca.
- **`visitAttackAction`**: Registra el ataque y acumula el daño total infligido al oponente.
- **`visitKoEvent`**: Identifica el Pokémon noqueado, lo retira de la mesa y asigna un K.O. anotado al rival.
- **`visitPrizeEvent`**: Decrementa las cartas de premio restantes.
- **`visitWinnerDeclaration`**: Fija el jugador vencedor y el motivo de victoria.

### 3.4 Generación y visualización del Resumen de Partida
Al concluir el recorrido del AST, el método `print_summary()` genera un informe por consola que sintetiza:
1. Jugador ganador y cantidad total de turnos transcurridos.
2. Estado final del campo de batalla de cada contendiente (Pokémon activo y Pokémon en banca).
3. Cartas de premio restantes (iniciando en 6).
4. Número de Pokémon rivales puestos K.O.
5. Daño total infligido acumulado (en puntos de salud, HP).
6. Cartas restantes en la mano de cada jugador, con número y nombres desglosados.
7. Estadísticas de valor añadido: energías unidas, evoluciones realizadas y ataques ejecutados.

---
*(Sección de la memoria preparada para completar con capturas de pantalla de ejecuciones reales de los logs de prueba)*
