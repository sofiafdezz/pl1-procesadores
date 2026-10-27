/* Extensión A - caso correcto
   Cubre: bucle for, menos unario, operador %, tipo char y literales de carácter */
int pares[10];

char siguiente(char c)
{
    return c;
}

int resto(int a, int b)
{
    return a % b;
}

void main(void)
{
    int i; int x; char letra; char salto;
    letra = 'a';
    salto = '\n';

    /* for con las tres partes */
    for (i = 0; i < 10; i = i + 1)
        pares[i] = i * 2 % 7;

    /* for con bloque y for anidado */
    for (i = 0; i < 3; i = i + 1) {
        for (x = 0; x < i; x = x + 1)
            output(x);
    }

    /* for con partes vacías */
    i = 0;
    for (; i < 5;)
        i = i + 1;

    /* signo menos: simple, sobre paréntesis, doble y tras un operador */
    x = -5;
    x = -(x + 3);
    x = - -x;
    x = 10 - -x;
    output(-x % 3);

    /* % con la misma precedencia que * y / (asocia a la izquierda) */
    output(17 % 5 * 2);
    output(resto(17, 5));

    /* char en parámetros, retorno y escapes */
    letra = siguiente('z');
    letra = '\'';
    letra = '\\';
    letra = '0';
}
