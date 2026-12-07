# Bitácora de desarrollo PL2: parte M1

Registro paso a paso de lo que se hace, por qué y cómo. Sirve de base para la memoria y para preparar la defensa.

---

## Paso 0. Análisis previo y línea base

**Qué.** Lectura de los enunciados de PL1 y PL2, la memoria de la PL1, el plan de trabajo y el material del profesor. Después, ejecución de las pruebas de la PL1 sin modificar nada.

**Por qué.** El enunciado de la PL2 pide corregir los errores de la PL1, declararlo en la memoria y volver a pasar las baterías. Sin una línea base no se puede demostrar que un cambio no ha roto nada.

**Cómo.** Rama `pl2-m1-semantica`, entorno virtual y compilación de las gramáticas:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./build_grammars.sh
cd cminus && ../.venv/bin/python comprobar_pruebas.py && cd ..
.venv/bin/python probarErrorListener.py cminus/CMinus.g4 program "cminus/pruebas_ext/*.c"
```

**Resultado.** `prueba01-07` aceptadas y `prueba08-10` rechazadas, como exige el enunciado. En `pruebas_ext/`, 6 aceptadas y 4 rechazadas (las cuatro `*_error*.c`).

### Errores detectados en la PL1

| Error | Detalle |
| :--- | :--- |
| Tabla de pruebas de la memoria (§2.2) | Las descripciones de `prueba01-07` no corresponden a los ficheros. `prueba10` se rechaza por `10 < x < 20` (los relacionales de C− no se asocian), no por `a < )`. |
| Otros datos de la memoria | Cita reglas inexistentes (`forInit`, `multExpression`), enlaces `file:///` a un equipo concreto y curso 2025/2026. |
| `README.md` | Describe carpetas que no existen. |
| `.gitignore` | Los patrones `*Visitor.py`, `*Listener.py` y `*Parser.py` también ignoran código propio. |
| Estado de partida de Pokémon | El resumen muestra 7 Pokémon en banca (máximo 5) y 38 cartas en mano. Pendiente para M4. |

---

## Paso 1. Mejoras en la gramática y en el repositorio

> **Actualización (paso 7):** las etiquetas descritas en 1.1 se descartaron. En `origin/main` el equipo ya había etiquetado la gramática, y se conservan esos nombres.

### 1.1 Etiquetas en `CMinus.g4`

**Qué.** Cada alternativa tiene ahora una etiqueta (`# VarSimple`, `# Assign`, `# AddSub`, `# Unary`...) y algunos elementos tienen nombre (`thenStmt`, `elseStmt`, `init`, `cond`, `step`, `op`).

**Por qué.** Sin etiquetas, el visitor recibe un único `visitFactor` y tiene que adivinar la alternativa mirando los hijos. Con etiquetas ANTLR genera un método por caso. En el `for` era además imposible saber de forma limpia cuál de las tres expresiones opcionales faltaba.

**Cómo.** Solo se añaden etiquetas: no cambia ninguna regla ni ningún token, así que el lenguaje aceptado es el mismo.

**Comprobación.** Se volcaron los árboles sintácticos de todos los programas (PL1, ampliaciones y semánticas) antes y después del cambio: son idénticos.

**Aviso para M2 y M3.** Los métodos del visitor se llaman como las etiquetas (`visitAssignExpr`, `visitWhileStmt`, `visitMulExpr`...).

### 1.2 `.gitignore`

**Qué.** Los patrones genéricos se sustituyen por los nombres exactos de los ficheros que genera ANTLR.

**Por qué.** macOS no distingue mayúsculas, así que `*Visitor.py` ignoraba también un `semantic_visitor.py` o `codegen_visitor.py` escrito por nosotros, que nunca habría llegado al repositorio.

---

## Paso 2. Tabla de símbolos (`cminus/compiler/simbolos.py`)

**Qué.** Un árbol de ámbitos (global, función y bloque). Cada ámbito es un diccionario nombre → `Simbolo`.

| Campo de `Simbolo` | Contenido |
| :--- | :--- |
| `nombre`, `linea` | Para los mensajes de error |
| `categoria` | variable, array, parámetro, parámetro array o función |
| `tipo` | `int`, `char`, `bool`, `void` (en funciones, el retorno) o `error` |
| `es_global`, `etiqueta` | Globales y funciones: dónde están en ensamblador |
| `offset` | Locales y parámetros: desplazamiento respecto a `s0` |
| `num_elementos`, `tamano` | Elementos y bytes |
| `parametros`, `tam_marco` | Solo funciones |
| `predefinida` | `input` y `output` |

**Por qué un árbol y no una pila que se descarta.** Los ámbitos cerrados se conservan para poder enseñar la tabla completa (`--tabla`), útil en la memoria y en la defensa.

**Decisiones sobre la memoria** (contrato con M2 y M3):

```text
        direcciones altas
        |  argumento 10      |  4(s0)    (a partir del 9.º los deja el llamador)
        |  argumento 9       |  0(s0)
 s0 --> |--------------------|
        |  ra                | -4(s0)
        |  s0 anterior       | -8(s0)
        |  parámetros a0-a7  | -12(s0)...
        |  locales           |  (un array: el elemento 0 en la dirección más baja)
 sp --> |--------------------|  tam_marco, múltiplo de 16
        |  temporales        |  (se apilan por debajo al evaluar expresiones)
        direcciones bajas
```

- **Offsets respecto a `s0`**, porque `sp` se mueve al apilar temporales y con `sp` los offsets cambiarían a mitad de una expresión.
- **Cada bloque anidado tiene sus propios huecos.** No se reutilizan: se gasta algo de pila a cambio de que sea trivial de razonar.
- **Todo dato ocupa 4 bytes**, también `char` y `bool`. Evita `lb`/`sb` y problemas de alineación.
- **Etiquetas con prefijo** (`g_x`, `f_nombre`, salvo `main`), para que una variable llamada `add` o `j` no choque con el ensamblador.

## Paso 3. Análisis semántico (`cminus/compiler/semantico.py`)

**Qué.** Un `Visitor` que recorre el árbol una vez, rellena la tabla, calcula tipos y acumula errores.

**Por qué una sola pasada.** C− obliga a declarar antes de usar, así que no hacen falta referencias adelantadas. Por eso `semantica09.c` (recursión mutua) se rechaza: C− no tiene prototipos.

**Por qué Visitor y no Listener.** Cada expresión devuelve su tipo al nodo padre, y se controla el orden en que se visitan los hijos.

### Comprobaciones y momento del recorrido

| Momento | Comprobación |
| :--- | :--- |
| Al declarar | Duplicado en el mismo ámbito; redeclarar `input`/`output`; variable o parámetro `void`; tamaño de array no positivo |
| Al usar un nombre | No declarado; función usada como variable; variable llamada como función |
| Variables | Array sin índice; variable simple indexada; asignar a un array completo; índice no entero |
| Llamadas | Número de argumentos; tipo de cada uno; un parámetro array solo recibe un identificador de array del mismo tipo base |
| Expresiones | Función `void` usada como valor; mezclas de tipos; literal fuera de 32 bits |
| `return` | `void` que devuelve valor; función con tipo y `return;` o tipo incompatible |
| Al final | La última declaración es `void main(void)` |

### Decisiones

- **La función se declara antes de analizar su cuerpo**, para permitir la recursión.
- **Parámetros y variables del principio del cuerpo comparten ámbito**, como pide el enunciado.
- **Se informa de todos los errores.** Un tipo interno `error` evita que un nombre sin declarar genere además errores de tipos.
- **Con errores sintácticos no se ejecuta la semántica**: sobre un árbol roto daría errores falsos.
- **No se comprueba que todos los caminos tengan `return`** (el enunciado no lo pide).

### Tipos de las ampliaciones (propuesta, pendiente de acordar con M2)

| Regla | Motivo |
| :--- | :--- |
| Comparaciones y `&&`, `\|\|`, `!` dan `bool` | Coherente con el tipo `bool` |
| `bool` se convierte a `int`, pero no `int` a `bool` | `x = a < b` sigue siendo válido, como en el C− original (la comparación vale 0 o 1) |
| Condiciones y operadores lógicos admiten `bool` o `int` | `if (n)` es C− válido |
| `char` solo se asigna, compara y pasa a `char` | Detecta mezclas accidentales |
| `output` admite los tres tipos | El generador consulta `info.tipo` para decidir cómo mostrarlo |

### Lo que recibe el generador de código (`InfoSemantica`)

| Campo | Uso |
| :--- | :--- |
| `simbolo[nodo]` | Símbolo de cada declaración, `ScalarVar`, `ArrayVar` y `call` |
| `tipo[nodo]` | Tipo de cada expresión |
| `arg_array[expresion]` | El argumento pasa un array: cargar su dirección, no su valor |
| `globales` | Para generar `.data` |

El generador debe llamarse `compiler/generador.py` y ofrecer `generar(arbol, info) -> str`; `cminusc.py` ya lo invoca cuando exista.

## Paso 4. Compilador principal y pruebas

**Qué.** `cminus/cminusc.py` (programa principal, que nadie tenía asignado) y `cminus/comprobar_semantica.py` (compara cada programa con lo esperado, incluida la línea de cada error).

```bash
.venv/bin/python cminus/cminusc.py cminus/pruebas_semanticas/semantica01.c --tabla
.venv/bin/python cminus/comprobar_semantica.py
```

**Resultado.** 41 de 41: PL1, ampliaciones, extensiones, batería semántica (solo `semantica01` es válida) y seis casos propios en `pruebas_sem_propias/`.

**Problemas encontrados al probar.**
1. Pasar `(v)` a un parámetro array daba dos errores por la misma causa. Corregido: solo se añade el segundo si el primero no existe.
2. En `funciones.c` esperaba mal: `h(n, n)` con un parámetro array sí es un error. Se corrigió la expectativa, no el analizador.

---

## Paso 5. Ejemplos RISC-V 3 a 6 (`riscv/`)

**Qué.** `ejemplo03_globales.s`, `ejemplo04_expresion.s`, `ejemplo05_logica.s` y `ejemplo06_cadena.s`, con su salida esperada en `salidas/` y captura en `capturas/`.

**Por qué así.** El enunciado aconseja que estas traducciones sean los patrones del compilador. Por eso usan el mismo marco de pila de la tabla de símbolos y la misma evaluación de expresiones que se propone para el generador: el resultado en `t0`; el operando izquierdo se apila mientras se evalúa el derecho y se recupera en `t1`.

**Cómo se verificaron.** En https://ripes.dk, procesador de 5 etapas con RV32IMC. El código se escribió en el editor sin los comentarios (las instrucciones son las de los ficheros).

| Ejemplo | Salida obtenida |
| :--- | :--- |
| 3 | `42` |
| 4 | `10` |
| 5 | `1`, `0`, `1` |
| 6 | `El total es: 42` |

**Nota.** En el editor web de Ripes, el texto con varios saltos de línea introducido de golpe queda en una sola línea; hubo que meterlo línea a línea. Al cargar un fichero no ocurre.

**Carga desde fichero.** Después se cargaron los cuatro `.s` completos, con comentarios, con File > Load Program > Source file, y dieron las mismas salidas con código de salida 0. Como la prueba era automática, el selector de ficheros del sistema se sustituyó por un script que entregaba a Ripes el contenido de cada fichero (idéntico al del repositorio, comprobado con SHA-256).

## Paso 6. Memoria de M1

**Qué.** `memoria/PL2_memoria_M1.md` con los capítulos que pide el enunciado para esta parte.

**Por qué ahora.** La memoria vale la mitad de la nota y es más fácil escribirla con las decisiones recientes.

## Pendiente

- Revisar y acordar con M2 y M3 el contrato (marco de pila, tipos de las ampliaciones, traducción directa).
- Corregir `README.md` y el estado de partida de Pokémon (M4).
- Decidir en grupo la declaración de uso de IA.

---

## Paso 7. Integración de `origin/main`

**Qué.** La rama se puso al día con tres commits del remoto, entre ellos el que ya etiquetaba `CMinus.g4`.

**Por qué.** El paso 0 partió del `main` local sin comprobar el remoto: se trabajó sobre una base antigua y se etiquetó la gramática dos veces. **Lección:** hacer `git fetch` antes de crear una rama.

**Cómo.** Copia de seguridad, se descartaron las etiquetas propias, `git merge --ff-only` (la rama no tenía commits) y se adaptó `semantico.py` a los nombres del equipo (`visitAssignExpr`, `ScalarVar`, `FunDecl`, `VoidParams`...).

## Paso 8. Revisiones de código y de seguridad

**Seguridad:** sin vulnerabilidades. **Código:** siete fallos. Primero se escribió una prueba que reproducía cada uno y después se corrigió.

| Fallo | Por qué ocurría | Corrección |
| :--- | :--- | :--- |
| Traza con 100 paréntesis o sumas largas | El análisis es recursivo y se superaba el límite de Python | Límite más alto y, si no basta, mensaje claro |
| Mal número de argumentos ocultaba variables sin declarar | No se visitaban los identificadores sueltos | `argumento_sin_parametro` revisa todos |
| Error falso al pasar un array a una función inexistente | Se exigía índice al array | El mismo método lo permite |
| Errores falsos en una función redeclarada | La recursión se comprobaba contra la primera declaración | Se usa la cabecera de la función actual |
| Traza con ficheros que no son UTF-8 | No se capturaba el error | Mensaje en `cminusc.py` |
| Traza con literales de miles de cifras | `int()` tiene un límite de 4300 cifras | `_entero` recorta antes de convertir |
| La salida podía sobrescribir el fuente | No se comparaban las rutas | Se rechaza si son el mismo fichero |

**Resultado.** `comprobar_semantica.py`: 43 de 43. `comprobar_robustez.py`: 7 de 7.

## Paso 9. Contrato M1-M2-M3

**Qué.** `cminus/compiler/CONTRATO.md`: interfaz, memoria, registro de activación, expresiones, llamadas, arrays, tipos y reparto.

**Por qué.** M2 y M3 escriben el mismo generador; sin reglas comunes sus partes no encajarían.

**Estado.** Propuesta pendiente de que la acepten los tres. Las secuencias de llamadas y arrays aún no se han ejecutado en Ripes.

La sección de uso de IA se ha retirado del borrador de memoria: la decidirá el grupo.
