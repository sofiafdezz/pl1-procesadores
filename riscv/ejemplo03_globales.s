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
