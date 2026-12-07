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
