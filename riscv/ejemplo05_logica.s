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
