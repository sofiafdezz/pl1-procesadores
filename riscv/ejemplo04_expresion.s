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
