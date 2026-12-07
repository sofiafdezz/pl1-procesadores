# PL2. Memoria: parte M1

Procesadores de Lenguajes, Universidad de Alcalá, curso 2026/2027.

Capítulos: primeros pasos con RISC-V (ejemplos 3-6), correcciones de la gramática, tabla de símbolos,
análisis semántico y pruebas. Se integrará en la memoria final del grupo.

## 1. Primeros pasos con RISC-V

Los ejemplos se ejecutaron en Ripes (procesador de 5 etapas, RV32IMC). Todos empiezan con
`call main` y `li a7, 10`, porque Ripes ejecuta desde la primera instrucción de `.text`.

### 1.1 Ejemplo 3: multiplicar dos variables globales

El programa fuente figura en los comentarios iniciales.

```asm
# Ejemplo 3: multiplicar dos enteros guardados en variables globales
#
# Programa C-:
#   int a; int b;
#   void main(void) { a = 6; b = 7; output(a * b); }
#
# Registros: t0 = valor de a (y el producto), t1 = valor de b, t2 = direcciones
        .data
g_a:    .word 0              # int a;
g_b:    .word 0              # int b;

        .text
        call main            # arranque: llamar a main...
        li   a7, 10          # ...y terminar cuando vuelva
        ecall

main:
        li   t0, 6           # a = 6;
        la   t2, g_a
        sw   t0, 0(t2)
        li   t0, 7           # b = 7;
        la   t2, g_b
        sw   t0, 0(t2)

        la   t2, g_a         # a * b
        lw   t0, 0(t2)
        la   t2, g_b
        lw   t1, 0(t2)
        mul  t0, t0, t1

        mv   a0, t0          # output(...)
        li   a7, 1
        ecall
        li   a0, 10          # '\n'
        li   a7, 11
        ecall
        ret
```

![Consola de Ripes del ejemplo 3](../riscv/capturas/ejemplo03.jpg)

Las variables están en `.data` (`g_a`, `g_b`). Para leerlas o escribirlas se carga su dirección con `la` y se accede con `lw`/`sw`. El producto usa `mul` (extensión M). No hace falta marco de pila: `main` no tiene locales ni llama a ninguna función.

### 1.2 Ejemplo 4: expresión con paréntesis, división y resto

El programa fuente figura en los comentarios iniciales.

```asm
# Ejemplo 4: expresión con paréntesis, suma, resta, producto, división y resto
#
# Programa C- (usa el operador % de las ampliaciones):
#   void main(void) {
#       int a; int b;
#       a = 17; b = 3;
#       output((a + b) * 4 / (a % b + 4) - b);      /* 80 / 6 - 3 = 10 */
#   }
#
# Memoria: marco de 16 bytes. ra en -4(s0), s0 anterior en -8(s0), a en -12(s0), b en -16(s0)
# Registros: el resultado de cada subexpresión queda en t0. El operando izquierdo se
# apila mientras se evalúa el derecho y se recupera en t1.
        .text
        call main
        li   a7, 10
        ecall

main:
        addi sp, sp, -16     # prólogo
        sw   ra, 12(sp)
        sw   s0, 8(sp)
        addi s0, sp, 16

        li   t0, 17          # a = 17;
        sw   t0, -12(s0)
        li   t0, 3           # b = 3;
        sw   t0, -16(s0)

        lw   t0, -12(s0)     # a
        addi sp, sp, -4      # apilar a
        sw   t0, 0(sp)
        lw   t0, -16(s0)     # b
        lw   t1, 0(sp)       # desapilar
        addi sp, sp, 4
        add  t0, t1, t0      # a + b = 20

        addi sp, sp, -4
        sw   t0, 0(sp)
        li   t0, 4
        lw   t1, 0(sp)
        addi sp, sp, 4
        mul  t0, t1, t0      # (a + b) * 4 = 80

        addi sp, sp, -4      # apilar 80 mientras se calcula el divisor
        sw   t0, 0(sp)
        lw   t0, -12(s0)
        addi sp, sp, -4
        sw   t0, 0(sp)
        lw   t0, -16(s0)
        lw   t1, 0(sp)
        addi sp, sp, 4
        rem  t0, t1, t0      # a % b = 2
        addi sp, sp, -4
        sw   t0, 0(sp)
        li   t0, 4
        lw   t1, 0(sp)
        addi sp, sp, 4
        add  t0, t1, t0      # a % b + 4 = 6
        lw   t1, 0(sp)
        addi sp, sp, 4
        div  t0, t1, t0      # 80 / 6 = 13 (división entera)

        addi sp, sp, -4
        sw   t0, 0(sp)
        lw   t0, -16(s0)
        lw   t1, 0(sp)
        addi sp, sp, 4
        sub  t0, t1, t0      # 13 - b = 10

        mv   a0, t0
        li   a7, 1
        ecall
        li   a0, 10
        li   a7, 11
        ecall

        lw   ra, 12(sp)      # epílogo
        lw   s0, 8(sp)
        addi sp, sp, 16
        ret
```

![Consola de Ripes del ejemplo 4](../riscv/capturas/ejemplo04.jpg)

Las variables son locales y viven en el registro de activación. El árbol de la expresión se recorre de izquierda a derecha: cada subexpresión deja su valor en `t0`, y el operando izquierdo se guarda en la pila mientras se calcula el derecho. Así bastan dos registros para cualquier profundidad. `div` trunca el resultado (80 / 6 = 13) y `rem` da el resto.

### 1.3 Ejemplo 5: comparaciones y operaciones lógicas

El programa fuente figura en los comentarios iniciales.

```asm
# Ejemplo 5: resultado (0 o 1) de comparaciones y de operaciones lógicas entre ellas
#
# Programa C- (usa && y || de las ampliaciones):
#   int a; int b;
#   void main(void) {
#       a = 4; b = 9;
#       output(a < b);                    /* 1 */
#       output((a > 0) && (b <= 5));      /* 0 */
#       output((a == b) || (a != 0));     /* 1 */
#   }
#
# Registros: t0 = resultado, t1 y t2 = operandos, t3 = dirección.
# && y || se evalúan en cortocircuito: si el primer operando decide, no se evalúa el segundo.
        .data
g_a:    .word 0
g_b:    .word 0

        .text
        call main
        li   a7, 10
        ecall

main:
        li   t0, 4           # a = 4;
        la   t3, g_a
        sw   t0, 0(t3)
        li   t0, 9           # b = 9;
        la   t3, g_b
        sw   t0, 0(t3)

        la   t3, g_a
        lw   t1, 0(t3)       # t1 = a
        la   t3, g_b
        lw   t2, 0(t3)       # t2 = b

        slt  a0, t1, t2      # a < b
        li   a7, 1
        ecall
        li   a0, 10
        li   a7, 11
        ecall

        slt  t0, zero, t1    # a > 0   (0 < a)
        beqz t0, fin_and     # falso: el && ya vale 0
        li   t0, 5           # b <= 5  equivale a  !(5 < b)
        slt  t0, t0, t2
        seqz t0, t0
fin_and:
        mv   a0, t0
        li   a7, 1
        ecall
        li   a0, 10
        li   a7, 11
        ecall

        sub  t0, t1, t2      # a == b
        seqz t0, t0
        bnez t0, fin_or      # cierto: el || ya vale 1
        snez t0, t1          # a != 0
fin_or:
        mv   a0, t0
        li   a7, 1
        ecall
        li   a0, 10
        li   a7, 11
        ecall
        ret
```

![Consola de Ripes del ejemplo 5](../riscv/capturas/ejemplo05.jpg)

RISC-V solo tiene `slt`. `a > 0` se obtiene invirtiendo los operandos; `b <= 5` negando `5 < b` con `seqz`; `==` y `!=` restando y aplicando `seqz` o `snez`. `&&` y `||` se evalúan en cortocircuito con un salto, igual que tendrá que hacer el compilador.

### 1.4 Ejemplo 6: una cadena seguida de un número

El programa fuente figura en los comentarios iniciales.

```asm
# Ejemplo 6: mostrar una cadena de texto seguida de un número
#
# Programa en C (C- no tiene cadenas):
#   int total;
#   int main(void) { total = 25 + 17; printf("El total es: "); printf("%d\n", total); }
#
# Memoria: la cadena y total están en .data. Registros: a0 = argumento de ecall,
# a7 = número de llamada, t0 = valor, t1 = dirección de total.
        .data
g_total: .word 0
texto:   .string "El total es: "

        .text
        call main
        li   a7, 10
        ecall

main:
        li   t0, 25          # total = 25 + 17;
        addi t0, t0, 17
        la   t1, g_total
        sw   t0, 0(t1)

        la   a0, texto       # llamada 4: imprimir la cadena que empieza en a0
        li   a7, 4
        ecall

        lw   a0, 0(t1)       # llamada 1: imprimir el entero
        li   a7, 1
        ecall
        li   a0, 10
        li   a7, 11
        ecall
        ret
```

![Consola de Ripes del ejemplo 6](../riscv/capturas/ejemplo06.jpg)

C− no tiene cadenas, así que el fuente está en C. La cadena se declara con `.string` y se imprime con la llamada 4; el entero con la llamada 1 y el salto de línea con la 11.

## 2. Correcciones y mejoras sobre la PL1

- **Gramática:** antes de la PL2 se etiquetaron las alternativas (`# AssignExpr`, `# WhileStmt`,
  `# UnaryOpExpr`...) y se nombraron elementos (`cond`, `thenBranch`, `elseBranch`, `init`, `step`, `body`),
  de modo que el visitor tiene un método por caso. No cambia el lenguaje aceptado.
- **Clasificación de la batería:** la tabla de la memoria de la PL1 describía mal los programas. La correcta:
  `prueba01-07` se aceptan. `prueba08` se rechaza porque `ID` solo admite letras (`nota1`); `prueba09`,
  porque declara una variable después de una sentencia; `prueba10`, porque `10 < x < 20` encadena dos
  operadores relacionales, que en C− no se asocian.
- **Repositorio:** `.gitignore` ignoraba por error ficheros propios cuyo nombre terminaba en `Visitor.py`,
  `Listener.py` o `Parser.py`.

## 3. Tabla de símbolos

Implementada en `cminus/compiler/simbolos.py` como un árbol de ámbitos (global, de función y de bloque).
Declarar solo mira el ámbito actual (así se detectan duplicados y se permite ocultar); buscar sube hacia
el global. Los ámbitos cerrados se conservan para poder mostrar la tabla (`--tabla`).

Cada entrada guarda: nombre, línea, categoría (variable, array, parámetro, parámetro array, función),
tipo, número de elementos, si es global, etiqueta (globales y funciones) u offset (locales y
parámetros) y, en las funciones, la lista de parámetros y el tamaño del marco. `input` y `output` se
predefinen en el ámbito global.

Salida para `semantica01.c`:

```text
ámbito global
  input        función          int   predefinida
  output       función          void  predefinida
  x            variable         int   etiqueta g_x, 4 bytes
  doble        función          int   etiqueta f_doble, marco 16 bytes
  main         función          void  etiqueta main, marco 16 bytes
  ámbito doble
    x            parámetro        int   -12(s0), 4 bytes
  ámbito main
    y            variable         int   -12(s0), 4 bytes
    ámbito bloque (línea 14)
      x            variable         int   -16(s0), 4 bytes
```

### Asignación de memoria

`s0` apunta a la cima de la pila al entrar en la función: `ra` en `-4(s0)`, `s0` anterior en `-8(s0)`, y
debajo los parámetros recibidos en `a0-a7` y las locales. Del noveno argumento en adelante quedan en
`0(s0)`, `4(s0)`... El tamaño se redondea a 16 bytes. Se usa `s0` y no `sp` porque `sp` cambia al apilar
temporales. Todo dato ocupa una palabra. Las etiquetas llevan prefijo (`g_`, `f_`) para no chocar con
mnemónicos del ensamblador.

## 4. Análisis semántico

Un `Visitor` (`cminus/compiler/semantico.py`) recorre el árbol una sola vez, lo que es posible porque C−
exige declarar antes de usar. Cada expresión devuelve su tipo al padre. El resultado, además de los
errores, es el árbol anotado (símbolo y tipo de cada nodo) que consumirá el generador de código.

| Momento | Comprobación | Mensaje (ejemplo) |
| :--- | :--- | :--- |
| Declaración | Duplicado en el ámbito | `n ya está declarado en este ámbito (línea 4)` |
| Declaración | Redeclarar `input`/`output` | `output es una función predefinida y no se puede volver a declarar` |
| Declaración | Variable o parámetro `void` | `la variable basura no puede ser de tipo void` |
| Declaración | Tamaño de array no positivo | `tamaño no válido para el array cero: 0` |
| Uso | Nombre sin declarar | `la variable b no está declarada` |
| Uso | Función usada como variable y viceversa | `f es una función y no se puede usar como variable` |
| Uso | Array sin índice / variable indexada | `el array v debe usarse con un índice` |
| Llamada | Número de argumentos | `la función maximo espera 2 argumento(s) y recibe 1` |
| Llamada | Parámetro array sin array | `el argumento 1 de suma debe ser un array y k no lo es` |
| Expresión | `void` usado como valor | `'anota()' es una llamada a una función void...` |
| Expresión | Tipos incompatibles, literal fuera de 32 bits | `no se puede asignar un valor int a una variable bool` |
| `return` | Con valor en `void`, sin valor en `int` | `la función muestra es void y no puede devolver un valor` |
| Final | Última declaración | `la última declaración del programa debe ser void main(void)` |

Decisiones: la función se declara antes de analizar su cuerpo (recursión); parámetros y locales iniciales
comparten ámbito; se informa de todos los errores y un tipo interno `error` evita cascadas; si hay errores
sintácticos no se ejecuta la semántica; no se comprueba que todos los caminos tengan `return`.

### Mezclas de tipos (ampliaciones)

Comparaciones y operadores lógicos dan `bool`. `bool` se convierte a `int` (0/1), de modo que `x = a < b`
sigue siendo válido como en el C− original, pero `int` no se convierte a `bool`. Condiciones y operadores
lógicos admiten `bool` o `int`. `char` solo se asigna, compara, devuelve y pasa a `char`. `output` admite
los tres tipos.

## 5. Pruebas

`python cminus/comprobar_semantica.py` comprueba 43 programas, incluidas las líneas de cada error: 43
correctos. `python cminus/comprobar_robustez.py` comprueba además 7 casos límite (anidamiento extremo,
fichero que no es UTF-8, literales enormes, salida igual a la entrada) en los que el compilador debe
responder con un mensaje y sin dañar ficheros.

| Fichero | Resultado | Motivo (línea) |
| :--- | :--- | :--- |
| `semantica01.c` | Aceptado | Ámbitos anidados y ocultación |
| `semantica02.c` | Rechazado | `b` sin declarar (6, 7) |
| `semantica03.c` | Rechazado | `n` duplicada (6) |
| `semantica04.c` | Rechazado | Número de argumentos (11) |
| `semantica05.c` | Rechazado | Función `void` como valor (14) |
| `semantica06.c` | Rechazado | Array sin índice (9) |
| `semantica07.c` | Rechazado | `void` devuelve valor (5) |
| `semantica08.c` | Rechazado | `main` no es la última declaración (7) |
| `semantica09.c` | Rechazado | `esImpar` usada antes de declararse (5): C− no tiene prototipos |
| `semantica10.c` | Rechazado | Variable `void` (18), entero como array (24), `cuenta` sin declarar (25) |

También: `prueba01-07`, `ampliacion01-05` y los casos correctos de `pruebas_ext/` se aceptan;
`prueba08-10` y los `*_error*.c` se rechazan. `pruebas_sem_propias/` cubre las comprobaciones que las
baterías no ejercitan.

### Limitaciones

El compilador aún no genera código (pendiente de las partes de generación). `input` se admite en la
semántica, pero su implementación es opcional.
