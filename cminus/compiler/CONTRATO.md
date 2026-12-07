# Contrato entre M1, M2 y M3

**Estado: propuesta.** No está acordada hasta que la acepten los tres.

| Miembro | Conforme (fecha) |
| :--- | :--- |
| M1 | |
| M2 | |
| M3 | |

Lo marcado como *implementado* ya funciona en el análisis semántico. El resto son reglas para el
generador, que aún no existe.

## 1. Interfaz (implementado en el lado de M1)

- Se traduce **directamente desde el árbol** con un Visitor, sin código intermedio.
- El generador va en `cminus/compiler/generador.py` y ofrece `generar(arbol, info) -> str`.
  `cminusc.py` lo llama solo si no hay errores.

| `info.` | Contenido |
| :--- | :--- |
| `simbolo[nodo]` | `Simbolo` de cada declaración, `ScalarVar`, `ArrayVar` y `call` |
| `tipo[nodo]` | `Tipo` de cada nodo de expresión |
| `arg_array[expresion]` | El argumento pasa un array: cargar su dirección. Mirarlo **antes** de visitarlo (sus nodos no tienen `tipo`) |
| `globales` | Variables globales en orden de declaración |

Los métodos del Visitor se llaman como las etiquetas de `CMinus.g4`: `visitAssignExpr`,
`visitWhileStmt`, `visitAddExpr`, `visitNumFactor`...

## 2. Datos (implementado)

- Todo ocupa 4 bytes, también `char` y `bool`. `char` guarda su código ASCII; `bool`, 0 o 1.
- Globales: etiqueta `g_nombre`, reservadas con `.zero simbolo.tamano`.
- Funciones: `f_nombre`, salvo `main`.
- Etiquetas de salto del generador: con otro prefijo y un contador (`L_else_3`).

## 3. Registro de activación (offsets implementados)

```text
        |  argumento 10      |  4(s0)
        |  argumento 9       |  0(s0)
 s0 --> |--------------------|
        |  ra                | -4(s0)
        |  s0 anterior       | -8(s0)
        |  parámetros a0-a7  |  simbolo.offset
        |  locales           |  simbolo.offset  (array: dirección del elemento 0)
 sp --> |--------------------|  funcion.tam_marco = T, múltiplo de 16
        |  temporales        |
```

```asm
f_nombre:
        addi sp, sp, -T
        sw   ra, T-4(sp)
        sw   s0, T-8(sp)
        addi s0, sp, T
        sw   a0, off0(s0)       # un sw por cada parámetro recibido en registro
        # ... cuerpo ...
f_nombre_fin:                   # return e: dejar e en a0 y saltar aquí
        lw   ra, -4(s0)
        lw   t0, -8(s0)
        mv   sp, s0
        mv   s0, t0
        ret
```

**Límite de 12 bits.** Los inmediatos de `addi`, `lw` y `sw` van de -2048 a 2047. Con marcos u
offsets mayores (arrays locales grandes) hay que calcular con `li` más `add` o `sub`.

## 4. Expresiones

Toda expresión deja su valor en `t0`. En una binaria:

```asm
        # evaluar izquierda -> t0
        addi sp, sp, -4
        sw   t0, 0(sp)
        # evaluar derecha -> t0
        lw   t1, 0(sp)
        addi sp, sp, 4
        add  t0, t1, t0         # t1 = izquierda, t0 = derecha
```

- Nunca se deja un valor vivo en un registro `t` mientras se evalúa otra subexpresión. Así una
  llamada en medio no destruye nada y no hay que guardar registros.
- Asignación: evaluar, guardar y **dejar el valor en `t0`** (para `a = b = 7`).
- `&&` y `||`: cortocircuito, resultado 0 o 1. Un operando `int` se normaliza con `snez`.

## 5. Llamadas

Para `f(e0, ..., eN-1)`:

1. Reservar N palabras: `addi sp, sp, -4N`.
2. Para cada argumento, de izquierda a derecha: evaluarlo y `sw t0, 4i(sp)`.
3. Cargar los ocho primeros: `lw a0, 0(sp)` ... `lw a7, 28(sp)`.
4. Si N ≤ 8: `addi sp, sp, 4N` y `call`.
5. Si N > 8: `addi sp, sp, 32` (el noveno queda en `0(sp)`), `call` y después
   `addi sp, sp, 4(N-8)`.
6. Si devuelve valor: `mv t0, a0`.

`sp` puede no estar alineado a 16 en el momento de un `call`, porque los temporales ocupan 4 bytes.
El convenio de RISC-V pide esa alineación; Ripes no la exige y aquí solo llamamos a código propio.
Hay que mencionarlo como limitación en la memoria.

## 6. Arrays

| Array | Dirección base en `t0` |
| :--- | :--- |
| Global | `la t0, g_v` |
| Local | `addi t0, s0, offset` |
| Parámetro | `lw t0, offset(s0)` (contiene la dirección) |

```asm
        # índice -> t0
        blt  t0, zero, error_indice
        slli t0, t0, 2
        # base -> t1
        add  t0, t1, t0         # dirección del elemento

error_indice:                   # una sola vez en el programa
        li   a0, 1
        li   a7, 93
        ecall
```

En `v[i] = e` se calcula primero la dirección, se apila, se evalúa `e` y se desapila.

## 7. `output` e `input`

- `output(x)`: según `info.tipo` del argumento, `char` se imprime con la llamada 11 (el carácter);
  `int` y `bool` con la llamada 1 (`bool` sale como 0 o 1). Siempre seguido de un salto de línea.
- `input`: opcional. Mientras no se implemente, el generador debe rechazar su uso con un mensaje.

## 8. Mezcla de tipos (implementado)

| Regla | Motivo |
| :--- | :--- |
| Comparaciones y operadores lógicos dan `bool` | Coherencia |
| `bool` pasa a `int`, pero no `int` a `bool` | `x = a < b` sigue siendo C− válido |
| Condiciones y operadores lógicos admiten `bool` o `int` | `if (n)` es C− válido |
| `char` solo se asigna, compara, devuelve y pasa a `char` | Evita mezclas accidentales |

## 9. Reparto

| Parte | Responsable |
| :--- | :--- |
| `.data`, arranque, expresiones, asignación, `if`, `while`, `output` | M2 |
| Prólogo y epílogo, llamadas, `return`, arrays | M3 |
| Cambios en símbolos o tipos | M1 |

M2 y M3 escriben en el mismo `generador.py`: conviene que M2 cree el esqueleto del Visitor y el
prólogo de `main` según la sección 3 antes de que M3 empiece.
