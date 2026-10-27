/* Extensión A - caso erróneo 2 (LÉXICO)
   Error esperado: 'ab' no es un literal de carácter válido,
   un char solo admite un carácter o un escape como '\n' (línea 7) */
void main(void)
{
    char c;
    c = 'ab';
    output(c % 2);
}
