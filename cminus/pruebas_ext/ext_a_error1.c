/* Extensión A - caso erróneo 1 (SINTÁCTICO)
   Error esperado: al for le falta el segundo ';' (línea 7) */
void main(void)
{
    int i; int s;
    s = 0;
    for (i = 0; i < 10 i = i + 1)
        s = s + i;
    output(s);
}
